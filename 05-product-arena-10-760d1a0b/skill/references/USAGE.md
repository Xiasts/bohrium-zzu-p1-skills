# 使用与方法说明（USAGE）

## 1. 适用范围与输入隔离规范
- **聚焦方向**：多篇科研文献知识图谱构建、保守实体对齐（含不合并冲突记录）、JATS/JSON 双篇独立溯源与可执行图谱查询（导出 GraphML）。
- **支持格式**：`/input` 目录下的 `corpus-manifest.json`、`material.json`、`primary-material.json`、`secondary-material.json` 与 `secondary-publisher.xml`（内置真实 JATS `<sec>`/`<p>` XML 解析），同时支持单篇独立 JSON / TXT 材料。
- **铁律**：第一篇的根 `DOI`/`title`/`authors` 仅归属第一篇，绝不得套用到第二篇；所有定位必须引用各自真实 `source_id` 与 JATS `paragraph_id`（严禁伪造第 1 页）。

## 2. 三步确定性工作流
1. **多篇独立建索**：
   ```bash
   python3 /skills/weekly-skill/scripts/kg_engine.py index /input --out /app/work/corpus_index.json
   ```
   核查每篇各自段落数（`source_paragraph_counts`），确认两篇语料均真实可回溯。
2. **汇编图谱并执行 ≥3 个真实查询与 GraphML 导出**：
   ```bash
   python3 /skills/weekly-skill/scripts/kg_engine.py query \
     --kg-json /app/work/kg_draft.json \
     --queries-json /app/work/queries.json \
     --out /app/work/query_results.json \
     --export-graphml /app/output/knowledge_graph.graphml
   ```
   至少包含实体邻域查询、跨篇对比查询与 1 条“图谱未建立联系（`not_established_in_graph`）”反例查询。
3. **防污染与溯源门禁检验**：
   ```bash
   python3 /skills/weekly-skill/scripts/verify_kg.py \
     --result /app/output/result.json \
     --corpus-index /app/work/corpus_index.json \
     --case /input/case.json
   ```
   门禁确认零跨篇 DOI/title/authors 污染、零伪造页码、齐备 `merge_decisions` 与 `non_merge_conflicts` 后完成。
