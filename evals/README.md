# Tool Contract Evaluations

新的 [RAG与工具系统评测试版](benchmark/README.md) 提供各10条开发用例、固定知识和工具环境、参数与依赖评分、独立语义裁判入口。下面的7条原有严格契约继续保留，SQL评测见 [sql/README.md](sql/README.md)。整体分层与后续计划见[系统评测建设计划](../docs/evaluation-plan.md)。

`tool_contract_cases.json` defines expected tool-call sequences for representative after-sales requests. Personal record requests that can be answered from structured local data are expected to stop before the model, so their expected tool-call list is empty.

Run a schema-only check without calling the model:

```bash
python -m evals.run_contract_evals --dry-run
```

Run the full evaluation after configuring model credentials:

```bash
python -m evals.run_contract_evals
```

The runner writes local JSON results to `evals/results/`, which is excluded from version control.
