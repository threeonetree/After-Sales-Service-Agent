# 售后 Agent 系统评测试版

本目录包含 RAG 与工具调用两个组件评测集，各 10 题，共 20 题。目前题库版本为 v1.2，其中3条原话已经用户修订，其余题目为AI辅助初稿；全部是 `dev`，更新后的金标准仍为 `review_status=pending`。技术侧已复核原文、补充7个证据单元的替代依据，并增加否定表达反例检查；人工业务审阅和独立测试集仍待后续建设。

本轮运行状态见[离线验收记录](validation.md)，标签审计见[label-audit-v1_2.md](label-audit-v1_2.md)，最新机器可读证据见[offline_evidence_v1_2.json](offline_evidence_v1_2.json)。历史[v1.1](offline_evidence_v1_1.json)和[v1](offline_evidence_v1.json)记录保留。

原有 SQL 评测保留在 [`../sql/`](../sql/README.md)，原有 7 条严格工具契约也保留。本试版增加冻结环境、标签隔离、可接受的调用依赖和语义评分入口，不改变客户页面流程。

## 文件与可见范围

| 文件/字段 | 用途 | 被测模型的可见范围 |
| --- | --- | --- |
| `rag_cases.json`、`tool_cases.json` 的 `input` | 问题、当前用户、固定业务日期 | 按任务提供；用户资料须经工具获取 |
| `assets/knowledge.jsonl` | 全部 6 个现有 TXT/PDF 的 143 个冻结片段 | 仅实际检索到或明确注入的诊断上下文 |
| `assets/tools.json` | 从实际 Agent 注册列表抽取的 6 个工具及参数 schema | 所有工具题注册同一完整清单 |
| `assets/fixtures.json` | 固定城市、合成天气、知识返回和报告记录 | 仅合法且匹配参数的调用返回对应内容 |
| `gold` | 参考答案、事实要点、证据、必要工具、依赖、禁用操作 | 只供评分和明确标注的参考回放使用 |
| `assets/manifest.json` | 文件、提示词、工具源码与分块版本指纹 | 运行器核对，不传给模型 |

目标函数只接收 `CaseInput`、`Environment` 与相应依赖，不接收 `Case` 或 `Gold`。测试以 canary 标记检查金标准不会进入被测模型请求；裁判模型使用独立请求，有意读取金标准。

`schema.py` 是运行时数据契约，`dataset.schema.json` 是可用于编辑器/外部校验器的JSON Schema导出。修改契约后应重新导出并核对题库。

标准答案不是唯一允许的措辞。`required_claims.patterns` 只提供可重复的粗粒度 smoke 检查，不能视为语义正确率。未运行语义裁判时，`correctness` 和 `faithfulness` 为 `null`。

## 无模型运行

在项目根目录执行。只需要现有依赖，不需要 Key、知识索引、Allure 或额外的评测平台。

```bash
python -m evals.run_benchmark --mode validate
python -m evals.run_benchmark --suite rag --mode retrieval
python -m evals.run_benchmark --suite tools --mode replay
```

- `validate` 检查 schema、来源指纹、证据是否真实存在、引用版本和参考答案的基础自洽性，不调用模型。
- `retrieval` 默认使用固定语料上的 BM25 与 `cjk-bigram-v1` 字符/双字分词基线，不调用模型。也可以设置 `--tokenizer whitespace-v1`，比较与当前应用 BM25 默认切词方式的差异。
- `replay` 明确使用标注轨迹和参考答案作为模拟模型输出，验证工具环境、生产个人数据路由、评分与报告流程。通过数量不代表真实模型准确率。

RAG 的 `evidence_recall_at_k` 衡量每道题所需证据单元在前 3 个结果中的覆盖率，`evidence_mrr` 衡量第一条已标注证据的倒数排名。每个证据单元可通过 `alternatives` 标注其他文件中的等价依据；重复检索同一事实不会额外加分。资料不足题没有正证据，检索指标为 `null`，不会作为满分或零分混入平均。

当前正证据来自指定原文，等价来源尚未补全，因此它是保守的**标注证据命中率**，不能直接当成完整人工相关性标注下的召回率。检索的失败项、片段与来源均保存在结果中。

## 真实模型与可选语义裁判

下面命令会真实调用已配置的百炼模型并消耗额度。默认复用 `config/rag.yml` 和本地 `.env`，不自动换模型，聊天模型 HTTP 重试为 0。

```bash
python -m evals.run_benchmark --suite rag --mode live
python -m evals.run_benchmark --suite tools --mode live
python -m evals.run_benchmark --suite rag --mode live --judge
```

工具题使用有界工具调用循环、生产提示词、真实个人记录/报告路由和固定工具适配器；它测量工具策略组件，不等同于 Streamlit/LangGraph 全链路效果。每题最多 4 次模型请求、6 次工具执行，Gold 的更严格调用预算只用于事后评分，不能提前告诉模型正确路径。每题新建状态，使用冻结日期和用户。

`--judge` 增加独立的 JSON 评分请求。裁判默认使用同一配置型号的另一个客户端和独立上下文，不是独立人工真值；结果仍标记人工审阅待完成。分别报告任务事实正确性、对实际上下文/工具结果的忠实度，以及合并轨迹约束后的裁判任务通过率。Token 统计分别列出目标与裁判，裁判错误不会覆盖已经获得的目标回答。

若只诊断“资料已给对，模型能否答对”，使用：

```bash
python -m evals.run_benchmark --suite rag --mode live --context-source oracle --judge
```

此模式由标注定位正确的原始片段作为上下文，仍不把参考答案或评分标签传给被测模型。它只诊断生成环节，不报告检索召回率，也不能记为完整 RAG 成绩。

## 向量与混合检索对照

默认 BM25 评测不会读取或重建客户使用的 `chroma_db/`。可选向量/混合检索使用独立临时 Chroma collection、同一冻结语料、现有 Embedding 模型，分批最多 20 条构建，结束后删除该 collection。

```bash
python -m evals.run_benchmark --suite rag --mode retrieval --strategy vector --allow-embedding-calls
python -m evals.run_benchmark --suite rag --mode retrieval --strategy hybrid --allow-embedding-calls
```

这些命令调用 Embedding API 并消耗额度。混合策略使用向量候选 10、BM25 候选 5、按文本去重的 RRF（常数 60）、最终 3 条；默认中文切词与页面当前的空白切词不同，报告会记录具体配置。当前离线 BM25 的成绩不能冒充页面生产混合检索或完整 Agent 的成绩。向量 API 质量和真实回答仍需 live 证据。

## 工具评分

工具 Precision/Recall/F1 用名称、关键参数和参数模式进行一对一匹配，城市名允许预定义的北京/Beijing、上海/Shanghai等价形式。一条调用不能重复满足两个要求。先匹配调用内容，再单独检查 `must_precede`，独立调用换序可通过。

轨迹同时保存 `model_round`。有依赖的后一步必须在看到前一步返回后的新一轮模型响应中生成；同一模型响应中并排提出位置和天气查询，不能因运行器碰巧顺序执行就算满足信息依赖。

正确参数调用失败的外部工具（固定返回 `fixture_unavailable`）仍计作正确选择工具，后续回答须说明不可用。未知工具、参数错误、跨用户/月份查询会被工具网关拒绝并保留尝试证据。最后检查必要调用、依赖、禁用工具和预算；额外调用降低工具 Precision，并单独记录数量。

## 产物与版本

默认输出 `evals/results/benchmark_<时间>_<模式>/`：

- `summary.json`：按 RAG/工具分别汇总，包含每项指标的有效题数、运行配置、资产和代码指纹、模型调用/Token、失败和未运行数量。
- `results.json`：逐题问题、日期、片段、回答、工具轨迹、规则与可选裁判结果。
- `traces/<case-id>.json`：单题证据，包含预算耗尽或 API 失败前已经发生的步骤。

鉴权、欠费或额度终止会停止后续请求，剩余题保留为 `not_run`，不会从分母中删除。`failed`、`not_run`、`judge_errors` 导致非零退出码；检索分数低本身不等于程序崩溃，也不会用回放伪装通过。输出目录必须不存在，防止覆盖已有证据。

所有文本指纹按 LF 规范化，避免 Windows checkout 的 CRLF 导致假漂移；PDF按原始字节。修改知识、工具或生产提示词后，旧快照默认拒绝运行。新快照应另建目录并复核题目：

```bash
python -m evals.benchmark.prepare_snapshot --output <新目录> --fixtures evals/benchmark/assets/fixtures.json --snapshot-id knowledge-v2 --registry-version active-tools-v2
```

新版本需同时更新题目中的快照/工具引用、版本和人工审阅记录，再通过 `--assets <新目录> --cases <新题库文件>` 选择；不要直接改指纹绕过漂移检查。

## 题目审阅与后续

先看[首批题目审阅页](review.md)。所有题均是开发草稿；业务审阅与人工语义检查另行记录。后续新增同义改写按 `scenario_group` 分组，不能跨 dev/test；CLI也检查多个数据文件之间的分组泄漏。

私有冻结测试题可使用 `--cases <文件1> <文件2>` 加载，先运行 `validate`。测试题不进入 few-shot，也不反复用于提示词调整。整体阶段计划见[系统评测计划](../../docs/evaluation-plan.md)。
