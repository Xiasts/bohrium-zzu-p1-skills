# 最小调用与正反对照示例（EXAMPLES）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，仅用于展示接口格式与写作边界，非真实实验数据。

## 一、输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "methods-example-001",
  "output_contract": {
    "required_fields": ["case_id", "status", "methods_section_text", "experiments_section_text", "parameter_table", "reproducibility_checklist", "limitations", "author_confirmation_needed", "uncertainty", "change_log"]
  }
}
```

## 二、标准输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "methods-example-001",
  "status": "partial",
  "methods_section_text": "We optimize the network using AdamW with initial lr=0.0003 (configs/train.yaml), overridden to effective lr=0.0001 at runtime (logs/train.log:2), and fixed seed=42.",
  "experiments_section_text": "Training converges to val_mae=0.0145 at epoch 50 (logs/train.log:3) under torch==2.3.1 (requirements.txt). GPU hardware and baseline tuning budget are unreported.",
  "parameter_table": [
    {"name": "lr_configured", "value": "0.0003", "unit": "dimensionless", "target": "AdamW", "source_file": "configs/train.yaml"},
    {"name": "lr", "value": "0.0001", "unit": "dimensionless", "target": "AdamW (effective)", "source_file": "logs/train.log"},
    {"name": "gpu_hardware", "value": "unreported", "unit": "device", "target": "execution host", "source_file": "author_confirmation_needed"}
  ],
  "reproducibility_checklist": {
    "dependencies": ["torch==2.3.1"],
    "seed": "42 (single seed; cross-seed variance unreported)",
    "command": "python train.py --config configs/train.yaml --lr 0.0001"
  },
  "limitations": ["Single seed=42 run cannot bound cross-seed variance; baseline comparison lacks equal-compute budget proof."],
  "author_confirmation_needed": ["Confirm GPU model/count and whether baseline used matched epochs/hyperparameter budget."],
  "uncertainty": [{"item": "GPU hardware model", "reason": "Omitted from configs and logs."}],
  "change_log": ["Extracted facts via methods_auditor.py (0 prompt params leaked).", "Audited consistency (0 errors)."]
}
```

## 三、好坏写法速查（Few-Shot）
- **Bad（编造硬件 + 含元增益块 + 空泛限制）**：*"We trained on 8x A100 GPUs with lr=0.001... Future work will improve performance. Before vs After Skill Gain: +15% clarity."*
- **Good（纯净正文 + 覆盖证据 + 具体失效边界）**：*"Training uses configs/train.yaml (lr=0.0003), overridden to lr=0.0001 in logs/train.log:2; hardware specs are unreported. Because only seed=42 is logged, sensitivity to initialization on noisy splits remains unverified."*
