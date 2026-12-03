# 本地模拟案例对照自测报告（写作08｜引言与相关工作写作 v4.0.0）

> **说明**：本报告基于自建模拟材料 `intro_sim_01` 的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照与打包结果
- **提示词隔离核验**：`task.md`、`case.json` 与提示词副本 `copied_prompt.md` 中故意埋设的 `[R88]`、`[R77]`、`E99` 均被文件名黑名单与内容指纹拦截，`0` 条进入文献或实证索引。
- **基线模拟**：默认非阻塞模式 `valid: true`（`0 errors, 8 warnings`，`exit 0`）；开启 `--strict` 拦截 **6 errors + 2 warnings**（缺分组对比、编造 `[R99]`、空白缺 `derived_from_refs`、贡献无实证支撑、缺失 `evidence_table` 与 `citation_check`）。契约缺失/非法状态在默认模式下正确 `exit 1`。
- **With Skill & 回归核验**：按两条技术路线多维度对比，绑定 `evidence_table`、`citation_check` 与 `[0, 1]` / `[Table 1]` 安全排除，`--strict` 下 **PASS（0 errors, 0 warnings，文献覆盖率 1.0）**；无实证薄案例 `[AUTHOR CHECK]` 占位、`[R1, R99]` 逗号假引用回归及 `v4_bundle_ok` 均通过（`all_checks_passed: true`）。
- **v4.0.0 打包核验**：`skill/` 共 **11 个纯 UTF-8 文本文件（79,824 字节 / 77.95 KB）**，`SKILL.md` **113 行**（`version: 4.0.0`，`/skills/weekly-skill/scripts/intro_auditor.py`），含 9 份结构化参考指南（其中完整端到端示例已标 `【合成教学示例 / SYNTHETIC EXAMPLE】`），0 `__pycache__`、0 软链接、0 `${SKILL_DIR}`、0 凭据泄露。
