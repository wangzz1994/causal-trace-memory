"""Generated appendix sections (10/30, review C009) -> written into paper/draft_v2.md between
'<!-- appendix:auto -->' and '<!-- /appendix:auto -->'. CPU only; every number comes from logged runs or source code.

  B  Prompts (agent system prompt, multi-attempt note and separator, Reflexion, CEM v0.4/v0.5 calls A and B, CR probe)
  C  CEM output schema (pydantic models of src/ctm/causal/cem.py)
  D  Ledger renders at the first step of attempt 2 (ALFWorld rule ledger; TextCraft rule ledger, trimming v2)
  E  Grammar translation at the ALFWorld boundary (src/ctm/env.py)
  F  Strict success: rule, and how often an environment win fails it (all runs of Table 2), by task type
  G  Strict SR by task type (seen and unseen, mean over the runs of each method)
  H  Causal Recall probe templates (src/ctm/eval/causal_recall.py)
"""
import json
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

W = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(W / "src"), str(W / "scripts")]
from ctm.causal import cem  # noqa: E402
from ctm.eval import cr_probe  # noqa: E402
from ctm.eval.metrics import strict_success  # noqa: E402
from ctm.eval.replay import replay  # noqa: E402
from ctm.memory import CTMLite  # noqa: E402
from ctm.memory.reflexion import REFLECT_SYSTEM  # noqa: E402
from ctm.prompts import MT_SYSTEM_NOTE, SYSTEM_PROMPT, TRIAL_SEP_TEMPLATE  # noqa: E402
from summarize_results import load_episodes  # noqa: E402

R = W / "results"
METHODS = [("full", "Full history"), ("sw512", "Sliding window"), ("om512", "Observation masking"),
           ("reflexion512", "Reflexion"), ("retry_nomem", "No-memory retry"), ("ctm512", "CTM (rule ledger)"),
           ("ctm512_cem5", "CTM-CEM v0.5")]
TYPES = ["pick_and_place_simple", "look_at_obj_in_light", "pick_clean_then_place_in_recep",
         "pick_heat_then_place_in_recep", "pick_cool_then_place_in_recep", "pick_two_obj_and_place"]
SHORT = {"pick_and_place_simple": "pick", "look_at_obj_in_light": "look (desklamp)", "pick_clean_then_place_in_recep": "clean",
         "pick_heat_then_place_in_recep": "heat", "pick_cool_then_place_in_recep": "cool", "pick_two_obj_and_place": "pick two"}


def runs(split, cfg):
    base = f"{split}_{cfg}"
    out = [base] if (R / base / "summary.json").exists() else []
    pat = re.compile(rf"^{re.escape(base)}_t07_s(\d+)$")
    return out + sorted((d.name for d in R.iterdir() if pat.match(d.name) and (d / "summary.json").exists()),
                        key=lambda n: int(n.rsplit("_s", 1)[1]))


def block(text):
    return "```\n" + text.strip() + "\n```"


def prompts():
    probe = {"question": "According to the memory, where did the agent see mug 1?",
             "options": ["countertop 2", "drawer 1", "cabinet 3", "Not mentioned in the memory."]}
    return "\n\n".join([
        "### B. Prompts", "",
        "**Agent system prompt (ALFWorld).** The two few-shot examples are the official ReAct examples of the task type.",
        block(SYSTEM_PROMPT),
        "**Multi-attempt note** (appended to the system prompt when K > 1; not used for the retries of the no-memory "
        "retry) and **attempt separator** (added to the memory between attempts):",
        block(MT_SYSTEM_NOTE + "\n\n" + TRIAL_SEP_TEMPLATE.format(prev=1, next=2)),
        "**Reflexion** (one reflection per failed attempt, at most 160 new tokens):", block(REFLECT_SYSTEM),
        "**CEM v0.4 / v0.5, call A (perception)**:", block(cem.SYSTEM_A),
        "**CEM v0.4 / v0.5, call B (action effects)**:", block(cem.SYSTEM_B),
        "**Causal Recall probe** (system and user message; the answer is the letter with the highest logit):",
        block(cr_probe.PROBE_SYSTEM + "\n\n" + cr_probe.probe_user_msg("<memory render>", probe))])


def schema():
    src = Path(cem.__file__).read_text()
    models = "\n\n".join(re.search(rf"^class {n}\(BaseModel\):\n(?:    .*\n)+", src, re.M).group(0).rstrip()
                         for n in ("Sighting", "Failure", "Effect", "Delta"))
    return ("### C. CEM output schema\n\nBoth calls are parsed into these pydantic models; call A fills `sightings` and "
            "`searched_empty`, call B `effects`, `failures` and `trial_outcome`. Failure causes are derived "
            "deterministically from the tracked location and held object, not taken from the model.\n\n" + block(models))


def first_step_of(ep, trial):
    return next(s["idx"] for s in ep["steps"] if s.get("trial") == trial and s["kind"] != "trial_sep")


def renders():
    out = ["### D. Ledger renders", "",
           "The render the agent sees at the first step of attempt 2 (B = 512), replayed from the logged trajectory."]
    from ctm.env import AlfredTW
    eps = json.load(open(R / "mt140_ctm512/summary.json"))["episodes"]
    i = next(e["idx"] for e in eps if e.get("won_at_trial") == 2 and e["task_type"] == "pick_heat_then_place_in_recep")
    ep = json.load(open(R / f"mt140_ctm512/episodes/ep_{i:04d}.json"))
    header = AlfredTW().reset_to(ep["gamefile"])[0]
    from transformers import AutoTokenizer
    from ctm.paths import QWEN_7B
    tok = AutoTokenizer.from_pretrained(QWEN_7B)
    r = replay(ep, CTMLite, 512, tokenizer=tok, header=header)[first_step_of(ep, 2)]
    out += ["", f"**ALFWorld, rule ledger** (seen game {i}, task: {ep['task']}; won in attempt 2):", block(r)]
    tc = R / "tc60_ctm512_v2"
    eps = json.load(open(tc / "summary.json"))["episodes"]
    j = next((e["idx"] for e in eps if e.get("won_at_trial") == 2), None)
    if j is not None:
        from ctm.memory.ctm_textcraft import CTMTextCraft
        ep = json.load(open(tc / f"episodes/ep_{j:04d}.json"))

        class V2(CTMTextCraft):
            fit_version = 2
        r = replay(ep, V2, 512, tokenizer=tok)[first_step_of(ep, 2)]
        out += ["", f"**TextCraft, rule ledger with trimming v2** (test game {j}, task: {ep['task'][:120]}; won in attempt 2):",
                block(r), "",
                # 11/03 (review C030): the render is what the agent saw, including the template fault
                "The outcome line reads \"crafted nothing crafted\" because of a wording fault in the outcome template of the "
                "TextCraft ledger (`src/ctm/memory/ctm_textcraft.py`, `_end_trial`); the render is reproduced as the agent saw it."]
    return "\n".join(out)


def grammar():
    src = Path(W / "src/ctm/env.py").read_text()
    pats = "\n".join(x for x in src.splitlines() if re.match(r"^_(PUT_IN_ON|MOVE_TO|MOVE_FEEDBACK) = ", x))
    return ("### E. Grammar translation\n\nALFWorld 0.4.2 expects `move X to Y` and answers `You move the X to the Y.`, "
            "while the official ReAct examples use `put X in/on Y`. At the environment boundary the agent's `put X in/on Y` "
            "is sent as `move X to Y`, and the feedback is rewritten to `You put the X in/on the Y.`; nothing else is "
            "changed. Patterns (src/ctm/env.py):\n\n" + block(pats))


def strict():
    out = ["### F. Strict success and the environment-only wins", "",
           "Strict success requires the environment's win and the completing action in the winning attempt: putting a "
           "target object into a receptacle of the target type (two distinct instances for pick-two), or, for "
           "look-at-in-light, turning on the desklamp *while holding* the target object (src/ctm/eval/metrics.py). The "
           "table counts, over every run of each method, the episodes the environment scored as won that fail this rule, "
           "and how many of them are look-at-in-light (desklamp) tasks.", "",
           "| method | split | runs | env wins | env-only wins | of which desklamp | env-only / env wins (%) |",
           "|---|---|---|---|---|---|---|"]
    example = None
    for cfg, label in METHODS:
        for split, sp in (("mt140", "seen"), ("mt_ood", "unseen")):
            names = runs(split, cfg)
            if not names:
                continue
            ew = eo = lamp = 0
            for n in names:
                _, eps = load_episodes(R / n)
                for e in eps:
                    if e["won"]:
                        ew += 1
                        if not strict_success(e):
                            eo += 1
                            lamp += e["task_type"] == "look_at_obj_in_light"
                            if example is None and e["task_type"] == "look_at_obj_in_light":
                                example = (n, e)
            out.append(f"| {label} | {sp} | {len(names)} | {ew} | {eo} | {lamp} | {100 * eo / max(ew, 1):.1f} |")
    if example:
        n, e = example
        t = max(x["trial"] for x in e["steps"] if "trial" in x) if any("trial" in x for x in e["steps"]) else None
        acts = [x for x in e["steps"] if x["kind"] == "act" and (t is None or x.get("trial") == t)][-6:]
        out += ["", f"Example of an environment-only win ({n}, task: {e['task']}); last actions of the winning attempt:", "",
                block("\n".join(f"> {a['text']}\n{a['obs'][:160]}" for a in acts))]
    return "\n".join(out)


def per_type():
    out = ["### G. Strict success by task type", "",
           "Mean strict SR (%) over the runs of each method (greedy and T = 0.7 seeds); games per type in parentheses.", ""]
    for split, sp in (("mt140", "seen"), ("mt_ood", "unseen")):
        cnt = Counter(t["task_type"] for t in json.load(open(W / ("data/tasks_mt140.json" if split == "mt140" else "data/tasks_ood.json"))))
        out += [f"**{sp.capitalize()} split.**", "",
                "| method | runs | " + " | ".join(f"{SHORT[t]} ({cnt[t]})" for t in TYPES) + " |",
                "|---|---|" + "---|" * len(TYPES)]
        for cfg, label in METHODS:
            names = runs(split, cfg)
            if not names:
                continue
            per = defaultdict(list)
            for n in names:
                _, eps = load_episodes(R / n)
                by = defaultdict(list)
                for e in eps:
                    by[e["task_type"]].append(strict_success(e))
                for t in TYPES:
                    per[t].append(100 * sum(by[t]) / max(len(by[t]), 1))
            out.append(f"| {label} | {len(names)} | " + " | ".join(f"{st.mean(per[t]):.1f}" for t in TYPES) + " |")
        out.append("")
    return "\n".join(out)


def cr_templates():
    return "\n".join([
        "### H. Causal Recall probe templates", "",
        "Each probe is a four-way multiple-choice question asked at the step that needs the edge (its target step), "
        "against the memory render at that step; the options are shuffled with a per-edge seed. Distractors are other "
        "facts from before the target step.", "",
        "| edge type | question | correct option | distractors |", "|---|---|---|---|",
        "| supplies | According to the memory, where did the agent see {entity}? | the location where the entity was seen | two other locations visited before the target step; 'Not mentioned in the memory.' |",
        "| causes_retry / informs | Why did the agent do '{target action}'? | Because '{source action}' resulted in '{its observation}'. | the same sentence for two other earlier actions; 'Not mentioned in the memory.' |",
        "| enables | Which earlier step made '{target action}' possible? | the source action | two other earlier actions; 'Not mentioned in the memory.' |",
        "| negative control (any type) | the question of the row above about an object of another game, or about an action first done after the target step | 'Not mentioned in the memory.' | three facts from before the target step |",
        "", "The last row is the *negative probe*, a negative control added after the first Causal Recall runs (its "
        "construction was fixed in code and committed before it ran; Appendix J). Every positive probe gets one matched "
        "negative probe: same game, same target step and therefore the same render, but a question whose facts the "
        "memory cannot contain (an object of another game, or an action the agent takes only later). The correct option "
        "is 'Not mentioned in the memory.'; answering with one of the three true earlier facts counts as false recall, "
        "and the false-recall rate is reported in Table 7. The empty memory answers the same probes as a second control."])


def main():
    body = "\n\n".join([prompts(), schema(), renders(), grammar(), strict(), per_type(), cr_templates()])
    f = W / "paper/draft_v2.md"
    if not f.exists():  # release: no manuscript in the repository -> results/APPENDIX_AUTO.md
        (W / "results/APPENDIX_AUTO.md").write_text(body + "\n")
        print("make_appendix: wrote results/APPENDIX_AUTO.md")
        return
    d = f.read_text()
    pat = re.compile(r"(<!-- appendix:auto -->\n).*?(\n<!-- /appendix:auto -->)", re.S)
    if not pat.search(d):
        print("make_appendix: marker missing")
        return
    f.write_text(pat.sub(lambda m: m.group(1) + body + m.group(2), d))
    print("make_appendix: wrote", len(body.split()), "words")


if __name__ == "__main__":
    main()
