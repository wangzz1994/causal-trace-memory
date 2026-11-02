"""Offline CEM v0 evaluation on mt_full30 (excluding few-shot games): field-level P/R/F1 vs the rule ledger."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.cem import FEWSHOT_PATH, FEWSHOT_V03_PATH, CEMLedger, CEMLedgerV3, CEMLedgerV4, load_fewshot  # noqa: E402
from ctm.causal.cem_gold import gold_run  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.types import Step  # noqa: E402


def prf(pred: set, gold: set):
    tp = len(pred & gold)
    p = tp / len(pred) if pred else (1.0 if not gold else 0.0)
    r = tp / len(gold) if gold else 1.0
    return {"P": p, "R": r, "F1": 2 * p * r / (p + r) if p + r else 0.0, "tp": tp, "pred": len(pred), "gold": len(gold)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="/workspace/results/mt_full30")
    ap.add_argument("--out", default="/workspace/results/cem_eval_mt30")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--fake", action="store_true", help="CPU smoke with FakeLLM")
    ap.add_argument("--version", default="v0.2", choices=["v0.2", "v0.3", "v0.4"])
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    Ledger = {"v0.2": CEMLedger, "v0.3": CEMLedgerV3, "v0.4": CEMLedgerV4}[a.version]
    fewshot_games = {ex["game"] for ex in load_fewshot(FEWSHOT_PATH if a.version == "v0.2" else FEWSHOT_V03_PATH)}
    files = [f for f in sorted((Path(a.src) / "episodes").glob("ep_*.json")) if f.stem not in fewshot_games]
    if a.limit:
        files = files[: a.limit]
    if a.fake:
        import importlib.util
        sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
        m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        llm = m.FakeLLM([], default='{"sightings":[],"searched_empty":[],"failures":[]}')
    else:
        from ctm.llm import LLM
        llm = LLM()
    env = AlfredTW()
    K = ("sightings", "searched_empty", "fail_action", "fail_cause")
    P = {v: {k: set() for k in K} for v in ("raw", "grounded")}
    G = {k: set() for k in K}
    n_filtered = 0
    eff_pred, eff_gold, n_dropped = set(), set(), 0
    per_game = []
    for f in files:
        t = json.load(open(f))
        header = env.reset_to(t["gamefile"])[0]
        gold = gold_run(t["task"], header, t["steps"])
        L = Ledger(t["task"], llm, ground=False)
        L.room_text = header.split("Your task is to:")[0].strip()
        t0 = time.time()
        for s in t["steps"]:
            L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        L.flush()
        g = f.stem
        Lg = CEMLedger(t["task"], None, fewshot=[], ground=True)
        for d, st in L.deltas:
            Lg.apply(d, st)
        n_filtered += Lg.filtered
        n_dropped += L.effect_dropped
        by_idx = {st["idx"]: st for st in t["steps"]}
        for idxs, no_eff in L.effects_log:
            b = idxs[0]
            eff_pred |= {(g, b, a) for a in no_eff}
            eff_gold |= {(g, b, by_idx[i]["text"]) for i in idxs
                         if by_idx[i]["kind"] == "act" and by_idx[i]["obs"].strip() == "Nothing happens."}

        def pred_of(X):
            return {"sightings": {(g, e, l) for e, l in X.pairs_seen},
                    "searched_empty": {(g, x) for x in X.searched_empty},
                    "fail_action": {(g, x) for x in X.fail_count},
                    "fail_cause": {(g, x, c) for x, c in getattr(X, "fail_cause_raw", {}).items()}}
        preds = {"raw": pred_of(L), "grounded": pred_of(Lg)}
        pred = preds["grounded"]
        gl = {"sightings": {(g, e, l) for e, l in gold["pairs"]},
              "searched_empty": {(g, x) for x in gold["searched_empty"]},
              "fail_action": {(g, x) for x in gold["failures"]},
              "fail_cause": {(g, x, c) for x, c in gold["failures"].items()}}
        for v in P:
            for k in K:
                P[v][k] |= preds[v][k]
        for k in K:
            G[k] |= gl[k]
        per_game.append({"game": g, "task": t["task"], "calls": L.calls, "parse_fail": L.parse_fail,
                         "skipped": L.skipped, "time_s": round(L.time_s, 1),
                         "fp_fail_detail": [[a, " | ".join(sorted({st["obs"][:90] for st in t["steps"] if st["text"] == a}))]
                                            for (_, a) in sorted(preds["grounded"]["fail_action"] - gl["fail_action"])],
                         "fp": {k: sorted(map(list, pred[k] - gl[k]))[:6] for k in K},
                         "fn": {k: sorted(map(list, gl[k] - pred[k]))[:6] for k in K}})
        print(f"[cem] {g} calls={L.calls} parse_fail={L.parse_fail} skipped={L.skipped} "
              f"time={L.time_s:.0f}s wall={time.time()-t0:.0f}s", flush=True)
    res = {}
    for v in P:
        r = {k: prf(P[v][k], G[k]) for k in K}
        both = {(g, x) for (g, x, _) in P[v]["fail_cause"]} & {(g, x) for (g, x, _) in G["fail_cause"]}
        gc = {(g, x): c for g, x, c in G["fail_cause"]}
        pc = {(g, x): c for g, x, c in P[v]["fail_cause"]}
        r["cause_acc_on_matched_actions"] = (sum(pc[k] == gc[k] for k in both) / len(both)) if both else None
        res[v] = r
    res["grounding_filtered_items"] = n_filtered
    res["failures_dropped_by_effects"] = n_dropped
    res["effects_no_change"] = prf(eff_pred, eff_gold)
    res["version"] = a.version
    res["n_games"] = len(files)
    res["calls_per_game"] = sum(p["calls"] for p in per_game) / len(per_game)
    res["time_per_game_s"] = sum(p["time_s"] for p in per_game) / len(per_game)
    res["parse_fail_total"] = sum(p["parse_fail"] for p in per_game)
    res["skipped_batches_total"] = sum(p["skipped"] for p in per_game)
    json.dump(res, open(out / "summary.json", "w"), indent=2)
    json.dump(per_game, open(out / "per_game.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
