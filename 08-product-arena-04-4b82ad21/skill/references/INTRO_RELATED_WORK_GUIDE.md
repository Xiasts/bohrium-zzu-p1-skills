# 引言与相关工作写作、完整性网格与绑定速查指南（INTRO_RELATED_WORK_GUIDE）

> **说明**：本指南为 Ch08 v4.0.0 的核心速查手册；完整句式模板见 [`CARS_AND_TAXONOMY_TEMPLATES.md`](CARS_AND_TAXONOMY_TEMPLATES.md)，正反对照见 [`GOOD_VS_BAD_FEW_SHOT.md`](GOOD_VS_BAD_FEW_SHOT.md)，绑定规范见 [`EVIDENCE_AND_CITATION_BINDING.md`](EVIDENCE_AND_CITATION_BINDING.md)。

---

## 一、DeepSeek 原生精读 + 辅助校验双轨流程

1. **原生精读优先**：直接打开 `/input` 下所有真实 `.pdf`/`.md`/`.txt`/`.docx`/`.bib`/`.json`（**排除 `task.md` 与 `case.json`**），逐篇抽取核心假设、适用条件、实验指标边界与作者自述局限，再对照 `intro_auditor.py index` 核对 Key 列表。
2. **纯净学术正文（Prose-only）**：`introduction_text`、`related_work_text` 与 `/app/output/intro_related_work.md` 严禁夹带“前后对比”“Skill Gain”或元评测说明。

---

## 二、完整性网格（Completeness Grid）四维核查表

| 网格栏目 | 必填字段与写作标准 | 缺失材料兜底规则 |
|---|---|---|
| **1. `background_framing`** | CARS Move 1a：2 句内直击研究对象与物理/计算约束，零套话（禁 *"In recent years..."*） | 如实保留范围边界，不编造背景统计数字 |
| **2. `grouped_related_work`** | `related_work_groups` ≥2 条技术路线 + 2–3 个统一对比维度 + `shared_limitations` | 缺局限描述时仅比较已知机制与资源假设，标注 `uncertainty` |
| **3. `research_gaps`** | 每条空白由路线共同局限因果推出，绑定 `derived_from_refs` 真实文献 Key | 缺文献支撑时用 `[NEED_AUTHOR_CITATION]` 占位，禁造假 Key |
| **4. `contributions` + `evidence_table` + `citation_check`** | **`contributions` 永不为空**；`evidence_table` 逐条映射 `evidence_ids`；`citation_check` 核对全部引文 | 无实证指标时填 `[AUTHOR CHECK]` 并置 `status="partial"`；保留 `[0, 1]` 与 `[Table 1]` |

---

## 三、相关工作三维横比矩阵骨架

| 统一对比维度 | 路线 A：规则 / 解析方法 | 路线 B：神经 / 大模型方法 | 共同约束或互补点 |
|---|---|---|---|
| **代表文献 (`ref_ids`)** | `[R1, R3]` | `[R2, R4]` | 分组覆盖全量核心输入文献 |
| **核心假设 (`core_assumption`)** | 显式结构/先验边界成立 | 大规模标注数据与高算力可用 | 确定边界与泛化能力权衡 |
| **算力/成本 (`compute_regime`)** | 纯 CPU 毫秒级 | 高显存 GPU / 高推理延迟 | 决定容器或边缘端可部署性 |
| **共同局限 (`shared_limitations`)** | 跨栏/强非线性例外易失效 | 缺确定性锚点与校准置信区间 | 直接因果推导出 `research_gaps` |
