---
name: literature-kg-builder
description: >
  Multi-paper literature knowledge graph skill (v4.0). Guides native reading of genuine /input
  papers FIRST (strictly isolating task.md/case.json from material extraction when corpus files
  exist), enforces independent per-paper provenance binding (source_id + JATS paragraph_id +
  verbatim quote with zero Paper-1 DOI/title/authors leakage), conservative cross-paper alignment
  vs non_merge_conflicts, >=3 real executable graph queries, and GraphML export.
version: 4.0.0
tags: [knowledge-graph, entity-alignment, provenance, jats, graph-query, multi-paper]
---

# Literature KG Builder (v4.0) — 原生精读、跨篇防串库与可查询图谱构建技能

本 Skill 采用 **Native-First（原生直读优先）+ 轻量校验闭环** 范式：先由模型直接精读 `/input` 全部真实论文材料（`corpus-manifest.json`、`primary/secondary` JSON、JATS `.xml`、`.md/.txt/.docx`），厘清每篇独立元数据与实验语境，再调用 `/skills/weekly-skill/scripts/{kg_engine,verify_kg}.py` 建索、执行 ≥3 条真实图谱查询并做防污染验证。

> **容器路径约定**：评测容器固定挂载于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/{kg_engine,verify_kg}.py` 调用。全套参考指南位于 `references/`（9 份）：
> - 本体与对齐：[`ENTITY_RELATION_ONTOLOGY.md`](references/ENTITY_RELATION_ONTOLOGY.md)、[`CROSS_PAPER_ISOLATION_RULES.md`](references/CROSS_PAPER_ISOLATION_RULES.md)、[`KG_ONTOLOGY_AND_ALIGNMENT_GUIDE.md`](references/KG_ONTOLOGY_AND_ALIGNMENT_GUIDE.md)
> - 查询与防错：[`GRAPH_QUERY_PATTERNS.md`](references/GRAPH_QUERY_PATTERNS.md)、[`FAILURE_MODES_10.md`](references/FAILURE_MODES_10.md)、[`WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)
> - 操作手册：[`USAGE.md`](references/USAGE.md)、[`EXAMPLES.md`](references/EXAMPLES.md)、[`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)

---

## 一、核心原则与三项防零分隔离铁律

1. **原生直读优先（Native-First Reading）**：先列出并逐篇通读 `/input` 全部论文材料与 `corpus-manifest.json`，明确每份文件的 `source_id`、`doi`、`title`、`authors`、JATS `<p id="...">` 段落编号及适用实验条件；切忌未读原文就直接合并同名实体。
2. **提示词与契约隔离（Prompt & Contract Separation）**：`case.json` 仅用于提取 `case_id`、`output_contract` 及主文献根元数据；当 `/input` 存在独立文献文件时，**严禁**把 `task.md` 或 `case.json` 说明文字当作文献段落或跨篇证据（仅当零独立语料时允许回退）。
3. **禁止第一篇根元数据污染第二篇（Zero Metadata Leakage）**：
   - 根 `case.json` 中的 `doi`/`title`/`authors` 仅归属主文献（`primary`）；**严禁贴到次文献（`secondary`）或其它来源的节点/边 `evidence` 上**！
   - 若 `material.json` 条目未写 `source_id`，必须结合 `role`、`section`、`paragraph_id`（如 `jats-p2-*`）诚实识别所属文献，绝不盲目硬塞 `"primary"`。
4. **禁止编造“原 PDF 第 1 页”位置**：必须直接使用语料中真实的 `source_id` 与 JATS `paragraph_id`（如 `jats-p2-sec2-1`）及逐字短引 `quote`，严禁虚构 `pdf_page: 1` 或 `第 1 页`。
5. **保守跨篇对齐 vs 强制分离（`non_merge_conflicts`）**：
   - 同名术语 ≠ 同实验对象！两篇论文均出现 `GNN` 或 `Cu catalyst` 时，仅抽象方法族可建共享 `MethodFamily` 节点（`merge_decisions`），而不同训练集、权重、样品编号、温度/条件下的具体模型或样品**必须拆分为独立节点**并在 `non_merge_conflicts` 写明不合并依据，绝不把两篇条件拼成伪边！
6. **纯净结构化与正文交付**：严禁在摘要、说明或 `uncertainty` 文本中夹带“修改前后对比（Before vs After）”或“Skill Gain”元评价块。

---

## 二、图谱本体与单篇边独立校验规范（详规见 `references/ENTITY_RELATION_ONTOLOGY.md`）

- **节点必填**：`node_id`、`label`、`entity_type`（`MethodFamily | ModelInstance | Material | Dataset | Condition | Metric | Phenomenon`）、`aliases`、`evidence: [{source_id, paragraph_id, quote}]`。
- **有向边必填**：`edge_id`、`source`、`relation`、`target`、`conditions`（温度/数据集/气氛/基线预算）、`polarity`（`positive | negative | neutral`）、`evidence: [{source_id, paragraph_id, quote}]`。
- **单篇条件独立校验（Zero Unrelated Condition Leakage）**：
  - 每条边的 `conditions` 与定量数值必须 **100% 源自同一 `source_id` 段落原文**；
  - 回答或构图针对 Paper 1 时绝不混入 Paper 2 的温度/样品，针对 Paper 2 时绝不混入 Paper 1 的指标或测试集。

---

## 三、标准执行流程（预算 64 req / 900s，4 步闭环）

### Step 0 — 读取契约与盘点多篇来源元数据
读取 `/input/case.json`（锁 `case_id` 与 `output_contract` 全字段名）、`task.md`（锁任务要求）与 `/input/corpus-manifest.json`（锁各篇独立 `source_id`/`doi`/`title`/`authors`/`license`）。
- 若题目使用自定义 `output_contract`（如 `custom_deliverable`），严格按契约字段输出，不强行塞入未定义键；
- 若使用默认结构，确保以下 8 个核心键齐全：`case_id`、`status`、`knowledge_graph`、`merge_decisions`、`non_merge_conflicts`、`executed_queries`、`uncertainty`、`change_log`。

### Step 1 — 原生精读 + 多格式语料建索（1 条命令）
1. 逐一通读 `/input` 真实文献文件（`.json`/`.xml`/`.md`/`.txt`/`.docx`），核对每条实验结果所属的 `source_id`、温度/数据集条件与真实 `paragraph_id`；
2. 运行建索脚本核对篇幅分布与元数据边界：
```bash
python3 -B /skills/weekly-skill/scripts/kg_engine.py index /input --out /app/work/corpus_index.json
```
核查 `source_paragraph_counts` 确认各篇均独立索引（如 `primary` 与 `secondary` 均有真实段落，无同篇重复充数，且 `material.json` 缺 `source_id` 时未被错误强行归为 `"primary"`）。

### Step 2 — 构图、执行 ≥3 个真实图谱查询并导出 GraphML
1. 基于原生精读与 `corpus_index.json` 编写 `/app/work/kg_draft.json`（含 `nodes`、`edges`、`merge_decisions`、`non_merge_conflicts`），并先将含 `status="partial"` 的 `/app/output/result.json` 落盘；
2. 逐条核对单篇边独立性：确认每条边仅挂载同一 `source_id` 原文中的条件、数值与引文，绝不跨篇拼接条件；
3. 在 `/app/work/queries.json` 设计至少 3 个真实查询（覆盖：`cross_paper_contrast` 跨篇对比、`entity_neighborhood` 局部邻域、以及至少 1 个无直接证据的边界否定查询 `entity_pair_check` 或 `two_hop`/`condition_filter`）：
```bash
python3 -B /skills/weekly-skill/scripts/kg_engine.py query \
  --kg-json /app/work/kg_draft.json \
  --queries-json /app/work/queries.json \
  --out /app/work/query_results.json \
  --export-graphml /app/output/knowledge_graph.graphml
```
将返回的真实 `query_results.json` 填入 `/app/output/result.json` 的 `executed_queries`（如实保留 `not_established_in_graph`，绝不篡改为 `found`）。

### Step 3 — 跨篇防污染、逐字溯源与契约核验（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/verify_kg.py \
  --result /app/output/result.json \
  --corpus-index /app/work/corpus_index.json \
  --case /input/case.json
```
- **严格拦截（默认即 `exit 1`）**：JSON 损坏、`case_id` 不符、缺 `output_contract` 必需字段、非法 `status`、**Paper 1 元数据（DOI/title/authors）泄漏至次文献**、以及**编造 PDF 第 1 页**；
- **启发式核查（默认 `warnings` / `--strict` 升级为 `errors`）**：空白/标点容错逐字引用对齐、`non_merge_conflicts` 与 `merge_decisions` 完整性、≥3 条实跑查询、多篇覆盖率。核清所有错误与告警后交付终版；若仅存在单篇语料或某参数缺失，诚实保持 `status="partial"`。

---

## 四、高频反模式即时拦截 & 交付七项核对

| 常见错误 | 即时拦截规则 |
|---|---|
| 次文献挂上 Paper 1 `doi`/`title`/`authors` | 严格隔离根 `case.json` 元数据，仅归属 `primary` |
| JATS 语料补填 `"pdf_page": 1` | 仅填真实 `paragraph_id` 与逐字 `quote`，0 编造页码 |
| 同名模型/催化剂直接并成一条边 | 仅抽象 `MethodFamily` 合并，实例拆点记入 `non_merge_conflicts` |
| 边界查询无连边却硬改 `"found"` | 保留 `kg_engine.py query` 实跑 `not_established_in_graph` |
| 缺第二篇却用同篇副本凑数 | 诚实标 `status="partial"` 并在 `uncertainty` 说明单篇局限 |

**交付自检**：① 次文献 0 泄漏 Paper 1 元数据；② 全节点/边带真实 `(source_id, paragraph_id, quote)`；③ 边条件 100% 同源无串篇；④ `non_merge_conflicts` 清晰完整；⑤ `executed_queries` ≥3 且含否定边界校验；⑥ 同步导出 `/app/output/knowledge_graph.graphml` 与 `/app/output/result.json`；⑦ 缺口诚实标 `partial`。

---

## 五、多格式语料原生阅读路由（Native Reading Checklist）

| `/input` 常见文件形态 | 原生精读要点 | `source_id` 与段落定位 |
|---|---|---|
| `corpus-manifest.json` | 锁定每篇独立 `doi`、`title`、`authors`、`license` | 绑定后续各来源元数据边界 |
| `primary-material.json` / `secondary-material.json` | 逐段提取实体、机制、数值、实验条件与局限 | 保留 JSON 内 `paragraph_id` / `p_001` |
| `material.json`（无 `source_id` 混合条目） | 核查 `role`、`section`、`jats-p2` 前缀防强归 `"primary"` | 诚实分流 `primary` vs `secondary` |
| `secondary-publisher.xml`（JATS XML） | 提取 `<sec><title>` 上下文与 `<p id="...">` | 保留原生 `<p id>`，严禁填 `pdf_page: 1` |
| `.docx` / `.md` / `.txt`（多文件或单篇退化） | 核查是否真属两篇独立论文，防同篇多格式充数 | 单篇多副本时标 `status="partial"` |
