# Reflective stalling, attempts 2-3 (auto: scripts/stall_stats.py)

Stalled attempt: >= 20 'think' steps or one command repeated >= 10 times. Pooled over the greedy run and every finished T = 0.7 seed.

| method | split | runs | attempts 2-3 | stalled (%) | success when stalled | success otherwise |
|---|---|---|---|---|---|---|
| Full history | seen | greedy, s1, s2, s3, s4 | 615 | 447 (72.7) | 0.0 | 19.6 |
| Full history | unseen | greedy, s1, s2, s3, s4 | 541 | 432 (79.9) | 0.0 | 12.8 |
| Sliding window | seen | greedy, s1, s2, s3, s4, s5 | 677 | 260 (38.4) | 2.3 | 27.8 |
| Sliding window | unseen | greedy, s1, s2, s3, s4, s5 | 609 | 253 (41.5) | 3.6 | 22.8 |
| Observation masking | seen | greedy, s1, s2, s3, s4 | 575 | 205 (35.7) | 0.5 | 23.2 |
| Observation masking | unseen | greedy, s1, s2, s3 | 413 | 167 (40.4) | 2.4 | 13.8 |
| Reflexion | seen | greedy, s1, s2, s3, s4 | 546 | 69 (12.6) | 1.4 | 30.2 |
| Reflexion | unseen | greedy, s1, s2, s3, s4 | 484 | 70 (14.5) | 0.0 | 23.2 |
| No-memory retry | seen | greedy, s1, s2, s3, s4, s5 | 631 | 92 (14.6) | 0.0 | 32.1 |
| No-memory retry | unseen | greedy, s1, s2, s3, s4, s5 | 557 | 91 (16.3) | 0.0 | 34.8 |
| Budget-matched retry | seen | greedy, s1, s2, s3, s4, s5 | 642 | 91 (14.2) | 0.0 | 32.8 |
| Budget-matched retry | unseen | greedy, s1, s2, s3, s4, s5 | 549 | 87 (15.8) | 0.0 | 35.1 |
| CTM (rule ledger) | seen | greedy, s1, s2, s3, s4, s5 | 524 | 211 (40.3) | 4.3 | 37.4 |
| CTM (rule ledger) | unseen | greedy, s1, s2, s3, s4, s5 | 476 | 164 (34.5) | 5.5 | 39.7 |
| CTM-CEM v0.5 | seen | greedy, s1, s2 | 286 | 90 (31.5) | 3.3 | 38.8 |
| CTM-CEM v0.5 | unseen | greedy, s1, s2 | 275 | 101 (36.7) | 5.9 | 36.2 |
| CTM attempt 1, then retry | seen | greedy, s1, s2, s3, s4, s5 | 502 | 65 (12.9) | 0.0 | 30.9 |
| CTM attempt 1, then retry | unseen | greedy, s1, s2, s3, s4, s5 | 478 | 59 (12.3) | 0.0 | 31.3 |
| CTM + stall guard | seen | greedy, s1, s2, s3, s4, s5 | 496 | 16 (3.2) | 0.0 | 34.4 |
| CTM + stall guard | unseen | greedy, s1, s2, s3, s4, s5 | 473 | 15 (3.2) | 0.0 | 31.7 |
| CTM, causes masked | seen | greedy, s1, s2 | 322 | 130 (40.4) | 4.6 | 40.6 |
| CTM, causes masked | unseen | greedy, s1, s2 | 290 | 91 (31.4) | 2.2 | 33.7 |
| Sliding window + inlined causes | seen | greedy, s1, s2 | 231 | 67 (29.0) | 1.5 | 32.9 |
| Sliding window + inlined causes | unseen | greedy, s1, s2 | 189 | 60 (31.7) | 3.3 | 27.9 |
| Window + causes attempt 1, then retry | seen | greedy, s1, s2 | 238 | 32 (13.4) | 0.0 | 21.8 |
| Window + causes attempt 1, then retry | unseen | greedy, s1, s2 | 193 | 23 (11.9) | 0.0 | 21.2 |
