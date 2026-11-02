"""Helpers for run_round3_queue.sh. gate <eval_dir>: exit 0 iff grounded sightings F1 >= 0.6 and
failure action+cause F1 >= 0.6. trial1 <run> <ref>: report how many games have an identical trial 1."""
import json
import sys
from pathlib import Path

import os
R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
if sys.argv[1] == "gate":
    g = json.load(open(R / sys.argv[2] / "summary.json"))["grounded"]
    s, c = g["sightings"]["F1"], g["fail_cause"]["F1"]
    print(f"gate: sightings F1 {s:.2f}, failure action+cause F1 {c:.2f} -> {'PASS' if s >= 0.6 and c >= 0.6 else 'FAIL'}")
    sys.exit(0 if s >= 0.6 and c >= 0.6 else 1)
if sys.argv[1] == "trial1":
    run, ref = R / sys.argv[2] / "episodes", R / sys.argv[3] / "episodes"
    same = diff = 0
    first_diff = []
    for f in sorted(run.glob("ep_*.json")):
        a = [(s["text"], s["obs"]) for s in json.load(open(f))["steps"] if s.get("trial", 1) == 1]
        b = [(s["text"], s["obs"]) for s in json.load(open(ref / f.name))["steps"] if s.get("trial", 1) == 1]
        if a == b:
            same += 1
        else:
            diff += 1
            first_diff.append(f.stem)
    print(f"- trial-1 identity vs {sys.argv[3]}: {same} identical, {diff} different"
          + (f" (first: {first_diff[:5]})" if diff else ""))

if sys.argv[1] == "smoke":
    # Model sanity on a short run: one-line outputs, mostly valid commands, put->move translation works.
    sys.path.insert(0, "/workspace/src")
    from ctm.causal.oracle_alfworld import is_valid_command
    steps = [s for f in sorted((R / sys.argv[2] / "episodes").glob("ep_*.json"))
             for s in json.load(open(f))["steps"] if s["kind"] != "trial_sep"]
    acts = [s for s in steps if s["kind"] == "act"]
    valid = sum(is_valid_command(s["text"]) for s in acts) / max(1, len(acts))
    capped = sum(s["gen_tokens"] >= 64 for s in steps) / max(1, len(steps))
    multiline = sum("\n" in (s.get("action_raw") or "").strip() for s in steps)
    puts = [s for s in acts if s["text"].startswith("put ")]
    put_ok = [s for s in puts if (s.get("action_env") or "").startswith("move ") and s["obs"].startswith("You put the")]
    trans_ok = all((s.get("action_env") or "").startswith("move ") for s in puts)
    ok = valid >= 0.5 and capped <= 0.1 and multiline == 0 and trans_ok
    print(f"smoke {sys.argv[2]}: {len(steps)} steps, valid commands {100*valid:.0f}%, hit 64-token cap {100*capped:.0f}%, "
          f"multi-line outputs {multiline}, puts {len(puts)} (translated {trans_ok}, succeeded {len(put_ok)}) -> {'PASS' if ok else 'FAIL'}")
    sys.exit(0 if ok else 1)

if sys.argv[1] == "swgate":
    # ScienceWorld smoke gate: mean best score > 0 and invalid-action rate < 50%.
    sys.path.insert(0, "/workspace/src")
    from ctm.eval.metrics import sw_summary
    eps = [json.load(open(f)) for f in sorted((R / sys.argv[2] / "episodes").glob("ep_*.json"))]
    if not eps:
        print(f"swgate {sys.argv[2]}: no episodes -> FAIL")
        sys.exit(1)
    m = sw_summary(eps)
    min_score = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    max_invalid = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
    ok = m["mean_score"] > min_score and m["invalid_action_rate"] < max_invalid
    print(f"swgate {sys.argv[2]}: {m['n']} games, mean best score {m['mean_score']:.1f} (need > {min_score:g}), "
          f"invalid actions {100*m['invalid_action_rate']:.0f}% after alignment (need < {100*max_invalid:.0f}%), "
          f"{100*m['invalid_before_align']:.0f}% before -> {'PASS' if ok else 'FAIL'}")
    sys.exit(0 if ok else 1)

if sys.argv[1] == "glmgate":
    # GLM-4-9B smoke gate, format only: valid commands >= 70% of attempt-1 act steps and at least one put translated
    # to move (execution success not required: GLM puts without walking to the receptacle first, a capability gap
    # that CTM's not_at failure cause can correct; see docs/10). Always leaves _glm_GATE_PASS or _glm_GATE_FAILED.
    sys.path.insert(0, "/workspace/src")
    ok, msg = False, "no episodes"
    try:
        from ctm.causal.oracle_alfworld import is_valid_command
        steps = [s for f in sorted((R / sys.argv[2] / "episodes").glob("ep_*.json"))
                 for s in json.load(open(f))["steps"] if s["kind"] != "trial_sep"]
        acts = [s for s in steps if s["kind"] == "act"]
        if acts:
            # Valid rate is measured on attempt 1: in later failed attempts even Qwen-7B mostly writes free-text
            # give-ups ("task completed", ...): mt140_sw512 first 2 games = 45% valid over all attempts, 87% in attempt 1.
            t1 = [s for s in acts if s.get("trial", 1) == 1]
            valid1 = sum(is_valid_command(s["text"]) for s in t1) / max(1, len(t1))
            valid = sum(is_valid_command(s["text"]) for s in acts) / len(acts)
            puts = [s for s in acts if s["text"].startswith("put ")]
            put_tr = [s for s in puts if (s.get("action_env") or "").startswith("move ")]
            put_ok = [s for s in put_tr if s["obs"].startswith("You put the")]
            multiline = sum("\n" in (s.get("action_raw") or "").strip() for s in steps)
            empty = sum(not (s.get("action_raw") or "").strip() for s in steps)
            ok = valid1 >= 0.7 and len(put_tr) >= 1
            msg = (f"{len(steps)} steps, valid commands in attempt 1 {100*valid1:.0f}% (need >= 70%; all attempts "
                   f"{100*valid:.0f}%), puts {len(puts)} (translated to move {len(put_tr)}, need >= 1; "
                   f"succeeded {len(put_ok)}), multi-line outputs {multiline}, empty outputs {empty}")
    except Exception as e:  # noqa: BLE001
        msg = f"error {e!r}"
    (R / ("_glm_GATE_PASS" if ok else "_glm_GATE_FAILED")).touch()
    line = f"glmgate {sys.argv[2]}: {msg} -> {'PASS' if ok else 'FAIL'}"
    print(line)
    with open(R / os.environ.get("SUMMARY_FILE", "GLM_SUMMARY.md"), "a") as fh:
        fh.write(f"- {line}\n")
    sys.exit(0 if ok else 1)

if sys.argv[1] == "glmsr":
    # Early stop for GLM: after <full> and <ctm> finished, both strict SR < 5% (or either missing / gate failed)
    # -> _glm_LOWSR_SKIP (the remaining GLM runs and GLM seeds are skipped), else _glm_SR_OK.
    sys.path.insert(0, "/workspace/src")
    from ctm.eval.metrics import strict_success
    srs = {}
    for name in sys.argv[2:4]:
        d = R / name
        if (d / "summary.json").exists():
            eps = [json.load(open(f)) for f in sorted((d / "episodes").glob("ep_*.json"))]
            srs[name] = 100 * sum(map(strict_success, eps)) / max(1, len(eps))
    go = len(srs) == 2 and any(v >= 5 for v in srs.values())
    (R / ("_glm_SR_OK" if go else "_glm_LOWSR_SKIP")).touch()
    line = (f"glmsr: strict SR {', '.join(f'{k} {v:.1f}%' for k, v in srs.items()) or 'no finished runs'} "
            f"-> {'continue' if go else 'LOWSR_SKIP (remaining GLM runs skipped)'}")
    print(line)
    with open(R / os.environ.get("SUMMARY_FILE", "GLM_SUMMARY.md"), "a") as fh:
        fh.write(f"- {line}\n")

if sys.argv[1] == "tcgate":
    # TextCraft smoke gate: valid actions >= 70% of act steps (one of get/craft/inventory and not rejected as
    # unparseable by the env) and mean success > 0. Always leaves _tc_GATE_PASS or _tc_GATE_FAILED.
    import re as _re
    ok, msg = False, "no episodes"
    try:
        eps = [json.load(open(f)) for f in sorted((R / sys.argv[2] / "episodes").glob("ep_*.json"))]
        acts = [s for e in eps for s in e["steps"] if s["kind"] == "act"]
        if acts:
            tmpl = (r"^get \d+ .+$", r"^craft \d+ .+ using \d+ .+$", r"^inventory$")
            bad = ("Could not execute", "Wrong item format", "Could not extract recipe")
            valid = sum(any(_re.match(p, s["text"]) for p in tmpl) and not s["obs"].startswith(bad) for s in acts) / len(acts)
            sr = sum(e["won"] for e in eps) / len(eps)
            fails = {}
            for s in acts:
                if s["obs"].startswith("Could not"):
                    k = s["obs"].split(" craft ")[0].split(" for ")[0][:40]
                    fails[k] = fails.get(k, 0) + 1
            ok = valid >= 0.7 and sr > 0
            msg = (f"{len(eps)} games, {len(acts)} actions, valid {100*valid:.0f}% (need >= 70%), success "
                   f"{100*sr:.0f}% (need > 0), won at attempt {[e.get('won_at_trial') for e in eps]}, failure messages {fails}")
    except Exception as e:  # noqa: BLE001
        msg = f"error {e!r}"
    (R / ("_tc_GATE_PASS" if ok else "_tc_GATE_FAILED")).touch()
    line = f"tcgate {sys.argv[2]}: {msg} -> {'PASS' if ok else 'FAIL'}"
    print(line)
    with open(R / os.environ.get("SUMMARY_FILE", "TC_SUMMARY.md"), "a") as fh:
        fh.write(f"- {line}\n")
    sys.exit(0 if ok else 1)

if sys.argv[1] == "tc60check":
    # TextCraft main runs look normal: all four finished (summary.json, 60 games) and not FAILED, and SR is neither
    # degenerate (all four 0%) nor a sign of a scoring bug (any 100%). Leaves _tc60_OK or _tc60_NOTOK.
    srs, bad = {}, []
    for c in ("full", "sw512", "ctm512", "ctm512_cem4"):
        d = R / f"tc60_{c}"
        try:
            s = json.load(open(d / "summary.json"))
            eps = s["episodes"]
            srs[c] = 100 * sum(e["won"] for e in eps) / len(eps)
            if len(eps) != 60 or (R / f"_tc60_{c}_FAILED").exists():
                bad.append(c)
        except Exception:  # noqa: BLE001
            bad.append(c)
    ok = not bad and any(v > 0 for v in srs.values()) and all(v < 100 for v in srs.values())
    (R / ("_tc60_OK" if ok else "_tc60_NOTOK")).touch()
    print(f"tc60check: SR {', '.join(f'{k} {v:.1f}%' for k, v in srs.items())}; incomplete/failed {bad} -> {'OK' if ok else 'NOTOK'}")

if sys.argv[1] == "cem5check":
    # CEM v0.5 online, greedy: clearly better than the no-memory retry control (greedy) -> queue its seeds and OOD.
    # 'Clearly' = SR gain >= +5 pp on mt140 and more paired wins than losses (McNemar printed, not required).
    sys.path.insert(0, "/workspace/src")
    sys.path.insert(0, "/workspace/scripts")
    from ctm.eval.metrics import strict_success
    from summarize_results import load_episodes, mcnemar_p
    a = {e["gamefile"]: strict_success(e) for e in load_episodes(R / "mt140_ctm512_cem5")[1]}
    b = {e["gamefile"]: strict_success(e) for e in load_episodes(R / "mt140_retry_nomem")[1]}
    g = sorted(a.keys() & b.keys())
    p, w, l = mcnemar_p([a[x] for x in g], [b[x] for x in g])
    d = 100 * (sum(a[x] for x in g) - sum(b[x] for x in g)) / len(g)
    ok = len(g) == 140 and d >= 5.0 and w > l
    (R / ("_cem5_OK" if ok else "_cem5_NOTOK")).touch()
    print(f"cem5check: mt140_ctm512_cem5 vs mt140_retry_nomem: {d:+.1f} pp, +{w}/-{l}, p={p:.3f} (n={len(g)}) -> "
          f"{'OK (seeds + OOD queued)' if ok else 'NOTOK (seeds + OOD skipped)'}")
