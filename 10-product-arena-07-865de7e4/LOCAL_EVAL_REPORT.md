# 本地模拟案例自测报告（写作13｜LaTeX 写作与编译）

> **说明**：本报告基于自建模拟缺陷 LaTeX 工程 `latex_sim_01` 与对抗回归用例的本地实测，全部实测数据见 `local_eval/eval_summary.json`。

## 实测结果摘要
- **静态诊断与输入隔离**：`latex_doctor.py diagnose` 一次性定位 **5 errors + 1 warning**（`TABULAR_COL_OVERFLOW` ×2、`MISSING_PACKAGE_BOOKTABS`、`MISSING_PACKAGE_AMSMATH`、`PACKAGE_ORDER_HYPERREF_CLEVEREF`、`UNDEFINED_CITE`）；同时通过文件名黑名单与内容指纹将 `task.md`、`case.json` 及伪装 prompt 文件从 TeX/Bib 扫描中排除，提取 `brief_constraints`（`file:line` + `verbatim`）并生成 5 条 `template_required_items`（`item / value / locator`）。
- **修复后多遍编译与预览**：在 TinyTeX（`pdflatex` + `bibtex` + `2x pdflatex`，及 `xelatex` 对照）与 `pdftoppm` 上实跑，`compile_probe="compiled"`、`xelatex_probe="compiled"`、`compile_warnings_count=0`、`preview_pngs_count=1`；`verify --strict --baseline` 返回 `valid=true`（0 errors, 0 warnings）。
- **模板守恒与非阻塞校验回归**：`adversarial_checks` 全部通过（`isolation_ok`、`adv_clean_ok`、`template_guard_ok`、`verify_contract_ok`、`log_triage_ok`），确认缺失 `task.md` 不降级状态、`p{2.5cm}`/`verbatim`/`\\%` 无误报、篡改 `\documentclass`/删减 `\usepackage` 触发 `TEMPLATE_CLASS_MUTATED`/`TEMPLATE_PACKAGE_STRIPPED`、非 `--strict` 模式仅对缺失/非法 JSON、`case_id` 不匹配或缺少 `output_contract` 必填字段返回退出码 `1`，且编译日志可精确定位 `main.tex:4` 报错行。
