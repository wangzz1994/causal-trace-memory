"""Figure 2: Causal Recall by edge distance (2-5, 6-15, >15 steps), seen and unseen panels, one line per memory.
Source: results/CR60_SUMMARY.md (60 games per split, B=512)."""
from common import INK2, MARKERS, METHOD, SLOTS, cr_table, plt, save, style

style()
CFG = {"ctm512": "CTM (rule ledger)", "sw512": "Sliding window", "full": "Full history", "om512": "Observation masking",
       "rs512": "Recursive summary", "reflexion512": "Reflexion", "ctm512_cem4": "CTM-CEM v0.4"}
COLS, XL = ["d 2-5", "d 6-15", "d >15"], ["2–5", "6–15", ">15"]
fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.7), sharey=True)
for ax, split, title in zip(axes, ("mt140", "mt_ood"), ("Seen (valid_seen)", "Unseen (valid_unseen)")):
    t = cr_table(split)
    for cfg, label in CFG.items():
        i = METHOD[label]
        ys = [t[cfg][c] for c in COLS]
        ax.plot(XL, ys, color=SLOTS[i], marker=MARKERS[i], label=label)
    ax.plot(XL, [t["empty"][c] for c in COLS], color=INK2, lw=1, ls=":", label="Empty (guess)")
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("Edge distance (steps)")
axes[0].set_ylabel("Causal Recall (%)")
axes[1].legend(frameon=False, fontsize=7, loc="center left", bbox_to_anchor=(1.0, 0.5))
save(fig, "fig2_cr_distance")
