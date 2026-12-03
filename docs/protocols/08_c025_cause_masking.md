# Protocol 08 — Cause-masking ablation (CCFA v6 review C025)

Written 2026-11-03, before any run it governs. Commit hash and time: docs/protocols/PROVENANCE.md.

## Question

How much of CTM's effect comes from the rule-derived failure cause it renders (e.g. "at the starting position, not
at countertop 1"), and does a plain sliding window gain from the same cause text?

## Configurations

- **`ctm512_maskcause`** — `--memory ctm --mask-cause` (B = 512): every failure cause in the ledger is rendered as
  "cause unknown". Nothing else changes: the same failure lines, counts, follow-up commands, sightings, searched
  locations, outcomes, trimming (ledger fit v1) and recent steps. Implementation: `_Ledger.update` stores
  "cause unknown" instead of `failure_cause(...)` when `mask_cause` is set (src/ctm/memory/ctm_lite.py).
- **`sw512_cause`** — `--memory sliding --inline-cause` (B = 512): the sliding window, with each valid command whose
  observation is "Nothing happens." rendered as "Nothing happens. (<cause>)", the cause being the one the CTM ledger
  computes for that step ("cause unknown" when no rule applies). The ledger itself is not shown. Invalid non-commands
  keep the plain observation (the CTM ledger only counts them). The budget is enforced on the rendered text, cause
  included. Implementation: src/ctm/memory/sliding_cause.py (`SlidingWindowCause`).
- Both: `--trials 3 --max-steps-per-trial 30`, seen split (tasks_mt140.json); greedy, and `--temperature 0.7 --seed N`
  for s1, s2 — the same settings and seeds as `mt140_ctm512{,_t07_s1,_t07_s2}` and `mt140_sw512{,_t07_s1,_t07_s2}`.
- Unit checks before the runs (`scripts/test_v6_c020_c025.py`, CPU, replay of logged runs):
  flag off reproduces the logged CTM renders exactly; with `--mask-cause`, every cause is "cause unknown", the failure
  lines and counts are unchanged and every render is ≤ 512 tokens; with `--inline-cause`, the inlined cause equals the
  CTM ledger's cause at every valid failure, windows without a failure equal the plain sliding window, and every render
  is ≤ 512 tokens.

## Runs (6)

`mt140_ctm512_maskcause`, `mt140_ctm512_maskcause_t07_s1`, `mt140_ctm512_maskcause_t07_s2`,
`mt140_sw512_cause`, `mt140_sw512_cause_t07_s1`, `mt140_sw512_cause_t07_s2`.
Run after the first six C020 runs and before C020 s3–s5. Seen only; no unseen runs and no further seeds.

## Comparisons (added to `ABL_PAIRS`, split ID only, seeds greedy/s1/s2 both sides have)

| A | B | question |
|---|---|---|
| ctm512_maskcause | ctm512 | does the cause text contribute to CTM? |
| sw512_cause | sw512 | does the cause text alone help a sliding window? |
| ctm512 | sw512_cause | does CTM beat a window that has the same causes? |
| ctm512_maskcause | sw512 | does CTM without causes still beat the window? |

Test and effect size as protocol 07 (game-clustered sign-flip permutation, bootstrap CI);
the ablation rows are exploratory (no Holm family), as the other ledger ablations of the paper.

## Decision rule

- Cause contributes to CTM: `ctm512_maskcause vs ctm512` with Δ < 0 and p < 0.05. Otherwise report Δ, CI, p and that
  masking the cause had no detected effect at this power (3 seeds × 140 games).
- Cause alone helps a window: `sw512_cause vs sw512` with Δ > 0 and p < 0.05; otherwise reported as no detected effect.
- `ctm512 vs sw512_cause` and `ctm512_maskcause vs sw512` are reported with Δ, CI, p and read together with the two
  rows above; no other interpretation is fixed in advance.
- Every result is reported, including null and negative ones.
