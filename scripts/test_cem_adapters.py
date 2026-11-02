"""CEM v0.5 environment adapters (10/28; CPU, tokenizer only, no GPU).

The extractor's raw outputs are not logged, so both parts drive the ledgers with a deterministic *simulated extractor*
(a fake LLM): for every batch of logged steps it returns a delta whose 'changed' judgements follow the environment's
response but are flipped with probability FLIP, plus non-command 'actions', spurious failures and sightings, seeded
by the batch's step indices. Both compared implementations see exactly the same outputs.

1. ALFWorld, byte-identical: the refactored CTMCEM5 (adapter) and the pre-refactor CTMCEM5 (reference copy of
   src/ctm/causal/cem.py at the commit before the refactor, written to /workspace/tmp/cem_ref.py by the caller) give
   identical renders (B = 512) and identical ledger fields at every step of mt140_ctm512_cem5 and mt_ood_ctm512_cem4
   trajectories (all games).
2. TextCraft, v0.4 vs v0.5 on the tc60_ctm512_cem4 trajectories (all games): recorded failures and causes against the
   environment's truth (a command failed iff TextCraft answered with a failure message; cause = tc_rules.failure_cause).
   Expectation: v0.5 never records a failure for a command that succeeded, and recall is unchanged.
"""
import importlib.util
import json
import random
import re
import sys
import zlib
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.causal import cem, tc_rules  # noqa: E402
from ctm.causal.oracle_alfworld import revealed_objects  # noqa: E402
from ctm.types import Step  # noqa: E402

R = Path("/workspace/results")
FLIP = 0.2
tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
ok = True


def check(c, msg):
    global ok
    print(("PASS " if c else "FAIL ") + msg, flush=True)
    ok &= bool(c)


class FakeLLM:
    """Deterministic simulated extractor. env: 'alfworld' or 'textcraft' (decides what 'changed' truly is)."""

    def __init__(self, env):
        self.env = env

    def chat(self, system, prompt, max_new_tokens=400, stop=()):
        tail = prompt.rsplit("New steps:\n", 1)[1]
        acts = re.findall(r"^\[(\d+)\] > (.*)\n(.*)$", tail, re.M)
        seps = re.findall(r"^\[(\d+)\] (Trial \d+ ended.*)$", tail, re.M)
        key = ",".join(i for i, _, _ in acts) + "|" + ",".join(i for i, _ in seps)
        rng = random.Random(zlib.crc32(key.encode()))
        eff, fails, sight, empty = [], [], [], []
        for _, a, obs in acts:
            true_changed = (obs.strip() != "Nothing happens.") if self.env == "alfworld" else not tc_rules.is_failure(obs)
            ch = (not true_changed) if rng.random() < FLIP else true_changed
            locs = re.findall(r"[a-z]+ \d+", a)
            eff.append({"action": a, "changed": ch, "location_after": rng.choice(locs + [None]),
                        "holding_after": rng.choice(locs + [None, "null"])})
            if not ch:
                fails.append({"action": a, "cause": "unknown", "next_action": rng.choice([None, "look"])})
            for o in revealed_objects(obs)[:3]:
                sight.append({"entity": o, "location": rng.choice(locs) if locs else "floor"})
            if locs and rng.random() < 0.2:
                empty.append(locs[0])
            if rng.random() < 0.1:  # a non-command output judged as no effect
                eff.append({"action": "think about the recipe", "changed": False})
                fails.append({"action": "think about the recipe", "cause": "unknown"})
        if rng.random() < 0.1 and acts:
            fails.append({"action": acts[0][1], "cause": "unknown"})  # failure without a matching no-effect
        out = {"effects": eff, "failures": fails, "trial_outcome": "never finished the task" if seps else None,
               "sightings": sight, "searched_empty": empty}
        return json.dumps(out), 0, 0, 0.0


def episodes(run):
    return [json.load(open(f)) for f in sorted((R / run / "episodes").glob("ep_*.json"))]


def fields(L):
    return (dict(L.fail_count), dict(L.fail_cause), dict(L.fail_resp), dict(L.initial), dict(L.current),
            list(L.searched_empty), L.invalid_count, list(L.outcomes), getattr(L, "v5_vetoed", 0),
            L.state_loc, L.state_hold, dict(getattr(L, "fail_cause_raw", {})))


def part1(env):
    spec = importlib.util.spec_from_file_location("ctm.causal._cem_ref", "/workspace/tmp/cem_ref.py",
                                                  submodule_search_locations=None)
    ref = importlib.util.module_from_spec(spec)
    ref.__package__ = "ctm.causal"
    sys.modules[spec.name] = ref  # pydantic resolves the models' annotations through sys.modules
    spec.loader.exec_module(ref)
    assert not hasattr(ref.CEMLedgerV5, "adapter"), "reference must be the pre-refactor cem.py"
    for run in ("mt140_ctm512_cem5", "mt_ood_ctm512_cem4"):
        n = diff = games = 0
        first = None
        for e in episodes(run):
            games += 1
            hdr = env.reset_to(e["gamefile"])[0]
            ms = []
            for Cls in (ref.CTMCEM5, cem.CTMCEM5):
                m = Cls(tokenizer=tok, llm=FakeLLM("alfworld"))
                m.reset(e["task"])
                m.set_room(hdr)
                ms.append(m)
            for s in e["steps"]:
                st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
                for m in ms:
                    m.add(st)
                r0, r1 = ms[0].render(512), ms[1].render(512)
                n += 1
                if r0 != r1 or fields(ms[0].ledger) != fields(ms[1].ledger):
                    diff += 1
                    first = first or (e["gamefile"], s["idx"])
        check(diff == 0, f"ALFWorld {run}: refactored v0.5 == reference at all {n} steps of {games} games"
              + (f" (first difference {first})" if first else ""))


def part2():
    tot = {}
    for ver, Cls in (("v0.4", cem.CTMCEM4TC), ("v0.5", cem.CTMCEM5TC)):
        tp = fp = fn = cause_ok = vet = inval = 0
        for e in episodes("tc60_ctm512_cem4"):
            m = Cls(tokenizer=tok, llm=FakeLLM("textcraft"))
            m.reset(e["task"])
            for s in e["steps"]:
                m.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
                m.render(512)
            m.ledger.flush()
            truth = {}
            for s in e["steps"]:
                if s["kind"] == "act" and tc_rules.is_failure(s["obs"]):
                    truth[s["text"].strip().lower()] = tc_rules.failure_cause(s["obs"])
            rec = m.ledger.fail_count
            tp += sum(1 for a in rec if a in truth)
            fp += sum(1 for a in rec if a not in truth)
            fn += sum(1 for a in truth if a not in rec)
            raw = getattr(m.ledger, "fail_cause_raw", {})
            cause_ok += sum(1 for a in rec if a in truth and raw.get(a) == truth[a])
            vet += getattr(m.ledger, "v5_vetoed", 0)
            inval += m.ledger.invalid_count
        tot[ver] = dict(tp=tp, fp=fp, fn=fn, P=tp / max(tp + fp, 1), Rc=tp / max(tp + fn, 1),
                        cause=cause_ok / max(tp, 1), vetoed=vet, invalid=inval)
        t = tot[ver]
        print(f"INFO TextCraft {ver}: failures recorded {tp + fp} (true {tp}, spurious {fp}), missed {fn}; "
              f"precision {t['P']:.3f}, recall {t['Rc']:.3f}, cause accuracy {t['cause']:.3f}; vetoed {vet}; "
              f"invalid outputs {inval}", flush=True)
    check(tot["v0.5"]["fp"] < tot["v0.4"]["fp"] and tot["v0.5"]["Rc"] >= tot["v0.4"]["Rc"] - 1e-9,
          "TextCraft v0.5: fewer spurious failures than v0.4, recall not lower")
    check(tot["v0.5"]["cause"] >= tot["v0.4"]["cause"] - 1e-9, "TextCraft v0.5: cause accuracy not lower")
    return tot


def main():
    from ctm.env import AlfredTW
    env = AlfredTW()
    part1(env)
    tot = part2()
    Path("/workspace/tmp/test_cem_adapters_tc.json").write_text(json.dumps(tot, indent=1))
    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
