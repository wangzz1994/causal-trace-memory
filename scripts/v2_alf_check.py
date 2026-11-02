"""ALFWorld consistency of ledger trimming v2: mt140_ctm512_v2 vs mt140_ctm512 (v1), greedy, exact McNemar paired by
game; appends the result to results/V2_ALF_CHECK.md. Run by the queue after mt140_ctm512_v2."""
import sys
import time
from pathlib import Path

sys.path[:0] = ["/workspace/scripts", "/workspace/src"]
from ctm.eval.metrics import strict_success  # noqa: E402
from summarize_results import bootstrap_ci, load_episodes, mcnemar_p  # noqa: E402

R = Path("/workspace/results")
a = {e["gamefile"]: strict_success(e) for e in load_episodes(R / "mt140_ctm512_v2")[1]}
b = {e["gamefile"]: strict_success(e) for e in load_episodes(R / "mt140_ctm512")[1]}
g = sorted(a.keys() & b.keys())
p, w, l = mcnemar_p([a[x] for x in g], [b[x] for x in g])
lo, hi = bootstrap_ci([a[x] for x in g])
sa, sb = 100 * sum(a[x] for x in g) / len(g), 100 * sum(b[x] for x in g) / len(g)
verdict = "no significant difference (p >= 0.05)" if p >= 0.05 else "SIGNIFICANT difference (p < 0.05)"
line = (f"\n- **ALFWorld v2 一致性实验**（{time.strftime('%Y-%m-%d %H:%M', time.gmtime(time.time() + 8 * 3600))} 北京时间；"
        f"mt140_ctm512 --ledger-fit v2，greedy，n={len(g)}）：v2 {sa:.1f} [{100*lo:.1f}, {100*hi:.1f}]，v1 {sb:.1f}；"
        f"McNemar v2 对 v1 +{w}/−{l}，p={p:.3f}，结论：{verdict}。\n")
with open("/workspace/results/V2_ALF_CHECK.md", "a") as f:
    f.write(line)
print(line)
