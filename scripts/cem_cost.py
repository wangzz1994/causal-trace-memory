"""Memory-side cost per game -> results/CEM_COST.md (CPU, read-only on run logs).

For each run: agent calls / prompt / generated tokens / time (exact, from step logs), extra memory-LLM calls
(CEM extraction, Reflexion reflections, recursive summaries), their prompt / generated tokens and time, and the memory
share of wall time. Reflexion and summary tokens are logged exactly. CEM v0.4 logged only calls and time, so its
tokens are reconstructed:
  prompt: the two prompts of every batch (system + few-shot + user message, batching as online: every 5 non-separator
          steps and at each attempt end) re-tokenized exactly; the 'Current ledger' JSON is approximated by the rule
          ledger state at that point (same schema); retry calls (calls beyond 2 per batch) are counted at the batch mean.
  generated: from a per-run least-squares latency model fitted on that run's agent calls,
          latency = a + b * prompt_tokens + c * gen_tokens, inverted for the CEM calls' total time.
Wall times depend on GPU sharing (GPU1 runs shared the card with a 3B job), so compare shares within a run.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from transformers import AutoTokenizer  # noqa: E402

from ctm.causal.cem import BATCH, FEWSHOT_V03_PATH, SYSTEM_A, SYSTEM_B, _split_fewshot, load_fewshot, user_msg  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.eval.metrics import strict_success  # noqa: E402
from ctm.memory.ctm_lite import _Ledger  # noqa: E402
from ctm.paths import QWEN_7B  # noqa: E402
from ctm.types import Step  # noqa: E402
from summarize_results import load_episodes  # noqa: E402

R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
tok = AutoTokenizer.from_pretrained(QWEN_7B)
FS_A, FS_B = _split_fewshot(load_fewshot(FEWSHOT_V03_PATH))
env = AlfredTW()


def n_chat(system, user):
    return len(tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": user}],
                                       add_generation_prompt=True))


def fs_text(fs):
    return "".join(f"Example:\n{ex['user']}\n{json.dumps(ex['answer'])}\n\n" for ex in fs)


PREFIX_A, PREFIX_B = fs_text(FS_A), fs_text(FS_B)


def cem_prompt_tokens(t):
    """Exact batch prompts, ledger JSON approximated by the rule ledger. Returns (n_batches, total prompt tokens)."""
    header = env.reset_to(t["gamefile"])[0]
    room = header.split("Your task is to:")[0].strip()
    G = _Ledger(t["task"])
    buf, total, nb = [], 0, 0

    def flush():
        nonlocal buf, total, nb
        if not buf:
            return
        msg = user_msg(t["task"], room, G, buf)
        total += n_chat(SYSTEM_A, PREFIX_A + msg) + n_chat(SYSTEM_B, PREFIX_B + msg)
        nb += 1
        buf = []

    for s in t["steps"]:
        st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
        buf.append(st)
        if s["kind"] == "trial_sep" or sum(x.kind != "trial_sep" for x in buf) >= BATCH:
            flush()
        G.update(st)  # ledger shown to the next batch = state after these steps
    flush()
    return nb, total


def run_stats(name):
    d = R / name
    if not (d / "summary.json").exists():
        return None
    summ, eps = load_episodes(d)
    agent = [s for e in eps for s in e["steps"] if s["kind"] != "trial_sep"]
    X = np.array([[1, s["prompt_tokens"], s["gen_tokens"]] for s in agent], float)
    y = np.array([s["latency"] for s in agent], float)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    n = len(eps)
    ms = [e["memory_stats"] for e in eps]
    out = {"name": name, "games": n, "sr": 100 * sum(map(strict_success, eps)) / n,
           "agent_calls": len(agent) / n, "agent_prompt": X[:, 1].sum() / n, "agent_gen": X[:, 2].sum() / n,
           "agent_time": y.sum() / n, "wall": sum(e["elapsed"] for e in eps) / n, "coef": coef.tolist(),
           "mem_calls": 0.0, "mem_prompt": 0.0, "mem_gen": 0.0, "mem_time": 0.0, "estimated": False}
    if any("cem_calls" in m for m in ms):
        calls = sum(m["cem_calls"] for m in ms)
        tsum = sum(m["cem_time_s"] for m in ms)
        nb = pt = 0
        for e in eps:
            b, p = cem_prompt_tokens(e)
            nb += b
            pt += p
        pt *= calls / max(1, 2 * nb)  # retries at the batch mean
        a, b, c = coef
        gen = max(0.0, (tsum - calls * a - b * pt) / c) if c > 0 else float("nan")
        out.update(mem_calls=calls / n, mem_prompt=pt / n, mem_gen=gen / n, mem_time=tsum / n, estimated=True,
                   parse_fail=sum(m["cem_parse_fail"] for m in ms), skipped=sum(m["cem_skipped"] for m in ms))
    elif any(m.get("summary_calls") for m in ms):
        out.update(mem_calls=sum(m["summary_calls"] for m in ms) / n,
                   mem_prompt=sum(m["summary_prompt_tokens"] for m in ms) / n,
                   mem_gen=sum(m["summary_gen_tokens"] for m in ms) / n,
                   mem_time=sum(m["summary_time_s"] for m in ms) / n)
    return out


RUNS = []
for sp in ("mt140", "mt_ood"):
    for c in ("full", "sw512", "ctm512", "reflexion512", "ctm512_cem4"):
        RUNS.append(f"{sp}_{c}")
    RUNS += [f"{sp}_ctm512_cem4_t07_s1", f"{sp}_ctm512_cem4_t07_s2"]
RUNS += ["mt140_rs512"]


def main():
    rows = [r for r in (run_stats(n) for n in RUNS) if r]
    L = ["# Memory-side cost per game (Qwen2.5-7B agent, K=3 × 30 steps)", "",
         "Per game averages. 'mem' = extra LLM calls made by the memory (CEM extraction, Reflexion reflections, "
         "recursive summaries). CEM tokens marked * are reconstructed (exact prompt re-tokenization with the rule "
         "ledger as the ledger-JSON stand-in; generated tokens from a per-run latency fit) — see scripts/cem_cost.py.",
         "", "| run | SR | agent calls | agent prompt tok | agent gen tok | mem calls | mem prompt tok | mem gen tok | "
         "mem time s | agent time s | wall s | mem share of wall |", "|" + "---|" * 12]
    for r in rows:
        star = "*" if r["estimated"] else ""
        L.append(f"| {r['name']} | {r['sr']:.1f} | {r['agent_calls']:.1f} | {r['agent_prompt']/1e3:.1f}k | "
                 f"{r['agent_gen']:.0f} | {r['mem_calls']:.1f} | {r['mem_prompt']/1e3:.1f}k{star} | {r['mem_gen']:.0f}{star} | "
                 f"{r['mem_time']:.0f} | {r['agent_time']:.0f} | {r['wall']:.0f} | {100*r['mem_time']/r['wall']:.0f}% |")
    by = {r["name"]: r for r in rows}
    L += ["", "## Relative to sliding window (same split, greedy)"]
    for sp in ("mt140", "mt_ood"):
        sw, cem, rf = by.get(f"{sp}_sw512"), by.get(f"{sp}_ctm512_cem4"), by.get(f"{sp}_reflexion512")
        if not sw or not cem:
            continue
        tot = lambda r: r["agent_prompt"] + r["mem_prompt"]  # noqa: E731
        L.append(f"- {sp}: CEM v0.4 adds {cem['mem_calls']:.1f} calls/game ({cem['mem_calls']/cem['agent_calls']:.2f} per agent "
                 f"step); total prompt tokens ×{tot(cem)/tot(sw):.2f} vs sw512; wall time ×{cem['wall']/sw['wall']:.2f} "
                 f"(memory share {100*cem['mem_time']/cem['wall']:.0f}%); SR +{cem['sr']-sw['sr']:.1f} pp."
                 + (f" Reflexion: {rf['mem_calls']:.2f} calls/game, prompt ×{tot(rf)/tot(sw):.2f}, wall ×{rf['wall']/sw['wall']:.2f}, "
                    f"SR {rf['sr']-sw['sr']:+.1f} pp." if rf else ""))
    L += ["", "Latency fit (a + b·prompt + c·gen, seconds) per run: "
          + "; ".join(f"{r['name']}: a={r['coef'][0]:.3f}, b={1e3*r['coef'][1]:.3f}/1k tok, c={r['coef'][2]:.4f}/tok"
                      for r in rows if r["estimated"])]
    (R / "CEM_COST.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
