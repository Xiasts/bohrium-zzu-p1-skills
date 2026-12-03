---
name: methods-experiments-writer
description: >
  Fact-grounded Methods and Experiments authoring skill (v4.0). Guides native reading of genuine
  /input configs, code, scripts, and logs FIRST (strictly excluding task.md and case.json),
  separates logged configured-to-effective overrides (with file:line evidence) from unexplained
  conflicts, enforces complete 6-element coverage, cross-baseline parameter isolation, prose-only
  deliverables, and PARTIAL fallback for thin or unreadable materials.
version: 4.0.0
tags: [academic-writing, methods-section, experiments-section, reproducibility, parameter-audit]
---

# Methods & Experiments Writer (v4.0) — 原生精读、六要素完备与零编造写作规范

本 Skill 采用 **Native-First（原生直读优先）+ 轻量只读核验** 范式：先由模型直接精读 `/input` 真实代码、配置、脚本与运行日志（严格排除 `task.md`/`case.json` 提示词污染），再按需调用 `/skills/weekly-skill/scripts/methods_auditor.py` 作只读抽取与非阻塞一致性核查。

> **容器路径约定**：评测容器固定挂载于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/methods_auditor.py` 调用。全套可复用参考库位于 `references/`（10 份），按需查阅：
> - 结构与模板：[`SIX_ELEMENTS_CHECKLIST.md`](references/SIX_ELEMENTS_CHECKLIST.md)、[`SECTION_SKELETONS_CN_EN.md`](references/SECTION_SKELETONS_CN_EN.md)、[`METHODS_REPRO_TEMPLATES.md`](references/METHODS_REPRO_TEMPLATES.md)
> - 规则与文风：[`PARAM_AND_CONFLICT_RULES.md`](references/PARAM_AND_CONFLICT_RULES.md)、[`STYLE_AND_PROSE_GUIDE.md`](references/STYLE_AND_PROSE_GUIDE.md)、[`FAILURE_MODES_13.md`](references/FAILURE_MODES_13.md)
> - 示例与工具：[`WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)、[`EXAMPLES.md`](references/EXAMPLES.md)、[`USAGE.md`](references/USAGE.md)、[`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)

---

## 一、核心原则与提示词隔离铁律

1. **原生直读优先（Native-First Reading）**：不要依赖正则脚本替代工程理解。先列出并逐个通读 `/input` 下的真实工程文件，建立完整的模型流水线、调用入口、覆盖链与日志实测认知：
   - **配置与超参（`.yaml/.yml/.json/.toml/.ini/.cfg`）**：核对优化器、学习率、批大小、轮数、正则项与模块维度；
   - **源码与启动脚本（`.py/.sh`）**：核对模型定义、数据预处理/划分逻辑、`argparse` 默认值及 CLI `--flag` 覆盖关系；
   - **依赖与运行日志（`requirements.txt`、`.log/.txt/.csv/.tsv`）**：核对精确包版本、随机种子、样本数/划分与实测指标；
   - **论文/附录材料（`.md/.docx/.pdf`）**：提取背景协议细节，同时记录加密、损坏或无文字层的不可读文件（Path C）。
2. **严格隔离 `task.md` 与 `case.json`（0 params from prompt）**：
   - `case.json` **仅**用于提取 `case_id` 与 `output_contract`；`task.md` **仅**用于识别写作语言、目标章节、篇幅与输出路径要求；
   - **绝对禁止**把 `task.md` 或 `case.json` 中的示例超参、说明文字或契约键名当作真实实验参数、种子或指标写入正文与 `parameter_table`。
3. **纯净学术正文（Prose-only Main Deliverable）**：`methods_section_text`、`experiments_section_text` 及 `/app/output/methods_experiments.md` 必须为可直接投稿的纯净论文章节，**严禁夹带“修改前后对比（Before vs After）”或“Skill Gain / 元评估增益块”**；过程与核验摘要仅写入 `change_log`。
4. **跨基线同名参数隔离**：主模型配置（如 `configs/train.yaml`）与基线配置（如 `configs/baseline.yaml`）的同名参数（如 `lr`）必须严格按各自 `source_file` 独立核对与制表，绝不跨文件混淆或互判冲突。

---

## 二、方法与实验六要素写作蓝图（缺一不可）

成稿必须按可复现工程顺序独立覆盖以下六要素（详表见 `references/SIX_ELEMENTS_CHECKLIST.md` 与 `references/SECTION_SKELETONS_CN_EN.md`）：
1. **核心流程与实现步骤（Steps / Pipeline）**：写清输入输出契约、数据流向、模块接口、目标/损失函数依据与训练/推理步骤，每个可调组件锚定真实源码路径。
2. **实验环境与软件栈（Experimental Setup）**：仅记录真实可见的框架/库版本（`requirements.txt` / 导入语句 / 环境日志）与硬件规格；未报告 GPU 型号/显存时**严禁脑补“8x A100”**，一律标 `unreported` 并写入 `author_confirmation_needed`。
3. **关键超参数与 `parameter_table`**：每行含 `name`、`value`、`unit`、`target`、`source_file`；正文与表格数值逐字或数学等价（如 `3e-4 == 0.0003`），详规见 `references/PARAM_AND_CONFLICT_RULES.md`。
4. **数据集版本与划分协议（Datasets & Splits）**：明确 `train` / `val` / `test` 样本数或比例、划分方式（随机/分层/按时间）、防泄漏机制与预处理逻辑；缺项如实留白。
5. **基线模型与同预算对照（Baselines & Fair Controls）**：逐一核对本文与基线是否共享同一划分、评价指标及相同算力/调参预算；**缺乏同预算证据时，必须显式声明“不可断言严格公平超越”**。
6. **复现性清单与具体失效边界（Reproducibility & Failure Limitations）**：
   - `reproducibility_checklist` 须包含依赖版本、种子策略（单种子必须声明缺少跨种子方差）、划分协议、运行命令与未报告硬件项；
   - `limitations` 须写出**可定位的具体失效场景与边界条件**（如长序列显存瓶颈、跨分布偏移、单种子方差未知、基线预算不明），严禁空泛“future work”。

---

## 三、覆盖证据 vs 冲突仲裁与三路回退（Path A / B / C）

| 场景类别 | 判定信号 | 正文与 `result.json` 处置规范 | `status` |
|---|---|---|---|
| **已记录的配置覆盖（`configured_overrides`）** | 日志明文记录 CLI/运行时覆盖静态配置（如 `logs/train.log:2` 写 `Overriding lr from 0.0003 to 0.0001`） | 在正文与 `parameter_table` 按 `file:line` 写清“配置初值 → 实测生效值”，不作未决冲突 | `success` / `partial` |
| **未解释冲突（`unexplained_conflicts`）** | 同次运行跨文件同名异值且无日志裁决 | **严禁私自选一或取平均**！并列各文件 `file:line` 差异，放入 `author_confirmation_needed` | `partial` |
| **Path A（完整材料）** | 代码 + 配置 + 日志齐全 | 完整交付六要素正文、`parameter_table` 与 `reproducibility_checklist` | `success`（无缺口时） |
| **Path B（纯文字/无实测指标 Thin Case）** | 仅文字描述或配置，无运行日志/实测指标 | 仅写可核实流程与配置设定，缺失指标/硬件标 `unreported`；**绝不编造准确率或耗时** | `partial` |
| **Path C（不可读/加密/扫描件材料）** | `unreadable_files` 非空（加密 PDF、损坏 DOCX 等） | **严禁输出 `status="failed"`（FAIL）**！抢救可读文件事实，列出不可读文件清单与作者待办 | `partial` |

---

## 四、标准执行流程（预算 64 req / 900s）

### Step 0 — 读取契约与体裁要求（1 轮）
读取 `/input/case.json`（仅锁 `case_id` 与 `output_contract` 必需字段）与 `task.md`（仅锁写作语言、篇幅与输出路径）；严格遵循自定义 `output_contract` 字段名。
- 若 `case.json` 使用自定义字段结构（不含默认五键），严格按契约键名组装 `result.json`，切勿强行塞入未要求字段导致冗余冲突；
- 若使用默认结构，确保以下 10 个核心键齐全：`case_id`、`status`、`methods_section_text`、`experiments_section_text`、`parameter_table`、`reproducibility_checklist`、`limitations`、`author_confirmation_needed`、`uncertainty`、`change_log`。

### Step 1 — 原生精读真实材料 + 可选只读抽取
1. 直接通读 `/input` 下全部真实代码、配置、依赖与日志（跳过 `task.md`/`case.json`），梳理流水线、超参、覆盖链、基线条件与缺口；
2. 对每个数值逐一核对“出处文件 + 行号 + 适用范围（主模型 vs 基线）”，禁止凭印象补写未见字段；
3. 可选运行轻量只读辅助抽取核对遗漏（已内建 `task.md`/`case.json` 黑名单与内容指纹隔离）：
```bash
python3 -B /skills/weekly-skill/scripts/methods_auditor.py extract /input --out /app/work/experiment_facts.json
```

### Step 2 — 组装六要素并早落盘
1. 按 `references/STYLE_AND_PROSE_GUIDE.md` 与 `references/SECTION_SKELETONS_CN_EN.md` 写出纯净学术文本 `/app/output/methods_experiments.md`（若题目指定其他 `.md`/`.tex` 文件名则按要求同步写出）；
2. 正文仅包含方法流程、实验设置、实测结果、基线边界与复现限制，**绝对不写“Before vs After”或“Skill Gain”元说明**；
3. 先落盘含 `status="partial"` 的 `/app/output/result.json` 防超时，再补齐全部表格、清单与作者确认项。

### Step 3 — 非阻塞一致性核验（收尾）
```bash
python3 -B /skills/weekly-skill/scripts/methods_auditor.py audit \
  --result /app/output/result.json \
  --facts /app/work/experiment_facts.json \
  --case /input/case.json
```
默认 `audit` 仅在缺失文件、非法 JSON、`case_id` 不符、缺 `output_contract` 必需字段或非法 `status` 时 `exit 1`；参数一致性与结构建议输出至 `warnings`（加 `--strict` 可强制门禁）。确认 `0 errors` 且全部 `warnings` 已核验后定稿（有未决作者确认项、Path B 无指标或 Path C 不可读材料时诚实保持 `status="partial"`）。

---

## 五、交付前八项快速核对
1. `task.md` 与 `case.json` 是否被严格隔离，**0 条提示词键/示例数**混入 `parameter_table`？
2. 是否已完成 `/input` 真实工程文件的**原生通读**，而非仅依赖正则片段？
3. 六要素（步骤、环境、参数表、数据划分、基线同预算对照、复现性清单与具体失效边界）是否无一缺漏？
4. 日志已证明的 `configured_overrides` 是否附 `file:line`，未解释冲突是否全部入 `author_confirmation_needed`？
5. 跨基线同名参数是否按各自 `source_file` 独立核对，且正文数值与表格等价对齐？
6. 是否严禁编造 `8x A100`、未运行指标或空泛 `"future work"` 限制？
7. 纯文字/无指标（Path B）或不可读材料（Path C）是否走 `status="partial"`（绝不误标 `failed`）？
8. `/app/output/result.json` 与 `/app/output/methods_experiments.md` 是否均为纯净正文（零元增益/对比块）？

---

## 六、高频反模式即时拦截（详见 `references/FAILURE_MODES_13.md`）

| 常见错误 | 即时拦截规则 |
|---|---|
| 从 `task.md`/`case.json` 抽示例参数 | 仅读 `case_id`/`output_contract`/写作要求，**0 条进入参数表** |
| 猜补 GPU 型号或未运行准确率 | 硬件缺失写 `unreported`；无日志时走 Path B，绝不编造指标 |
| 把 `train.yaml` 与 `baseline.yaml` 混比 | 跨基线同名参数按各自 `source_file` 独立核对与制表 |
| 把已记录日志覆盖当成未决冲突 | `logs/*.log` 实证 `Overriding`/`effective` 归入 `configured_overrides` |
| `limitations` 只写 `"future work"` | 必须写出单种子方差、域偏移、序列长度或算力不对等具体失效边界 |
| 正文末尾附“改写前后对比/Skill Gain” | 主稿与 `.md` 只留纯净章节文本，摘要仅写 `change_log` |
| 材料不可读返回 `status="failed"` | 走 Path C 抢救可读事实、列 `unreadable_files`，交付 `status="partial"` |
