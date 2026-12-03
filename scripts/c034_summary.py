"""C034 per-configuration attempt table (docs/protocols/10; paper Table A10) -> results/C034_ATTEMPTS.md. CPU.

Definitions of scripts/attempt_stats.py: env SR@1 = won in attempt 1; games failed in attempt 1; P(won in 2-3 | 1
failed) = share of those won in attempt 2 or 3. Greedy, s1, s2 only (the seeds every C034 configuration has), per run
and as the mean of the three runs.
"""
import statistics as st
import sys

sys.path.insert(0, "/workspace/scripts")
from attempt_stats import R, stats  # noqa: E402

CFGS = ["sw512_cause", "ctm512_maskcause", "swcause_then_retry", "ctm512", "sw512", "retry_nomem", "retry_sw512",
        "ctm_then_retry"]
SEEDS = [("greedy", ""), ("s1", "_t07_s1"), ("s2", "_t07_s2")]


def main():
    rows = ["# C034: attempt-1 success and later attempts (auto: scripts/c034_summary.py)", "",
            "env SR@1 = won in attempt 1; failed@1 = games failed in attempt 1; P(2–3 | 1 failed) = share of those won in "
            "attempt 2 or 3 (scripts/attempt_stats.py). Seeds greedy, s1, s2; last row of a block = mean of the runs.", "",
            "| config | split | run | env SR@1 | env SR@3 | failed@1 | P(won in 2–3 \\| 1 failed) |", "|---|---|---|---|---|---|---|"]
    for cfg in CFGS:
        for split, sp in (("mt140", "seen"), ("mt_ood", "unseen")):
            acc = []
            for tag, sfx in SEEDS:
                name = f"{split}_{cfg}{sfx}"
                if not (R / name / "summary.json").exists():
                    continue
                sr, cond, nf = stats(name)
                acc.append((sr[0], sr[2], nf, cond))
                rows.append(f"| {cfg} | {sp} | {tag} | {sr[0]:.1f} | {sr[2]:.1f} | {nf} | {cond:.1f} |")
            if len(acc) > 1:
                m = [st.mean(a[i] for a in acc) for i in range(4)]
                rows.append(f"| {cfg} | {sp} | **mean of {len(acc)}** | {m[0]:.1f} | {m[1]:.1f} | {m[2]:.1f} | {m[3]:.1f} |")
    (R / "C034_ATTEMPTS.md").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
