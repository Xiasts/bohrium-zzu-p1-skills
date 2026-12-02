---
name: methods-experiments-writer
description: >
  Fact-grounded Methods and Experiments authoring skill that extracts hyperparameters, seeds,
  dependencies, CLI flags, dataset splits, and logged metrics from genuine configs/code/logs
  (strictly excluding task.md and case.json), distinguishes logged configured-to-effective
  overrides from unexplained conflicts, enforces full 6-element coverage and prose-only outputs,
  and handles thin or unreadable materials gracefully via PARTIAL fallback.
version: 2.1.0
tags: [academic-writing, methods-section, experiments-section, reproducibility, parameter-audit]
---

# Methods & Experiments Writer — 代码/配置驱动与零编造实验章节写作技能

本 Skill 面向论文方法与实验章节写作任务，坚守四大准绳：**六要素完整（尤其第 6 要素：复现性清单与具体失效边界）、零脑补溯源（严格排除 `task.md`/`case.json` 提示词污染）、日志覆盖与未知冲突分离、纯净学术正文（零元对比/增益块）**。

> **容器路径约定**：容器固定挂载于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/methods_auditor.py` 调用。模板与反例详见 [`references/METHODS_REPRO_TEMPLATES.md`](references/METHODS_REPRO_TEMPLATES.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、方法与实验六要素写作蓝图（缺一不可）

成稿（`methods_section_text` / `experiments_section_text` 及 `/app/output/methods_experiments.md`）必须按工程顺序覆盖六类要素：
1. **核心流程与实现步骤（Steps / Pipeline）**：数据流向、模块接口、损失/目标公式依据及训练推理步骤，指向真实脚本模块。
2. **实验环境与软件栈（Experimental Setup）**：仅写输入中真实可见的库版本、硬件与运行入口；缺失 GPU 型号/显存时**严禁脑补“8x A100”**，一律标 `unreported` 并列入 `author_confirmation_needed`。
3. **关键超参数与 `parameter_table`**：每行含 `name`、`value`、`unit`、`target`、`source_file`；正文与表格数值等价（如 `3e-4 == 0.0003`），跨基线同名参数按各自 `source_file` 独立核对。
4. **数据集版本与划分协议（Datasets & Splits）**：分开写清 `train` / `val` / `test` 比例或样本数、划分依据与预处理逻辑；未说明部分如实留白。
5. **基线模型与同预算对照（Baselines & Fair Controls）**：核对划分、指标与调参/算力预算是否一致；**无同预算证据时，明示“不可断言公平超越”**。
6. **复现性清单与具体失效边界（Reproducibility & Failure Limitations）**：明确种子数量（单种子明示缺少跨种子方差）、确定性/运行命令、计算约束及**具体触发失效的场景边界**（禁止空写“未来工作将进一步改进”）。

---

## 二、零编造、提示词隔离与冲突仲裁铁律

- **严格隔离 `task.md` 与 `case.json`（0 params from prompt）**：`case.json` 仅用于读取 `case_id` 和 `output_contract`；`task.md` 仅用于读取写作语言、篇幅与交付格式要求。**绝不将提示词/契约中的示例键或说明当作真实实验参数、种子或指标**。
- **区分两类差异（Overrides vs Conflicts）**：
  - **已记录的配置覆盖（`configured_overrides`）**：若日志明确记录了 CLI/运行时覆盖（如 `logs/train.log:12` 记录 `Overriding lr from 0.0003 to 0.0001`），按 `file:line` 证据写清“初始配置值 → 实测生效值”；
  - **未解释冲突（`unexplained_conflicts`）**：无日志裁决的跨文件不一致，禁止私自选边或取平均，必须在正文并列差异与 `file:line` 并交入 `author_confirmation_needed`。
- **纯净正文输出（Prose-only Deliverable）**：主稿正文与 `methods_experiments.md` 严禁夹带“修改前后对比（Before vs After）”或“Skill Gain / 元评估增益块”；审计摘要仅写入 `change_log`。
- **三路输入分级回退（Path A / B / C）**：
  - **Path A（完整材料）**：代码+配置+日志齐全，产出完整六要素；
  - **Path B（纯文字/无实测指标精简输入）**：仅写可核实流程与已知配置，缺失指标/硬件标 `unreported` 并置 `status="partial"`；
  - **Path C（不可读/加密/扫描件材料）**：发现 `unreadable_files` 时**禁止输出 `status="failed"`**，必须产出 `status="partial"` 并列出无法解析文件与可用信息。

---

## 三、标准执行流程（预算 64 req / 900s）

1. **读契约（1 轮）**：读取 `/input/case.json`（仅提取 `case_id` 与 `output_contract` 全字段）与 `task.md`（仅提取写作范围/语言/文件名要求）。
2. **抽取实验事实（1 条命令）**：
```bash
python3 -B /skills/weekly-skill/scripts/methods_auditor.py extract /input --out /app/work/experiment_facts.json
```
核对 `coverage_mode`、`files_excluded`、`unreadable_files`、`configured_overrides` 与 `unexplained_conflicts`。
3. **成稿并早落盘**：先写含 `status="partial"` 的 `/app/output/result.json`（严格满足 `output_contract`）及 `/app/output/methods_experiments.md`；再补全六要素、复现性清单与具体失效边界。
4. **非阻塞一致性审计（1 条命令收尾）**：
```bash
python3 -B /skills/weekly-skill/scripts/methods_auditor.py audit \
  --result /app/output/result.json \
  --facts /app/work/experiment_facts.json \
  --case /input/case.json
```
默认 `audit` 仅在真实契约/JSON 错误（缺失文件、非法 JSON、`case_id` 不符、缺 `output_contract` 必需字段、非法 `status`）时 `exit 1`，质量与参数一致性提示写入 `warnings`（加 `--strict` 可做严格门禁）。确认 `0 errors` 且 `warnings` 已逐项核验后交付（存在未决作者确认项或不可读材料时保持 `status="partial"`）。

---

## 四、交付前快速自检清单（6 项）

1. **提示词隔离**：`task.md` 与 `case.json` 是否完全被排除于事实抽取之外（`0 params from prompt`）？
2. **六要素完整**：步骤、环境、参数、数据划分、基线同预算对照、复现性清单与具体失效边界是否全部独立覆盖？
3. **覆盖与冲突分离**：日志已证实的 `configured_overrides` 是否附带 `file:line` 证据，而未解释冲突已入 `author_confirmation_needed`？
4. **跨基线隔离与数值等价**：`parameter_table` 是否严格按各自 `source_file` 溯源，且与正文科学计数法数值完全对齐？
5. **薄案例与 Path C 降级**：无实测指标或材料不可读时是否保持 `status="partial"`（绝不猜补数字、绝不错误输出 `failed`）？
6. **纯净双件交付**：`/app/output/result.json` 与纯净章节稿 `/app/output/methods_experiments.md`（无元增益/改写前后对比块）是否同步就位？
