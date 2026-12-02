# 使用与方法说明（USAGE）

## 1. 适用范围与核心特性
- **聚焦方向**：从真实代码、配置文件、依赖清单、运行日志与实验文本中抽取可核验事实，生成覆盖六要素（步骤、环境、参数、数据划分、基线对照、复现性清单与具体失效边界）的纯学术正文与结构化结果。
- **提示词与契约隔离**：`methods_auditor.py extract` 通过文件名黑名单（`case.json`、`task.md`、`prompt.md` 等）与内容指纹双重拦截，保证**从提示词与契约中抽取 0 条伪参数/伪指标**；`case.json` 仅在 `audit` 时用于校验 `case_id` 与 `output_contract`。
- **输出纯净性**：主正文（`methods_section_text`、`experiments_section_text`、`methods_experiments.md`）只包含可直接投稿的纯净章节文本，严禁插入“改写前后对比”或“Skill Gain”元说明。

## 2. 命令与参数参考

### 2.1 抽取实验事实、日志覆盖与冲突扫描
```bash
python3 -B /skills/weekly-skill/scripts/methods_auditor.py extract /input --out /app/work/experiment_facts.json
```
输出 `/app/work/experiment_facts.json`，包含：
- `coverage_mode`（`full` / `config_only_no_metrics` / `prose_only_no_metrics` / `unreadable_partial` / `empty`）
- `files_scanned`、`files_excluded`、`unreadable_files`
- `parameters`、`seeds`、`dependencies`、`metrics_observed`、`splits_observed`
- `configured_overrides`（带日志 `file:line` 证据的配置覆盖链）与 `unexplained_conflicts`（需交 `author_confirmation_needed` 的未解释冲突）

### 2.2 非阻塞参数溯源与契约审计
```bash
python3 -B /skills/weekly-skill/scripts/methods_auditor.py audit \
  --result /app/output/result.json \
  --facts /app/work/experiment_facts.json \
  --case /input/case.json
```
- **默认模式（非阻塞 `exit 0/1`）**：仅在缺失文件、非法 UTF-8 JSON、`case_id` 不一致、缺少 `case.json` 的 `output_contract` 必需字段或非法 `status` 时返回 `exit 1`；参数值差异、缺失可选字段、正文元评注或空泛限制等启发式检查均写入 `warnings`（`exit 0`）。
- **严格模式（`--strict`）**：将启发式参数一致性和结构完整性诊断提升为 `errors`（`exit 1`），适合本地回归门禁。
- **跨基线隔离**：参数表按每行声明的 `source_file` 独立比对（绝不跨文件拿 `train.yaml` 去否定 `baseline.yaml` 的同名参数）。
