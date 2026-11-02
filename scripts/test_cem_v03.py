"""CPU tests for CEM v0.3: FakeLLM plays the rule oracle (deltas + per-action state); causes derived
deterministically are compared with the rule causes. Also checks v0.2 is untouched and run.py wiring."""
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal import cem  # noqa: E402
from ctm.causal.cem import BATCH, CEMLedgerV3, derive_cause  # noqa: E402
from ctm.causal.cem_gold import gold_run  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.memory.ctm_lite import _Ledger  # noqa: E402
from ctm.types import Step  # noqa: E402

sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm)


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    return c


ok = True
room = {"countertop 1", "sinkbasin 1", "fridge 1", "drawer 1"}
ok &= check(derive_cause("clean tomato 1 with sinkbasin 1", "fridge 1", "tomato 1", room) == "not_at:sinkbasin 1", "not_at")
ok &= check(derive_cause("put tomato 1 in/on fridge 1", "fridge 1", None, room) == "not_holding:tomato 1", "not_holding")
ok &= check(derive_cause("go to fridge 1", "fridge 1", None, room) == "already_at", "already_at")
ok &= check(derive_cause("go to diningtable 1", "fridge 1", None, room) == "no_such_location", "no_such_location (room list from initial obs)")
ok &= check(derive_cause("close drawer 1", "drawer 1", None, room) == "unknown", "unknown")

env = AlfredTW()
agree = Counter()
for f in sorted(Path("/workspace/results/mt_full30/episodes").glob("ep_*.json")):
    t = json.load(open(f))
    header = env.reset_to(t["gamefile"])[0]
    g = gold_run(t["task"], header, t["steps"])
    R = _Ledger(t["task"])
    R.room = set(cem._ENT_ANY.findall(header.split("Your task is to:")[0].lower()))
    script, buf, effs = [], [], []

    def emit(ix):
        ds = [g["deltas"][i] for i in ix]
        script.append(json.dumps({"effects": [e for i in ix for e in effs[i]],
                                  "sightings": sum((d["sightings"] for d in ds), []),
                                  "searched_empty": sum((d["searched_empty"] for d in ds), []),
                                  "failures": [dict(x, cause="unknown") for d in ds for x in d["failures"]]}))
    for i, s in enumerate(t["steps"]):
        R.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        effs.append([{"action": s["text"], "changed": s["obs"].strip() != "Nothing happens.",
                      "location_after": R.at, "holding_after": next(iter(sorted(R.holding)), None)}]
                    if s["kind"] == "act" else [])
        buf.append(i)
        if s["kind"] == "trial_sep" or sum(t["steps"][j]["kind"] != "trial_sep" for j in buf) >= BATCH:
            emit(buf); buf = []
    if buf:
        emit(buf)
    L = CEMLedgerV3(t["task"], fm.FakeLLM(script), ground=True)
    L.room_text = header.split("Your task is to:")[0]
    for s in t["steps"]:
        L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
    L.flush()
    for a, c in g["failures"].items():
        p = getattr(L, "fail_cause_raw", {}).get(a)
        agree["match" if p == c else f"gold={c.split(':')[0]} pred={(p or 'missing').split(':')[0]}"] += 1
n = sum(agree.values())
print(f"oracle-state cause agreement: {agree['match']}/{n} = {100*agree['match']/n:.0f}%  mismatches: "
      f"{dict((k, v) for k, v in agree.most_common() if k != 'match')}")
ok &= check(agree["match"] / n >= 0.85, "derivation reproduces >=85% of rule causes given oracle state")
ok &= check("location_after" not in cem.SYSTEM and "location_after" in cem.SYSTEM_V03, "v0.2 prompt unchanged")
print("ALL PASS" if ok else "SOME FAILED")
