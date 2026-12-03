# 完整端到端合成示例（WORKED_EXAMPLE_FULL）

> **声明**：以下全部输入文件、日志与输出均为 **【合成教学示例 / SYNTHETIC EXAMPLE】**，仅用于演示原生精读、覆盖与冲突分离、跨基线隔离、纯净正文与 6 要素结构，非真实平台评测案例。

---

## 一、模拟 `/input` 目录内容（【合成教学示例】）

1. **`configs/train.yaml`**：
   ```yaml
   lr: 0.0003
   batch_size: 32
   epochs: 50
   seed: 42
   ```
2. **`configs/baseline.yaml`**：
   ```yaml
   lr: 0.01
   batch_size: 64
   ```
3. **`scripts/ablation.sh`**：
   ```bash
   python train.py --config configs/train.yaml --lr 0.0001 --batch_size 64
   ```
4. **`logs/train.log`**：
   ```text
   Overriding lr from 0.0003 to 0.0001
   Split train 80% / val 10% / test 10%
   Epoch 50 val_mae=0.0145
   ```
5. **`requirements.txt`**：
   ```text
   torch==2.3.1
   numpy==1.26.4
   ```
6. **被严格隔离的文件（0 params extracted）**：`case.json`（仅读取 `case_id` 与 `output_contract`）与 `task.md`（仅读取语言与交付格式要求）。

---

## 二、差异拆解判断（Native Reading Output）

- **`lr`（主模型）**：`configs/train.yaml:1` 为 `0.0003`，`scripts/ablation.sh:1` 传入 `--lr 0.0001`，`logs/train.log:1` 明确记录 `Overriding lr from 0.0003 to 0.0001` → **归类为 `configured_overrides`（非未决冲突）**。
- **`lr`（基线）**：`configs/baseline.yaml:1` 为 `0.01` → **归类为基线独立配置（`source_file: configs/baseline.yaml`），不与主模型混判冲突**。
- **`batch_size`（主模型）**：`configs/train.yaml:2` 为 `32`，`scripts/ablation.sh:1` 为 `64`，日志未见生效记录 → **归类为 `unexplained_conflicts`，写入 `author_confirmation_needed`**。
- **硬件规格与基线预算**：日志未记录 GPU 型号、单轮耗时与基线训练轮数 → 标 `unreported`，纳入 `author_confirmation_needed` 与 `status="partial"`。

---

## 三、纯净可编辑章节交付 `/app/output/methods_experiments.md`（【合成教学示例】）

```markdown
## Methods

The training pipeline executes `train.py` with the AdamW configuration defined in `configs/train.yaml`. As documented in `configs/train.yaml:1` and `logs/train.log:1`, the nominal learning rate of `0.0003` (`3e-4`) was explicitly overridden at runtime via `scripts/ablation.sh:1` to an effective learning rate of `0.0001` for `epochs=50` and fixed random `seed=42`. A batch size discrepancy remains unresolved between `configs/train.yaml:2` (`batch_size=32`) and `scripts/ablation.sh:1` (`--batch_size 64`), as runtime logs do not confirm the effective batch size.

## Experiments

Experiments were executed under `torch==2.3.1` and `numpy==1.26.4` (`requirements.txt`); GPU hardware specifications and runtime duration are unreported in the provided artifacts. The dataset follows an `80% / 10% / 10%` train/validation/test split (`logs/train.log:2`), though stratification and leakage-guard details are undocumented. Under the single fixed seed `42`, training reached `val_mae=0.0145` at Epoch 50 (`logs/train.log:3`).

For baseline comparison, `configs/baseline.yaml` specifies a separate configuration (`lr=0.01`, `batch_size=64`). Because baseline execution logs, epoch counts, and hyperparameter search budgets are absent from the provided artifacts, strict equal-budget superiority is not claimed.

### Reproducibility Checklist and Failure Limitations
Reproducibility is constrained by three concrete boundary conditions: (1) results stem from a single seed (`42`), leaving cross-seed initialization variance unquantified; (2) the unresolved `batch_size` conflict (`32` vs. `64`) prevents exact batch-schedule replication without author confirmation; and (3) missing hardware logs and baseline runtime records preclude throughput parity verification.
```

---

## 四、配套结构化交付 `/app/output/result.json`（【合成教学示例】）

```json
{
  "case_id": "methods-synthetic-full-01",
  "status": "partial",
  "methods_section_text": "The training pipeline executes train.py per configs/train.yaml (nominal lr=0.0003, epochs=50, seed=42), where logs/train.log:1 confirms a runtime override to effective lr=0.0001. A batch_size discrepancy (32 in configs/train.yaml:2 vs. 64 in scripts/ablation.sh:1) lacks log resolution and requires author confirmation.",
  "experiments_section_text": "Under torch==2.3.1 and numpy==1.26.4 (requirements.txt) with an 80% / 10% / 10% train/val/test split (logs/train.log:2), training reached val_mae=0.0145 at Epoch 50 (logs/train.log:3) for seed=42. Baseline configs/baseline.yaml uses lr=0.01 and batch_size=64, but equal-budget parity and GPU hardware remain unreported.",
  "parameter_table": [
    {"name": "lr_configured", "value": "0.0003", "unit": "dimensionless", "target": "AdamW (nominal)", "source_file": "configs/train.yaml"},
    {"name": "lr", "value": "0.0001", "unit": "dimensionless", "target": "AdamW (effective override)", "source_file": "logs/train.log"},
    {"name": "epochs", "value": "50", "unit": "epochs", "target": "training loop", "source_file": "configs/train.yaml"},
    {"name": "seed", "value": "42", "unit": "integer", "target": "PRNG", "source_file": "configs/train.yaml"},
    {"name": "baseline.lr", "value": "0.01", "unit": "dimensionless", "target": "baseline optimizer", "source_file": "configs/baseline.yaml"},
    {"name": "gpu_hardware", "value": "unreported", "unit": "device", "target": "execution host", "source_file": "author_confirmation_needed"}
  ],
  "reproducibility_checklist": {
    "dependencies": ["torch==2.3.1", "numpy==1.26.4"],
    "seed": "42 (single seed; cross-seed variance unreported)",
    "data_split": "train 80% / val 10% / test 10% (stratification unreported)",
    "configured_overrides": ["lr: 0.0003 (configs/train.yaml:1) -> 0.0001 (logs/train.log:1)"],
    "missing_for_author": ["batch_size effective value (32 vs 64)", "GPU hardware model", "baseline compute budget"]
  },
  "limitations": [
    "Single fixed seed (42) run cannot bound initialization variance.",
    "Unresolved batch_size conflict (32 vs 64) blocks exact gradient-step replication.",
    "Absent baseline execution logs and hardware specs prevent equal-compute fairness claims."
  ],
  "author_confirmation_needed": [
    "[Conflict: batch_size] configs/train.yaml:2 specifies 32 while scripts/ablation.sh:1 passes 64 without log confirmation; confirm which value produced val_mae=0.0145.",
    "[Missing: hardware] Confirm GPU model, count, and wall-clock runtime.",
    "[Missing: baseline] Confirm baseline epoch budget and whether splits match logs/train.log:2."
  ],
  "uncertainty": [
    {"item": "effective batch_size", "reason": "Conflict between configs/train.yaml:2 and scripts/ablation.sh:1 with no log confirmation."},
    {"item": "GPU hardware", "reason": "Not recorded in configs or logs."}
  ],
  "change_log": [
    "Read genuine /input files natively while excluding task.md and case.json.",
    "Separated logged lr override (logs/train.log:1) from unexplained batch_size conflict.",
    "Audited via methods_auditor.py (0 errors)."
  ]
}
```

---

## 五、薄案例与不可读材料简明示例（Path B / Path C，【合成教学示例】）

### Path B：仅文字描述与配置、无实测日志
- **输入**：仅含 `configs/train.yaml`（`lr: 0.0005`, `epochs: 30`）与 `model.py`，无 `.log`/`.csv`。
- **交付要点**：
  - `status`: `"partial"`；
  - `experiments_section_text`: *"Configuration `configs/train.yaml` schedules 30 epochs at `lr=0.0005`; however, no execution logs or dataset split records are present in the input artifacts, so runtime metrics, hardware specifications, and baseline comparisons remain unreported."*；
  - `author_confirmation_needed`: `["Provide training/validation execution logs, dataset split counts, and random seed(s)."]`。

### Path C：存在加密或损坏 PDF（`unreadable_files` 非空）
- **输入**：`appendix_results.pdf` 损坏或加密无文本层，同时存在 `requirements.txt`（`torch==2.3.1`）。
- **交付要点**：
  - `status`: `"partial"`（**绝不置 `"failed"`**）；
  - `methods_section_text`: 如实抢救可读依赖 `torch==2.3.1` (`requirements.txt`)，明确说明 `appendix_results.pdf` 无法提取正文，未编造任何参数或指标；
  - `limitations`: `["Primary experimental appendix appendix_results.pdf could not be parsed (encrypted or missing text layer), preventing verification of hyperparameters, splits, and metrics."]`。
