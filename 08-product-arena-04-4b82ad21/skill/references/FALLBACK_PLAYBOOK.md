# 异常处置速查表（FALLBACK_PLAYBOOK）

> 详细 8 类故障模式与处理步骤见 [`FAILURE_MODES_AND_THIN_CASES.md`](FAILURE_MODES_AND_THIN_CASES.md)。

| 异常场景 | 判定信号 | 应对策略 | 建议 `status` |
|---|---|---|---|
| **文献库为空或未提供引用清单** | `literature_count == 0` 且原生精读无文献 | **严禁从 `task.md`/`case.json` 硬凑或凭记忆编造 `[R99]`**；在文中缺失文献位置标注 `[NEED_AUTHOR_CITATION]`，并在 `uncertainty` 列出需作者补充的文献主题 | `partial` / `unable_to_determine` |
| **只有文献列表、缺各篇局限描述** | `limitation` 字段均为空 | 仅依据原生阅读所见的真实方法假设差异概括局限，不可臆测未报道的实验缺陷；难以推导处注明需要作者补充评测边界 | `partial` |
| **缺少本文实证或消融指标** | `own_evidence_count == 0` | **`contributions` 绝对不可为空**！保留聚焦的方法论/架构贡献条目，并在 `evidence_ids` 与 `evidence_table` 中显式填写 `[AUTHOR CHECK]` 占位符，同时记入 `uncertainty` | `partial` |
| **相关文献结论互相矛盾** | 文献 A 与 B 在相同任务上结论相反 | 在同一路线组内并列两者的实验前提（数据集、指标、样本量），如实说明矛盾条件，不替原作者主观站队 | `success` / `partial` |
| **正则索引漏提非结构化 PDF 文献** | `index` 抽提少于原生精读所见文献 | 以原生精读 `/input` 真实文献为准并在 `change_log` 与 `uncertainty` 记录人工核对说明；`audit` 默认非阻塞不会阻断交付 | `success` / `partial` |
| **自定义 `output_contract` 字段** | `case.json` 不含默认五字段名 | 严格按 `case.json` 的 `output_contract` 键名输出 `result.json`；默认 `audit` 仅校验契约键、JSON 合法性与 `status` | `success` / `partial` |
