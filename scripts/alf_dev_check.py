"""alf_dev140 check for --render-unsearched (10/28) -> results/ALF_DEV_CHECK.md; appended once to docs/09 when all
three runs are done. Safe to run after each of the three jobs (writes 'waiting' until all are finished).

Runs (greedy, B=512, ledger trimming v2): alf_dev140_ctm512 (current method), alf_dev140_ctm512_unsearched (new
rendering), alf_dev140_retry_nomem. Gate set on 10/28 for the 10/30 decision: stalled-attempt share in attempts 2-3
clearly lower than ctm512, AND strict SR >= +3 pp over ctm512 with more wins than losses.
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import bootstrap_ci, mcnemar_p  # noqa: E402

R = Path("/workspace/results")
RUNS = ["alf_dev140_ctm512", "alf_dev140_ctm512_unsearched", "alf_dev140_retry_nomem"]
OUT = R / "ALF_DEV_CHECK.md"
DOC = Path("/workspace/docs/09_scienceworld_feasibility.md")


def stalled(e, trial):
    st = [s for s in e["steps"] if s.get("trial") == trial and s["kind"] != "trial_sep"]
    top = Counter(s["text"] for s in st if s["kind"] == "act").most_common(1)
    return sum(s["kind"] == "think" for s in st) >= 20 or bool(top and top[0][1] >= 10)


def sr_at(e, k):
    return strict_success(e) and (e.get("won_at_trial") or 99) <= k


def unsearched_usage(eps):
    """Replay the rule ledger (CPU) on the unsearched run's logged steps and count where the 'Not yet searched' line
    was in the rendered memory the agent saw (one render before every logged think/act step)."""
    from transformers import AutoTokenizer
    from ctm.env import AlfredTW
    from ctm.memory.ctm_lite import CTMLite
    from ctm.types import Step
    tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
    env = AlfredTW()
    games = steps = steps_t23 = 0
    for g, e in sorted(eps.items()):
        m = CTMLite(tokenizer=tok)
        m.fit_version, m.render_unsearched = 2, True
        m.reset(e["task"])
        m.set_room(env.reset_to(g)[0])
        hit = 0
        for s in e["steps"]:
            if s["kind"] != "trial_sep":
                if s.get("trial", 1) >= 2:
                    steps_t23 += 1
                if "Not yet searched in any attempt:" in m.render(512):
                    hit += 1
            m.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        games += hit > 0
        steps += hit
    return games, steps, steps_t23


def load(run):
    d = R / run
    if not (d / "summary.json").exists():
        return None
    return {e["gamefile"]: e for e in (json.load(open(f)) for f in sorted((d / "episodes").glob("ep_*.json")))}


def main():
    partial = "--partial" in sys.argv  # report ctm512 vs unsearched before retry_nomem has finished
    runs = {r: load(r) for r in RUNS}
    if partial:
        runs = {r: v for r, v in runs.items() if v}
        assert RUNS[0] in runs and RUNS[1] in runs, "ctm512 and unsearched must be finished"
        out = R / "ALF_DEV_CHECK_partial.md"
    elif not all(runs.values()):
        OUT.write_text(f"# alf_dev140 check — waiting ({', '.join(r for r in RUNS if not runs[r])} not finished)\n")
        return
    else:
        out = OUT
    RS = [r for r in RUNS if r in runs]
    games = sorted(set.intersection(*(set(v) for v in runs.values())))
    x = {r: [strict_success(runs[r][g]) for g in games] for r in RS}
    L = [f"# alf_dev140 check (--render-unsearched) — {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", "",
         f"{len(games)} train games (data/alf_dev140.json), greedy, K=3, B=512, ledger trimming v2.", "",
         "| run | strict SR [95% CI] | SR@1 / @2 / @3 | attempts 2-3 | stalled | stalled share |",
         "|---|---|---|---|---|---|"]
    st = {}
    for r in RS:
        lo, hi = bootstrap_ci(x[r])
        att = [stalled(runs[r][g], t["trial"]) for g in games for t in runs[r][g]["trials"][1:]]
        st[r] = sum(att) / max(len(att), 1)
        srk = " / ".join("%.1f" % (100 * sum(sr_at(runs[r][g], k) for g in games) / len(games)) for k in (1, 2, 3))
        L.append(f"| {r} | {100*sum(x[r])/len(games):.1f} [{100*lo:.1f}, {100*hi:.1f}] | {srk} | {len(att)} | {sum(att)} | {100*st[r]:.0f}% |")
    new, cur, ret = RUNS[1], RUNS[0], RUNS[2]
    ug, us, ut = unsearched_usage(runs[new])
    L += ["", f"'Not yet searched' line (replayed): shown in {ug}/{len(runs[new])} games, at {us} of {ut} steps of "
          f"attempts 2-3."]
    L.append("")
    for ref in [cur] + ([ret] if ret in runs else []):
        p, a, b = mcnemar_p(x[new], x[ref])
        L.append(f"- McNemar {new} vs {ref}: +{a} / −{b}, p = {p:.3f}")
    p, a, b = mcnemar_p(x[new], x[cur])
    d_sr = 100 * (sum(x[new]) - sum(x[cur])) / len(games)
    gate = d_sr >= 3 and a > b and st[new] < st[cur]
    L += ["", f"Gate (10/30): SR {d_sr:+.1f} pp vs ctm512 (need >= +3, wins > losses: +{a}/−{b}); stalled share "
          f"{100*st[new]:.0f}% vs {100*st[cur]:.0f}% (need clearly lower) -> "
          f"{'criteria met (decide whether the drop is clear)' if gate else 'NOT met'}"]
    out.write_text("\n".join(L) + "\n")
    if partial:
        print("\n".join(L))
        return
    mark = R / "_alf_dev_check_DOC"
    if not mark.exists():
        with open(DOC, "a") as f:
            f.write(f"\n- **alf_dev140 --render-unsearched**（{time.strftime('%Y-%m-%d %H:%M', time.localtime(time.time() + 8 * 3600 + time.timezone))} "
                    f"北京时间，自动追加）：unsearched {100*sum(x[new])/len(games):.1f}% vs ctm512 {100*sum(x[cur])/len(games):.1f}%"
                    f"（+{a}/−{b}，p={p:.3f}），vs retry_nomem {100*sum(x[ret])/len(games):.1f}%；第 2–3 次尝试卡住比例 "
                    f"{100*st[new]:.0f}% vs {100*st[cur]:.0f}%（retry {100*st[ret]:.0f}%）。门槛判定：{'达到' if gate else '未达到'}。"
                    f"'Not yet searched' 行（回放）出现在 {ug}/{len(runs[new])} 局、第 2–3 次尝试 {us}/{ut} 步。"
                    f"**10/28 决定冻结**：主方法定为「规则账本 v2 + CEM v0.5」，不再改；unsearched 作为负结果放附录"
                    f"（部分结果：卡住比例 27% vs 26%，SR +1.4 pp，p=0.69）。"
                    f"<!-- src: results/ALF_DEV_CHECK.md -->\n")
        mark.touch()
    print("\n".join(L))


if __name__ == "__main__":
    main()
