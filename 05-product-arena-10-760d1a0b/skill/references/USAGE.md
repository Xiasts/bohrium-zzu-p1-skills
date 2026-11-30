# 使用与方法说明（USAGE）

## 1. 适用范围与支持输入
- **聚焦方向**：多篇科研论文（含最新双论文输入修订）实体关系图谱抽提、严格按篇溯源绑定（`source_id` + `paragraph_id` + 逐字 `quote`）、跨篇保守合并与冲突留痕、可执行子图查询与 GraphML 导出。
- **输入支持**：自动解析 `corpus-manifest.json`、`primary-material.json`、`secondary-material.json`、`secondary-publisher.xml`（JATS `<p id="...">`）、通用 `.json`/`.xml`/`.md`/`.txt`/`.docx` 语料，以及 `case.json`/`task.md` 内嵌段落。

## 2. 命令与参数参考
1. **建索多篇语料并核查来源分块**：
   ```bash
   python3 /skills/weekly-skill/scripts/kg_engine.py index /input --out /app/work/corpus_index.json
   ```
2. **执行图谱查询（≥3 个）与 GraphML 导出**：
   ```bash
   python3 /skills/weekly-skill/scripts/kg_engine.py query \
     --kg-json /app/work/kg_draft.json \
     --queries-json /app/work/queries.json \
     --out /app/work/query_results.json \
     --export-graphml /app/output/knowledge_graph.graphml
   ```
   支持查询类型：`cross_paper_contrast`、`entity_neighborhood`、`entity_pair_check`、`two_hop`（或 `path`）、`condition_filter`。
3. **跨篇污染与溯源门禁检查**：
   ```bash
   python3 /skills/weekly-skill/scripts/verify_kg.py \
     --result /app/output/result.json \
     --corpus-index /app/work/corpus_index.json \
     --case /input/case.json
   ```
   自定义 `output_contract` 场景下非阻塞放行并提示建议告警；加 `--strict` 可强制执行标准全量结构校验。
