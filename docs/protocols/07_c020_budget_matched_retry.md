# Protocol 07 — Budget-matched no-memory retry (CCFA v6 review C020)

Written 2026-11-03, before any run it governs. Commit hash and time: docs/protocols/PROVENANCE.md.

## Question

The paper's no-memory retry (`retry_nomem`) plays attempt 1 with the **full** in-episode history (no budget) and
attempts 2–3 from scratch. CTM and the sliding window are held to B = 512 tokens. Is the comparison against the
retry confounded by this budget difference? C020 adds a retry whose attempts all use the same B = 512 sliding window.

## Configuration (`retry_sw512`)

```
python -m ctm.run --memory sliding --budget-tokens 512 --trials 3 --max-steps-per-trial 30 --retry-nomem \
    [--temperature 0.7 --seed N] --tasks /workspace/data/tasks_mt140.json   (unseen: tasks_ood.json) --out ...
```

- Attempt 1 is a **sliding-window (B = 512) attempt 1**, not a full-history one as in `retry_nomem`. It keeps the
  multi-attempt system note, as `retry_nomem` and `sw512` do, so attempt 1 of `retry_sw512` has the same prompt,
  memory and per-step seeds as attempt 1 of `sw512`; the two runs differ only from attempt 2 on. (Check after the
  runs: attempt-1 SR of `retry_sw512` vs `sw512`, same seed; any difference is GPU non-determinism and is reported.)
- Attempts 2 and 3 start from an empty memory, without the attempt separator and without the multi-attempt note, and
  sample with T = 0.7 and a fixed per-(game, attempt, step) seed — exactly the `retry_nomem` retry code path
  (`ReActAgent.run_episode`, `retry_nomem=True`); only the memory class differs (sliding window, B = 512, instead of
  full history), so the retries are also budget-limited.
- Greedy run: attempt 1 greedy, retries T = 0.7 with seed 0 (as `retry_nomem`). Seed run `_t07_sN`: every step
  T = 0.7, seed N (as `retry_nomem_t07_sN`).
- No code change was needed: `--memory sliding --retry-nomem` already resets the memory at the start of attempts 2–3
  and the sliding window enforces the budget. Checked before the runs with `scripts/test_v6_c020_c025.py` (CPU, real
  ALFWorld environment, scripted LLM replaying the commands of failed seen games; results in PROVENANCE.md and the
  first report): (a) the rendered history is empty at the first step of attempts 2 and 3 and no prompt of an attempt
  shows a command or separator of an earlier attempt; (b) the rendered history is ≤ 512 tokens at every step.
  "≤ 512" refers, as everywhere in the paper, to the memory part of the prompt; the fixed system prompt, few-shot
  examples, task header and current observation are not part of B.

## Runs (12; order fixed)

1. `mt140_retry_sw512`, `mt_ood_retry_sw512`, `mt140_retry_sw512_t07_s1`, `mt_ood_retry_sw512_t07_s1`,
   `mt140_retry_sw512_t07_s2`, `mt_ood_retry_sw512_t07_s2` (greedy, s1, s2 for both splits — first).
2. After the C025 runs (protocol 08): `_t07_s3`, `_t07_s4`, `_t07_s5` for both splits.

No other seed and no other configuration is run for C020. A failed run is re-run once from scratch (new directory
name suffix `_r`); if it fails again it is reported as failed and its seed is dropped from both sides of every pair.

## Comparisons (added to `PAIRS` in scripts/pooled_test.py)

| A | B | question |
|---|---|---|
| ctm512 | retry_sw512 | CTM against a retry with the same budget |
| sw512 | retry_sw512 | cross-attempt raw memory against no memory, same budget and same attempt 1 |
| retry_sw512 | retry_nomem | does the retry's full-history attempt 1 matter (budget confound of the main comparison) |
| ctm_then_retry | retry_sw512 | CTM attempt 1 + no-memory retries against the budget-matched retry |

- Splits: seen (ID), unseen (OOD), seen+unseen (ID+OOD), as every other row of POOLED_SUMMARY.
- Seeds: greedy + every T = 0.7 seed finished for both methods (pairs only the seeds both sides have).
- Test: the existing game-clustered sign-flip permutation test on per-game mean paired differences (10 000 flips,
  random seed 0, two-sided); effect = mean paired SR difference with a 95 % bootstrap CI over games (2000 resamples);
  CMH and GEE as sensitivity columns. Strict success, SR@3 (any of the three attempts), as for every main comparison.
- Multiplicity: the four rows above on ID+OOD form one Holm family (C020 family), reported next to the unchanged
  primary family of the paper. Within-split rows are secondary.

## Decision rule (fixed now; applied to the final seed set greedy + s1–s5)

- **ctm512 vs retry_sw512.** p < 0.05 (Holm, C020 family) and Δ > 0: report that CTM is better than a
  budget-matched retry. Otherwise: report the Δ, CI and p, and state that there is no evidence of a difference with a
  budget-matched retry; the paper's statement about the (full-history) retry is unchanged, and "better than retry"
  is not written.
- **retry_sw512 vs retry_nomem.** p < 0.05 (Holm): the main comparison against `retry_nomem` is budget-confounded;
  both retry rows are then reported side by side wherever the retry appears. p ≥ 0.05: report as no detected effect
  of the attempt-1 budget, with the CI (not as evidence of equality).
- **sw512 vs retry_sw512** and **ctm_then_retry vs retry_sw512**: reported with Δ, CI, p; interpretation as above.
- [omitted: internal scheduling / coordination note]
- Every result is reported, including null and negative ones.
