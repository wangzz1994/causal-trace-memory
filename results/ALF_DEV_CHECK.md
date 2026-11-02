# alf_dev140 check (--render-unsearched) — 2026-10-28 10:18 UTC

140 train games (data/alf_dev140.json), greedy, K=3, B=512, ledger trimming v2.

| run | strict SR [95% CI] | SR@1 / @2 / @3 | attempts 2-3 | stalled | stalled share |
|---|---|---|---|---|---|
| alf_dev140_ctm512 | 77.9 [71.4, 85.0] | 64.3 / 72.1 / 77.9 | 88 | 23 | 26% |
| alf_dev140_ctm512_unsearched | 79.3 [72.9, 86.4] | 64.3 / 73.6 / 79.3 | 86 | 23 | 27% |
| alf_dev140_retry_nomem | 72.9 [65.0, 80.0] | 59.3 / 68.6 / 72.9 | 101 | 15 | 15% |

'Not yet searched' line (replayed): shown in 25/140 games, at 1091 of 2352 steps of attempts 2-3.

- McNemar alf_dev140_ctm512_unsearched vs alf_dev140_ctm512: +4 / −2, p = 0.688
- McNemar alf_dev140_ctm512_unsearched vs alf_dev140_retry_nomem: +18 / −9, p = 0.122

Gate (10/30): SR +1.4 pp vs ctm512 (need >= +3, wins > losses: +4/−2); stalled share 27% vs 26% (need clearly lower) -> NOT met
