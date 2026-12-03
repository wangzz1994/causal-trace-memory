"""Figure 2: two separate effects. For each method, the environment SR within attempt 1 (x) against the share of the games lost in
attempt 1 that are won in attempts 2-3 (y), mean over its runs (Table A3); grey curves are equal SR@3. Raw memories fall short
in the later attempts, the ledger and the causes gain in the first. The pools behind y differ between methods.
Source: results/{mt140,mt_ood}_<config>*."""
import matplotlib.patheffects as pe
import numpy as np

from common import BLUE, DOUBLE, GRID, INK, NEUTRAL, NEUTRAL_LIGHT, ORANGE, attempt_means, plt, save, style

style()
# label, config, colour, marker, label offset (points; seen and unseen)
RUNS = [("Full history", "full", ORANGE, "s", ((6, 0), (6, 0))),
        ("Observation masking", "om512", ORANGE, "s", ((6, 0), (6, 0))),
        ("Sliding window", "sw512", ORANGE, "s", ((6, 0), (6, 0))),
        ("Reflexion", "reflexion512", NEUTRAL, "D", ((0, -10), (6, 0))),
        ("No-memory retry", "retry_nomem", NEUTRAL, "D", ((3, -9), (-6, 0))),
        ("Budget-matched retry", "retry_sw512", NEUTRAL, "D", ((0, 9), (0, 9))),
        ("CTM-CEM v0.5", "ctm512_cem5", BLUE, "o", ((6, 3), (0, -9))),
        ("CTM", "ctm512", BLUE, "o", ((-6, -7), (-6, 1))),
        ("CTM, then retry", "ctm_then_retry", BLUE, "o", ((6, 1), (6, -3))),
        ("CTM + stall guard", "ctm512_guard", BLUE, "o", ((0, 9), (6, 2))),
        ("Window + causes", "sw512_cause", ORANGE, "P", ((0, -10), (0, 9)))]
fig, axes = plt.subplots(1, 2, figsize=(DOUBLE, 3.05), sharey=True, sharex=True)
xs = np.linspace(47, 76, 80)
for ax, split, title, si in zip(axes, ("mt140", "mt_ood"), ("Seen", "Unseen"), (0, 1)):
    for tot in (60, 70, 80):
        ax.plot(xs, 100 * (tot - xs) / (100 - xs), color=NEUTRAL_LIGHT, lw=0.7, ls=(0, (3, 2)), zorder=1)
        ax.text(47.3, 100 * (tot - 47.6) / (100 - 47.6), f"SR@3 = {tot}", fontsize=7.5, color=NEUTRAL, va="center", ha="left",
                path_effects=[pe.withStroke(linewidth=2, foreground="white")], zorder=2)
    for label, cfg, col, mk, off in RUNS:
        m = attempt_means(split, cfg)
        if m is None:
            continue
        ax.plot(m[0], m[1], marker=mk, ms=6.5 if mk == "P" else 5.5, color=col, mec="white", mew=0.5, ls="none", zorder=3)
        dx, dy = off[si]
        ha = "left" if dx > 0 else "right" if dx < 0 else "center"
        ax.annotate(label, (m[0], m[1]), xytext=(dx, dy), textcoords="offset points", fontsize=8, color=INK, va="center", ha=ha, zorder=4,
                    path_effects=[pe.withStroke(linewidth=2, foreground="white")])
    ax.set_title(title, loc="left")
    ax.set_xlabel("Environment SR within attempt 1 (%)")
    ax.set_xlim(47, 76)
    ax.set_ylim(0, 64)
    ax.grid(color=GRID)
axes[0].set_ylabel("Games lost in attempt 1, won later (%)")
fig.tight_layout(w_pad=1.6)
save(fig, "fig4_srk")
