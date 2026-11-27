---
name: academic-language-polishing
description: >
  Minimal-edit, meaning-preserving academic language polishing skill with sentence-level diff
  rationale, terminology unification across sections, first-occurrence acronym & US/UK spelling
  consistency checks, epistemic qualifier conservation, multi-format (.md/.txt/.tex/.docx/.pdf/.json)
  ingestion, and automated number/citation/reference auditing. Trigger when polishing manuscripts,
  fixing Chinglish/grammar, unifying terminology, or producing /app/output/result.json.
version: 1.1.0
tags: [academic-polishing, minimal-edit, terminology-consistency, qualifier-conservation]
---

# Academic Language Polishing — 最小编辑、术语统一与限定守恒学术润色技能

本 Skill 面向科研写作润色任务，重点解决基础 Agent 的四类高发扣分：**只提修改意见不交可直接入稿成品（改得对）、润色成口语或宣传腔/中式直译腔（说得像）、顺手删改弱限定词或数字/单位/引用/图表编号（没改坏）、说不清每一处改了什么以及为何改（讲得清）**。

> **路径与触发约束**：评测容器将本 Skill 安装于 `/skills/weekly-skill`，所有命令默认直接调用 `/skills/weekly-skill/scripts/polish_auditor.py`（本地调试时改用相对路径）。仅在任务要求语言润色、句法修正、语域调整或术语统一时做文本修改；遇到纯内容问答时绝不擅自改写原意或数字。详细体裁风格与中式英语替换规则见 [`references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`](references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md)。

---

## 一、核心原则（严格对齐评分规范）

1. **最小编辑 + 句级可核验对照**：禁止用整段大重写覆盖作者原意；按 `S001, S002...` 保留 `original`、`revised`、`edit_type`（`grammar | register | conciseness | terminology | clarity | chinglish`）、`rationale` 与 `risk_flag`。
2. **语义与事实绝对守恒**：
   - 保留学术限定强度（绝不可把 `may / suggests / partially / under these conditions` 偷换为 `proves / definitively / always / dramatically`）；允许精简叠床架屋的多重弱限定（例如 `may possibly suggest` → `suggests`），但禁止剥光全部限定词；
   - 数字、小数、百分比、科学计数法、单位、LaTeX 公式、文献引用（`[N]` / `\cite{}`）及图表编号（`Fig. N` / `Table N` / `Eq. (N)`，严防交叉错配）零增删、零篡改。
3. **术语、缩写与拼写全篇锁定**：建立 `glossary`（含 `preferred` 与 `disallowed_variants`），统一英美拼写与连字符格式（如 `real-time` vs `real time`），核查缩写是否在正文首次出现时已定义。
4. **严格适配输入契约 + 双成品交付**：先读取 `/input/case.json` 的 `output_contract` 与 `task.md` 的体裁/受众要求（期刊论文 / 摘要 / 基金申请书 / 审稿回复 / 学位论文），在 `/app/output/result.json` 保留全部契约字段（先写 `status="partial"` 防超时），并导出可直接编辑的 `/app/output/polished_manuscript.md` 与 `/app/output/revision_diff.md`。

---

## 二、标准执行流程（4 步闭环）

### Step 0 — 读取契约、体裁与材料清单
读取 `/input/case.json`、`task.md` 及 `/environment/resources.yaml`（若存在），确认：`case_id`、输入文件（或 `/input` 目录）、目标受众/体裁与语域（Journal / Grant / Rebuttal / Abstract / Thesis）、目标语言（英 / 中 / 中英对照）及 `output_contract` 必需字段名。

### Step 1 — 多格式建索与润色风险体检（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/polish_auditor.py index /input --out /app/work/manuscript_index.json
```
（也可直接传单文件路径 `.md` / `.txt` / `.tex` / `.docx` / `.pdf` / `.json`。）
脚本自动完成：逐段逐句编号 `S001..Snnn`，提取每句中的数字/引用/图表公式号/弱限定词，并检出**中式英语/夸大语病命中 (`chinglish_or_wordy_hits`)、未在首现处定义的高频缩写 (`undefined_acronyms`)、全篇英美拼写或连字符不一致 (`style_inconsistencies`)**。

### Step 2 — 锁定术语表、按目标语域逐句最小润色并早落盘
参考 `references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`，完成：
1. 建立统一 `glossary` 列表（锁定首选译法/英文拼写与禁用变体）；
2. 对 `S001..Snnn` 逐句最小编辑，保护 `$...$`、`\cite{}` 与原始编号；遇原句存在逻辑矛盾或语义模糊处不臆测改写，只做保守语法修复并将疑问记入 `edits[].risk_flag` 与 `uncertainty`（如实置 `human_review_list`）；
3. 写入 `/app/output/result.json`（先写 `status="partial"` 保证随时可用，并严格匹配 `/input/case.json` `output_contract` 的所有字段名）。

### Step 3 — 事实守恒审计与可编辑成品导出（必跑）
```bash
python3 /skills/weekly-skill/scripts/polish_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/manuscript_index.json \
  --case /input/case.json

python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff \
  --result /app/output/result.json \
  --out-dir /app/output
```
门禁检查全部 `errors` 归零后（数字含 `%` 归一化、引用与图表编号、限定强度、禁用术语残留、修改理由与契约字段），将最终状态更新为 `status="success"`（若仍存在待作者确认语义歧义则保留诚实 `status="partial"`），再复跑一次 `audit` 验证通过后结束。
