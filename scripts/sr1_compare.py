"""In-episode summarization baseline (11/02, review C006; docs/09 pre-commitment 47bc807) ->
results/SR1_SUMMARY.md. Attempt 1 only: environment success in attempt 1 (SR@1) and strict success of attempt 1, per
game, for the recursive-summary memory (greedy: attempt 1 of mt140_rs512; s1, s2: mt140_rs512_a1_t07_s{1,2}, which
stop after attempt 1 with the same prompt and per-step seeds) against CTM and the sliding window on the same runs.
Pooled over the runs that both sides finished; game-clustered sign-flip test and bootstrap CI as in pooled_test.py."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src"); sys.path.insert(0, "/workspace/scripts")
sys.path.append("/workspace/.pylib")
from ctm.eval.metrics import strict_success  # noqa: E402
from pooled_test import boot_ci, signflip  # noqa: E402

R = Path("/workspace/results")
RUNS = {"rs512": {"greedy": "mt140_rs512", "s1": "mt140_rs512_a1_t07_s1", "s2": "mt140_rs512_a1_t07_s2"},
        "ctm512": {"greedy": "mt140_ctm512", "s1": "mt140_ctm512_t07_s1", "s2": "mt140_ctm512_t07_s2"},
        "sw512": {"greedy": "mt140_sw512", "s1": "mt140_sw512_t07_s1", "s2": "mt140_sw512_t07_s2"}}
LABEL = {"rs512": "In-episode summarization", "ctm512": "CTM (rule ledger)", "sw512": "Sliding window"}


def attempt1(run):
    """{gamefile: (env win in attempt 1, strict win in attempt 1)} or None if the run has not finished."""
    d = R / run
    if not (d / "episodes").is_dir():
        return None
    out = {}
    for f in sorted((d / "episodes").glob("ep_*.json")):
        e = json.load(open(f))
        w1 = bool(e["trials"][0]["won"])
        out[e["gamefile"]] = (int(w1), int(w1 and strict_success(e)))
    return out


def main():
    data = {m: {s: attempt1(r) for s, r in runs.items()} for m, runs in RUNS.items()}
    rows = ["| method | runs | SR@1 (env) | strict SR@1 |", "|---|---|---|---|"]
    for m in RUNS:
        done = [s for s, v in data[m].items() if v]
        env = [100 * sum(x[0] for x in data[m][s].values()) / len(data[m][s]) for s in done]
        strict = [100 * sum(x[1] for x in data[m][s].values()) / len(data[m][s]) for s in done]
        rows.append(f"| {LABEL[m]} | {', '.join(done)} | {sum(env) / len(env):.1f} | {sum(strict) / len(strict):.1f} |")
    rows += ["", "| A vs B | runs | measure | strata | wins / losses | SR A / SR B | Δ pp [95% CI] | p (perm) |",
             "|---|---|---|---|---|---|---|---|"]
    for a, b in (("rs512", "ctm512"), ("rs512", "sw512"), ("ctm512", "sw512")):
        seeds = [s for s in ("greedy", "s1", "s2") if data[a][s] and data[b][s]]
        for k, meas in ((0, "SR@1 (env)"), (1, "strict SR@1")):
            st = [(f"{g}", s, data[a][s][g][k], data[b][s][g][k]) for s in seeds for g in sorted(data[a][s].keys() & data[b][s].keys())]
            sa, sb = 100 * sum(r[2] for r in st) / len(st), 100 * sum(r[3] for r in st) / len(st)
            lo, hi = boot_ci(st)
            rows.append(f"| {LABEL[a]} vs {LABEL[b]} | {', '.join(seeds)} | {meas} | {len(st)} | "
                        f"{sum(r[2] > r[3] for r in st)} / {sum(r[3] > r[2] for r in st)} | {sa:.1f} / {sb:.1f} | "
                        f"{sa - sb:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}] | {signflip(st):.4f} |")
    first = []  # step of attempt 1 at which the first summary is rendered (greedy run)
    for f in sorted((R / "mt140_rs512" / "episodes").glob("ep_*.json")):
        st = [x for x in json.load(open(f))["steps"] if x.get("trial") == 1 and x["kind"] != "trial_sep"]
        k = next((i + 1 for i, x in enumerate(st) if x.get("mem_compressed")), None)
        if k:
            first.append(k)
    rows += ["", f"Greedy run: a summary is rendered in attempt 1 of {len(first)} of 140 games, first at step "
             f"{sorted(first)[len(first) // 2]} (median) of at most 30."]
    txt = ("# In-episode summarization baseline, attempt 1 (auto: scripts/sr1_compare.py)\n\n140 seen games, B = 512. "
           "Greedy uses attempt 1 of the K = 3 run.\n\n" + "\n".join(rows) + "\n")
    (R / "SR1_SUMMARY.md").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
