# 提交合规自检清单（SUBMISSION_CHECKLIST · Ch07 v4.0.0）

- 赛题 ID：`product-arena-03-429cc14d`（写作04｜参考文献与引用管理）
- 打包边界核查：
  - `skill/` 包含 **11 个**纯 UTF-8 文本文件（`SKILL.md` v4.0.0 + 8 份参考手册 `references/*.md` + `scripts/{bib_manager,docx_citation_patcher}.py`）；
  - 零 `__pycache__`、零 `.pyc`、零符号链接、零 `${SKILL_DIR}`、零未展开 `<PLACEHOLDER>`、零明文密钥。
- 核心修复核查：
  - **彻底移除多文件目录 `ValueError` 崩溃**：`bib_manager.py` 传入目录时排除 `task.md`/`case.json`/文献库/摘录/README/提示模板后，确定性优先选定主稿（`.docx`/`.tex`/`.md`/`.txt`）并记录 `selected_manuscript` 与 `other_manuscript_candidates`；仅在无独立文件时回退内嵌文本；
  - **绝不按 `.bib` 顺序盲猜 `[1]/[3]`**：无明确编号参考文献表或 `--ref-map` 时保留原稿并输出只读 `numeric_diagnostics`；
  - **论断同段挂载与不可变摘录核验**：`CLAIM_PLACEMENT_AND_EXCERPTS.md`、`CITATION_STYLE_RULES.md`、`FAILURE_MODES_10.md`、`WORKED_EXAMPLE_FULL.md`（标明【合成教学示例】）齐备；
  - **非阻塞 `audit`**：仅在 JSON/契约/`case_id`/`status` 失败时返回 `exit 1`，质量提醒归入 `warnings`。
