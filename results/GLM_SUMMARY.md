# mt140_glm — 2026-10-26 00:33 UTC

- glmgate glm_smoke: 149 steps, valid commands in attempt 1 98% (need >= 70%; all attempts 97%), puts 45 (translated to move 45, need >= 1; succeeded 0), multi-line outputs 0, empty outputs 0 -> PASS

| run | strict SR | 95% CI | SR@1/2/3 | vs mt140_glm_full (+/−, p) | vs mt140_glm_sw512 (+/−, p) | vs mt140_glm_ctm512 (+/−, p) |
|---|---|---|---|---|---|---|
| mt140_glm_ctm512 | 16.4 | [10.7, 22.9] | 11.4/15.7/19.3 | +20/−11, 0.150 | +19/−12, 0.281 | - |
| mt140_glm_ctm512_cem4 | 17.1 | [11.4, 23.6] | 12.9/15.7/18.6 | +17/−7, 0.064 | +14/−6, 0.115 | +18/−17, 1.000 |
| mt140_glm_full | 10.0 | [5.7, 15.0] | 10.7/10.7/10.7 | - | +3/−5, 0.727 | +11/−20, 0.150 |
| mt140_glm_reflexion512 | 27.9 | [20.7, 35.0] | 9.3/19.3/29.3 | +28/−3, 0.000 | +25/−2, 0.000 | +30/−14, 0.023 |
| mt140_glm_sw512 | 11.4 | [6.4, 16.4] | 9.3/11.4/12.1 | +5/−3, 0.727 | - | +12/−19, 0.281 |
