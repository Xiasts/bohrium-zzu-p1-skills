---
name: literature-kg-builder
description: >
  Multi-paper literature knowledge graph construction with independent per-paper edge validation,
  strict per-paper provenance binding (source_id + real JATS paragraph_id + verbatim quote with
  zero cross-paper metadata/condition leakage), conservative cross-paper entity alignment vs
  non_merge_conflicts, executable graph queries (>=3), and GraphML export.
version: 2.2.0
tags: [knowledge-graph, entity-alignment, provenance, jats, graph-query, multi-paper]
---

# Literature KG Builder — 跨篇文献知识图谱构建、防串库溯源与图谱查询技能

本 Skill 面向多篇科研文献知识图谱构建任务（含**两篇独立论文输入修订**），先原生精读 `/input` 全部材料再调用轻量脚本校准，死守四项高分硬核要求：**抽得准（实体与条件均源自原文）、连得对（单篇独立验证关系边，绝不把别篇条件串入本篇答案）、对得齐（可合并节点说明依据，不同样本/模型/温度/条件强制拆入 `non_merge_conflicts`，严禁跨篇元数据泄漏）、查得到回得去（每条节点与边带 `source_id` + 真实 `paragraph_id` + 原文短引，实跑 ≥3 个覆盖正反边界的图谱查询）**。

> **容器路径约定**：评测容器固定于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/{kg_engine,verify_kg}.py` 调用。本体词表与反污染规则见 [`references/KG_ONTOLOGY_AND_ALIGNMENT_GUIDE.md`](references/KG_ONTOLOGY_AND_ALIGNMENT_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、多篇输入反污染与单篇边验证规范

### 1. 严防失分：四项强制隔离
1. **单篇独立验证关系边（先验证单篇边，再做跨篇连接）**：建边前必须先在所属单篇论文段落内逐条核清主语、谓词、宾语、实验条件（温度/数据集/气氛/基线）与正负极性；**严禁让另一篇论文的实验条件渗入或篡改本篇专属结论**。
2. **禁止第一篇根元数据污染第二篇**：若输入含 `corpus-manifest.json`、`material.json`、`primary-material.json`、`secondary-material.json` 或 `secondary-publisher.xml`，根 `case.json` 里的 `doi`/`title`/`authors` 仅属于主文献，**严禁贴到次文献节点/边证据上**。每篇来源严格对齐各自 `source_id`。
3. **禁止编造“原 PDF 第 1 页”位置**：必须直接使用语料中真实的 `source_id`、JATS `paragraph_id`（如 `jats-p2-sec2-1`）及逐字短引 `quote`，不得捏造线性化 `pdf_page: 1`。
4. **禁止强行并表异质实体（同名术语 ≠ 同实验对象）**：两篇出现同一通用方法名（如 `"Graph Neural Network"` 或 `"Catalyst-X"`）但训练集、温度、样品编号或架构条件不同时，**只能共享方法族概念或各自建实例节点**，并在 `non_merge_conflicts` 明示不合并原因。

### 2. 图谱本体推荐字段
- **节点**：`node_id`, `label`, `entity_type`（`MethodFamily | ModelInstance | Material | Dataset | Metric | Phenomenon`）, `aliases`, `evidence: [{source_id, paragraph_id, quote}]`。
- **边**：`edge_id`, `source`, `relation`, `target`, `conditions`（温度/数据集/气氛/基线，绑定单篇出处）, `polarity`（`positive | negative | neutral`）, `evidence: [{source_id, paragraph_id, quote}]`。

---

## 二、四步高效闭环（预算 64 req / 900s）

### Step 0 — 原生通读 `/input` 与契约锁定
先直接读取 `/input/case.json`、`task.md` 及 `/input/corpus-manifest.json`（若存在），锁定 `case_id`、每篇独立元数据（`source_id`/`doi`/`title`/`authors`）与 **`output_contract` 全字段名**（若使用自定义字段名，严格以 `case.json` 契约为准）。

### Step 1 — 轻量多格式建索与篇幅核对（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/kg_engine.py index /input --out /app/work/corpus_index.json
```
核查 `source_paragraph_counts` 确认各篇均已独立索引且无同篇重复充数（如无独立文件才会回退至内嵌语料）。

### Step 2 — 单篇验边、图谱落盘与实跑 ≥3 个查询
基于精读结果组装 `/app/work/kg_draft.json`（先写出含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json`），在 `/app/work/queries.json` 中设计 ≥3 个多样查询（**跨篇对比 `cross_paper_contrast`、局部邻域 `entity_neighborhood`、否定/边界验证 `entity_pair_check` 或 `two_hop`/`condition_filter`**）：
```bash
python3 -B /skills/weekly-skill/scripts/kg_engine.py query \
  --kg-json /app/work/kg_draft.json \
  --queries-json /app/work/queries.json \
  --out /app/work/query_results.json \
  --export-graphml /app/output/knowledge_graph.graphml
```
将返回的真实 `query_results.json` 并入 `/app/output/result.json`（如实保留 `not_established_in_graph`，绝不篡改为 `found`；输出纯净图谱与结论，不写多余自夸比较节）。

### Step 3 — 跨篇污染、JATS 溯源与查询门禁验证（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/verify_kg.py \
  --result /app/output/result.json \
  --corpus-index /app/work/corpus_index.json \
  --case /input/case.json
```
门禁检查：Paper 1 元数据零泄漏、零伪造页码 1、全节点/边原文精准定位（空格/破折号容错）、无孤立/断端边、≥3 个查询及完整 `output_contract`。确认全部 `errors` 归零后定稿结束。
