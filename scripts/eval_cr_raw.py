"""Rule oracle + offline replay + CR_raw on a set of saved trajectories (CPU only)."""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.causal.oracle_alfworld import annotate  # noqa: E402
from ctm.eval.causal_recall import (DIST_BUCKETS, bucket_of, build_probes_for_episode,  # noqa: E402
                                    cr_raw_table, raw_hit)
from ctm.eval.replay import replay  # noqa: E402
from ctm.memory import FullContext, ObservationMasking, SlidingWindow  # noqa: E402
from ctm.paths import QWEN_7B  # noqa: E402

RELS = ["enables", "causes_retry", "supplies"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="/workspace/results/full50")
    ap.add_argument("--n", type=int, default=10, help="first N episodes; 0 = all")
    ap.add_argument("--oracle-out", default="/workspace/data/causal_oracle")
    ap.add_argument("--budgets", default="512,256")
    args = ap.parse_args()

    src = Path(args.src)
    out = Path(args.oracle_out)
    out.mkdir(parents=True, exist_ok=True)
    budgets = [int(b) for b in args.budgets.split(",")]
    tok = AutoTokenizer.from_pretrained(QWEN_7B)

    files = sorted((src / "episodes").glob("ep_*.json"))
    if args.n:
        files = files[: args.n]
    trajs, annos = [], []
    for i, path in enumerate(files):
        with open(path) as f:
            t = json.load(f)
        a = annotate(t, source_run=src.name)
        a["episode_id"] = f"{src.name}_ep{i:04d}"
        with open(out / f"{a['episode_id']}.json", "w") as f:
            json.dump(a, f, indent=2)
        trajs.append(t)
        annos.append(a)

    # ---- edge stats ----
    print(f"=== edge stats over {len(annos)} episodes ({src.name}) ===")
    cnt = Counter()
    dist = defaultdict(Counter)
    for a in annos:
        for e in a["edges"]:
            cnt[e["rel"]] += 1
            dist[e["rel"]][bucket_of(e["dist"])] += 1
    print(f"{'rel':14s} {'total':>6s} " + " ".join(f"{b:>6s}" for b in DIST_BUCKETS))
    for r in RELS:
        print(f"{r:14s} {cnt[r]:6d} " + " ".join(f"{dist[r][b]:6d}" for b in DIST_BUCKETS))
    # Supplies edges whose entity was already picked up before dst (agent is holding it).
    post_take = 0
    for t, a in zip(trajs, annos):
        for e in a["edges"]:
            if e["rel"] != "supplies":
                continue
            ent = e["entity"]
            if any(s["idx"] < e["dst"] and s["obs"].lower().startswith(f"you pick up the {ent}")
                   for s in t["steps"]):
                post_take += 1
    print(f"supplies edges where entity already held at dst: {post_take}/{cnt['supplies']}")
    cross = [e for a in annos for e in a["edges"] if e["trial_src"] != e["trial_dst"]]
    print(f"cross-trial edges: {len(cross)}  by rel={dict(Counter(e['rel'] for e in cross))}  "
          f"by dist={dict(Counter(bucket_of(e['dist']) for e in cross))}")
    print("per episode:")
    for i, a in enumerate(annos):
        c = Counter(e["rel"] for e in a["edges"])
        c2 = Counter(e["rel"] for e in a["edges"] if e["dist"] >= 2)
        print(f"  ep{i} {a['task_type']:32s} won={str(a['won']):5s} steps={a['n_steps']:2d} "
              f"targets={a['target_types']}  all={dict(c)}  d>=2={dict(c2)}")

    # ---- probe construction sanity ----
    n_probes = 0
    example = None
    for t, a in zip(trajs, annos):
        ps = build_probes_for_episode(t, a["edges"], seed=0)
        n_probes += len(ps)
        if example is None:
            example = next((p for p in ps if p["edge"]["rel"] == "supplies"), None) or (ps[0] if ps else None)
    n_d2 = sum(1 for a in annos for e in a["edges"] if e["dist"] >= 2)
    print(f"\nprobes buildable: {n_probes} / {n_d2} edges with d>=2")
    if example:
        print("example probe:", json.dumps({k: example[k] for k in ("question", "options", "letter")}))

    # ---- CR_raw ----
    configs = [("full", FullContext, None)]
    for b in budgets:
        configs += [(f"sw{b}", SlidingWindow, b), (f"om{b}", ObservationMasking, b)]

    print("\n=== CR_raw (hit/total) by rel x distance bucket ===")
    hdr = f"{'config':8s} " + " ".join(f"{r[:7]+':'+b:>14s}" for r in RELS for b in DIST_BUCKETS[1:]) + f" {'d>=2 all':>12s}"
    print(hdr)
    macro_rows = []
    cross_rows = []
    for name, cls, b in configs:
        agg = {r: {bk: [0, 0] for bk in DIST_BUCKETS} for r in RELS}
        per_ep = []  # per-episode (rel -> [hit, total]) over d>=2 edges
        cross_hit = Counter()
        cross_tot = Counter()
        for t, a in zip(trajs, annos):
            renders = replay(t, cls, b if b else 10**9, tokenizer=tok)
            sbi = {s["idx"]: s for s in t["steps"]}
            tab = cr_raw_table(a["edges"], renders, sbi)
            for e in a["edges"]:
                if e["trial_src"] != e["trial_dst"]:
                    cross_tot[e["rel"]] += 1
                    cross_hit[e["rel"]] += raw_hit(e, renders.get(e["dst"], ""), sbi)
            ep = {r: [0, 0] for r in RELS}
            for r in RELS:
                for bk in DIST_BUCKETS:
                    agg[r][bk][0] += tab[r][bk]["hit"]
                    agg[r][bk][1] += tab[r][bk]["total"]
                    if bk != "1":
                        ep[r][0] += tab[r][bk]["hit"]
                        ep[r][1] += tab[r][bk]["total"]
            per_ep.append(ep)
        macro_rows.append((name, agg, per_ep))
        cross_rows.append((name, cross_hit, cross_tot))
        cells = []
        h_all = t_all = 0
        for r in RELS:
            for bk in DIST_BUCKETS[1:]:
                h, n = agg[r][bk]
                h_all += h
                t_all += n
                cells.append(f"{h:>4d}/{n:<3d}" + (f"{100*h/n:4.0f}%" if n else "   -"))
        overall = f"{h_all}/{t_all} " + (f"{100*h_all/t_all:3.0f}%" if t_all else "-")
        print(f"{name:8s} " + " ".join(f"{c:>14s}" for c in cells) + f" {overall:>12s}")

    def pct(xs):
        return f"{100*sum(xs)/len(xs):5.1f}% (n_ep={len(xs)})" if xs else "    -"

    print("\n=== CR_raw d>=2: micro (all edges pooled) vs macro (per-episode mean) ===")
    print(f"{'config':8s} " + " ".join(f"{r+' micro':>16s} {r+' macro':>22s}" for r in RELS + ['all']))
    for name, agg, per_ep in macro_rows:
        cols = []
        for r in RELS + ["all"]:
            rs = RELS if r == "all" else [r]
            h = sum(agg[x][bk][0] for x in rs for bk in DIST_BUCKETS[1:])
            n = sum(agg[x][bk][1] for x in rs for bk in DIST_BUCKETS[1:])
            ratios = []
            for ep in per_ep:
                eh = sum(ep[x][0] for x in rs)
                en = sum(ep[x][1] for x in rs)
                if en:
                    ratios.append(eh / en)
            micro = f"{100*h/n:5.1f}% ({h}/{n})" if n else "    -"
            cols.append(f"{micro:>16s} {pct(ratios):>22s}")
        print(f"{name:8s} " + " ".join(cols))

    print("\n=== CR_raw on cross-trial edges only (micro) ===")
    for name, ch, ct in cross_rows:
        cells = [f"{r}: {ch[r]}/{ct[r]}" + (f" {100*ch[r]/ct[r]:.0f}%" if ct[r] else "") for r in RELS]
        h, n = sum(ch.values()), sum(ct.values())
        print(f"{name:8s} " + "  ".join(cells) + f"  | all: {h}/{n}" + (f" {100*h/n:.0f}%" if n else ""))


if __name__ == "__main__":
    main()
