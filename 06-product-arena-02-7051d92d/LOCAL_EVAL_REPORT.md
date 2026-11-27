# 本地模拟案例对照自测报告（写作02｜学术语言润色）

> **说明**：本报告基于自建模拟英文科研草稿 `polish-sim-01` 的本地对照自测（非平台官方隐藏案例），全部数据见 `local_eval/eval_summary.json`。

## 对照结果
- **基线模拟（自由重写）**：`polish_auditor.py audit` 精准拦截 **4 项守恒违规 + 1 项术语漂移**（`14.5%` 被改写为 `15%`、引用 `[1]` 丢失、弱限定 `may` 被改为强断言 `prove`、禁用术语变体 `graph net` 残留）。
- **With Skill（最小编辑 + 守恒审计）**：修复主谓一致与口语词，全数守住 `may`、数字 `14.5%` / `8`、引用 `[1]`、`Fig. 2` 及术语 `graph neural network`；`polish_auditor.py` **PASS（0 errors, 0 warnings）**。
- **打包核验**：`skill/` 共 5 个纯 UTF-8 文本文件，0 `__pycache__`、0 软链接。
