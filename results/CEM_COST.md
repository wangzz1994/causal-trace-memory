# Memory-side cost per game (Qwen2.5-7B agent, K=3 × 30 steps)

Per game averages. 'mem' = extra LLM calls made by the memory (CEM extraction, Reflexion reflections, recursive summaries). CEM tokens marked * are reconstructed (exact prompt re-tokenization with the rule ledger as the ledger-JSON stand-in; generated tokens from a per-run latency fit) — see scripts/cem_cost.py.

| run | SR | agent calls | agent prompt tok | agent gen tok | mem calls | mem prompt tok | mem gen tok | mem time s | agent time s | wall s | mem share of wall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mt140_full | 55.7 | 48.0 | 132.2k | 765 | 0.0 | 0.0k | 0 | 0 | 57 | 64 | 0% |
| mt140_sw512 | 69.3 | 42.0 | 89.3k | 622 | 0.0 | 0.0k | 0 | 0 | 40 | 47 | 0% |
| mt140_ctm512 | 79.3 | 34.3 | 72.9k | 541 | 0.0 | 0.0k | 0 | 0 | 34 | 39 | 0% |
| mt140_reflexion512 | 65.0 | 43.6 | 92.0k | 672 | 0.8 | 0.8k | 78 | 5 | 80 | 93 | 6% |
| mt140_ctm512_cem4 | 79.3 | 37.9 | 80.9k | 589 | 16.0 | 46.9k* | 1981* | 146 | 65 | 217 | 67% |
| mt140_ctm512_cem4_t07_s1 | 67.9 | 39.5 | 84.5k | 602 | 16.8 | 49.1k* | 1992* | 84 | 39 | 130 | 65% |
| mt140_ctm512_cem4_t07_s2 | 70.7 | 41.0 | 88.1k | 641 | 17.4 | 51.1k* | 2097* | 89 | 41 | 137 | 65% |
| mt_ood_full | 57.5 | 45.3 | 121.6k | 668 | 0.0 | 0.0k | 0 | 0 | 50 | 57 | 0% |
| mt_ood_sw512 | 69.4 | 41.4 | 87.5k | 589 | 0.0 | 0.0k | 0 | 0 | 39 | 45 | 0% |
| mt_ood_ctm512 | 76.9 | 35.2 | 74.5k | 550 | 0.0 | 0.0k | 0 | 0 | 35 | 40 | 0% |
| mt_ood_reflexion512 | 67.9 | 41.1 | 85.7k | 612 | 0.8 | 0.8k | 75 | 5 | 76 | 87 | 6% |
| mt_ood_ctm512_cem4 | 74.6 | 38.5 | 81.5k | 598 | 16.3 | 47.2k* | 1899* | 153 | 69 | 228 | 67% |
| mt_ood_ctm512_cem4_t07_s1 | 74.6 | 40.0 | 85.5k | 624 | 17.1 | 49.8k* | 2154* | 91 | 40 | 137 | 67% |
| mt_ood_ctm512_cem4_t07_s2 | 70.1 | 40.8 | 86.7k | 612 | 17.5 | 50.8k* | 2099* | 90 | 40 | 135 | 66% |
| mt140_rs512 | 60.7 | 46.5 | 99.7k | 699 | 32.1 | 5.3k | 1485 | 51 | 45 | 103 | 49% |

## Relative to sliding window (same split, greedy)
- mt140: CEM v0.4 adds 16.0 calls/game (0.42 per agent step); total prompt tokens ×1.43 vs sw512; wall time ×4.62 (memory share 67%); SR +10.0 pp. Reflexion: 0.84 calls/game, prompt ×1.04, wall ×1.97, SR -4.3 pp.
- mt_ood: CEM v0.4 adds 16.3 calls/game (0.42 per agent step); total prompt tokens ×1.47 vs sw512; wall time ×5.09 (memory share 67%); SR +5.2 pp. Reflexion: 0.77 calls/game, prompt ×0.99, wall ×1.94, SR -1.5 pp.

Latency fit (a + b·prompt + c·gen, seconds) per run: mt140_ctm512_cem4: a=-0.195, b=0.416/1k tok, c=0.0655/tok; mt140_ctm512_cem4_t07_s1: a=-0.115, b=0.249/1k tok, c=0.0372/tok; mt140_ctm512_cem4_t07_s2: a=-0.118, b=0.251/1k tok, c=0.0373/tok; mt_ood_ctm512_cem4: a=-0.481, b=0.560/1k tok, c=0.0706/tok; mt_ood_ctm512_cem4_t07_s1: a=-0.127, b=0.255/1k tok, c=0.0375/tok; mt_ood_ctm512_cem4_t07_s2: a=-0.139, b=0.262/1k tok, c=0.0375/tok

## Same-GPU comparison (seeded runs, all on GPU0 alone)
The greedy cem4 and reflexion runs above shared GPU1 with a 3B job (agent time 65–80 s vs 34–40 s for the others), which inflates their wall-time ratios; Reflexion's own reflection time is only ~5 s/game. Seeded runs ran on GPU0 without a co-tenant:

| split | sw512 s1 / s2 wall s/game | cem4 s1 / s2 wall s/game | cem4 / sw512 |
|---|---|---|---|
| mt140 | 51 / 52 | 133 / 140 | ×2.65 |
| mt_ood | 50 / 45 | 140 / 138 | ×2.92 |

Summary: CEM v0.4 costs ~16–17 extra LLM calls per game (0.42 per agent step), ~47–51k extra prompt tokens (≈ +57% of the agent's own prompt tokens; ≈84% of it is the fixed system + few-shot prefix of the two extraction prompts — 2.1k + 2.8k tokens per batch × 8 batches per game — which prefix caching would remove) and ~2k generated tokens; on the same GPU it makes a game ≈2.6× slower than sw512, with ~65% of wall time spent in extraction. Reflexion adds <1 call and <1k prompt tokens per game (~5 s). The rule ledger has no LLM cost and is the fastest method (fewer agent steps because more games end early).
