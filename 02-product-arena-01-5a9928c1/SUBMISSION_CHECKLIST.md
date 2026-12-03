# 交付自查清单（阅读02｜科研文献精准翻译 v4.0 `product-arena-01-5a9928c1`）

| 维度 | 对应实现位置 | 本地核对状态 |
|---|---|---|
| Skill 本体 | `skill/SKILL.md` | 已完成（v4.0.0，111 行，Native-First，`/skills/weekly-skill/scripts/...` 路径） |
| 仓库标识 | `skill/GITHUB_URL.txt` | 已保留 intact |
| 版面切段与抽词脚本 | `skill/scripts/segment_document.py` | 已完成（`.pdf/.docx/.md/.txt/.tex/.json`、提示词隔离与空目录 `case.json` 回退） |
| 非阻塞一致性校验脚本 | `skill/scripts/verify_translation.py` | 已完成（默认非阻塞 exit 0 / 契约错误 exit 1 / `--strict` 拦截术语与事实对齐） |
| 句法、术语与防错指南 | `skill/references/{SYNTAX_AND_NEGATION_RULES,TERMINOLOGY_AND_NOTATION_GUIDE,ACADEMIC_TRANSLATION_STYLE_GUIDE,FAILURE_MODES_10}.md` | 已完成 |
| 手册与完整教学示例 | `skill/references/{USAGE,EXAMPLES,FALLBACK_PLAYBOOK,WORKED_EXAMPLE_FULL}.md` | 已完成（含【合成教学示例 / SYNTHETIC EXAMPLE】标注） |
| 本地对照自测 | `LOCAL_EVAL_REPORT.md` + `local_eval/eval_summary.json` | 已实测全部通过（`all_checks_passed: true`） |
