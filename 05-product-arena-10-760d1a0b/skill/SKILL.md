---
name: literature-kg-builder
description: >
  Multi-paper literature knowledge graph construction with typed ontology (nodes, directional typed
  edges with experimental conditions and polarity), strict per-paper provenance binding
  (source_id + real JATS paragraph_id + verbatim quote with zero cross-paper metadata leakage),
  conservative cross-paper entity alignment vs explicit non-merge conflict logging, executable
  graph queries (>=3 incl. neighborhood, cross-paper contrast, 2-hop/boundary checks), and GraphML export.
version: 2.0.0
tags: [knowledge-graph, entity-alignment, provenance, jats, graph-query, multi-paper]
---

# Literature KG Builder — 跨篇文献知识图谱构建、防串库溯源与图谱查询技能

本 Skill 面向多篇科研文献知识图谱构建任务（含**两篇独立论文输入修订**），死守四项高分硬核要求：**抽得准（实体与条件均源自原文）、连得对（有向关系边携带适用条件与正负极性）、对得齐（可合并节点说明同义依据，不同样本/模型/温度/条件强制分离记录 `non_merge_conflicts`，严禁跨篇元数据泄漏）、查得到回得去（每条节点与边带 `source_id` + 真实 `paragraph_id` + 原文短引，并实跑 ≥3 个覆盖正反边界的图谱查询）**。

> **容器路径约定**：评测容器固定于 `/skills/weekly-skill`，脚本通过 `python3 /skills/weekly-skill/scripts/{kg_engine,verify_kg}.py` 调用。本体词表与反污染对齐规则见 [`references/KG_ONTOLOGY_AND_ALIGNMENT_GUIDE.md`](references/KG_ONTOLOGY_AND_ALIGNMENT_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、多篇输入反污染与图谱设计核心规范

### 1. 严防零分陷阱：三项强制隔离
1. **禁止第一篇根元数据污染第二篇**：若输入含 `corpus-manifest.json`、`material.json`、`primary-material.json`、`secondary-material.json` 或 `secondary-publisher.xml`，根 `case.json` 里的 `doi` / `title` / `authors` 仅属于主文献，**严禁贴到次文献节点/边证据上**。每篇来源必须在 `evidence` 中严格对齐所属文献的 `source_id` 与真实元数据。
2. **禁止编造“原 PDF 第 1 页”位置**：必须直接使用语料中真实的 `source_id` 与 JATS `paragraph_id`（如 `jats-p2-sec2-1`）及逐字短引 `quote`，不得捏造线性化 `pdf_page: 1`。
3. **禁止强行并表异质实体（同名术语 ≠ 同实验对象）**：即使两篇论文都出现 `"Graph Neural Network"` 或 `"Catalyst-X"`，只要训练集、温度、样品编号或模型架构条件不同，只能共享**方法族概念节点**，而物理样品与具体训练模型实例**必须分离**并在 `non_merge_conflicts` 写明不合并原因，严禁把两篇条件与数值拼成一条伪边！

### 2. 图谱本体与边界标注规范
- **节点推荐字段**：`node_id`, `label`, `entity_type`（如 `MethodFamily | ModelInstance | Material | Dataset | Metric | Phenomenon`）, `aliases`, `evidence: [{source_id, paragraph_id, quote}]`。
- **边推荐字段**：`edge_id`, `source`, `relation`, `target`, `conditions`（温度/数据集/气氛/基线）, `polarity`（`positive | negative | neutral`）, `evidence: [{source_id, paragraph_id, quote}]`。

---

## 二、标准执行流程（预算 64 req / 900s，先落盘后核验）

### Step 0 — 读取契约与盘点多篇来源元数据
读取 `/input/case.json`、`task.md` 与 `/input/corpus-manifest.json`（若存在），锁定 `case_id`、各篇独立的 `source_id`/`doi`/`title`/`authors`/`license`，以及 `output_contract` 全部必需字段名。

### Step 1 — 多格式语料建索与篇幅核对（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/kg_engine.py index /input --out /app/work/corpus_index.json
```
脚本支持 `corpus-manifest.json`、`primary/secondary` JSON、JATS `.xml`（保留原始 `<p id="...">`）、`.md/.txt/.docx` 及 `case.json`/`task.md` 内嵌段落。核查 `source_paragraph_counts` 确认各篇均已独立索引且无同篇重复充数。

### Step 2 — 构建图谱草案、分离合并决策并先存盘
基于 `corpus_index.json` 构造节点、有向带条件边、`merge_decisions` 与 `non_merge_conflicts`，写入 `/app/work/kg_draft.json`；同步按 `output_contract` 先保存 `status="partial"` 的 `/app/output/result.json`。

### Step 3 — 执行至少 3 个真实图谱查询 + 导出可读 GraphML（1 条命令）
在 `/app/work/queries.json` 中设计至少 3 个多样查询（必须包含：**跨篇对比 `cross_paper_contrast`、局部邻域 `entity_neighborhood`、以及至少 1 个无直接证据的否定/边界校验 `entity_pair_check` 或 `two_hop`/`condition_filter`**）：
```bash
python3 /skills/weekly-skill/scripts/kg_engine.py query \
  --kg-json /app/work/kg_draft.json \
  --queries-json /app/work/queries.json \
  --out /app/work/query_results.json \
  --export-graphml /app/output/knowledge_graph.graphml
```
将返回的真实 `query_results.json` 并入 `/app/output/result.json` 的 `executed_queries`（如实保留 `not_established_in_graph`，绝不篡改为 `found`）。

### Step 4 — 跨篇污染、JATS 溯源与查询门禁验证（1 条命令收尾）
```bash
python3 /skills/weekly-skill/scripts/verify_kg.py \
  --result /app/output/result.json \
  --corpus-index /app/work/corpus_index.json \
  --case /input/case.json
```
门禁检查：Paper 1 元数据零泄漏、零伪造页码 1、全节点/边在 `corpus_index` 中原文精准定位、无孤立或断端边、至少 3 个真实执行查询及完整 `output_contract`。全部 `errors` 归零后确认最终 `status` 收尾。
