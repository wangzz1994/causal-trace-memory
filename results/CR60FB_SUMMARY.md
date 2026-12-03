# Causal Recall probe "failed before?" (C023, docs/protocols/09)

Source: mt140_full / mt_ood_full, CR60 game selection (10 per task type, select seed 0). Positive probe: the command failed in an earlier attempt (rule cause known); negative: issued earlier, never failed. p (McNemar) = exact two-sided, ctm512 vs the row, positive probes, uncorrected.

## mt140 (24 positive, 13 negative probes, 11 games with a positive probe)

| config | acc positive (%) | − empty (pp) | acc negative (%) | 'Not mentioned' on positive (%) | 'No' on positive (%) | ctm512 better / worse | p (McNemar) |
|---|---|---|---|---|---|---|---|
| empty | 0.0 | +0.0 | 0.0 | 100.0 | 0.0 | 21 / 0 | 0.0000 |
| full | 50.0 | +50.0 | 46.2 | 0.0 | 25.0 | 10 / 1 | 0.0117 |
| sw512 | 41.7 | +41.7 | 7.7 | 37.5 | 16.7 | 11 / 0 | 0.0010 |
| om512 | 12.5 | +12.5 | 30.8 | 37.5 | 50.0 | 18 / 0 | 0.0000 |
| rs512 | 45.8 | +45.8 | 0.0 | 20.8 | 20.8 | 10 / 0 | 0.0020 |
| ctm512 | 87.5 | +87.5 | 0.0 | 8.3 | 0.0 | - | - |
| ctm512_cem4 | 83.3 | +83.3 | 7.7 | 4.2 | 4.2 | 2 / 1 | 1.0000 |
| reflexion512 | 8.3 | +8.3 | 0.0 | 83.3 | 0.0 | 19 / 0 | 0.0000 |
| sw512_cause | 54.2 | +54.2 | 7.7 | 33.3 | 12.5 | 8 / 0 | 0.0078 |
| ctm512_maskcause | 41.7 | +41.7 | 0.0 | 16.7 | 25.0 | 12 / 1 | 0.0034 |

## mt_ood (15 positive, 6 negative probes, 7 games with a positive probe)

| config | acc positive (%) | − empty (pp) | acc negative (%) | 'Not mentioned' on positive (%) | 'No' on positive (%) | ctm512 better / worse | p (McNemar) |
|---|---|---|---|---|---|---|---|
| empty | 0.0 | +0.0 | 0.0 | 100.0 | 0.0 | 10 / 0 | 0.0020 |
| full | 40.0 | +40.0 | 50.0 | 13.3 | 6.7 | 6 / 2 | 0.2891 |
| sw512 | 26.7 | +26.7 | 33.3 | 20.0 | 33.3 | 6 / 0 | 0.0312 |
| om512 | 13.3 | +13.3 | 16.7 | 13.3 | 53.3 | 8 / 0 | 0.0078 |
| rs512 | 40.0 | +40.0 | 50.0 | 20.0 | 13.3 | 5 / 1 | 0.2188 |
| ctm512 | 66.7 | +66.7 | 33.3 | 20.0 | 13.3 | - | - |
| ctm512_cem4 | 20.0 | +20.0 | 16.7 | 20.0 | 40.0 | 7 / 0 | 0.0156 |
| reflexion512 | 0.0 | +0.0 | 0.0 | 73.3 | 6.7 | 10 / 0 | 0.0020 |
| sw512_cause | 80.0 | +80.0 | 33.3 | 6.7 | 6.7 | 2 / 4 | 0.6875 |
| ctm512_maskcause | 13.3 | +13.3 | 33.3 | 13.3 | 40.0 | 8 / 0 | 0.0078 |

Fewer than 20 positive probes: not interpreted (protocol 09).

