"""Exact McNemar of each stall-guard development run against CTM v1 on the 140 development games (11/02, review v4
review C016b) -> results/B5_DEV_MCNEMAR.md. Strict success, paired by game; CPU only."""
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src"); sys.path.insert(0, "/workspace/scripts")
from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import load_episodes, mcnemar_p  # noqa: E402

R = Path("/workspace/results")
NAME = {"G1_t10r6": "G1, T_think = 10, T_rep = 6", "G1_t6r4": "G1, T_think = 6, T_rep = 4",
        "G2_t10r6": "G2, T_think = 10, T_rep = 6", "G2_t6r4": "G2, T_think = 6, T_rep = 4 (selected)"}


def outcomes(run):
    _, eps = load_episodes(R / run)
    return {e["gamefile"]: int(strict_success(e)) for e in eps}


def main():
    base = outcomes("alf_dev140_ctm512_v1")
    rows = ["| configuration | strict SR | vs. CTM v1 (+/−) | exact McNemar p |", "|---|---|---|---|"]
    for k, label in NAME.items():
        o = outcomes(f"alf_dev140_guard_{k}")
        g = sorted(o.keys() & base.keys())
        w = sum(o[x] > base[x] for x in g)
        l = sum(o[x] < base[x] for x in g)
        rows.append(f"| {label} | {100 * sum(o[x] for x in g) / len(g):.1f} | +{w}/−{l} | {mcnemar_p([o[x] for x in g], [base[x] for x in g])[0]:.2f} |")
    txt = "# Stall guard dev runs vs CTM v1, exact McNemar (scripts/b5_dev_mcnemar.py)\n\n" + "\n".join(rows) + "\n"
    (R / "B5_DEV_MCNEMAR.md").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
