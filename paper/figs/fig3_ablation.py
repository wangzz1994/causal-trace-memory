"""Figure 3: ablation of ledger sections (140 seen games, B=512), on the same three decoding runs as Table 5 (greedy,
s1, s2): mean strict SR over the runs with a 95% bootstrap CI over games (all runs of a game resampled together;
2000 resamples, seed 0), horizontal bars; the sliding window on the same runs as reference.
Source: results/mt140_ctm512{,_no_sightings,_no_searched,_no_failures,_no_outcomes,_only_failures}{,_t07_s1,_t07_s2}."""
import random

from common import INK, INK2, R, SLOTS, load_episodes, plt, save, strict_success, style

style()
V = [("Full CTM ledger", "mt140_ctm512"), ("− sightings", "mt140_ctm512_no_sightings"),
     ("− searched-empty", "mt140_ctm512_no_searched"), ("− failures + causes", "mt140_ctm512_no_failures"),
     ("− attempt outcomes", "mt140_ctm512_no_outcomes"), ("Failures only", "mt140_ctm512_only_failures")]


def stats3(base):
    """Mean strict SR over greedy, s1, s2 and a game-clustered bootstrap CI (percent)."""
    by = {}
    for run in (base, base + "_t07_s1", base + "_t07_s2"):
        _, eps = load_episodes(R / run)
        for e in eps:
            by.setdefault(e["gamefile"], []).append(int(strict_success(e)))
    games = sorted(by)
    rng = random.Random(0)
    bs = sorted(sum(sum(by[g]) for g in s) / sum(len(by[g]) for g in s)
                for s in ([rng.choice(games) for _ in games] for _ in range(2000)))
    sr = sum(sum(v) for v in by.values()) / sum(len(v) for v in by.values())
    return {"sr": 100 * sr, "lo": 100 * bs[50], "hi": 100 * bs[1949]}


s = [stats3(r) for _, r in V]
fig, ax = plt.subplots(figsize=(3.6, 2.6))
y = list(range(len(V)))[::-1]
ax.barh(y, [x["sr"] for x in s], height=0.55, color=SLOTS[0], edgecolor="#fcfcfb", linewidth=2)
ax.errorbar([x["sr"] for x in s], y, xerr=[[x["sr"] - x["lo"] for x in s], [x["hi"] - x["sr"] for x in s]],
            fmt="none", ecolor=INK2, capsize=3, lw=1)
for yi, x in zip(y, s):
    ax.annotate(f"{x['sr']:.1f}", (x["hi"], yi), xytext=(4, 0), textcoords="offset points", va="center", color=INK, fontsize=8)
sw = stats3("mt140_sw512")["sr"]
ax.axvline(sw, color=INK2, lw=1, ls="--")
ax.annotate(f"Sliding window ({sw:.1f})", (sw, len(V) - 0.45), xytext=(-4, 0), textcoords="offset points",
            ha="right", color=INK2, fontsize=7)
ax.set_yticks(y, [v for v, _ in V])
ax.set_xlim(50, 95)
ax.set_xlabel("Strict SR (%), greedy + s1 + s2")
ax.grid(axis="y", visible=False)
save(fig, "fig3_ablation")
