# 本地模拟案例对照自测报告（阅读02｜科研文献精准翻译 v4.0）

> **说明**：本报告基于自建模拟论文 `paper.md`（6 段，含 `GNN`/`RMSE` 定义、数字 `0.14 eV`/`28.4%`/`10000`/`0.15 eV`/`3`、图/表/引用及 `without`/`not`/`only` 否定限定词）的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **v4.0 范式升级**：`SKILL.md`（111 行）确立 Native-First 原生直读全篇优先原则，配套 8 份可复用参考指南（覆盖长难句去机翻、否定限定守恒、术语首现规范、10 类失效模式及双向中英合成教学示例）。
- **提示词隔离与回退核验**：存在独立文献 `paper.md` 时，`segment_document.py` 自动排除 `task.md`/`case.json`（`prompt_excluded_ok: true`）；仅含 `case.json`（含 `source_text` 与 `prompt`）时正确回退切段且忽略 `prompt` 键（`embedded_fallback_ok: true`）。
- **基线模拟**：默认非阻塞模式 `valid: true`（`0 errors, 2 warnings`，exit 0）；`--strict` 拦截 **2 errors**（术语一致性 `0.6667` + `3` 项事实对齐缺失 `[2]`/`0.15`/`3`）。契约/非法状态在默认模式下正确 `exit 1`。
- **With Skill & 回归核验**：`--strict` 下 **PASS（0 errors, 0 warnings）**，术语一致性 `1.0`，`fact_alignment_issues: []`；CJK `如图1所示`、`1e-4`、`Eq. (1)->式(1)` 边界测试通过。
- **打包核验**：`skill/` 共 12 个纯 UTF-8 文本文件（含 `GITHUB_URL.txt`），约 75–76 KB，`SKILL.md` 111 行，0 `__pycache__`、0 软链接、0 `${SKILL_DIR}`。
