"""CPU tests: TextCraft rule ledger + oracle on the two failed 7B smoke trajectories (brown bed d3, lectern d4)."""
import collections
import json
import sys

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.causal.oracle_textcraft import extract_edges  # noqa: E402
from ctm.eval.causal_recall import build_probes_for_episode  # noqa: E402
from ctm.memory.ctm_lite import LEDGER_SHARE  # noqa: E402
from ctm.memory.ctm_textcraft import CTMTextCraft, TCLedger  # noqa: E402
from ctm.paths import QWEN_7B  # noqa: E402
from ctm.types import Step  # noqa: E402

ok = True


def check(c, m):
    global ok
    print(("PASS " if c else "FAIL ") + m)
    ok &= bool(c)


tok = AutoTokenizer.from_pretrained(QWEN_7B)
eps = [json.load(open(f"/workspace/results/tc_smoke_q7b/episodes/ep_{i:04d}.json")) for i in range(4)]
failed = [e for e in eps if not e["won"]]
check(len(failed) == 2, f"2 failed smoke games ({[e['task'] for e in failed]})")
for e in failed:
    L = TCLedger(e["task"])
    for s in e["steps"]:
        L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
    acts = [s for s in e["steps"] if s["kind"] == "act"]
    fails = [s for s in acts if s["obs"].startswith("Could not")]
    check(sum(L.fail_count.values()) == len(fails), f"{e['task']}: every 'Could not' counted ({len(fails)})")
    gets = {s["text"][4:].split(" ", 1)[1] for s in fails if s["text"].startswith("get ")
            and s["obs"].startswith("Could not find ") and "enough" not in s["obs"] and "valid recipe" not in s["obs"]}
    gets = {g for g in gets if " using " not in g}
    check(set(L.must_craft) == gets, f"must-craft = failed gets: {list(L.must_craft)}")
    crafted = {s["text"] for s in acts if s["obs"].startswith("Crafted")}
    check(set(L.recipes) == crafted, f"verified recipes = accepted crafts ({len(crafted)})")
    check(len(L.outcomes) == 2 and all("never crafted" in o for o in L.outcomes), "2 trial outcomes (T1, T2)")
    causes = collections.Counter(L.fail_cause_raw.values())
    check(set(causes) <= {"not_obtainable", "missing_ingredients", "wrong_recipe", "bad_format"}, f"cause codes {dict(causes)}")
    print("     ledger:\n" + "\n".join("     " + ln for ln in L.text().splitlines()[:14]))
    mem = CTMTextCraft(tokenizer=tok)
    mem.reset(e["task"])
    worst = 0
    for s in e["steps"]:
        mem.render(512)
        worst = max(worst, mem.last_ledger_tokens)
        mem.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
    r = mem.render(512)
    check(worst <= int(LEDGER_SHARE * 512) and mem.last_render_tokens <= 512,
          f"ledger <= 45% of 512 (max {worst}), render <= 512 ({mem.last_render_tokens})")
    edges, _ = extract_edges(e)
    by = collections.Counter(x["rel"] for x in edges)
    d2 = [x for x in edges if x["dist"] >= 2]
    check(all(x["dst"] > x["src"] for x in edges) and by["causes_retry"] > 0, f"edges {dict(by)}")
    cross = [x for x in edges if x["trial_src"] != x["trial_dst"]]
    check(all(x["rel"] == "informs" for x in cross), f"cross-attempt edges are 'informs' ({len(cross)})")
    pr = build_probes_for_episode(e, edges, seed=0)
    check(len(pr) > 0 and all(len(p["options"]) == 4 for p in pr), f"{len(pr)} CR probes built from {len(d2)} edges d>=2")
print("ALL PASS" if ok else "SOME FAILED")
