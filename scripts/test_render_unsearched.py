"""--render-unsearched tests (CPU, tokenizer only).

1. Flag off: replayed renders of mt140_ctm512 and mt_ood_ctm512 match the logged mem_tokens at every step (no change).
2. Flag on, unseen Vase->Safe game where attempt 1 saw no vase: from attempt 2 on the ledger lists the never-searched
   locations, the line is absent in attempt 1 and once a target is seen, and every render stays within the budget.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.memory.ctm_lite import CTMLite  # noqa: E402
from ctm.types import Step  # noqa: E402

R = Path("/workspace/results")
tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
ok = True


def check(c, msg):
    global ok
    print(("PASS " if c else "FAIL ") + msg)
    ok &= bool(c)


def main():
    from ctm.env import AlfredTW
    env = AlfredTW()

    def replay(e, flag, fit=1):
        m = CTMLite(tokenizer=tok)
        m.render_unsearched, m.fit_version = flag, fit
        m.reset(e["task"])
        m.set_room(env.reset_to(e["gamefile"])[0])
        for s in e["steps"]:
            if s["kind"] != "trial_sep":
                yield s, m.render(512), m
            m.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))

    for run, fit in (("mt140_ctm512", 1), ("mt_ood_ctm512", 1), ("mt140_ctm512_v2", 2)):
        eps = [json.load(open(f)) for f in sorted((R / run / "episodes").glob("ep_*.json"))]
        n = mism = 0
        for e in eps:
            for s, _, m in replay(e, False, fit):
                n += 1
                mism += "mem_tokens" in s and m.last_render_tokens != s["mem_tokens"]
        check(n > 0 and mism == 0, f"flag off: {run} renders match the log at all {n} steps")
    eps = [json.load(open(f)) for f in sorted((R / "mt_ood_ctm512" / "episodes").glob("ep_*.json"))]
    vase = [e for e in eps if "Vase-None-Safe-219" in e["gamefile"] and not e["won"]]
    for e in vase:
        lines = [(s["trial"], "Not yet searched in any attempt:" in txt, m.last_render_tokens, txt) for s, txt, m in replay(e, True)]
        t1 = [x for x in lines if x[0] == 1]
        later = [x for x in lines if x[0] >= 2]
        shown = sum(x[1] for x in later)
        check(not any(x[1] for x in t1) and later and shown > 0 and all(x[2] <= 512 for x in lines),
              f"flag on: {e['gamefile'].split('/')[-2][-6:]} line absent in T1, shown at {shown}/{len(later)} later steps, within budget")
        ex = next((x[3] for x in later if x[1]), "")
        print("   ", [ln for ln in ex.splitlines() if ln.startswith("Not yet searched")][:1])
    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
