"""Compute per game (10/30, review A12) -> results/COST_STATS.md (overwritten). CPU only, greedy runs.

Per method and split, means over games: agent LLM calls (= agent steps), extra LLM calls made by the memory itself
(Reflexion reflections, recursive summaries, CEM extraction calls), agent prompt tokens (thousands), extra prompt tokens
of the memory's own calls where they are logged (summaries and reflections; CEM's are not logged per call, see
results/CEM_COST.md), and wall-clock seconds per game on the shared V100s.
"""
import json
import statistics as st
from pathlib import Path

R = Path("/workspace/results")
METHODS = [("full", "Full history"), ("sw512", "Sliding window"), ("om512", "Observation masking"),
           ("rs512", "Recursive summary"), ("reflexion512", "Reflexion"), ("retry_nomem", "No-memory retry"),
           ("ctm512", "CTM (rule ledger)"), ("ctm512_cem5", "CTM-CEM v0.5"), ("ctm_then_retry", "CTM attempt 1, then retry"),
           ("ctm512_guard", "CTM + stall guard")]


def main():
    rows = ["# Compute per game (auto: scripts/cost_stats.py; greedy runs)", "",
            "| method | split | games | agent calls | memory calls | agent prompt tokens (k) | memory prompt tokens (k) | wall-clock (s) |",
            "|---|---|---|---|---|---|---|---|"]
    for cfg, label in METHODS:
        for split, sp in (("mt140", "seen"), ("mt_ood", "unseen")):
            d = R / f"{split}_{cfg}"
            if not (d / "episodes").is_dir():
                continue
            calls, mcalls, pt, mpt, wall = [], [], [], [], []
            for f in sorted((d / "episodes").glob("ep_*.json")):
                e = json.load(open(f))
                ms = e.get("memory_stats") or {}
                calls.append(e["n_steps"])
                mcalls.append(ms.get("summary_calls", 0) + ms.get("cem_calls", 0))
                pt.append(e["total_prompt_tokens"] / 1000)
                mpt.append(ms.get("summary_prompt_tokens", 0) / 1000)
                wall.append(e["elapsed"])
            cem = "ctm512_cem" in cfg
            rows.append(f"| {label} | {sp} | {len(calls)} | {st.mean(calls):.1f} | {st.mean(mcalls):.1f} | {st.mean(pt):.1f} | "
                        + ("n/l" if cem else f"{st.mean(mpt):.1f}") + f" | {st.mean(wall):.0f} |")
    rows += ["", "n/l: not logged per call (CEM v0.4: about 47-51k extra prompt tokens per game, results/CEM_COST.md). "
             "CTM attempt 1, then retry: attempt 1 is reused from the CTM run, so its wall-clock covers attempts 2-3 only."]
    (R / "COST_STATS.md").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
