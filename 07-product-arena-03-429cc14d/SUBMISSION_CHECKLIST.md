# 提交合规自检清单（SUBMISSION_CHECKLIST · Ch07 v4.0.0）

- 赛题 ID：`product-arena-03-429cc14d`（写作04｜参考文献与引用管理）
- 打包边界核查：
  - `skill/` 仅包含纯 UTF-8 文本文件（10 个文件：`SKILL.md` + 5 份零冗余 `references/*.md` + 4 个纯标准库 `scripts/*.py`，`<= 50` 个且远低于 `2 MB` 上限）；
  - 零 `__pycache__`、零 `.pyc`、零符号链接、零 `${SKILL_DIR}` 占位符、零明文密钥；
  - 全部脚本均基于 Python 标准库编写，容器内直接运行于 `/skills/weekly-skill/scripts/`。
- 核心能力核查：
  - `inspect_inputs.py`：契约探测 + 多格式清点 + 三路分流（`docx_targeted_edit` / `text_manuscript_sync` / `lightweight_or_embedded`）；
  - `bib_manager.py`：优先级防干扰文件筛选、多格式文献解析、Formal-First 正式版优先去重、同作者同年防误并（`2024a/2024b`）、文末参考文献区保护、`--remap-numbered` 安全开关；
  - `docx_citation_patcher.py`：run 级 `find`/`replace` 保留原上标/粗斜体样式的 OOXML 定点修补 + 可选 LibreOffice 渲染预览；
  - `audit_delivery.py`：仅对真实 JSON/契约违规返回 `exit 1`，其余质量诊断非阻塞输出警告与指标。
- 实测范围声明：
  - 本地已通过 `local_eval/run_benchmark.py` 全功能合成压测及全套 `plan_c_stress_test.py` 打包体检；
  - 官方 3 个隐藏正式案例仅运行于 Harbor 容器环境，正式得分以平台异步回执为准。
