# CEM v0.4 vs v0.5 — offline (same LLM outputs, post-processing only)

v0.5 = (a1) non-commands → invalid outputs, (a2) changed=false vetoed when the observation names every entity of the action, (b) location/holding tracked from the actions judged changed. See scripts/cem_v05_offline.py.

## gap set (12 rule-win / cem4-loss games of the stopped gap analysis)

| version | failure P / R / F1 | failure+cause F1 | cause acc (matched) | sightings F1 | missed_failure | false_failure | wrong_cause | missed_sighting |
|---|---|---|---|---|---|---|---|---|
| v0.4 | 0.67 / 0.89 / 0.76 | 0.54 | 0.70 | 0.63 | 6 | 23 | 14 | 5 |
| v0.5 | 1.00 / 0.89 / 0.94 | 0.70 | 0.74 | 0.63 | 6 | 0 | 12 | 5 |

## gate set (first 14 of the 27 mt_full30 gate games)

| version | failure P / R / F1 | failure+cause F1 | cause acc (matched) | sightings F1 | missed_failure | false_failure | wrong_cause | missed_sighting |
|---|---|---|---|---|---|---|---|---|
| v0.4 | 0.69 / 0.92 / 0.79 | 0.66 | 0.83 | 0.61 | 2 | 11 | 4 | 10 |
| v0.5 | 1.00 / 0.92 / 0.96 | 0.84 | 0.88 | 0.61 | 2 | 0 | 3 | 10 |

Totals: v0.4 calls 784, v0.4 parse_fail 12, v0.4 invalid 0, v0.4 vetoed 0, v0.5 calls 784, v0.5 parse_fail 12, v0.5 invalid 573, v0.5 vetoed 6
