"""Shared data loading and style for the draft_v2 figures (CPU only).
Run inside the ctm-pilot container: PYTHONPATH=/workspace/tools/plotlib python paper/figs/figN_*.py
Data are read from results/ (never typed in); colours: reference categorical palette, fixed slot order, validated
with the dataviz validator (light surface; contrast WARN -> every series is direct-labelled and has its own marker)."""
import re
import sys
from pathlib import Path

sys.path[:0] = ["/workspace/scripts", "/workspace/src"]
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import bootstrap_ci, load_episodes  # noqa: E402

R = Path("/workspace/results")
OUT = Path("/workspace/paper/figs")
SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
# entity -> slot, fixed for every figure (colour follows the method, never its rank)
METHOD = {"CTM (rule ledger)": 0, "Sliding window": 1, "Full history": 2, "Observation masking": 3,
          "Recursive summary": 4, "Reflexion": 5, "CTM-CEM v0.4": 6, "No-memory retry": 4,
          "CTM-CEM v0.5": 6, "CTM attempt 1, then retry": 0, "CTM + stall guard": 0}
# 11/02: the two CTM variants share CTM's hue (no new hue); they are told apart by line style and marker (VARIANT)
VARIANT = {"CTM attempt 1, then retry": (":", "h"), "CTM + stall guard": ("-.", "*")}  # 10/30: v0.5 replaces v0.4 in the main figures (never both in one); the retry takes
# the summary slot (no figure shows both) because masking and the retry now appear together


def style():
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                         "lines.linewidth": 2, "lines.markersize": 6, "savefig.dpi": 300,
                         "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb"})


def run_stats(name):
    """strict SR, bootstrap CI, env SR@1..3 (percent) of a finished run."""
    _, eps = load_episodes(R / name)
    xs = [strict_success(e) for e in eps]
    lo, hi = bootstrap_ci(xs)
    srk = [100 * sum(1 for e in eps if e["won"] and e.get("won_at_trial", 9) <= k) / len(eps) for k in (1, 2, 3)]
    return {"sr": 100 * sum(xs) / len(xs), "lo": 100 * lo, "hi": 100 * hi, "srk": srk, "n": len(eps)}


def cr_table(split):
    """Rows of results/CR60_SUMMARY.md for cr60_<split>: {config: {column: value}}."""
    txt = (R / "CR60_SUMMARY.md").read_text().split(f"## cr60_{split}")[1].split("##")[0]
    lines = [l for l in txt.splitlines() if l.startswith("|")]
    head = [h.strip() for h in lines[0].strip("|").split("|")]
    out = {}
    for l in lines[2:]:
        cells = [c.strip() for c in l.strip("|").split("|")]
        out[cells[0]] = {h: float(re.match(r"[+-]?[\d.]+", c).group()) for h, c in zip(head[1:], cells[1:])}
    return out


def save(fig, stem):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{stem}.{ext}", bbox_inches="tight")
    print("wrote", OUT / f"{stem}.png")
