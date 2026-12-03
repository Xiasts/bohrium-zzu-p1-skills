# 方法与实验六要素全量验收清单（SIX_ELEMENTS_CHECKLIST）

> 用途：在撰写或审校 `methods_section_text`、`experiments_section_text` 与 `methods_experiments.md` 时，逐项核对六大得分要素，确保无结构盲区、无猜数填补、无模糊套话。

---

## Element 1 — 核心流程与实现步骤（Method Pipeline & Steps）
1. **输入/输出契约清晰**：写明输入张量/特征/样本格式、预处理变换及输出预测对象。
2. **模块拆解与源码锚点**：每个算法组件（编码器、注意力层、损失函数、后处理）指向真实文件名或函数/类名（仅引用 `/input` 中实际存在的路径）。
3. **目标函数与优化策略**：若有公式、正则项或调度器（cosine/linear warmup），如实写出超参来源；未在代码中出现的正则项绝不凭记忆补写。
4. **训练 vs 推理分离**：分别写明训练阶段流程（前向、损失、反向、裁剪/早停）与推理阶段流程（解码策略、阈值、批大小或后处理）。
5. **验收标准**：读者仅凭本节即可画出端到端数据流并定位对应代码模块。

---

## Element 2 — 实验环境与软件栈（Experimental Setup & Environment）
1. **软件依赖锁定**：从 `requirements.txt`、`environment.yml`、`pyproject.toml` 或源码导入语句读取精确版本号（如 `torch==2.3.1`、`numpy==1.26.4`）；未标版本号的包明示 `unpinned`。
2. **硬件规格零猜补**：
   - 若日志明确打印 GPU 型号/数量/显存/CPU 核数，如实引用 `file:line`；
   - 若输入材料未记录硬件规格，**严禁脑补“8x NVIDIA A100”或“32 GB RAM”**，必须写明 `unreported` 并列入 `author_confirmation_needed`。
3. **随机性与确定性设置**：记录 `seed` 值、`cudnn.deterministic` 标志或多线程设置；未配置确定性标志时不可宣称“bit-exact deterministic”。
4. **运行入口命令**：给出可直接复跑的主脚本命令与关键 CLI 参数（如 `python train.py --config configs/train.yaml`）。

---

## Element 3 — 关键超参数与全量溯源表（Hyperparameters & `parameter_table`）
1. **五栏必备**：每行包含 `name`、`value`、`unit`、`target`、`source_file`（推荐附 `scope` 区分主模型与基线）。
2. **数值零偏差与科学计数法等价**：正文出现参数名时，其数值必须与 `parameter_table` 及源文件等价（如 `3e-4 == 0.0003`、`1,000 == 1000`）。
3. **跨基线同名参数隔离**：`configs/train.yaml` 的 `lr` 与 `configs/baseline.yaml` 的 `lr` 分别绑定各自 `source_file`，禁止混用或互相否定。
4. **覆盖与冲突分流**：
   - 有日志实锤的 CLI/运行时覆盖 → 写清初始配置与实测生效值 + `file:line`；
   - 无日志裁决的同名异值 → 并列差异来源并写入 `author_confirmation_needed`。
5. **缺失参数显式留白**：学习率调度器、权重衰减、早停耐心轮数若未在输入出现，标 `unreported` 而非填入“行业默认值 `weight_decay=0.01`”。

---

## Element 4 — 数据集版本与划分协议（Datasets, Preprocessing & Splits）
1. **版本与来源标识**：写明数据集名称、版本号或文件名、总样本数及类别/字段结构（仅限输入材料提及信息）。
2. **三分划分明细**：分开写清 `train` / `val` / `test` 比例或样本数（如 `80% / 10% / 10%`）；若材料仅给出训练集和验证集，明确声明 `test split unreported`。
3. **划分准则与防泄漏检查**：说明随机划分、按组/按患者/按时间切分，以及标准化/词表统计量是否仅在训练集拟合；未提供划分准则时标明“划分方式及潜在数据泄漏风险待作者确认”。
4. **清洗与过滤规则**：如实记录截断长度、缺失值处理、去重或采样策略；无预处理脚本时不得虚构“standard Z-score normalization”。

---

## Element 5 — 基线模型与同预算公平对照（Baselines & Fair Controls）
1. **基线身份与配置溯源**：列明每个基线的名称、来源配置/脚本路径与关键超参（不可把未运行的经典模型直接写进结果表）。
2. **四维公平性核对表**：
   - 同数据集划分（Same train/val/test split）？
   - 同评价口径（Same metric definition / averaging mode）？
   - 同训练与调参预算（Same epochs, batch budget, hyperparameter search steps）？
   - 同硬件/运行环境（Comparable hardware for runtime comparisons）？
3. **严禁无据宣称公平超越**：只要上述任一维度缺乏材料证实，必须在正文和 `limitations` 中明示 *“Equal compute/tuning budget across baselines is not verified in the provided artifacts; strict fair superiority cannot be claimed.”*，并将该核对项交入 `author_confirmation_needed`。

---

## Element 6 — 复现性清单与具体失效边界（Reproducibility & Failure-Mode Limitations）
1. **`reproducibility_checklist` 核心字段**：
   - `dependencies`: 锁定版本列表；
   - `seed`: 明确种子个数；单种子必须声明 *“Single fixed seed only; cross-seed variance is unreported.”*；
   - `data_split`: 划分比例与防泄漏状态；
   - `command`: 可执行命令或 `unreported`；
   - `missing_for_author`: 明确列出影响完整复现的缺失项（如硬件型号、测试集评估日志、基线预算）。
2. **具体失效边界（Failure-Mode Limitations）**：
   - 必须给出**可验证、与当前任务机理相关的具体失效触发条件**（例如：`[1] 单种子运行无法约束高方差样本切分下的性能波动；[2] 缺乏超长文本/高噪声分布外测试集，输入超出训练截断长度时性能退化未测；[3] 基线同预算未证实，吞吐/精度对比存在配置偏差风险`）。
   - **黑名单套话**：严禁仅写 *"Future work will explore more datasets and improve performance."* 充数。
