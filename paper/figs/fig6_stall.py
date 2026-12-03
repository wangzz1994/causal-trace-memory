"""Figure 6: reflective stalling, the share of attempts 2-3 that stall (>= 20 'think' steps or one command repeated >= 10
times), grouped by what the later attempts show, seen and unseen, pooled over the greedy run and the T = 0.7 seeds.
The stall guard fires before these thresholds, so its low share is partly mechanical (Section 7.8).
Source: results/STALL_STATS.md (scripts/stall_stats.py)."""
from common import BLUE, DOUBLE, GRID, INK, NEUTRAL, NEUTRAL_LIGHT, R, plt, save, style

style()
rows = [[c.strip() for c in l.strip("|").split("|")] for l in (R / "STALL_STATS.md").read_text(encoding="utf-8").splitlines()
        if l.startswith("| ") and not l.startswith("| method")]
share = {(r[0], r[1]): float(r[4].split("(")[1].rstrip(")")) for r in rows}
GROUPS = [("Later attempts start afresh", NEUTRAL, ["CTM attempt 1, then retry", "Window + causes attempt 1, then retry", "Budget-matched retry", "No-memory retry"]),
          ("Later attempts show the earlier attempt", BLUE,
           ["Reflexion", "Sliding window + inlined causes", "CTM-CEM v0.5", "CTM (rule ledger)", "Observation masking", "Sliding window",
            "CTM, causes masked", "Full history"]),
          ("Stall guard (fires early)", BLUE, ["CTM + stall guard"])]
assert {r[0] for r in rows} == {m for _, _, ms in GROUPS for m in ms}
fig, ax = plt.subplots(figsize=(DOUBLE * 0.84, 3.3))
y, ticks, labels = 0, [], []
for gi, (group, col, methods) in enumerate(GROUPS):
    if gi:
        y -= 0.4
    ax.text(-0.02, y, group, transform=ax.get_yaxis_transform(), ha="right", va="center", fontweight="bold", fontsize=9)
    y -= 1
    for m in methods:
        vals = [share.get((m, "seen")), share.get((m, "unseen"))]
        have = [v for v in vals if v is not None]
        ax.plot([min(have), max(have)], [y, y], color=col, lw=1.3, alpha=0.5, zorder=2, solid_capstyle="round")
        ax.plot(vals[0], y, marker="o", ms=5.5, mfc=col, mec="white", mew=0.5, ls="none", zorder=4)
        if vals[1] is not None:
            ax.plot(vals[1], y, marker="o", ms=5, mfc="white", mec=col, mew=1, ls="none", zorder=3)
        ax.text(1.03, y, f"{vals[0]:.1f}", transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=8, color=INK)
        ax.text(1.15, y, f"{vals[1]:.1f}" if vals[1] is not None else "—", transform=ax.get_yaxis_transform(), va="center", ha="left",
                fontsize=8, color=INK if vals[1] is not None else NEUTRAL)
        ticks.append(y)
        labels.append(m)
        y -= 1
ax.text(1.03, 0.45, "Seen", transform=ax.get_yaxis_transform(), ha="left", va="bottom", fontsize=8.5)
ax.text(1.15, 0.45, "Unseen", transform=ax.get_yaxis_transform(), ha="left", va="bottom", fontsize=8.5)
ax.set_yticks(ticks, labels)
ax.set_ylim(y + 0.4, 0.4)
ax.set_xlim(0, 85)
ax.set_xlabel("Stalled later attempts (%)")
ax.grid(axis="x", color=GRID)
handles = [plt.Line2D([], [], marker="o", ms=5.5, mfc=NEUTRAL, mec="white", mew=0.5, ls="none", label="Seen"),
           plt.Line2D([], [], marker="o", ms=5, mfc="white", mec=NEUTRAL, mew=1, ls="none", label="Unseen")]
ax.legend(handles=handles, loc="lower right", handletextpad=0.2)
fig.tight_layout()
save(fig, "fig6_stall")
