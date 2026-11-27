---
name: literature-kg-builder
description: >
  Multi-paper literature knowledge graph construction, strict per-paper provenance binding
  (source_id + JATS paragraph_id + verbatim quote), conservative cross-paper entity alignment
  with explicit non-merge conflict logging, executable graph queries (>=3), and GraphML export.
  Trigger when building literature knowledge graphs, aligning cross-paper entities/relations,
  querying evidence subgraphs, or producing /app/output/result.json from /input/case.json.
version: 1.0.0
tags: [knowledge-graph, entity-alignment, provenance, jats, graph-query]
---

# Literature KG Builder — 跨篇文献知识图谱构建与溯源查询技能

本 Skill 针对多篇科研论文知识图谱构建任务（含题面最新**两篇独立论文输入修订**），严格守住四条质量线：**抽得准（实体均出自原文）、连得对（边有方向、关系类型与适用条件）、对得齐（合并给出依据且禁止强行跨篇合并不同样本/模型/条件）、查得到回得去（每个节点与边带 `source_id` + `paragraph_id` + 原文短引，并实际执行 ≥ 3 个查询）**。

---

## 一、输入修订硬规范（严防零分陷阱）

1. **严禁跨篇元数据污染**：输入若含 `corpus-manifest.json`、`material.json`、`primary-material.json`、`secondary-material.json`（及 `secondary-publisher.xml`），根 `DOI` / `title` / `authors` 仅属于第一篇，**绝不得套用到第二篇**。
2. **禁止强行合并同名术语**：两篇论文出现相同通用方法/材料术语，不代表使用了相同的物理样品、模型实例、数据集或实验条件；必须在 `merge_decisions` 写清真合并依据，并在 `non_merge_conflicts` 记录**不得合并的冲突/不同对象**；严禁把两篇论文的不同条件数值合写成同一结论。
3. **定位用真实 `paragraph_id`**：必须保留每篇各自 `source_id`、JATS `paragraph_id` 与原文短引；不得把自建或线性化序号伪造为“原 PDF 第 1 页”。
4. **早落盘防超时**：先保存带 `status="partial"` 与全字段契约的 `/app/output/result.json`，再运行查询与门禁校验。

---

## 二、标准执行流程

### Step 0 — 读取契约与清点语料清单
读取 `/input/case.json`、`task.md` 与 `corpus-manifest.json`（核实各篇真实 `source_id`、`doi`、`title`、`authors`、`license`）。

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，以下命令直接调用 `/skills/weekly-skill/scripts/`（本地调试改用相对路径）。详细查询规范与异常处置见 `references/`。

### Step 1 — 多篇语料统一建索（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/kg_engine.py index /input --out /app/work/corpus_index.json
```
核查 `source_paragraph_counts` 确认两篇材料均已被独立编号索引，无同篇多格式误充当跨篇。

### Step 2 — 抽取图谱并分离合并决策
将实体 `nodes`、关系 `edges`（每条必须附 `evidence: [{source_id, paragraph_id, quote}]`）、`merge_decisions` 与 `non_merge_conflicts` 组装至 `/app/work/kg_draft.json`（同步先存一版 `partial` 的 `/app/output/result.json`，并严格保留 `/input/case.json` `output_contract` 的所有字段）。

### Step 3 — 执行至少 3 个真实图谱查询并导出可读图谱（1 条命令）
在 `/app/work/queries.json` 中构造 ≥ 3 个查询（含实体邻域、跨篇对比与至少 1 个边界/未建立关系查询），运行：
```bash
python3 /skills/weekly-skill/scripts/kg_engine.py query \
  --kg-json /app/work/kg_draft.json \
  --queries-json /app/work/queries.json \
  --out /app/work/query_results.json \
  --export-graphml /app/output/knowledge_graph.graphml
```
将 `executed_queries` 写入 `/app/output/result.json` 的对应字段。

### Step 4 — 跨篇污染、溯源与查询门禁校验（必跑）
```bash
python3 /skills/weekly-skill/scripts/verify_kg.py \
  --result /app/output/result.json \
  --corpus-index /app/work/corpus_index.json \
  --case /input/case.json
```
门禁自动拦截：Paper 1 根 DOI 泄露至 Paper 2、缺失 `source_id`/`paragraph_id`/`quote`、编造页码 1、断连边、引用伪造片段、少于 3 个实际查询。全部 `errors` 归零后结束。
