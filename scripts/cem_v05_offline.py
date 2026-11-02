"""CEM v0.4 vs v0.5 offline (GPU, ~1 h) -> results/CEM_V05_OFFLINE.md (+ examples appended to cem_gap_analysis_partial.md).

v0.5 changes only the post-processing of the extractor's outputs (CEMLedgerV5), so each game is extracted ONCE with
v0.4 (live LLM, outputs recorded) and the recorded outputs are replayed into v0.5. Caveat: online, v0.5's different
ledger JSON would also change later prompts; this measures the post-processing effect on identical LLM outputs.

Sets:
  gap   the mt140 games of the stopped gap analysis (default: the 12 greedy rule-win/cem4-loss games; --gap-seeds 2 adds s1's first 10)
  gate  the original offline gate set (mt_full30 minus the few-shot games, 27); default: first 14 (~1 GPU h total)
Metrics: fail_action / fail_cause / sightings P/R/F1 and cause accuracy vs gold_run (rule ledger), and the four
gap-analysis error types (end-of-episode diff vs the rule ledger, attributed to the attempt where they first appear).
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "/workspace/src")
sys.path.insert(0, "/workspace/scripts")
from cem_gap_analysis import TYPES, diff, snapshot_cem, snapshot_rule  # noqa: E402
from eval_cem import prf  # noqa: E402

from ctm.causal.cem import FEWSHOT_V03_PATH, CEMLedgerV4, CEMLedgerV5, load_fewshot  # noqa: E402
from ctm.causal.cem_gold import gold_run  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.eval.metrics import strict_success  # noqa: E402
from ctm.memory.ctm_lite import _Ledger  # noqa: E402
from ctm.types import Step  # noqa: E402
from summarize_results import load_episodes  # noqa: E402

R = Path("/workspace/results")
GAP_SEEDS = 1


class Rec:
    def __init__(self, llm):
        self.llm, self.texts = llm, []

    def chat(self, *a, **k):
        out = self.llm.chat(*a, **k)
        self.texts.append(out[0])
        return out


class Replay:
    def __init__(self, texts):
        self.texts = list(texts)

    def chat(self, *a, **k):
        return self.texts.pop(0), 0, 0, 0.0


def gap_games():
    out = []
    for seed, sfx, n in (("greedy", "", None), ("s1", "_t07_s1", 10))[:GAP_SEEDS]:
        _, re_ = load_episodes(R / f"mt140_ctm512{sfx}")
        _, ce = load_episodes(R / f"mt140_ctm512_cem4{sfx}")
        rw = {e["gamefile"]: strict_success(e) for e in re_}
        g = [e for e in ce if rw.get(e["gamefile"]) and not strict_success(e)]
        out += [(seed, e) for e in (g[:n] if n else g)]
    return out


def gate_games():
    fs = {ex["game"] for ex in load_fewshot(FEWSHOT_V03_PATH)}
    return [("mt30", json.load(open(f))) for f in sorted((R / "mt_full30" / "episodes").glob("ep_*.json")) if f.stem not in fs]


def replay(L, G, t):
    first, trial = {}, 1

    def record():
        for k, items in diff(snapshot_cem(L), snapshot_rule(G)).items():
            for it in items:
                first.setdefault((k, it if isinstance(it, str) else tuple(it)), trial)
    for s in t["steps"]:
        st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
        L.update(st)
        G.update(st)
        if s["kind"] == "trial_sep":
            record()
            trial += 1
    L.flush()
    record()
    fin = diff(snapshot_cem(L), snapshot_rule(G))
    errs = []
    for (k, it), tr in first.items():
        key = it if k != "missed_sighting" else tuple(it)
        if key in fin[k]:
            errs.append({"type": k, "trial": tr, "item": list(it) if isinstance(it, tuple) else it,
                         "cem": snapshot_cem(L)["fail"].get(it) if isinstance(it, str) else None,
                         "rule": snapshot_rule(G)["fail"].get(it) if isinstance(it, str) else None,
                         "obs": sorted({x["obs"][:90] for x in t["steps"] if x["text"] == it})[:2] if isinstance(it, str) else []})
    return errs


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", action="store_true", help="CPU smoke: FakeLLM extractor, writes to /workspace/tmp")
    ap.add_argument("--limit", type=int, default=0, help="games per set")
    ap.add_argument("--gap-seeds", type=int, default=1, help="1 = the 12 greedy gap games, 2 = + the 10 s1 games")
    ap.add_argument("--gate-limit", type=int, default=14, help="first N games of the 27-game gate set (~1 GPU h total)")
    a = ap.parse_args()
    global R, GAP_SEEDS
    GAP_SEEDS = a.gap_seeds
    if a.fake:
        import importlib.util
        sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
        m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        llm = m.FakeLLM([], default='{"sightings":[],"searched_empty":[],"effects":[],"failures":[]}')
    else:
        from ctm.llm import LLM
        llm = LLM()
    env = AlfredTW()
    P = {(st, v): {k: set() for k in ("sightings", "fail_action", "fail_cause")} for st in ("gap", "gate") for v in ("v0.4", "v0.5")}
    G = {st: {k: set() for k in ("sightings", "fail_action", "fail_cause")} for st in ("gap", "gate")}
    E = {(st, v): [] for st in ("gap", "gate") for v in ("v0.4", "v0.5")}
    stats = Counter()
    sets = [("gap", gap_games()), ("gate", gate_games()[:a.gate_limit])]
    if a.limit:
        sets = [(n, g[:a.limit]) for n, g in sets]
    OUT = Path("/workspace/tmp/stub/v05") if a.fake else R
    OUT.mkdir(parents=True, exist_ok=True)
    for setname, games in sets:
        for gi, (tag, t) in enumerate(games):
            header = env.reset_to(t["gamefile"])[0]
            room = header.split("Your task is to:")[0].strip()
            key = f"{setname}:{tag}:{gi}"
            gold = gold_run(t["task"], header, t["steps"])
            G[setname]["sightings"] |= {(key, e, l) for e, l in gold["pairs"]}
            G[setname]["fail_action"] |= {(key, a) for a in gold["failures"]}
            G[setname]["fail_cause"] |= {(key, a, c) for a, c in gold["failures"].items()}
            rec = Rec(llm)
            for v, Cls, src in (("v0.4", CEMLedgerV4, rec), ("v0.5", CEMLedgerV5, None)):
                L = Cls(t["task"], src if src is not None else Replay(rec.texts))
                L.room_text = room
                Rl = _Ledger(t["task"])
                Rl.room = set(__import__("re").findall(r"[a-z]+ \d+", room.lower()))
                errs = replay(L, Rl, t)
                E[(setname, v)].append({"tag": tag, "task": t["task"], "errors": errs})
                P[(setname, v)]["sightings"] |= {(key, e, l) for e, l in L.pairs_seen}
                P[(setname, v)]["fail_action"] |= {(key, a) for a in L.fail_count}
                P[(setname, v)]["fail_cause"] |= {(key, a, c) for a, c in getattr(L, "fail_cause_raw", {}).items()}
                stats[(v, "calls")] += L.calls
                stats[(v, "parse_fail")] += L.parse_fail
                stats[(v, "invalid")] += L.invalid_count
                stats[(v, "vetoed")] += getattr(L, "v5_vetoed", 0)
            print(f"[v05] {key} {t['task'][:45]} v0.4 {Counter(e['type'] for e in E[(setname, 'v0.4')][-1]['errors'])} "
                  f"v0.5 {Counter(e['type'] for e in E[(setname, 'v0.5')][-1]['errors'])}", flush=True)

    lines = ["# CEM v0.4 vs v0.5 — offline (same LLM outputs, post-processing only)", "",
             "v0.5 = (a1) non-commands → invalid outputs, (a2) changed=false vetoed when the observation names every "
             "entity of the action, (b) location/holding tracked from the actions judged changed. See scripts/cem_v05_offline.py.", ""]
    for st, label in (("gap", f"gap set ({len(E[('gap', 'v0.4')])} rule-win / cem4-loss games of the stopped gap analysis)"),
                      ("gate", f"gate set (first {len(E[('gate', 'v0.4')])} of the 27 mt_full30 gate games)")):
        lines += [f"## {label}", "", "| version | failure P / R / F1 | failure+cause F1 | cause acc (matched) | sightings F1 | "
                  + " | ".join(TYPES) + " |", "|" + "---|" * (5 + len(TYPES))]
        for v in ("v0.4", "v0.5"):
            p = P[(st, v)]
            fa, fc, si = prf(p["fail_action"], G[st]["fail_action"]), prf(p["fail_cause"], G[st]["fail_cause"]), prf(p["sightings"], G[st]["sightings"])
            gc = {(g, a): c for g, a, c in G[st]["fail_cause"]}
            pc = {(g, a): c for g, a, c in p["fail_cause"]}
            both = gc.keys() & pc.keys()
            acc = sum(pc[k] == gc[k] for k in both) / len(both) if both else float("nan")
            ec = Counter(e["type"] for g in E[(st, v)] for e in g["errors"])
            lines.append(f"| {v} | {fa['P']:.2f} / {fa['R']:.2f} / {fa['F1']:.2f} | {fc['F1']:.2f} | {acc:.2f} | {si['F1']:.2f} | "
                         + " | ".join(str(ec.get(k, 0)) for k in TYPES) + " |")
        lines.append("")
    lines.append("Totals: " + ", ".join(f"{v} {k} {stats[(v, k)]}" for v in ("v0.4", "v0.5") for k in ("calls", "parse_fail", "invalid", "vetoed")))
    (OUT / "CEM_V05_OFFLINE.md").write_text("\n".join(lines) + "\n")
    json.dump({f"{a}|{b}": v for (a, b), v in E.items()}, open(OUT / "cem_v05_offline_errors.json", "w"), indent=1)

    ex = ["", f"## Examples and attempt of first appearance (detailed replay of CEM v0.4 on {len(E[('gap', 'v0.4')])} of these games, by cem_v05_offline)", "",
          "| error type | attempt 1 / 2 / 3 |", "|---|---|"]
    for k in TYPES:
        c = Counter(e["trial"] for g in E[("gap", "v0.4")] for e in g["errors"] if e["type"] == k)
        ex.append(f"| {k} | {c.get(1, 0)} / {c.get(2, 0)} / {c.get(3, 0)} |")
    for k in TYPES:
        ex += ["", f"### {k}"]
        for g, e in [(g, e) for g in E[("gap", "v0.4")] for e in g["errors"] if e["type"] == k][:3]:
            extra = f"; rule `{e['rule']}`, CEM `{e['cem']}`; env: {e['obs']}" if k != "missed_sighting" else ""
            ex.append(f"- [{g['tag']}] {g['task']} — attempt {e['trial']}: `{e['item']}`{extra}")
    with open(OUT / "cem_gap_analysis_partial.md", "a") as fh:
        fh.write("\n".join(ex) + "\n")
    print("\n".join(lines + ex))


if __name__ == "__main__":
    main()
