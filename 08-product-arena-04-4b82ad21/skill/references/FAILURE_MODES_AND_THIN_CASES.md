# 异常场景与薄案例处置手册（FAILURE_MODES_AND_THIN_CASES）

> 本手册覆盖科研写作真实评测中常见的 8 类异常输入与薄案例（Thin Cases），明确「何时降级为 `partial`」「何时使用 `[AUTHOR CHECK]` / `[NEED_AUTHOR_CITATION]`」以及「如何防止提示词污染与契约阻塞」。

---

## 一、8 类常见异常与薄案例处置矩阵

| 场景编号与名称 | 识别信号（原生精读 + `index`） | 正确处置动作（严禁编造） | 建议 `status` |
|---|---|---|---|
| **F1. 文献库完全为空** | `/input` 无 `.bib`/参考文献列表且 `literature_count == 0` | 仅基于输入的背景草稿写问题框架；所有需要他人工作佐证的句尾统一标 `[NEED_AUTHOR_CITATION]`，在 `uncertainty` 列出需补充的文献主题；**严禁从 `task.md` 凑数或凭记忆编造 `[R1]`** | `partial` 或 `unable_to_determine` |
| **F2. 有文献标题/摘要但缺局限描述** | 文献只给出方法名或摘要，未报告消融劣势 | 在 `related_work_groups` 中仅归纳可观察到的**机制/前提假设差异**（如是否依赖 GPU、是否假设单栏），对未报道的性能缺陷注明 `unreported` 并记入 `uncertainty`，不主观臆测失败数值 | `partial` |
| **F3. 缺少本文实证或消融数据（薄案例）** | 只有方法构想/代码草稿，`own_evidence_count == 0` | **`contributions` 绝对禁止输出 `[]`**！写出方法论层面的聚焦贡献，并在 `claim` 与 `evidence_ids` 中填入 `[AUTHOR CHECK: 待作者确认数据集与实测指标]`，同步写入 `evidence_table` 与 `uncertainty` | `partial` |
| **F4. 同领域文献结论相互冲突** | 文献 A 宣称策略 X 有效，文献 B 报告 X 无效甚至下降 | 在同一 `related_work_groups` 分组内并列两者的实验前提（数据集规模、超参/温压窗口、评测指标），客观指出条件差异导致结论分歧，不替作者站队裁决 | `success` / `partial` |
| **F5. 仅含单个技术路线的文献集合** | 输入的全部文献均属于同一方法家族 | 若确实只有 1 条路线，如实按子方向或时间演进拆分对比维度，并在 `uncertainty` 说明“输入未覆盖对立/互补技术路线，需作者确认是否补充对比文献”；勿强行虚构第二路线文献 | `partial` |
| **F6. 输入包含非结构化 PDF / DOCX / 扫描噪声** | `intro_auditor.py index` 仅识别部分 Key，或 PDF 存在双栏错行 | **优先使用 DeepSeek 原生文件读取**核对全文、脚注与参考文献表；若某些页面扫描模糊或缺页，保留清晰部分并在 `uncertainty` 标注具体受影响页码 | `partial` / `success` |
| **F7. 自定义 `output_contract` 字段名** | `case.json` 指定非默认字段（如 `draft_markdown`、`sections`） | `result.json` 严格对齐 `case.json` 指定的全部必填键名；`intro_auditor.py audit` 默认非阻塞模式不会因缺失默认字段名而报错阻塞 | `success` / `partial` |
| **F8. 语种与目标体裁切换（中/英/短文/综述）** | `task.md` 要求中文期刊引言、英文会议短文或学位论文相关工作 | 严格遵循 `task.md` 指定语种与篇幅；英文遵循 CARS 紧凑四段式，中文兼顾工科/理学规范术语；若同时交付双语仅在 `task.md` 明确要求时提供 | `success` |

---

## 二、绝对禁止的 5 种越界行为（Zero-Hallucination Guardrails）

1. **禁止编造文献 Key 或元数据**：不得使用记忆中的知名论文（如 `"Vaswani 2017"` 或 `[R99]`）冒充 `/input` 提供的文献，除非该论文确在 `/input` 材料中出现。
2. **禁止把 `task.md`/`case.json` 当语料**：若任务书举例写了 `"例如引用 [Smith2020]"`，该示例 Key 绝不可被当作真实文献写入正文或 `citation_check`。
3. **禁止空交 `contributions: []`**：哪怕没有任何实验数据，也必须给出基于输入方法描述的贡献条目并附 `[AUTHOR CHECK]`。
4. **禁止在正文中输出元增益说明**：`introduction_text`、`related_work_text` 及 `.md` 正稿中不得出现 `"Baseline vs With-Skill"` 或自夸改进幅度段落。
5. **禁止用启发式脚本报错阻塞合法交付**：`intro_auditor.py audit` 默认只对缺失/非法 JSON、`case_id` 错配、缺失 `output_contract` 必需字段与非法 `status` 返回退出码 `1`，其余结构建议只作 `warnings`（退出码 `0`）。
