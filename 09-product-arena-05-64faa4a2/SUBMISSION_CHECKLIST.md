# 交付自查清单（写作09｜方法与实验章节写作 `product-arena-05-64faa4a2`）

| 维度 | 对应实现位置 | 本地核对状态 |
|---|---|---|
| Skill 本体 | `skill/SKILL.md` | 已完成（74 行，合法 YAML frontmatter，`/skills/weekly-skill/scripts/...` 路径） |
| 实验事实抽取与一致性审计脚本 | `skill/scripts/methods_auditor.py` | 已完成（排除 `task.md`/`case.json`、覆盖/冲突分离、跨基线隔离、Path C `partial`、非阻塞审计） |
| 模板与正反示例 | `skill/references/{METHODS_REPRO_TEMPLATES,USAGE,EXAMPLES,FALLBACK_PLAYBOOK}.md` | 已完成（六要素模板、Path A/B/C、Good/Bad 示例） |
| 本地对照自测 | `LOCAL_EVAL_REPORT.md` + `local_eval/eval_summary.json` | 已实测全部通过（`all_checks_passed: true`） |
