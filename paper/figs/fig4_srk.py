"""Figure 4: SR@k (environment win within k attempts), k = 1..3, main methods, seen and unseen panels (greedy, B=512).
Source: results/{mt140,mt_ood}_{full,sw512,om512,reflexion512,retry_nomem,ctm512,ctm512_cem5,ctm_then_retry,ctm512_guard}."""
from common import INK2, MARKERS, METHOD, SLOTS, VARIANT, plt, run_stats, save, style

style()
RUNS = [("Full history", "full"), ("Sliding window", "sw512"), ("Observation masking", "om512"),
        ("Reflexion", "reflexion512"), ("No-memory retry", "retry_nomem"), ("CTM-CEM v0.5", "ctm512_cem5"),
        ("CTM (rule ledger)", "ctm512"), ("CTM attempt 1, then retry", "ctm_then_retry"), ("CTM + stall guard", "ctm512_guard")]
fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.7), sharey=True)
for ax, split, title in zip(axes, ("mt140", "mt_ood"), ("Seen (valid_seen, 140 games)", "Unseen (valid_unseen, 134 games)")):
    for label, r in RUNS:
        try:
            s = run_stats(f"{split}_{r}")
        except FileNotFoundError:
            continue  # e.g. mt_ood_retry_nomem not run yet
        i = METHOD[label]
        ls, mk = VARIANT.get(label, ("--" if label == "No-memory retry" else "-", MARKERS[i]))
        ax.plot([1, 2, 3], s["srk"], color=SLOTS[i], marker=mk, ls=ls, label=label)
    ax.set_title(title, fontsize=9)
    ax.set_xticks([1, 2, 3])
    ax.set_xlabel("Attempts k")
axes[0].set_ylabel("SR@k (%)")
h, l = axes[0].get_legend_handles_labels()  # the seen panel has every method
axes[1].legend(h, l, frameon=False, fontsize=7, loc="center left", bbox_to_anchor=(1.0, 0.5))
save(fig, "fig4_srk")
