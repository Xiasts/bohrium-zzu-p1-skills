# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常场景 | 判定信号 | 应对策略 | 建议 `status` |
|---|---|---|---|
| **文献库为空或仅提供非结构化描述** | `literature_count == 0` | 优先检查 `case.json` 与 `task.md` 内是否暗含文献列表；若确实缺失，严禁凭记忆自造引文，在文中用 `[NEED_AUTHOR_CITATION]` 占位并在 `uncertainty` 明确列出缺失文献清单 | `partial` / `unable_to_determine` |
| **只有纯文章列表、无各篇局限描述** | `limitation` 字段均为空 | 仅基于输入实际给出的方法/条件差异概括局限，不可臆测未报道的实验缺陷；难以推导处标注需要作者补充原论文评测边界 | `partial` |
| **贡献点缺少本文实验或消融数据** | `own_evidence_count == 0` | 不得写成“实验验证显著超越 SOTA”；将对应表述改为“预期架构设计目标”并列入 `uncertainty` / 作者确认项 | `partial` |
| **相关文献结论互相矛盾** | 文献 A 与文献 B 在相同任务上结论相反 | 在同一路线组内并列两篇的前提条件（数据集、指标、样本量），如实说明矛盾条件，不替原作者主观站队 | `success` / `partial` |
| **容器输入 `case.json` 使用陌生契约字段** | `output_contract` 不含 `introduction_text` 等默认键 | 严格以 `case.json` 的 `output_contract` 键名为准构造 `result.json`，不要因为迎合默认脚本名称而改动必需字段；`intro_auditor.py audit` 会自动以 warning 模式友好通过 | `success` |
