"""Append one segment's result to results/OVERNIGHT_SUMMARY.md (human-readable).

usage: overnight_summary.py <name> <status> [--ref-full DIR --ref-sw DIR]   (run dirs under results/)
       overnight_summary.py <name> <status> --cem DIR                      (CEM offline-eval dirs)
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from ctm.eval.metrics import mt_summary, strict_success, sw_summary  # noqa: E402
from summarize_results import bootstrap_ci, load_episodes, mcnemar_p  # noqa: E402

R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
OUT = R / os.environ.get("SUMMARY_FILE", "OVERNIGHT_SUMMARY.md")


def outcome_list(d):
    """Per-game success used for McNemar: strict success (ALFWorld) or score 100 (ScienceWorld)."""
    summ, eps = load_episodes(d)
    if summ.get("env") == "sciworld":
        from ctm.eval.metrics import sw_best_score
        return [sw_best_score(e) >= 100 for e in eps]
    return [strict_success(ep) for ep in eps]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("status")
    ap.add_argument("--ref-full")
    ap.add_argument("--ref-sw")
    ap.add_argument("--ref-ctm")
    ap.add_argument("--ref-cem")
    ap.add_argument("--ref", action="append", default=[], help="extra reference run dir (repeatable)")
    ap.add_argument("--cem", nargs="*")
    a = ap.parse_args()
    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    lines = [f"\n## {a.name} — {a.status} — {stamp}"]
    try:
        if a.cem:
            for d in a.cem:
                p = R / d / "summary.json"
                if not p.exists():
                    lines.append(f"- {d}: no summary.json")
                    continue
                s = json.load(open(p))
                g = s["grounded"]
                cells = ", ".join(f"{k} F1 {g[k]['F1']:.2f} (P {g[k]['P']:.2f} R {g[k]['R']:.2f})"
                                  for k in ("sightings", "searched_empty", "fail_action", "fail_cause"))
                lines.append(f"- {d} ({s.get('version', 'v0.2')}, {s['n_games']} games, grounded): {cells}; "
                             f"cause acc {s['grounded']['cause_acc_on_matched_actions']}; "
                             f"{s['calls_per_game']:.1f} calls / {s['time_per_game_s']:.0f}s per game; "
                             f"parse_fail {s['parse_fail_total']}, skipped {s['skipped_batches_total']}")
        else:
            d = R / a.name
            if not (d / "summary.json").exists():
                n = len(list((d / "episodes").glob("*.json"))) if (d / "episodes").exists() else 0
                lines.append(f"- no summary.json ({n} episodes written)")
            else:
                summ, eps = load_episodes(d)
                if summ.get("env") == "sciworld":
                    m = sw_summary(eps)
                    lo, hi = bootstrap_ci([b / 100 for b in m["best_scores"]])
                    lines.append(f"- ScienceWorld games: {m['n']}; mean best score {m['mean_score']:.1f} "
                                 f"[95% CI {100*lo:.1f}, {100*hi:.1f}]; SR (score 100) {100*m['SR']:.1f}%; "
                                 f"invalid actions {100*m['invalid_action_rate']:.1f}% (before alignment {100*m['invalid_before_align']:.1f}%)")
                xs = outcome_list(d)
                lo, hi = bootstrap_ci(xs)
                mt = mt_summary(eps, k=summ.get("trials", 1)) if summ.get("trials") else None
                lines.append(f"- games: {len(xs)}; strict SR {100*sum(xs)/len(xs):.1f}% "
                             f"[95% CI {100*lo:.1f}, {100*hi:.1f}]; elapsed {summ.get('total_elapsed', 0)/3600:.2f} h")
                if mt:
                    lines.append("- env SR@k: " + ", ".join(f"@{k} {100*v:.1f}%" for k, v in mt["SR@k"].items()))
                for label, ref in (("full", a.ref_full), ("sw512", a.ref_sw), ("ctm512", a.ref_ctm), ("ctm512_cem v0.2", a.ref_cem)) + tuple((r, r) for r in a.ref):
                    if ref and ref != a.name and (R / ref / "summary.json").exists():
                        ys = outcome_list(R / ref)
                        if len(ys) == len(xs):
                            p, w, l = mcnemar_p(xs, ys)
                            lines.append(f"- McNemar vs {label} ({ref}): +{w} / -{l}, p = {p:.3f}")
    except Exception as e:  # never let reporting break the queue
        lines.append(f"- summary error: {type(e).__name__}: {e}")
    if not OUT.exists():
        OUT.write_text(f"# {OUT.stem.replace('_', ' ').title()}\n\nOne section per finished segment (strict SR = env win + completing "
                       "action). McNemar is exact, paired by game; CI is a 1000-resample bootstrap.\n")
    with open(OUT, "a") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
