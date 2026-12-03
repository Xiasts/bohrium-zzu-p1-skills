---
name: intro-related-work-writer
description: >
  Evidence-grounded academic Introduction and Related Work authoring skill. Implements CARS
  problem framing, thematic Related Work taxonomy comparison, causal research-gap derivation,
  completeness grid with non-empty contributions ([AUTHOR CHECK] fallback), explicit evidence_table
  and citation_check binding, strict task.md/case.json prompt exclusion, and prose-only outputs.
version: 2.1.0
tags: [academic-writing, introduction, related-work, research-gaps, citation-grounding, cars-model]
---

# Intro & Related Work Writer — 分组比较、空白推导与实证贡献写作技能

本 Skill 面向科研论文引言与相关工作写作，坚守四大拉分准绳：**科学约束立得住（CARS 四段式）、相关工作分得清（≥2 条路线统一维度横比）、完整性网格全覆盖（`contributions` 永不为空，缺实证用 `[AUTHOR CHECK]` 占位 + `evidence_table` + `citation_check` 绑定）、提示词零污染与纯净正文（严禁夹带元增益块）**。

> **容器路径约定**：容器固定挂载于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/intro_auditor.py` 调用。模板与正反示例见 [`references/INTRO_RELATED_WORK_GUIDE.md`](references/INTRO_RELATED_WORK_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、完整性网格（Completeness Grid）与零幻觉红线

1. **引言四段式 CARS 结构（Move 1 → 3）**：严禁 *"In recent years / With the rapid development / 近年来引起广泛关注"* 等空开篇；首段直接给出具体研究对象与物理/计算约束，再引出主线技术瓶颈、因果推导研究空白（`derived_from_refs`），最后收束到本文方案。
2. **相关工作“路线分组 + 统一维度横比”**：禁止 *“Zhang [1] 做了 A；Wang [2] 做了 B”* 的逐篇流水账。必须归并为 **≥2 条方法路线**，在 2–3 个统一维度（前提假设、样本/算力、失败边界）下横向对比并提炼 `shared_limitations`。
3. **`contributions` 永不为空（`[AUTHOR CHECK]` 兜底）**：即使输入未提供实测指标或消融数据（`own_evidence_count == 0`），也**绝不允许输出 `contributions: []`**。必须写出本文拟解决的方法论贡献并标明 `[AUTHOR CHECK: 待作者确认实测数据集与指标]`，同时将缺口写入 `uncertainty` 并设 `status="partial"`。
4. **显式 `evidence_table` 与 `citation_check` 绑定**：
   - `evidence_table`：逐条映射每项贡献（`contribution_id` / `claim`）到输入内部实证 `evidence_ids`（或 `[AUTHOR CHECK]`）与来源文件；
   - `citation_check`：绑定正文引用的全部文献 Key（`cited_refs`），核对均存在于真实文献索引，并保留数学区间 `[0, 1]` 与图表引用 `[Table 1]` 的误报安全排除。
5. **提示词隔离与纯净正文**：
   - **严格排除 `task.md` 与 `case.json`**：`case.json` 仅提供 `case_id` 与 `output_contract`，`task.md` 仅提供体裁/语言要求，**0 条文献或实证从提示词中抽取**；
   - **Prose-only Deliverable**：主稿正文与 `intro_related_work.md` 严禁插入“改写前后对比”或“Skill Gain”元说明。

---

## 二、标准执行流程（预算 64 req / 900s）

### Step 0 — 读取契约与体裁要求
读取 `/input/case.json`（锁定 `case_id` 与 `output_contract` 全字段）与 `task.md`（锁定语言、长短文体裁与输出文件路径）。

### Step 1 — 建索真实文献与本文实证（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json
```
核对 `files_excluded`（确认 `task.md`/`case.json` 已隔离）、`literature_ids` 与 `own_evidence_ids`。若 `own_evidence_count == 0` 或文献库缺失，按 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md) 走 `[AUTHOR CHECK]` / `[NEED_AUTHOR_CITATION]` 降级。

### Step 2 — 构造分组矩阵、完整性网格并早落盘
先落盘含 `status="partial"` 的 `/app/output/result.json`（严格匹配 `output_contract`，含 `related_work_groups`、`research_gaps`、非空 `contributions`、`evidence_table`、`citation_check`）与纯净可编辑稿 `/app/output/intro_related_work.md`。

### Step 3 — 非阻塞真伪与绑定审计（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/material_index.json \
  --case /input/case.json
```
默认 `audit` 仅在缺失文件、非法 JSON、`case_id` 不符、缺 `output_contract` 必需字段或非法 `status` 时 `exit 1`；结构完整度、空贡献、引用核验与套话提示写入 `warnings`（`--strict` 可强制阻断）。确认 `0 errors` 且 `warnings` 清零后定稿交付。

---

## 三、交付前快速自检清单（6 项）

1. **提示词隔离**：`task.md` 与 `case.json` 是否完全被排除于文献与实证索引之外（`0` 条伪文献）？
2. **引言四段式**：首段是否在 2 句内切入真实科学/工程约束，无“近年来/广泛关注”等套话？
3. **路线分组对比**：相关工作是否归并为 ≥2 条技术路线并在统一维度下横向比较与提炼共同局限？
4. **完整性网格与占位**：`contributions` 是否非空（无实证时使用 `[AUTHOR CHECK]`），且配有 `evidence_table` 逐条映射？
5. **引用与数学区间绑定**：`citation_check` 是否覆盖正文全部引文，`[0, 1]` 与 `[Table 1]` 是否保持零误报？
6. **纯净双件交付**：`/app/output/result.json`（满足 `output_contract`）与纯净可编辑稿 `/app/output/intro_related_work.md`（无元对比/增益块）是否同步就位？
