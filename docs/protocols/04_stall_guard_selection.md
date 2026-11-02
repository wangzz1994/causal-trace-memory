# Stall-guard development results and the selected configuration (written automatically by scripts/b5.py select)

Original commit: `b96b35a` (2026-10-31 17:27:21 UTC). See PROVENANCE.md.

## English rendering

See the table below (original, in English). Selected by the committed rule: G2, T_think = 6, T_rep = 4.

## Original text (verbatim, Chinese)

- **B5 dev 结果与选定配置（自动写入，scripts/b5.py select，2026-10-31 17:22 UTC）**
  | run | strict SR | guard fired / later attempts | success of fired attempts (%) |
  |---|---|---|---|
  | alf_dev140_guard_G1_t10r6 | 76.4 (140 games) | 34/91 | 2.9 |
  | alf_dev140_guard_G1_t6r4 | 76.4 (140 games) | 39/93 | 5.1 |
  | alf_dev140_guard_G2_t10r6 | 77.1 (140 games) | 33/91 | 6.1 |
  | alf_dev140_guard_G2_t6r4 | 80.0 (140 games) | 40/92 | 17.5 |
  | alf_dev140_ctm512_v1 | 76.4 | — | — |
  | alf_dev140_retry_nomem | 72.9 | — | — |
  | alf_dev140_ctm512 | 77.9 | — | — |
  Selected (pre-committed rule): **G2, T_think = 6, T_rep = 4** (dev strict SR 80.0); ties go to G1, then to the larger thresholds.
