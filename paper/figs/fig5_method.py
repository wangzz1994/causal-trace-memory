"""Figure 1: Causal-Trace Memory method diagram (vector PDF + PNG + SVG)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({
    "font.family": "Times New Roman",
    "mathtext.fontset": "stix",
    "font.size": 7,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
})

INK = "#1f2328"
MUTED = "#57606a"
LINE = "#8c959f"
LEDGER = "#1c5cab"      # ledger / causal trace
LEDGER_BG = "#eaf2fc"
RECENT = "#b8860b"      # recent raw steps
RECENT_BG = "#fbf3df"
FIXED_BG = "#f1f3f5"
RESET = "#b0413e"

fig = plt.figure(figsize=(7.2, 4.3))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(0, 60)
ax.axis("off")


def box(x, y, w, h, fc="white", ec=LINE, lw=0.6, r=0.45, z=1):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                       fc=fc, ec=ec, lw=lw, zorder=z)
    ax.add_patch(p)
    return p


def text(x, y, s, size=7, color=INK, weight="normal", ha="left", va="center", style="normal", z=3):
    ax.text(x, y, s, fontsize=size * 1.18, color=color, weight=weight, ha=ha, va=va,
            style=style, zorder=z)  # Times is narrower than the original face, so the sizes can grow


def mono(x, y, s, size=6, color=INK, ha="left"):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va="center",
            family=["Consolas", "DejaVu Sans Mono"], zorder=3)


def arrow(x0, y0, x1, y1, color=MUTED, lw=0.9, style="-|>", ls="-", rad=0.0, z=2):
    a = FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=7,
                        color=color, lw=lw, linestyle=ls,
                        connectionstyle=f"arc3,rad={rad}", zorder=z)
    ax.add_patch(a)


def panel_label(x, y, s):
    text(x, y, s, size=7.5, weight="bold")


# ---------------- (a) multi-attempt episode ----------------
panel_label(1.5, 57.5, "(a) Multi-attempt episode")
ax_y = 50.0
for k, x in enumerate([2.0, 12.6, 23.2]):
    box(x, ax_y - 2.6, 8.4, 5.2, fc="white")
    text(x + 4.2, ax_y + 0.9, f"Attempt {k + 1}", size=6.5, weight="bold", ha="center")
    text(x + 4.2, ax_y - 1.1, r"$(s_i, a_i, o_i)$ ...", size=6, color=MUTED, ha="center")
    if k < 2:
        arrow(x + 8.5, ax_y, x + 10.5, ax_y, color=RESET)
        text(x + 9.5, ax_y + 3.6, "reset", size=5.5, color=RESET, ha="center")
# memory persists bar
box(2.0, 40.6, 29.6, 3.2, fc=LEDGER_BG, ec=LEDGER, lw=0.8)
text(16.8, 42.2, "memory persists across resets", size=6.0,
     color=LEDGER, ha="center")
for x in [6.2, 16.8, 27.4]:
    arrow(x, ax_y - 2.7, x, 43.9, color=LEDGER, lw=0.7, style="<|-|>")

# ---------------- (b) ledger update ----------------
panel_label(1.5, 36.6, "(b) Ledger update, after each step")
box(2.0, 27.9, 11.0, 5.0, fc="white")
text(7.5, 31.1, "new step", size=6.5, weight="bold", ha="center")
text(7.5, 29.3, r"$(a_t, o_t)$", size=6.5, color=MUTED, ha="center")
arrow(13.1, 30.4, 15.9, 30.4)
box(16.0, 24.4, 16.2, 10.0, fc="white")
text(24.1, 32.6, "Ledger filler", size=6.5, weight="bold", ha="center")
text(16.8, 30.4, "Rule ledger: templates", size=5.9)
text(16.8, 29.0, "  and env. messages", size=5.9)
text(16.8, 26.9, "CEM: LLM extraction;", size=5.9, color=LEDGER)
text(16.8, 25.5, "  causes by same rules", size=5.9, color=LEDGER)
text(2.0, 22.6, "Only steps already taken are used;\nnothing from the future enters the ledger.",
     size=5.8, color=MUTED, va="top", style="italic")

# ---------------- (c) ledger ----------------
panel_label(34.5, 57.5, "(c) Ledger sections (ALFWorld example)")
lx, lw_ = 34.5, 34.5
sections = [
    ("1 Sightings", "tomato 1: initially in fridge 1 (seen T1)"),
    ("2 Searched without target", "cabinet 1-4, drawer 2"),
    ("3 Failures + derived cause", "'put tomato 1 in/on countertop 1' failed x2\n(not holding tomato 1) -> tried 'go to fridge 1'"),
    ("4 Attempt outcomes", "T1 failed (30 steps): never put a tomato\n   in/on a countertop"),
    ("5 Invalid outputs", "count: 3"),
]
top = 55.0
heights = [5.2, 5.2, 7.0, 7.0, 4.6]
box(lx, top - sum(heights) - 1.0, lw_, sum(heights) + 1.0, fc=LEDGER_BG, ec=LEDGER, lw=1.0)
y = top - 0.4
for (title, ex), h in zip(sections, heights):
    box(lx + 0.8, y - h + 0.5, lw_ - 1.6, h - 0.6, fc="white", ec="#c9d6e8", lw=0.6, r=0.5)
    text(lx + 1.6, y - 1.5, title, size=6.3, weight="bold", color=LEDGER)
    mono(lx + 1.6, y - 1.5 - (h - 2.6) / 2 - 0.9, ex, size=5.6)
    y -= h
cause_y = top - heights[0] - heights[1] - 1.6
text(lx + 1.6, 23.2, "Causes are derived from tracked state: not at / not holding /\n"
     "already at / no such location / unknown (TextCraft: must craft,\n"
     "ingredients missing, no recipe, not understood).",
     size=5.8, color=MUTED, va="top", style="italic")
arrow(32.3, 30.4, lx - 0.1, 30.4, color=LEDGER, lw=1.0)

# ---------------- (d) prompt at step t ----------------
panel_label(71.5, 57.5, "(d) Prompt at step t")
px, pw = 71.5, 27.0
box(px, 50.4, pw, 5.2, fc=FIXED_BG)
text(px + pw / 2, 53.0, "instructions + few-shot (not budgeted)", size=5.8, ha="center", color=MUTED)
box(px, 46.0, pw, 3.6, fc="white")
text(px + pw / 2, 47.8, "task description", size=6.2, ha="center")
# render(B)
box(px - 0.6, 29.2, pw + 1.2, 16.0, fc="none", ec=INK, lw=1.0, r=1.0)
text(px + pw / 2, 44.0, r"memory.render($B$)  $\leq B$ tokens", size=6.4, weight="bold", ha="center")
box(px + 0.4, 37.0, pw - 0.8, 5.6, fc=LEDGER_BG, ec=LEDGER, lw=0.9)
text(px + pw / 2, 40.6, "[Causal trace] ledger", size=6.4, weight="bold", ha="center", color=LEDGER)
text(px + pw / 2, 38.6, r"$\leq 45\%$ of $B$", size=6.2, ha="center", color=LEDGER)
box(px + 0.4, 30.0, pw - 0.8, 6.2, fc=RECENT_BG, ec=RECENT, lw=0.9)
text(px + pw / 2, 34.2, "[Recent steps]", size=6.4, weight="bold", ha="center", color=RECENT)
text(px + pw / 2, 32.0, "newest raw steps fill the rest,\ncut at a step boundary",
     size=5.6, ha="center", color=RECENT)
box(px, 24.4, pw, 3.6, fc="white")
text(px + pw / 2, 26.2, r"current observation $o_t$", size=6.2, ha="center")
arrow(lx + lw_ + 0.1, 41.0, px + 0.3, 39.8, color=LEDGER, lw=1.0)
# agent
box(px + 5.0, 16.6, pw - 10.0, 5.0, fc=INK, ec=INK, r=1.0)
text(px + pw / 2, 19.1, r"LLM agent $\rightarrow a_{t+1}$", size=6.6, weight="bold",
     ha="center", color="white")
arrow(px + pw / 2, 24.3, px + pw / 2, 21.7, color=INK)

# ---------------- (e) trimming order ----------------
panel_label(1.5, 12.6, r"(e) Trimming when the ledger exceeds 45% of $B$ (v1: all ALFWorld results and CEM)")
steps = [
    "drop oldest\nfailures\n(any attempt)",
    "merge searched\nlocations\nby type",
    "drop non-target\nsightings",
    "drop oldest\nattempt\noutcomes",
    "drop oldest\nsightings",
    "omit the\nledger",
]
n = len(steps)
x0, x1 = 2.0, 98.0
gap = 1.4
bw = (x1 - x0 - gap * (n - 1)) / n
for i, s in enumerate(steps):
    xi = x0 + i * (bw + gap)
    if i < n - 1:
        fc, ec = LEDGER_BG, LEDGER
        label = f"{i + 1}. " + s
    else:
        # last resort: only the recent steps are rendered
        fc, ec = "white", RESET
        label = s
    box(xi, 3.4, bw, 6.8, fc=fc, ec=ec, lw=0.8, r=0.6)
    text(xi + bw / 2, 6.8, label, size=5.6, ha="center")
    if i < n - 1:
        arrow(xi + bw + 0.1, 6.8, xi + bw + gap - 0.1, 6.8, lw=0.8)
text(x0, 2.1, "Each step runs only while the ledger is still over its share; failures keep their full form "
     "(no compaction, no merging).", size=5.6, color=MUTED)
text(x0, 0.8, "v2 (TextCraft rule ledger only) first switches to a compact form and drops current-attempt "
     "failures before earlier-attempt ones (Table 1).", size=5.6, color=MUTED)

out = os.path.dirname(os.path.abspath(__file__))
for ext in ("pdf", "png", "svg"):
    fig.savefig(os.path.join(out, f"fig5_method.{ext}"), dpi=300 if ext == "png" else None)
print("saved")
