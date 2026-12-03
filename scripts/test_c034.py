"""C034 checks before the GPU runs (docs/protocols/10). CPU, tokenizer only, real ALFWorld env, scripted LLM.

B: the retries (attempts 2-3) of an X_then_retry episode do not depend on attempt 1. For games whose attempt 1 failed in
   two different source runs, first_trial_then_retry is run with each source and the same scripted LLM: the prompts,
   sampling arguments and actions of attempts 2-3 must be identical, and no retry prompt may show more commands than
   the current attempt has issued (none of attempt 1). Seen: sources mt140_sw512_cause and mt140_ctm512 (greedy);
   unseen: mt_ood_sw512 and mt_ood_ctm512 (mt_ood_sw512_cause does not exist yet; the code path is the same).
A: the protocol-08 checks of the two flags on unseen are scripts/test_v6_c020_c025.py c025a c025b (they replay
   mt_ood_ctm512 / mt_ood_sw512 as well as the seen runs); run separately.
"""
import json
import sys
from argparse import Namespace
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.agent import ReActAgent  # noqa: E402
from ctm.fake_llm import FakeLLM  # noqa: E402
from ctm.memory.full import FullContext  # noqa: E402
from ctm.prompts import load_react_prompts  # noqa: E402
from ctm.run import first_trial_then_retry  # noqa: E402

R = Path("/workspace/results")
tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
ok = True


def check(c, msg):
    global ok
    print(("PASS " if c else "FAIL ") + msg)
    ok &= bool(c)


def failed_first(run, i):
    e = json.load(open(R / run / "episodes" / f"ep_{i:04d}.json"))
    return not e["trials"][0]["won"], e


def body_of(user_msg):
    body = user_msg.split("Now the real task. Continue from the last line.\n\n", 1)[1]
    assert body.endswith("\n> ")
    return body[:-3]  # drop the open "> " the model continues from


def main():
    from ctm.env import AlfredTW
    env = AlfredTW()
    for tasks_f, src_a, src_b, seed in (("tasks_mt140.json", "mt140_sw512_cause", "mt140_ctm512", None),
                                        ("tasks_mt140.json", "mt140_sw512_cause_t07_s1", "mt140_ctm512_t07_s1", 1),
                                        ("tasks_ood.json", "mt_ood_sw512", "mt_ood_ctm512", None)):
        tasks = json.load(open(f"/workspace/data/{tasks_f}"))
        games = [i for i in range(len(tasks)) if failed_first(src_a, i)[0] and failed_first(src_b, i)[0]][:5]
        same = clean = True
        n_calls = 0
        for i in games:
            script = [s["text"] for s in failed_first(src_a, i)[1]["steps"] if s["kind"] == "act"][:20] or ["look"]
            outs = []
            for src in (src_a, src_b):
                llm = FakeLLM(script * 6, tokenizer=tok)
                agent = ReActAgent(llm, load_react_prompts(), max_steps=50, budget_tokens=512)
                agent.retry_nomem = True
                agent.temperature, agent.seed, agent.retry_seed = (0.7, seed, seed) if seed else (None, 0, 0)
                args = Namespace(first_trial_from=str(R / src), trials=3, max_steps_per_trial=30)
                out = first_trial_then_retry(agent, env, FullContext(tokenizer=tok), tasks[i], i, args)
                retry = [s for s in out["steps"] if s.get("trial", 1) >= 2 and s["kind"] != "trial_sep"]
                k = {}
                for s, c in zip(retry, llm.calls):
                    clean &= sum(ln.startswith("> ") for ln in body_of(c["user"]).splitlines()) <= k.get(s["trial"], 0)
                    k[s["trial"]] = k.get(s["trial"], 0) + 1
                outs.append(([(c["system"], c["user"], c.get("kw")) for c in llm.calls],
                             [(s["trial"], s["text"], s["obs"]) for s in retry], [t["won"] for t in out["trials"][1:]]))
                n_calls += len(llm.calls)
            same &= outs[0] == outs[1]
        check(len(games) > 0 and same, f"B: {tasks_f} seed {seed or 'greedy'}: retries identical with attempt 1 from "
              f"{src_a} or {src_b} ({len(games)} games, {n_calls} scripted calls)")
        check(len(games) > 0 and clean, f"B: {tasks_f} seed {seed or 'greedy'}: no retry prompt shows a command of attempt 1")
    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
