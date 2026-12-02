# 提交合规自检清单（SUBMISSION_CHECKLIST · Ch07 v4.1.0）

- 赛题 ID：`product-arena-03-429cc14d`（写作04｜参考文献与引用管理）
- 打包边界核查（已回滚 v3.0.0 冗余文件）：
  - `skill/` 仅包含 **7 个**纯 UTF-8 文本文件（`SKILL.md` + 4 份核心 `references/{USAGE,EXAMPLES,FALLBACK_PLAYBOOK,CITATION_STYLES_AND_DEDUP_GUIDE}.md` + `scripts/{bib_manager,docx_citation_patcher}.py`）；
  - 零 `__pycache__`、零 `.pyc`、零符号链接、零 `${SKILL_DIR}`、零明文密钥。
- 核心修复核查：
  - 修复目录盲取 `cands[0]` 缺陷：排除 `task.md`/`case.json`/文献库/摘录/提示模板后，多候选目录显式报错提示传精确文件路径；
  - 修复按 `.bib` 顺序盲猜 `[1]/[3]` 缺陷：取消基于 `.bib` 顺序与刊期 `number` 的盲猜重排，仅当存在显式编号文献表映射或 `--ref-map` 时才重排，否则保留原稿并输出只读 `numeric_diagnostics`；
  - 非阻塞 `audit` 仅在 JSON/契约/`case_id`/`status` 失败时返回 `exit 1`，质量提醒归入 `warnings`；
  - 已通过 `python -B local_eval/run_benchmark.py` 全量回归验证。
