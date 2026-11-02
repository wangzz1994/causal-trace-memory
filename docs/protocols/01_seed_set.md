# Final seed set of the main comparison (CTM vs. no-memory retry)

Original commit: `1d3b8ff` (2026-10-30 00:54:47 UTC). See PROVENANCE.md.

## English rendering

- The final seed set of the main comparison ctm512 vs. retry_nomem is fixed to greedy + s1–s5, symmetric on the seen
  and unseen splits.
- Every result is reported, whatever it is; no seeds are added later.
- Seeds s6–s10 (if run) are used only to estimate the variance of full / sw / ctm and do not enter the ctm vs. retry
  test; pooled_test pairs only seeds both methods have finished, so they cannot enter it.
- Written and committed before the unseen s3–s5 runs started (the seen s1–s5 runs had already finished).

## Original text (verbatim, Chinese)

- **预先承诺：主比较 ctm vs retry 的最终种子集（2026-10-30，北京时间，在 unseen s3–s5 开跑之前写入并提交）**
  - 主比较 ctm512 vs retry_nomem 的最终种子集固定为 greedy + s1–s5，seen 与 unseen 对称。
  - 结果无论如何全部报告，不再追加种子。
  - s6–s10 只用于 full / sw / ctm 的方差估计，不进入 ctm vs retry 检验。
    - [omitted: internal scheduling / coordination note]
    - pooled_test 只配对双方都完成的种子，因此 s6–s10 不会进入该检验。
  - [omitted: internal scheduling / coordination note]
  - [omitted: internal scheduling / coordination note]
  - [omitted: internal scheduling / coordination note]
