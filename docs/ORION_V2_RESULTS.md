# Initial measured results

CI run: https://github.com/Dharanish1817/orion-incident-recovery/actions/runs/47303559125 (commit 2db1f85).

| Configuration | Cases | Accuracy | False positive rate | Median latency |
|---|---:|---:|---:|---:|
| Sequential specialist functions | 64 | 100% | 0% | 0.050 ms |
| LangGraph specialist orchestration | 64 | 100% | 0% | 2.524 ms |

Ten v2 regression tests passed, including the LangGraph path and approval-required API tests. These are synthetic, rule-aligned scenarios; they do not show performance on unseen production incidents. The graph overhead includes compiling a fresh graph for each invocation. No LLM-based quality result, native deployment, or real recovery is claimed. Benchmark artifacts from CI include every scenario and decision. The first legacy CI run failed because it accidentally collected v2 tests without v2 dependencies; the legacy suite is now explicitly scoped to test_policy.py.
