"""Figure 3: forest plot of the ablations (B = 512): paired difference in strict SR from the full CTM ledger on the three decoding
runs of Table 5 (greedy, s1, s2), with 95% bootstrap CIs over games, and the same difference for the plain sliding window and the
no-memory retry. The ledger sections were ablated on the seen games only; the other rows have both splits (seen filled, unseen hollow).
Source: results/{mt140,mt_ood}_{ctm512*,sw512*,retry_nomem}{,_t07_s1,_t07_s2}."""
from common import BLUE, DOUBLE, GRID, INK, NEUTRAL, ORANGE, named, paired, plt, pp, save, style

style()
SEEDS = ("greedy", "s1", "s2")
SEEN, BOTH = ("mt140",), ("mt140", "mt_ood")
GROUPS = [("Ledger sections, seen", [("− sightings", "ctm512_no_sightings", BLUE, "o", SEEN), ("− searched-empty locations", "ctm512_no_searched", BLUE, "o", SEEN),
                                     ("− attempt outcomes", "ctm512_no_outcomes", BLUE, "o", SEEN), ("Failures only", "ctm512_only_failures", BLUE, "o", SEEN),
                                     ("− failures and causes", "ctm512_no_failures", BLUE, "o", SEEN)]),
          ("Failure causes", [("Causes masked", "ctm512_maskcause", BLUE, "o", BOTH),
                              ("Sliding window + inlined causes", "sw512_cause", ORANGE, "s", BOTH)]),
          ("No ledger", [("Sliding window", "sw512", ORANGE, "s", BOTH), ("No-memory retry", "retry_nomem", NEUTRAL, "D", BOTH)])]
fig, ax = plt.subplots(figsize=(DOUBLE * 0.86, 3.75))
y, ticks, labels = 0, [], []
for gi, (group, rows) in enumerate(GROUPS):
    if gi:
        y -= 0.4
    ax.text(-0.02, y, group, transform=ax.get_yaxis_transform(), ha="right", va="center", fontweight="bold", fontsize=9)
    y -= 1
    for label, cfg, col, mk, splits in rows:
        for split in splits:
            d, lo, hi = paired(named(split, cfg, SEEDS), named(split, "ctm512", SEEDS))
            seen = split == "mt140"
            ax.errorbar(d, y, xerr=[[d - lo], [hi - d]], color=col, marker=mk, ms=5.5 if seen else 5, mfc=col if seen else "white",
                        mec="white" if seen else col, mew=0.5 if seen else 1, capsize=2, elinewidth=0.9, capthick=0.9, zorder=3)
            ax.text(1.02, y, f"{pp(d)}  [{pp(lo)}, {pp(hi)}]", transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=8, color=INK)
            ticks.append(y)
            labels.append(label if len(splits) == 1 else f"{label}, {'seen' if seen else 'unseen'}")
            y -= 1
ax.axvline(0, color=INK, lw=0.8, zorder=2)
ax.text(0, 0.45, "Full CTM ledger", ha="center", va="bottom", fontsize=8.5, color=INK)
ax.text(1.02, 0.45, "Δ pp [95% CI]", transform=ax.get_yaxis_transform(), ha="left", va="bottom", fontsize=8.5, color=INK)
ax.set_yticks(ticks, labels)
ax.set_ylim(y + 0.4, 0.4)
ax.set_xlim(-16, 9)
ax.set_xticks(range(-15, 6, 5), [f"{v:+d}".replace("-", "−") if v else "0" for v in range(-15, 6, 5)])
ax.grid(axis="x", color=GRID)
ax.set_xlabel("Strict SR minus the full ledger (pp)")
fig.tight_layout()
save(fig, "fig3_ablation")
