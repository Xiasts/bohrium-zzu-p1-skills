# 最小调用示例（仅作接口与流程示意）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，非平台正式案例。

## 输入 `/input/case.json`（【示例】）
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

## 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "polish-example-001",
  "status": "success",
  "glossary": [{"preferred": "graph neural network", "disallowed_variants": ["graph net"]}],
  "polished_text": "These results suggest that the graph neural network reduces error by 12.5% [1].",
  "edits": [
    {
      "sent_id": "S001",
      "original": "These results suggests that the graph net can decrease error by 12.5% [1].",
      "revised": "These results suggest that the graph neural network reduces error by 12.5% [1].",
      "edit_type": "grammar+terminology",
      "rationale": "Fix subject-verb agreement ('results suggest') and unify 'graph net' to locked 'graph neural network' while keeping 12.5% and [1].",
      "risk_flag": "none"
    }
  ],
  "uncertainty": [],
  "change_log": ["Indexed 1 sentence", "Audited via polish_auditor.py (0 errors)"]
}
```
