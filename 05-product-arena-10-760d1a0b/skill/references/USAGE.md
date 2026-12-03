# 使用与方法说明（USAGE）

## 1. v4.0 工作流定位：原生精读 + 轻量非阻塞核验
- **原生精读为主**：直接通读 `/input` 下 `corpus-manifest.json`、各篇 `.json`/`.xml`/`.md`/`.txt`/`.docx` 原文，分清主文献与次文献元数据、JATS `<p id="...">` 与具体实验条件。
- **智能 `material.json` 来源识别**：`kg_engine.py index` 在条目缺少 `source_id` 时会检查 `role`、`section`、`title` 与 `paragraph_id` 线索（如 `secondary`/`jats-p2`），避免盲目归为 `"primary"`；仅在无独立语料文件时才回退至 `case.json`/`task.md`。

## 2. 命令与参数参考
1. **建索多篇语料并核查来源分块**：
   ```bash
   python3 -B /skills/weekly-skill/scripts/kg_engine.py index /input --out /app/work/corpus_index.json
   ```
2. **执行图谱查询（≥3 个）与 GraphML 导出**：
   ```bash
   python3 -B /skills/weekly-skill/scripts/kg_engine.py query \
     --kg-json /app/work/kg_draft.json \
     --queries-json /app/work/queries.json \
     --out /app/work/query_results.json \
     --export-graphml /app/output/knowledge_graph.graphml
   ```
   支持查询类型：`cross_paper_contrast`、`entity_neighborhood`、`entity_pair_check`、`two_hop`（或 `path`）、`condition_filter`。
3. **跨篇污染与溯源门禁检查（默认非阻塞 + 严格防泄漏）**：
   ```bash
   python3 -B /skills/weekly-skill/scripts/verify_kg.py \
     --result /app/output/result.json \
     --corpus-index /app/work/corpus_index.json \
     --case /input/case.json
   ```
   - **默认硬拦截（`exit 1`）**：JSON/契约错误、`case_id` 不符、非法 `status`、**Paper 1 元数据（DOI/title/authors）泄漏至次文献**、以及**编造 PDF 第 1 页**；
   - **启发式诊断（默认 `warnings` exit 0，`--strict` 升级为 `errors`）**：空白/标点容错逐字引文校验、多篇覆盖率、`non_merge_conflicts`、`merge_decisions` 与 ≥3 条实跑查询。

## 3. 自定义 `output_contract` 与空白容错匹配说明
1. **自定义契约适配**：当 `/input/case.json` 指定非默认字段（如 `required: ["case_id", "status", "custom_deliverable"]`）时，严格按契约字段名输出 `/app/output/result.json`；`verify_kg.py` 在未传 `--strict` 时对缺失的默认字段仅给出 `warnings`（`exit 0`），确保不阻断交付。
2. **引文空白与标点容错**：`_norm()` 在校验逐字 `quote` 时会自动归一化弯引号/直引号、连字符/破折号（`-` / `–` / `—`）、数字小数点及百分号空格（如 `88 %` 等价于 `88%`），避免因原文排版差异产生误报。
3. **无独立文件回退边界**：仅当 `/input` 目录下不存在独立 `.json`/`.xml`/`.md`/`.txt`/`.docx` 语料文件时，`kg_engine.py index` 才会从 `case.json`（已过滤 `output_contract`/`case_id`）或 `task.md` 中抽取内嵌段落；只要存在独立语料文件，`task.md` 与 `case.json` 即严格隔离。
