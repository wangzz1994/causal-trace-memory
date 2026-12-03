"""CR_probe on MT trajectories: rule-v2 edges (d>=2) -> 4-way probes -> offline replay per memory
config -> letter-logit scoring. Includes the empty-memory guess baseline. GPU."""
import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.oracle_alfworld import extract_edges  # noqa: E402
from ctm.eval.causal_recall import DIST_BUCKETS, bucket_of, build_negative_probe, build_probes_for_episode  # noqa: E402
from ctm.eval.cr_probe import letter_token_ids, score_probe  # noqa: E402
from ctm.eval.replay import replay  # noqa: E402
from ctm.llm import LLM  # noqa: E402
from ctm.memory import CTMLite, FullContext, ObservationMasking, RecursiveSummary, Reflexion, SlidingWindow  # noqa: E402

CONFIGS = {  # name -> (memory class, budget); None = empty memory
    "empty": (None, None),
    "full": (FullContext, 10**9),
    "sw512": (SlidingWindow, 512),
    "om512": (ObservationMasking, 512),
    "rs512": (RecursiveSummary, 512),
    "ctm512": (CTMLite, 512),
    "ctm512_cem": ("cem", 512),
    "ctm512_cem4": ("cem4", 512),
    "ctm512_cem5": ("cem5", 512),
    "reflexion512": (Reflexion, 512),
}


def acc(rows):
    return (sum(r["correct"] for r in rows) / len(rows), len(rows)) if rows else (None, 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="/workspace/results/mt_full30")
    ap.add_argument("--out", default="/workspace/results/cr_probe_mt30")
    ap.add_argument("--configs", default=",".join(CONFIGS))
    ap.add_argument("--per-type", type=int, default=None, help="sample N games per task type (CR60: 10)")
    ap.add_argument("--select-seed", type=int, default=0)
    ap.add_argument("--probe-type", choices=["edges", "failed_before"], default="edges",
                    help="edges = CR60 probes on rule-v2 edges; failed_before = 'Did X fail in an earlier attempt? Why?' "
                         "(11/03, review C023, docs/protocols/09; ALFWorld only)")
    ap.add_argument("--same-selection-as", help="check that the --per-type selection equals DIR/selected.json")
    ap.add_argument("--negatives", action="store_true",
                    help="add one matched negative probe (answer: not mentioned) per positive probe (10/30)")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    files = sorted((Path(args.src) / "episodes").glob("ep_*.json"))
    trajs = [json.load(open(f)) for f in files]
    if args.per_type:
        by_type = defaultdict(list)
        for f, t in zip(files, trajs):
            by_type[t["task_type"]].append((f, t))
        rng = random.Random(args.select_seed)
        picked = [x for k in sorted(by_type) for x in rng.sample(by_type[k], min(args.per_type, len(by_type[k])))]
        json.dump([f.name for f, _ in picked], open(out / "selected.json", "w"), indent=1)
        trajs = [t for _, t in picked]
        if args.same_selection_as:
            assert [f.name for f, _ in picked] == json.load(open(Path(args.same_selection_as) / "selected.json")), \
                "selection differs from " + args.same_selection_as
    tc = bool(trajs) and trajs[0]["gamefile"].startswith("tc:")
    if tc:  # TextCraft: its own oracle and ledgers
        from ctm.causal.oracle_textcraft import extract_edges as tc_edges
        from ctm.memory.ctm_textcraft import CTMTextCraft
        CONFIGS["ctm512"] = (CTMTextCraft, 512)
    fb = args.probe_type == "failed_before"
    headers = {}
    if fb:  # the probe's answer key needs the room's locations; C025 memories as extra replay configs
        assert not tc, "--probe-type failed_before is ALFWorld only"
        from ctm.env import AlfredTW
        from ctm.eval.cr_failure_probe import CTMLiteMaskCause, build_failed_before_probes
        from ctm.memory.sliding_cause import SlidingWindowCause
        CONFIGS["sw512_cause"] = (SlidingWindowCause, 512)
        CONFIGS["ctm512_maskcause"] = (CTMLiteMaskCause, 512)
        env = AlfredTW()
        headers = {gi: env.reset_to(t["gamefile"])[0] for gi, t in enumerate(trajs)}
    probes = []
    for gi, t in enumerate(trajs):
        ps = build_failed_before_probes(t, headers[gi], seed=0) if fb else \
            build_probes_for_episode(t, (tc_edges if tc else extract_edges)(t)[0], seed=0)
        for p in ps:
            probes.append((gi, p))
    n_pos = len(probes) - sum(bool(p.get("negative")) for _, p in probes)
    if args.negatives:  # same game, same decision point (same render); deterministic per edge
        import random as _r
        ents = {gi: sorted({e.get("entity", "") for e in (tc_edges if tc else extract_edges)(t)[0] if e["rel"] == "supplies"})
                for gi, t in enumerate(trajs)}
        for gi, p in list(probes):
            e = p["edge"]
            foreign = [x for g, xs in ents.items() if g != gi for x in xs]
            rng = _r.Random(f"neg|{trajs[gi]['gamefile']}|{e['src']}|{e['dst']}|{e['rel']}|{e.get('entity', '')}")
            q = build_negative_probe(e, trajs[gi], rng, foreign)
            if q is not None:
                probes.append((gi, q))
    print(f"[cr_probe] {len(trajs)} games, {n_pos} probes (d>=2), {len(probes) - n_pos} negative probes", flush=True)

    if any(c in ("ctm512_cem", "ctm512_cem4", "ctm512_cem5") for c in args.configs.split(",")):
        from ctm.causal.cem import CTMCEM, CTMCEM4, CTMCEM4TC, CTMCEM5, CTMCEM5TC
        CONFIGS["ctm512_cem5"] = (CTMCEM5TC if tc else CTMCEM5, 512)
        CONFIGS["ctm512_cem"] = (CTMCEM, 512)
        CONFIGS["ctm512_cem4"] = (CTMCEM4TC if tc else CTMCEM4, 512)
    if not headers and any(c.startswith("ctm512") for c in args.configs.split(",")):
        if tc:
            from ctm.env_textcraft import TextCraft
            env = TextCraft()  # games are looked up in data/tc_tasks_60.json + tc_train.json
        else:
            from ctm.env import AlfredTW
            env = AlfredTW()
        headers = {gi: env.reset_to(t["gamefile"])[0] for gi, t in enumerate(trajs)}
    llm = LLM()
    letters = letter_token_ids(llm.tokenizer)
    records = []
    for name in args.configs.split(","):
        cls, budget = CONFIGS[name]
        renders = {}
        for gi, t in enumerate(trajs):
            if cls is not None and any(g == gi for g, _ in probes):
                renders[gi] = replay(t, cls, budget, llm=llm,
                                     tokenizer=llm.tokenizer, header=headers.get(gi))
        for gi, p in probes:
            R = renders[gi].get(p["edge"]["dst"], "") if cls is not None else ""
            pred = score_probe(llm.model, llm.tokenizer, R, p, letters)
            e = p["edge"]
            records.append({"config": name, "game": gi, "rel": e["rel"], "dist": e["dist"],
                            "bucket": bucket_of(e["dist"]), "cross_trial": e["trial_src"] != e["trial_dst"],
                            "correct": pred == p["correct_idx"], "pred": pred,
                            "pred_not_mentioned": p["options"][pred] == "Not mentioned in the memory.",
                            "negative": bool(p.get("negative")), "pred_option": p["options"][pred],
                            "correct_option": p["options"][p["correct_idx"]], "dst": e["dst"]})
        a, n = acc([r for r in records if r["config"] == name and not r["negative"]])
        print(f"[cr_probe] {name}: acc {a:.3f} over {n}", flush=True)

    json.dump(records, open(out / "records.json", "w"))
    summary = {}
    base = acc([r for r in records if r["config"] == "empty" and not r["negative"]])[0]
    for name in args.configs.split(","):
        rs = [r for r in records if r["config"] == name and not r["negative"]]
        ng = [r for r in records if r["config"] == name and r["negative"]]
        summary[name] = {
            "all": acc(rs), "minus_empty": (acc(rs)[0] - base) if base is not None else None,
            "cross_trial": acc([r for r in rs if r["cross_trial"]]),
            "by_rel": {rel: acc([r for r in rs if r["rel"] == rel]) for rel in ("enables", "causes_retry", "supplies", "informs")},
            "by_bucket": {b: acc([r for r in rs if r["bucket"] == b]) for b in DIST_BUCKETS[1:]},
            "not_mentioned_rate": sum(r["pred_not_mentioned"] for r in rs) / len(rs) if rs else None,
        }
        if ng:  # false recall: a negative probe answered with a fact instead of "not mentioned"
            summary[name]["negatives"] = {"n": len(ng), "false_recall": 1 - acc(ng)[0],
                                          "false_recall_cross_trial": (1 - acc([r for r in ng if r["cross_trial"]])[0]) if any(r["cross_trial"] for r in ng) else None,
                                          "by_rel": {rel: acc([r for r in ng if r["rel"] == rel]) for rel in ("enables", "causes_retry", "supplies")}}
    json.dump(summary, open(out / "summary.json", "w"), indent=2)

    def f(x):
        return f"{100*x[0]:5.1f}% (n={x[1]})" if x[0] is not None else "  -  "
    print(f"\n{'config':8s} {'all':>14s} {'-empty':>7s} {'cross-trial':>15s} {'enables':>15s} "
          f"{'causes_retry':>15s} {'supplies':>15s} " + " ".join(f"{b:>15s}" for b in DIST_BUCKETS[1:]))
    for name, s in summary.items():
        me = f"{100*s['minus_empty']:+6.1f}" if s["minus_empty"] is not None else "   -  "
        print(f"{name:8s} {f(s['all']):>14s} {me:>7s} {f(s['cross_trial']):>15s} "
              + " ".join(f"{f(s['by_rel'][r]):>15s}" for r in ("enables", "causes_retry", "supplies")) + " "
              + " ".join(f"{f(s['by_bucket'][b]):>15s}" for b in DIST_BUCKETS[1:]))


if __name__ == "__main__":
    main()
