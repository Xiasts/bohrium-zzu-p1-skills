# 使用与方法说明（USAGE）

## 1. 适用范围与核心特性
- **聚焦方向**：由代码、配置、依赖文件、日志及输入描述自动抽取实验事实，生成完整 Methods & Experiments 章节（覆盖步骤、设置、参数、数据、对照、复现与限制六要素），严禁为了段落顺畅猜补任何数值。
- **输入格式支持**：单文件或 `/input` 目录下的 `.yaml/.yml`（无 PyYAML 时自动走键值降级解析）、`.json`、`.toml/.ini/.cfg`、`.py`（含 `argparse` 默认值与关键超参）、`.sh`（含 CLI `--flag` 参数）、`.log/.txt/.md/.csv/.tsv/.docx/.pdf`，以及自动补充扫描 `case.json`/`task.md` 中内嵌的实验条件。
- **输出契约兼容性**：优先遵循 `/input/case.json` 指定 `output_contract` 的全部字段，同时产出可编辑 Markdown 章节 `/app/output/methods_experiments.md`。

## 2. 命令与参数参考

### 2.1 抽取实验事实与冲突扫描
```bash
python3 /skills/weekly-skill/scripts/methods_auditor.py extract /input --out /app/work/experiment_facts.json
```
输出 `/app/work/experiment_facts.json`，包含：`parameters`、`seeds`、`dependencies`、`metrics_observed`、`splits_observed` 与 `parameter_conflicts`（跨文件参数同名不同值冲突清单）。

### 2.2 参数溯源与一致性审计
```bash
python3 /skills/weekly-skill/scripts/methods_auditor.py audit \
  --result /app/output/result.json \
  --facts /app/work/experiment_facts.json \
  --case /input/case.json
```
- **硬拦截检查**：JSON 合法性、`case_id` 一致、缺失 `case.json` 必需字段、同一 `source_file` 下参数值与事实源矛盾（支持科学计数法如 `3e-4 == 0.0003`）、引用不存在的配置文件；
- **非阻塞契约适配**：当 `case.json` 采用自定义字段（不含 `parameter_table`/`reproducibility_checklist`）时，仅作 warning 提示而不阻断 `exit 1`（如需强制严格结构门禁，可追加 `--strict`）。
