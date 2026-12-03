# Budgeted Causal-Trace Memory for LLM Agents with Retries: Causal Recall and Reflective Stalling

This package contains code, job lists and results for the experiments reported by Jiapei Wang
(China Telecom Co., Ltd., Shanghai Research Institute). The companion archive, **ctm-trajectories.zip**, contains the
per-episode trajectories and Causal Recall probe records. Both archives accompany the [v1.0.0 release](https://github.com/wangzz1994/causal-trace-memory/releases/tag/v1.0.0).

## Abstract

LLM agents in resettable settings (simulators, re-run test suites, web forms) can retry a failed task and carry observations forward in memory. We compare such memories, most rendered in at most 512 tokens, with a retry that enters each attempt with an empty memory. On three-attempt ALFWorld (274 games) with Qwen2.5-7B-Instruct, memories that keep raw trajectories are significantly worse than the retry: the sliding window by 7.7 percentage points, observation masking and unbudgeted full history by more (game-clustered permutation tests, up to six runs). The sliding window is below a retry held to the same budget. Causal Recall, an offline-replay probe protocol, shows that the budgeted baselines lose many object sightings later attempts use. Causal-Trace Memory (CTM), a budgeted ledger of sightings, searched locations, failures with causes and attempt outcomes, keeps nearly all of them and is not significantly worse than either retry, but not reliably better (1.7–2.1 points ahead). Using the ledger only in the first attempt, then retrying afresh, gains 2.7–3.1 points, mainly on seen games, and keeping it later adds nothing measurable. Failure causes explain much of this gain: on unseen games, in a test fixed before the runs, a sliding window with causes appended to failed commands gains 11.7 points and is not distinguished from CTM. Masking the causes costs CTM 4.0 points, missing the pre-set criterion (Holm-adjusted p = 0.0504). In later attempts the agent often stalls, reasoning about its failure or repeating a command, and stalled attempts succeed less often.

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

**1. Runs.** `data/jobs_paper.txt` lists every run the paper uses (296), one per line, with the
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
81 h, Qwen2.5-3B 263 h, GLM-4-9B 104 h, Causal Recall replays ~20 h, budget-matched retry and cause ablations 44 h; about 845 GPU-hours in total. A single 7B ALFWorld
run (140 games, 3 attempts) takes 1.5–2.5 h, a CEM run 5–12 h.

**2. Tables and figures (CPU only, after the runs).** Run inside the container from `/workspace`:

| paper | command | output |
|---|---|---|
| Table 2 (success per method, runs, CI, env SR) | `python scripts/seeds_summary.py && python scripts/pooled_test.py` | `results/SEEDS_SUMMARY.md`; `results/PAPER_TABLES.md` § T1 |
| Tables 3–4 (pooled clustered tests vs CTM / vs retry; Holm) | `python scripts/pooled_test.py` | `results/POOLED_SUMMARY.md`; `PAPER_TABLES.md` § T_ctm, T_retry |
| Table 5 (ledger and cause ablations, same three runs per split; unseen Holm family) | `python scripts/pooled_test.py` | `POOLED_SUMMARY.md`; `PAPER_TABLES.md` § T5 |
| Table 6 (budget sweep) | runs `mt140_{ctm,sw}{256,1024}*` (summary lines in the runner's summary file); `python scripts/seeds_summary.py` | `results/SWEEP_SUMMARY.md`, `SEEDS_SUMMARY.md` |
| Table 7 (Causal Recall, false recall) | runs `cr60_*`, `cr60neg_*` (`scripts/run_cr_probe.py`); `python scripts/cr60_summary.py` | `results/CR60_SUMMARY.md` |
| Table 8 (reflective stalling) | `python scripts/stall_stats.py` | `results/STALL_STATS.md`; `PAPER_TABLES.md` § T8 |
| Table 9 (stall-guard development, McNemar) | `python scripts/b5.py select && python scripts/b5_dev_mcnemar.py` | `results/B5_DEV.md`, `B5_DEV_MCNEMAR.md`; `PAPER_TABLES.md` § T_B5DEV |
| Table 10 (TextCraft) | runs `tc60_*` (summary lines); `python scripts/pooled_test.py` (TextCraft pairs) | runner summary file; `POOLED_SUMMARY.md` |
| Table A1 (strict vs env SR) | `python scripts/pooled_test.py` | `POOLED_SUMMARY.md` § Env-reported vs strict |
| Tables A2–A3 (SR@k; within- vs cross-attempt) | `python scripts/attempt_stats.py` | `results/ATTEMPT_STATS.md` |
| Table A4 (compute) | `python scripts/cost_stats.py` | `results/COST_STATS.md` |
| Table A5 (stall thresholds) | `python scripts/stall_stats.py --sens` | `results/STALL_SENS.md` |
| Tables A6–A11, A13 (render size, three scorings, seeds only, attempt decomposition, budget, first 12 steps) | `python scripts/sensitivity_stats.py` | `results/SENSITIVITY_SUMMARY.md`; `PAPER_TABLES.md` § T_A* |
| Table A12 (failed-before probe) | runs `cr60fb_*` (`scripts/run_cr_probe.py --probe-type failed_before`); `python scripts/cr_fb_summary.py && python scripts/sensitivity_stats.py` | `results/CR60FB_SUMMARY.md`; `SENSITIVITY_SUMMARY.md` § T_A12 |
| Table A14 (window with causes, then retry) | `python scripts/pooled_test.py` | `PAPER_TABLES.md` § T_A14 |
| Section 7.3 and Appendix K: unseen cause family, pre-set test and exact enumeration | `python scripts/c034_summary.py; python scripts/sensitivity_stats.py` | `results/C034_SUMMARY.md`, `C034_ATTEMPTS.md`; `SENSITIVITY_SUMMARY.md` |
| Appendix B–H (prompts, renders, per-type SR) | `python scripts/make_appendix.py` | `results/APPENDIX_AUTO.md` |
| Section 7.1 desklamp diagnosis | `python scripts/desklamp_diag.py` | `results/DESKLAMP_DIAG.md` |
| Section 7.2 in-episode summarisation baseline | `python scripts/sr1_compare.py` | `results/SR1_SUMMARY.md` |
| Section 9 seen / unseen diagnosis | `python scripts/ood_retry_diag.py` (`DIAG_SPLIT=mt140` for seen) | `results/OOD_RETRY_DIAG.md`, `SEEN_RETRY_DIAG.md` |
| Neurocomputing Tables S6, S15 and the seen-only check in Section 5.2 | `python scripts/review_stats.py` | `results/REVIEW_STATS.md` (sections A and B) |
| Figures 2–6 | `cd paper/figs && python fig4_srk.py` (Figure 2), `fig3_ablation.py` (3), `fig1_budget.py` (4), `fig2_cr_distance.py` (5), `fig6_stall.py` (6) | `paper/figs/*.png`, `*.pdf` |
| Figure 1 (method overview) | `cd paper/figs && python fig5_method.py` | `paper/figs/fig5_method.*` |

Unqualified table numbers above refer to the extended analysis. In the Neurocomputing article, Figures 1 and 2 are produced by the method-overview and attempt-decomposition scripts. The script files keep their earlier numbers; the mapping to the paper's figures is the one above. `scripts/pooled_test.py` also refreshes `ATTEMPT_STATS`, `COST_STATS`, `SR1_SUMMARY`, `B5_DEV_MCNEMAR` and
`PAPER_TABLES.md`. The statistics are described in Section 6.5 of the paper: game-clustered sign-flip permutation test
(10,000 flips, seed 0), GEE (exchangeable) and CMH as sensitivity checks, Holm within the pre-specified families. The criteria of protocol 10 are judged on that test (10,000 flips, seed 0); the exact enumeration is a sensitivity check made afterwards.

**3. Tests (CPU).** `python scripts/test_ctm.py`, `test_mt.py`, `test_textcraft.py`, `test_v6_c020_c025.py`, `test_c034.py` etc. run the memories and the
multi-attempt loop with a scripted fake LLM; they need the ALFWorld / TextCraft data and the Qwen tokenizer.

## Protocols (Appendix J)

The runs of Appendix J were fixed in protocols committed to the original (private) project repository before the runs
started. The source snapshot omits Git metadata. The protocol texts are in `docs/protocols/` (verbatim; 01–06 with an
English rendering), and the original commit hashes and UTC commit times cited in the paper are listed in
`docs/protocols/PROVENANCE.md`.

## Citation

See `CITATION.cff` for software citation metadata. The companion paper is J. Wang,
“Budgeted Causal-Trace Memory for LLM Agents with Retries: Causal Recall and Reflective Stalling.” Cite the dataset by its record DOI after deposit.

## License

MIT (`LICENSE`). `tools/textcraft/` is third-party code under its own MIT license. ALFWorld data, the TextCraft recipes
and the models are not included and are subject to their own licenses.
