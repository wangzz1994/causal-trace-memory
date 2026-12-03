# C034: attempt-1 success and later attempts (auto: scripts/c034_summary.py)

env SR@1 = won in attempt 1; failed@1 = games failed in attempt 1; P(2–3 | 1 failed) = share of those won in attempt 2 or 3 (scripts/attempt_stats.py). Seeds greedy, s1, s2; last row of a block = mean of the runs.

| config | split | run | env SR@1 | env SR@3 | failed@1 | P(won in 2–3 \| 1 failed) |
|---|---|---|---|---|---|---|
| sw512_cause | seen | greedy | 70.0 | 84.3 | 42 | 47.6 |
| sw512_cause | seen | s1 | 67.1 | 80.0 | 46 | 39.1 |
| sw512_cause | seen | s2 | 67.1 | 79.3 | 46 | 37.0 |
| sw512_cause | seen | **mean of 3** | 68.1 | 81.2 | 44.7 | 41.2 |
| sw512_cause | unseen | greedy | 72.4 | 82.8 | 37 | 37.8 |
| sw512_cause | unseen | s1 | 74.6 | 83.6 | 34 | 35.3 |
| sw512_cause | unseen | s2 | 73.1 | 82.1 | 36 | 33.3 |
| sw512_cause | unseen | **mean of 3** | 73.4 | 82.8 | 35.7 | 35.5 |
| ctm512_maskcause | seen | greedy | 56.4 | 76.4 | 61 | 45.9 |
| ctm512_maskcause | seen | s1 | 57.1 | 72.9 | 60 | 36.7 |
| ctm512_maskcause | seen | s2 | 55.0 | 79.3 | 63 | 54.0 |
| ctm512_maskcause | seen | **mean of 3** | 56.2 | 76.2 | 61.3 | 45.5 |
| ctm512_maskcause | unseen | greedy | 55.2 | 73.1 | 60 | 40.0 |
| ctm512_maskcause | unseen | s1 | 59.0 | 76.1 | 55 | 41.8 |
| ctm512_maskcause | unseen | s2 | 61.9 | 78.4 | 51 | 43.1 |
| ctm512_maskcause | unseen | **mean of 3** | 58.7 | 75.9 | 55.3 | 41.7 |
| swcause_then_retry | seen | greedy | 70.0 | 78.6 | 42 | 28.6 |
| swcause_then_retry | seen | s1 | 67.1 | 80.0 | 46 | 39.1 |
| swcause_then_retry | seen | s2 | 67.1 | 77.9 | 46 | 32.6 |
| swcause_then_retry | seen | **mean of 3** | 68.1 | 78.8 | 44.7 | 33.4 |
| swcause_then_retry | unseen | greedy | 72.4 | 82.1 | 37 | 35.1 |
| swcause_then_retry | unseen | s1 | 74.6 | 82.1 | 34 | 29.4 |
| swcause_then_retry | unseen | s2 | 73.1 | 82.8 | 36 | 36.1 |
| swcause_then_retry | unseen | **mean of 3** | 73.4 | 82.3 | 35.7 | 33.6 |
| ctm512 | seen | greedy | 67.1 | 82.1 | 46 | 45.7 |
| ctm512 | seen | s1 | 65.0 | 79.3 | 49 | 40.8 |
| ctm512 | seen | s2 | 65.0 | 80.0 | 49 | 42.9 |
| ctm512 | seen | **mean of 3** | 65.7 | 80.5 | 48.0 | 43.1 |
| ctm512 | unseen | greedy | 64.2 | 81.3 | 48 | 47.9 |
| ctm512 | unseen | s1 | 67.2 | 79.9 | 44 | 38.6 |
| ctm512 | unseen | s2 | 66.4 | 82.8 | 45 | 48.9 |
| ctm512 | unseen | **mean of 3** | 65.9 | 81.3 | 45.7 | 45.1 |
| sw512 | seen | greedy | 52.9 | 72.1 | 66 | 40.9 |
| sw512 | seen | s1 | 55.0 | 70.0 | 63 | 33.3 |
| sw512 | seen | s2 | 54.3 | 70.0 | 64 | 34.4 |
| sw512 | seen | **mean of 3** | 54.0 | 70.7 | 64.3 | 36.2 |
| sw512 | unseen | greedy | 57.5 | 71.6 | 57 | 33.3 |
| sw512 | unseen | s1 | 54.5 | 68.7 | 61 | 31.1 |
| sw512 | unseen | s2 | 64.9 | 72.4 | 47 | 21.3 |
| sw512 | unseen | **mean of 3** | 59.0 | 70.9 | 55.0 | 28.6 |
| retry_nomem | seen | greedy | 52.1 | 72.9 | 67 | 43.3 |
| retry_nomem | seen | s1 | 55.0 | 76.4 | 63 | 47.6 |
| retry_nomem | seen | s2 | 55.7 | 75.7 | 62 | 45.2 |
| retry_nomem | seen | **mean of 3** | 54.3 | 75.0 | 64.0 | 45.4 |
| retry_nomem | unseen | greedy | 56.0 | 79.1 | 59 | 52.5 |
| retry_nomem | unseen | s1 | 53.0 | 79.1 | 63 | 55.6 |
| retry_nomem | unseen | s2 | 61.2 | 79.1 | 52 | 46.2 |
| retry_nomem | unseen | **mean of 3** | 56.7 | 79.1 | 58.0 | 51.4 |
| retry_sw512 | seen | greedy | 52.9 | 72.9 | 66 | 42.4 |
| retry_sw512 | seen | s1 | 55.0 | 76.4 | 63 | 47.6 |
| retry_sw512 | seen | s2 | 54.3 | 75.7 | 64 | 46.9 |
| retry_sw512 | seen | **mean of 3** | 54.0 | 75.0 | 64.3 | 45.6 |
| retry_sw512 | unseen | greedy | 57.5 | 78.4 | 57 | 49.1 |
| retry_sw512 | unseen | s1 | 54.5 | 82.1 | 61 | 60.7 |
| retry_sw512 | unseen | s2 | 64.9 | 79.9 | 47 | 42.6 |
| retry_sw512 | unseen | **mean of 3** | 59.0 | 80.1 | 55.0 | 50.8 |
| ctm_then_retry | seen | greedy | 67.1 | 77.9 | 46 | 32.6 |
| ctm_then_retry | seen | s1 | 65.0 | 81.4 | 49 | 46.9 |
| ctm_then_retry | seen | s2 | 65.0 | 78.6 | 49 | 38.8 |
| ctm_then_retry | seen | **mean of 3** | 65.7 | 79.3 | 48.0 | 39.4 |
| ctm_then_retry | unseen | greedy | 64.2 | 82.1 | 48 | 50.0 |
| ctm_then_retry | unseen | s1 | 67.2 | 82.1 | 44 | 45.5 |
| ctm_then_retry | unseen | s2 | 66.4 | 83.6 | 45 | 51.1 |
| ctm_then_retry | unseen | **mean of 3** | 65.9 | 82.6 | 45.7 | 48.9 |
