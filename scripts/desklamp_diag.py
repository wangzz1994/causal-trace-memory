"""Desklamp (look_at_obj_in_light) diagnosis (11/02, review C017) -> results/DESKLAMP_DIAG.md. CPU only.

Games of the look-at-in-light type whose attempt 1 failed after a 'use desklamp' answered 'Nothing happens.' (the
agent was not at the lamp, or did not hold the object): how often the method still wins strictly in attempts 2-3;
for CTM, the ledger render at the first step of attempt 2 is replayed exactly (scripts/ood_retry_diag.replay) to see
whether the failed 'use desklamp' is shown as a failure, and later think steps are searched for the belief that the
lamp is broken. Greedy run and T = 0.7 seeds s1-s5, seen and unseen pooled."""
import glob
import json
import re
import sys
from collections import Counter

sys.path.insert(0, "/workspace/scripts"); sys.path.insert(0, "/workspace/src")
import ood_retry_diag as D  # noqa: E402
from stall_stats import stalled  # noqa: E402
from ctm.eval.metrics import strict_success  # noqa: E402

BROKEN = re.compile(r"desklamp[^.]*(not (functioning|working)|broken)")


def episodes(cfg):
    for sp in ("mt140", "mt_ood"):
        for d in [f"/workspace/results/{sp}_{cfg}"] + sorted(glob.glob(f"/workspace/results/{sp}_{cfg}_t07_s[0-9]")):
            for f in sorted(glob.glob(d + "/episodes/ep_*.json")):
                e = json.load(open(f))
                if not e["task_type"].startswith("look_at") or e["trials"][0]["won"]:
                    continue
                a1 = [s for s in e["steps"] if s.get("trial") == 1 and s["kind"] == "act"]
                if any(s["text"].startswith("use desklamp") and "Nothing happens" in s["obs"] for s in a1):
                    yield e


def main():
    from transformers import AutoTokenizer
    from ctm.env import AlfredTW
    tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
    env = AlfredTW()
    rows = ["| method | games (attempt 1 lost after a failed 'use desklamp') | strict win in attempts 2-3 (%) | "
            "ledger shows the failed 'use desklamp' | later think steps call the lamp broken | stalled attempts 2-3 |", "|---|---|---|---|---|---|"]
    for cfg, label in (("ctm512", "CTM (rule ledger)"), ("retry_nomem", "No-memory retry")):
        c = Counter()
        for e in episodes(cfg):
            c["n"] += 1
            c["strict"] += strict_success(e)
            later = " ".join(s["text"] for s in e["steps"] if s.get("trial", 1) > 1 and s["kind"] == "think")
            c["broken"] += bool(BROKEN.search(later))
            for t in e["trials"][1:]:
                c["later"] += 1
                c["stalled"] += stalled(e, t["trial"])
            if cfg == "ctm512":
                snaps, _, _ = D.replay(e, tok, env)
                led = next(x for x in snaps if x["trial"] == 2)["led"]
                c["shown"] += any(l.startswith("- 'use desklamp") for l in led.splitlines())
        shown = f"{c['shown']} of {c['n']}" if cfg == "ctm512" else "— (no memory)"
        rows.append(f"| {label} | {c['n']} | {c['strict']} ({100 * c['strict'] / c['n']:.1f}) | {shown} | {c['broken']} of {c['n']} | {c['stalled']} of {c['later']} ({100 * c['stalled'] / c['later']:.1f}%) |")
    txt = "# Desklamp diagnosis (scripts/desklamp_diag.py)\n\n" + "\n".join(rows) + "\n"
    open("/workspace/results/DESKLAMP_DIAG.md", "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
