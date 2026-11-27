# 本地模拟案例对照自测报告（写作13｜LaTeX 写作与编译）

> **说明**：本报告基于自建模拟缺陷 LaTeX 工程 `latex-sim-01` 的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **基线模拟**：`latex_doctor.py diagnose` 一次性全量定位 **5 errors + 1 warning**（`tabular` 列溢出 2 处、缺 `booktabs`、缺 `amsmath`、悬空引用 `\cite{missing2025}`、`cleveref` 错置于 `hyperref` 之前）；未修复交付被 `verify` 拦截报错（1 error 汇总含上述 5 项静态错误）。
- **With Skill**：逐项修复导言区包顺序、`amsmath`/`booktabs`、表格列宽声明 `{lll}`、补齐 `\bibliographystyle{plain}` + `\bibliography{refs}` 并清理悬空引用；`align` 环境中的 `&` 与 `\Cref{tab:res}` 均正常通过；`diagnose` **0 errors, 0 warnings**。
- **真实 TeX 多遍编译与预览实测**：已在 TinyTeX（`pdfTeX 3.141592653-2.6-1.40.29` / `XeTeX 3.141592653-2.6-0.999998` / `BibTeX 0.99e` + `pdftoppm 26.02.0`）上实跑 `pdflatex -> bibtex -> pdflatex -> pdflatex` 及 `xelatex` 双引擎对照，均输出 `compile_probe: "compiled"`、`xelatex_probe: "compiled"`、`compile_warnings_count: 0`、`preview_pngs_count: 1`；`verify` 返回 **PASS（0 errors, 0 warnings）**，实测过程中并修复了无 `\bibdata` 时误调 `bibtex` 及未核查 `.blg` 日志的缺陷（新增 `MISSING_BIBLIOGRAPHY_CMD` 与 `.blg` 告警解析）。
- **打包核验**：`skill/` 共 5 个纯 UTF-8 文本文件（25,582 字节），0 `__pycache__`、0 软链接。
