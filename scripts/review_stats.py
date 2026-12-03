"""Statistics added after the v12 review -> results/REVIEW_STATS.md (overwritten). CPU only, from the logged episodes.

Exploratory, defined after the results. Same tests as Section 6.5 (scripts/pooled_test.py: clustered sign-flip, bootstrap over games).
A. Attempt-1 environment wins of the cause configurations (greedy, s1, s2 per split).
B. The main comparisons without the games used during development (data/tasks_mt30.json, data/tasks_50.json, all on the seen split).
C. CEM v0.5 per split, against the rule ledger and CEM v0.4.
D. Stalling on a common pool: same game and run, attempt 1 lost by both methods (definition of scripts/stall_stats.py).
E. Strict SR by task type for the cause configurations (greedy, s1, s2), for Appendix G.
"""
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("NIGHT_R", "/workspace/results")
sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from ctm.eval.metrics import strict_success  # noqa: E402
import pooled_test as pt  # noqa: E402

ROOT = Path("/workspace")
R = ROOT / "results"
S3, S6 = ["greedy", "s1", "s2"], ["greedy", "s1", "s2", "s3", "s4", "s5"]
SPLITS = {"seen": ["mt140"], "unseen": ["mt_ood"], "both": ["mt140", "mt_ood"]}
_c = {}


def stalled(e, trial, think=20, rep=10):
    st = [s for s in e["steps"] if s.get("trial") == trial and s["kind"] != "trial_sep"]
    top = Counter(s["text"] for s in st if s["kind"] == "act").most_common(1)
    return sum(s["kind"] == "think" for s in st) >= think or bool(top and top[0][1] >= rep)


def run(name):
    if name not in _c:
        d = R / name
        if not (d / "summary.json").exists():
            _c[name] = None
        else:
            out = {}
            for e in json.load(open(d / "summary.json", encoding="utf-8"))["episodes"]:
                ep = json.load(open(d / "episodes" / f"ep_{e['idx']:04d}.json", encoding="utf-8"))
                out[ep["gamefile"]] = {"strict": int(bool(strict_success(ep))), "first": int(ep.get("won_at_trial") == 1), "type": ep["task_type"],
                                       "later": [(bool(t["won"]), stalled(ep, t["trial"])) for t in ep["trials"][1:]]}
            _c[name] = out
    return _c[name]


def rows(splits, a, b, seeds, key, skip=frozenset()):
    """Rows in the format of pooled_test.strata."""
    out = []
    for sp in splits:
        for s in seeds:
            ra, rb = run(pt.run_name(sp, a, s)), run(pt.run_name(sp, b, s))
            if ra and rb:
                for g in sorted(ra.keys() & rb.keys()):
                    if g not in skip:
                        out.append((f"{sp}:{g}", s, ra[g][key], rb[g][key]))
    return out


def cell(r):
    d = sum(x[2] - x[3] for x in r) / len(r)
    lo, hi = pt.boot_ci(r)
    p = pt.signflip(r)
    ps = "≤ 0.0001" if p <= 0.0001 else (f"{p:.4f}" if p < 0.01 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}")
    return f"{100 * d:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]", ps, len({x[0] for x in r})


def games(f):
    return {x["gamefile"] for x in json.load(open(ROOT / "data" / f, encoding="utf-8"))}


def main():
    o = ["# Statistics added after the v12 review (auto: scripts/review_stats.py)", "", "All exploratory and defined after the results.", ""]
    o += ["## A. Attempt-1 environment wins (greedy, s1, s2 per split)", "", "| comparison | split | Δ pp [95% CI] | p (perm) | games |", "|---|---|---|---|---|"]
    for a, b in (("sw512_cause", "sw512"), ("ctm512", "ctm512_maskcause"), ("ctm512", "sw512_cause"), ("ctm512_maskcause", "sw512"), ("ctm512", "sw512")):
        for lab, sp in SPLITS.items():
            c = cell(rows(sp, a, b, S3, "first"))
            o.append(f"| {a} vs {b} | {lab} | {c[0]} | {c[1]} | {c[2]} |")
    pilot, g50 = games("tasks_mt30.json"), games("tasks_50.json")
    assert pilot <= g50 and g50 <= games("tasks_mt140.json")
    o += ["", f"## B. Without the development games ({len(pilot)} pilot games within {len(g50)} single-attempt games, all on the seen split)", "",
          "| comparison | all games | p | without the 30 | p | without the 50 | p | seen without the 50 | p |", "|---|---|---|---|---|---|---|---|---|"]
    for a, b in (("ctm512", "retry_nomem"), ("ctm512", "retry_sw512"), ("ctm512", "sw512"), ("sw512", "retry_nomem"), ("sw512", "retry_sw512"), ("ctm_then_retry", "retry_nomem"), ("ctm_then_retry", "retry_sw512"),
                 ("ctm512", "ctm_then_retry"), ("sw512_cause", "sw512"), ("ctm512_maskcause", "ctm512"), ("ctm512", "sw512_cause"), ("ctm512_cem5", "ctm512")):
        cs = [cell(rows(SPLITS["both"], a, b, S6, "strict", s)) for s in (frozenset(), frozenset(pilot), frozenset(g50))] + [cell(rows(SPLITS["seen"], a, b, S6, "strict", frozenset(g50)))]
        o.append(f"| {a} vs {b} | " + " | ".join(f"{c[0]} | {c[1]}" for c in cs) + " |")
    o += ["", "## C. CEM v0.5 per split", "", "| comparison | split | Δ pp [95% CI] | p (perm) | games |", "|---|---|---|---|---|"]
    for a, b in (("ctm512_cem5", "ctm512"), ("ctm512_cem5", "ctm512_cem4")):
        for lab in ("seen", "unseen"):
            c = cell(rows(SPLITS[lab], a, b, S6, "strict"))
            o.append(f"| {a} vs {b} | {lab} | {c[0]} | {c[1]} | {c[2]} |")
    o += ["", "## D. Later attempts on a common pool (same game and run, attempt 1 lost by both; greedy and s1-s5)", "",
          "| comparison | split | game-runs | stalled % A / B | success if not stalled % A / B |", "|---|---|---|---|---|"]
    for a, b in (("ctm512", "retry_nomem"), ("ctm512", "retry_sw512"), ("sw512", "retry_sw512")):
        for lab, sp in (("seen", "mt140"), ("unseen", "mt_ood")):
            pool, t = 0, {"A": [0, 0, 0], "B": [0, 0, 0]}
            for s in S6:
                ra, rb = run(pt.run_name(sp, a, s)), run(pt.run_name(sp, b, s))
                if not ra or not rb:
                    continue
                for g in ra.keys() & rb.keys():
                    if ra[g]["first"] or rb[g]["first"] or not ra[g]["later"] or not rb[g]["later"]:
                        continue
                    pool += 1
                    for k, r in (("A", ra), ("B", rb)):
                        for won, st in r[g]["later"]:
                            t[k][0] += 1
                            t[k][1] += st
                            t[k][2] += won and not st
            sh = lambda k: 100 * t[k][1] / t[k][0]  # noqa: E731
            ns = lambda k: 100 * t[k][2] / max(t[k][0] - t[k][1], 1)  # noqa: E731
            o.append(f"| {a} vs {b} | {lab} | {pool} | {sh('A'):.1f} / {sh('B'):.1f} | {ns('A'):.1f} / {ns('B'):.1f} |")
    types = ["pick_and_place_simple", "look_at_obj_in_light", "pick_clean_then_place_in_recep", "pick_heat_then_place_in_recep", "pick_cool_then_place_in_recep", "pick_two_obj_and_place"]
    o += ["", "## E. Strict SR by task type (greedy, s1, s2)", "", "| method | split | pick | look | clean | heat | cool | pick two |", "|---|---|---|---|---|---|---|---|"]
    for cfg in ("sw512", "sw512_cause", "ctm512_maskcause", "ctm512"):
        for lab, sp in (("seen", "mt140"), ("unseen", "mt_ood")):
            c = defaultdict(list)
            for s in S3:
                for x in run(pt.run_name(sp, cfg, s)).values():
                    c[x["type"]].append(x["strict"])
            o.append(f"| {cfg} | {lab} | " + " | ".join(f"{100 * sum(c[t]) / len(c[t]):.1f}" for t in types) + " |")
    (R / "REVIEW_STATS.md").write_text("\n".join(o) + "\n", encoding="utf-8")
    print("\n".join(o))


if __name__ == "__main__":
    main()
