"""CPU checks for CTM-lite v0 via offline replay of real mt_full30 trajectories."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.causal.oracle_alfworld import extract_edges  # noqa: E402
from ctm.eval.replay import replay  # noqa: E402
from ctm.memory.ctm_lite import LEDGER_SHARE, CTMLite  # noqa: E402
from ctm.paths import QWEN_7B  # noqa: E402

RUN = Path("/workspace/results/mt_full30")


def pick_example(trajs):
    """Prefer a 3-trial game with cross-trial supplies edges."""
    def score(t):
        cross = sum(1 for e in extract_edges(t)[0] if e["trial_src"] != e["trial_dst"])
        return (len(t["trials"]), cross)
    return max(trajs, key=score)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=512)
    ap.add_argument("--unknown-examples", type=int, default=0)
    a = ap.parse_args()
    tok = AutoTokenizer.from_pretrained(QWEN_7B)
    files = sorted((RUN / "episodes").glob("ep_*.json"))
    trajs = [json.load(open(f)) for f in files]

    # 1) Budget assertion + ledger cap over all trajectories, two budgets.
    for b in (512, 256):
        worst_r = worst_l = 0
        for t in trajs:
            mem = CTMLite(tokenizer=tok)
            mem.reset(t["task"])
            from ctm.types import Step
            for s in t["steps"]:
                mem.render(b)
                worst_r = max(worst_r, mem.last_render_tokens)
                worst_l = max(worst_l, mem.last_ledger_tokens)
                mem.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        print(f"budget {b}: all {len(trajs)} games replayed; max render {worst_r} <= {b}; "
              f"max ledger {worst_l} <= {int(LEDGER_SHARE*b)}")

    # 1b) Failure-cause distribution: per ledger entry (end of game, latest cause) and per occurrence.
    from collections import Counter
    from ctm.memory.ctm_lite import _Ledger
    from ctm.types import Step

    def kind(c):
        return "at...not at" if c.startswith("at ") else "not holding" if c.startswith("not holding") else "unknown"
    per_entry, per_occ, invalid, unknown_ex = Counter(), Counter(), 0, Counter()
    for t in trajs:
        L = _Ledger(t["task"])
        for s in t["steps"]:
            before = dict(L.fail_count)
            L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
            if s["kind"] == "act" and L.fail_count.get(s["text"], 0) > before.get(s["text"], 0):
                c = L.fail_cause[s["text"]]
                per_occ[kind(c)] += 1
                if kind(c) == "unknown":
                    unknown_ex[s["text"].split()[0] + " ..."] += 1
        for act in L.fail_count:
            per_entry[kind(L.fail_cause[act])] += 1
        invalid += L.invalid_count
    for title, c in [("per ledger entry", per_entry), ("per failure occurrence", per_occ)]:
        n = sum(c.values())
        print(f"failure causes {title} (n={n}): " +
              ", ".join(f"{k} {c[k]} ({100*c[k]/n:.0f}%)" for k in ("at...not at", "not holding", "unknown")))
    print(f"invalid non-command outputs (excluded from Failures): {invalid}")
    print(f"unknown by verb: {dict(unknown_ex.most_common())}")
    if a.unknown_examples:
        shown = 0
        for t in trajs:
            L = _Ledger(t["task"])
            prev = None
            for s in t["steps"]:
                before = dict(L.fail_count)
                L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
                if (s["kind"] == "act" and L.fail_count.get(s["text"], 0) > before.get(s["text"], 0)
                        and L.fail_cause[s["text"]] == "cause unknown" and shown < a.unknown_examples):
                    shown += 1
                    print(f"  unknown e.g.: at={L.at} holding={sorted(L.holding)} action={s['text']!r} "
                          f"prev_obs={(prev or '')[:80]!r}")
                if s["kind"] == "act":
                    prev = s["obs"]

    # 2) Render samples at T1 middle, T2 first step, T3 middle.
    t = pick_example(trajs)
    i = trajs.index(t)
    print(f"\n=== example: {files[i].stem}  {t['task_type']}  task={t['task']!r}  trials={t['trials']}")
    cross = [(e["src"], e["dst"], e["rel"], e.get("entity")) for e in extract_edges(t)[0] if e["trial_src"] != e["trial_dst"]]
    print(f"cross-trial edges: {cross[:8]}{' ...' if len(cross) > 8 else ''}")
    renders = replay(t, CTMLite, a.budget, tokenizer=tok)
    by_trial = {}
    for s in t["steps"]:
        if s["kind"] != "trial_sep":
            by_trial.setdefault(s["trial"], []).append(s["idx"])
    picks = [("T1 middle", by_trial[1][len(by_trial[1]) // 2])]
    if 2 in by_trial:
        picks.append(("T2 first step", by_trial[2][0]))
    if 3 in by_trial:
        picks.append(("T3 middle", by_trial[3][len(by_trial[3]) // 2]))
    for label, j in picks:
        r = renders[j]
        print(f"\n----- {label}: render before step {j} ({len(tok.encode(r, add_special_tokens=False))} tokens) -----")
        print(r)


if __name__ == "__main__":
    main()
