---
name: academic-language-polishing
description: >
  Minimal-edit, meaning-preserving academic language polishing skill with 3-way thin-case routing
  (short excerpt / full section / rebuttal-or-mixed), card-lite substantive diff rationale,
  document-level conservation checking (numbers, units, citations, Fig/Table/Eq parity, epistemic
  hedges), terminology/US-UK unification, and pure clean manuscript deliverables.
version: 3.0.0
tags: [academic-polishing, minimal-edit, card-lite, qualifier-conservation, chinglish-cleanup]
---

# Academic Language Polishing — 轻量精准润色与文档守恒技能

本 Skill 面向科研写作润色任务，围绕**干净成品（零正文对比冗余块）、card-lite 轻量改稿卡片（拒绝全篇逐句硬塞 JSON）、三路分流、文档级事实守恒**构建高得分工作流。

> **容器路径约定**：脚本位于 `/skills/weekly-skill/scripts/polish_auditor.py`（本地调试用相对路径）。详细体裁规范、3 卡片示范、输入输出示例与异常处置见 [`references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`](references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、核心原则与三条铁律

1. **纯洁正文交付（Zero In-Body Comparison / Meta Gain Bloat）**：
   - `polished_text` 与 `/app/output/polished_manuscript.md` 必须是可直接并入原稿的**纯净学术正文**；
   - **严禁**在正文尾部或中间夹带 `Before vs After`、`Key Improvements`、`润色前后对比` 或自夸式 `Meta Gain` 段落；改动说明统一放在 `edits`（`card-lite`）与 `change_log` / `revision_diff.md`。
2. **`card-lite` 轻量卡片与自由句式微调**：
   - 允许为提升学术流畅度而**拆分长句或合并碎句**，绝不机械逐句死板一一对应；
   - 生产环境仅记录**实质性改稿卡片（`card-lite`）或关键改动摘要**（不必为未改动或仅调冠词/空格的句子硬写全篇 `edits`），参考手册仅以 **3 张精简卡片**示范规范格式。
3. **文档级守恒与语言规范**：
   - **边界锁死**：全篇数字、单位、`[N]`/`\cite{}`、`Fig./Table/Eq.`、`$` 公式原样守恒（仅修 `12.5 %` → `12.5%` 类空格笔误）；
   - **认知限定守恒**：保留原稿 `may / might / could / suggests / indicates / partially` 谨慎强度，严禁升格为 `proves / definitively / always / dramatically`；允许精简叠词（`may possibly suggest` → `suggests`）；
   - **去中式英语与术语锁定**：消除空洞套话与口语夸大词（`a lot of`, `very good`, `amazing`），统一 `glossary` 术语、首现缩写 `Full Name (ABBR)`、美/英拼写及连字符。

---

## 二、三路轻量分流（3-Way Thin-Case Routing）

| 路线 | 触发信号 | 最小执行策略 |
|---|---|---|
| **Route A — Short Excerpt** | 摘要或短段落（≤ 8 句 / ≤ 3 段） | 单轮最小编辑 → 输出纯净 `polished_text` + 1–3 张 `card-lite` 卡片 → `verify-claim` + `audit` |
| **Route B — Full Section** | 完整章节或多节长稿（> 8 句） | 先锁 `glossary` → 保留章节/TeX 结构逐段润色（允许合理拆并句）→ 仅记关键 `card-lite` 卡片与 `change_log` → 导出纯净 `polished_manuscript.md` |
| **Route C — Rebuttal / Mixed** | 审稿回复、Cover Letter、中英混排或“问答+节选” | **原样保留审稿人引文**，仅润色作者回复（结论+行号+实证）；纯分析问答不擅自改写原稿 |

---

## 三、四步执行闭环（64 req / 900s 预算优化）

1. **Step 0 — 读取契约**：精读 `/input/case.json` 与 `task.md`，锁定 `case_id`、`output_contract` 全字段名与目标体裁（**`task.md` 与 `case.json` 提示模板绝不当作待润色正文**）。
2. **Step 1 — 建索与分流体检**：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py index /input --out /app/work/manuscript_index.json
   ```
   脚本自动排除 `task.md`/`case.json`/提示模板，给出 `recommended_route`、中式英语、未定义缩写与英美混写提示。
3. **Step 2 — 润色落盘与导出**：写出 `/app/output/result.json`（严格匹配 `case.json` 的 `output_contract`；长稿可先写 `status="partial"`），并导出纯净正文与独立 diff 报告：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output
   ```
4. **Step 3 — 文档级守恒核验与非阻塞审计**：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py verify-claim --index /app/work/manuscript_index.json --result /app/output/result.json
   python3 /skills/weekly-skill/scripts/polish_auditor.py audit --result /app/output/result.json --index /app/work/manuscript_index.json --case /input/case.json
   ```
   - `verify-claim` 在文档级核验数字、单位、引用、`Fig./Table/Eq.` 与限定强度（**允许拆并句与部分卡片，永不因此误报 `exit 1`**）；
   - `audit` 仅在 JSON 损坏、`case_id` 不符、缺失 `output_contract` 字段或非法 `status` 时返回 `exit 1`，质量提醒归入 `warnings`。确认终态 `status` 后交付。
