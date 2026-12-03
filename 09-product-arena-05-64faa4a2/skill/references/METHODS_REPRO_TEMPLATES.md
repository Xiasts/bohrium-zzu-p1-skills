# 方法与实验章节可复用模板集（METHODS_REPRO_TEMPLATES）

> 说明：本模板集覆盖参数溯源表、六要素复现性检查表、日志覆盖与冲突展示及作者追问清单。搭配 [`SIX_ELEMENTS_CHECKLIST.md`](SIX_ELEMENTS_CHECKLIST.md) 与 [`SECTION_SKELETONS_CN_EN.md`](SECTION_SKELETONS_CN_EN.md) 使用；正文输出只保留纯净学术段落，不含元对比块。

---

## 一、溯源驱动参数表模板（`parameter_table`）

| Parameter | Value | Unit | Target Module | Scope / Evidence | Source File |
|---|---|---|---|---|---|
| `lr_configured` | `0.0003` (`3e-4`) | dimensionless | AdamW optimizer | Nominal config (`configs/train.yaml:1`) | `configs/train.yaml` |
| `lr` | `0.0001` | dimensionless | AdamW optimizer | Effective CLI override (`logs/train.log:2`) | `logs/train.log` |
| `batch_size` | `32` vs `64` | samples | DataLoader | Unresolved conflict (flagged) | `author_confirmation_needed` |
| `baseline.lr` | `0.01` | dimensionless | Baseline optimizer | Separate baseline config | `configs/baseline.yaml` |
| `epochs` | `50` | epochs | Training loop | Early-stop unreported | `configs/train.yaml` |
| `seed` | `42` | integer | Global PRNG | Single-run only | `configs/train.yaml` |
| `gpu_hardware` | `unreported` | device | Execution host | Missing in logs | `author_confirmation_needed` |

---

## 二、复现性检查表与具体失效边界写法（第 6 要素核心）

- **必核六栏**：
  1. `dependencies`：锁定真实可见包版本（如 `torch==2.3.1`），缺版本号标 `unpinned`；
  2. `seed_policy`：明确种子个数；单种子必须声明 *“Results reflect a single fixed seed (`42`); cross-seed variance is not evaluated.”*；
  3. `data_splits_and_leakage_guard`：列明 `train`/`val`/`test` 比例、划分规则及防泄漏措施；
  4. `baseline_comparability`：核对同划分、同指标、同算力/调参预算（无证据时禁止断言公平超越）；
  5. `compute_and_runtime`：仅写实测耗时/资源；缺失硬件显式留 `unreported`；
  6. `limitations`：必须写**具体可复现的失效场景与边界条件**（例如样本分布偏移、长序列显存溢出、单种子方差未知、无同预算基线），禁止“future work will explore more datasets”等空话。

---

## 三、覆盖证据 vs 作者追问模板

- **已日志覆盖（写入正文与 `change_log`，不标未决冲突）**：
  - *“The nominal learning rate `0.0003` (`configs/train.yaml:1`) was overridden at runtime to `0.0001` (`logs/train.log:2`).”*
- **未解释冲突 / 缺失（写入 `author_confirmation_needed`）**：
  1. **[未决冲突 · `batch_size`]**：`configs/train.yaml:2` 为 `32`，`scripts/ablation.sh:4` 为 `64`，日志未见生效记录；请确认主实验实际取值。
  2. **[硬件缺口 · 计算资源]**：输入文件未记录 GPU 型号、卡数与单轮耗时，请补充实测硬件配置。
  3. **[基线同预算核对]**：`configs/baseline.yaml` 未附运行日志，请确认基线是否采用同划分与同调参预算。
  4. **[Path C 不可读材料]**：`[filename]` 无法解析（加密/损坏/纯扫描 PDF），请提供可机读文本版本；当前保留 `status="partial"`。
