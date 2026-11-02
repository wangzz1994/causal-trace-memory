"""CR60 table -> results/CR60_SUMMARY.md (overwritten): CR_probe on 60 games (10 per task type, seed 0) replayed
from mt140_full (cr60_mt140) and mt_ood_full (cr60_mt_ood)."""
import json
import os
import time
from pathlib import Path

R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
BUCKETS = ("2-5", "6-15", ">15")


def f(x):
    return f"{100*x[0]:.1f} ({x[1]})" if x and x[0] is not None else "-"


lines = [f"# Causal Recall on 60 games (CR_probe, B=512) — {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", ""]
for split in ("cr60_mt140", "cr60_mt_ood", "cr60neg_mt140", "cr60neg_mt_ood"):  # cr60neg: + negative probes (10/30)
    p = R / split / "summary.json"
    lines.append(f"## {split}")
    if not p.exists():
        lines += ["- not run yet", ""]
        continue
    s = json.load(open(p))
    lines += ["| config | all | −empty | cross-attempt | enables | causes_retry | supplies | "
              + " | ".join(f"d {b}" for b in BUCKETS) + " | 'not mentioned' |", "|" + "---|" * 11]
    for name, r in s.items():
        me = f"{100*r['minus_empty']:+.1f}" if r.get("minus_empty") is not None else "-"
        lines.append(f"| {name} | {f(r['all'])} | {me} | {f(r['cross_trial'])} | "
                     + " | ".join(f(r["by_rel"][k]) for k in ("enables", "causes_retry", "supplies")) + " | "
                     + " | ".join(f(r["by_bucket"].get(b)) for b in BUCKETS)
                     + f" | {100*(r['not_mentioned_rate'] or 0):.1f} |")
    if any("negatives" in r for r in s.values()):
        lines += ["", "Negative probes (answer: not mentioned), false-recall rate:", "",
                  "| config | negatives | false recall | false recall, cross-attempt | enables | causes_retry | supplies |", "|---|---|---|---|---|---|---|"]
        for name, r in s.items():
            g = r.get("negatives")
            if g:
                fr = lambda x: f"{100*(1-x[0]):.1f} ({x[1]})" if x and x[0] is not None else "-"
                fc = f"{100*g['false_recall_cross_trial']:.1f}" if g.get("false_recall_cross_trial") is not None else "-"
                lines.append(f"| {name} | {g['n']} | {100*g['false_recall']:.1f} | {fc} | "
                             + " | ".join(fr(g["by_rel"][k]) for k in ("enables", "causes_retry", "supplies")) + " |")
    lines.append("")
(R / "CR60_SUMMARY.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
