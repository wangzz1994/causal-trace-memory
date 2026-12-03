"""review: smoke / unit checks for C020 and C025 (CPU, tokenizer only, real ALFWorld env, scripted LLM).

C020 (--memory sliding --retry-nomem, B = 512), agent-level run with a scripted LLM that replays the commands of failed
     seen games (all three attempts fail, so every retry is played):
  a. memory really resets: at the first step of attempts 2 and 3 the rendered history is empty, and no prompt of
     attempts 2-3 contains a line of an earlier attempt that is absent from the current one;
  b. the rendered history (the memory part of the prompt, which the budget B bounds) is <= 512 tokens at every step;
     the step log's mem_tokens agrees with a recount of the prompt's history segment;
  c. attempt 1 uses the sliding window with the multi-attempt note; attempts 2-3 use the plain system prompt and sample
     with T = 0.7 and the run's seed.
C025a (--memory ctm --mask-cause): replayed on the first 40 episodes of mt140_ctm512 and mt_ood_ctm512:
  flag off = the logged renders (mem_tokens) at every step; flag on = the same failure lines and counts, every cause
  'cause unknown', every render <= 512 tokens.
C025b (--memory sliding --inline-cause): replayed on the first 40 episodes of mt140_sw512 and mt_ood_sw512:
  each valid 'Nothing happens.' step is rendered with the cause the CTM ledger computes for the same step; renders of
  windows without such a step are the plain window's newest steps (an inlined, longer step may fall out at the window's edge); every render <= 512 tokens.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.agent import ReActAgent  # noqa: E402
from ctm.causal.oracle_alfworld import is_valid_command  # noqa: E402
from ctm.fake_llm import FakeLLM  # noqa: E402
from ctm.memory.ctm_lite import CTMLite  # noqa: E402
from ctm.memory.sliding import SlidingWindow  # noqa: E402
from ctm.memory.sliding_cause import SlidingWindowCause  # noqa: E402
from ctm.prompts import load_react_prompts  # noqa: E402
from ctm.types import Step  # noqa: E402

R = Path("/workspace/results")
B = 512
tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
ok = True


def check(c, msg):
    global ok
    print(("PASS " if c else "FAIL ") + msg)
    ok &= bool(c)


N_EP = 40  # replay checks: the first 40 episodes of each run (CPU time)


def episodes(run, n=N_EP):
    return [json.load(open(f)) for f in sorted((R / run / "episodes").glob("ep_*.json"))[:n]]


def ntok(t):
    return len(tok.encode(t, add_special_tokens=False)) if t else 0


def body_of(user_msg, header):
    """What follows the header in a prompt built by agent._build_user_msg: the rendered history and current obs."""
    body = user_msg.split("Now the real task. Continue from the last line.\n\n", 1)[1]
    assert body.startswith(header) and body.endswith("\n> "), body[:80]
    return body[len(header):-3]


def c020(env, n_games=6):
    from ctm.prompts import MT_SYSTEM_NOTE
    src = [e for e in episodes("mt140_retry_nomem", None) if not e["won"]][:n_games]
    reset_ok = leak_ok = budget_ok = sys_ok = sample_ok = True
    max_mem = n_steps = 0
    for gi, e in enumerate(src):
        cmds = [s["action_raw"].strip() or s["text"] for s in e["steps"] if s["kind"] != "trial_sep" and s.get("trial") == 1]
        cmds = (cmds + ["look"] * 30)[:30]
        llm = FakeLLM(cmds * 3, tokenizer=tok)
        agent = ReActAgent(llm, load_react_prompts(), max_steps=50, budget_tokens=B)
        temp, seed = (None, 0) if gi % 2 == 0 else (0.7, 1)  # greedy and a T = 0.7 seed, as in the runs
        agent.retry_nomem, agent.temperature, agent.seed, agent.retry_seed = True, temp, seed, seed
        out = agent.run_episode(env, SlidingWindow(tokenizer=tok), e["gamefile"], e["task_type"], trials=3,
                                max_steps_per_trial=30)
        header = env.reset_to(e["gamefile"])[0]
        steps = [s for s in out["steps"] if s["kind"] != "trial_sep"]
        assert len(steps) == len(llm.calls)
        if out["won"] or sorted({s["trial"] for s in steps}) != [1, 2, 3]:
            print(f"   (skip {e['gamefile'].split('/')[-2]}: scripted replay won or ended early)")
            continue
        k_in_trial = Counter()
        for s, call in zip(steps, llm.calls):
            n_steps += 1
            t = s["trial"]
            body = body_of(call["user"], header)
            if t > 1 and k_in_trial[t] == 0 and (body.strip() or s["mem_tokens"] != 0):
                reset_ok = False
            # the prompt may show at most the commands this attempt has issued so far, and no attempt separator
            if sum(ln.startswith("> ") for ln in body.splitlines()) > k_in_trial[t] or "ended without success" in body:
                leak_ok = False
            k_in_trial[t] += 1
            max_mem = max(max_mem, s["mem_tokens"])
            budget_ok &= s["mem_tokens"] <= B
            sys_ok &= (MT_SYSTEM_NOTE in call["system"]) == (t == 1)
            smp = call.get("kw", {}).get("sample")
            if t == 1:
                sample_ok &= (smp is None) if temp is None else (smp is not None and smp["temperature"] == 0.7)
            else:
                sample_ok &= smp is not None and smp["temperature"] == 0.7
        print(f"   {e['gamefile'].split('/')[-2][:48]} ({'greedy' if temp is None else 'T=0.7 s1'}): steps per attempt "
              f"{dict(k_in_trial)}, max mem_tokens {max(s['mem_tokens'] for s in steps)}, window full at "
              f"{sum(s['mem_compressed'] for s in steps)} steps")
    check(n_steps > 0 and reset_ok, "C020a: rendered history empty at the first step of attempts 2 and 3")
    check(n_steps > 0 and leak_ok, "C020a: no prompt of an attempt shows a command or separator of an earlier attempt")
    check(n_steps > 0 and budget_ok, f"C020b: rendered history <= {B} tokens at all {n_steps} steps (max {max_mem})")
    check(n_steps > 0 and sys_ok, "C020c: multi-attempt note in attempt 1 only (attempts 2-3: plain system prompt)")
    check(n_steps > 0 and sample_ok, "C020c: attempt 1 greedy / T = 0.7 as the run; attempts 2-3 sample with T = 0.7")


def replay(e, mem, env):
    mem.reset(e["task"])
    mem.set_room(env.reset_to(e["gamefile"])[0])
    for s in e["steps"]:
        if s["kind"] != "trial_sep":
            yield s, mem.render(B)
        mem.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))


def c025a(env):
    for run in ("mt140_ctm512", "mt_ood_ctm512"):
        n = mism = over = bad_cause = diff_fail = known = 0
        for e in episodes(run):
            off, on = CTMLite(tokenizer=tok), CTMLite(tokenizer=tok)
            on.mask_cause = True
            for (s, _), (_, txt_on) in zip(replay(e, off, env), replay(e, on, env)):
                n += 1
                mism += "mem_tokens" in s and off.last_render_tokens != s["mem_tokens"]
                over += on.last_render_tokens > B
                bad_cause += any(c != "cause unknown" for c in on.ledger.fail_cause.values())
                diff_fail += dict(on.ledger.fail_count) != dict(off.ledger.fail_count)
            known += sum(c != "cause unknown" for c in off.ledger.fail_cause.values())
        check(n > 0 and mism == 0, f"C025a flag off: {run} renders match the log at all {n} steps")
        check(n > 0 and over == 0 and bad_cause == 0 and diff_fail == 0,
              f"C025a flag on: {run} same failures, every cause 'cause unknown', all renders <= {B} "
              f"({known} distinct failed commands per episode-end had a known cause without the mask)")
    e = next(e for e in episodes("mt140_ctm512") if any(s["obs"] == "Nothing happens." for s in e["steps"]))
    on = CTMLite(tokenizer=tok)
    on.mask_cause = True
    off = CTMLite(tokenizer=tok)
    for _ in replay(e, on, env):
        pass
    for _ in replay(e, off, env):
        pass
    fl = lambda m: [ln for ln in m.render(B).splitlines() if " x" in ln and ln.startswith("- ")]  # noqa: E731
    print("    example, off:", fl(off)[:2])
    print("    example, on: ", fl(on)[:2])


def c025b(env):
    for run in ("mt140_sw512", "mt_ood_sw512"):
        n = over = wrong = same_bad = n_fail = 0
        causes = Counter()
        for e in episodes(run):
            sc, sw, ctm = SlidingWindowCause(tokenizer=tok), SlidingWindow(tokenizer=tok), CTMLite(tokenizer=tok)
            sc.reset(e["task"])
            room_hdr = env.reset_to(e["gamefile"])[0]
            sc.set_room(room_hdr)
            sw.reset(e["task"])
            ctm.reset(e["task"])
            ctm.set_room(room_hdr)
            for s in e["steps"]:
                if s["kind"] != "trial_sep":
                    n += 1
                    a, b = sc.render(B), sw.render(B)
                    over += sc.last_render_tokens > B
                    if "Nothing happens. (" not in a and not b.endswith(a):  # a longer step may fall out at the edge
                        same_bad += 1
                st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
                ctm.add(st)
                sc.add(st)
                sw.add(st)
                if s["kind"] == "act" and s["obs"].strip() == "Nothing happens." and is_valid_command(s["text"]):
                    n_fail += 1
                    want = f"Nothing happens. ({ctm.ledger.fail_cause[s['text']]})"
                    wrong += sc.steps[-1].obs != want
                    causes["cause unknown" if "cause unknown" in want else re.sub(r"\d+", "N", want[18:-1])] += 1
        check(n > 0 and n_fail > 0 and wrong == 0, f"C025b: {run} cause inlined at all {n_fail} valid failures, equal to the CTM ledger's")
        check(n > 0 and over == 0, f"C025b: {run} all {n} renders <= {B} tokens")
        check(n > 0 and same_bad == 0, f"C025b: {run} renders without an inlined cause are the plain window's newest "
              f"steps ({same_bad} exceptions)")
        print("    causes:", causes.most_common(6))
    e = next(e for e in episodes("mt140_sw512") if any(s["obs"] == "Nothing happens." for s in e["steps"]))
    sc = SlidingWindowCause(tokenizer=tok)
    for _ in replay(e, sc, env):
        pass
    print("    example:", [ln for ln in sc.render(B).splitlines() if ln.startswith("Nothing happens. (")][:3])


def main():
    from ctm.env import AlfredTW
    env = AlfredTW()
    only = sys.argv[1:] or ["c020", "c025a", "c025b"]
    for f in (c020, c025a, c025b):
        if f.__name__ in only:
            f(env)
    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
