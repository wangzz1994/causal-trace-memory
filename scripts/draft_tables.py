"""Regenerate the pooled-test tables of paper/draft_v2.md from results/POOLED_SUMMARY.md (10/30, review C001/C004).

Each table sits between '<!-- table:NAME -->' and '<!-- /table:NAME -->' in the draft and is rewritten in place:
  T_ctm    CTM (rule ledger) against each baseline (the former Table 2)
  T_retry  every memory against the no-memory retry
  T_A3     appendix: SR@k and P(won in 2-3 | attempt 1 failed) per run (copied from results/ATTEMPT_STATS.md)
  T1       Table 1 (strict SR per method and split: runs, greedy [CI], mean ± std over runs, env-reported SR)
Columns: clustered sign-flip permutation p (main), GEE p (sensitivity), Holm-adjusted permutation p for the
pre-specified families (Section 6.5), CMH p and Mantel-Haenszel OR (strata = game x seed). Run after pooled_test.py.
"""
import re
from pathlib import Path

W = Path(__file__).resolve().parent.parent
SPLIT = {"ID": "seen", "OOD": "unseen", "ID+OOD": "seen+unseen"}
FAMILY = {("ctm512", "retry_nomem"), ("ctm512", "sw512"), ("sw512", "retry_nomem"),
          # 11/04: the C020 family (docs/protocols/07), seen+unseen rows only
          ("ctm512", "retry_sw512"), ("sw512", "retry_sw512"), ("retry_sw512", "retry_nomem"), ("ctm_then_retry", "retry_sw512"),
          # 11/04: the C034 family (docs/protocols/10), unseen rows only
          ("sw512_cause", "sw512"), ("ctm512_maskcause", "ctm512"), ("ctm512", "sw512_cause"), ("sw512_cause", "retry_nomem")}
C034 = {("sw512_cause", "sw512"), ("ctm512_maskcause", "ctm512"), ("ctm512", "sw512_cause"), ("sw512_cause", "retry_nomem")}
NAMES = {"sw512": "Sliding window", "retry_nomem": "No-memory retry", "reflexion512": "Reflexion",
         "reflexion_grounded512": "Grounded Reflexion", "om512": "Observation masking", "full": "Full history",
         "ctm512": "CTM (rule ledger)", "ctm512_cem5": "CTM-CEM v0.5", "ctm512_cem4": "CTM-CEM v0.4",
         "ctm_then_retry": "CTM attempt 1, then retry", "ctm512_guard": "CTM + stall guard",
         "retry_sw512": "Budget-matched retry", "sw512_cause": "Sliding window + inlined causes",
         "swcause_then_retry": "Window + causes attempt 1, then retry"}


def fp(p, perm=False):
    p = float(p)
    if p != p:
        return "—"
    if p < 0.0001:
        return "< 0.0001"
    if perm and p <= 0.000101:  # the permutation floor 1/10001 (also of its Holm adjustment)
        return "≤ 0.0001"
    return f"{p:.4f}" if p < 0.01 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def seeds(s):
    def one(x):
        x = x.split(":")[1].strip().split(",")
        rest = [int(v[1:]) for v in x if v != "greedy"]
        g = ["greedy"] if "greedy" in x else []
        if not rest:
            return ", ".join(g)
        r = f"s{rest[0]}" if len(rest) == 1 else (f"s{rest[0]}–s{rest[-1]}" if len(rest) > 2 else f"s{rest[0]}, s{rest[1]}")
        return ", ".join(g + [r])
    parts = [x for x in s.split("; ") if x.split(":")[1].strip()]  # a split without paired runs adds nothing
    if len(parts) == 1:
        return one(parts[0])
    n = [len(x.split(":")[1].strip().split(",")) for x in parts]
    return f"seen {n[0]} runs; unseen {n[1]} runs" if n[0] != n[1] else f"{one(parts[0])} per split"


def load():
    P, H = {}, {}
    txt = (W / "results/POOLED_SUMMARY.md").read_text()
    for ln in txt.splitlines():
        c = [x.strip() for x in ln.split("|")]
        if len(c) == 15 and " vs " in c[1] and c[2] in SPLIT and c[3] != "-":
            a, b = c[1].split(" vs ")
            P[(a, b, c[2])] = dict(seeds=seeds(c[3]), strata=c[4], wl=c[5], sr=c[6], d=c[7].replace("-", "−"),
                                   p_cmh=c[9], orr=c[10], p_perm=c[11], p_gee=c[12])
        if len(c) == 10 and " vs " in c[1] and ("primary" in c[3] or "secondary" in c[3]):
            a, b = c[1].split(" vs ")
            H[(a, b, c[2])] = c[5]
        if len(c) == 8 and " vs " in c[1] and c[2] in ("ID+OOD", "OOD"):  # 11/04: "Holm-adjusted p (C020 family)", "(C034 unseen family)"
            a, b = c[1].split(" vs ")
            H[(a, b, c[2])] = c[4]
    return P, H


def holm_cell(a, b, sp, H):
    if (a, b) not in FAMILY or (a, b, sp) not in H:
        return "—"
    return f"{float(H[(a, b, sp)]):.4f}" if (a, b) in C034 else fp(H[(a, b, sp)], perm=True)  # C034: four decimals, the verdict sits at 0.05


def row(label, a, b, sp, P, H):
    r = P.get((a, b, sp))
    if r is None:
        return None
    h = holm_cell(a, b, sp, H)
    return (f"| {label} | {SPLIT[sp]} | {r['seeds']} | {r['strata']} | {r['wl'].replace(' / ', ' / ')} | {r['sr']} | {r['d']} | "
            f"{fp(r['p_perm'], perm=True)} | {fp(r['p_gee'])} | {h} | {fp(r['p_cmh'])} | {r['orr']} |")


def tables(P, H):
    head = ("| {x} | Split | Runs | Strata | Wins / losses | SR {y} | Δ pp [95% CI] | p (perm) | p (GEE) | p (Holm) | "
            "p (CMH) | MH OR |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    t1 = [head.format(x="CTM vs.", y="CTM / other")]
    for b in ("sw512", "retry_nomem", "retry_sw512", "ctm_then_retry", "reflexion512", "om512", "full", "reflexion_grounded512"):
        for sp in ("ID", "OOD", "ID+OOD"):
            x = row(NAMES[b], "ctm512", b, sp, P, H)
            if x:
                t1.append(x)
    for b, lab in (("ctm512", "CTM + stall guard (vs. CTM)"),  # B5: the selected stall guard (exploratory)
                   ("ctm_then_retry", "CTM + stall guard (vs. CTM attempt 1, then retry)")):  # 11/02 C016
        for sp in ("ID", "OOD", "ID+OOD"):
            x = row(lab, "ctm512_guard", b, sp, P, H)
            if x:
                t1.append(x)
    t2 = [head.format(x="Memory vs. retry", y="memory / retry")]
    for a in ("full", "sw512", "om512", "reflexion512", "ctm_then_retry", "ctm512_cem4", "ctm512_cem5", "ctm512",
              "ctm512_guard", "sw512_cause", "swcause_then_retry"):
        for sp in ("ID", "OOD", "ID+OOD"):
            x = row(NAMES[a], a, "retry_nomem", sp, P, H)
            if x:
                t2.append(x)
    for a in ("retry_sw512",):  # 11/04 C020: the budget-matched retry against the retry, and the rows against it
        for sp in ("ID", "OOD", "ID+OOD"):
            x = row(NAMES[a], a, "retry_nomem", sp, P, H)
            if x:
                t2.append(x)
    for a, lab in (("sw512", "Sliding window (vs. budget-matched retry)"), ("ctm_then_retry", "CTM attempt 1, then retry (vs. budget-matched retry)")):
        for sp in ("ID", "OOD", "ID+OOD"):
            x = row(lab, a, "retry_sw512", sp, P, H)
            if x:
                t2.append(x)
    # Table 5 (11/02, review C003): ledger ablations against the full ledger on the same runs (greedy, s1, s2)
    t5 = ["| Variant (greedy + s1 + s2) | Split | SR variant / reference | Δ pp [95% CI] | Wins / losses | p (perm) | "
          "p (GEE) | p (Holm) |", "|---|---|---|---|---|---|---|---|"]

    def rows5(a, b, lab, splits):
        for sp in splits:
            r = P.get((a, b, sp))
            if r:
                t5.append(f"| {lab} | {SPLIT[sp]} | {r['sr']} | {r['d']} | {r['wl']} | {fp(r['p_perm'], perm=True)} | {fp(r['p_gee'])} | "
                          f"{holm_cell(a, b, sp, H) if sp == 'OOD' else '—'} |")
    for a, b, lab in (("ctm512_no_sightings", "ctm512", "− sightings"), ("ctm512_no_searched", "ctm512", "− searched-empty locations"),
                      ("ctm512_no_failures", "ctm512", "− failures and causes"), ("ctm512_no_outcomes", "ctm512", "− attempt outcomes"),
                      ("ctm512_only_failures", "ctm512", "failures only"),
                      ("ctm512_only_failures", "sw512", "failures only (vs. sliding window)")):
        rows5(a, b, lab, ("ID",))
    for a, b, lab in (("ctm512_maskcause", "ctm512", "causes masked, same failure lines"),
                      ("ctm512_maskcause", "sw512", "causes masked (vs. sliding window)"),
                      ("sw512_cause", "sw512", "sliding window + inlined causes (vs. sliding window)"),
                      ("ctm512", "sw512_cause", "full ledger (vs. sliding window + inlined causes)")):
        rows5(a, b, lab, ("ID", "OOD", "ID+OOD"))
    # Table A14 (11/04, C034): the window with causes followed by no-memory retries, exploratory
    t14 = ["| Comparison (greedy + s1 + s2) | Split | SR A / B | Δ pp [95% CI] | Wins / losses | p (perm) | p (GEE) |", "|---|---|---|---|---|---|---|"]
    for a, b, lab in (("swcause_then_retry", "retry_sw512", "Window + causes attempt 1, then retry vs. budget-matched retry"),
                      ("swcause_then_retry", "ctm_then_retry", "Window + causes attempt 1, then retry vs. CTM attempt 1, then retry"),
                      ("sw512_cause", "swcause_then_retry", "Sliding window + inlined causes vs. window + causes attempt 1, then retry")):
        for sp in ("ID", "OOD", "ID+OOD"):
            r = P[(a, b, sp)]
            t14.append(f"| {lab} | {SPLIT[sp]} | {r['sr']} | {r['d']} | {r['wl']} | {fp(r['p_perm'], perm=True)} | {fp(r['p_gee'])} |")
    return {"T_ctm": "\n".join(t1), "T_retry": "\n".join(t2), "T5": "\n".join(t5), "T_A14": "\n".join(t14)}


T1_ROWS = [("Full history", "full"), ("Sliding window", "sw512"), ("Observation masking", "om512"),
           ("Recursive summary", "rs512"), ("Reflexion", "reflexion512"), ("Grounded Reflexion", "reflexion_grounded512"),
           ("No-memory retry", "retry_nomem"), ("Budget-matched retry", "retry_sw512"),
           ("Sliding window + inlined causes", "sw512_cause"), ("Window + causes attempt 1, then retry", "swcause_then_retry"),
           ("CTM, causes masked", "ctm512_maskcause"),
           ("Full history + ledger (diagnostic)", "full_ledger"),
           ("**CTM (rule ledger)**", "ctm512"), ("CTM-CEM v0.5", "ctm512_cem5"), ("CTM-CEM v0.4 (reference)", "ctm512_cem4"),
           ("CTM attempt 1, then retry", "ctm_then_retry"), ("CTM + stall guard (exploratory)", "ctm512_guard")]


def table1():
    """Table 1: per split, number of runs, greedy strict SR [bootstrap CI], strict mean ± std and env mean over runs."""
    import statistics as st
    import sys
    sys.path.insert(0, str(W / "src")); sys.path.insert(0, str(W / "scripts"))
    from ctm.eval.metrics import strict_success
    from summarize_results import bootstrap_ci, load_episodes
    R = W / "results"
    out = ["| Method | seen runs | seen greedy [95% CI] | seen mean ± std | seen env | unseen runs | unseen greedy [95% CI] "
           "| unseen mean ± std | unseen env |", "|---|---|---|---|---|---|---|---|---|"]
    for label, cfg in T1_ROWS:
        cells = []
        for sp in ("mt140", "mt_ood"):
            names = [f"{sp}_{cfg}"] + sorted((x.name for x in R.glob(f"{sp}_{cfg}_t07_s*") if (x / "episodes").is_dir()),
                                            key=lambda n: int(n.rsplit("_s", 1)[1]))
            names = [n for n in names if (R / n / "episodes").is_dir()]
            if not names:
                cells += ["—"] * 4
                continue
            strict, env = [], []
            for n in names:
                _, eps = load_episodes(R / n)
                xs = [int(strict_success(e)) for e in eps]
                strict.append(100 * sum(xs) / len(xs))
                env.append(100 * sum(bool(e["won"]) for e in eps) / len(eps))
                if n == names[0] and n == f"{sp}_{cfg}":
                    lo, hi = bootstrap_ci(xs)
                    g = f"{strict[0]:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]"
            if names[0] != f"{sp}_{cfg}":
                g = "—"
            if len(strict) > 1:
                ms = f"{st.mean(strict):.1f} ± {st.stdev(strict):.1f}"
                ev = f"{st.mean(env):.1f}"
            else:
                ms, ev = "—", f"{env[0]:.1f}"
            if label.startswith("**") and g != "—":
                g = f"**{g.split(' [')[0]}** [{g.split(' [')[1]}"
                ms = f"**{ms}**" if ms != "—" else ms
            cells += [str(len(names)), g, ms, ev]
        out.append(f"| {label} | " + " | ".join(cells) + " |")
    return "\n".join(out)


B5_NAME = {"alf_dev140_guard_G1_t10r6": "G1, T_think = 10, T_rep = 6", "alf_dev140_guard_G1_t6r4": "G1, T_think = 6, T_rep = 4",
           "alf_dev140_guard_G2_t10r6": "G2, T_think = 10, T_rep = 6",
           "alf_dev140_guard_G2_t6r4": "G2, T_think = 6, T_rep = 4 (selected)",
           "alf_dev140_ctm512_v1": "CTM (rule ledger, trimming v1)", "alf_dev140_retry_nomem": "No-memory retry",
           "alf_dev140_ctm512": "CTM, trimming v2 (reference)"}


def b5dev():
    """Table 9 (11/02, review C012/C016b): development runs of the stall guard with readable configuration names
    (results/B5_DEV.md) and the exact McNemar test of each configuration against CTM v1 (results/B5_DEV_MCNEMAR.md)."""
    a, b = W / "results/B5_DEV.md", W / "results/B5_DEV_MCNEMAR.md"
    if not a.exists():
        return None
    mc = {}
    if b.exists():
        for ln in b.read_text().splitlines():
            c = [x.strip() for x in ln.split("|")]
            if len(c) == 6 and c[1].startswith("G"):
                mc[c[1].replace(" (selected)", "")] = (c[3], c[4])
    out = ["| Configuration | Strict SR | Guard fired / later attempts | Success of fired attempts (%) | vs. CTM v1 (+/−) | "
           "Exact McNemar p |", "|---|---|---|---|---|---|"]
    for ln in a.read_text().splitlines():
        c = [x.strip() for x in ln.split("|")]
        if len(c) == 6 and c[1] in B5_NAME:
            nm = B5_NAME[c[1]]
            w, p = mc.get(nm.replace(" (selected)", ""), ("—", "—"))
            out.append(f"| {nm} | {c[2].replace(' (140 games)', '')} | {c[3]} | {c[4]} | {w} | {p} |")
    return "\n".join(out)


def main():
    P, H = load()
    f = W / "paper/draft_v2.md"
    all_tables = dict(tables(P, H), T1=table1())
    for key, fn in (("T_A4", "COST_STATS.md"), ("T_A5", "STALL_SENS.md")):  # scripts/cost_stats.py, stall_stats.py --sens
        src = W / "results" / fn  # not 'f': f is the draft path written below (bug until 11/02)
        if src.exists():
            all_tables[key] = "\n".join(x for x in src.read_text().splitlines() if x.startswith("|"))
    dev = b5dev()
    if dev:
        all_tables["T_B5DEV"] = dev
    st8 = W / "results/STALL_STATS.md"  # Table 8 from scripts/stall_stats.py (one row per method, seen | unseen)
    if st8.exists():
        by = {}
        for ln in st8.read_text().splitlines():
            c = [x.strip() for x in ln.split("|")]
            if len(c) == 9 and c[2] in ("seen", "unseen"):
                by.setdefault(c[1], {})[c[2]] = (len(c[3].split(",")), re.search(r"\(([\d.]+)\)", c[5]).group(1), c[6], c[7])
        rows = ["| Method | runs (seen / unseen) | stalled, seen | stalled, unseen | success if stalled, seen / unseen | "
                "success if not stalled, seen | success if not stalled, unseen |", "|---|---|---|---|---|---|---|"]
        for m, v in by.items():
            s, u = v.get("seen", ("—",) * 4), v.get("unseen", ("—",) * 4)
            rows.append(f"| {m} | {s[0]} / {u[0]} | {s[1]} | {u[1]} | {s[2]} / {u[2]} | {s[3]} | {u[3]} |")
        all_tables["T8"] = "\n".join(rows)
    a3 = W / "results/ATTEMPT_STATS.md"  # scripts/attempt_stats.py
    if a3.exists():
        all_tables["T_A3"] = "\n".join(x for x in a3.read_text().splitlines() if x.startswith("|"))
    sens = W / "results/SENSITIVITY_SUMMARY.md"  # 11/03 (review C019-C025): scripts/sensitivity_stats.py
    if sens.exists():
        for sec in re.split(r"(?m)^## ", sens.read_text(encoding="utf-8"))[1:]:
            key = sec.split(None, 1)[0]
            if key.startswith("T_A"):  # T_A6 ... T_A11
                all_tables[key] = "\n".join(x for x in sec.splitlines() if x.startswith("|"))
    if not f.exists():  # release: no manuscript in the repository -> every generated table to results/PAPER_TABLES.md
        out = W / "results/PAPER_TABLES.md"
        out.write_text("# Paper tables (auto: scripts/draft_tables.py after scripts/pooled_test.py)\n\n"
                       + "\n\n".join(f"## {k}\n\n{v}" for k, v in all_tables.items()) + "\n")
        print("draft_tables: wrote", out)
        return
    d = f.read_text()
    for name, body in all_tables.items():
        pat = re.compile(rf"(<!-- table:{name} -->\n).*?(\n<!-- /table:{name} -->)", re.S)
        if not pat.search(d):
            print(f"draft_tables: marker {name} missing")
            continue
        d = pat.sub(lambda m: m.group(1) + body + m.group(2), d)
    f.write_text(d)
    print("draft_tables: rewrote", ", ".join(all_tables))


if __name__ == "__main__":
    main()
