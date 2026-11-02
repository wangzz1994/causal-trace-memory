# Seed coverage (auto: scripts/coverage.py)

7B (Qwen2.5-7B-Instruct), K=3, B=512. Cell: **finished** · running · queued · failed. g = greedy, sN = T=0.7 seed N. Key comparisons need g + s1 + s2 paired in every split.

| method | ALFWorld seen | ALFWorld unseen | TextCraft |
|---|---|---|---|
| full | **g,s1,s2** · queued s3,s4,s5,s6,s7,s8,s9,s10 | **g,s1,s2** · queued s3,s4,s5,s6,s7,s8,s9,s10 | **g,s2** · queued s1,s3 |
| sw512 | **g,s1,s2** · queued s3,s4,s5,s6,s7,s8,s9,s10 | **g,s1,s2** · queued s3,s4,s5,s6,s7,s8,s9,s10 | **g,s1,s2** · queued s3 |
| om512 | **g** · queued s3,s4,s5 · missing s1,s2 | — · queued s3,s4,s5 · missing g,s1,s2 | — |
| rs512 | **g** · missing s1,s2 | — | — |
| Reflexion | **g,s1,s2** · queued s3,s4,s5 | **g** · queued s1,s2,s3,s4,s5 | **g** · queued s1,s2 |
| grounded Reflexion | **g** · missing s1,s2 | **g** · missing s1,s2 | — |
| retry_nomem | **g,s1,s2** · queued s3,s4,s5 | **g** · queued s1,s2,s3,s4,s5 | **g,s1,s2,s3** |
| ctm512 v1 | **g,s1,s2** · queued s3,s4,s5,s6,s7,s8,s9,s10 | **g,s1,s2** · queued s3,s4,s5,s6,s7,s8,s9,s10 | **g,s1** · missing s2 |
| ctm512 v2 | **g** · queued s1,s2 | — · queued g,s1,s2 | **g,s2** · running s1 · queued s3 |
| CEM v0.4 (cem4) | **g,s1,s2,s3** · queued s4,s5 | **g,s1,s2** · queued s3,s4,s5 | **g,s1** · missing s2 |
| CEM v0.4, trimming v2 | — | — | **g** · missing s1,s2 |
| CEM v0.5 (cem5) | **g,s1,s2** | **g** · queued s1,s2 | — · queued g,s1,s2 |
