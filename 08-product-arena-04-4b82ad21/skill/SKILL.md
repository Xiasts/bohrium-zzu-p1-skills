---
name: intro-related-work-writer
description: >
  Evidence-grounded academic Introduction and Related Work authoring skill. Combines native
  DeepSeek reading of real /input literature and experimental materials with CARS 4-move framing,
  thematic >=2-route Related Work synthesis, causal research-gap derivation (derived_from_refs),
  completeness grid (non-empty contributions with [AUTHOR CHECK] fallback), explicit evidence_table
  and citation_check binding, task.md/case.json isolation, and prose-only deliverables.
version: 4.0.0
tags: [academic-writing, introduction, related-work, research-gaps, citation-grounding, cars-model]
---

# Intro & Related Work Writer — 原生深读、路线横比与实证绑定写作技能

本 Skill 面向科研论文引言（Introduction）与相关工作（Related Work）撰写与校对，采用 **「DeepSeek 原生深读真实 `/input` 材料 + 轻量非阻塞校验脚本 + 结构化写作参考库」** 协同模式，确保科学约束立得住、相关工作分得清、研究空白说得实、贡献与引用对得上。

> **容器路径与执行约定**：Skill 安装于 `/skills/weekly-skill`，辅助脚本通过 `python3 -B /skills/weekly-skill/scripts/intro_auditor.py` 调用（`python3 -B` 避免产生 `__pycache__`）。完整模板、正反样例与故障处置位于 `references/`。

---

## 一、核心准则：原生精读优先、提示词隔离与纯净正文

1. **原生深读真实 `/input` 材料（绝不用正则替代阅读）**：
   - 撰写前必须原生通读 `/input` 下全部真实学术输入（`.pdf`/`.md`/`.txt`/`.docx`/`.bib`/`.json` 等论文底稿、实验记录、参考文献列表与图表说明），精准抽取每篇文献的**核心假设、实验条件、定量边界与作者自述局限**，以及本文的**真实方法机制与实证指标**。
   - `intro_auditor.py index` 仅作轻量辅助盘点文献 Key 与内部实证 ID，**不能替代原文精读**；若遇到非结构化 PDF 导致正则漏提，以原生精读结果为准并在 `uncertainty` 说明。
2. **输入边界隔离（防提示词与契约污染）**：
   - `/input/case.json` **仅**用于读取 `case_id` 与 `output_contract`；`/input/task.md` **仅**用于读取语种（英文/中文）、体裁（期刊/会议短文/综述章节）与交付格式约束。
   - 严禁将 `task.md`、`case.json` 或提示词副本中的示例 Key、任务说明当作真实文献或本文实验结果写入正稿。
3. **纯净学术正文（Prose-only Deliverable）**：
   - 主稿正文（`introduction_text`、`related_work_text` 与 `/app/output/intro_related_work.md`）只包含可直接并入论文的学术文本，**严禁插入“改写前后对比”“Skill Gain”或元评测说明块**。

---

## 二、写作规范：CARS 四步法、路线横比与完整性网格

### 1. 引言 CARS 四步架构（Move 1a → 1b → 2 → 3）
- **Move 1a — 领域约束切入**：前 2 句直击具体研究对象、物理/计算/实验约束与失效瓶颈；**严禁** *"In recent years / With the rapid development / has attracted widespread attention / 近年来引起广泛关注"* 等空泛套话。
- **Move 1b — 主线技术归纳**：用真实文献 `[ref]` 概括主流方法路线及各自成立前提，不作无重点的编年罗列。
- **Move 2 — 因果研究空白推导**：必须由 `related_work_groups` 的 `shared_limitations` 因果推出（禁空泛断言），每条空白显式绑定 `derived_from_refs`（缺文献支撑时标 `[NEED_AUTHOR_CITATION]`）。
- **Move 3 — 填补方案与贡献锚定**：说明本文方案如何逐条回应 Move 2 空白，并与 `contributions` 一一对齐。

### 2. 相关工作：≥2 条技术路线 + 统一维度横比
- **严禁** *“Zhang [R1] 做了 A；Wang [R2] 做了 B”* 的逐篇流水账。
- 必须按技术机制归纳为 **≥2 条方法路线**（`related_work_groups`），在 **2–3 个统一维度**（核心假设、数据/算力前提、失效边界）下横向对比并提炼 `shared_limitations`；若输入结论冲突，同一组内并列双方条件与结论，不主观站队。

### 3. 完整性网格（Completeness Grid）速查表
| 网格要素 | 结构与内容要求 | 缺材/薄案例兜底规则 |
|---|---|---|
| `related_work_groups` | ≥2 组，`ref_ids` + `comparison_dimensions` + `shared_limitations` | 缺局限描述时仅比较已知假设差异并记 `uncertainty` |
| `research_gaps` | 因果推导，每条必须附 `derived_from_refs` | 缺外部文献时标 `[NEED_AUTHOR_CITATION]` |
| `contributions` | **永不为空（`[]` 禁止）**；有实证则附条件与 `evidence_ids` | 无实证指标时填 `[AUTHOR CHECK]` 占位并置 `status="partial"` |
| `evidence_table` | 逐条映射 `contribution_id`、`claim`、`evidence_ids`、`source_file`、`status` | 缺内部实证时填 `["[AUTHOR CHECK]"]` |
| `citation_check` | 绑定正文及分组全部 `cited_refs`，与真实文献索引闭环一致 | 保留数学区间 `[0, 1]`/`[-1, 1]` 与 `[Table 1]`/`[Fig. 2]` |

### 4. 薄案例与多体裁快速路由（Thin-Case & Multi-Genre Routing）
- **无实证指标（`own_evidence_count == 0`）**：保持 `contributions` 非空，在 `claim`、`evidence_ids` 与 `evidence_table` 中显式填写 `[AUTHOR CHECK]`，将待确认指标记入 `uncertainty`，置 `status="partial"`。
- **缺外部文献（`literature_count == 0`）**：禁止凭记忆编造 `[R99]` 或从 `task.md` 凑数；在待引用处标 `[NEED_AUTHOR_CITATION]` 并设 `status="partial"`/`"unable_to_determine"`。
- **单一路线文献或结论冲突**：不虚构对立路线文献；在同一路线组内并列不同实验前提（数据集、指标、工况）与冲突结论，客观标注边界。
- **自定义 `output_contract` 与双语切换**：严格以 `case.json` 指定键名输出 `result.json`；默认严格对齐 `task.md` 指定的英文/中文学术体裁与引用格式（`[R1]`、`\cite{...}` 或数字 `[1]`）。

---

## 三、四步标准执行流程（预算 64 req / 900s）

### Step 0 — 解析契约与原生精读材料
1. 读取 `/input/case.json`（锁定 `case_id` 与 `output_contract` 全字段名）与 `/input/task.md`（锁定语种、篇幅、引用格式与输出文件名）。
2. **原生通读 `/input` 下全部真实学术文件**（`.pdf`/`.md`/`.txt`/`.docx`/`.bib`/`.json`），建立文献分组对比笔记、各篇真实局限与本文实证边界清单。

### Step 1 — 运行轻量辅助建索（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json
```
核对 `files_excluded`（确认 `task.md`/`case.json` 已排除）与 `literature_ids`/`own_evidence_ids`，并与 Step 0 原生阅读结果交叉对齐；若正则漏提非结构化文本文献，以原生精读为准并在 `change_log` 说明。

### Step 2 — 撰写纯净稿件与结构化落盘
1. 先落盘含 `status="partial"`、完整 `output_contract` 字段、`related_work_groups`、`research_gaps`、非空 `contributions`、`evidence_table`、`citation_check` 及 `uncertainty` 的 `/app/output/result.json`。
2. 同步写入纯净可编辑学术正文 `/app/output/intro_related_work.md`（仅含论文引言与相关工作正文，严禁夹带对比或增益说明）。

### Step 3 — 非阻塞一致性审计（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/material_index.json \
  --case /input/case.json
```
默认 `audit` 仅在缺失/非法 JSON、`case_id` 错配、缺失 `output_contract` 必需字段或非法 `status` 时 `exit 1`；结构完整度、空贡献、引用核验与套话提示写入 `warnings` 且 `exit 0`（本地严格门禁可加 `--strict`）。逐条消解 `warnings` 后更新最终 `status` 收尾。
- **引用键核对原则**：正文中出现的所有 `[R1]` / `\cite{...}` 必须与 `citation_check.cited_refs` 及输入真实文献一致，严禁存在未知 Key 时将 `all_valid` 设为 `true`。
- **早落盘防超时**：遇到大篇幅 PDF/多篇综述导致上下文接近上限时，先落盘 `status="partial"` 并注明已覆写与未覆盖文献范围，再迭代精修。

---

## 四、交付前自检与参考库索引

### 交付前 6 项核验
1. `task.md` 与 `case.json` 是否完全排除于文献/实证之外（0 条伪文献或提示词残留）？
2. 引言首段是否在 2 句内切入具体科学/工程约束，零“近年来/广泛关注”套话？
3. 相关工作是否归并为 ≥2 条技术路线，在统一维度下横比并推导 `derived_from_refs` 空白？
4. `contributions` 是否非空（缺实证时含 `[AUTHOR CHECK]`），且配有完整 `evidence_table`？
5. `citation_check` 是否与正文/分组引文一致，且 `[0, 1]` 与 `[Table 1]` 未被误判或删改？
6. `/app/output/result.json` 与 `/app/output/intro_related_work.md` 是否纯净无元对比/增益块？

### 参考库地图（`references/`）
| 参考文档 | 核心用途 |
|---|---|
| [`references/CARS_AND_TAXONOMY_TEMPLATES.md`](references/CARS_AND_TAXONOMY_TEMPLATES.md) | CARS 四步双语模板、跨学科三维横比矩阵与衔接句型 |
| [`references/GOOD_VS_BAD_FEW_SHOT.md`](references/GOOD_VS_BAD_FEW_SHOT.md) | 开篇去套话、路线横比、因果空白、贡献与洁净度正反示例 |
| [`references/EVIDENCE_AND_CITATION_BINDING.md`](references/EVIDENCE_AND_CITATION_BINDING.md) | `evidence_table`、`citation_check` 与 `[0, 1]`/`[Table 1]` 保护规范 |
| [`references/FAILURE_MODES_AND_THIN_CASES.md`](references/FAILURE_MODES_AND_THIN_CASES.md) | 8 类薄案例与异常（缺文献/缺实证/冲突结论/语种切换）处置 |
| [`references/WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md) | 端到端合成教学示例（`【合成教学示例 / SYNTHETIC EXAMPLE】`） |
| [`references/INTRO_RELATED_WORK_GUIDE.md`](references/INTRO_RELATED_WORK_GUIDE.md) | 完整性网格四维速查表与三维横比矩阵骨架 |
| [`references/USAGE.md`](references/USAGE.md) | `intro_auditor.py` 命令参数、非阻塞退出码与严格门禁说明 |
| [`references/EXAMPLES.md`](references/EXAMPLES.md) | 最小输入输出 JSON 接口示例（已标合成教学示例） |
| [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md) | 文献/实证缺失与自定义契约状态速查表 |
