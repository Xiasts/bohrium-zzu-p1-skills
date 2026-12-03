# 本地模拟案例对照自测报告（写作02｜学术语言润色）

> **说明**：本报告基于自建模拟英文科研草稿 `polish-sim-01` 及多格式/防误报回归用例的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **基线模拟（自由重写）**：`polish_auditor.py audit` 精准拦截 **4 项守恒违规 + 1 项术语漂移**（`14.5%` 被改写为 `15%`、引用 `[1]` 丢失、弱限定 `may` 被剥光且改为强断言 `prove`、禁用术语变体 `graph net` 残留）。
- **With Skill（最小编辑 + 守恒审计 + 可编辑导出）**：修复主谓一致与口语词，全数守住 `may`、数字 `14.5%` / `8`、引用 `[1]`、`Fig. 2` 及术语 `graph neural network`；`polish_auditor.py audit` **PASS（0 errors, 0 warnings）**，并经 `export-diff` 生成 `polished_manuscript.md` 与 `revision_diff.md`。
- **升级回归验证（v1.1.0）**：
  - 验证 `"12.5 %" → "12.5%"` 排版修正与叠词弱限定精简（`"may possibly suggest"` → `"suggest"`）不再触发误报（`regression_no_false_positive: true`）；
  - 验证 JSON / `.docx` 多格式索引、Chinglish 套话命中、未定义缩写扫描（`XYZM`）及英美拼写混用检测（`regression_diagnostics: true`）；
  - 已显式修正 `SKILL.md` 容器脚本路径为 `/skills/weekly-skill/scripts/polish_auditor.py` 并补充 `references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`。
- **打包核验**：`skill/` 共 **6 个**纯 UTF-8 文本文件（**42,245 字节**），0 `__pycache__`、0 软链接。
