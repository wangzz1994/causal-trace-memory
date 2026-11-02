"""TextCraft diagnosis of tc60_ctm512 vs tc60_sw512 (CPU only; tokenizer, no model) -> results/TC_DIAG.md.

The memory renders were not saved, so each episode is replayed through its memory class (same tokenizer, budget 512)
and the replay is validated against the logged mem_tokens of every step.

Per lost ctm512 game:
  blocker   the first gold-plan craft whose output the agent never crafted in any attempt (the step it got stuck on);
            'goal' if every intermediate was crafted but the goal was not.
  knowledge what the ledger held about the blocker by the end of attempt 1 (must-craft fact, a failure naming it,
            or a working recipe for it), and whether that text was actually rendered in attempts 2-3.
  repeats   attempt-2/3 failed commands that already failed in an earlier attempt, split by whether the ledger
            line for that command was rendered at that step.
Class: no_knowledge (ledger held nothing about the blocker after attempt 1), truncated (held but not rendered
in attempts 2-3), unused (held and rendered, agent still did not craft it), other.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.agent import TRIAL_SEP_TEMPLATE  # noqa: E402,F401
from ctm.causal.tc_rules import CRAFT, GET, failure_cause, is_failure  # noqa: E402
from ctm.memory import REGISTRY  # noqa: E402
from ctm.memory.ctm_textcraft import CTMTextCraft  # noqa: E402
from ctm.types import Step  # noqa: E402

R = Path("/workspace/results")
BUDGET = 512
TASKS = {t["gamefile"]: t for t in json.load(open("/workspace/data/tc_tasks_60.json"))}


def load(name):
    return {e["gamefile"]: e for e in (json.load(open(f)) for f in sorted((R / name / "episodes").glob("ep_*.json")))}


def won(e):
    return bool(e["won"])


def won_at(e):
    return e.get("won_at_trial") if e["won"] else None


def replay(e, Mem, tok):
    """Yield (step_log, render_text, memory) with the render shown BEFORE each logged model step."""
    m = Mem(tokenizer=tok)
    m.reset(e["task"])
    mism = 0
    for s in e["steps"]:
        st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
        if s["kind"] == "trial_sep":
            m.add(st)
            continue
        txt = m.render(BUDGET)
        if "mem_tokens" in s and m.last_render_tokens != s["mem_tokens"]:
            mism += 1
        yield s, txt, m
        m.add(st)
    replay.mismatch += mism


replay.mismatch = 0


def out_name(cmd):
    m = CRAFT.match(cmd)
    return m.group(2) if m else None


def crafted(e):
    return {out_name(s["text"]) for s in e["steps"] if s["kind"] == "act" and s["obs"].lower().startswith("crafted ")}


def blocker(e):
    t = TASKS[e["gamefile"]]
    done = crafted(e)
    for g in t["gold"]:
        o = out_name(g)
        if o and o not in done:
            return o
    return "goal"


def fail_type(e):
    c = Counter(failure_cause(s["obs"]) for s in e["steps"] if s["kind"] == "act" and is_failure(s["obs"]))
    acts = [s for s in e["steps"] if s["kind"] == "act"]
    # loop of successful but useless gets (e.g. 'get 1 bone' x20)
    top, n = Counter(s["text"] for s in acts).most_common(1)[0] if acts else ("", 0)
    if acts and n >= 0.3 * len(acts) and not is_failure(next(s["obs"] for s in acts if s["text"] == top)):
        return f"success-loop ('{top}' x{n})"
    return f"{c.most_common(1)[0][0]} x{c.most_common(1)[0][1]}" if c else "no failures"


def vocab(gamefile):
    t = TASKS[gamefile]
    v = set()
    for line in t["commands"].splitlines() + t["gold"]:
        m = CRAFT.match(line.strip())
        if m:
            v.add(m.group(2))
            v |= {p.strip().split(" ", 1)[1] for p in m.group(3).split(",") if " " in p.strip()}
        m = GET.match(line.strip())
        if m:
            v.add(m.group(2))
    return v


def names(cmd):
    m = CRAFT.match(cmd)
    if m:
        return [m.group(2)] + [p.strip().split(" ", 1)[1] for p in m.group(3).split(",") if " " in p.strip()]
    m = GET.match(cmd)
    return [m.group(2)] if m else []


def oov_fails(e):
    """Failed commands naming an item that appears nowhere in the game's crafting commands (e.g. 'bonemeal',
    'lily_of_the_valley', 'stone_bricks', 'nether brick' for 'nether bricks')."""
    v = vocab(e["gamefile"])
    fails = [s["text"] for s in e["steps"] if s["kind"] == "act" and is_failure(s["obs"])]
    return sum(1 for c in fails if any(n not in v for n in names(c))), len(fails)


def mentions(text, item):
    return item in text if item else False


def ctm_game(e, tok):
    blk = blocker(e)
    know_t1 = None
    rendered_23 = []      # per attempt-2/3 step: blocker mentioned in the rendered ledger part
    rep_rendered = rep_hidden = fails_23 = 0
    first_fail_trial = {}
    trunc_steps = 0
    n23 = 0
    for s, txt, m in replay(e, CTMTextCraft, tok):
        L = m.ledger
        tr = s["trial"]
        if tr >= 2 and know_t1 is None:
            know = []
            if blk in L.must_craft:
                know.append("must_craft")
            if any(blk in a for a in L.fail_count):
                know.append("failure")
            if any(out_name(r) == blk for r in L.recipes):
                know.append("recipe")
            know_t1 = know
        ledger_part = txt.split("[Recent steps]")[0]
        if tr >= 2:
            n23 += 1
            rendered_23.append(mentions(ledger_part, blk))
            full = L.text()
            if ledger_part.strip() and m.count_tokens(full) > m.count_tokens(ledger_part.strip()):
                trunc_steps += 1
            if s["kind"] == "act" and is_failure(s["obs"]):
                fails_23 += 1
                if first_fail_trial.get(s["text"], tr) < tr:
                    if f"'{s['text']}' failed" in ledger_part:
                        rep_rendered += 1
                    else:
                        rep_hidden += 1
        if s["kind"] == "act" and is_failure(s["obs"]):
            first_fail_trial.setdefault(s["text"], tr)
    know_t1 = know_t1 or []
    shown = sum(rendered_23) / len(rendered_23) if rendered_23 else 0.0
    if blk == "goal":
        cls = "other"
    elif not know_t1:
        cls = "no_knowledge"
    elif shown < 0.5:
        cls = "truncated"
    else:
        cls = "unused"
    return {"game": e["gamefile"], "task": e["task"], "depth": TASKS[e["gamefile"]]["depth"], "blocker": blk,
            "know": know_t1, "shown": shown, "rep_rendered": rep_rendered, "rep_hidden": rep_hidden,
            "fails_23": fails_23, "oov": oov_fails(e), "trunc_frac": trunc_steps / n23 if n23 else 0.0, "cls": cls, "ftype": fail_type(e),
            "ledger_end": m.ledger.text()}


SHORT = {"missing_ingredients": "ingredients not in inventory", "wrong_recipe": "no such recipe",
         "bad_format": "not understood", "not_obtainable": "must be crafted"}


def whatif_fit(e, tok):
    """Offline what-if (no LLM): share of attempt-2/3 steps at which the WHOLE ledger fits the 45% cap,
    (a) as rendered now, (b) with compact failure lines (short cause, no '-> tried', knowledge first)."""
    from ctm.memory.ctm_lite import LEDGER_SHARE
    from ctm.memory.ctm_textcraft import TCLedger
    cap = int(LEDGER_SHARE * BUDGET)
    L = TCLedger(e["task"])
    count = lambda t: len(tok.encode(t)) if t else 0  # noqa: E731
    n = fit_a = fit_b = 0
    for s in e["steps"]:
        if s["trial"] >= 2 and s["kind"] != "trial_sep":
            n += 1
            fit_a += count(L.text()) <= cap
            fails = [f"- '{a}' x{c}: {SHORT.get(L.fail_cause_raw.get(a), '?')}" for a, c in L.fail_count.items()]
            know = [f"- {it}: must be crafted" for it in L.must_craft] + [f"- works: '{r}'" for r in L.recipes]
            compact = "\n".join(["[Causal trace]", "Knowledge:"] + know + ["Failures:"] + fails)
            fit_b += count(compact) <= cap
        L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
    return fit_a, fit_b, n


def attempt_summary(e, tr):
    acts = [s for s in e["steps"] if s["kind"] == "act" and s["trial"] == tr]
    fails = Counter(s["text"] for s in acts if is_failure(s["obs"]))
    made = [out_name(s["text"]) for s in acts if s["obs"].lower().startswith("crafted ")]
    return acts, fails, made


def sw_t3(e, tok):
    """What the window showed at the start of attempt 3 and how attempt 3 differed from 1-2."""
    start = None
    for s, txt, m in replay(e, REGISTRY["sliding"], tok):
        if s["trial"] == 3:
            start = txt
            break
    a1, f1, m1 = attempt_summary(e, 1)
    a2, f2, m2 = attempt_summary(e, 2)
    a3, f3, m3 = attempt_summary(e, 3)
    t1_fail_top = f1.most_common(1)[0] if f1 else None
    t3_first = [s["text"] for s in a3[:4]]
    t1_first = [s["text"] for s in a1[:4]]
    vis_t1 = "Trial 1" in (start or "") or "attempt 1" in (start or "").lower()
    has_t1_loop = bool(t1_fail_top) and f"> {t1_fail_top[0]}" in (start or "")
    return {"game": e["gamefile"], "task": e["task"], "depth": TASKS[e["gamefile"]]["depth"],
            "t1_top_fail": t1_fail_top, "t2_top_fail": f2.most_common(1)[0] if f2 else None,
            "t1_made": m1, "t2_made": m2, "t3_made": m3, "t1_first": t1_first, "t3_first": t3_first,
            "t3_fails": sum(f3.values()), "window_has_t1_loop": has_t1_loop, "window_sees_t1": vis_t1,
            "window_tokens": len(tok.encode(start or "")), "start": start or ""}


def main():
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
    C, S, F = load("tc60_ctm512"), load("tc60_sw512"), load("tc60_full")
    if len(S) < 60:
        print(f"WARNING: sw512 has {len(S)} games", file=sys.stderr)
        C, F = {g: C[g] for g in S}, {g: F[g] for g in S}
    out = ["# TextCraft diagnosis: tc60_ctm512 vs tc60_sw512 (Qwen2.5-7B, K=3, greedy)", "",
           "CPU-only replay of the logged trajectories (scripts/tc_diag.py); renders reconstructed with the same "
           f"memory classes and tokenizer, budget {BUDGET}.", ""]
    sr = lambda E: 100 * sum(won(e) for e in E.values()) / len(E)  # noqa: E731
    sk = lambda E, k: 100 * sum(1 for e in E.values() if won(e) and won_at(e) <= k) / len(E)  # noqa: E731
    out += ["| run | SR | SR@1 / @2 / @3 | won at attempt 1 / 2 / 3 |", "|---|---|---|---|"]
    for n, E in (("full", F), ("ctm512", C), ("sw512", S)):
        w = Counter(won_at(e) for e in E.values() if won(e))
        out.append(f"| {n} | {sr(E):.1f} | {sk(E,1):.1f} / {sk(E,2):.1f} / {sk(E,3):.1f} | {w.get(1,0)} / {w.get(2,0)} / {w.get(3,0)} |")
    # ---- 1. ctm losses
    rows = [ctm_game(e, tok) for g, e in sorted(C.items()) if not won(e)]
    cls = Counter(r["cls"] for r in rows)
    out += ["", f"## 1. ctm512: the {len(rows)} games still lost after attempt 3", "",
            "Class (see the docstring of scripts/tc_diag.py): " + ", ".join(f"**{k}** {v}" for k, v in cls.most_common()), ""]
    rr = sum(r["rep_rendered"] for r in rows)
    rh = sum(r["rep_hidden"] for r in rows)
    f23 = sum(r["fails_23"] for r in rows)
    out += [f"- Attempt-2/3 failed commands: {f23}; of these {rr + rh} ({100*(rr+rh)/max(f23,1):.0f}%) had already "
            f"failed in an earlier attempt — {rr} while their ledger line was rendered, {rh} while it was not.",
            f"- Ledger trimmed by the budget at {100*sum(r['trunc_frac'] for r in rows)/len(rows):.0f}% of attempt-2/3 "
            "steps on average (some line of the full ledger not rendered).",
            f"- Failed commands naming an item absent from the game's crafting commands (wrong spelling/plural/underscore, "
            f"or an item from real Minecraft not listed): {sum(r['oov'][0] for r in rows)} of {sum(r['oov'][1] for r in rows)} "
            f"in the lost ctm games; in the won ctm games "
            f"{sum(oov_fails(e)[0] for e in C.values() if won(e))} of {sum(oov_fails(e)[1] for e in C.values() if won(e))}.",
            f"- Failure type in the lost games: " + ", ".join(f"{k} {v}" for k, v in
                                                            Counter(r['ftype'].split(' ')[0] for r in rows).most_common()), "",
            "| game | depth | task | blocker | ledger knew after T1 | blocker shown T2-3 | repeats shown / hidden | trimmed | class | failure type |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['game']} | {r['depth']} | {r['task']} | {r['blocker']} | {'+'.join(r['know']) or '—'} | "
                   f"{100*r['shown']:.0f}% | {r['rep_rendered']} / {r['rep_hidden']} | {100*r['trunc_frac']:.0f}% | {r['cls']} | {r['ftype']} |")
    wa = [whatif_fit(C[r["game"]], tok) for r in rows]
    na = sum(x[2] for x in wa)
    out += ["", f"What-if (offline, ledger text only): the whole ledger fits the {int(0.45*BUDGET)}-token cap at "
            f"{100*sum(x[0] for x in wa)/max(na,1):.0f}% of attempt-2/3 steps of the lost games as rendered now, and at "
            f"{100*sum(x[1] for x in wa)/max(na,1):.0f}% with compact failure lines (short cause, no '-> tried')."]
    ex = [r for r in rows if r["cls"] == "unused"][:2] + [r for r in rows if r["cls"] == "no_knowledge"][:2]
    out += ["", "Ledger at the end of the episode, examples:"]
    for r in ex:
        out += ["", f"{r['game']} ({r['task']}, class {r['cls']}, blocker {r['blocker']}):", "```", r["ledger_end"][:1500], "```"]
    # ---- 2. sw attempt-3 wins
    t3 = [sw_t3(e, tok) for g, e in sorted(S.items()) if won(e) and won_at(e) == 3]
    out += ["", f"## 2. sw512: the {len(t3)} games won at attempt 3", "",
            "| game | depth | task | T1 top failure | T1/T2 crafted | T3 crafted | T3 failures | window at T3 start still shows T1's top failing command | ctm512 | full |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for r in t3:
        ce, fe = C[r["game"]], F[r["game"]]
        out.append(f"| {r['game']} | {r['depth']} | {r['task']} | {r['t1_top_fail']} | {r['t1_made']} / {r['t2_made']} | "
                   f"{r['t3_made']} | {r['t3_fails']} | {r['window_has_t1_loop']} ({r['window_tokens']} tok) | "
                   f"{'won@'+str(won_at(ce)) if won(ce) else 'lost'} | {'won@'+str(won_at(fe)) if won(fe) else 'lost'} |")
    out += ["", "First actions of attempt 1 vs attempt 3:"]
    for r in t3:
        out.append(f"- {r['game']} T1 {r['t1_first']} → T3 {r['t3_first']}")
    # ---- 3. disagreements
    dis = [(g, C[g], S[g]) for g in sorted(C) if won(C[g]) != won(S[g])]
    out += ["", f"## 3. ctm512 vs sw512 disagreements ({len(dis)} games; ctm-only "
            f"{sum(won(c) for _, c, _ in dis)}, sw-only {sum(won(s) for _, _, s in dis)})", "",
            "| game | depth | task | ctm512 | sw512 | loser's blocker | loser's failure type |", "|---|---|---|---|---|---|---|"]
    for g, c, s in dis:
        lo = s if won(c) else c
        out.append(f"| {g} | {TASKS[g]['depth']} | {c['task']} | {'won@'+str(won_at(c)) if won(c) else 'lost'} | "
                   f"{'won@'+str(won_at(s)) if won(s) else 'lost'} | {blocker(lo)} | {fail_type(lo)} |")
    byd = defaultdict(lambda: [0, 0, 0])
    for g in C:
        d = TASKS[g]["depth"]
        byd[d][0] += 1
        byd[d][1] += won(C[g])
        byd[d][2] += won(S[g])
    out += ["", "| depth | n | ctm512 SR | sw512 SR |", "|---|---|---|---|"]
    for d in sorted(byd):
        n, c, s = byd[d]
        out.append(f"| {d} | {n} | {100*c/n:.1f} | {100*s/n:.1f} |")
    out += ["", f"Replay check: {replay.mismatch} steps whose reconstructed render length differs from the logged mem_tokens."]
    Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/tmp/TC_DIAG_auto.md").write_text("\n".join(out) + "\n")
    json.dump({"ctm_lost": [{k: v for k, v in r.items() if k != "ledger_end"} for r in rows],
               "sw_t3": [{k: v for k, v in r.items() if k != "start"} for r in t3]},
              open("/workspace/tmp/tc_diag.json", "w"), indent=1, default=str)
    print("\n".join(out))


if __name__ == "__main__":
    main()
