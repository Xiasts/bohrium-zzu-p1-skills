# 参数抽取、科学计数法等价与冲突仲裁规则（PARAM_AND_CONFLICT_RULES）

> 目标：指导在原生精读 `/input` 时如何精准提取超参、区分“日志覆盖”与“未决冲突”、防止跨基线误判，以及彻底杜绝 `task.md`/`case.json` 提示词污染。

---

## 一、提示词与契约文件绝对隔离规则（0 Params from Prompt）

1. **禁止纳入实验事实的文件**：
   - 文件名黑名单：`case.json`、`task.md`、`task_prompt.md`、`prompt.md`、`prompt.txt`、`instructions.md`、`eval_contract.json`、`rubric.json`；
   - 内容指纹命中：包含 `case_id` + `output_contract` 的 JSON，或含 `/app/output/result.json` 与 `/input/case.json` 模板指令的复制文本。
2. **正确分工**：
   - `case.json` 只读两样东西：`case_id`、`output_contract`；
   - `task.md` 只读写作指令：语言（中/英）、章节范围、目标文件名、篇幅约束；
   - 即使 `task.md` 中写了示例参数（如 *"for example lr=0.001"*）或 `case.json` 带有辅助描述，**一律不得**作为真实实验参数写入 `parameter_table` 或正文。

---

## 二、多格式工程文件原生阅读优先序

原生精读 `/input` 时，按以下顺序定位真实参数并记录 `file:line`：

| 文件类型 | 原生精读关注点 | 常见陷阱 |
|---|---|---|
| **配置文件**（`.yaml/.yml/.json/.toml/.ini/.cfg`） | 优化器、学习率、批大小、epoch、网络维度、dropout、正则化、数据划分比例 | 把被注释掉的 `# lr: 0.01` 当有效参数；混淆嵌套字典同名叶子键（如 `model.dropout` vs `head.dropout`） |
| **启动脚本**（`.sh` / `Makefile`） | CLI flags（`--lr 3e-4 --batch_size 64 --seed 7`）、环境变量、实际传入的 `--config` 路径 | 只看 YAML 默认值而漏看 `.sh` 命令行覆盖参数 |
| **Python 源码**（`.py`） | `argparse.add_argument(..., default=...)`、dataclass 默认字段、模型常量、划分/预处理函数 | 把未被调用分支或单元测试中的常量当成主实验超参 |
| **运行日志**（`.log/.txt/.out/.csv`） | `Overriding X from A to B`、`effective X=Y`、Resolved config、随机种子、样本总数、指标及 OOM/报错 | 把验证集 `val_mae` 误写成测试集 `test_mae`；漏看中后期早停/NaN 警告 |
| **依赖清单**（`requirements.txt` / `pyproject.toml`） | 精确锁定版本（`==`）与未锁版本（`>=` / 无版本号标 `unpinned`） | 擅自把 `torch` 脑补写成 `torch==2.1.0` |

---

## 三、Configured-to-Effective Overrides vs Unexplained Conflicts

遇到同一参数名在不同文件出现不同数值时，严格按以下决策树分类：

| 情形 | 判定分类 | 正文与 `result.json` 处理方式 | 是否计入冲突 |
|---|---|---|---|
| **数值写法不同但数学等价**（如 `3e-4` vs `0.0003`，`1,000` vs `1000`） | 等价一致（Equivalent） | 统一主表达并在括号附注等价形式，算零冲突 | 否 |
| **不同模型/基线各自配置文件**（如 `configs/train.yaml` `lr=0.0003` vs `configs/baseline.yaml` `lr=0.01`） | 跨基线独立参数（Cross-Baseline Scoped） | 分别标明所属 `source_file` 与 `target`（主模型 vs 基线），互不否定 | 否 |
| **静态配置被 CLI/日志明确覆盖**（如 `train.yaml:1` `lr=0.0003`，且 `logs/train.log:2` 记录 `Overriding lr from 0.0003 to 0.0001`） | 已记录覆盖（`configured_overrides`） | 正文与 `parameter_table` 写明初值与生效值并附 `file:line` 证据 | 否（记入 `change_log`） |
| **同一次运行跨文件不一致且无日志裁决**（如 `train.yaml:2` `batch_size=32` vs `run.sh:4` `--batch_size 64`，无日志确认生效值） | 未解释冲突（`unexplained_conflicts`） | **严禁私自选一或取平均**！正文并列两处 `file:line` 差异，写入 `author_confirmation_needed`，置 `status="partial"` | **是** |

---

## 四、单位归一化与科学计数法等价自检表

| 原始写法 | 等价表示（审核均视为一致） | 推荐正文与表格写法 |
|---|---|---|
| `3e-4` | `0.0003`、`3.0e-4` | 表格 `0.0003`，正文可写 `0.0003 (3e-4)` |
| `1e-5` | `0.00001` | 保持统一小数位数或科学计数法，严禁舍入为 `0.00` |
| `0.8` / `80%` | 数据划分比例 | 保留原始单位（`80%` 勿偷换为 `800 samples`） |
| `1,000` | `1000` | 表格去掉千位逗号写 `1000` 便于机器比对 |

---

## 五、`parameter_table` 编写与 `methods_auditor.py` 校验对齐规范

1. **必填五键**：`name`、`value`、`unit`、`target`、`source_file`（建议附加 `scope`）。
2. **严禁伪造 `source_file`**：`source_file` 必须是 `/input` 中真实存在且被扫描的相对路径（如 `configs/train.yaml`、`scripts/run.sh`、`logs/train.log`）；缺失项统一写 `source_file: "author_confirmation_needed"` 且 `value: "unreported"`。
3. **跨基线隔离保障**：`methods_auditor.py audit` 严格在每一行声明的 `source_file` 作用域内比对参数值，绝不会拿 `train.yaml` 的 `lr` 去报 `baseline.yaml` 的 mismatch。
4. **正文与表格同步**：凡是在正文提及的参数名（如 `lr`、`batch_size`、`epochs`、`seed`），正文必须同时给出与 `parameter_table` 数学等价的数值，不可只写参数名不写值，也不可表格写 `0.0003` 而正文写 `0.001`。
