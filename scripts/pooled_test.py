"""Pooled test across seeds -> results/POOLED_SUMMARY.md (overwritten).

Stratum = (game, seed), seed in {greedy, s1, s2, ...}: a 2x2 table method (A/B) x strict success, one game per
method. Stratified Cochran–Mantel–Haenszel test (1 df, with continuity correction) and the Mantel–Haenszel common
odds ratio; for 1:1 matched strata CMH equals McNemar on the pooled discordant pairs. The effect size is the mean
paired difference SR_A − SR_B over all strata, with a 95% CI from a bootstrap over games (all seeds of a game are
resampled together; 2000 resamples, random seed 0). A seed counts only when both methods have finished that seed.

10/30 (review C001): CMH treats the (game, seed) strata as independent, but the seeds of one game are
correlated. The main test is now clustered by game: a sign-flip permutation test on the per-game mean paired
difference d_g (mean over the game's seeds of A - B; 10000 sign flips, random seed 0; two-sided p = (1 + #|T*| >= |T|)
/ (1 + 10000)). Sensitivity: a GEE logistic model (success ~ method, exchangeable working correlation within game,
robust standard errors; statsmodels). Holm uses the permutation p.
"""
import math
import os
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
sys.path.append("/workspace/.pylib")  # statsmodels (pip --target); appended so system packages win
from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import load_episodes  # noqa: E402

R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
PAIRS = [("ctm512_cem4", "sw512"), ("ctm512", "sw512"), ("ctm512_cem4", "ctm512"),
         ("ctm512_cem4", "retry_nomem"), ("ctm512_cem4", "reflexion512"),
         ("ctm512", "retry_nomem"), ("ctm512", "reflexion512"), ("ctm512", "reflexion_grounded512"),
         ("ctm512_cem5", "retry_nomem"), ("ctm512_cem5", "ctm512"), ("ctm512_cem5", "ctm512_cem4"),
         # 10/28 main line: raw-trajectory memories and Reflexion vs the no-memory retry; the frozen ledger (v2)
         ("full", "retry_nomem"), ("sw512", "retry_nomem"), ("reflexion512", "retry_nomem"),
         ("om512", "retry_nomem"), ("ctm512", "om512"), ("ctm512_cem5", "sw512"),
         # 10/30 (review C002): CTM-then-retry control (attempt 1 from the CTM run, attempts 2-3 as no-memory retries)
         ("ctm_then_retry", "retry_nomem"), ("ctm512", "ctm_then_retry"),
         # 10/30 B5 stall guard (selected configuration; exploratory)
         ("ctm512_guard", "ctm512"), ("ctm512_guard", "retry_nomem"),
         # 11/02 (review C016): the guard against the CTM-then-retry control
         ("ctm512_guard", "ctm_then_retry"),
         # 11/02 B6: the same guard with the 3B agent
         ("q3b_ctm512_guard", "q3b_ctm512"), ("q3b_ctm512_guard", "q3b_retry_nomem"),
         # 10/29: Qwen2.5-3B as agent (and CEM extractor)
         ("q3b_ctm512", "q3b_sw512"), ("q3b_ctm512", "q3b_full"), ("q3b_ctm512", "q3b_retry_nomem"),
         ("q3b_ctm512", "q3b_reflexion512"), ("q3b_ctm512_cem4", "q3b_sw512"), ("q3b_ctm512_cem4", "q3b_ctm512"),
         # 11/03 B4 / C014: budget sweep seeds s1-s2 (pairs only the runs both sides have)
         ("ctm256", "sw256"), ("ctm1024", "sw1024"), ("ctm256", "ctm512"), ("ctm1024", "ctm512"),
         # 11/03 C020 (docs/protocols/07): retry with a B = 512 sliding window in every attempt
         ("ctm512", "retry_sw512"), ("sw512", "retry_sw512"), ("retry_sw512", "retry_nomem"),
         ("ctm_then_retry", "retry_sw512"),
         # 11/03 C025 (protocols/08; seen) and 11/04 C034 (protocols/10; unseen + pooled): cause ablation
         ("ctm512_maskcause", "ctm512"), ("sw512_cause", "sw512"), ("ctm512", "sw512_cause"),
         ("ctm512_maskcause", "sw512"), ("sw512_cause", "retry_nomem"),
         # 11/04 C034: window-with-cause attempt 1, then no-memory retries
         ("swcause_then_retry", "retry_nomem"), ("swcause_then_retry", "retry_sw512"),
         ("swcause_then_retry", "ctm_then_retry"), ("sw512_cause", "swcause_then_retry")]
SPLITS = {"ID": ["mt140"], "OOD": ["mt_ood"], "ID+OOD": ["mt140", "mt_ood"]}
# TextCraft (10/28): ctm with ledger trimming v2 against the baselines, over every seed finished for both
TC_PAIRS = [("ctm512_v2_guard", "ctm512_v2"), ("ctm512_v2_guard", "retry_nomem"),  # 11/02 B6
            ("ctm512_v2", "retry_nomem"), ("ctm512_v2", "sw512"), ("ctm512_v2", "full"), ("ctm512_v2", "reflexion512"),
            ("ctm512_v2", "ctm512"), ("sw512", "retry_nomem"), ("reflexion512", "retry_nomem"),
            ("full", "retry_nomem"), ("ctm512_cem5", "retry_nomem"), ("ctm512_cem5", "ctm512_v2"),
            ("ctm512_cem5", "sw512")]
TC_SPLITS = {"TextCraft": ["tc60"]}
# 11/02 (review C003): ledger ablations, seen only, on the runs both sides have (greedy, s1, s2)
ABL_PAIRS = [(f"ctm512_{v}", "ctm512") for v in ("no_failures", "no_sightings", "no_searched", "no_outcomes",
                                                  "only_failures")] + [("ctm512_only_failures", "sw512")]
ABL_SPLITS = {"ID": ["mt140"]}
# 10/30: pre-specified primary hypothesis family (seen+unseen pooled), Holm-corrected; the same three comparisons
# within each split form secondary families (also Holm-corrected); every other comparison is exploratory
FAMILY = [("ctm512", "retry_nomem"), ("ctm512", "sw512"), ("sw512", "retry_nomem")]
# 11/03 C020 (docs/protocols/07): the four budget-matched-retry comparisons on ID+OOD form their own Holm family
# 11/04 C034 (docs/protocols/10): unseen (OOD) Holm family, fixed before the unseen runs
FAMILY_C034 = [("sw512_cause", "sw512"), ("ctm512_maskcause", "ctm512"), ("ctm512", "sw512_cause"),
               ("sw512_cause", "retry_nomem")]
FAMILY_C020 = [("ctm512", "retry_sw512"), ("sw512", "retry_sw512"), ("retry_sw512", "retry_nomem"),
               ("ctm_then_retry", "retry_sw512")]


def holm(ps):
    """Holm step-down adjusted p-values, in the input order."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj
_cache = {}


def outcomes(name):
    """{gamefile: strict success} for a finished run, else None."""
    if name not in _cache:
        d = R / name
        if not (d / "summary.json").exists() or not (d / "episodes").is_dir():  # release: trajectories ship separately
            _cache[name] = None
        else:
            _, eps = load_episodes(d)
            _cache[name] = {e["gamefile"]: strict_success(e) for e in eps}
    return _cache[name]


def seeds_of(split, cfg):
    out = ["greedy"] if outcomes(f"{split}_{cfg}") else []
    pat = re.compile(rf"^{re.escape(split)}_{re.escape(cfg)}_t07_s(\d+)$")
    out += sorted((f"s{m.group(1)}" for d in R.iterdir() if (m := pat.match(d.name)) and outcomes(d.name)),
                  key=lambda s: int(s[1:]))
    return out


def run_name(split, cfg, seed):
    return f"{split}_{cfg}" if seed == "greedy" else f"{split}_{cfg}_t07_{seed}"


def strata(splits, a, b):
    """List of (game_key, seed, xa, xb) and the seeds used per split."""
    rows, used = [], {}
    for sp in splits:
        seeds = [s for s in seeds_of(sp, a) if s in seeds_of(sp, b)]
        used[sp] = seeds
        for s in seeds:
            oa, ob = outcomes(run_name(sp, a, s)), outcomes(run_name(sp, b, s))
            for g in sorted(oa.keys() & ob.keys()):
                rows.append((f"{sp}:{g}", s, int(oa[g]), int(ob[g])))
    return rows, used


def cmh(rows):
    # per stratum: a = A successes (0/1), row totals 1/1, column total m1 = xa + xb, n = 2
    num, var, r_num, r_den = 0.0, 0.0, 0.0, 0.0
    for _, _, xa, xb in rows:
        m1 = xa + xb
        num += xa - m1 / 2
        var += m1 * (2 - m1) / (4 * 1)  # n1 n2 m1 m2 / (n^2 (n-1)) with n1=n2=1, n=2
        r_num += xa * (1 - xb) / 2
        r_den += xb * (1 - xa) / 2
    if var == 0:
        return 0.0, 1.0, float("nan")
    chi2 = (abs(num) - 0.5) ** 2 / var if abs(num) > 0.5 else 0.0
    p = math.erfc(math.sqrt(chi2 / 2))
    orr = r_num / r_den if r_den else float("inf")
    return chi2, p, orr


def boot_ci(rows, n=2000, seed=0):
    by_game = {}
    for g, _, xa, xb in rows:
        by_game.setdefault(g, []).append(xa - xb)
    games = list(by_game)
    rng = random.Random(seed)
    stats = []
    for _ in range(n):
        tot = cnt = 0
        for g in (rng.choice(games) for _ in games):
            tot += sum(by_game[g])
            cnt += len(by_game[g])
        stats.append(tot / cnt)
    stats.sort()
    return stats[int(0.025 * n)], stats[int(0.975 * n) - 1]


def signflip(rows, n=10000, seed=0):
    """Two-sided sign-flip permutation p on per-game mean differences (games are the exchangeable units)."""
    import numpy as np
    by_game = {}
    for g, _, xa, xb in rows:
        by_game.setdefault(g, []).append(xa - xb)
    dg = np.array([sum(v) / len(v) for v in by_game.values()])
    t = abs(dg.mean())
    signs = np.random.default_rng(seed).choice((-1.0, 1.0), size=(n, len(dg)))
    tp = np.abs(signs @ dg) / len(dg)
    return (1 + int((tp >= t - 1e-12).sum())) / (1 + n)


def gee(rows):
    """GEE logistic, success ~ method (A = 1), exchangeable correlation within game; (OR, p) with robust SE."""
    try:
        import numpy as np
        import statsmodels.api as sm
        y, x, grp = [], [], []
        gid = {}
        for g, _, xa, xb in rows:
            k = gid.setdefault(g, len(gid))
            y += [xa, xb]; x += [1.0, 0.0]; grp += [k, k]
        X = sm.add_constant(np.array(x))
        res = sm.GEE(np.array(y, float), X, groups=np.array(grp), family=sm.families.Binomial(),
                     cov_struct=sm.cov_struct.Exchangeable()).fit()
        return float(np.exp(res.params[1])), float(res.pvalues[1])
    except Exception as e:  # e.g. no discordant pairs
        print("gee failed:", e)
        return float("nan"), float("nan")


def main():
    lines = [f"# Pooled seed test (stratified CMH over game × seed) — {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}",
             "", "Strata: (game, seed); seeds = greedy + every T=0.7 seed finished for both methods. "
             "Δ = mean paired SR difference (A − B, percentage points), 95% CI = bootstrap over games.", "",
             "Split names: ID = ALFWorld valid_seen (paper: **seen**), OOD = valid_unseen (paper: **unseen**), "
             "ID+OOD = both (paper: seen+unseen).", "",
             "p (perm) = sign-flip permutation test clustered by game (main test); p (GEE) / GEE OR = GEE logistic with "
             "exchangeable correlation within game (sensitivity); p = CMH over (game, seed) strata (assumes independent strata).", "",
             "| A vs B | split | seeds used | strata | A wins / B wins (discordant) | SR A / SR B | Δ [95% CI] | CMH χ² | p | MH OR | p (perm) | p (GEE) | GEE OR |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    raw = {}
    for a, b, splits in [(a, b, SPLITS) for a, b in PAIRS] + [(a, b, TC_SPLITS) for a, b in TC_PAIRS] + \
            [(a, b, ABL_SPLITS) for a, b in ABL_PAIRS]:
        for label, sps in splits.items():
            rows, used = strata(sps, a, b)
            if not rows:
                lines.append(f"| {a} vs {b} | {label} | - | 0 | | | | | | | | | |")
                continue
            chi2, p, orr = cmh(rows)
            pp = signflip(rows)
            gor, gp = gee(rows)
            raw.setdefault((a, b, label), (p, pp, gp))
            wa = sum(1 for r in rows if r[2] > r[3])
            wb = sum(1 for r in rows if r[3] > r[2])
            sa = 100 * sum(r[2] for r in rows) / len(rows)
            sb = 100 * sum(r[3] for r in rows) / len(rows)
            lo, hi = boot_ci(rows)
            seeds = "; ".join(f"{sp}: {','.join(s)}" for sp, s in used.items())
            lines.append(f"| {a} vs {b} | {label} | {seeds} | {len(rows)} | {wa} / {wb} | {sa:.1f} / {sb:.1f} | "
                         f"{sa - sb:+.1f} [{100*lo:+.1f}, {100*hi:+.1f}] | {chi2:.2f} | {p:.4f} | {orr:.2f} | {pp:.4f} | {gp:.4f} | {gor:.2f} |")
    lines += ["", "## Holm-adjusted p (pre-specified family)", "",
              "Primary family: ctm512 vs retry_nomem, ctm512 vs sw512, sw512 vs retry_nomem, pooled over ID+OOD. "
              "Secondary families: the same three comparisons within ID and within OOD. All other rows are exploratory. "
              "p (Holm) adjusts the clustered permutation p (main); p (Holm, CMH) adjusts the CMH p (as before 10/30).",
              "", "| A vs B | split | family | p (perm) | p (Holm) | p (GEE) | p (CMH) | p (Holm, CMH) |", "|---|---|---|---|---|---|---|---|"]
    for label, fam in (("ID+OOD", "primary"), ("ID", "secondary (seen)"), ("OOD", "secondary (unseen)")):
        ps = [raw.get((a, b, label)) for a, b in FAMILY]
        if None in ps:
            continue
        for (a, b), (p, pp, gp), h, hc in zip(FAMILY, ps, holm([x[1] for x in ps]), holm([x[0] for x in ps])):
            lines.append(f"| {a} vs {b} | {label} | {fam} | {pp:.4f} | {h:.4f} | {gp:.4f} | {p:.4f} | {hc:.4f} |")
    ps = [raw.get((a, b, "ID+OOD")) for a, b in FAMILY_C020]
    if None not in ps:
        lines += ["", "## Holm-adjusted p (C020 family, docs/protocols/07)", "",
                  "| A vs B | split | p (perm) | p (Holm) | p (GEE) | p (CMH) |", "|---|---|---|---|---|---|"]
        for (a, b), (p, pp, gp), h in zip(FAMILY_C020, ps, holm([x[1] for x in ps])):
            lines.append(f"| {a} vs {b} | ID+OOD | {pp:.4f} | {h:.4f} | {gp:.4f} | {p:.4f} |")
    ps = [raw.get((a, b, "OOD")) for a, b in FAMILY_C034]
    if None not in ps:
        lines += ["", "## Holm-adjusted p (C034 unseen family, docs/protocols/10)", "",
                  "| A vs B | split | p (perm) | p (Holm) | p (GEE) | p (CMH) |", "|---|---|---|---|---|---|"]
        for (a, b), (p, pp, gp), h in zip(FAMILY_C034, ps, holm([x[1] for x in ps])):
            lines.append(f"| {a} vs {b} | OOD | {pp:.4f} | {h:.4f} | {gp:.4f} | {p:.4f} |")
    # env-reported vs strict SR of every ALFWorld run used above (strict = env win AND the completing action; e.g.
    # look_at_obj_in_light requires 'use desklamp' while holding the object)
    lines += ["", "## Env-reported vs strict SR (ALFWorld runs used above)", "",
              "| run | games | strict SR | env SR | env − strict (pp) |", "|---|---|---|---|---|"]
    names = sorted({run_name(sp, c, sd) for a, b in PAIRS for c in (a, b) for sps in SPLITS.values() for sp in sps
                    for sd in seeds_of(sp, c)})
    for n in names:
        _, eps = load_episodes(R / n)
        st = 100 * sum(strict_success(e) for e in eps) / len(eps)
        ev = 100 * sum(bool(e["won"]) for e in eps) / len(eps)
        lines.append(f"| {n} | {len(eps)} | {st:.1f} | {ev:.1f} | {ev - st:+.1f} |")
    (R / "POOLED_SUMMARY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
    # follow-up summaries; each one is skipped (with a message) if the runs it needs are not there
    import importlib
    for mod in ("attempt_stats", "cost_stats", "sr1_compare", "b5_dev_mcnemar", "draft_tables"):
        try:
            importlib.import_module(mod).main()
        except Exception as e:
            print(f"{mod} skipped: {type(e).__name__}: {e}")
