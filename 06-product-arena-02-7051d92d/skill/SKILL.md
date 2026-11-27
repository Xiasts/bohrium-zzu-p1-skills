---
name: academic-language-polishing
description: >
  Minimal-edit, meaning-preserving academic language polishing skill with sentence-level diff
  rationale, terminology unification across sections, epistemic qualifier conservation (preventing
  overclaiming or hedge removal), and automated number/citation/reference auditing. Trigger when
  polishing manuscripts, fixing Chinglish/grammar, aligning terminology, or producing /app/output/result.json.
version: 1.0.0
tags: [academic-polishing, minimal-edit, terminology-consistency, qualifier-conservation]
---

# Academic Language Polishing — 最小编辑与限定强度守恒学术润色技能

本 Skill 针对学术稿件语言润色中的四大失分点：**纯给建议不交付可入稿成品（改得对）、改写后满是口语或宣传腔（说得像）、润色中偷偷删弱限定词或改掉数据引用（没改坏）、说不清改了哪里与为何改（讲得清）**。

---

## 一、核心原则

1. **最小编辑 + 句级溯源**：不整段重写抹去作者表达；按 `S001, S002...` 逐句输出 `original`、`revised`、`edit_type`（`grammar | register | conciseness | terminology | clarity`）与 `rationale`。
2. **限定强度与事实绝对守恒**：严禁在润色时把 `may / suggests / partially` 偷换成 `proves / definitively`；严禁丢失或改动数字、单位、公式、图表号与 `[N]`/`\cite{}`。
3. **术语全篇锁定**：建立并维护 `glossary`（含 `preferred` 与 `disallowed_variants`），消除引言与方法章节之间的术语漂移。
4. **早落盘防超时**：每处理完一节先落盘 `status="partial"` 的 `/app/output/result.json`，最后运行 `polish_auditor.py audit` 收尾。

---

## 二、标准执行流程

### Step 0 — 读取任务与文体约束
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），明确 `case_id`、待润色稿件、目标体裁/语域（期刊论文 / 摘要 / 基金 / 审稿回复）及 `output_contract`。

### Step 1 — 逐句建索与风险体检（1 条命令）
```bash
python3 "${SKILL_DIR}/scripts/polish_auditor.py" index "<MANUSCRIPT_FILE>" --out /app/work/manuscript_index.json
```
获取逐句 `sent_id` 及原句中的数字、引用、弱限定词与口语/夸大风险标。

### Step 2 — 术语表锁定与逐句最小编辑
生成 `/app/output/result.json`（含 `case_id`、`status`、`glossary`、`polished_text`、`edits[]`、`uncertainty`、`change_log`）。

### Step 3 — 事实守恒、限定强度与术语一致性审计（必跑）
```bash
python3 "${SKILL_DIR}/scripts/polish_auditor.py" audit \
  --result /app/output/result.json \
  --index /app/work/manuscript_index.json \
  --case /input/case.json
```
审计脚本自动拦截：数字增删、引用/图表号丢失、弱限定词被抹除、过度强断言注入、禁用术语变体残留、缺少修改理由。全部 `errors` 归零后结束。
