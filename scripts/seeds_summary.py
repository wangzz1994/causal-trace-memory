"""Seed robustness table -> results/SEEDS_SUMMARY.md (overwritten on every call).

Groups run dirs named <base> (greedy) and <base>_t07_s<N> (T=0.7, seed N), e.g. mt140_ctm512 + mt140_ctm512_t07_s1.
Reports strict SR per run, mean±std over the sampled seeds, and mean±std over greedy + sampled seeds.
"""
import os
import re
import statistics as st
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import load_episodes  # noqa: E402

R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
PAT = re.compile(r"^(mt140|mt_ood)_(.+?)(?:_t07_s(\d+))?$")


def sr(d):
    _, eps = load_episodes(d)
    return 100 * sum(strict_success(e) for e in eps) / len(eps), len(eps)


def ms(xs):
    if not xs:
        return "-"
    return f"{st.mean(xs):.1f} ± {st.stdev(xs):.1f}" if len(xs) > 1 else f"{xs[0]:.1f}"


def main():
    groups = defaultdict(dict)  # base -> {seed or None: (sr, n)}
    for d in sorted(R.iterdir()):
        m = PAT.match(d.name)
        if not m or not (d / "episodes").is_dir():
            continue
        try:
            groups[f"{m.group(1)}_{m.group(2)}"][int(m.group(3)) if m.group(3) else None] = sr(d)
        except Exception as e:  # noqa: BLE001
            print(f"skip {d.name}: {e}")
    lines = [f"# Seed robustness (strict SR %, T=0.7 runs vs greedy) — {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}",
             "", "| run | greedy | sampled seeds | mean±std (seeds) | mean±std (greedy+seeds) | games |",
             "|---|---|---|---|---|---|"]
    for base, runs in sorted(groups.items()):
        seeds = sorted(k for k in runs if k is not None)
        if not seeds:
            continue
        g = runs.get(None)
        xs = [runs[k][0] for k in seeds]
        cells = ", ".join(f"s{k} {runs[k][0]:.1f}" for k in seeds)
        allx = ([g[0]] if g else []) + xs
        lines.append(f"| {base} | {g[0]:.1f} |" if g else f"| {base} | - |")
        lines[-1] += f" {cells} | {ms(xs)} | {ms(allx)} | {runs[seeds[0]][1]} |"
    (R / "SEEDS_SUMMARY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    try:  # pooled CMH test across seeds -> POOLED_SUMMARY.md (refreshed after every seed run)
        import pooled_test
        pooled_test.main()
    except Exception as e:  # noqa: BLE001
        print(f"pooled_test failed: {e!r}")


if __name__ == "__main__":
    main()
