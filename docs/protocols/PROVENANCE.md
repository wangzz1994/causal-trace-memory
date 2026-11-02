# Provenance of the protocols

The protocols below were written in the project's internal notes file (docs/09 of the original, private repository) and
committed there before the runs they govern started. This public repository starts with a fresh history, so the
original commits are not part of it; their hashes and commit times (UTC) are listed here as cited in Appendix J of
the paper. Each file in this directory reproduces the protocol text verbatim from the version of docs/09 at that
commit (Chinese original), followed by an English rendering; lines that were purely internal scheduling or
coordination notes (queue order, server status) are replaced by "[omitted: internal scheduling / coordination
note]"; in 02, the parenthetical "（提交哈希见下一次汇报）" ("commit hash in the next report") was removed from the
B3 line, because the hash is given here (720e9e7). Nothing else was changed.

| file | protocol | original commit | commit time (UTC) | first run governed by it (UTC) |
|---|---|---|---|---|
| 01_seed_set.md | Final seed set of the main comparison (CTM vs. no-memory retry) | `1d3b8ff` | 2026-10-30 00:54:47 | unseen s3: 2026-10-30 01:16 |
| 02_b_group_ctm_then_retry_ablations_negatives.md | CTM-then-retry control, ablation seeds and Causal Recall negative probes (B1–B3) | `b9fdf1e` | 2026-10-30 07:20:47 | 2026-10-30 07:35 (negative-probe code 720e9e7, 07:23) |
| 03_stall_guard.md | Stall-guard experiment (B5): design of the runs, selection rule, test runs | `214f0e9` | 2026-10-30 07:50:42 | 2026-10-31 08:06 (development) |
| 04_stall_guard_selection.md | Stall-guard development results and the selected configuration (written automatically by scripts/b5.py select) | `b96b35a` | 2026-10-31 17:27:21 | test runs from 2026-10-31 18:14 |
| 05_stall_guard_textcraft_3b.md | Stall guard on TextCraft and with the Qwen2.5-3B agent (B6) | `cdd3561` | 2026-11-02 00:49:31 | 2026-11-02 01:08 |
| 06_summarisation_baseline.md | In-episode LLM summarisation baseline (review comment C006) | `47bc807` | 2026-11-02 05:44:54 | queued after commit |

The Holm families of the paper's Section 6.5 were chosen after the main runs and were not committed beforehand.
