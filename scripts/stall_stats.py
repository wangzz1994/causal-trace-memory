"""Reflective stalling per method (10/30) -> results/STALL_STATS.md (overwritten). CPU only, from logged episodes.

An attempt stalls when >= 20 of its steps are 'think' or one command is repeated >= 10 times (the definition of
scripts/ood_retry_diag.py). Only attempts 2-3 are counted: they exist only after a failed attempt 1, and they are the
attempts in which a memory carries information across attempts. Pooled over the greedy run and every T = 0.7 seed
that has finished; per method and split: number of later attempts, stalled share, and the success rate of stalled
and of non-stalled later attempts.
"""
import json
import re
from collections import Counter
from pathlib import Path

R = Path("/workspace/results")
METHODS = [("full", "Full history"), ("sw512", "Sliding window"), ("om512", "Observation masking"),
           ("reflexion512", "Reflexion"), ("retry_nomem", "No-memory retry"), ("retry_sw512", "Budget-matched retry"), ("ctm512", "CTM (rule ledger)"),
           ("ctm512_cem5", "CTM-CEM v0.5"), ("ctm_then_retry", "CTM attempt 1, then retry"),
           ("ctm512_guard", "CTM + stall guard"), ("ctm512_maskcause", "CTM, causes masked"),
           ("sw512_cause", "Sliding window + inlined causes"),  # 11/04: C020 / C025 runs
           ("swcause_then_retry", "Window + causes attempt 1, then retry")]  # 11/04: C034
SPLITS = [("mt140", "seen"), ("mt_ood", "unseen")]


def stalled(e, trial, think=20, rep=10):
    st = [s for s in e["steps"] if s.get("trial") == trial and s["kind"] != "trial_sep"]
    top = Counter(s["text"] for s in st if s["kind"] == "act").most_common(1)
    return sum(s["kind"] == "think" for s in st) >= think or bool(top and top[0][1] >= rep)


def sens():
    """--sens (10/30, review A13): stalled share of attempts 2-3 and success of stalled attempts for think
    thresholds {10, 20, 30} x repetition thresholds {5, 10, 15}, seen + unseen pooled -> results/STALL_SENS.md."""
    grid = [(t, r) for t in (10, 20, 30) for r in (5, 10, 15)]
    rows = ["# Stall threshold sensitivity (auto: scripts/stall_stats.py --sens)", "",
            "Cell: stalled % of attempts 2-3 / success % of stalled attempts; seen + unseen, greedy + T = 0.7 seeds.", "",
            "| method | " + " | ".join(f"think {t}, rep {r}" for t, r in grid) + " |", "|---|" + "---|" * len(grid)]
    for cfg, label in METHODS:
        eps = []
        for split, _ in SPLITS:
            for name in runs(split, cfg):
                eps += [json.load(open(f)) for f in sorted((R / name / "episodes").glob("ep_*.json"))]
        if not eps:
            continue
        cells = []
        for t, r in grid:
            n = s_ = w = 0
            for e in eps:
                for tr in e["trials"][1:]:
                    n += 1
                    if stalled(e, tr["trial"], t, r):
                        s_ += 1
                        w += bool(tr["won"])
            cells.append(f"{100 * s_ / max(n, 1):.1f} / {100 * w / max(s_, 1):.1f}")
        rows.append(f"| {label} | " + " | ".join(cells) + " |")
    (R / "STALL_SENS.md").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))


def runs(split, cfg):
    base = f"{split}_{cfg}"
    out = [base] if (R / base / "episodes").is_dir() else []  # release: trajectories ship separately
    pat = re.compile(rf"^{re.escape(base)}_t07_s(\d+)$")
    return out + sorted((d.name for d in R.iterdir() if pat.match(d.name) and (d / "episodes").is_dir()),
                        key=lambda n: int(n.rsplit("_s", 1)[1]))


def stats(names):
    n = st = st_won = ok_won = 0
    for name in names:
        for f in sorted((R / name / "episodes").glob("ep_*.json")):
            e = json.load(open(f))
            for t in e["trials"][1:]:
                s = stalled(e, t["trial"])
                n, st = n + 1, st + s
                st_won += s and bool(t["won"])
                ok_won += (not s) and bool(t["won"])
    return n, st, st_won, ok_won


def main():
    rows = ["# Reflective stalling, attempts 2-3 (auto: scripts/stall_stats.py)", "",
            "Stalled attempt: >= 20 'think' steps or one command repeated >= 10 times. Pooled over the greedy run and "
            "every finished T = 0.7 seed.", "",
            "| method | split | runs | attempts 2-3 | stalled (%) | success when stalled | success otherwise |",
            "|---|---|---|---|---|---|---|"]
    for cfg, label in METHODS:
        for split, sp in SPLITS:
            names = runs(split, cfg)
            if not names:
                continue
            n, st, sw, ow = stats(names)
            rows.append(f"| {label} | {sp} | {', '.join(x.replace(f'{split}_{cfg}', 'greedy').replace('greedy_t07_', '') for x in names)} "
                        f"| {n} | {st} ({100 * st / max(n, 1):.1f}) | {100 * sw / max(st, 1):.1f} | "
                        f"{100 * ow / max(n - st, 1):.1f} |")
    (R / "STALL_STATS.md").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    import sys
    sens() if "--sens" in sys.argv else main()
