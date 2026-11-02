"""OOD diagnosis: mt_ood_ctm512 vs mt_ood_retry_nomem (greedy) -> results/OOD_RETRY_DIAG.md (CPU replay, read-only).

The ctm ledger is replayed exactly from the logged trajectory (same memory class and tokenizer, budget 512; the
replayed mem_tokens are checked against the log). For every game where exactly one of the two runs is a strict
success:

ctm lost (retry won) -- primary class, first that applies:
  not_strict     the env reported a win but the winning attempt lacks the completing action (strict scoring, e.g. the
                 desklamp used while not holding the object), so it is not a memory effect
  t1             retry won at attempt 1, where neither has cross-attempt memory (only the within-attempt memory form
                 differs: ctm's 512-token render vs retry's full history)
  truncated      a target sighting was in the ledger after attempt 1 but rendered at < 80% of attempt-2/3 steps
  misleading     the ledger listed as failed a command that retry's winning attempt executed successfully, and ctm
                 never issued it again in attempts 2/3 (a recorded failure steered ctm away from a needed action)
  knew_later     target location known and shown; ctm took the target in attempts 2/3 but failed a later sub-goal
  knew_ignored   target location known and shown; ctm never went to that location in attempts 2/3
  no_knowledge   no target sighting after attempt 1: memory had nothing to offer; the outcome is exploration
ctm won (retry lost) -- the ledger entry used in the winning attempt:
  t1             ctm won at attempt 1 (within-attempt memory form only)
  retry_not_strict  retry's env win failed strict scoring (not a memory effect)
  sighting       target known before the winning attempt and ctm's first target-location visit was that location
  failures       otherwise, earlier-failed commands were not repeated in the winning attempt (>= 1 avoided, 0 repeated)
  other          none of the above (e.g. different exploration order)
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.eval.metrics import strict_success  # noqa: E402
from ctm.memory.ctm_lite import _GO_TO, _LOC_ACT, _TAKE, LEDGER_SHARE, CTMLite, _etype  # noqa: E402
from ctm.types import Step  # noqa: E402

R = Path("/workspace/results")
# DIAG_SPLIT=mt140 runs the same diagnosis on the seen split (10/30, review C015)
import os  # noqa: E402
SPLIT = os.environ.get("DIAG_SPLIT", "mt_ood")
A, B = f"{SPLIT}_ctm512", f"{SPLIT}_retry_nomem"
BUDGET = 512
CAP = int(LEDGER_SHARE * BUDGET)


def load(run):
    return {e["gamefile"]: e for e in (json.load(open(f)) for f in sorted((R / run / "episodes").glob("ep_*.json")))}


def short(g):
    return f"{g.split('/')[-3]} ({g.split('/')[-2][-6:]})"


def ok(obs):
    return obs.strip() != "Nothing happens."


def replay(e, tok, env):
    """Per-step ledger snapshots of the ctm run: list of dicts (trial, step, render, ledger state)."""
    m = CTMLite(tokenizer=tok)
    m.reset(e["task"])
    m.set_room(env.reset_to(e["gamefile"])[0])
    snaps, mism = [], 0
    for s in e["steps"]:
        st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
        if s["kind"] != "trial_sep":
            txt = m.render(BUDGET)
            mism += "mem_tokens" in s and m.last_render_tokens != s["mem_tokens"]
            L = m.ledger
            tgt = {ent: w for ent, (w, _) in L.initial.items() if _etype(ent) in L.targets}
            snaps.append({"trial": s["trial"], "s": s, "led": txt.split("[Recent steps]")[0], "targets": tgt,
                          "fails": dict(L.fail_count), "searched": list(L.searched_empty),
                          "over": m.count_tokens(L.text()) > CAP})
        m.add(st)
    return snaps, mism, m.ledger


def acts(e, trial):
    return [s for s in e["steps"] if s.get("trial") == trial and s["kind"] == "act"]


def ctm_lost(e, r, snaps, L):
    later = [x for x in snaps if x["trial"] >= 2]
    t1end = [x for x in snaps if x["trial"] == 1][-1]
    known = t1end["targets"]
    shown = (sum(any(f"- {ent}:" in x["led"] for ent in known) for x in later) / len(later)) if later and known else 0.0
    trimmed = sum(x["over"] for x in later) / len(later) if later else 0.0
    rt = r["won_at_trial"]
    rwin = {s["text"] for s in acts(r, rt) if ok(s["obs"])}
    rec_fail = set(t1end["fails"]) if rt else set()
    for x in later:
        if x["trial"] < 3:
            rec_fail |= set(x["fails"])
    ctm_late = [s for t in (2, 3) for s in acts(e, t)]
    issued_late = {s["text"] for s in ctm_late}
    mislead = sorted(a for a in rec_fail & rwin if a not in issued_late)
    locs = {w.split(" ", 1)[1] for w in known.values()}
    went = any((mm := _LOC_ACT.match(s["text"])) and mm.group(1) in locs and ok(s["obs"]) for s in ctm_late)
    took = any((mm := _TAKE.match(s["text"])) and _etype(mm.group(1)) in L.targets and ok(s["obs"]) for s in ctm_late)
    rtake = next(((mm.group(1), mm.group(2)) for s in acts(r, rt) if (mm := _TAKE.match(s["text"]))
                  and _etype(mm.group(1)) in L.targets and ok(s["obs"])), None)
    found = rtake[1] if rtake else None
    ctm_all = [s for t in (1, 2, 3) for s in acts(e, t)]
    visited_find = bool(found) and any((mm := _LOC_ACT.match(s["text"])) and mm.group(1) == found and ok(s["obs"])
                                       for s in ctm_all)
    late_visits = [mm.group(1) for s in ctm_late if (mm := _LOC_ACT.match(s["text"])) and ok(s["obs"])]
    t1_seen = {mm.group(1) for s in acts(e, 1) if (mm := _LOC_ACT.match(s["text"])) and ok(s["obs"])}
    new_late = len(set(late_visits) - t1_seen)
    if e["won"]:
        cls = "not_strict"
    elif rt == 1:
        cls = "t1"
    elif known and shown < 0.8:
        cls = "truncated"
    elif mislead:
        cls = "misleading"
    elif known and took:
        cls = "knew_later"
    elif known and not went:
        cls = "knew_ignored"
    elif known:
        cls = "knew_later"
    else:
        cls = "no_knowledge"
    return {"cls": cls, "known": ", ".join(f"{k} {v}" for k, v in known.items()) or "—", "shown": shown,
            "trimmed": trimmed, "mislead": mislead, "went": went, "took": took, "retry_at": rt,
            "retry_take": f"{rtake[0]} from {rtake[1]}" if rtake else "—", "outcomes": L.outcomes,
            "visited_find": visited_find, "late_visits": len(late_visits), "new_late": new_late}


def ctm_won(e, r, snaps):
    ct = e["won_at_trial"]
    if r["won"]:
        return {"cls": "retry_not_strict", "used": "—", "ct": ct, "avoided": 0, "repeated": 0, "skipped": 0,
                "steps": e["trials"][ct - 1]["n_steps"], "t1_steps": e["trials"][0]["n_steps"]}
    if ct == 1:
        return {"cls": "t1", "used": "—", "ct": ct, "avoided": 0, "repeated": 0, "skipped": 0, "steps": e["trials"][0]["n_steps"]}
    start = [x for x in snaps if x["trial"] == ct][0]
    known = start["targets"]
    locs = {w.split(" ", 1)[1] for w in known.values()}
    win = acts(e, ct)
    first_loc = next((mm.group(1) for s in win if (mm := _LOC_ACT.match(s["text"])) and ok(s["obs"])
                      and mm.group(1) not in ("countertop 0",)), None)
    issued = [s["text"] for s in win]
    prior = set(start["fails"])
    repeated = sum(1 for a in prior if a in issued)
    avoided = len(prior) - repeated
    skipped = sum(1 for loc in start["searched"] if not any(_GO_TO.match(a) and a.endswith(loc) for a in issued))
    target_first = next((mm.group(1) for s in win if (mm := _LOC_ACT.match(s["text"])) and ok(s["obs"])
                         and mm.group(1) in locs), None)
    visits = [mm.group(1) for s in win if (mm := _LOC_ACT.match(s["text"])) and ok(s["obs"])]
    if known and target_first and visits and visits.index(target_first) <= 1:
        cls = "sighting"
    elif avoided and not repeated:
        cls = "failures"
    else:
        cls = "other"
    return {"cls": cls, "used": ", ".join(f"{k} {v}" for k, v in known.items()) or "—", "ct": ct, "avoided": avoided,
            "repeated": repeated, "skipped": skipped, "steps": e["trials"][ct - 1]["n_steps"],
            "t1_steps": e["trials"][0]["n_steps"]}


def stalled(e, trial):
    st = [s for s in e["steps"] if s.get("trial") == trial and s["kind"] != "trial_sep"]
    top = Counter(s["text"] for s in st if s["kind"] == "act").most_common(1)
    return sum(s["kind"] == "think" for s in st) >= 20 or (top and top[0][1] >= 10)


def main():
    # read the output path first: the ALFWorld env setup rewrites sys.argv
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/results/OOD_RETRY_DIAG.md")
    from ctm.env import AlfredTW
    tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
    env = AlfredTW()
    a, b = load(A), load(B)
    games = sorted(set(a) & set(b))
    sa = {g: strict_success(a[g]) for g in games}
    sb = {g: strict_success(b[g]) for g in games}
    lost = [g for g in games if sb[g] and not sa[g]]
    won = [g for g in games if sa[g] and not sb[g]]
    out = [f"# Win/loss diagnosis: {A} vs {B} (Qwen2.5-7B, K=3, greedy)", "",
           "CPU-only replay of the logged trajectories (scripts/ood_retry_diag.py); ctm ledger reconstructed with the "
           "same memory class and tokenizer, budget 512. Classes: see the docstring of the script.", "",
           "| run | SR | won at attempt 1 / 2 / 3 |", "|---|---|---|"]
    for name, eps, s in ((A, a, sa), (B, b, sb)):
        wt = [eps[g]["won_at_trial"] for g in games if s[g]]
        out.append(f"| {name} | {100*sum(s.values())/len(games):.1f} | {wt.count(1)} / {wt.count(2)} / {wt.count(3)} |")
    ident = sum(1 for g in games if a[g].get("init_state_identical"))
    out += ["", f"Discordant games: ctm lost {len(lost)}, ctm won {len(won)}. Attempts reset to the identical initial "
            f"state in {ident}/{len(games)} ctm games, so a sighting from an earlier attempt cannot be stale; "
            "only its rendering and use can fail.", ""]
    mism_tot, rows_l, rows_w = 0, [], []
    for g in lost:
        snaps, mism, L = replay(a[g], tok, env)
        mism_tot += mism
        rows_l.append((g, ctm_lost(a[g], b[g], snaps, L)))
    for g in won:
        snaps, mism, L = replay(a[g], tok, env)
        mism_tot += mism
        rows_w.append((g, ctm_won(a[g], b[g], snaps)))
    cnt = lambda rows: ", ".join(f"**{c}** {sum(1 for _, x in rows if x['cls'] == c)}"  # noqa: E731
                                 for c in dict.fromkeys(x["cls"] for _, x in rows))
    out += [f"## 1. ctm lost, retry won ({len(lost)} games)", "", f"Class: {cnt(rows_l)}", "",
            "| game | task | retry won at | retry took | ctm knew after T1 | shown T2-3 | trimmed T2-3 | ctm went / took (T2-3) | misleading failure | class |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for g, x in rows_l:
        out.append(f"| {short(g)} | {a[g]['task']} | {x['retry_at']} | {x['retry_take']} | {x['known']} | "
                   f"{100*x['shown']:.0f}% | {100*x['trimmed']:.0f}% | {'yes' if x['went'] else 'no'} / "
                   f"{'yes' if x['took'] else 'no'} | {'; '.join(x['mislead']) or '—'} | {x['cls']} |")
    out += ["", "Exploration in the lost games (successful 'go to' / 'open' of a location):", "",
            "| game | class | ctm ever visited where retry found the target | ctm visits T2-3 | of which locations not visited in T1 |",
            "|---|---|---|---|---|"]
    for g, x in rows_l:
        out.append(f"| {short(g)} | {x['cls']} | {'yes' if x['visited_find'] else 'no'} | {x['late_visits']} | {x['new_late']} |")
    out += ["", "Attempt outcomes recorded by the ctm ledger (lost games):", ""]
    for g, x in rows_l:
        out.append(f"- {short(g)}: " + " | ".join(x["outcomes"]))
    out += ["", f"## 2. ctm won, retry lost ({len(won)} games)", "", f"Ledger entry used: {cnt(rows_w)}", "",
            "| game | task | ctm won at | steps T1 → winning attempt | target known before | earlier failures avoided / repeated | searched-empty locations skipped | class |",
            "|---|---|---|---|---|---|---|---|"]
    for g, x in rows_w:
        out.append(f"| {short(g)} | {a[g]['task']} | {x['ct']} | {x.get('t1_steps', x['steps'])} → {x['steps']} | "
                   f"{x['used']} | {x['avoided']} / {x['repeated']} | {x['skipped']} | {x['cls']} |")
    out += ["", "## 3. Stalled later attempts (all games, attempts 2-3)", "",
            "An attempt counts as stalled when >= 20 of its steps are 'think' or one command is repeated >= 10 times "
            "(e.g. 'task failed: ...', 'report to initial position').", "",
            "| run | attempts 2-3 | stalled | games with a stalled attempt |", "|---|---|---|---|"]
    for run in (A, B, "mt140_ctm512", "mt140_retry_nomem", "mt_ood_sw512", "mt_ood_ctm512_cem4"):
        n = st = gs = 0
        for e in load(run).values():
            s_ = [stalled(e, t["trial"]) for t in e["trials"][1:]]
            n, st, gs = n + len(s_), st + sum(s_), gs + any(s_)
        out.append(f"| {run} | {n} | {st} ({100*st/max(n, 1):.0f}%) | {gs} |")
    lost_st = [short(g) for g in lost if any(stalled(a[g], t["trial"]) for t in a[g]["trials"][1:])]
    out += ["", f"ctm-lost discordant games with a stalled ctm attempt: {len(lost_st)} of {len(lost)} ({', '.join(lost_st)})."]
    out += ["", f"Replay check: {mism_tot} steps where the replayed render length differs from the logged mem_tokens.", ""]
    dest.write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
