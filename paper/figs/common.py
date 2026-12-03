"""Shared data loading and style for the paper figures (CPU only). Run from any directory with matplotlib installed:
python paper/figs/figN_*.py. The repository root is taken from $CTM_ROOT, else from this file's location. Data are read
from results/ and never typed in. Colours: CTM blue and sliding window orange (validated with the dataviz validator),
neutrals for references, one blue ramp for ordered quantities. Every series is also identified by a label or a marker."""
import os
import random
import re
import sys
from pathlib import Path

W = Path(os.environ.get("CTM_ROOT", Path(__file__).resolve().parents[2]))
sys.path[:0] = [str(W / "scripts"), str(W / "src")]
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import bootstrap_ci, load_episodes  # noqa: E402

R = W / "results"
OUT = Path(__file__).resolve().parent
BLUE, ORANGE = "#2a78d6", "#eb6834"
BLUE_DARK, BLUE_MID, BLUE_LIGHT = "#1c5cab", "#6ba3e6", "#bdd6f4"
NEUTRAL, NEUTRAL_LIGHT = "#6f6e6a", "#c4c3be"
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e8e7e3", "#ffffff"
DOUBLE, SINGLE = 7.0, 3.5  # column widths of the target journals, inches


def style():
    plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "pdf.fonttype": 42, "font.size": 9,
                         "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.labelsize": 9, "xtick.labelsize": 8.5,
                         "ytick.labelsize": 9, "legend.fontsize": 8.5, "axes.edgecolor": NEUTRAL, "axes.labelcolor": INK,
                         "axes.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK, "xtick.major.width": 0.6,
                         "ytick.major.width": 0, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
                         "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True, "lines.linewidth": 1.5,
                         "lines.markersize": 5, "savefig.dpi": 300, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
                         "legend.frameon": False})


def run_names(split, cfg):
    """Finished runs of a configuration: the greedy run first, then the T = 0.7 seeds."""
    base = f"{split}_{cfg}"
    pat = re.compile(rf"^{re.escape(base)}_t07_s(\d+)$")
    out = [base] if (R / base / "summary.json").exists() else []
    seeds = [d.name for d in R.iterdir() if pat.match(d.name) and (d / "summary.json").exists()]
    return out + sorted(seeds, key=lambda n: int(n.rsplit("_s", 1)[1]))


def named(split, cfg, seeds):
    """The runs of a configuration for seeds such as ('greedy', 's1')."""
    return [f"{split}_{cfg}" if s == "greedy" else f"{split}_{cfg}_t07_{s}" for s in seeds]


def clustered(names):
    """Mean strict SR over runs with a game-clustered 95% bootstrap CI (2000 resamples, seed 0), percent."""
    by = {}
    for run in names:
        _, eps = load_episodes(R / run)
        for e in eps:
            by.setdefault(e["gamefile"], []).append(int(strict_success(e)))
    games = sorted(by)
    rng = random.Random(0)
    bs = sorted(sum(sum(by[g]) for g in s) / sum(len(by[g]) for g in s)
                for s in ([rng.choice(games) for _ in games] for _ in range(2000)))
    sr = sum(sum(v) for v in by.values()) / sum(len(v) for v in by.values())
    return {"sr": 100 * sr, "lo": 100 * bs[50], "hi": 100 * bs[1949]}


def srk_mean(split, cfg):
    """Environment SR within k = 1, 2, 3 attempts, mean over the runs of a configuration (percent), and the run count."""
    names = run_names(split, cfg)
    per = []
    for run in names:
        _, eps = load_episodes(R / run)
        per.append([100 * sum(1 for e in eps if e["won"] and e.get("won_at_trial", 9) <= k) / len(eps) for k in (1, 2, 3)])
    return ([sum(p[k] for p in per) / len(per) for k in range(3)], len(names)) if per else (None, 0)


def outcomes(run):
    """{gamefile: strict success} of one finished run."""
    _, eps = load_episodes(R / run)
    return {e["gamefile"]: int(strict_success(e)) for e in eps}


def paired(a_runs, b_runs):
    """Mean paired difference A - B in pp and the bootstrap CI over games of scripts/pooled_test.py (2000 resamples, seed 0)."""
    by = {}
    for ra, rb in zip(a_runs, b_runs):
        oa, ob = outcomes(ra), outcomes(rb)
        for g in sorted(oa.keys() & ob.keys()):
            by.setdefault(g, []).append(oa[g] - ob[g])
    games = list(by)
    rng = random.Random(0)
    stats = []
    for _ in range(2000):
        tot = cnt = 0
        for g in (rng.choice(games) for _ in games):
            tot += sum(by[g])
            cnt += len(by[g])
        stats.append(tot / cnt)
    stats.sort()
    return 100 * sum(map(sum, by.values())) / sum(map(len, by.values())), 100 * stats[50], 100 * stats[1949]


def attempt_means(split, cfg):
    """Mean over runs of env SR@1 and of the share of games lost in attempt 1 that are won later (Table A3), with SR@3 and the run count."""
    sr1, rec, sr3 = [], [], []
    names = run_names(split, cfg)
    for run in names:
        _, eps = load_episodes(R / run)
        won1 = sum(1 for e in eps if e["won"] and e.get("won_at_trial", 9) == 1)
        won = sum(1 for e in eps if e["won"])
        sr1.append(100 * won1 / len(eps))
        sr3.append(100 * won / len(eps))
        rec.append(100 * (won - won1) / max(len(eps) - won1, 1))
    return (sum(sr1) / len(sr1), sum(rec) / len(rec), sum(sr3) / len(sr3), len(names)) if names else None


def pp(v):
    """A signed value with a true minus sign."""
    return f"{v:+.1f}".replace("-", "−")


def run_stats(name):
    """Strict SR, bootstrap CI and env SR@1..3 (percent) of one finished run."""
    _, eps = load_episodes(R / name)
    xs = [strict_success(e) for e in eps]
    lo, hi = bootstrap_ci(xs)
    srk = [100 * sum(1 for e in eps if e["won"] and e.get("won_at_trial", 9) <= k) / len(eps) for k in (1, 2, 3)]
    return {"sr": 100 * sum(xs) / len(xs), "lo": 100 * lo, "hi": 100 * hi, "srk": srk, "n": len(eps)}


def cr_table(split, run="cr60neg"):
    """Rows of results/CR60_SUMMARY.md for <run>_<split>: {config: {column: value}}. cr60neg has the CEM v0.5 row."""
    txt = (R / "CR60_SUMMARY.md").read_text(encoding="utf-8").split(f"## {run}_{split}")[1].split("##")[0]
    lines = [l for l in txt.splitlines() if l.startswith("|")]
    head = [h.strip() for h in lines[0].strip("|").split("|")]
    out = {}
    for l in lines[2:]:
        cells = [c.strip() for c in l.strip("|").split("|")]
        if not re.match(r"[+-]?[\d.]+", cells[1]) or len(cells) != len(head):
            break  # the negative-probe table follows the positive one
        out[cells[0]] = {h: float(re.match(r"[+-]?[\d.]+", c).group()) for h, c in zip(head[1:], cells[1:])}
    return out


def save(fig, stem):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{stem}.{ext}", bbox_inches="tight", pad_inches=0.03)
    print("wrote", OUT / f"{stem}.png")
