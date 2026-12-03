"""Figure 4: what the budget does relative to a no-memory retry. Paired difference in strict SR from the retry on the same games
and runs (seen: greedy, s1, s2; unseen: s1, s2), with 95% bootstrap bands over games, for CTM and the sliding window at
B = 256, 512, 1024; a window without a limit is the full history, drawn as the dotted end of the window's line (Table A11).
Source: results/{mt140,mt_ood}_{ctm,sw}{256,512,1024}*, *_full*, *_retry_nomem*."""
import matplotlib.patheffects as pe

from common import BLUE, DOUBLE, INK, NEUTRAL, ORANGE, named, paired, plt, save, style

style()


HALO = [pe.withStroke(linewidth=2.2, foreground="white")]
BUDGETS = ["256", "512", "1024"]
PANELS = (("mt140", "Seen (greedy, s1, s2)", ("greedy", "s1", "s2")), ("mt_ood", "Unseen (s1, s2)", ("s1", "s2")))
fig, axes = plt.subplots(1, 2, figsize=(DOUBLE, 2.75), sharey=True)
for ax, (split, title, seeds) in zip(axes, PANELS):
    base = named(split, "retry_nomem", seeds)
    ax.axhline(0, color=NEUTRAL, lw=1, zorder=1)
    ax.text(3.3, 0.6, "No-memory retry", color=NEUTRAL, fontsize=8.5, va="bottom", ha="right", path_effects=HALO)
    series = {}
    for pre, col, mk, off in (("sw", ORANGE, "s", -1), ("ctm", BLUE, "o", 1)):
        s = [paired(named(split, f"{pre}{b}", seeds), base) for b in BUDGETS]
        series[pre] = s
        xs = range(len(s))
        ax.fill_between(xs, [x[1] for x in s], [x[2] for x in s], color=col, alpha=0.14, lw=0, zorder=2)
        ax.plot(xs, [x[0] for x in s], color=col, marker=mk, mec="white", mew=0.6, zorder=4)
        for x, v in zip(xs, s):
            ax.annotate(f"{v[0]:+.1f}".replace("-", "−"), (x, v[0]), xytext=(0, off * 6), textcoords="offset points", ha="center",
                        va="bottom" if off > 0 else "top", fontsize=8, color=INK, path_effects=HALO, zorder=5)
    full = paired(named(split, "full", seeds), base)  # the window without a limit
    ax.fill_between([2, 3], [series["sw"][2][1], full[1]], [series["sw"][2][2], full[2]], color=ORANGE, alpha=0.08, lw=0, zorder=2)
    ax.plot([2, 3], [series["sw"][2][0], full[0]], color=ORANGE, ls=(0, (1.5, 1.5)), zorder=3)
    ax.plot(3, full[0], marker="s", mfc="white", mec=ORANGE, mew=1.1, ls="none", zorder=4)
    ax.annotate(f"{full[0]:+.1f}".replace("-", "−"), (3, full[0]), xytext=(0, -6), textcoords="offset points", ha="center", va="top",
                fontsize=8, color=INK, path_effects=HALO, zorder=5)
    ax.set_title(title, loc="left")
    ax.set_xticks([0, 1, 2, 3], ["256", "512", "1024", "no limit\n(full history)"])
    ax.set_xlim(-0.35, 3.35)
    ax.set_xlabel("Memory budget B (tokens)")
    ax.grid(axis="y")
axes[0].set_ylim(-28, 12)
axes[0].set_yticks(range(-25, 11, 5), [f"{v:+d}".replace("-", "−") if v else "0" for v in range(-25, 11, 5)])
axes[0].set_ylabel("Strict SR minus retry (pp)")
handles = [plt.Line2D([], [], color=BLUE, marker="o", mec="white", mew=0.6), plt.Line2D([], [], color=ORANGE, marker="s", mec="white", mew=0.6)]
fig.legend(handles, ["CTM (rule ledger)", "Sliding window"], loc="upper center", ncol=2, bbox_to_anchor=(0.53, 1.06))
fig.tight_layout(w_pad=1.2)
save(fig, "fig1_budget")
