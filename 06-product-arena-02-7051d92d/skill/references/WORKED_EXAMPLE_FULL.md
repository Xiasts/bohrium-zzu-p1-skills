# 端到端全流程合成示范（WORKED_EXAMPLE_FULL）

> **声明**：以下全部输入、输出与修订记录均为**【合成教学示例 / SYNTHETIC EXAMPLE】**，用于完整演示 `Route B（Full Section）+ card-lite（3 卡片）+ 零正文对比块` 的理想交付形态，不代表官方隐藏测试数据。

---

## 一、输入样例 `/input/case.json` 与 `/input/manuscript.md`（【合成教学示例】）

`/input/case.json`：
```json
{
  "case_id": "polish-worked-synth-01",
  "target_register": "journal_manuscript",
  "output_contract": {
    "required_fields": ["case_id", "status", "glossary", "polished_text", "edits", "uncertainty", "change_log"]
  }
}
```

`/input/manuscript.md`（节选，含中式套话、术语漂移、`12.5 %` 空格笔误、双弱限定、英美拼写混用及未定义缩写 `XYZM`）：
> With the rapid development of catalysis, more and more researchers focus on graph net modeling. Our previous experiment may possibly suggest that the XYZM catalyst reduces activation energy by 12.5 % at 300 K [1], and it also shows a lot of stability in Fig. 2. However, how to optimise the reaction rate under these conditions remains unclear.

---

## 二、纯净可入稿交付 `/app/output/polished_manuscript.md`（【合成教学示例】）

> **注意**：以下输出**仅含纯净学术正文**——零 `Before vs After` 对照节、零 `Meta Gain` 自夸段。

Recent studies have increasingly centered on graph neural network (GNN) modeling for catalytic systems. Our prior experiments suggest that the XYZM catalyst [AUTHOR CHECK: expand acronym XYZM on first occurrence] may reduce the activation energy by 12.5% at 300 K [1]. Furthermore, Fig. 2 indicates substantial catalytic stability under the tested setup. Nevertheless, optimizing the reaction rate under these conditions remains challenging.

---

## 三、规范 `/app/output/result.json`（含锁定术语表 + 3 张 `card-lite` 实质卡片）

```json
{
  "case_id": "polish-worked-synth-01",
  "status": "partial",
  "glossary": [
    {
      "preferred": "graph neural network (GNN)",
      "disallowed_variants": ["graph net"],
      "note": "Expanded at first occurrence; unified US spelling (-ize / modeling)."
    }
  ],
  "polished_text": "Recent studies have increasingly centered on graph neural network (GNN) modeling for catalytic systems. Our prior experiments suggest that the XYZM catalyst [AUTHOR CHECK: expand acronym XYZM on first occurrence] may reduce the activation energy by 12.5% at 300 K [1]. Furthermore, Fig. 2 indicates substantial catalytic stability under the tested setup. Nevertheless, optimizing the reaction rate under these conditions remains challenging.",
  "edits": [
    {
      "sent_id": "C001",
      "original": "With the rapid development of catalysis, more and more researchers focus on graph net modeling.",
      "revised": "Recent studies have increasingly centered on graph neural network (GNN) modeling for catalytic systems.",
      "edit_type": "chinglish+terminology",
      "rationale": "Removed empty opening cliché and 'more and more'; standardized 'graph net'->'graph neural network (GNN)'."
    },
    {
      "sent_id": "C002",
      "original": "Our previous experiment may possibly suggest that the XYZM catalyst reduces activation energy by 12.5 % at 300 K [1], and it also shows a lot of stability in Fig. 2.",
      "revised": "Our prior experiments suggest that the XYZM catalyst [AUTHOR CHECK: expand acronym XYZM on first occurrence] may reduce the activation energy by 12.5% at 300 K [1]. Furthermore, Fig. 2 indicates substantial catalytic stability under the tested setup.",
      "edit_type": "qualifier+split+register",
      "rationale": "Condensed redundant double hedge while keeping 'may' and 'suggest', fixed '12.5 %'->'12.5%', preserved 300 K, [1], Fig. 2, split long clause, replaced 'a lot of'->'substantial', and flagged undefined acronym XYZM.",
      "risk_flag": "undefined_acronym"
    },
    {
      "sent_id": "C003",
      "original": "However, how to optimise the reaction rate under these conditions remains unclear.",
      "revised": "Nevertheless, optimizing the reaction rate under these conditions remains challenging.",
      "edit_type": "grammar+us_uk_consistency",
      "rationale": "Replaced Chinglish subject 'how to...' with gerund phrase and unified UK 'optimise' to US 'optimizing' matching 'modeling'."
    }
  ],
  "uncertainty": [
    {
      "item": "Undefined acronym 'XYZM'",
      "reason": "Full name not provided anywhere in /input/manuscript.md; marked [AUTHOR CHECK] instead of guessing."
    }
  ],
  "change_log": [
    "Route: short_excerpt/full_section clean prose with 3 card-lite substantive edits.",
    "Unified US spelling (modeling/optimizing) and locked GNN glossary; preserved 12.5%, 300 K, [1], Fig. 2, and epistemic hedging."
  ]
}
```
