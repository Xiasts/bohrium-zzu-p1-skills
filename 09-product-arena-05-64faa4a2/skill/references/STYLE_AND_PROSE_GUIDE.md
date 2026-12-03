# 学术文风、纯净正文与数值对齐规范（STYLE_AND_PROSE_GUIDE）

> 核心目标：产出的 `methods_section_text`、`experiments_section_text` 与 `methods_experiments.md` 达到顶会/期刊可直接录用的干净学术文风，零元话语污染、零浮夸修辞、零表文不一致。

---

## 一、纯净正文原则（Prose-Only Deliverable）

1. **严禁正文元评注与增益块**：
   - 绝对禁止在正文中出现 `Before vs After`、`Skill Gain`、`Improvement over Baseline Draft`、`Audit Summary`、`Changes Made` 等任何对比/自吹/元过程块；
   - 过程记录只放在 `result.json` 的 `change_log` 字段中；`methods_experiments.md` 只保留标题、正文段落、参数表、复现性检查表与作者待确认附注（若要求）。
2. **客观工程口吻，禁止情绪化营销词**：
   - 删除 *"dramatically outperforms"*, *"achieves extraordinary accuracy"*, *"state-of-the-art without doubt"*, *"seamlessly"*, *"groundbreaking"*；
   - 替换为精确事实陈述：*"reaches val_mae=0.0145 at Epoch 50 (`logs/train.log:2`) under a single fixed seed (`42`)"*。

---

## 二、时态、语态与精确表达对照

| 章节模块 | 推荐时态与句法 | 禁止写法 |
|---|---|---|
| **方法架构与数学定义** | 一般现在时（Present tense）：*"The encoder maps input tokens via..."* | 混用将来时“我们将尝试……” |
| **已执行实验与日志指标** | 一般过去时（Past tense）：*"Training converged to `val_mae=0.0145` (`logs/train.log:2`)."* | 把配置当实测：“模型在 50 轮后必定达到……” |
| **未提供或未运行项** | 明确诚实陈述：*"GPU hardware specifications are unreported in the provided artifacts."* | 模糊含混：“在标准 GPU 集群上运行” |
| **基线公平边界** | 条件限定句：*"Because baseline tuning budgets are undocumented, equal-budget superiority is not claimed."* | 无据宣称：“显著超越所有基线模型” |

---

## 三、表格与正文数值一致性（Table-to-Prose Parity）

1. **同名同值**：正文中每次提到 `lr`、`batch_size`、`epochs`、`seed` 等参数名，紧邻必须给出与 `parameter_table` 数学等价的值（`3e-4 == 0.0003`、`1e-3 == 0.001`）。
2. **单位与范围明示**：数据划分须写清是百分比（`80% / 10% / 10%`）还是绝对样本数（`800 / 100 / 100`）；指标须保留原始口径（`val_mae` 不可擅自改称 `test_mae`）。
3. **括号溯源附注**：在技术报告与可复现稿中，于关键数值后用轻量括号标注来源（如 `(`configs/train.yaml`)`、`(`logs/train.log:2`)`），既可核验又不破坏行文流畅。

---

## 四、高分句式微调示例（Good vs Bad）

- **Bad（猜补硬件 + 空洞限制 + 元对比）**：
  *"We trained our model on 8x A100 GPUs with lr=0.0003. Future work will validate on more datasets. [Before vs After: added reproducibility section (+30% completeness)]."*
- **Good（纯净正文 + 诚实边界 + 具体失效点）**：
  *"The model is trained with AdamW (`lr=0.0003`, `batch_size=32`, `epochs=50`, `seed=42`; `configs/train.yaml`) under `torch==2.3.1` and `numpy==1.26.4` (`requirements.txt`), reaching `val_mae=0.0145` at Epoch 50 (`logs/train.log:2`). Hardware specifications and baseline compute budgets are unreported; furthermore, reliance on a single seed (`42`) leaves initialization variance across noisy or out-of-distribution splits unquantified."*
