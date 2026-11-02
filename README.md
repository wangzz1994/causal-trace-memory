# Does Memory Help LLM Agents That Retry?

Code, run commands and result summaries for the paper **"Does Memory Help LLM Agents That Retry? Budgeted Causal
Memory, Causal Recall and Reflective Stalling"** (Jiapei Wang, China Telecom Research Institute;
wangjp5@chinatelecom.cn). The per-episode trajectories of every run are released separately as
**ctm-trajectories.zip** (Zenodo, DOI: _to be added at release_).

## Abstract

LLM agents in resettable settings (simulators, re-run test suites, deterministic web forms) can retry a failed task;
a memory carried across attempts should let them learn from the failure. We test this under a fixed
context budget against a no-memory retry. On a three-attempt version of ALFWorld
(274 games) with Qwen2.5-7B-Instruct, the retry is a strong control: memories that keep raw trajectories are
significantly worse than it — the sliding window by 7.7 percentage points, observation masking and full history by
more — and so is Reflexion (game-clustered permutation tests, up to six decoding runs).
Causal Recall, an offline-replay probe protocol, shows that these memories lose most of the cross-attempt causal
information. A budgeted ledger of sightings, verified absences, failures with causes and attempt outcomes, Causal-Trace
Memory (CTM), keeps nearly all of it and is never significantly worse than the retry, but not significantly better
either; a control shows that its gain comes from the first attempt, and that carrying the ledger into later attempts
adds nothing over a fresh retry. Later attempts are marked by reflective stalling: shown its earlier failure, the agent
reasons about it or repeats a command, and stalled attempts almost never succeed. An exploratory stall guard, conceived
post hoc, raises success by 2.6 points over CTM, mainly on seen games, but is not separable from a
CTM-then-retry control. An LLM extractor
filling the ledger from raw observations matches the rule-based ledger; a weaker GLM-4-9B agent benefits more from Reflexion than from any ledger.

## Contents

```
src/ctm/            agent loop (agent.py), runner (run.py), environments (ALFWorld, TextCraft, ScienceWorld wrapper)
  memory/           full history, sliding window, observation masking, recursive summary, Reflexion,
                    CTM rule ledger (ctm_lite.py, ctm_textcraft.py), CEM extractor (causal/)
  eval/             strict success, Causal Recall probes (causal_recall.py)
scripts/            job runner (run_jobs.sh), analysis and statistics, tests (test_*.py)
data/               task splits (tasks_mt140.json = seen, tasks_ood.json = unseen, tc_tasks_60.json, dev sets),
                    jobs_paper.txt (every run of the paper), alfworld/logic (PDDL domain)
configs/            ALFWorld config, ReAct prompts, few-shot examples (agent and CEM)
paper/figs/         figure scripts
results/            per-run summary.json and the analysis summaries the paper's tables are built from
docs/protocols/     protocols committed before the runs they govern (paper Appendix J) and PROVENANCE.md
tools/textcraft/    TextCraft environment (AgentGym, MIT; recipes not included, see tools/textcraft/NOTICE.md)
docker/run.sh       container launcher (repository mounted at /workspace)
```

## Hardware and environment

- 2 × NVIDIA Tesla V100-PCIE-32GB, fp16, no serving framework (Hugging Face transformers). Each job loads its own
  model: a Qwen2.5-7B job uses about 15.5 GB of GPU memory, a Qwen2.5-3B job about 6.7 GB, so one 7B and one 3B job can
  share a GPU. For GLM-4-9B jobs the runner waits for 22 GB of free GPU memory.
- Ubuntu 22.04, Python 3.11.9, PyTorch 2.4.1 + CUDA 12.1, transformers 4.46.3, ALFWorld 0.4.2 on TextWorld 1.7.0.
  Direct dependencies: `requirements.txt`; the full lock of the container: `requirements-lock.txt`.
- All commands assume the repository is mounted at `/workspace` inside a container (that is the path the job lists and
  scripts use; `CTM_ROOT` overrides it for `src/ctm/paths.py`):

```bash
# any image with Python 3.11 + PyTorch 2.4.1/CUDA 12.1, then: pip install -r requirements.txt
CTM_IMAGE=<your image> bash docker/run.sh
docker exec -w /workspace ctm <command>
```

## Data and models

```bash
# ALFWorld game files (json_2.1.1) and detectors -> data/alfworld (ALFWorld: MIT license)
docker exec -w /workspace -e ALFWORLD_DATA=/workspace/data/alfworld ctm alfworld-download
# TextCraft recipes (see tools/textcraft/NOTICE.md)
git clone --depth 1 https://github.com/WooooDyy/AgentGym.git /tmp/AgentGym
cp -r /tmp/AgentGym/agentenv-textcraft/agentenv_textcraft/recipes tools/textcraft/agentenv_textcraft/
# models -> models/ (Hugging Face)
docker exec -w /workspace ctm python scripts/download_models.py          # add --glm for GLM-4-9B
```

| model | Hugging Face | license |
|---|---|---|
| Qwen2.5-7B-Instruct (main agent, CEM extractor) | `Qwen/Qwen2.5-7B-Instruct` | Apache-2.0 |
| Qwen2.5-3B-Instruct (Section 7.5, 7.8) | `Qwen/Qwen2.5-3B-Instruct` | Qwen Research License |
| GLM-4-9B-chat (Section 7.5) | `THUDM/glm-4-9b-chat-hf` | GLM-4 model license |
| bge-small-en-v1.5 (embedding utility) | `BAAI/bge-small-en-v1.5` | MIT |

Check each model card for the current license terms before use.

## Reproducing the paper

**1. Runs.** `data/jobs_paper.txt` lists every run the paper uses (238 at the time of writing), one per line, with the
exact command (`@OUT` = `results/<name>`). A runner drains the list on one GPU; start one runner per GPU slot with
`--shared` to split a list between slots:

```bash
docker exec -d -w /workspace ctm bash scripts/run_jobs.sh --jobs /workspace/data/jobs_paper.txt --gpu 0 \
    --summary RUNS_GPU0.md --tag rep0 --shared
docker exec -d -w /workspace ctm bash scripts/run_jobs.sh --jobs /workspace/data/jobs_paper.txt --gpu 1 \
    --summary RUNS_GPU1.md --tag rep1 --shared
```

Each finished run writes `results/<name>/episodes/ep_*.json` and `summary.json`; the runner appends its strict SR,
bootstrap CI, SR@k and McNemar tests against reference runs to the summary file. Runs are restart-safe (a run with a
`results/_<name>_DONE` marker is skipped). Instead of re-running, you can unpack **ctm-trajectories.zip** into
`results/`: it contains the `episodes/` of every run, and all analyses below then work without a GPU. The analysis
scripts only use runs whose `episodes/` are present; without the trajectories they skip the others, and the
shipped `results/*.md` files are the versions the paper was written from.

Measured GPU time on shared V100s (sum of the runs' wall-clock): main ALFWorld memories 156 h, CEM 92 h, ablations
31 h, CTM-then-retry 10 h, stall guard 23 h (+ 17 h development), budget sweep 7 h (greedy; seeds add ~30 h), TextCraft
81 h, Qwen2.5-3B 263 h, GLM-4-9B 104 h, Causal Recall replays ~20 h; about 800 GPU-hours in total. A single 7B ALFWorld
run (140 games, 3 attempts) takes 1.5–2.5 h, a CEM run 5–12 h.

**2. Tables and figures (CPU only, after the runs).** Run inside the container from `/workspace`:

| paper | command | output |
|---|---|---|
| Table 2 (success per method, runs, CI, env SR) | `python scripts/seeds_summary.py && python scripts/pooled_test.py` | `results/SEEDS_SUMMARY.md`; `results/PAPER_TABLES.md` § T1 |
| Tables 3–4 (pooled clustered tests vs CTM / vs retry; Holm) | `python scripts/pooled_test.py` | `results/POOLED_SUMMARY.md`; `PAPER_TABLES.md` § T_ctm, T_retry |
| Table 5 (ledger ablations, same three runs) | `python scripts/pooled_test.py` | `PAPER_TABLES.md` § T5 |
| Table 6 (budget sweep) | runs `mt140_{ctm,sw}{256,1024}*` (summary lines in the runner's summary file); `python scripts/seeds_summary.py` | `results/SWEEP_SUMMARY.md`, `SEEDS_SUMMARY.md` |
| Table 7 (Causal Recall, false recall) | runs `cr60_*`, `cr60neg_*` (`scripts/run_cr_probe.py`); `python scripts/cr60_summary.py` | `results/CR60_SUMMARY.md` |
| Table 8 (reflective stalling) | `python scripts/stall_stats.py` | `results/STALL_STATS.md`; `PAPER_TABLES.md` § T8 |
| Table 9 (stall-guard development, McNemar) | `python scripts/b5.py select && python scripts/b5_dev_mcnemar.py` | `results/B5_DEV.md`, `B5_DEV_MCNEMAR.md`; `PAPER_TABLES.md` § T_B5DEV |
| Table 10 (TextCraft) | runs `tc60_*` (summary lines); `python scripts/pooled_test.py` (TextCraft pairs) | runner summary file; `POOLED_SUMMARY.md` |
| Table A1 (strict vs env SR) | `python scripts/pooled_test.py` | `POOLED_SUMMARY.md` § Env-reported vs strict |
| Tables A2–A3 (SR@k; within- vs cross-attempt) | `python scripts/attempt_stats.py` | `results/ATTEMPT_STATS.md` |
| Table A4 (compute) | `python scripts/cost_stats.py` | `results/COST_STATS.md` |
| Table A5 (stall thresholds) | `python scripts/stall_stats.py --sens` | `results/STALL_SENS.md` |
| Appendix B–H (prompts, renders, per-type SR) | `python scripts/make_appendix.py` | `results/APPENDIX_AUTO.md` |
| Section 7.1 desklamp diagnosis | `python scripts/desklamp_diag.py` | `results/DESKLAMP_DIAG.md` |
| Section 7.2 in-episode summarisation baseline | `python scripts/sr1_compare.py` | `results/SR1_SUMMARY.md` |
| Section 9 seen / unseen diagnosis | `python scripts/ood_retry_diag.py` (`DIAG_SPLIT=mt140` for seen) | `results/OOD_RETRY_DIAG.md`, `SEEN_RETRY_DIAG.md` |
| Figures 1–4, 6 | `cd paper/figs && python fig1_budget.py` (and fig2_cr_distance, fig3_ablation, fig4_srk, fig6_stall) | `paper/figs/*.png`, `*.pdf` |
| Figure 5 (method overview) | `cd paper/figs && python fig5_method.py` | `paper/figs/fig5_method.*` |

`scripts/pooled_test.py` also refreshes `ATTEMPT_STATS`, `COST_STATS`, `SR1_SUMMARY`, `B5_DEV_MCNEMAR` and
`PAPER_TABLES.md`. The statistics are described in Section 6.5 of the paper: game-clustered sign-flip permutation test
(10,000 flips, seed 0), GEE (exchangeable) and CMH as sensitivity checks, Holm within the pre-specified families.

**3. Tests (CPU).** `python scripts/test_ctm.py`, `test_mt.py`, `test_textcraft.py` etc. run the memories and the
multi-attempt loop with a scripted fake LLM; they need the ALFWorld / TextCraft data and the Qwen tokenizer.

## Protocols (Appendix J)

The runs of Appendix J were fixed in protocols committed to the original (private) project repository before the runs
started. This repository starts with a fresh history; the protocol texts are in `docs/protocols/` (verbatim, with an
English rendering), and the original commit hashes and UTC commit times cited in the paper are listed in
`docs/protocols/PROVENANCE.md`.

## Citation

See `CITATION.cff`. Paper: J. Wang, "Does Memory Help LLM Agents That Retry? Budgeted Causal Memory, Causal Recall and
Reflective Stalling" (under review). Trajectories: ctm-trajectories.zip, Zenodo DOI _to be added_.

## License

MIT (`LICENSE`). `tools/textcraft/` is third-party code under its own MIT license. ALFWorld data, the TextCraft recipes
and the models are not included and are subject to their own licenses.
