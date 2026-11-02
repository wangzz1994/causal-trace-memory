"""Summarize one or more day3 result directories into a single table.

Columns:
  SR, SR per task_type (6 columns), mean steps, mean prompt tokens/step,
  repeat-action ratio, total elapsed.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.eval.metrics import mt_summary, strict_success, sw_summary  # noqa: E402

TASK_TYPES = [
    "pick_and_place_simple",
    "look_at_obj_in_light",
    "pick_clean_then_place_in_recep",
    "pick_heat_then_place_in_recep",
    "pick_cool_then_place_in_recep",
    "pick_two_obj_and_place",
]


def repeat_action_ratio(steps):
    """Fraction of act steps whose text has appeared earlier in the episode."""
    seen = set()
    n_act = 0
    n_repeat = 0
    for s in steps:
        if s["kind"] != "act":
            continue
        n_act += 1
        if s["text"] in seen:
            n_repeat += 1
        else:
            seen.add(s["text"])
    return n_repeat / n_act if n_act else 0.0


def first_compression_step(steps):
    for s in steps:
        if s.get("mem_compressed"):
            return s["idx"]
    return None


def load_episodes(out_dir: Path):
    with open(out_dir / "summary.json") as f:
        s = json.load(f)
    eps = []
    for e in s["episodes"]:
        with open(out_dir / "episodes" / f"ep_{e['idx']:04d}.json") as f:
            ep = json.load(f)
        eps.append(ep)
    return s, eps


def analyze(name, out_dir):
    s, eps_full = load_episodes(out_dir)
    eps = s["episodes"]  # summary rows (fast)
    won = [e for e in eps if e["won"]]
    sr = len(won) / len(eps) if eps else 0.0

    by_type = {t: [] for t in TASK_TYPES}
    for e in eps:
        by_type.setdefault(e["task_type"], []).append(e)

    per_type_sr = {t: (sum(1 for e in by_type[t] if e["won"]) / len(by_type[t])
                       if by_type[t] else None)
                   for t in TASK_TYPES}

    all_pts = []
    repeat_ratios = []
    compressed_ever = []
    first_compress_won, first_compress_lost = [], []
    rs_calls = rs_pt = rs_gt = 0
    rs_time = 0.0
    for ep, erow in zip(eps_full, eps):
        for st in ep["steps"]:
            if st["kind"] != "trial_sep":
                all_pts.append(st["prompt_tokens"])
        repeat_ratios.append(repeat_action_ratio(ep["steps"]))
        any_c = any(st.get("mem_compressed") for st in ep["steps"])
        compressed_ever.append((erow["won"], any_c))
        fc = first_compression_step(ep["steps"])
        if fc is not None:
            (first_compress_won if erow["won"] else first_compress_lost).append(fc)
        ms = ep.get("memory_stats", {})
        rs_calls += ms.get("summary_calls", 0)
        rs_pt += ms.get("summary_prompt_tokens", 0)
        rs_gt += ms.get("summary_gen_tokens", 0)
        rs_time += ms.get("summary_time_s", 0.0)

    cond_eps = [w for (w, c) in compressed_ever if c]
    cond_sr = (sum(1 for x in cond_eps if x) / len(cond_eps)) if cond_eps else None
    strict = [strict_success(ep) for ep in eps_full]
    fake_wins = [erow["idx"] for ep, erow, st in zip(eps_full, eps, strict) if ep["won"] and not st]

    return {
        "SR_strict": sum(strict) / len(strict) if strict else 0.0,
        "fake_wins": fake_wins,
        "mt": mt_summary(eps_full, k=s["trials"]) if s.get("trials") else None,
        "name": name,
        "n": len(eps),
        "SR": sr,
        "SR_by_type": per_type_sr,
        "mean_steps": statistics.mean(e["n_steps"] for e in eps) if eps else 0,
        "mean_prompt_tokens": statistics.mean(all_pts) if all_pts else 0,
        "repeat_action_ratio": statistics.mean(repeat_ratios) if repeat_ratios else 0,
        "total_elapsed_s": s.get("total_elapsed"),
        "cond_sr": cond_sr,
        "cond_n": len(cond_eps),
        "first_compress_won_median": (statistics.median(first_compress_won)
                                      if first_compress_won else None),
        "first_compress_lost_median": (statistics.median(first_compress_lost)
                                       if first_compress_lost else None),
        "rs_calls": rs_calls,
        "rs_prompt_tokens": rs_pt,
        "rs_gen_tokens": rs_gt,
        "rs_time_s": rs_time,
    }


def paired_vs_full(name, out_dir, full_eps_by_idx):
    _, eps_full = load_episodes(out_dir)
    lost, gained = [], []
    for ep in eps_full:
        idx = eps_full.index(ep)  # equal to summary row idx by construction
        fe = full_eps_by_idx.get(idx)
        if fe is None:
            continue
        if fe["won"] and not ep["won"]:
            lost.append(idx)
        elif not fe["won"] and ep["won"]:
            gained.append(idx)
    return lost, gained


def determinism_check(full50_dir: Path, day2_dir: Path):
    _, eps_full50 = load_episodes(full50_dir)
    _, eps_day2 = load_episodes(day2_dir)
    diffs = []
    n = min(len(eps_day2), len(eps_full50))
    for i in range(n):
        a = eps_day2[i]
        b = eps_full50[i]
        if a["won"] != b["won"] or a["n_steps"] != b["n_steps"]:
            diffs.append({
                "idx": i,
                "task_type": a["task_type"],
                "day2": {"won": a["won"], "n_steps": a["n_steps"]},
                "full50": {"won": b["won"], "n_steps": b["n_steps"]},
            })
    return n, diffs


def fmt(row):
    sr_cols = []
    for t in TASK_TYPES:
        v = row["SR_by_type"].get(t)
        sr_cols.append("  -  " if v is None else f"{100*v:4.0f}%")
    cond = f"{100*row['cond_sr']:4.0f}%(n={row['cond_n']})" if row["cond_sr"] is not None else "   -   "
    fcw = f"{row['first_compress_won_median']:>4}" if row["first_compress_won_median"] is not None else "  - "
    fcl = f"{row['first_compress_lost_median']:>4}" if row["first_compress_lost_median"] is not None else "  - "
    return (
        f"{row['name']:12s}  n={row['n']:3d}  "
        f"SR={100*row['SR']:5.1f}%  "
        f"({' '.join(sr_cols)})  "
        f"steps={row['mean_steps']:4.1f}  "
        f"pt/step={row['mean_prompt_tokens']:5.0f}  "
        f"repeat={100*row['repeat_action_ratio']:4.1f}%  "
        f"cond_sr={cond}  "
        f"fc_won={fcw} fc_lost={fcl}  "
        f"elapsed={row['total_elapsed_s']:6.0f}s"
    )


def mcnemar_p(a, b):
    """Exact two-sided McNemar test on paired binary outcomes."""
    from math import comb
    n01 = sum(1 for x, y in zip(a, b) if x and not y)
    n10 = sum(1 for x, y in zip(a, b) if y and not x)
    n = n01 + n10
    if n == 0:
        return 1.0, n01, n10
    k = min(n01, n10)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p), n01, n10


def bootstrap_ci(xs, n=1000, seed=0):
    """Percentile bootstrap CI of the mean (1000 resamples, seed 0). 11/02 (review C010): xs is sorted first,
    so that for 0/1 outcomes the CI depends only on (successes, games) and not on the game order of the run."""
    import random
    rng = random.Random(seed)
    xs = sorted(xs)
    m = len(xs)
    means = sorted(sum(rng.choice(xs) for _ in range(m)) / m for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", help="pairs of name=path, e.g. full=/workspace/results/full50")
    ap.add_argument("--cr-probe", help="summary.json from run_cr_probe.py; names must match its config keys")
    args = ap.parse_args()

    pairs = [p.split("=", 1) for p in args.dirs]
    rows = [(name, Path(path), analyze(name, Path(path))) for name, path in pairs]

    header_tt = "  ".join(f"{t.split('_')[0][:4]}" for t in TASK_TYPES)
    print(f"{'config':12s}  n     SR      per-type SR ({header_tt:<30s})   steps  pt/step  repeat  cond_sr        fc_won fc_lost  elapsed")
    print("-" * 180)
    for _, _, r in rows:
        print(fmt(r))

    print()
    print("SR vs SR_strict (env win without the completing action = fake win):")
    for name, _, r in rows:
        print(f"  {name:12s}  SR={100*r['SR']:5.1f}%  SR_strict={100*r['SR_strict']:5.1f}%  fake_wins={r['fake_wins']}")

    sw_rows = [(n, p) for n, p, _ in rows if json.load(open(p / "summary.json")).get("env") == "sciworld"]
    if sw_rows:
        print()
        print("ScienceWorld (main: mean best score over trials, 0-100; aux: SR = score 100), bootstrap 95% CI:")
        for name, path in sw_rows:
            m = sw_summary(load_episodes(path)[1])
            lo, hi = bootstrap_ci([b / 100 for b in m["best_scores"]])
            print(f"  {name:12s} n={m['n']:3d}  mean score {m['mean_score']:5.1f} [{100*lo:5.1f}, {100*hi:5.1f}]  SR {100*m['SR']:5.1f}%  invalid actions {100*m['invalid_action_rate']:4.1f}% (before alignment {100*m['invalid_before_align']:4.1f}%)")

    print()
    print("strict SR (final) with bootstrap 95% CI (1000 resamples) and exact McNemar p vs full / sw512:")
    strict = {name: [strict_success(ep) for ep in load_episodes(path)[1]] for name, path, _ in rows}
    for name, xs in strict.items():
        lo, hi = bootstrap_ci(xs)
        cells = []
        for ref in ("full", "sw512"):
            if ref in strict and ref != name and len(strict[ref]) == len(xs):
                p, w, l = mcnemar_p(xs, strict[ref])
                cells.append(f"vs {ref}: +{w}/-{l} p={p:.3f}")
        print(f"  {name:12s} {100*sum(xs)/len(xs):5.1f}% [{100*lo:5.1f}, {100*hi:5.1f}]  " + "  ".join(cells))

    mt_rows = [(name, r["mt"]) for name, _, r in rows if r["mt"]]
    if mt_rows:
        print()
        print("ALFWorld-MT:")
        k = max(len(m["SR@k"]) for _, m in mt_rows)
        print(f"  {'config':12s} " + " ".join(f"SR@{i:<4d}" for i in range(1, k + 1))
              + "  trials_to_win  steps_in_win_trial  redundant_visit(micro / macro)")
        for name, m in mt_rows:
            f = lambda v, fmt: (fmt % v) if v is not None else "  -  "  # noqa: E731
            srk = " ".join(f"{100*m['SR@k'][i]:5.1f}%" for i in range(1, k + 1))
            print(f"  {name:12s} {srk}  {f(m['mean_trials_to_success'], '%13.2f')}  "
                  f"{f(m['mean_steps_winning_trial'], '%18.1f')}  "
                  f"{f(m['redundant_visit_rate_micro'] and 100*m['redundant_visit_rate_micro'], '%5.1f%%')} "
                  f"({m['redundant_visits'][0]}/{m['redundant_visits'][1]}) / "
                  f"{f(m['redundant_visit_rate_macro'] and 100*m['redundant_visit_rate_macro'], '%5.1f%%')}")

    if args.cr_probe:
        crp = json.load(open(args.cr_probe))
        print()
        print("CR_probe (offline replay on mt_full30) + behaviour:")
        print(f"  {'config':12s} {'CR_probe all':>14s} {'- empty':>8s} {'CR_probe cross-trial':>21s}  redundant_visit")
        for name, _, r in rows:
            c = crp.get(name)
            if not c:
                continue
            red = r["mt"]["redundant_visit_rate_micro"] if r["mt"] else None
            print(f"  {name:12s} {100*c['all'][0]:13.1f}% {100*c['minus_empty']:+7.1f} "
                  f"{(100*c['cross_trial'][0] if c['cross_trial'][0] is not None else float('nan')):20.1f}%  "
                  + (f"{100*red:5.1f}%" if red is not None else "  -"))

    # Repeat ratio by won/lost
    print()
    print("repeat ratio by won/lost:")
    for name, path, _ in rows:
        _, eps_full = load_episodes(path)
        won_r, lost_r = [], []
        for ep in eps_full:
            r = repeat_action_ratio(ep["steps"])
            (won_r if ep["won"] else lost_r).append(r)
        wm = statistics.mean(won_r) if won_r else 0.0
        lm = statistics.mean(lost_r) if lost_r else 0.0
        print(f"  {name:12s}  won={100*wm:4.1f}%  lost={100*lm:4.1f}%")

    # Paired comparison vs 'full' (same task indices).
    full_row = next((row for row in rows if row[0] == "full"), None)
    if full_row is not None:
        full_name, full_path, _ = full_row
        with open(full_path / "summary.json") as f:
            full_sum = json.load(f)
        full_eps_by_idx = {e["idx"]: e for e in full_sum["episodes"]}
        print()
        print(f"paired vs {full_path.name} (per-task-index):")
        for name, path, _ in rows:
            if name == "full":
                continue
            lost, gained = paired_vs_full(name, path, full_eps_by_idx)
            print(f"  {name:12s}  lost(full-won->X-lost)={len(lost):2d} idx={lost}")
            print(f"               gained(full-lost->X-won)={len(gained):2d} idx={gained}")

    # RS summary cost
    print()
    print("RecursiveSummary cost (per config):")
    for name, path, r in rows:
        if r["rs_calls"] == 0:
            continue
        print(f"  {name:12s}  calls={r['rs_calls']:4d}  prompt_tok={r['rs_prompt_tokens']:6d}  "
              f"gen_tok={r['rs_gen_tokens']:5d}  time={r['rs_time_s']:6.1f}s")



if __name__ == "__main__":
    main()
