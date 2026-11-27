# 最小调用示例（仅作接口与流程示意）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，非平台正式案例。

## 输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "methods-example-001",
  "output_contract": {
    "required_fields": ["case_id", "status", "methods_section_text", "experiments_section_text", "parameter_table", "reproducibility_checklist", "limitations", "author_confirmation_needed", "uncertainty", "change_log"]
  }
}
```

## 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "methods-example-001",
  "status": "partial",
  "methods_section_text": "We optimize the network using AdamW with lr=0.0003 and seed=42 (configs/train.yaml).",
  "experiments_section_text": "Training converges to val_mae=0.015 in logs/train.log; GPU hardware model is unreported and awaits author confirmation.",
  "parameter_table": [{"name": "lr", "value": "0.0003", "unit": "dimensionless", "target": "AdamW", "source_file": "configs/train.yaml"}],
  "reproducibility_checklist": {"seed": "42", "command": "python train.py --config configs/train.yaml"},
  "limitations": ["Only validated on split seed=42; multi-seed variance unreported."],
  "author_confirmation_needed": ["Specify GPU model and driver version used in training."],
  "uncertainty": [{"item": "GPU model", "reason": "Not recorded in configs/train.yaml or logs/train.log."}],
  "change_log": ["Extracted facts via methods_auditor.py", "Audited parameter consistency (0 errors)"]
}
```
