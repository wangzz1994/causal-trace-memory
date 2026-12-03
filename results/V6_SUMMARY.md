# Experiments C020 / C025 / C023 — results (2026-11-04)

Protocols: docs/protocols/07–09, commit `3b00005` (2026-11-03 07:27:41 UTC); provenance and pre-run checks in
docs/protocols/PROVENANCE.md. Queue: data/v6_jobs.txt, 20 jobs, all DONE, none failed (runner log results/V6_RUNS.md). First run started 2026-11-03 07:28:03 UTC; last job ended 2026-11-04 00:22:46 UTC; container
stopped 2026-11-04 00:26 UTC. Pooled tests: results/POOLED_SUMMARY.md (2026-11-04 00:24 UTC),
column "p (perm)" = game-clustered sign-flip permutation test. SR = strict success over the three attempts (SR@3).

## Runs

| run | greedy | s1 | s2 | s3 | s4 | s5 | mean ± std |
|---|---|---|---|---|---|---|---|
| mt140_retry_sw512 | 70.7 | 73.6 | 73.6 | 74.3 | 74.3 | 73.6 | 73.3 ± 1.3 |
| mt_ood_retry_sw512 | 76.1 | 79.9 | 78.4 | 78.4 | 73.1 | 78.4 | 77.4 ± 2.4 |
| mt140_ctm512_maskcause | 74.3 | 70.0 | 75.7 | | | | 73.3 ± 3.0 |
| mt140_sw512_cause | 81.4 | 77.9 | 76.4 | | | | 78.6 ± 2.6 |

For reference (existing runs, same seeds): mt140_retry_nomem 73.1 ± 1.4, mt_ood_retry_nomem 76.7 ± 0.9; mt140_sw512
66.0 ± 3.1, mt_ood_sw512 68.4 ± 2.6; mt140_ctm512 76.5 ± 2.6 (greedy/s1/s2: 79.3, 77.1, 77.1), mt_ood_ctm512 77.5 ± 1.9.

Protocol 07 check: the attempt-1 (env) success of retry_sw512 equals that of sw512 in all 12 (split, seed) pairs, e.g.
mt140 greedy 52.9 / 52.9, mt_ood s2 64.9 / 64.9 — attempt 1 is the same sliding-window attempt.

## C020 — budget-matched retry (greedy + s1–s5, both splits)

| A vs B | split | A wins / B wins | SR A / SR B | Δ [95% CI] | p (perm) | p (Holm, C020 family) |
|---|---|---|---|---|---|---|
| ctm512 vs retry_sw512 | seen | 95 / 68 | 76.5 / 73.3 | +3.2 [−1.0, +7.1] | 0.1363 | |
| ctm512 vs retry_sw512 | unseen | 67 / 66 | 77.5 / 77.4 | +0.1 [−3.4, +4.1] | 1.0000 | |
| ctm512 vs retry_sw512 | both | 162 / 134 | 77.0 / 75.3 | +1.7 [−1.2, +4.4] | 0.2534 | 0.5067 |
| sw512 vs retry_sw512 | seen | 40 / 102 | 66.0 / 73.3 | −7.4 [−10.5, −4.4] | 0.0001 | |
| sw512 vs retry_sw512 | unseen | 37 / 109 | 68.4 / 77.4 | −9.0 [−12.6, −5.2] | 0.0001 | |
| sw512 vs retry_sw512 | both | 77 / 211 | 67.2 / 75.3 | −8.2 [−10.6, −5.8] | 0.0001 | 0.0004 |
| retry_sw512 vs retry_nomem | seen | 18 / 16 | 73.3 / 73.1 | +0.2 [−1.1, +1.5] | 0.8665 | |
| retry_sw512 vs retry_nomem | unseen | 18 / 13 | 77.4 / 76.7 | +0.6 [−0.7, +2.1] | 0.5245 | |
| retry_sw512 vs retry_nomem | both | 36 / 29 | 75.3 / 74.9 | +0.4 [−0.5, +1.5] | 0.4835 | 0.5067 |
| ctm_then_retry vs retry_sw512 | seen | 54 / 20 | 77.4 / 73.3 | +4.0 [+1.9, +6.2] | 0.0003 | |
| ctm_then_retry vs retry_sw512 | unseen | 39 / 29 | 78.6 / 77.4 | +1.2 [−1.0, +3.5] | 0.3227 | |
| ctm_then_retry vs retry_sw512 | both | 93 / 49 | 78.0 / 75.3 | +2.7 [+1.2, +4.2] | 0.0008 | 0.0024 |

Unchanged rows against the full-history retry, for comparison: ctm512 vs retry_nomem, both splits, +2.1 [−0.9, +5.0],
p = 0.1741; sw512 vs retry_nomem −7.7 [−10.5, −5.2], p = 0.0001; ctm_then_retry vs retry_nomem +3.1 [+1.6, +4.6],
p = 0.0001.

Decision rule (protocol 07): ctm512 vs retry_sw512 is not significant (Holm p = 0.51), so there is no evidence that CTM
differs from a budget-matched retry; "better than retry" is not written. retry_sw512 vs retry_nomem is not significant
(Holm p = 0.51, Δ +0.4 [−0.5, +1.5]): no detected effect of the retry's attempt-1 budget, i.e. no evidence that the
main comparison against retry_nomem is budget-confounded (not evidence of equality). The sliding window is below the
budget-matched retry (−8.2, Holm p = 0.0004), and CTM-then-retry is above it (+2.7, Holm p = 0.0024), as against
retry_nomem.

## C025 — cause masking (seen, greedy/s1/s2; exploratory)

| A vs B | A wins / B wins | SR A / SR B | Δ [95% CI] | p (perm) |
|---|---|---|---|---|
| ctm512_maskcause vs ctm512 | 17 / 36 | 73.3 / 77.9 | −4.5 [−8.3, −1.0] | 0.0212 |
| sw512_cause vs sw512 | 52 / 8 | 78.6 / 68.1 | +10.5 [+6.7, +14.5] | 0.0001 |
| ctm512 vs sw512_cause | 26 / 29 | 77.9 / 78.6 | −0.7 [−4.5, +3.1] | 0.8027 |
| ctm512_maskcause vs sw512 | 53 / 31 | 73.3 / 68.1 | +5.2 [+0.7, +9.8] | 0.0277 |

Decision rule (protocol 08): the cause text contributes to CTM (masking it: −4.5 pp, p = 0.021), and the cause text
alone helps a sliding window (+10.5 pp, p = 0.0001). A sliding window with inlined causes is not distinguishable from
CTM (−0.7 [−4.5, +3.1], p = 0.80); CTM without causes still beats the plain window (+5.2, p = 0.028). Uncorrected,
3 seeds × 140 seen games.

## C023 — "failed before?" probe (CR60 games; results/CR60FB_SUMMARY.md)

Accuracy on positive probes (%), seen (24 probes, 11 games) / unseen (15 probes, 7 games):

| config | seen | unseen |
|---|---|---|
| empty | 0.0 | 0.0 |
| full | 50.0 | 40.0 |
| sw512 | 41.7 | 26.7 |
| om512 | 12.5 | 13.3 |
| rs512 | 45.8 | 40.0 |
| ctm512 | 87.5 | 66.7 |
| ctm512_cem4 | 83.3 | 20.0 |
| reflexion512 | 8.3 | 0.0 |
| sw512_cause | 54.2 | 80.0 |
| ctm512_maskcause | 41.7 | 13.3 |

Seen: ctm512 is above every configuration except ctm512_cem4 (McNemar, uncorrected: vs full 10/1, p = 0.012; vs sw512
11/0, p = 0.001; vs sw512_cause 8/0, p = 0.008; vs ctm512_maskcause 12/1, p = 0.003; vs ctm512_cem4 2/1, p = 1.0).
Negative probes ("No" correct, 13 seen / 6 unseen) are mostly missed by every memory (ctm512 0/13 seen). Unseen has
fewer than 20 positive probes and is not interpreted (protocol 09). The answer key is the rule CTM renders, so CTM's
lead measures that the information is carried across attempts, not that it is correct.
