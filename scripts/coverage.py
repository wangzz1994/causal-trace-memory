"""Seed coverage matrix for the paper's main line (10/28) -> results/COVERAGE.md.

Rows: memory methods; columns: ALFWorld seen (mt140), ALFWorld unseen (mt_ood), TextCraft (tc60); 7B only.
Each cell: seeds finished (summary.json), seeds queued (in the job files, not yet DONE/FAILED/SKIPPED), failed.
'g' = greedy run (no suffix), 'sN' = _t07_sN. Key comparisons need >= 3 paired seeds (g, s1, s2) in every split.
"""
import re
from pathlib import Path

W = Path("/workspace")
R = W / "results"
SPLITS = [("ALFWorld seen", "mt140"), ("ALFWorld unseen", "mt_ood"), ("TextCraft", "tc60")]
ROWS = [("full", "full"), ("sw512", "sw512"), ("om512", "om512"), ("rs512", "rs512"), ("Reflexion", "reflexion512"),
        ("grounded Reflexion", "reflexion_grounded512"), ("retry_nomem", "retry_nomem"), ("ctm512 v1", "ctm512"),
        ("ctm512 v2", "ctm512_v2"), ("CEM v0.4 (cem4)", "ctm512_cem4"), ("CEM v0.4, trimming v2", "ctm512_cem4_v2"),
        ("CEM v0.5 (cem5)", "ctm512_cem5")]
KEY = ["g", "s1", "s2"]


def queued():
    q = {}
    for jf in ("backfill_jobs.txt", "backfill_3b.txt"):
        for i, ln in enumerate((W / "data" / jf).read_text().splitlines()):
            n = ln.split("#")[0].split("|")[0].strip()
            if n and not any((R / f"_{n}_{m}").exists() for m in ("DONE", "FAILED", "SKIPPED")):
                q[n] = "running" if (R / f"_claim_{n}").exists() else "queued"
    return q


def seeds(split, cfg, q):
    done, todo, run, fail = [], [], [], []
    pat = re.compile(rf"^{split}_{re.escape(cfg)}(?:_t07_s(\d+))?$")
    names = {d.name for d in R.iterdir() if d.is_dir()} | set(q)
    for n in sorted(names, key=lambda n: (len(n), n)):
        m = pat.match(n)
        if not m:
            continue
        s = f"s{m.group(1)}" if m.group(1) else "g"
        if (R / n / "summary.json").exists():
            done.append(s)
        elif (R / f"_{n}_FAILED").exists():
            fail.append(s)
        elif q.get(n) == "running":
            run.append(s)
        elif n in q:
            todo.append(s)
    return done, run, todo, fail


def main():
    q = queued()
    L = ["# Seed coverage (auto: scripts/coverage.py)", "",
         "7B (Qwen2.5-7B-Instruct), K=3, B=512. Cell: **finished** · running · queued · failed. g = greedy, sN = T=0.7 seed N. "
         "Key comparisons need g + s1 + s2 paired in every split.", "",
         "| method | " + " | ".join(s for s, _ in SPLITS) + " |", "|---|" + "---|" * len(SPLITS)]
    for label, cfg in ROWS:
        cells = []
        for _, sp in SPLITS:
            d, r, t, f = seeds(sp, cfg, q)
            parts = [f"**{','.join(d)}**" if d else "—"]
            if r:
                parts.append(f"running {','.join(r)}")
            if t:
                parts.append(f"queued {','.join(t)}")
            if f:
                parts.append(f"FAILED {','.join(f)}")
            miss = [k for k in KEY if k not in d + r + t]
            if miss and (d or r or t):
                parts.append(f"missing {','.join(miss)}")
            cells.append(" · ".join(parts))
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    (R / "COVERAGE.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
