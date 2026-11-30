---
name: intro-related-work-writer
description: >
  Evidence-grounded academic Introduction and Related Work authoring skill. Implements CARS
  problem-motivation framing, thematic/methodological Related Work taxonomy comparison rather than
  chronological paper-by-paper summaries, causal research-gap derivation from cited limitations,
  internal-evidence-bound contributions, anti-cliche/anti-fabrication checks, and editable manuscript
  export for /app/output/result.json.
version: 2.0.0
tags: [academic-writing, introduction, related-work, research-gaps, citation-grounding, cars-model]
---

# Intro & Related Work Writer — 分组比较、空白推导与实证贡献写作技能

本 Skill 针对科研论文引言与相关工作写作的四大高频拉分项：**问题背景立得住（具体科学约束代替空话）、相关工作分得清（按技术路线与统一维度分组比较代替逐篇流水账）、研究空白说得实（从文献共同局限因果推导出待解缺口）、贡献与正文对得上（每条贡献严格锚定本文方法与实证）**。

> **容器路径约定**：评测容器固定挂载于 `/skills/weekly-skill`，脚本通过 `python3 /skills/weekly-skill/scripts/intro_auditor.py` 调用（本地测试用相对路径）。详细模板与反例库见 [`references/INTRO_RELATED_WORK_GUIDE.md`](references/INTRO_RELATED_WORK_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、核心写作方法论（直接执行，不依赖盲猜）

### 1. 引言四段式 CARS（Create-a-Research-Space）结构
严禁使用 *"In recent years / With the rapid development / 近年来引起广泛关注"* 等空转开篇，按四步直接推进：
1. **领域任务与真实科学/工程约束（Move 1）**：首句点明具体研究对象、物理/计算/实验约束及工程或科学意义（尽量携带输入材料给出的真实数量级、场景前提或标准边界）。
2. **已有主线工作与具体瓶颈（Move 2a）**：用 1–2 句概述当前主流技术路线为何在**特定真实条件**（如双栏跨页、低样本、强噪声、CPU 预算）下失效。
3. **因果推导研究空白（Move 2b — Gap Statement）**：明确指出缺口句式：*“因此，如何在 [具体条件] 下同时满足 [约束 A] 与 [约束 B]，仍是已有工作 [refs] 尚未解决的问题。”*
4. **本文方案与可核验贡献（Move 3）**：简述核心思路后，用 2–4 条聚焦贡献逐条绑定输入材料中的本文方法/实验证据（`evidence_ids`），**绝不超出已提供实验范围宣称“SOTA/全面解决”**。

### 2. 相关工作“路线分组 + 统一维度比较”（严禁流水账）
禁止出现 *“Zhang [1] 做了 A；Wang [2] 做了 B；Li [3] 做了 C”* 的按年份逐篇罗列。必须遵守：
- **按方法路线/问题设定归并（≥2 组）**：例如 *“基于几何规则的版面解析”* vs *“端到端视觉语言大模型”*；或 *“物理机理建模”* vs *“数据驱动代理模型”*。
- **每组内部在统一维度横比**：至少对比 2–3 个统一维度（如 `假设前提`、`数据/样本规模`、`精度-算力/耗时权衡`、`失败边界`）。
- **每组收尾提炼共同局限（Shared Limitations）并过渡到本文**：先写清两类路线的共同技术瓶颈，再自然引出为什么本文路线恰好切中交叉盲区（不要写空洞“总结对照表”塞满正文，精炼对比表放结构化字段或附注即可）。

### 3. 四条零容错事实红线
1. **只引输入真实文献**：只使用输入语料/文献库中的 `ref_id` / BibTeX key / 作者年份；绝对禁止凭记忆补造未给文献或把 `[R99]` 写进正文。缺失文献支撑的位置用 `[NEED_AUTHOR_CITATION]` 占位并在 `uncertainty` 明示。
2. **空白必有文献出处**：每条 `research_gaps` 必须标明 `derived_from_refs` 及对应的文献原局限；不能把没有文献铺垫的新需求硬写成本领域空白。
3. **贡献必有本文实证**：每条 `contributions` 必须映射本文真实方法/指标 `evidence_ids`，注明测试条件与成立前提；若某条设定仅停留在构想、未有实验验证，在正文标为设计目标并记入 `uncertainty`。
4. **体裁与语域自适应**：根据 `task.md` 自动匹配语言（全英文顶刊 / 中文核心 / 双语对照）与体裁（长文完整引言+相关工作 / 短篇会议论文合并式 / 综述横向对比）。

---

## 二、标准执行流程（预算 64 req / 900s，先落盘后精修）

### Step 0 — 读取输入契约与体裁要求（1 轮）
读取 `/input/case.json`、`task.md` 及 `/environment/resources.yaml`（若存在），锁定：
- `case_id` 与 `/input/case.json` 的 **`output_contract` 全部字段名与嵌套结构**（若题目使用自定义字段名，以 `case.json` 契约为最高准绳）；
- 体裁、目标语言、字数/篇幅要求及需要产出的可编辑 Markdown/TeX 文件路径。

### Step 1 — 建索多格式文献与本文实证（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json
```
脚本支持 `.json`、`.bib`、`.md`、`.txt`、`.tex`、`.docx`、`.pdf` 及直接回退抽取嵌入在 `case.json`/`task.md` 里的文献与实证清单。检查返回 `literature_ids` 与 `own_evidence_ids`。若文献库为空或极不完整，参考 `references/FALLBACK_PLAYBOOK.md` 如实降级。

### Step 2 — 构造路线比较矩阵、成稿并早落盘
1. 按方法路线合并分组（≥2 组），逐条写出每组代表文献、统一对比维度与共同局限；
2. 推导带 `derived_from_refs` 的 `research_gaps` 与带 `evidence_ids` 的 `contributions`；
3. 按 `output_contract` 先将含 `status="partial"` 的 `/app/output/result.json` 落盘，同时写出可直接并入论文的可编辑稿件 `/app/output/intro_related_work.md`（若题目指定其他 `.md`/`.tex` 文件名则按要求同步写出）。

### Step 3 — 事实真伪、分组与套话自检（1 条命令收尾）
```bash
python3 /skills/weekly-skill/scripts/intro_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/material_index.json \
  --case /input/case.json
```
核对要点：
- **契约与 JSON 合法性**：`case_id` 一致、`output_contract` 全字段齐全、`uncertainty`/`limitations` 诚实记录缺口；
- **引用真伪**：所有 `[key]` / `\cite{key}` 均存在于真实文献库（不误判数学区间 `[0, 1]` 或 `[Table 1]`）；
- **警告复查**：若 `warnings` 提示套话开篇、单组未比较、或某重要文献未被引（低覆盖率），润色完善后将 `status` 置为 `"success"`（存未决实证缺口则保留 `"partial"`）并再运行一次 `audit` 确认 `valid: true` 后结束。

---

## 三、交付前快速自检清单（6 项）
1. 首段是否 2 句内切入真实问题与约束，无“近年来/广泛关注”等空话？
2. 相关工作是否分清 ≥2 条技术路线并在同一套维度下横向比较（而非“A 做了… B 做了…”）？
3. 每条研究空白是否都能回溯到引用文献的真实局限（`derived_from_refs`）？
4. 每条本文贡献是否都有本文方法/实验证据（`evidence_ids`），无夸大数字或无中生有的结果？
5. 所有引文 Key、作者年份与数值是否 100% 源自输入材料？
6. 是否同时交付了符合 `output_contract` 的 `/app/output/result.json` 与可编辑稿件 `/app/output/intro_related_work.md`？
