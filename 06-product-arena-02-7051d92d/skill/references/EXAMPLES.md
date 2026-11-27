# 最小调用示例（仅作接口与流程示意）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，非平台官方隐藏测试案例结果。

---

## 一、输入样例 `/input/case.json` 与 `/input/draft.md`（【示例】）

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
> With the rapid development of catalysis, our graph net may possibly suggest that MAE decreases by 12.5 % [1]. In Fig. 1, we observe optimize behavior under these conditions.

---

## 二、Skill 调用命令

```bash
python3 /skills/weekly-skill/scripts/polish_auditor.py index /input/draft.md --out /app/work/manuscript_index.json
python3 /skills/weekly-skill/scripts/polish_auditor.py audit --result /app/output/result.json --index /app/work/manuscript_index.json --case /input/case.json
python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output
```

---

## 三、示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）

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
  "polished_text": "Our graph neural network (GNN) results suggest that MAE may decrease by 12.5% [1]. Fig. 1 illustrates the optimized behavior under these conditions.",
  "edits": [
    {
      "sent_id": "S001",
      "original": "With the rapid development of catalysis, our graph net may possibly suggest that MAE decreases by 12.5 % [1].",
      "revised": "Our graph neural network (GNN) results suggest that MAE may decrease by 12.5% [1].",
      "edit_type": "chinglish+terminology+conciseness",
      "rationale": "Removed empty opening cliché, expanded 'graph net' to locked 'graph neural network (GNN)', condensed redundant 'may possibly suggest' while retaining epistemic hedge 'may', standardized '12.5 %'->'12.5%' spacing, and preserved [1].",
      "risk_flag": "none"
    },
    {
      "sent_id": "S002",
      "original": "In Fig. 1, we observe optimize behavior under these conditions.",
      "revised": "Fig. 1 illustrates the optimized behavior under these conditions.",
      "edit_type": "grammar+register",
      "rationale": "Corrected participle 'optimize'->'optimized' and improved flow while retaining Fig. 1 and 'under these conditions'.",
      "risk_flag": "none"
    }
  ],
  "uncertainty": [],
  "change_log": [
    "Indexed 2 sentences via polish_auditor.py (caught 1 Chinglish cliché).",
    "Audited conservation & terminology (0 errors) and exported polished_manuscript.md + revision_diff.md."
  ]
}
```
