"""Within- vs cross-attempt effects (10/30, review C002) -> results/ATTEMPT_STATS.md (overwritten). CPU only.

Per method, split and decoding run: env SR@1, SR@2, SR@3 (won within the first k attempts) and the conditional success
of the later attempts, P(won in attempt 2 or 3 | attempt 1 failed). SR@1 measures how a memory helps inside the first
attempt (the ledger of the current attempt); the conditional rate measures what it adds across attempts. The last
column pools all runs of the method and split (mean over runs).
"""
import json
import re
import statistics as st
from pathlib import Path

R = Path("/workspace/results")
METHODS = [("retry_nomem", "No-memory retry"), ("sw512", "Sliding window"), ("reflexion512", "Reflexion"),
           ("ctm512", "CTM (rule ledger)"), ("ctm_then_retry", "CTM attempt 1, then retry"),
           ("ctm512_maskcause", "CTM, causes masked"), ("sw512_cause", "Sliding window + inlined causes"),
           ("swcause_then_retry", "Window + causes attempt 1, then retry")]  # 11/04: C025 / C034
SPLITS = [("mt140", "seen"), ("mt_ood", "unseen")]


def runs(split, cfg):
    base = f"{split}_{cfg}"
    out = [base] if (R / base / "episodes").is_dir() else []
    pat = re.compile(rf"^{re.escape(base)}_t07_s(\d+)$")
    return out + sorted((d.name for d in R.iterdir() if pat.match(d.name) and (d / "episodes").is_dir()),
                        key=lambda n: int(n.rsplit("_s", 1)[1]))


def stats(name):
    eps = json.load(open(R / name / "summary.json"))["episodes"]
    wt = [e.get("won_at_trial") for e in eps]
    n = len(wt)
    sr = [100 * sum(1 for w in wt if w and w <= k) / n for k in (1, 2, 3)]
    failed1 = [w for w in wt if w != 1]
    cond = 100 * sum(1 for w in failed1 if w in (2, 3)) / len(failed1) if failed1 else float("nan")
    return sr, cond, len(failed1)


def main():
    rows = ["# Within- vs cross-attempt effects (auto: scripts/attempt_stats.py)", "",
            "env SR@k = won within the first k attempts; P(2-3 | 1 failed) = share of games failed in attempt 1 that are won "
            "in attempt 2 or 3. Mean over runs in the last row of each block.", "",
            "| method | split | run | SR@1 | SR@2 | SR@3 | games failed in attempt 1 | P(won in 2–3 \\| 1 failed) |",
            "|---|---|---|---|---|---|---|---|"]
    for cfg, label in METHODS:
        for split, sp in SPLITS:
            names = runs(split, cfg)
            if not names:
                continue
            acc = []
            for nm in names:
                sr, cond, nf = stats(nm)
                acc.append(sr + [cond])
                tag = "greedy" if nm == f"{split}_{cfg}" else nm.rsplit("_", 1)[1]
                rows.append(f"| {label} | {sp} | {tag} | {sr[0]:.1f} | {sr[1]:.1f} | {sr[2]:.1f} | {nf} | {cond:.1f} |")
            m = [st.mean(x[i] for x in acc) for i in range(4)]
            rows.append(f"| {label} | {sp} | **mean of {len(acc)}** | {m[0]:.1f} | {m[1]:.1f} | {m[2]:.1f} | | {m[3]:.1f} |")
    (R / "ATTEMPT_STATS.md").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
