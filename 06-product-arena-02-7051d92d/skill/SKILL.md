---
name: academic-language-polishing
description: >
  Native-reading academic language polishing skill modeled on top-1% thick-lite + card-lite
  architecture: zero in-body comparison/meta gain bloat, 3-way thin-case routing (short excerpt /
  full section / rebuttal-or-mixed), 3-card-lite substantive diff rationale, document-level fact
  and epistemic qualifier conservation, Chinglish/hype cleanup, and non-blocking auditing.
version: 4.0.0
tags: [academic-polishing, thick-lite, card-lite, minimal-edit, qualifier-conservation, chinglish-cleanup]
---

# Academic Language Polishing (`v4.0.0` · Thick-Lite + Card-Lite)

本 Skill 面向科研写作润色、投稿前语言精修与审稿回复打磨，采用 **Native Reading First（先原生通读真实 `/input` 原稿，再用脚本做轻量核验）+ `card-lite`（精简实质改稿卡片）+ 纯净可入稿正文（零正文对比块）** 的高分范式。

> **容器脚本入口**：`/skills/weekly-skill/scripts/polish_auditor.py`（非阻塞辅助工具）。
> **完整可复用参考库（按需直查）**：
> - 中式英语与口语夸大词典（60+ 对照）：[`CHINGLISH_AND_HYPE_LEXICON.md`](references/CHINGLISH_AND_HYPE_LEXICON.md)
> - 限定强度阶梯与事实守恒细则：[`EPISTEMIC_AND_FACT_CONSERVATION.md`](references/EPISTEMIC_AND_FACT_CONSERVATION.md)
> - 5 类体裁模板与人称/时态矩阵：[`GENRE_AND_REGISTER_TEMPLATES.md`](references/GENRE_AND_REGISTER_TEMPLATES.md)
> - `card-lite` 规范与三路薄案例分流：[`CARD_LITE_AND_ROUTING_GUIDE.md`](references/CARD_LITE_AND_ROUTING_GUIDE.md)
> - 术语锁与常规规范：[`POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`](references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md)
> - 故障边界库：[`FAILURE_MODES_AND_EDGE_CASES.md`](references/FAILURE_MODES_AND_EDGE_CASES.md) 与 [`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)
> - 接口说明与全流程合成范例：[`USAGE.md`](references/USAGE.md)、[`EXAMPLES.md`](references/EXAMPLES.md)、[`WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)

---

## 一、五项不可妥协的高分铁律

1. **原生精读真实原稿 + 彻底隔离提示模板**：
   - 先读 `/input/case.json` 锁定 `case_id`、`output_contract` 全字段名与目标体裁；
   - 再直接通读 `/input` 下的真实待润色原稿（`.md`/`.tex`/`.txt`/`.docx`/`.pdf`），保留原始上下文、段落结构与科学逻辑；
   - **`task.md` 与 `case.json` 提示模板绝不当作待润色正文**（仅当目录内无任何独立原稿文件时，才允许从显式原稿字段做兜底抽取）。
2. **纯净正文交付（Zero In-Body Comparison / Meta Gain Bloat）**：
   - `polished_text` 与 `/app/output/polished_manuscript.md` 必须是**直接可复制入稿的纯净学术正文**；
   - **严禁**在正文前后或末尾夹带 `Before vs After`、`Original vs Revised`、`Key Improvements`、`Meta Gain`、`润色前后对比` 或自夸式润色总结；
   - 改动理由与对照表统一放进 `edits`（`card-lite`）、`change_log` 与独立的 `/app/output/revision_diff.md`。
3. **`card-lite` 轻量卡片原则（拒绝全篇逐句硬塞 JSON）**：
   - 为提升学术流畅度，允许合理**拆分长难句或合并碎句**，绝不强制逐句 1:1 对应；
   - 生产交付时，**仅记录实质性改稿卡片**（术语统一、去中式英语、限定纠偏、句式拆并）或关键改动摘要；
   - 未改动或仅微调标点/冠词的句子无需逐句写进 `edits`，指南与下方仅以 **3 张精简卡片**示范规范格式：
     - `C001` (`chinglish+terminology`): 删去 `With the rapid development of...` 空洞开篇，统一 `graph net` → `graph neural network (GNN)`；
     - `C002` (`grammar+register+split`): 修正主谓/分词搭配，替换 `a lot of` → `substantial`，将冗长复句合理拆分并守住 `Fig. 1` 与 `300 K`；
     - `C003` (`qualifier+ambiguity`): 合并叠词 `may possibly suggest` → `suggest` 而不升格确定性，未知阈值记入 `uncertainty` 并标 `risk_flag="ambiguity"`。
4. **可重算文档级事实与认知限定守恒**：
   - **数值与 `%`**：全部整数、小数、科学计数法、p 值、倍比与百分比原样守恒（仅允许修 `12.5 %` / `12.5 \%` → `12.5%` 排版空格，绝不四舍五入）；
   - **物理/工程单位**：`K`/`°C`/`ms`/`GB`/`eV`/`mmol` 等单位零篡改、零换算、零丢失；
   - **引文与图表公式**：全部 `[N]`、`\cite{}`、`Fig. N`/`Table N`/`Eq. (N)` 及 `$...$`/`$$...$$` 原样守恒，严禁跨编号窜改（绝不把 `Fig. 1` 写成 `Table 1`）；
   - **认知限定守恒**：保留原稿 `may / might / could / suggests / indicates / partially / under these conditions / 可能 / 初步表明` 等谨慎级别，**严禁升格**为 `proves / definitively / always / dramatically / 彻底解决`；允许精简纯叠词，但严禁剥光全部限定：
     - **Tier 1（强证明）**：`proves / establishes / definitively`（仅原文已有严格证明时可用）；
     - **Tier 2（实证支持）**：`demonstrates / shows / confirms`（保留前置实验条件）；
     - **Tier 3（谨慎推断）**：`suggests / indicates / implies`（可精简 `may possibly suggest` → `suggests`）；
     - **Tier 4（探索限定）**：`may / might / could / partially / appears to`（必须至少保留同等保守限定）。
5. **术语、缩写与拼写全篇一致**：
   - 锁定 `glossary`（`preferred` + `disallowed_variants`），跨标题/摘要/正文/图注统一；
   - 非通用缩写首次出现展开 `Full Name (ABBR)`（原文未给出全称时严禁脑补，标 `[AUTHOR CHECK]` 并记 `uncertainty`）；
   - 全篇贯通美式（`-ize/-or`/`modeling`）或英式（`-ise/-our`/`modelling`）与复合形容词连字符（`real-time`/`end-to-end`）。

---

## 二、三路薄案例分流（3-Way Thin-Case Routing）

| 路线 | 触发信号 | 执行重点 | 禁止红线 |
|---|---|---|---|
| **Route A — Short Excerpt** | 摘要或短段落（`<= 8` 句且 `<= 3` 段） | 原生单轮精修 → 产纯净 `polished_text` + 1–3 张 `card-lite` 卡片 → `verify-claim` + `audit` | 禁止过度重写干净原句；禁止尾部夹带对比段 |
| **Route B — Full Section** | 完整章节或多节长稿（`> 8` 句） | 先锁 `glossary` → 保持章节/LaTeX 骨架逐段润色（允许拆并句）→ 仅记关键 `card-lite` 与 `change_log` → 导出纯净 `polished_manuscript.md` | 禁止漏段；禁止逐句硬塞全篇 JSON 耗尽预算 |
| **Route C — Rebuttal / Mixed** | 审稿回复、Cover Letter、中英混排或“纯问答+节选” | **审稿人引文原样保留一字不改**，仅润色作者回应（结论+行号+实证）；若任务仅为纯语言诊断/问答而未要求改稿，**拒绝擅自改写原稿** | 严禁修改审稿人原话；严禁对纯问答任务输出擅改正文 |

---

## 三、四步轻量执行闭环（64 req / 900s 预算）

1. **Step 0 — 契约与原稿原生精读**：
   - 读取 `/input/case.json`、`task.md`（仅提契约与体裁约束）与真实原稿，判定路线（Route A/B/C）与目标语域；
   - 如需结构化句子列表与 Chinglish/缩写/拼写体检，运行：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py index /input --out /app/work/manuscript_index.json
   ```
2. **Step 1 — 锁定术语并完成最小编辑润色**：
   - 参照 [`CHINGLISH_AND_HYPE_LEXICON.md`](references/CHINGLISH_AND_HYPE_LEXICON.md) 与 [`EPISTEMIC_AND_FACT_CONSERVATION.md`](references/EPISTEMIC_AND_FACT_CONSERVATION.md) 直接在高质量语义理解下完成最小手术改写；
   - 遇到原文前后数字矛盾、指代不明或未展开缩写时，保留原样不臆断，把疑点写入 `uncertainty`；
   - 超长多节稿件分批推进并先写 `status="partial"`，确保 `output_contract` 全字段齐全。
3. **Step 2 — 落盘纯净成品与独立 Diff**：
   - 写出 `/app/output/result.json`（含 `card-lite` 实质卡片、锁定 `glossary` 与诚实 `uncertainty`）；
   - 导出无对比冗余块的成品与独立对照表：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output
   ```
4. **Step 3 — 文档级守恒与非阻塞契约审计**：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py verify-claim --index /app/work/manuscript_index.json --result /app/output/result.json
   python3 /skills/weekly-skill/scripts/polish_auditor.py audit --result /app/output/result.json --index /app/work/manuscript_index.json --case /input/case.json
   ```
   - `verify-claim` 在文档级核验数字、单位、`%`、`[N]`/`\cite{}`、`Fig./Table/Eq.` 与认知限定，**对拆并句与部分 `card-lite` 卡片零误报**；
   - `audit` 仅在 JSON 损坏、`case_id` 不符、缺失 `output_contract` 字段或非法 `status` 时返回 `exit 1`，其余质量诊断均以 `warnings` 输出并返回 `exit 0`（仅加 `--strict` 才拦截）。
   - 确认所有待决歧义或已完成状态与 `status`（`success` / `partial` / `failed`）一致后再收尾。

---

## 四、高频中式英语与夸大词即时替换（完整 60+ 项见 lexicon）
- `With the rapid development of X, ...` → 删去直接入题（`Accurate modeling of X requires...`）
- `In recent years, more and more researchers...` → `Increasing attention has centered on...`
- `X plays an important role in Y` → 用具体机制动词（`X governs / regulates / mediates Y`）
- `in order to achieve the purpose of` / `can be able to` → `to` / `can`
- `a lot of / very good / amazing / revolutionary` → `substantial / robust / notable / novel`
- `obviously / proves`（非数学定理实证归纳）→ 删去傲慢断言，保留原句 `suggests / indicates / may`

---

## 五、交付前终检（5 项硬核标准）
1. `/app/output/polished_manuscript.md` 与 `polished_text` 是否纯净可直接入稿、**零对比表、零 Meta Gain 段**？
2. 全篇数字、单位、`%`、引文、`Fig./Table/Eq.` 与限定强度是否 100% 守恒？
3. `edits` 是否遵循 `card-lite`（只记实质改稿），未盲目耗尽配额？
4. 遇到不可消除的歧义或未展开缩写时，是否诚实写入 `uncertainty` 并未脑补？
5. `result.json` 是否严丝合缝匹配 `/input/case.json` 的 `output_contract` 与诚实 `status`？
