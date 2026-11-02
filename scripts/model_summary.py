"""Per-model table (e.g. GLM-4-9B) -> results/<OUT> (overwritten; gate lines '- glmgate ...' are kept).

usage: model_summary.py GLM_SUMMARY.md mt140_glm   -> greedy runs <prefix>_<cfg>, McNemar vs <prefix>_{full,sw512,ctm512}
"""
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from ctm.eval.metrics import mt_summary, strict_success  # noqa: E402
from summarize_results import bootstrap_ci, load_episodes, mcnemar_p  # noqa: E402

R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
out, prefix = R / sys.argv[1], sys.argv[2]
keep = [ln for ln in (out.read_text().splitlines() if out.exists() else []) if ln.startswith("- glmgate")]
runs = {}
for d in sorted(R.glob(prefix + "_*")):
    if (d / "summary.json").exists() and not re.search(r"_t07_s\d+$", d.name):
        summ, eps = load_episodes(d)
        runs[d.name] = ([strict_success(e) for e in eps], mt_summary(eps, k=summ.get("trials", 3)))
refs = [f"{prefix}_{c}" for c in ("full", "sw512", "ctm512")]
lines = [f"# {prefix} — {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", ""] + keep + ["",
         "| run | strict SR | 95% CI | SR@1/2/3 | " + " | ".join(f"vs {r} (+/−, p)" for r in refs) + " |",
         "|" + "---|" * (4 + len(refs))]
for name, (xs, mt) in runs.items():
    lo, hi = bootstrap_ci(xs)
    cells = []
    for r in refs:
        if r == name or r not in runs:
            cells.append("-")
            continue
        p, n01, n10 = mcnemar_p(xs, runs[r][0])
        cells.append(f"+{n01}/−{n10}, {p:.3f}")
    srk = "/".join(f"{100*v:.1f}" for v in mt["SR@k"].values())
    lines.append(f"| {name} | {100*sum(xs)/len(xs):.1f} | [{100*lo:.1f}, {100*hi:.1f}] | {srk} | " + " | ".join(cells) + " |")
out.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
