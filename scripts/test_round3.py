"""CPU tests for round 3. --dump OUT: dump default-path runs (for equivalence vs git HEAD). Otherwise:
CEM v0.4 oracle-fed check, --ledger-drop rendering, --retry-nomem flow."""
import importlib.util
import json
import sys

sys.path.insert(0, "/workspace/scripts")
from transformers import AutoTokenizer  # noqa: E402

from ctm.agent import ReActAgent  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.paths import QWEN_7B, TASKS_50  # noqa: E402
from ctm.prompts import load_react_prompts  # noqa: E402

sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm)
FakeLLM = fm.FakeLLM
tok = AutoTokenizer.from_pretrained(QWEN_7B)
env = AlfredTW()
prompts = load_react_prompts()
task = json.load(open(TASKS_50))[4]
win = [s["text"] for s in json.load(open("/workspace/results/full50/episodes/ep_0004.json"))["steps"]]
SCRIPT = ["think: exploring", "go to countertop 1", "go to countertop 2", "take mug 1 from countertop 2",
          "put mug 1 in/on fridge 1"] + ["look"] * 9 + win
CEM_JSON = '{"effects":[],"sightings":[{"entity":"mug 1","location":"countertop 2"}],"searched_empty":["countertop 1"],"failures":[]}'


def run(mem, llm, **kw):
    traj = ReActAgent(llm, prompts, budget_tokens=512).run_episode(env, mem, task["gamefile"], task["task_type"], **kw)
    traj.pop("elapsed")
    for s in traj["steps"]:
        s.pop("latency", None)
    return traj


def dump(out):
    from ctm.memory import CTMLite, FullContext, SlidingWindow
    from ctm.causal.cem import CTMCEM
    res = {}
    for name, mk, kw in [("sw_single", lambda l: SlidingWindow(tokenizer=tok), {}),
                         ("full_mt", lambda l: FullContext(tokenizer=tok), dict(trials=3, max_steps_per_trial=14)),
                         ("ctm_mt", lambda l: CTMLite(tokenizer=tok), dict(trials=3, max_steps_per_trial=14)),
                         ("cem_mt", lambda l: CTMCEM(tokenizer=tok, llm=FakeLLM([], tokenizer=tok, default=CEM_JSON)),
                          dict(trials=3, max_steps_per_trial=14))]:
        llm = FakeLLM(list(SCRIPT), tokenizer=tok)
        traj = run(mk(llm), llm, **kw)
        res[name] = {"calls": llm.calls, "traj": traj}
    json.dump(res, open(out, "w"))
    print("dumped", out)


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    return c


def checks():
    from ctm.causal import cem
    from ctm.causal.cem import BATCH, CEMLedgerV4
    from ctm.causal.cem_gold import gold_run
    from ctm.memory.ctm_lite import CTMLite, _Ledger
    from ctm.memory import CTMLite as C2  # noqa: F401
    from ctm.types import Step
    from pathlib import Path
    from collections import Counter
    ok = True

    # 1) v0.4 oracle-fed: A answers perception, B answers effects/failures; merged ledger must match gold.
    agree, exact, n = Counter(), 0, 0
    for f in sorted(Path("/workspace/results/mt_full30/episodes").glob("ep_*.json"))[:10]:
        t = json.load(open(f)); header = env.reset_to(t["gamefile"])[0]
        g = gold_run(t["task"], header, t["steps"])
        R = _Ledger(t["task"]); R.room = set(cem._ENT_ANY.findall(header.split("Your task is to:")[0].lower()))
        A, B, buf, effs = [], [], [], []

        def emit(ix):
            ds = [g["deltas"][i] for i in ix]
            A.append(json.dumps({"sightings": sum((d["sightings"] for d in ds), []),
                                 "searched_empty": sum((d["searched_empty"] for d in ds), [])}))
            B.append(json.dumps({"effects": [e for i in ix for e in effs[i]],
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

        class TwoHead:  # route by system prompt
            def __init__(self):
                self.a, self.b, self.n = list(A), list(B), 0

            def chat(self, system, user, **kw):
                self.n += 1
                return (self.a.pop(0) if system == cem.SYSTEM_A else self.b.pop(0)), 0, 0, 0.0
        L = CEMLedgerV4(t["task"], TwoHead(), ground=True)
        L.room_text = header.split("Your task is to:")[0]
        for s in t["steps"]:
            L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        L.flush()
        n += 1
        exact += L.pairs_seen == g["pairs"] and set(L.searched_empty) == g["searched_empty"] \
            and set(getattr(L, "fail_cause_raw", {})) == set(g["failures"])
        for a, c in g["failures"].items():
            agree[getattr(L, "fail_cause_raw", {}).get(a) == c] += 1
        ok &= check(L.calls == 2 * len(A), f"{f.stem}: two calls per batch ({L.calls} for {len(A)} batches)") if n <= 2 else True
    ok &= check(exact == n, f"v0.4 oracle-fed: sightings/searched/failure actions identical to gold on {exact}/{n} games")
    print(f"     derived-cause agreement {agree[True]}/{sum(agree.values())}")

    # 2) --ledger-drop removes exactly one section.
    t = json.load(open("/workspace/results/mt_full30/episodes/ep_0002.json"))
    secs = {"sightings": "Object sightings:", "searched": "Searched without target",
            "failures": "Failures:", "outcomes": "Trial outcomes:"}
    for comp, head in secs.items():
        m = CTMLite(tokenizer=tok); m.ledger_drop = (comp,); m.reset(t["task"])
        for s in t["steps"][:62]:
            m.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        r = m.render(512)
        others = [h for c, h in secs.items() if c != comp]
        ok &= check(head not in r and all(h in r for h in others), f"--ledger-drop {comp}: section removed, others kept")
    m = CTMLite(tokenizer=tok); m.reset(t["task"])
    for s in t["steps"][:62]:
        m.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
    ok &= check(all(h in m.render(512) for h in secs.values()), "default: all four sections present")

    # 3) --retry-nomem: trial 1 unchanged; trial 2+ empty memory, no separator, plain system, sampling.
    from ctm.memory import FullContext
    from ctm.prompts import MT_SYSTEM_NOTE
    llm = FakeLLM(list(SCRIPT), tokenizer=tok)
    ag = ReActAgent(llm, prompts, budget_tokens=512); ag.retry_nomem = True
    tr = ag.run_episode(env, FullContext(tokenizer=tok), task["gamefile"], task["task_type"], trials=3, max_steps_per_trial=14)
    t2 = llm.calls[14]
    ok &= check(all(s["kind"] != "trial_sep" for s in tr["steps"]), "nomem: no separator steps")
    ok &= check(MT_SYSTEM_NOTE in llm.calls[0]["system"] and MT_SYSTEM_NOTE not in t2["system"], "nomem: MT note in T1 only")
    ok &= check("go to countertop 2" not in t2["user"].split("Now the real task")[1], "nomem: T2 prompt has no T1 history")
    ok &= check("kw" not in llm.calls[0] and t2.get("kw", {}).get("sample", {}).get("temperature") == 0.7,
                "nomem: T1 greedy, T2 sampled at temperature 0.7")
    llm2 = FakeLLM(list(SCRIPT), tokenizer=tok)
    ag2 = ReActAgent(llm2, prompts, budget_tokens=512); ag2.retry_nomem = True
    ag2.run_episode(env, FullContext(tokenizer=tok), task["gamefile"], task["task_type"], trials=3, max_steps_per_trial=14)
    ok &= check([c.get("kw") for c in llm.calls] == [c.get("kw") for c in llm2.calls], "nomem: seeds are deterministic")
    print("ALL PASS" if ok else "SOME FAILED")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--dump":
        dump(sys.argv[2])
    else:
        checks()
