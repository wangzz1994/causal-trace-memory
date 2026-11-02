# Sweep Summary

One section per finished segment (strict SR = env win + completing action). McNemar is exact, paired by game; CI is a 1000-resample bootstrap.

## mt140_ctm256 — DONE — 2026-10-22 18:36 UTC
- games: 140; strict SR 77.1% [95% CI 70.0, 84.3]; elapsed 1.56 h
- env SR@k: @1 65.7%, @2 74.3%, @3 81.4%
- McNemar vs full (mt140_full): +38 / -8, p = 0.000

## mt140_sw256 — DONE — 2026-10-22 20:17 UTC
- games: 140; strict SR 75.0% [95% CI 67.9, 81.4]; elapsed 1.67 h
- env SR@k: @1 55.0%, @2 74.3%, @3 79.3%
- McNemar vs full (mt140_full): +32 / -5, p = 0.000
- McNemar vs mt140_ctm256 (mt140_ctm256): +8 / -11, p = 0.648

## mt140_ctm1024 — DONE — 2026-10-22 22:13 UTC
- games: 140; strict SR 71.4% [95% CI 64.3, 78.6]; elapsed 1.92 h
- env SR@k: @1 67.9%, @2 71.4%, @3 74.3%
- McNemar vs full (mt140_full): +28 / -6, p = 0.000

## mt140_sw1024 — DONE — 2026-10-23 00:34 UTC
- games: 140; strict SR 63.6% [95% CI 55.7, 71.4]; elapsed 2.34 h
- env SR@k: @1 52.1%, @2 57.1%, @3 65.7%
- McNemar vs full (mt140_full): +12 / -1, p = 0.003
- McNemar vs mt140_ctm1024 (mt140_ctm1024): +9 / -20, p = 0.061

## GPU 0 sweep finished — 2026-10-23 00:34 UTC
