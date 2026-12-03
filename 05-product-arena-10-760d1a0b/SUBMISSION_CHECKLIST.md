# 交付自查清单（阅读05｜跨篇文献知识图谱构建 v4.0 `product-arena-10-760d1a0b`）

| 维度 | 对应实现位置 | 本地核对状态 |
|---|---|---|
| Skill 本体 | `skill/SKILL.md` | 已完成（v4.0.0，110 行，Native-First，`/skills/weekly-skill/scripts/...` 路径） |
| 仓库标识 | `skill/GITHUB_URL.txt` | 已保留 intact |
| 语料建索与图谱查询脚本 | `skill/scripts/kg_engine.py` | 已完成（`_infer_source_id` 识别 `secondary` 线索、JATS XML 解析、5 类图谱查询、GraphML 导出） |
| 防污染与溯源门禁脚本 | `skill/scripts/verify_kg.py` | 已完成（DOI/title/authors 泄漏与伪页码 1 严格拦截、空白/标点容错、默认非阻塞/`--strict`） |
| 本体、隔离与查询指南 | `skill/references/{ENTITY_RELATION_ONTOLOGY,CROSS_PAPER_ISOLATION_RULES,GRAPH_QUERY_PATTERNS,FAILURE_MODES_10,KG_ONTOLOGY_AND_ALIGNMENT_GUIDE}.md` | 已完成 |
| 手册与完整教学示例 | `skill/references/{USAGE,EXAMPLES,FALLBACK_PLAYBOOK,WORKED_EXAMPLE_FULL}.md` | 已完成（含【合成教学示例 / SYNTHETIC EXAMPLE】标注） |
| 本地对照自测 | `LOCAL_EVAL_REPORT.md` + `local_eval/eval_summary.json` | 已实测全部通过（`all_checks_passed: true`） |
