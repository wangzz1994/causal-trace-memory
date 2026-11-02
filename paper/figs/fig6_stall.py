"""Figure 6: reflective stalling — share of attempts 2-3 that stall (>= 20 'think' steps or one command repeated
>= 10 times), per method, seen (solid) and unseen (hatched), pooled over the greedy run and the T = 0.7 seeds.
Source: results/STALL_STATS.md (scripts/stall_stats.py)."""
from common import INK, METHOD, R, SLOTS, VARIANT, plt, save, style

style()
rows = [[c.strip() for c in l.strip("|").split("|")] for l in (R / "STALL_STATS.md").read_text().splitlines()
        if l.startswith("| ") and not l.startswith("| method")]
share = {(r[0], r[1]): float(r[4].split("(")[1].rstrip(")")) for r in rows}
methods = list(dict.fromkeys(r[0] for r in rows))
colour = {m: SLOTS[i] for m, i in METHOD.items()}
fig, ax = plt.subplots(figsize=(3.8, 2.9))
h = 0.38
for i, m in enumerate(methods):
    y = len(methods) - 1 - i
    for dy, sp, hatch in ((h / 2, "seen", None), (-h / 2, "unseen", "////")):
        if (m, sp) not in share:
            continue
        v = share[(m, sp)]
        ax.barh(y + dy, v, height=h, color=colour[m] if hatch is None else "#fcfcfb", edgecolor=colour[m],
                hatch=hatch, linewidth=1.2, alpha=0.55 if m in VARIANT and hatch is None else 1.0)
        ax.annotate(f"{v:.0f}", (v, y + dy), xytext=(3, 0), textcoords="offset points", va="center", color=INK,
                    fontsize=7)
ax.set_yticks(range(len(methods)), methods[::-1])
ax.set_xlim(0, 90)
ax.set_xlabel("Stalled later attempts (%)")
ax.grid(axis="y", visible=False)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color="#52514e"),
                   plt.Rectangle((0, 0), 1, 1, facecolor="#fcfcfb", edgecolor="#52514e", hatch="////")],
          labels=["seen", "unseen"], loc="lower right", frameon=False, fontsize=7)
save(fig, "fig6_stall")
