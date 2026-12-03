# 中英双语方法与实验章节结构骨架（SECTION_SKELETONS_CN_EN）

> 说明：以下骨架严格遵循**纯净学术正文（Prose-only）**要求，不含任何“改写前后对比”或“Skill Gain”元说明。撰写时按 `task.md` 要求的语言与篇幅选用对应骨架，所有括号占位符必须替换为 `/input` 中的真实证据或 `unreported`。

---

## 一、英文长文完整骨架（Full Paper: Methods + Experiments）

### 1. Methods Section Skeleton (EN)
```markdown
## Methods

### Problem Formulation and Pipeline Architecture
Given [input representation from code/data], the proposed system [model/pipeline name] predicts [target output] through [N] sequential stages implemented in `[src/model.py]`. Specifically, [Stage 1 module] transforms raw inputs via [verified operation/preprocessing], followed by [Stage 2 module] which computes [core mechanism/loss equation if present in code].

### Training Configuration and Parameter Resolution
Model parameters are initialized and optimized using [optimizer from config] as specified in `[configs/train.yaml]` (summarized in Table 1). Specifically, [param_A]=[val_A] and [param_B]=[val_B]. Where runtime execution overrides static defaults, we report both values explicitly: [param_C] is configured as [cfg_val] in `[configs/train.yaml:L]` and overridden at runtime to [eff_val] in `[logs/train.log:L]`. Any cross-file parameter discrepancy lacking log resolution is flagged for author confirmation rather than resolved heuristically.
```

### 2. Experiments Section Skeleton (EN)
```markdown
## Experiments

### Datasets, Splits, and Software Environment
Experiments are executed under [exact packages from requirements.txt] on [hardware if logged, otherwise "hardware specifications unreported in the provided artifacts"]. The dataset is partitioned into [train/val/test split ratio or counts from logs/scripts]; [state split criterion/leakage guard or mark unreported].

### Baselines and Comparability Protocol
We compare against [baseline name(s) from configs/scripts] configured via `[configs/baseline.yaml]`. [If equal budget is verified, state matched epochs/tuning steps; otherwise state: "Because baseline training epochs and hyperparameter tuning budgets are not fully documented in the provided artifacts, strict equal-budget fairness cannot be established."]

### Observed Results and Reproducibility Scope
Logged execution in `[logs/train.log:L]` records [metric_name]=[metric_value] at [epoch/step] under a single random seed ([seed_val]). [If no logs exist (Path B): "No runtime execution logs are present in the input artifacts; therefore, empirical performance metrics are not reported."] Cross-seed variance cannot be bounded from a single-seed run.

### Limitations and Failure Boundaries
The current experimental evidence is bounded by three concrete failure scenarios: (1) sensitivity to random initialization under a single logged seed (`[seed_val]`), (2) unverified generalization under [domain-specific shift/input length/noise condition missing from logs], and (3) [baseline comparability or hardware timing ambiguity].
```

---

## 二、中文核心/学位论文骨架（Full Paper CN）

### 1. 方法章节骨架（CN）
```markdown
## 方法

### 整体流程与模块设计
针对[真实任务与输入格式]，本文构建了由[模块一]、[模块二]与[损失/输出模块]组成的端到端处理流程（对应源码 `[脚本路径]`）。输入经[已验证预处理步骤]后进入[核心模块]，在[目标函数/约束]下完成训练与推理。

### 参数配置与运行时覆盖说明
主实验优化器与训练超参依据 `[configs/train.yaml]` 设定（见表 1），核心配置包括学习率 `[val]`、批大小 `[val]` 与训练轮数 `[val]`。若运行脚本或日志发生参数覆盖，则按实证链如实列明：`[参数名]` 在 `[配置文件:行号]` 中配置为 `[初值]`，在 `[日志/脚本:行号]` 中生效为 `[实测值]`；未见日志裁决的跨文件冲突保留待作者确认，不作主观择一。
```

### 2. 实验章节骨架（CN）
```markdown
## 实验

### 实验环境、数据集与划分协议
实验基于 `[requirements.txt 中的精确依赖版本]` 运行；硬件型号与显存规格在输入材料中[已记录为 X / 未提供（unreported）]。数据集按 `[train/val/test 比例或样本数]` 划分，[写明划分方式与防泄漏措施，或标明未说明部分]。

### 基线设置与公平对照条件
对照基线依据 `[configs/baseline.yaml]` 独立配置参数，与主模型各自按源文件核验。[若缺同预算证据，明确写明：鉴于输入材料未完整给出基线模型的训练轮数与调参预算，当前对照不作严格同预算公平超越断言。]

### 实测结果与复现边界
根据 `[logs/train.log:行号]` 记录，模型在单一种子 `seed=[val]` 下于第 `[N]` 轮取得 `[metric]=[val]`。[若为无日志薄案例：当前仅提供配置与源码，未见运行日志，故不报告任何实测性能数值。]

### 复现性与失效边界分析
当前结论受限于以下具体失效边界：（1）仅见单一种子运行日志，跨种子方差未知；（2）在[具体极端条件，如长序列截断/分布外噪声/高缺失率]下的稳定性尚未经过实验验证；（3）缺少硬件耗时与基线同预算对照日志，复现及效率对比需作者补充确认。
```

---

## 三、消融实验与复现性附录骨架（Ablation & Reproducibility Appendix）

```markdown
### Ablation and Sensitivity Scope
Ablation configurations are tracked strictly against their source files (`[configs/ablation_*.yaml]` or `[scripts/ablation.sh]`). Where an ablation configuration alters only `[param]` relative to the primary run (`[val_base]` -> `[val_abl]`) and corresponding log outputs exist (`[logs/ablation.log:L]`), we report the exact delta under matched seed (`[seed]`). Configurations lacking execution logs are documented solely as planned variants (`unreported` outcomes).

### Reproducibility Statement
- **Code & Config Artifacts**: `[list of scanned genuine files]`
- **Software Stack**: `[exact versions from requirements.txt]`
- **Hardware & Runtime**: `[logged specs or unreported]`
- **Randomness Control**: `[single seed / multi-seed list + deterministic flags]`
- **Pending Author Confirmations**: `[numbered items from author_confirmation_needed]`
```

---

## 四、短篇会议/薄案例精简骨架（Path B & Path C）
- **Path B（纯文字/无日志配置）**：合并“Method Pipeline & Configured Protocol”，保留 6 要素子标题，在 Experiments 中明确声明 *“Empirical metrics, hardware specifications, and multi-seed statistics are unreported pending execution logs.”*，并保持 `status="partial"`。
- **Path C（部分材料不可读）**：先列出可读文件抽出的确定性流程与参数，再专段写明不可读文件清单（如加密/损坏 PDF）与待补充项，**绝不输出 `failed`**，保持 `status="partial"`。
