"""CEM v0.5 report (10/28) -> results/CEM5_REPORT.md: each finished cem5 run (greedy seen, s1/s2 seen, greedy unseen,
s1/s2 unseen) with SR and paired McNemar against retry_nomem, ctm512 and cem4 of the same split and seed, then the
pooled CMH rows of cem5 from POOLED_SUMMARY.md (re-run pooled_test.py first)."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import bootstrap_ci, mcnemar_p  # noqa: E402

R = Path("/workspace/results")


def load(n):
    d = R / n
    if not (d / "summary.json").exists():
        return None
    return {e["gamefile"]: strict_success(e) for e in (json.load(open(f)) for f in sorted((d / "episodes").glob("ep_*.json")))}


def main():
    subprocess.run([sys.executable, "/workspace/scripts/pooled_test.py"], stdout=subprocess.DEVNULL, check=True)
    L = ["# CEM v0.5 report (auto)", "", "| run | strict SR [95% CI] | vs retry_nomem | vs ctm512 | vs cem4 |", "|---|---|---|---|---|"]
    for sp in ("mt140", "mt_ood"):
        for sfx in ("", "_t07_s1", "_t07_s2"):
            a = load(f"{sp}_ctm512_cem5{sfx}")
            if a is None:
                continue
            g = sorted(a)
            lo, hi = bootstrap_ci([a[k] for k in g])
            cells = []
            for ref in ("retry_nomem", "ctm512", "ctm512_cem4"):
                b = load(f"{sp}_{ref}{sfx}")
                if b is None:
                    cells.append("n/a")
                    continue
                kk = [k for k in g if k in b]
                p, w, l = mcnemar_p([a[k] for k in kk], [b[k] for k in kk])
                cells.append(f"{100*sum(b[k] for k in kk)/len(kk):.1f}; +{w}/−{l}, p={p:.3f}")
            L.append(f"| {sp}_ctm512_cem5{sfx} | {100*sum(a.values())/len(a):.1f} [{100*lo:.1f}, {100*hi:.1f}] | " + " | ".join(cells) + " |")
    L += ["", "Pooled (CMH over game × seed, from POOLED_SUMMARY.md):", ""]
    L += [ln for ln in (R / "POOLED_SUMMARY.md").read_text().splitlines() if ln.startswith("| ctm512_cem5 vs")]
    (R / "CEM5_REPORT.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
