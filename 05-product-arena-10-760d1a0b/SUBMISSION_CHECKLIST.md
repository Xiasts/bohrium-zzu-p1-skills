# 交付自查清单（阅读15｜文献知识图谱构建 `product-arena-10-760d1a0b`）

| 维度 | 对应实现位置 | 本地核对状态 |
|---|---|---|
| Skill 本体 | `skill/SKILL.md`（覆盖两篇独立论文修订、防 DOI 串扰、防强行合并、`paragraph_id` 定位） | 已完成，合法 YAML frontmatter |
| 图谱建索/查询/导出与校验脚本 | `skill/scripts/{kg_engine,verify_kg}.py` | 已完成 |
| 使用与异常手册 | `skill/references/{USAGE,FALLBACK_PLAYBOOK}.md` | 已完成 |
| 最小调用示例 | `skill/references/EXAMPLES.md`（已标【示例】） | 已完成 |
| 本地对照自测 | `LOCAL_EVAL_REPORT.md` + `local_eval/eval_summary.json` | 已完成实测（见 `LOCAL_EVAL_REPORT.md`） |
| GitHub 公开链接 | `skill/GITHUB_URL.txt` | 已填写并推送至公开仓库（第一行目录链接、第二行 `SKILL.md`） |
