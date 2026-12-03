# Within- vs cross-attempt effects (auto: scripts/attempt_stats.py)

env SR@k = won within the first k attempts; P(2-3 | 1 failed) = share of games failed in attempt 1 that are won in attempt 2 or 3. Mean over runs in the last row of each block.

| method | split | run | SR@1 | SR@2 | SR@3 | games failed in attempt 1 | P(won in 2–3 \| 1 failed) |
|---|---|---|---|---|---|---|---|
| No-memory retry | seen | greedy | 52.1 | 64.3 | 72.9 | 67 | 43.3 |
| No-memory retry | seen | s1 | 55.0 | 71.4 | 76.4 | 63 | 47.6 |
| No-memory retry | seen | s2 | 55.7 | 69.3 | 75.7 | 62 | 45.2 |
| No-memory retry | seen | s3 | 56.4 | 70.0 | 75.7 | 61 | 44.3 |
| No-memory retry | seen | s4 | 54.3 | 70.0 | 77.9 | 64 | 51.6 |
| No-memory retry | seen | s5 | 57.9 | 72.9 | 76.4 | 59 | 44.1 |
| No-memory retry | seen | **mean of 6** | 55.2 | 69.6 | 75.8 | | 46.0 |
| No-memory retry | unseen | greedy | 56.0 | 70.9 | 79.1 | 59 | 52.5 |
| No-memory retry | unseen | s1 | 53.0 | 70.1 | 79.1 | 63 | 55.6 |
| No-memory retry | unseen | s2 | 61.2 | 73.1 | 79.1 | 52 | 46.2 |
| No-memory retry | unseen | s3 | 61.9 | 72.4 | 77.6 | 51 | 41.2 |
| No-memory retry | unseen | s4 | 61.2 | 73.1 | 77.6 | 52 | 42.3 |
| No-memory retry | unseen | s5 | 58.2 | 73.1 | 79.9 | 56 | 51.8 |
| No-memory retry | unseen | **mean of 6** | 58.6 | 72.1 | 78.7 | | 48.3 |
| Sliding window | seen | greedy | 52.9 | 68.6 | 72.1 | 66 | 40.9 |
| Sliding window | seen | s1 | 55.0 | 65.0 | 70.0 | 63 | 33.3 |
| Sliding window | seen | s2 | 54.3 | 65.7 | 70.0 | 64 | 34.4 |
| Sliding window | seen | s3 | 58.6 | 65.7 | 67.9 | 58 | 22.4 |
| Sliding window | seen | s4 | 50.0 | 58.6 | 64.3 | 70 | 28.6 |
| Sliding window | seen | s5 | 55.7 | 66.4 | 69.3 | 62 | 30.6 |
| Sliding window | seen | **mean of 6** | 54.4 | 65.0 | 68.9 | | 31.7 |
| Sliding window | unseen | greedy | 57.5 | 67.2 | 71.6 | 57 | 33.3 |
| Sliding window | unseen | s1 | 54.5 | 61.2 | 68.7 | 61 | 31.1 |
| Sliding window | unseen | s2 | 64.9 | 70.1 | 72.4 | 47 | 21.3 |
| Sliding window | unseen | s3 | 61.9 | 64.9 | 72.4 | 51 | 27.5 |
| Sliding window | unseen | s4 | 59.7 | 62.7 | 70.1 | 54 | 25.9 |
| Sliding window | unseen | s5 | 56.7 | 64.2 | 67.2 | 58 | 24.1 |
| Sliding window | unseen | **mean of 6** | 59.2 | 65.0 | 70.4 | | 27.2 |
| Reflexion | seen | greedy | 52.9 | 63.6 | 67.9 | 66 | 31.8 |
| Reflexion | seen | s1 | 54.3 | 67.9 | 75.0 | 64 | 45.3 |
| Reflexion | seen | s2 | 55.0 | 68.6 | 76.4 | 63 | 47.6 |
| Reflexion | seen | s3 | 57.9 | 71.4 | 78.6 | 59 | 49.2 |
| Reflexion | seen | s4 | 49.3 | 69.3 | 75.0 | 71 | 50.7 |
| Reflexion | seen | **mean of 5** | 53.9 | 68.1 | 74.6 | | 44.9 |
| Reflexion | unseen | greedy | 56.7 | 66.4 | 71.6 | 58 | 34.5 |
| Reflexion | unseen | s1 | 53.0 | 67.2 | 73.9 | 63 | 44.4 |
| Reflexion | unseen | s2 | 63.4 | 69.4 | 74.6 | 49 | 30.6 |
| Reflexion | unseen | s3 | 62.7 | 71.6 | 76.1 | 50 | 36.0 |
| Reflexion | unseen | s4 | 60.4 | 67.9 | 71.6 | 53 | 28.3 |
| Reflexion | unseen | **mean of 5** | 59.3 | 68.5 | 73.6 | | 34.8 |
| CTM (rule ledger) | seen | greedy | 67.1 | 76.4 | 82.1 | 46 | 45.7 |
| CTM (rule ledger) | seen | s1 | 65.0 | 71.4 | 79.3 | 49 | 40.8 |
| CTM (rule ledger) | seen | s2 | 65.0 | 74.3 | 80.0 | 49 | 42.9 |
| CTM (rule ledger) | seen | s3 | 65.0 | 75.7 | 81.4 | 49 | 46.9 |
| CTM (rule ledger) | seen | s4 | 59.3 | 72.1 | 77.9 | 57 | 45.6 |
| CTM (rule ledger) | seen | s5 | 64.3 | 70.0 | 75.0 | 50 | 30.0 |
| CTM (rule ledger) | seen | **mean of 6** | 64.3 | 73.3 | 79.3 | | 42.0 |
| CTM (rule ledger) | unseen | greedy | 64.2 | 73.9 | 81.3 | 48 | 47.9 |
| CTM (rule ledger) | unseen | s1 | 67.2 | 75.4 | 79.9 | 44 | 38.6 |
| CTM (rule ledger) | unseen | s2 | 66.4 | 78.4 | 82.8 | 45 | 48.9 |
| CTM (rule ledger) | unseen | s3 | 59.7 | 74.6 | 79.1 | 54 | 48.1 |
| CTM (rule ledger) | unseen | s4 | 64.9 | 75.4 | 79.9 | 47 | 42.6 |
| CTM (rule ledger) | unseen | s5 | 64.9 | 79.9 | 83.6 | 47 | 53.2 |
| CTM (rule ledger) | unseen | **mean of 6** | 64.6 | 76.2 | 81.1 | | 46.6 |
| CTM attempt 1, then retry | seen | greedy | 67.1 | 75.7 | 77.9 | 46 | 32.6 |
| CTM attempt 1, then retry | seen | s1 | 65.0 | 77.9 | 81.4 | 49 | 46.9 |
| CTM attempt 1, then retry | seen | s2 | 65.0 | 74.3 | 78.6 | 49 | 38.8 |
| CTM attempt 1, then retry | seen | s3 | 65.0 | 75.0 | 82.1 | 49 | 49.0 |
| CTM attempt 1, then retry | seen | s4 | 59.3 | 75.0 | 80.7 | 57 | 52.6 |
| CTM attempt 1, then retry | seen | s5 | 64.3 | 77.9 | 81.4 | 50 | 48.0 |
| CTM attempt 1, then retry | seen | **mean of 6** | 64.3 | 76.0 | 80.4 | | 44.7 |
| CTM attempt 1, then retry | unseen | greedy | 64.2 | 79.9 | 82.1 | 48 | 50.0 |
| CTM attempt 1, then retry | unseen | s1 | 67.2 | 74.6 | 82.1 | 44 | 45.5 |
| CTM attempt 1, then retry | unseen | s2 | 66.4 | 77.6 | 83.6 | 45 | 51.1 |
| CTM attempt 1, then retry | unseen | s3 | 59.7 | 73.1 | 78.4 | 54 | 46.3 |
| CTM attempt 1, then retry | unseen | s4 | 64.9 | 73.1 | 76.9 | 47 | 34.0 |
| CTM attempt 1, then retry | unseen | s5 | 64.9 | 77.6 | 82.1 | 47 | 48.9 |
| CTM attempt 1, then retry | unseen | **mean of 6** | 64.6 | 76.0 | 80.8 | | 46.0 |
| CTM, causes masked | seen | greedy | 56.4 | 65.0 | 76.4 | 61 | 45.9 |
| CTM, causes masked | seen | s1 | 57.1 | 67.9 | 72.9 | 60 | 36.7 |
| CTM, causes masked | seen | s2 | 55.0 | 68.6 | 79.3 | 63 | 54.0 |
| CTM, causes masked | seen | **mean of 3** | 56.2 | 67.1 | 76.2 | | 45.5 |
| CTM, causes masked | unseen | greedy | 55.2 | 65.7 | 73.1 | 60 | 40.0 |
| CTM, causes masked | unseen | s1 | 59.0 | 69.4 | 76.1 | 55 | 41.8 |
| CTM, causes masked | unseen | s2 | 61.9 | 72.4 | 78.4 | 51 | 43.1 |
| CTM, causes masked | unseen | **mean of 3** | 58.7 | 69.2 | 75.9 | | 41.7 |
| Sliding window + inlined causes | seen | greedy | 70.0 | 78.6 | 84.3 | 42 | 47.6 |
| Sliding window + inlined causes | seen | s1 | 67.1 | 76.4 | 80.0 | 46 | 39.1 |
| Sliding window + inlined causes | seen | s2 | 67.1 | 75.7 | 79.3 | 46 | 37.0 |
| Sliding window + inlined causes | seen | **mean of 3** | 68.1 | 76.9 | 81.2 | | 41.2 |
| Sliding window + inlined causes | unseen | greedy | 72.4 | 80.6 | 82.8 | 37 | 37.8 |
| Sliding window + inlined causes | unseen | s1 | 74.6 | 79.1 | 83.6 | 34 | 35.3 |
| Sliding window + inlined causes | unseen | s2 | 73.1 | 79.1 | 82.1 | 36 | 33.3 |
| Sliding window + inlined causes | unseen | **mean of 3** | 73.4 | 79.6 | 82.8 | | 35.5 |
| Window + causes attempt 1, then retry | seen | greedy | 70.0 | 74.3 | 78.6 | 42 | 28.6 |
| Window + causes attempt 1, then retry | seen | s1 | 67.1 | 77.1 | 80.0 | 46 | 39.1 |
| Window + causes attempt 1, then retry | seen | s2 | 67.1 | 74.3 | 77.9 | 46 | 32.6 |
| Window + causes attempt 1, then retry | seen | **mean of 3** | 68.1 | 75.2 | 78.8 | | 33.4 |
| Window + causes attempt 1, then retry | unseen | greedy | 72.4 | 77.6 | 82.1 | 37 | 35.1 |
| Window + causes attempt 1, then retry | unseen | s1 | 74.6 | 79.1 | 82.1 | 34 | 29.4 |
| Window + causes attempt 1, then retry | unseen | s2 | 73.1 | 79.1 | 82.8 | 36 | 36.1 |
| Window + causes attempt 1, then retry | unseen | **mean of 3** | 73.4 | 78.6 | 82.3 | | 33.6 |
