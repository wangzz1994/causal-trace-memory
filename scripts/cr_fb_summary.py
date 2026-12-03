"""C023 "failed before?" probe summary (docs/protocols/09) -> results/CR60FB_SUMMARY.md. CPU.

Per configuration and split: accuracy on positive probes (main), on negative probes, the "Not mentioned" and "No"
rates on positive probes, accuracy minus the empty memory; exact two-sided McNemar of ctm512 against every other
configuration on the positive probes (no multiplicity correction).
"""
import json
from math import comb
from pathlib import Path

R = Path("/workspace/results")
NO = "No, it did not fail in an earlier attempt."
NM = "Not mentioned in the memory."


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)


def pct(x, n):
    return f"{100 * x / n:.1f}" if n else "-"


def main():
    lines = ["# Causal Recall probe \"failed before?\" (C023, docs/protocols/09)", "",
             "Source: mt140_full / mt_ood_full, CR60 game selection (10 per task type, select seed 0). Positive probe: "
             "the command failed in an earlier attempt (rule cause known); negative: issued earlier, never failed. "
             "p (McNemar) = exact two-sided, ctm512 vs the row, positive probes, uncorrected.", ""]
    for split in ("mt140", "mt_ood"):
        f = R / f"cr60fb_{split}" / "records.json"
        if not f.exists():
            lines += [f"## {split}: not run", ""]
            continue
        recs = json.load(open(f))
        cfgs = list(dict.fromkeys(r["config"] for r in recs))
        pos = {c: [r for r in recs if r["config"] == c and not r["negative"]] for c in cfgs}
        neg = {c: [r for r in recs if r["config"] == c and r["negative"]] for c in cfgs}
        key = lambda r: (r["game"], r["dst"])  # noqa: E731
        ctm = {key(r): r["correct"] for r in pos.get("ctm512", [])}
        e0 = sum(r["correct"] for r in pos["empty"]) / len(pos["empty"]) if pos.get("empty") else None
        lines += [f"## {split} ({len(pos[cfgs[0]])} positive, {len(neg[cfgs[0]])} negative probes, "
                  f"{len({r['game'] for r in pos[cfgs[0]]})} games with a positive probe)", "",
                  "| config | acc positive (%) | − empty (pp) | acc negative (%) | 'Not mentioned' on positive (%) | "
                  "'No' on positive (%) | ctm512 better / worse | p (McNemar) |", "|---|---|---|---|---|---|---|---|"]
        for c in cfgs:
            P, N = pos[c], neg[c]
            a = sum(r["correct"] for r in P)
            d = f"{100 * (a / len(P) - e0):+.1f}" if P and e0 is not None else "-"
            if c != "ctm512" and ctm:
                other = {key(r): r["correct"] for r in P}
                b = sum(ctm[k] and not other[k] for k in ctm if k in other)
                w = sum(other[k] and not ctm[k] for k in ctm if k in other)
                mc = f"{b} / {w} | {mcnemar(b, w):.4f}"
            else:
                mc = "- | -"
            lines.append(f"| {c} | {pct(a, len(P))} | {d} | {pct(sum(r['correct'] for r in N), len(N))} | "
                         f"{pct(sum(r['pred_option'] == NM for r in P), len(P))} | "
                         f"{pct(sum(r['pred_option'] == NO for r in P), len(P))} | {mc} |")
        if len(pos[cfgs[0]]) < 20:
            lines.append(f"\nFewer than 20 positive probes: not interpreted (protocol 09).")
        lines.append("")
    (R / "CR60FB_SUMMARY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
