"""Figure 1: memory budget B vs strict SR (140 seen games, greedy), CTM vs sliding window, with 95% bootstrap CIs and the
full-history level as a reference line. Source: results/mt140_{ctm,sw}{256,512,1024}, results/mt140_full."""
from common import INK2, MARKERS, METHOD, SLOTS, plt, run_stats, save, style

style()
B = [256, 512, 1024]
fig, ax = plt.subplots(figsize=(3.4, 2.6))
for label, pre in (("CTM (rule ledger)", "ctm"), ("Sliding window", "sw")):
    s = [run_stats(f"mt140_{pre}{b}") for b in B]
    i = METHOD[label]
    ax.errorbar(B, [x["sr"] for x in s], yerr=[[x["sr"] - x["lo"] for x in s], [x["hi"] - x["sr"] for x in s]],
                color=SLOTS[i], marker=MARKERS[i], capsize=3, label=label)
    ax.annotate(label, (B[-1], s[-1]["sr"]), xytext=(6, 0), textcoords="offset points", va="center", color=INK2, fontsize=8)
full = run_stats("mt140_full")["sr"]
ax.axhline(full, color=INK2, lw=1, ls="--")
ax.annotate(f"Full history ({full:.1f})", (B[1], full), xytext=(0, 3), textcoords="offset points", ha="center",
            color=INK2, fontsize=8)
ax.set_ylim(50, 88)
ax.set_xscale("log", base=2)
ax.set_xticks(B, [str(b) for b in B])
ax.set_xlabel("Memory budget B (tokens)")
ax.set_ylabel("Strict SR (%)")

save(fig, "fig1_budget")
