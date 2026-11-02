"""How often the ALFWorld ledger exceeds the 45% cap, i.e. where --ledger-fit v2 would render differently (CPU).

Rule-ledger runs are replayed exactly (validated against the logged mem_tokens). CEM runs cannot be replayed
without the extractor's outputs (not logged), so they are approximated by replaying their trajectories through the
rule ledger (marked 'proxy').
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.memory.ctm_lite import LEDGER_SHARE, CTMLite  # noqa: E402
from ctm.types import Step  # noqa: E402

R = Path("/workspace/results")
BUDGET = 512
CAP = int(LEDGER_SHARE * BUDGET)
RUNS = [("mt140_ctm512", "exact"), ("mt_ood_ctm512", "exact"), ("mt140_ctm512_t07_s1", "exact"),
        ("mt140_ctm512_t07_s2", "exact"), ("mt_ood_ctm512_t07_s1", "exact"), ("mt_ood_ctm512_t07_s2", "exact"),
        ("mt140_ctm512_cem4", "proxy"), ("mt_ood_ctm512_cem4", "proxy")]


def stats(name, tok, env):
    eps = [json.load(open(f)) for f in sorted((R / name / "episodes").glob("ep_*.json"))]
    n = over = differ = mism = 0
    games = set()
    for e in eps:
        a, b = CTMLite(tokenizer=tok), CTMLite(tokenizer=tok)
        b.fit_version = 2
        hdr = env.reset_to(e["gamefile"])[0]
        for m in (a, b):
            m.reset(e["task"])
            m.set_room(hdr)
        for s in e["steps"]:
            st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
            if s["kind"] != "trial_sep":
                t1, t2 = a.render(BUDGET), b.render(BUDGET)
                n += 1
                over += a.count_tokens(a.ledger.text()) > CAP
                if t1 != t2:
                    differ += 1
                    games.add(e["gamefile"])
                if "mem_tokens" in s and a.last_render_tokens != s["mem_tokens"]:
                    mism += 1
            a.add(st)
            b.add(st)
    return {"run": name, "games": len(eps), "steps": n, "over_cap": over, "differ": differ,
            "games_differ": len(games), "mem_mismatch": mism}


def main():
    from ctm.env import AlfredTW
    tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
    env = AlfredTW()
    out = ["| run | replay | games | steps | ledger over the cap (v1 trims) | v2 render differs | games with any difference | replay mem_tokens mismatches |",
           "|---|---|---|---|---|---|---|---|"]
    for name, kind in RUNS:
        if not (R / name / "episodes").exists():
            continue
        r = stats(name, tok, env)
        out.append(f"| {name} | {kind} | {r['games']} | {r['steps']} | {r['over_cap']} ({100*r['over_cap']/r['steps']:.2f}%) | "
                   f"{r['differ']} ({100*r['differ']/r['steps']:.2f}%) | {r['games_differ']} | "
                   f"{r['mem_mismatch'] if kind == 'exact' else 'n/a'} |")
        print(out[-1], flush=True)
    Path("/workspace/tmp/alf_truncation_stats.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
