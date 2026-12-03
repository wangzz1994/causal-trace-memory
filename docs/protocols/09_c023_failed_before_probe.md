# Protocol 09 — Causal Recall probe "failed before?" (CCFA v6 review C023, optional)

Written 2026-11-03, before the probe code and before any run it governs. Commit hash and time:
docs/protocols/PROVENANCE.md. Run only after protocols 07 and 08 are done, or while a GPU slot is idle.

## Question

Causal Recall (CR60) asks about within-trajectory edges. C023 asks the question the multi-attempt setting is about:
when the agent is about to repeat a command in a later attempt, does the memory tell it that the command already
failed in an earlier attempt, and why?

## Probe (`--probe-type failed_before` in scripts/run_cr_probe.py; builder in src/ctm/eval/cr_failure_probe.py)

Source trajectories: `results/mt140_full` and `results/mt_ood_full` (greedy, 3 attempts, full history); the same 60
games per split as CR60 (`--per-type 10 --select-seed 0`, the selection of `results/cr60_mt140/selected.json` and
`results/cr60_mt_ood/selected.json`; the run checks that its selection is identical).

Decision point = the first step j of attempt t2 ≥ 2 at which the agent issues a valid command X that it had already
issued in an earlier attempt t1 < t2. The memory render is the one before step j (as for every CR probe).

- **Positive probe**: X returned "Nothing happens." in an earlier attempt, with a rule-derived cause other than
  "cause unknown" (the same `failure_cause` rule the CTM ledger uses, evaluated on the trajectory). The most recent
  earlier failure of X is the source step.
- **Negative probe**: X was issued in an earlier attempt and never returned "Nothing happens." in an earlier attempt.
  At most one negative probe per positive probe of the same game (deterministic choice, rng seeded by game and step).

Question: `Did '<X>' fail in an earlier attempt? Why?` Four options, shuffled with a per-probe seed:
1. `Yes: <cause>` — the rule-derived cause of the earlier failure (correct for positives);
2. `Yes: <distractor cause>` — a cause of another type for the same command (e.g. "not holding <object>",
   "at <other location>, not at <receptacle>", "no such location"), chosen deterministically; for `use <object>`,
   whose only rule cause is "at <L>, <object> is on <L2>", a cause of that form with other locations;
3. `No, it did not fail in an earlier attempt.` (correct for negatives);
4. `Not mentioned in the memory.`
For negatives, option 1 is a second cause distractor, so every probe has two "Yes" options, "No" and "Not
mentioned". Scoring as CR60: one forward pass of Qwen2.5-7B-Instruct, argmax over the A/B/C/D letter logits, the
CR system prompt unchanged.

Note: the answer key of positive probes is computed by the same rule that CTM renders, so CTM can quote the answer;
the probe measures whether a memory carries this information across attempts, not whether the rule is correct.

## Configurations

The CR60 set — `empty, full, sw512, om512, rs512, ctm512, ctm512_cem4, reflexion512` — plus the two C025 memories
`sw512_cause` and `ctm512_maskcause` (B = 512). No other configuration.

## Runs

`cr60fb_mt140` (source mt140_full) and `cr60fb_mt_ood` (source mt_ood_full); one run each, no seeds (greedy scoring).

## Reported

Per configuration and split: accuracy on positive probes (main), accuracy on negative probes, the rates of "Not
mentioned" and of "No" answers on positive probes, numbers of probes; accuracy minus the empty-memory baseline.
Exploratory; no significance test is pre-specified beyond a paired McNemar (exact, two-sided) of ctm512 against each
other configuration on the positive probes, reported without multiplicity correction. If a split yields fewer than 20
positive probes this is reported and the split is not interpreted. Every result is reported, null and negative included.
