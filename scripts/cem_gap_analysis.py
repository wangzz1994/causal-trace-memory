"""Where does CEM v0.4 lose to the rule ledger? -> results/cem_gap_analysis.md (+ cem_gap_analysis.json). GPU.

Games of mt140 where rule ctm512 succeeds and ctm512_cem4 fails (strict SR), for greedy and each T=0.7 seed. On the
cem4 trajectory of that game, CEM v0.4 is replayed offline (greedy, same batching and grounding as online) and the
rule oracle ledger is built on the same trajectory. Ledgers are compared after every attempt; an error is attributed to
the first attempt after which it appears. Error types:
  missed_failure  rule ledger has a failed action that CEM does not
  false_failure   CEM records a failure the rule ledger does not (the action actually had an effect)
  wrong_cause     both record the failure but the causes differ
  missed_sighting rule ledger has an (object, location) sighting that CEM does not
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from ctm.causal.cem import CEMLedgerV4  # noqa: E402
from ctm.causal.cem_gold import cause_code, pairs  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.eval.metrics import strict_success  # noqa: E402
from ctm.memory.ctm_lite import _Ledger  # noqa: E402
from ctm.types import Step  # noqa: E402
from summarize_results import load_episodes  # noqa: E402

R = Path("/workspace/results")
TYPES = ("missed_failure", "false_failure", "wrong_cause", "missed_sighting")


def snapshot_cem(L):
    return {"fail": {a: (getattr(L, "fail_cause_raw", {}) or {}).get(a, "unknown") for a in L.fail_count},
            "pairs": set(L.pairs_seen)}


def snapshot_rule(L):
    return {"fail": {a: cause_code(L.fail_cause[a]) for a in L.fail_count}, "pairs": pairs(L)}


def diff(c, r):
    out = {"missed_failure": {a for a in r["fail"] if a not in c["fail"]},
           "false_failure": {a for a in c["fail"] if a not in r["fail"]},
           "wrong_cause": {a for a in r["fail"] if a in c["fail"] and c["fail"][a] != r["fail"][a]},
           "missed_sighting": r["pairs"] - c["pairs"]}
    return out


def analyse(t, header, llm):
    C = CEMLedgerV4(t["task"], llm)
    C.room_text = header.split("Your task is to:")[0].strip()
    G = _Ledger(t["task"])
    G.room = set(__import__("re").findall(r"[a-z]+ \d+", header.split("Your task is to:")[0].lower()))
    first_seen, trial = {}, 1
    snaps = []

    def record():
        c, r = snapshot_cem(C), snapshot_rule(G)
        for k, items in diff(c, r).items():
            for it in items:
                first_seen.setdefault((k, it if isinstance(it, str) else tuple(it)), (trial, c, r))
        snaps.append((trial, c, r))

    for s in t["steps"]:
        st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
        if s["kind"] == "trial_sep":
            C.update(st)  # flushes the finished attempt
            G.update(st)
            record()
            trial += 1
        else:
            C.update(st)
            G.update(st)
    C.flush()
    record()
    final_c, final_r = snaps[-1][1], snaps[-1][2]
    errs = []
    for (k, it), (tr, c, r) in first_seen.items():
        # keep only errors still present at the end (what the agent saw when it failed)
        if it not in diff(final_c, final_r)[k] and (k != "missed_sighting" or tuple(it) not in diff(final_c, final_r)[k]):
            continue
        e = {"type": k, "trial": tr, "item": list(it) if isinstance(it, tuple) else it}
        if k in ("missed_failure", "false_failure", "wrong_cause"):
            e["cem_cause"] = final_c["fail"].get(it)
            e["rule_cause"] = final_r["fail"].get(it)
            e["obs"] = sorted({x["obs"][:100] for x in t["steps"] if x["text"] == it})[:2]
        errs.append(e)
    return errs, {"calls": C.calls, "parse_fail": C.parse_fail, "skipped": C.skipped}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="greedy,s1,s2")
    ap.add_argument("--fake", action="store_true", help="CPU smoke with FakeLLM (2 games)")
    a = ap.parse_args()
    if a.fake:
        import importlib.util
        sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
        m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        llm = m.FakeLLM([], default='{"sightings":[],"searched_empty":[],"effects":[],"failures":[]}')
    else:
        from ctm.llm import LLM
        llm = LLM()
    env = AlfredTW()
    rows, per_seed = [], {}
    for seed in a.seeds.split(","):
        sfx = "" if seed == "greedy" else f"_t07_{seed}"
        rule, cem = R / f"mt140_ctm512{sfx}", R / f"mt140_ctm512_cem4{sfx}"
        if not (rule / "summary.json").exists() or not (cem / "summary.json").exists():
            continue
        _, re_ = load_episodes(rule)
        _, ce = load_episodes(cem)
        rw = {e["gamefile"]: strict_success(e) for e in re_}
        games = [e for e in ce if rw.get(e["gamefile"]) and not strict_success(e)]
        if a.fake:
            games = games[:2]
        per_seed[seed] = len(games)
        print(f"[gap] {seed}: {len(games)} games rule-win / cem4-loss", flush=True)
        for t in games:
            errs, st = analyse(t, env.reset_to(t["gamefile"])[0], llm)
            rows.append({"seed": seed, "gamefile": t["gamefile"], "task": t["task"], "task_type": t["task_type"],
                         "errors": errs, **st})
            print(f"[gap] {seed} {t['task'][:50]}: {Counter(e['type'] for e in errs)}", flush=True)
    json.dump(rows, open(R / "cem_gap_analysis.json", "w"), indent=1)

    lines = ["# CEM v0.4 vs rule ledger: where the gap comes from (mt140)", "",
             "Games where rule ctm512 succeeds and ctm512_cem4 fails, per seed: "
             + ", ".join(f"{k} {v}" for k, v in per_seed.items()) + f" (total {len(rows)}).",
             "CEM v0.4 replayed offline (greedy) on the cem4 trajectory; rule oracle ledger on the same trajectory; "
             "errors still present at the end of the episode, attributed to the attempt after which they first appear.",
             "", "| error type | total | games with ≥1 | per game | attempt 1 / 2 / 3 |", "|---|---|---|---|---|"]
    for k in TYPES:
        es = [(r, e) for r in rows for e in r["errors"] if e["type"] == k]
        by_t = Counter(e["trial"] for _, e in es)
        ng = sum(1 for r in rows if any(e["type"] == k for e in r["errors"]))
        lines.append(f"| {k} | {len(es)} | {ng} / {len(rows)} | {len(es)/max(1,len(rows)):.2f} | "
                     f"{by_t.get(1,0)} / {by_t.get(2,0)} / {by_t.get(3,0)} |")
    cc = Counter((e["rule_cause"], e["cem_cause"]) for r in rows for e in r["errors"] if e["type"] == "wrong_cause")
    lines += ["", "Wrong-cause confusions (rule → CEM): " + ", ".join(f"{a} → {b} ×{n}" for (a, b), n in cc.most_common(8))]
    lines += ["", f"Replay cost: {sum(r['calls'] for r in rows)} CEM calls, parse failures "
              f"{sum(r['parse_fail'] for r in rows)}, skipped batches {sum(r['skipped'] for r in rows)}.", ""]
    for k in TYPES:
        lines.append(f"## {k} — examples")
        ex = [(r, e) for r in rows for e in r["errors"] if e["type"] == k][:3]
        for r, e in ex:
            extra = ""
            if k != "missed_sighting":
                extra = f"; rule cause `{e['rule_cause']}`, CEM cause `{e['cem_cause']}`; env response: {e['obs']}"
            lines.append(f"- [{r['seed']}] {r['task']} — attempt {e['trial']}: `{e['item']}`{extra}")
        if not ex:
            lines.append("- (none)")
        lines.append("")
    (R / "cem_gap_analysis.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
