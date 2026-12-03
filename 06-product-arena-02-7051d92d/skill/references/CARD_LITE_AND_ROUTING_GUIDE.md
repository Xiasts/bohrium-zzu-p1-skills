# `card-lite` 规范与三路薄案例分流指南（CARD_LITE_AND_ROUTING_GUIDE）

本指南解释如何用最少输出 token 获得最高润色质量：以 **3 张精简卡片示范**代替全篇逐句硬写 JSON，并用**三路分流**精准匹配短摘录、长章节与审稿回复/混合场景。

---

## 一、`card-lite` 核心设计原则

1. **为什么不用全篇逐句 `edits` JSON**：
   - 面对 30–120 句的完整章节，强制逐句输出 `original` + `revised` + `rationale` 会消耗大量生成配额、容易截断，且在合理拆句/并句时造成编号错位；
   - **生产策略**：`edits` 中**只记录实质改稿卡片**（术语统一、去中式英语、限定强度纠正、关键句式拆并）或精炼关键改动摘要；仅做冠词/微调空格或原本已干净的句子无需逐句硬写卡片。
2. **标准 3 卡片格式示范（Guide Demonstration）**：
   - 每张卡片仅含 5 个紧凑字段：`sent_id`、`original`、`revised`、`edit_type`、`rationale`（歧义时可选 `risk_flag`）。
   - **示范卡片 1（术语锁定 + 去套话）**：
     ```json
     {
       "sent_id": "C001",
       "original": "With the rapid development of catalysis, our graph net may possibly suggest a 12.5 % drop [1].",
       "revised": "Our graph neural network (GNN) results suggest a 12.5% drop [1].",
       "edit_type": "chinglish+terminology+conciseness",
       "rationale": "Removed empty opening cliché, unified 'graph net'->'graph neural network (GNN)', condensed redundant hedge while preserving certainty, standardized 12.5%, and kept [1]."
     }
     ```
   - **示范卡片 2（语法 + 语域 + 合理拆句）**：
     ```json
     {
       "sent_id": "C002",
       "original": "In Fig. 1, we observes optimize behavior at 300 K, and it shows a lot of stability.",
       "revised": "Fig. 1 illustrates the optimized behavior at 300 K. Across the tested runs, the model exhibits substantial stability.",
       "edit_type": "grammar+register+split",
       "rationale": "Fixed agreement and participle ('observes optimize'->'illustrates the optimized'), replaced 'a lot of'->'substantial', and split compound clause while preserving Fig. 1 and 300 K."
     }
     ```
   - **示范卡片 3（限定强度与歧义标记）**：
     ```json
     {
       "sent_id": "C003",
       "original": "It improves the baseline under low-temperature settings.",
       "revised": "This approach improves upon the baseline under low-temperature settings.",
       "edit_type": "clarity",
       "rationale": "Clarified pronoun 'It' while flagging unspecified temperature threshold in uncertainty.",
       "risk_flag": "ambiguity"
     }
     ```

---

## 二、三路薄案例分流决策树（3-Way Thin-Case Routing）

| 路线 | 识别条件 | 执行动作 | 禁止动作 |
|---|---|---|---|
| **Route A · Short Excerpt** | 摘要或短段（`<= 8` 句且 `<= 3` 段） | 单轮原生精修，输出纯净 `polished_text` + 1–3 张 `card-lite` 卡片，跑 `verify-claim` + `audit` | 禁止过度改写本来干净的句式；禁止尾部加对比段 |
| **Route B · Full Section** | 完整章节或多节长稿（`> 8` 句） | 先全篇通读并锁定 `glossary`（术语+缩写+US/UK+连字符），保留 Markdown/LaTeX 章节骨架逐段润色，允许拆并长句；`edits` 仅写关键 `card-lite` 卡片（3–8 张代表性实质改稿） | 禁止漏译/跳段；禁止为未改句子硬塞冗余卡片耗尽配额 |
| **Route C · Rebuttal or Mixed** | 含 `Reviewer`/`Comment`/`审稿人`/`回复`、中英混排或附带纯问题 | 1) **审稿人引文块原样一字不改**；2) 仅润色作者回应并核对定位（Section/Table/Fig）；3) 若 `task.md` 仅为纯粹语言诊断/问答而未要求改稿，**只回答问题不改写正文** | **严禁润色审稿人原话**；严禁对未请求改写的文本输出篡改版本 |

---

## 三、纯净正文与独立 Diff 物理隔离原则

- `/app/output/polished_manuscript.md`（以及 `result.json` 中的 `polished_text`）**只存放可直接并入论文的纯净正文**；
- 术语对照表与 `card-lite` 改稿明细通过 `polish_auditor.py export-diff` 自动输出到**独立的 `/app/output/revision_diff.md`**，绝不污染主正文。
