"""Figure 5: Causal Recall on short edges (2-5 steps) and on long edges (> 15 steps), one row per memory, seen and unseen panels.
All memories are alike on short edges; on long ones the ledgers and the full history keep nearly everything and the others lose it.
The 6-15 bucket is omitted (19 and 27 probes). Source: results/CR60_SUMMARY.md (cr60neg tables; 60 games per split, B = 512)."""
from common import BLUE, DOUBLE, INK, NEUTRAL, NEUTRAL_LIGHT, cr_table, plt, save, style

style()
CFG = [("ctm512", "CTM (rule ledger)", BLUE), ("ctm512_cem5", "CTM-CEM v0.5", BLUE), ("full", "Full history", NEUTRAL),
       ("om512", "Observation masking", NEUTRAL), ("sw512", "Sliding window", NEUTRAL), ("rs512", "Recursive summary", NEUTRAL),
       ("reflexion512", "Reflexion", NEUTRAL), ("empty", "Empty (control)", NEUTRAL_LIGHT)]
fig, axes = plt.subplots(1, 2, figsize=(DOUBLE, 2.35), sharey=True, sharex=True)
y = list(range(len(CFG)))[::-1]
for ax, split, title in zip(axes, ("mt140", "mt_ood"), ("Seen", "Unseen")):
    t = cr_table(split)
    for yi, (cfg, _, col) in zip(y, CFG):
        a, c = t[cfg]["d 2-5"], t[cfg]["d >15"]
        ax.annotate("", xy=(c, yi), xytext=(a, yi), zorder=1,
                    arrowprops=dict(arrowstyle="-", color=col, lw=1.3, shrinkA=0, shrinkB=0, alpha=0.55))
        ax.plot(a, yi, marker="o", ms=5, mfc="white", mec=col, mew=1, ls="none", zorder=3)
        ax.plot(c, yi, marker="o", ms=5.5, mfc=col, mec="white", mew=0.5, ls="none", zorder=4)
        ax.text(116, yi, f"{a:.0f}", va="center", ha="right", fontsize=8, color=NEUTRAL)
        ax.text(131, yi, f"{c:.0f}", va="center", ha="right", fontsize=8, color=INK, fontweight="bold" if col == BLUE else "normal")
    ax.text(116, len(CFG) - 0.4, "2–5", va="bottom", ha="right", fontsize=8, color=NEUTRAL)
    ax.text(131, len(CFG) - 0.4, "> 15", va="bottom", ha="right", fontsize=8, color=INK)
    ax.set_title(title, loc="left")
    ax.set_xlabel("Causal Recall (%)", x=0.39)
    ax.set_xlim(-3, 132)
    ax.set_ylim(-0.6, len(CFG) - 0.45)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.spines["bottom"].set_bounds(-3, 103)
    ax.grid(axis="x")
axes[0].set_yticks(y, [n for _, n, _ in CFG])
handles = [plt.Line2D([], [], marker="o", ms=5, mfc="white", mec=NEUTRAL, mew=1, ls="none", label="Edges of 2–5 steps"),
           plt.Line2D([], [], marker="o", ms=5.5, mfc=NEUTRAL, mec="white", mew=0.5, ls="none", label="Edges of > 15 steps")]
fig.legend(handles=handles, loc="upper center", ncol=2, bbox_to_anchor=(0.57, 1.08))
fig.tight_layout(w_pad=1.0)
save(fig, "fig2_cr_distance")
