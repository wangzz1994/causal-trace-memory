"""Sensitivity analyses for draft v6 (11/03, review C019-C025) -> results/SENSITIVITY_SUMMARY.md (overwritten).
CPU only, from the logged episodes; the statistics are those of scripts/pooled_test.py (imported: per-game sign-flip
permutation test, 10000 flips, seed 0; bootstrap over games, 2000 resamples, seed 0; Holm).

  T_A6  memory render size per step: share of steps above B = 512 tokens (C020)
  T_A7  mean SR per method under the three scorings, and the environment-only look-at-in-light wins in which the lamp
        was switched on before the target was picked up (C019)
  T_A8  main comparisons under three scorings: strict (Section 6.1, the committed metric), strict with an order-free
        look-at-in-light rule, and the environment's win signal (C019)
  T_A9  every memory against the no-memory retry with and without the greedy run, whose decoding is asymmetric (C021)
  T_A10 attempt decomposition of the C025 configurations on the seen split (C025)
  T_A11 the budget-sweep runs against the no-memory retry on the same runs (C022)
  T_A12 the "failed before?" Causal Recall probe, positive and negative probes (C023, docs/protocols/09)
  T_A13 reflective stalling measured on the first 12 steps of a later attempt (C024)
  causes: failure causes in the rule ledger (offline replay of the greedy CTM runs; C025)
  c034: the unseen Holm family of docs/protocols/10 by the pre-set test and by exact enumeration of the same permutation distribution

Order-free rule: a look-at-in-light episode counts as a success when the environment reports a win and, in the winning
attempt, a desklamp was switched on and an object of the target type was picked up, in either order. Every other task
type keeps the strict rule. Root: $CTM_ROOT, else the repository that contains this script.
"""
import json
import os
import re
import statistics as st
import sys
import time
from collections import Counter
from pathlib import Path

W = Path(os.environ.get("CTM_ROOT", Path(__file__).resolve().parent.parent))
R = W / "results"
sys.path[:0] = [str(W / "src"), str(W / "scripts")]
from ctm.eval.metrics import strict_success, parse_target_types  # noqa: E402
import pooled_test as pt  # noqa: E402  (signflip, boot_ci, holm)

SPLITS = {"seen": ["mt140"], "unseen": ["mt_ood"], "seen+unseen": ["mt140", "mt_ood"]}
K_PREFIX, THINK_PREFIX, REP_PREFIX = 12, 6, 4
NAMES = {"full": "Full history", "sw512": "Sliding window", "om512": "Observation masking", "reflexion512": "Reflexion",
         "retry_nomem": "No-memory retry", "ctm512": "CTM (rule ledger)", "ctm512_cem5": "CTM-CEM v0.5",
         "ctm_then_retry": "CTM attempt 1, then retry", "ctm512_guard": "CTM + stall guard",
         "sw256": "Sliding window, B = 256", "sw1024": "Sliding window, B = 1024", "ctm256": "CTM, B = 256",
         "ctm1024": "CTM, B = 1024", "retry_sw512": "Budget-matched retry", "sw512_cause": "Sliding window + inlined causes",
         "ctm512_maskcause": "CTM, causes masked", "swcause_then_retry": "Window + causes attempt 1, then retry"}


def order_free(ep):
    if strict_success(ep):
        return True
    if ep["task_type"] != "look_at_obj_in_light" or not ep["won"]:
        return False
    obj = parse_target_types(ep["task"], ep["task_type"])[0]
    acts = [s for s in ep["steps"] if s["kind"] == "act" and s.get("trial", 1) == ep["won_at_trial"]]
    on = any(a["text"].startswith("use desklamp") and a["obs"].lower().startswith("you turn on") for a in acts)
    took = any(re.match(rf"^take {obj} \d+ from ", a["text"]) and a["obs"].lower().startswith("you pick up") for a in acts)
    return on and took


def lamp_first(ep):
    acts = [s for s in ep["steps"] if s["kind"] == "act" and s.get("trial", 1) == ep["won_at_trial"]]
    on = next((i for i, a in enumerate(acts) if a["text"].startswith("use desklamp") and a["obs"].lower().startswith("you turn on")), None)
    take = next((i for i, a in enumerate(acts) if a["text"].startswith("take ") and a["obs"].lower().startswith("you pick up")), None)
    return on is not None and take is not None and on < take


def prefix_stalled(steps):
    pre = steps[:K_PREFIX]
    top = Counter(s["text"] for s in pre if s["kind"] == "act").most_common(1)
    return sum(s["kind"] == "think" for s in pre) >= THINK_PREFIX or bool(top and top[0][1] >= REP_PREFIX)


def whole_stalled(steps):
    """The stall definition of Section 7.7 (scripts/stall_stats.py): >= 20 think steps or a command repeated >= 10 times."""
    top = Counter(s["text"] for s in steps if s["kind"] == "act").most_common(1)
    return sum(s["kind"] == "think" for s in steps) >= 20 or bool(top and top[0][1] >= 10)


_runs = {}


def run(name):
    """Per-episode facts of one finished run, or None."""
    if name not in _runs:
        d = R / name
        if not (d / "summary.json").exists():
            _runs[name] = None
            return None
        s = json.load(open(d / "summary.json", encoding="utf-8"))
        eps = {}
        for row in s["episodes"]:
            ep = json.load(open(d / "episodes" / f"ep_{row['idx']:04d}.json", encoding="utf-8"))
            steps = [x for x in ep["steps"] if x["kind"] != "trial_sep"]
            later = []
            for tr in ep.get("trials", [])[1:]:
                ts = [x for x in steps if x.get("trial") == tr["trial"]]
                later.append({"n": len(ts), "won": bool(tr["won"]), "pstall": prefix_stalled(ts), "wstall": whole_stalled(ts)})
            strict = strict_success(ep)
            eps[ep["gamefile"]] = {
                "strict": int(strict), "order_free": int(order_free(ep)), "env": int(ep["won"]),
                "look_env_only": ep["task_type"] == "look_at_obj_in_light" and ep["won"] and not strict,
                "lamp_first": ep["task_type"] == "look_at_obj_in_light" and ep["won"] and not strict and lamp_first(ep),
                "a1": bool(ep["trials"][0]["won"]), "later": later, "over": sum(x.get("mem_tokens", 0) > 512 for x in steps), "n_steps": len(steps),
                "max_render": max((x.get("mem_tokens", 0) for x in steps), default=0)}
        _runs[name] = eps
    return _runs[name]


def seeds_of(split, cfg):
    out = ["greedy"] if run(f"{split}_{cfg}") else []
    pat = re.compile(rf"^{re.escape(split)}_{re.escape(cfg)}_t07_s(\d+)$")
    out += sorted((f"s{m.group(1)}" for d in R.iterdir() if (m := pat.match(d.name)) and run(d.name)), key=lambda s: int(s[1:]))
    return out


def rn(split, cfg, s):
    return f"{split}_{cfg}" if s == "greedy" else f"{split}_{cfg}_t07_{s}"


def strata(splits, a, b, score="strict", only=None):
    rows, used = [], {}
    for sp in splits:
        ss = [s for s in seeds_of(sp, a) if s in seeds_of(sp, b) and (only is None or s in only.get(sp, ()))]
        used[sp] = ss
        for s in ss:
            oa, ob = run(rn(sp, a, s)), run(rn(sp, b, s))
            for g in sorted(oa.keys() & ob.keys()):
                rows.append((f"{sp}:{g}", s, oa[g][score], ob[g][score]))
    return rows, used


def test(splits, a, b, score="strict", only=None):
    rows, used = strata(splits, a, b, score, only)
    if not rows:
        return None
    lo, hi = pt.boot_ci(rows)
    d = sum(r[2] - r[3] for r in rows) / len(rows)
    return {"d": 100 * d, "lo": 100 * lo, "hi": 100 * hi, "p": pt.signflip(rows), "used": used, "n": len(rows)}


def fp(p):
    if p <= 0.000101:
        return "≤ 0.0001"
    return f"{p:.4f}" if p < 0.01 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def fd(t):
    return f"{t['d']:+.1f} [{t['lo']:+.1f}, {t['hi']:+.1f}]".replace("-", "−")


def seeds_label(used):
    def one(ss):
        g = ["greedy"] if "greedy" in ss else []
        n = [int(s[1:]) for s in ss if s != "greedy"]
        return ", ".join(g + ([f"s{n[0]}–s{n[-1]}" if n == list(range(n[0], n[-1] + 1)) and len(n) > 2 else ", ".join(f"s{x}" for x in n)] if n else []))
    vals = {sp: one(ss) for sp, ss in used.items()}
    return next(iter(vals.values())) if len(set(vals.values())) == 1 else "; ".join(f"{'seen' if sp == 'mt140' else 'unseen'} {v}" for sp, v in vals.items())


def t_scoring():
    family = [("ctm512", "retry_nomem"), ("ctm512", "sw512"), ("sw512", "retry_nomem")]
    other = [("ctm_then_retry", "retry_nomem"), ("ctm512", "ctm_then_retry"), ("ctm512_guard", "ctm512"),
             ("ctm512_guard", "ctm_then_retry"), ("reflexion512", "retry_nomem"), ("ctm512_cem5", "ctm512"),
             ("ctm512_cem5", "retry_nomem")]
    c020 = [("ctm512", "retry_sw512"), ("sw512", "retry_sw512"), ("retry_sw512", "retry_nomem"), ("ctm_then_retry", "retry_sw512")]
    c034 = [("sw512_cause", "sw512"), ("ctm512_maskcause", "ctm512"), ("ctm512", "sw512_cause"), ("sw512_cause", "retry_nomem")]  # protocols/10
    scores = ("strict", "order_free", "env")
    res = {}
    for a, b in c034:
        for sc in scores:
            res[(a, b, "unseen", sc)] = test(SPLITS["unseen"], a, b, sc, only={"mt_ood": ["greedy", "s1", "s2"]})
    for a, b in c020:
        for sc in scores:
            res[(a, b, "seen+unseen", sc)] = test(SPLITS["seen+unseen"], a, b, sc)
    for a, b in family:
        for lab, sps in SPLITS.items():
            for sc in scores:
                res[(a, b, lab, sc)] = test(sps, a, b, sc)
    for a, b in other:
        for sc in scores:
            res[(a, b, "seen+unseen", sc)] = test(SPLITS["seen+unseen"], a, b, sc)
    holm = {}
    for lab in SPLITS:
        for sc in scores:
            adj = pt.holm([res[(a, b, lab, sc)]["p"] for a, b in family])
            for (a, b), q in zip(family, adj):
                holm[(a, b, lab, sc)] = q
    for sc in scores:  # 11/04: the Holm family of docs/protocols/07
        for (a, b), q in zip(c020, pt.holm([res[(a, b, "seen+unseen", sc)]["p"] for a, b in c020])):
            holm[(a, b, "seen+unseen", sc)] = q
        for (a, b), q in zip(c034, pt.holm([res[(a, b, "unseen", sc)]["p"] for a, b in c034])):
            holm[(a, b, "unseen", sc)] = q
    rows = ["| Comparison | Split | Runs | strict: Δ pp [95% CI] | p (perm) | p (Holm) | order-free: Δ pp [95% CI] | p (perm) "
            "| p (Holm) | env win: Δ pp [95% CI] | p (perm) | p (Holm) |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (a, b, lab) in [(a, b, lab) for a, b in family for lab in SPLITS] + [(a, b, "seen+unseen") for a, b in c020 + other] + [(a, b, "unseen") for a, b in c034]:
        cells = []
        for sc in scores:
            t = res[(a, b, lab, sc)]
            q = holm.get((a, b, lab, sc))
            cells += [fd(t), fp(t["p"]), ("—" if q is None else f"{q:.4f}" if lab == "unseen" and (a, b) in c034 else fp(q))]  # c034: four decimals, the verdict sits at 0.05
        used = res[(a, b, lab, "strict")]["used"]
        rows.append(f"| {NAMES[a]} vs. {NAMES[b]} | {lab} | {seeds_label(used)} | " + " | ".join(cells) + " |")
    return rows, res, holm


def t_lamp():
    rows = ["| Method | Split | Runs | strict SR | order-free SR | env SR | env-only look-at-in-light wins | of which lamp switched on "
            "before the target was taken |", "|---|---|---|---|---|---|---|---|"]
    for cfg in ("full", "sw512", "om512", "reflexion512", "retry_nomem", "retry_sw512", "ctm512", "ctm512_cem5", "ctm_then_retry",
                "ctm512_guard", "ctm512_maskcause", "sw512_cause", "swcause_then_retry"):
        for sp, lab in (("mt140", "seen"), ("mt_ood", "unseen")):
            ss = seeds_of(sp, cfg)
            if not ss:
                continue
            eps = [e for s in ss for e in run(rn(sp, cfg, s)).values()]
            m = {k: 100 * sum(e[k] for e in eps) / len(eps) for k in ("strict", "order_free", "env")}
            look = sum(e["look_env_only"] for e in eps)
            first = sum(e["lamp_first"] for e in eps)
            rows.append(f"| {NAMES[cfg]} | {lab} | {len(ss)} | {m['strict']:.1f} | {m['order_free']:.1f} | {m['env']:.1f} | {look} | {first} |")
    return rows


def t_seeds():
    rows = ["| Memory vs. retry (seen+unseen) | Runs | Δ pp [95% CI] | p (perm) | Runs, seeds only | Δ pp [95% CI] | p (perm) |",
            "|---|---|---|---|---|---|---|"]
    only = {sp: [f"s{i}" for i in range(1, 6)] for sp in ("mt140", "mt_ood")}
    res = {}
    for a, b in [("full", "retry_nomem"), ("sw512", "retry_nomem"), ("om512", "retry_nomem"), ("reflexion512", "retry_nomem"),
                 ("ctm512", "retry_nomem"), ("ctm512_cem5", "retry_nomem"), ("ctm_then_retry", "retry_nomem"),
                 ("ctm512_guard", "retry_nomem"), ("ctm512", "ctm_then_retry"), ("ctm512", "retry_sw512"), ("sw512", "retry_sw512"),
                 ("retry_sw512", "retry_nomem"), ("ctm_then_retry", "retry_sw512"), ("sw512_cause", "retry_nomem"), ("swcause_then_retry", "retry_nomem")]:
        t0 = test(SPLITS["seen+unseen"], a, b)
        t1 = test(SPLITS["seen+unseen"], a, b, only=only)
        res[(a, b)] = (t0, t1)
        lab = NAMES[a] if b == "retry_nomem" else f"{NAMES[a]} vs. {NAMES[b]}"
        rows.append(f"| {lab} | {seeds_label(t0['used'])} | {fd(t0)} | {fp(t0['p'])} | {seeds_label(t1['used'])} | {fd(t1)} | {fp(t1['p'])} |")
    return rows, res


def t_budget():
    rows = ["| Budget B | Comparison | Δ pp seen, p | Δ pp unseen, p | Δ pp seen+unseen [95% CI] | p (perm) |", "|---|---|---|---|---|---|"]
    only = {"mt140": ["greedy", "s1", "s2"], "mt_ood": ["s1", "s2"]}  # the runs every budget has
    res = {}
    for b in (256, 512, 1024):
        for a, c in ((f"sw{b}", "retry_nomem"), (f"ctm{b}", "retry_nomem"), (f"ctm{b}", f"sw{b}")):
            ts = {lab: test(sps, a, c, only=only) for lab, sps in SPLITS.items()}
            res[(a, c)] = ts
            name = "Sliding window" if a.startswith("sw") else "CTM"
            other = "no-memory retry" if c == "retry_nomem" else "sliding window"
            sd, ud = (f"{ts[x]['d']:+.1f}".replace("-", "−") for x in ("seen", "unseen"))
            rows.append(f"| {b} | {name} vs. {other} | {sd}, {fp(ts['seen']['p'])} | "
                        f"{ud}, {fp(ts['unseen']['p'])} | {fd(ts['seen+unseen'])} | {fp(ts['seen+unseen']['p'])} |")
    ts = {lab: test(sps, "full", "retry_nomem", only=only) for lab, sps in SPLITS.items()}  # a window without a limit
    sd, ud = (f"{ts[x]['d']:+.1f}".replace("-", "−") for x in ("seen", "unseen"))
    rows.append(f"| no limit | Full history vs. no-memory retry | {sd}, {fp(ts['seen']['p'])} | {ud}, {fp(ts['unseen']['p'])} | "
                f"{fd(ts['seen+unseen'])} | {fp(ts['seen+unseen']['p'])} |")
    return rows, res


def t_prefix_stall():
    rows = [f"| Method | won later attempts: median length (steps) | won later attempts with ≥ 20 steps (%) | later attempts reaching step "
            f"{K_PREFIX}, seen / unseen | stalled in the first {K_PREFIX} steps (%), seen / unseen | success if stalled (%), "
            "seen / unseen | success if not stalled (%), seen / unseen |", "|---|---|---|---|---|---|---|"]
    res = {}
    for cfg in ("full", "sw512", "om512", "reflexion512", "retry_nomem", "retry_sw512", "ctm512", "ctm512_cem5", "ctm_then_retry",
                "ctm512_guard"):
        won_len, cell = [], {}
        for sp in ("mt140", "mt_ood"):
            att = [a for s in seeds_of(sp, cfg) for e in run(rn(sp, cfg, s)).values() for a in e["later"]]
            won_len += [a["n"] for a in att if a["won"]]
            reach = [a for a in att if not (a["won"] and a["n"] < K_PREFIX)]
            stl = [a for a in reach if a["pstall"]]
            ok = [a for a in reach if not a["pstall"]]
            cell[sp] = (len(reach), 100 * len(stl) / max(len(reach), 1), 100 * sum(a["won"] for a in stl) / max(len(stl), 1),
                        100 * sum(a["won"] for a in ok) / max(len(ok), 1))
        res[cfg] = cell
        s, u = cell["mt140"], cell["mt_ood"]
        rows.append(f"| {NAMES[cfg]} | {st.median(won_len):.0f} | {100 * sum(x >= 20 for x in won_len) / len(won_len):.1f} | "
                    f"{s[0]} / {u[0]} | {s[1]:.1f} / {u[1]:.1f} | {s[2]:.1f} / {u[2]:.1f} | {s[3]:.1f} / {u[3]:.1f} |")
    return rows, res


def t_render():
    rows = ["| Method | Runs (seen + unseen) | steps rendering > 512 tokens (%) | per-episode maximum render: median / max (tokens) |",
            "|---|---|---|---|"]
    for cfg in ("full", "retry_nomem", "ctm_then_retry", "retry_sw512", "sw512", "om512", "reflexion512", "ctm512", "ctm512_guard",
                "ctm512_maskcause", "sw512_cause", "swcause_then_retry"):
        eps = [e for sp in ("mt140", "mt_ood") for s in seeds_of(sp, cfg) for e in run(rn(sp, cfg, s)).values()]
        n_runs = sum(len(seeds_of(sp, cfg)) for sp in ("mt140", "mt_ood"))
        over, tot = sum(e["over"] for e in eps), sum(e["n_steps"] for e in eps)
        mx = [e["max_render"] for e in eps]
        rows.append(f"| {NAMES[cfg]} | {n_runs} | {100 * over / tot:.1f} | {st.median(mx):.0f} / {max(mx)} |")
    return rows


def t_cause_vs_retry():
    only = {sp: ["greedy", "s1", "s2"] for sp in ("mt140", "mt_ood")}
    rows = ["| Comparison (greedy, s1, s2) | Split | Δ pp [95% CI] | p (perm) | order-free Δ pp | p (perm) |", "|---|---|---|---|---|---|"]
    for a, b in (("sw512_cause", "retry_nomem"), ("sw512_cause", "retry_sw512"), ("sw512_cause", "ctm_then_retry"), ("ctm512_maskcause", "retry_nomem"),
                 ("swcause_then_retry", "retry_nomem"), ("swcause_then_retry", "ctm_then_retry")):
        for lab, sps in SPLITS.items():
            t, o = test(sps, a, b, only=only), test(sps, a, b, "order_free", only)
            rows.append(f"| {NAMES[a]} vs. {NAMES[b]} | {lab} | {fd(t)} | {fp(t['p'])} | {fd(o)} | {fp(o['p'])} |")
    return rows


def t_c034_exact():
    """The unseen family of docs/protocols/10: the pre-set test (10000 flips, seed 0) and the exact two-sided p of the same sign-flip
    distribution, by convolution over the games. The criteria of the protocol are judged on the pre-set column."""
    fam = [("sw512_cause", "sw512"), ("ctm512_maskcause", "ctm512"), ("ctm512", "sw512_cause"), ("sw512_cause", "retry_nomem")]
    pre, ex, n = [], [], []
    for a, b in fam:
        rows, _ = strata(SPLITS["unseen"], a, b, only={"mt_ood": ["greedy", "s1", "s2"]})
        by = {}
        for g, _, xa, xb in rows:
            by[g] = by.get(g, 0) + xa - xb
        nz = [v for v in by.values() if v]
        dist = Counter({0: 1})
        for v in nz:
            nd = Counter()
            for k, c in dist.items():
                nd[k + v] += c
                nd[k - v] += c
            dist = nd
        obs = abs(sum(by.values()))
        ex.append(sum(c for k, c in dist.items() if abs(k) >= obs) / 2 ** len(nz))
        pre.append(pt.signflip(rows))
        n.append(len(nz))
    out = ["| Comparison (unseen; greedy, s1, s2) | games with a difference | p, pre-set test | p (Holm), pre-set test | p, exact | p (Holm), exact |", "|---|---|---|---|---|---|"]
    for (a, b), k, p, q, e, h in zip(fam, n, pre, pt.holm(pre), ex, pt.holm(ex)):
        out.append(f"| {NAMES[a]} vs. {NAMES[b]} | {k} | {p:.4f} | {q:.4f} | {e:.5f} | {h:.4f} |")
    return out


def t_decomposition():
    """Where the cause configurations gain, per split, the three runs every configuration has (greedy, s1, s2). Lost games and the share
    won later are per run, then averaged (as in docs/protocols/10, Table A3 and Figure 2); the stall shares pool the attempts, as Table 8."""
    rows = ["| Method | Split | strict SR | SR@1 (env) | games lost in attempt 1, per run | of these, won in attempts 2-3 (%) | later attempts stalled (%), Section 7.7 definition | "
            "later attempts stalled in their first 12 steps (%) |", "|---|---|---|---|---|---|---|---|"]
    for cfg in ("sw512", "ctm512_maskcause", "ctm512", "sw512_cause", "retry_nomem", "retry_sw512", "ctm_then_retry", "swcause_then_retry"):
        for sp, lab in (("mt140", "seen"), ("mt_ood", "unseen")):
            per = [list(run(rn(sp, cfg, sd)).values()) for sd in ("greedy", "s1", "s2")]
            eps = [e for p in per for e in p]
            lost = [[e for e in p if not e["a1"]] for p in per]
            rec = [100 * sum(any(a["won"] for a in e["later"]) for e in x) / len(x) for x in lost]
            att = [a for e in eps for a in e["later"]]
            rows.append(f"| {NAMES[cfg]} | {lab} | {100 * sum(e['strict'] for e in eps) / len(eps):.1f} | {100 * sum(e['a1'] for e in eps) / len(eps):.1f} | "
                        f"{st.mean(len(x) for x in lost):.1f} | {st.mean(rec):.1f} | {100 * sum(a['wstall'] for a in att) / len(att):.1f} | "
                        f"{100 * sum(a['pstall'] for a in att) / len(att):.1f} |")
    return rows


def t_failed_before():
    """The 'failed before?' probe (docs/protocols/09), from the probe records; correct answers / probes."""
    rec = {sp: json.load(open(R / f"cr60fb_{sp}" / "records.json", encoding="utf-8")) for sp in ("mt140", "mt_ood")}
    names = {"empty": "Empty (negative control)", "full": "Full history", "sw512": "Sliding window", "om512": "Observation masking",
             "rs512": "Recursive summary", "reflexion512": "Reflexion", "ctm512": "CTM (rule ledger)", "ctm512_cem4": "CTM-CEM v0.4",
             "ctm512_maskcause": "CTM, causes masked", "sw512_cause": "Sliding window + inlined causes"}
    rows = ["| Memory | seen, failed before: correct / probes (%) | seen, did not fail: correct / probes | unseen, failed before: correct / probes (%) | "
            "unseen, did not fail: correct / probes |", "|---|---|---|---|---|"]
    for cfg, lab in names.items():
        cells = []
        for sp in ("mt140", "mt_ood"):
            p = [x for x in rec[sp] if x["config"] == cfg and not x["negative"]]
            q = [x for x in rec[sp] if x["config"] == cfg and x["negative"]]
            k = sum(bool(x["correct"]) for x in p)
            cells += [f"{k} / {len(p)} ({100 * k / len(p):.1f})", f"{sum(bool(x['correct']) for x in q)} / {len(q)}"]
        rows.append(f"| {lab} | " + " | ".join(cells) + " |")
    return rows


def causes():
    from ctm.memory.ctm_lite import CTMLite
    from ctm.types import Step
    c, n_go_unknown = Counter(), 0
    for name in ("mt140_ctm512", "mt_ood_ctm512"):
        for f in sorted((R / name / "episodes").glob("ep_*.json")):
            e = json.load(open(f, encoding="utf-8"))
            m = CTMLite(tokenizer=None)
            m.reset(e["task"])
            for s in e["steps"]:
                m.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
            for a, cause in m.ledger.fail_cause.items():
                k = re.sub(r"\b[a-z]+ \d+", "X", cause).replace("the starting position", "X")
                c[k] += 1
                n_go_unknown += cause == "cause unknown" and a.startswith("go to ")
    tot = sum(c.values())
    rows = ["| derived cause | entries | share (%) |", "|---|---|---|"]
    rows += [f"| {k} | {v} | {100 * v / tot:.1f} |" for k, v in c.most_common()]
    rows.append(f"| (of 'cause unknown': failed 'go to' commands, which the replay cannot classify as 'no such location' because "
                f"the room header is not logged) | {n_go_unknown} | {100 * n_go_unknown / tot:.1f} |")
    return rows, tot


def desklamp_recovery():
    """The games of results/DESKLAMP_DIAG.md (look-at-in-light, attempt 1 lost after a failed 'use desklamp'; greedy and
    s1-s5, seen and unseen): wins in attempts 2-3 under the strict and the order-free rule."""
    rows = ["| method | games | strict win in attempts 2-3 (%) | order-free win in attempts 2-3 (%) |", "|---|---|---|---|"]
    for cfg in ("ctm512", "retry_nomem"):
        n = s_ = o = 0
        for sp in ("mt140", "mt_ood"):
            for s in seeds_of(sp, cfg):
                for f in sorted((R / rn(sp, cfg, s) / "episodes").glob("ep_*.json")):
                    e = json.load(open(f, encoding="utf-8"))
                    if not e["task_type"].startswith("look_at") or e["trials"][0]["won"]:
                        continue
                    a1 = [x for x in e["steps"] if x.get("trial") == 1 and x["kind"] == "act"]
                    if any(x["text"].startswith("use desklamp") and "Nothing happens" in x["obs"] for x in a1):
                        n, s_, o = n + 1, s_ + strict_success(e), o + order_free(e)
        rows.append(f"| {NAMES[cfg]} | {n} | {s_} ({100 * s_ / n:.1f}) | {o} ({100 * o / n:.1f}) |")
    return rows


def main():
    a6, _, _ = t_scoring()
    a8, _ = t_seeds()
    a9, _ = t_budget()
    a10, _ = t_prefix_stall()
    cz, ntot = causes()
    out = [f"# Sensitivity analyses (auto: scripts/sensitivity_stats.py) — {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", "",
           "Statistics as in scripts/pooled_test.py (Δ = mean paired SR difference A − B; bootstrap CI over games; game-clustered "
           "sign-flip permutation p; Holm within the three-comparison families of Section 6.5).", "",
           "## T_A6 Memory render size per step", "", *t_render(), "",
           "## T_A7 Mean SR per method under three scorings; environment-only look-at-in-light wins", "", *t_lamp(), "",
           "## T_A8 Main comparisons under three scorings", "", *a6, "",
           "## T_A9 Memory vs. no-memory retry with and without the greedy run (strict)", "", *a8, "",
           "## T_A10 Attempt decomposition of the cause configurations (greedy, s1, s2)", "", *t_decomposition(), "",
           f"## T_A11 Budget sweep vs. the no-memory retry (strict; seen greedy, s1, s2; unseen s1, s2)", "", *a9, "",
           "## T_A12 The failed-before probe of Causal Recall", "", *t_failed_before(), "",
           f"## T_A13 Stalling in the first {K_PREFIX} steps of a later attempt (≥ {THINK_PREFIX} think steps or one command "
           f"repeated ≥ {REP_PREFIX} times)", "", *a10, "",
           "## Three shared runs: window with causes and masked CTM against the retries and the control", "", *t_cause_vs_retry(), "",
           "## Unseen cause family (docs/protocols/10): pre-set test and exact enumeration", "", *t_c034_exact(), "",
           "## Desklamp recovery (games of results/DESKLAMP_DIAG.md) under the strict and the order-free rule", "",
           *desklamp_recovery(), "",
           f"## Failure causes in the rule ledger (greedy CTM runs, seen + unseen; {ntot} distinct failed commands)", "", *cz, ""]
    (R / "SENSITIVITY_SUMMARY.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
