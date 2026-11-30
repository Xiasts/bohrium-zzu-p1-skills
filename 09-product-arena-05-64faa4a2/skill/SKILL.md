---
name: methods-experiments-writer
description: >
  Fact-grounded Methods and Experiments authoring skill that extracts hyperparameters, seeds,
  dependencies, CLI flags, dataset splits, and logged metrics from code/configs/logs/task inputs,
  enforces full 6-element experimental coverage and table-to-prose numerical parity, surfaces
  conflicts or missing details in author_confirmation_needed rather than inventing numbers, and
  exports /app/output/result.json plus editable Markdown chapters.
version: 2.0.0
tags: [academic-writing, methods-section, experiments-section, reproducibility, parameter-audit]
---

# Methods & Experiments Writer — 代码/配置驱动与零编造实验章节写作技能

本 Skill 面向论文方法与实验章节写作任务，死守四大高分准绳：**六类要素写得全（步骤、设置、参数、数据、对照、复现与限制）、配置代码日志写得准（绝不为了段落流畅私自填数）、步步执行复现得着（版本、种子、划分与命令链可照搬重跑）、材料缺口追问得住（冲突与缺失显式列出而非脑补）**。

> **容器路径约定**：评测容器安装于 `/skills/weekly-skill`，脚本通过 `python3 /skills/weekly-skill/scripts/methods_auditor.py` 调用（本地测试改用相对路径）。详细参数表与追问模板见 [`references/METHODS_REPRO_TEMPLATES.md`](references/METHODS_REPRO_TEMPLATES.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、方法与实验六要素写作蓝图（缺一不可）

成稿（及 `/app/output/methods_experiments.md`）必须按可执行的工程顺序完整覆盖六类要素：
1. **核心流程与实现步骤（Steps / Method Pipeline）**：写清数据流向、模块接口、公式或损失函数依据，以及关键训练/推理伪步骤；每个可调组件指向真实脚本模块。
2. **实验环境与软件栈（Experimental Setup）**：列出输入中真实可见的框架/库版本（来自 `requirements.txt` / 环境配置 / 导入语句）、硬件信息与运行入口；未提供的硬件型号（GPU 型号/显存）**严禁脑补“8x A100”**，一律标 `unreported` 并记入 `author_confirmation_needed`。
3. **关键超参数与全量对照表（Hyperparameters & `parameter_table`）**：表中每行须带 `name`、`value`、`unit`、`target`、`source_file`；**正文与表格数值必须逐字等价**（如 `3e-4 == 0.0003`）。
4. **数据集版本、预处理与划分协议（Datasets & Splits）**：分开写清 `train` / `val` / `test` 比例或样本数、划分依据（随机/分层/按时间）及归一化清洗逻辑；若仅给出部分比例，诚实标明未说明部分。
5. **基线模型与同预算对照条件（Baselines & Fair Controls）**：逐一核对本文与基线是否在同一划分、相同评价指标、相同计算/超参调优预算下对比；**缺乏证据证明同预算时，必须明示“不可直接断言公平超越”**。
6. **复现性清单与失效边界（Reproducibility & Failure-Mode Limitations）**：整理种子数量（单种子需明示缺少跨种子方差）、确定性/评测脚本命令、计算瓶颈与具体失败边界条件（避免泛泛而谈“未来会进一步改进”）。

---

## 二、零编造与冲突仲裁铁律

- **代码/配置/日志唯一事实源**：任何超参、轮数、数据划分和指标数值必须出自真实文件；**绝对禁止为行文流畅补齐缺数**。
- **跨文件冲突不私自选边**：若 `train.yaml` 与 `run.sh` 默认参数或正文草稿不一致（`parameter_conflicts`），不得擅自挑顺眼的值掩盖，必须在文中并列差异文件与行号，并将裁决交入 `author_confirmation_needed`。
- **区分实测日志 vs 未运行设计**：日志实测指标须标注来源日志文件与迭代轮次/条件；仅有配置或脚本而无运行日志时，**绝不可补造实测准确率或耗时**。
- **严格适配 `case.json` `output_contract`**：若 `/input/case.json` 指定了特定字段名（包含自定义结构），严格保留并填充全字段；先写 `status="partial"` 防超时。

---

## 三、标准执行流程（预算 64 req / 900s）

### Step 0 — 读契约与盘点实验资产
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），记录 `case_id`、`output_contract` 全部字段，以及待写作范围（Methods / Experiments / Ablation / Reproducibility Appendix）。

### Step 1 — 全格式实验事实自动化抽取（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/methods_auditor.py extract /input --out /app/work/experiment_facts.json
```
脚本支持 `.yaml/.yml/.json/.toml/.ini/.cfg/.py/.sh/.log/.txt/.md/.csv/.tsv/.docx/.pdf` 以及嵌入在 `case.json`/`task.md` 里的参数与指标线索，输出 `parameters`、`seeds`、`dependencies`、`metrics_observed`、`splits_observed` 与 `parameter_conflicts`。

### Step 2 — 成稿组装与早落盘
1. 核对 `experiment_facts.json`：锁定所有可证实参数与 `conflicts`；把硬件缺失、单种子缺口、基线预算不明项整理为可答复的 `author_confirmation_needed` 清单；
2. 写出 `/app/output/result.json`（先存 `status="partial"` 并严格匹配 `output_contract` 全字段），同时输出直接可用的论文章节 Markdown `/app/output/methods_experiments.md`（若要求 LaTeX 可在同文件或附带 `.tex` 中给出 clean 段落）。

### Step 3 — 溯源与数值一致性审计（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/methods_auditor.py audit \
  --result /app/output/result.json \
  --facts /app/work/experiment_facts.json \
  --case /input/case.json
```
核验要点：`case_id` 与 `output_contract` 全字段齐全、`parameter_table` 引用 `source_file` 真实存在且数值零偏差、正文出现参数名时数值不走样。修复全部 `errors`（存未决作者确认项时诚实保持 `status="partial"` 或在全确认时置 `"success"`）后结束。

---

## 四、交付前快速自检清单（6 项）
1. 六类要素（步骤 / 环境 / 参数 / 数据划分 / 基线对照条件 / 复现与限制）是否全部独立清晰覆盖？
2. 是否存在任何一个未经配置文件、代码或日志佐证的猜补数值？
3. 所有发现的跨文件参数冲突、缺数、未证实同预算基线是否都写进了 `author_confirmation_needed` / `uncertainty`？
4. 正文叙述、参数表与配置原文的数值/单位是否完全对齐（含科学计数法等价检查）？
5. 是否如实区分了“日志已实测结果”与“待跑脚本设计”？
6. `/app/output/result.json` 与 `/app/output/methods_experiments.md` 是否同时就位？
