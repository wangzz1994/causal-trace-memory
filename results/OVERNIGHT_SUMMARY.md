# Overnight results

One section per finished segment (strict SR = env win + completing action). McNemar is exact, paired by game; CI is a 1000-resample bootstrap.

## mt140_full — DONE — 2026-10-21 22:29 UTC
- games: 140; strict SR 55.7% [95% CI 47.1, 63.6]; elapsed 2.60 h
- env SR@k: @1 52.1%, @2 55.7%, @3 57.9%
- McNemar vs sw512 (mt140_sw512): +3 / -22, p = 0.000

## mt140_sw512 — DONE — 2026-10-21 22:29 UTC
- games: 140; strict SR 69.3% [95% CI 62.1, 76.4]; elapsed 1.95 h
- env SR@k: @1 52.9%, @2 68.6%, @3 72.1%
- McNemar vs full (mt140_full): +22 / -3, p = 0.000

## mt140_ctm512_cem — DONE — 2026-10-21 22:29 UTC
- games: 140; strict SR 70.0% [95% CI 62.1, 77.1]; elapsed 3.91 h
- env SR@k: @1 56.4%, @2 65.7%, @3 72.1%
- McNemar vs full (mt140_full): +26 / -6, p = 0.001
- McNemar vs sw512 (mt140_sw512): +15 / -14, p = 1.000

## mt140_ctm512 — DONE — 2026-10-21 22:29 UTC
- games: 140; strict SR 79.3% [95% CI 72.9, 85.7]; elapsed 1.64 h
- env SR@k: @1 67.1%, @2 76.4%, @3 82.1%
- McNemar vs full (mt140_full): +36 / -3, p = 0.000
- McNemar vs sw512 (mt140_sw512): +18 / -4, p = 0.004

## mt140_full_ledger — DONE — 2026-10-21 22:29 UTC
- games: 140; strict SR 72.1% [95% CI 65.0, 79.3]; elapsed 2.01 h
- env SR@k: @1 71.4%, @2 72.9%, @3 74.3%
- McNemar vs full (mt140_full): +29 / -6, p = 0.000
- McNemar vs sw512 (mt140_sw512): +15 / -11, p = 0.557

## mt140_om512 — DONE — 2026-10-21 22:29 UTC
- games: 140; strict SR 64.3% [95% CI 56.4, 71.4]; elapsed 2.44 h
- env SR@k: @1 52.9%, @2 60.0%, @3 66.4%
- McNemar vs full (mt140_full): +17 / -5, p = 0.017
- McNemar vs sw512 (mt140_sw512): +10 / -17, p = 0.248

## mt140_rs512 — DONE — 2026-10-21 22:29 UTC
- games: 140; strict SR 60.7% [95% CI 52.9, 67.9]; elapsed 4.13 h
- env SR@k: @1 50.7%, @2 58.6%, @3 62.9%
- McNemar vs full (mt140_full): +13 / -6, p = 0.167
- McNemar vs sw512 (mt140_sw512): +2 / -14, p = 0.004

## cem_eval_v03 — DONE — 2026-10-21 23:03 UTC
- cem_eval_mt30_v02 (v0.2, 27 games, grounded): sightings F1 0.62 (P 0.64 R 0.60), searched_empty F1 0.42 (P 0.89 R 0.28), fail_action F1 0.70 (P 0.73 R 0.67), fail_cause F1 0.26 (P 0.27 R 0.24); cause acc 0.36363636363636365; 10.0 calls / 47s per game; parse_fail 0, skipped 0
- cem_eval_mt30_v03 (v0.3, 27 games, grounded): sightings F1 0.43 (P 0.64 R 0.32), searched_empty F1 0.73 (P 0.88 R 0.62), fail_action F1 0.72 (P 0.68 R 0.78), fail_cause F1 0.65 (P 0.61 R 0.69); cause acc 0.8947368421052632; 10.0 calls / 71s per game; parse_fail 2, skipped 0

## mt_ood_full — DONE — 2026-10-22 01:16 UTC
- games: 134; strict SR 57.5% [95% CI 49.3, 65.7]; elapsed 2.22 h
- env SR@k: @1 56.0%, @2 59.7%, @3 59.7%

## mt_ood_sw512 — DONE — 2026-10-22 03:03 UTC
- games: 134; strict SR 69.4% [95% CI 61.2, 76.9]; elapsed 1.77 h
- env SR@k: @1 57.5%, @2 67.2%, @3 71.6%
- McNemar vs full (mt_ood_full): +20 / -4, p = 0.002

## mt_ood_ctm512 — DONE — 2026-10-22 04:38 UTC
- games: 134; strict SR 76.9% [95% CI 69.4, 84.3]; elapsed 1.58 h
- env SR@k: @1 64.2%, @2 73.9%, @3 81.3%
- McNemar vs full (mt_ood_full): +32 / -6, p = 0.000
- McNemar vs sw512 (mt_ood_sw512): +17 / -7, p = 0.064

## mt_ood_ctm512_cem — DONE — 2026-10-22 08:05 UTC
- games: 134; strict SR 72.4% [95% CI 64.2, 79.9]; elapsed 3.44 h
- env SR@k: @1 59.0%, @2 65.7%, @3 74.6%
- McNemar vs full (mt_ood_full): +25 / -5, p = 0.000
- McNemar vs sw512 (mt_ood_sw512): +14 / -10, p = 0.541

## night_queue — ALL SEGMENTS ATTEMPTED (see markers _*_DONE / _*_FAILED) — 2026-10-22 08:05 UTC
- no summary.json (0 episodes written)
