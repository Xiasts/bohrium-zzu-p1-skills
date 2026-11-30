# 方法与实验章节可复用模板集（METHODS_REPRO_TEMPLATES）

> 说明：本模板集覆盖参数溯源表、六要素复现性检查表、多配置冲突展示与作者追问清单，可直接并入科研论文补充材料或正文草稿。

---

## 一、溯源驱动参数表模板（`parameter_table`）

| Parameter | Value | Unit | Target Module | Condition / Scope | Source File |
|---|---|---|---|---|---|
| `lr` | `0.0003` (`3e-4`) | dimensionless | AdamW optimizer | Primary run | `configs/train.yaml` |
| `batch_size` | `32` | samples | DataLoader | Training split | `configs/train.yaml` |
| `epochs` | `50` | epochs | Training loop | Early-stop unreported | `configs/train.yaml` |
| `seed` | `42` | integer | Global PRNG | Single-run only | `configs/train.yaml` |
| `gpu_hardware` | `unreported` | device | Execution host | Missing in logs | `author_confirmation_needed` |

---

## 二、复现性检查表与失败场景限制写法

- **必核六栏**：
  1. `dependencies`：锁定核心包及准确版本号（如 `torch==2.3.1`），缺失版本号标 `unpinned`；
  2. `seed_policy`：明确报告了几个随机种子；单种子必须写清 *“Results reflect a single fixed seed (`42`); cross-seed variance is not evaluated.”*；
  3. `data_splits_and_leakage_guard`：说明划分比例、分层方式与是否确认零数据泄漏；
  4. `baseline_comparability`：核对基线是否采用同数据划分、同评估口径、同调参/算力预算；
  5. `compute_and_runtime`：记录实测运行时间或资源约束，缺失硬件规格显式留白；
  6. `limitations`：列出具体触发失效的边界场景（而非空话“未来工作将拓展模型能力”）。

---

## 三、作者追问清单模板（`author_confirmation_needed`）

遇到冲突或缺口时，按“缺失/冲突对象 → 已观测事实 → 需确认事项”三段格式追问，避免笼统提问：

```markdown
1. **[超参冲突 · `lr`]**：`configs/train.yaml` 设定 `lr=0.0003`，而 `scripts/run.sh` 传递 `--lr 0.001`。请确认正式实验报告采用哪一组学习率。
2. **[硬件缺口 · 计算资源]**：输入配置文件与日志未记录 GPU 型号、卡数及单 epoch 耗时。请补充实际硬件环境以免影响效率与可比性评估。
3. **[基线对照条件]**：当前材料未见基线模型在同划分上的超参调优预算说明，请确认是否为同等训练轮数/显存预算下的公平对照。
```
