"""B5 stall-guard experiment (10/30; pre-committed in docs/09 before any B5 run). CPU helper for the job list.

  python scripts/b5.py check            touch results/_B5_DEV_ALL_DONE once every dev run is resolved (DONE/FAILED)
  python scripts/b5.py select           apply the pre-committed selection rule on the dev runs ->
                                        results/B5_SELECTED.json, results/B5_DEV.md, results/B5_SELECTION_NOTE.md and
                                        results/_B5_COMMITTED, the condition of the test jobs (in the original study a
                                        host-side watcher first committed the selection to the repository; see
                                        docs/protocols/PROVENANCE.md)
  python scripts/b5.py run SPLIT SEED OUT   run the selected configuration (SEED 0 = greedy) on mt140 / mt_ood

Selection rule (fixed before the dev runs): among the four guard configurations, the highest strict SR on
alf_dev140 (greedy); ties go to the simpler one: G1 before G2 (G1 adds no prompt text), then the larger thresholds
(fewer interventions). The selected configuration runs on the test splits whatever its dev result is.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path[:0] = ["/workspace/src", "/workspace/scripts"]
R = Path("/workspace/results")
DEV = "--budget-tokens 512 --trials 3 --max-steps-per-trial 30 --tasks /workspace/data/alf_dev140.json"
CONFIGS = [("G1", 10, 6), ("G1", 6, 4), ("G2", 10, 6), ("G2", 6, 4)]  # in tie-break order
BASE = "alf_dev140_ctm512_v1"


def name(v, t, r):
    return f"alf_dev140_guard_{v}_t{t}r{r}"


def dev_runs():
    return [BASE] + [name(*c) for c in CONFIGS]


def resolved(n):
    return any((R / f"_{n}_{s}").exists() for s in ("DONE", "FAILED", "SKIPPED"))


def strict_sr(n):
    from ctm.eval.metrics import strict_success
    from summarize_results import load_episodes
    _, eps = load_episodes(R / n)
    return 100 * sum(strict_success(e) for e in eps) / len(eps), len(eps)


def guard_stats(n):
    """Share of later attempts in which the guard fired, and the success rate of those attempts."""
    fired = won = later = 0
    for f in sorted((R / n / "episodes").glob("ep_*.json")):
        e = json.load(open(f))
        for t in e.get("trials", [])[1:]:
            later += 1
            if any(s.get("guard_fired") and s.get("trial") == t["trial"] for s in e["steps"]):
                fired += 1
                won += bool(t["won"])
    return later, fired, won


def select():
    rows, best = [], None
    for c in CONFIGS:
        n = name(*c)
        if not (R / n / "summary.json").exists():
            rows.append(f"| {n} | — (not finished) | | |")
            continue
        sr, g = strict_sr(n)
        later, fired, won = guard_stats(n)
        rows.append(f"| {n} | {sr:.1f} ({g} games) | {fired}/{later} | {100 * won / max(fired, 1):.1f} |")
        if best is None or sr > best[1] + 1e-9:  # strict '>' keeps the earlier (simpler) config on ties
            best = (c, sr)
    ref = []
    for n in (BASE, "alf_dev140_retry_nomem", "alf_dev140_ctm512"):
        if (R / n / "summary.json").exists():
            ref.append(f"| {n} | {strict_sr(n)[0]:.1f} | — | — |")
    if best is None:
        (R / "_B5_SELECT_FAILED").touch()
        return
    v, t, r = best[0]
    sel = {"variant": v, "think": t, "rep": r, "dev_strict_sr": round(best[1], 1),
           "selected_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
    json.dump(sel, open(R / "B5_SELECTED.json", "w"), indent=1)
    md = ["# B5 dev results (alf_dev140, greedy; auto: scripts/b5.py select)", "",
          "| run | strict SR | guard fired / later attempts | success of fired attempts (%) |", "|---|---|---|---|",
          *rows, *ref, "", f"Selected (pre-committed rule): **{v}, T_think = {t}, T_rep = {r}** "
          f"(dev strict SR {best[1]:.1f}); ties go to G1, then to the larger thresholds."]
    (R / "B5_DEV.md").write_text("\n".join(md) + "\n")
    with open(R / "B5_SELECTION_NOTE.md", "a") as f:
        f.write("\n- **B5 dev results and selected configuration (scripts/b5.py select, " + sel["selected_at"] + ")**\n"
                + "\n".join("  " + x for x in md[2:] if x) + "\n")
    (R / "_B5_SELECTED").touch()
    (R / "_B5_COMMITTED").touch()  # release: no repository watcher; the test jobs may start


def main():
    cmd = sys.argv[1]
    if cmd == "check":
        if all(resolved(n) for n in dev_runs()):
            (R / "_B5_DEV_ALL_DONE").touch()
    elif cmd == "select":
        select()
    elif cmd == "run":
        split, seed, out = sys.argv[2], int(sys.argv[3]), sys.argv[4]
        s = json.load(open(R / "B5_SELECTED.json"))
        tasks = {"mt140": "/workspace/data/tasks_mt140.json", "mt_ood": "/workspace/data/tasks_ood.json"}[split]
        args = ["python", "-m", "ctm.run", "--memory", "ctm", "--budget-tokens", "512", "--trials", "3",
                "--max-steps-per-trial", "30", "--stall-guard", s["variant"], "--guard-think", str(s["think"]),
                "--guard-rep", str(s["rep"]), "--tasks", tasks, "--out", out]
        if seed:
            args += ["--temperature", "0.7", "--seed", str(seed)]
        sys.exit(subprocess.call(args))


if __name__ == "__main__":
    main()
