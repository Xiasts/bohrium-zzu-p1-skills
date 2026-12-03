# 最小调用与 `card-lite` 示例（EXAMPLES · v4.0.0）

> **声明**：以下内容均为**【合成教学示例 / SYNTHETIC EXAMPLE】**，仅用于展示 `card-lite` 卡片规范、纯净正文交付与脚本接口，不代表官方测试案例。更完整的多段长稿全流程示范见 [`WORKED_EXAMPLE_FULL.md`](WORKED_EXAMPLE_FULL.md)。

---

## 一、输入样例 `/input/case.json` 与 `/input/draft.md`（【合成教学示例】）

```json
{
  "case_id": "polish-example-001",
  "input_file": "/input/draft.md",
  "target_register": "journal_manuscript",
  "output_contract": {
    "required_fields": ["case_id", "status", "glossary", "polished_text", "edits", "uncertainty", "change_log"]
  }
}
```

`/input/draft.md` 原文：
> With the rapid development of catalysis, our graph net may possibly suggest that MAE decreases by 12.5 % at 300 K [1]. In Fig. 1, we observe optimize behavior under these conditions, and it shows a lot of stability.

---

## 二、Skill 调用命令

```bash
python3 /skills/weekly-skill/scripts/polish_auditor.py index /input/draft.md --out /app/work/manuscript_index.json
python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output
python3 /skills/weekly-skill/scripts/polish_auditor.py verify-claim --index /app/work/manuscript_index.json --result /app/output/result.json
python3 /skills/weekly-skill/scripts/polish_auditor.py audit --result /app/output/result.json --index /app/work/manuscript_index.json --case /input/case.json
```

---

## 三、示范输出 `/app/output/result.json`（含 3 张精简 `card-lite` 卡片）

```json
{
  "case_id": "polish-example-001",
  "status": "success",
  "glossary": [
    {
      "preferred": "graph neural network (GNN)",
      "disallowed_variants": ["graph net"],
      "note": "First occurrence defines abbreviation"
    }
  ],
  "polished_text": "Our graph neural network (GNN) results suggest that MAE may decrease by 12.5% at 300 K [1]. Fig. 1 illustrates the optimized behavior under these conditions. Across the tested runs, the model exhibits substantial stability.",
  "edits": [
    {
      "sent_id": "C001",
      "original": "With the rapid development of catalysis, our graph net may possibly suggest that MAE decreases by 12.5 % at 300 K [1].",
      "revised": "Our graph neural network (GNN) results suggest that MAE may decrease by 12.5% at 300 K [1].",
      "edit_type": "chinglish+terminology+conciseness",
      "rationale": "Removed empty opening cliché, unified 'graph net'->'graph neural network (GNN)', kept hedge 'may', 12.5%, 300 K, and [1]."
    },
    {
      "sent_id": "C002",
      "original": "In Fig. 1, we observe optimize behavior under these conditions, and it shows a lot of stability.",
      "revised": "Fig. 1 illustrates the optimized behavior under these conditions. Across the tested runs, the model exhibits substantial stability.",
      "edit_type": "grammar+register+split",
      "rationale": "Fixed participle 'optimize'->'optimized', replaced informal 'a lot of' with 'substantial', and split for clarity while retaining Fig. 1."
    },
    {
      "sent_id": "C003",
      "original": "(Document-level note for long manuscripts)",
      "revised": "(card-lite policy)",
      "edit_type": "summary",
      "rationale": "For long sections, log only substantive edits (terminology, Chinglish, qualifier fixes) rather than every unchanged sentence."
    }
  ],
  "uncertainty": [],
  "change_log": [
    "Route: short_excerpt; applied card-lite edits with sentence split and zero in-body comparison bloat.",
    "verify-claim & audit passed (numbers, units 300 K/%, Fig. 1, [1], hedges conserved)."
  ]
}
```
*(说明：导出后的 `/app/output/polished_manuscript.md` 仅含 `polished_text` 纯净正文，零对比块、零 Meta Gain 段。)*
