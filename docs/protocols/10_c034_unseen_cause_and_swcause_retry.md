# Protocol 10 — Unseen cause ablation and window-with-cause then retry (CCFA review C034)

Written 2026-11-04, before any run it governs; base commit 1c8e62a. Commit hash and time: docs/protocols/PROVENANCE.md.

## Question

Protocol 08 found on seen (greedy/s1/s2) that masking the cause costs CTM 4.5 pp (p = 0.021) and that inlining the
rule cause into a sliding window adds 10.5 pp (p = 0.0001), with the window-with-cause not distinguished from CTM.
C034 tests the same pattern **independently on unseen**, with the criteria fixed below before the first run, and asks
whether the window-with-cause's advantage over the retry lives in attempt 1 (as found for CTM with ctm_then_retry).

## A. Unseen cause ablation (6 runs; configuration identical to protocol 08)

- `mt_ood_ctm512_maskcause{,_t07_s1,_t07_s2}`: `--memory ctm --mask-cause`
- `mt_ood_sw512_cause{,_t07_s1,_t07_s2}`: `--memory sliding --inline-cause`
- Both: `--budget-tokens 512 --trials 3 --max-steps-per-trial 30 --tasks /workspace/data/tasks_ood.json`, greedy and
  `--temperature 0.7 --seed N` for s1, s2.

## B. Window-with-cause then retry (6 runs; method of the existing ctm_then_retry)

- `mt140_swcause_then_retry{,_t07_s1,_t07_s2}`: attempt 1 taken from `mt140_sw512_cause{,_t07_s1,_t07_s2}`.
- `mt_ood_swcause_then_retry{,_t07_s1,_t07_s2}`: attempt 1 taken from `mt_ood_sw512_cause{,…}` (run A first).
- Command as the ctm_then_retry job lines: `--memory full --budget-tokens 512 --trials 3 --max-steps-per-trial 30
  --retry-nomem [--temperature 0.7 --seed N] --first-trial-from /workspace/results/<source> --tasks …`. If attempt 1 of the
  source game was won, the episode is that attempt; otherwise attempts 2–3 are no-memory retries (full history within
  each retry, sampling T = 0.7 with the run's seed, seeds per (game, attempt, step)), exactly as ctm_then_retry. The
  retries therefore do not depend on attempt 1 (only on whether it was won).

## Order

A (6 runs) first, then B (6 runs). Each B job of unseen waits for its source run's DONE marker. No other run.
A failed run is re-run once from scratch (suffix `_r`); if it fails again it is reported and its seed dropped from
both sides of every pair.

## Comparisons (scripts/pooled_test.py, statistics unchanged)

Pairs only the seeds both sides have (greedy, s1, s2 for these configurations). The C025 pairs move from `ABL_PAIRS`
(seen only) to `PAIRS` (seen, unseen, seen+unseen); their seen rows are unchanged.

**Unseen Holm family (4 rows, OOD split), fixed in advance:**

| A vs B |
|---|
| sw512_cause vs sw512 |
| ctm512_maskcause vs ctm512 |
| ctm512 vs sw512_cause |
| sw512_cause vs retry_nomem |

**Exploratory (uncorrected):** ctm512_maskcause vs sw512 (unseen); swcause_then_retry vs retry_nomem, vs retry_sw512,
vs ctm_then_retry, and sw512_cause vs swcause_then_retry (seen, unseen, seen+unseen); sw512_cause and
ctm512_maskcause rows pooled over seen+unseen.

Test: game-clustered sign-flip permutation test (10 000 flips, seed 0), bootstrap CI over games, CMH/GEE as sensitivity
columns; strict SR@3. Holm over the four unseen rows' permutation p.

## Criteria (fixed now; everything is reported, including results that do not support them)

- "The cause contributes to CTM's gain" holds on unseen iff `ctm512_maskcause vs ctm512` has Δ < 0 and Holm p < 0.05.
- "The cause alone helps the window" holds on unseen iff `sw512_cause vs sw512` has Δ > 0 and Holm p < 0.05.
- If `ctm512 vs sw512_cause` is not significant (Holm p ≥ 0.05), only its CI is reported and the two are described as
  "not distinguished", never as equal.
- Every other row: Δ, CI and p, with no interpretation fixed in advance.

## Also reported per configuration (paper Table A10)

Env SR@1, number of games failed in attempt 1, and the share of those won in attempt 2 or 3 (definitions of
scripts/attempt_stats.py), per run and as the mean of runs, for sw512_cause, ctm512_maskcause and swcause_then_retry
on both splits, next to ctm512, sw512, retry_nomem, retry_sw512 and ctm_then_retry on the same seeds. All episodes of the
new runs are delivered so that this table can be recomputed.

## Checks before the GPU runs (scripts/test_c034.py)

- Rendered memory ≤ 512 tokens (A; B's retries use full history by design, as ctm_then_retry).
- The two flags pass the protocol-08 checks on unseen (replay of mt_ood_ctm512 / mt_ood_sw512).
- B: the retries of an episode do not depend on attempt 1 — with a scripted LLM, replacing the source run's attempt 1
  of a failed game by another failed attempt 1 (from another run) gives identical prompts and actions in attempts 2–3,
  and no retry prompt contains a command of attempt 1.
