---
name: intro-related-work-writer
description: >
  Evidence-grounded academic Introduction and Related Work authoring skill prioritizing DeepSeek-native
  reading of real /input materials, CARS 4-move framing, thematic >=2-route Related Work comparison,
  causal research-gap derivation, completeness grid with non-empty contributions ([AUTHOR CHECK]
  fallback), explicit evidence_table & citation_check binding, and prose-only deliverables.
version: 2.2.0
tags: [academic-writing, introduction, related-work, research-gaps, citation-grounding, cars-model]
---

# Intro & Related Work Writer — 原生精读、分组比较与实证绑定写作技能

本 Skill 面向科研论文引言与相关工作写作，先由模型**直接通读 `/input` 真实文献与本文材料**再按需调用 `intro_auditor.py` 辅助核验，坚守四大核心准绳：**科学约束立得住（CARS 四段式）、相关工作分得清（≥2 条路线统一维度横比）、完整性网格全覆盖（`contributions` 永不为空，缺实证用 `[AUTHOR CHECK]` 占位 + `evidence_table` + `citation_check` 绑定）、提示词零污染与纯净正文**。

> **容器路径约定**：容器固定挂载于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/intro_auditor.py` 调用。模板与规范见 [`references/INTRO_RELATED_WORK_GUIDE.md`](references/INTRO_RELATED_WORK_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、核心规范与正反速览（直接照做）

1. **提示词隔离 + 原生精读优先**：
   - `/input/case.json` 仅提供 `case_id` 与 `output_contract`，`task.md` 仅提供体裁/语言要求，**0 条文献或实证从提示词中抽取**；先通读真实语料全文，再按需跑 `index` 建索校验，避免遗漏非标准排版文献。
2. **引言四段式 CARS（Move 1 → 3）与相关工作路线横比**：
   - **正例 vs 反例速查**：
     - 开篇：**×** *“近年来图神经网络引起了广泛关注。”* → **✓** *“在跨页科学 PDF 解析中，双栏排版与跨页断表常导致阅读顺序错乱和结构失真，现有流水线在低算力下尤为受限。”*
     - 相关工作：**×** *“Zhang [1] 提出方法 A；Wang [2] 提出方法 B；Li [3] 提出方法 C。”* → **✓** 按技术路线归并为 **≥2 组**（如“规则几何解析 vs 端到端 VLM”），在同一维度（假设前提、样本规模、算力与失败边界）下横向对比并提炼 `shared_limitations`。
     - 空白与贡献：**×** 空 `contributions: []` 或虚构“大幅 SOTA” → **✓** `research_gaps` 绑定 `derived_from_refs`；`contributions` 逐条绑定 `evidence_ids`（无实测数据时强制用 `[AUTHOR CHECK: 待作者确认实测指标]` 占位，绝不留空或编数）。
3. **显式 `evidence_table`、`citation_check` 与纯净正文**：
   - 附上 `evidence_table`（贡献 ↔ 实证 `evidence_ids`/出处）与 `citation_check`（核实所有 `[key]` 均源自输入真实文献，保留数学区间 `[0, 1]` 与图表号 `[Table 1]` 原样不动）；
   - 正文与 `/app/output/intro_related_work.md` **严禁夹带**“修改前后对比”或 `Skill Gain` 元说明块。

---

## 二、四步高效执行流程（预算 64 req / 900s）

### Step 0 — 原生通读 `/input` 契约与全部真实语料
读取 `/input/case.json`（锁定 `case_id` 与 `output_contract` 全字段）、`task.md`（语言与体裁）及 `/input` 中所有真实文献库与本文实验记录。

### Step 1 — 轻量辅助建索与交叉校验（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json
```
核对 `files_excluded`（确认 `task.md`/`case.json` 已排除）并与 Step 0 原生阅读所得 `literature_ids` 与 `own_evidence_ids` 对齐（缺文献写 `[NEED_AUTHOR_CITATION]`，缺实证走 `[AUTHOR CHECK]`）。

### Step 2 — 组装成稿、完整性网格并早落盘
先行写入含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json`（涵盖 `related_work_groups`、`research_gaps`、非空 `contributions`、`evidence_table`、`citation_check`），并写出纯净可编辑正文 `/app/output/intro_related_work.md`。

### Step 3 — 非阻塞真伪与绑定审计（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/material_index.json \
  --case /input/case.json
```
默认 `audit` 仅在缺失文件、非法 JSON、`case_id` 不符、缺 `output_contract` 必需键或非法 `status` 时 `exit 1`（传 `--strict` 可强拦截警告）。确认终态 `status` 后交付。

---

## 三、交付前快速自检（5 项）
1. `task.md`/`case.json` 是否完全隔离（0 条伪文献），且无任何编造引文 Key？
2. 首段是否 2 句切入具体科学约束，且相关工作分为 ≥2 组在同一维度横向对比？
3. `research_gaps` 是否因果推导自 `derived_from_refs`？
4. `contributions` 是否非空（含 `[AUTHOR CHECK]` 兜底）并配有 `evidence_table` 与 `citation_check`？
5. `result.json`（完全匹配 `output_contract`）与纯净 `intro_related_work.md` 是否同时就位？
