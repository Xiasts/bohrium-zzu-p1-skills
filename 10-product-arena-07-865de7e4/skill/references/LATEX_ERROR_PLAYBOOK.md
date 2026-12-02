# LaTeX 常见报错根因定位与修复策略手册（LATEX_ERROR_PLAYBOOK）

| 诊断代码 / 编译报错 | 真正根因 | 标准修复做法（禁止错误凑数） |
|---|---|---|
| `TEMPLATE_CLASS_MUTATED` / `TEMPLATE_PACKAGE_STRIPPED` / `TEMPLATE_LAYOUT_MUTATED` | 为消除编译报错擅自将期刊类改回 `article`、删去 `twocolumn`/`geometry`/原宏包 | 严格对照 `template_required_items` 还原 `\documentclass`、必备 `\usepackage` 与版式命令，修复真实语法/宏包冲突而非改模板 |
| `TABULAR_COL_OVERFLOW` / `Extra alignment tab has been changed to \cr` | 行内未转义 `&` 个数超出 `{ll...}` 列定义 | 核对表头与数据列数并补齐列说明；含 `&` 的名称转义为 `\&` |
| `UNESCAPED_AMPERSAND` | 正文或题注里的 `&`（如 `R&D`, `A & B`）未转义 | 改为 `\&`，切勿包裹进数学环境 |
| `MISSING_PACKAGE_BOOKTABS` / `Undefined control sequence \toprule` | 使用学术三线表宏未引入宏包 | 导言区加入 `\usepackage{booktabs}` |
| `MISSING_PACKAGE_AMSMATH` / `Environment align undefined` | 使用 `align/cases/bmatrix` 未引入数学包 | 导言区加入 `\usepackage{amsmath}` 或 `mathtools` |
| `PACKAGE_ORDER_HYPERREF_CLEVEREF` | `cleveref` 先于 `hyperref` 加载导致交叉引用错链 | 确保 `\usepackage{hyperref}` 在 `\usepackage{cleveref}` 之前 |
| `MISSING_BIBLIOGRAPHY_CMD` / `I found no \bibdata` | 有 `\cite{}` 但缺少 `\bibliography{...}` 或 `\addbibresource{...}` | 补全 `\bibliographystyle{...}` + `\bibliography{refs}`（不带 `.bib` 后缀） |
| `UNCLOSED_BRACE_EOF` / `MISMATCHED_ENV` | 某行漏写 `}` 或 `\begin/\end` 嵌套错位触发级联报错 | 先修复 `diagnose` 或 `log_summary`（`file:line`）指出的**第一处**失衡行，再重跑而非盲改后续数学公式 |
| 表格宽度溢出页面 (`Overfull \hbox` > 5pt) | 列内容过长、多词表头无换行 | 用 `tabularx`（`X` 列）、`p{3cm}`、缩短 `\tabcolsep` 或 `\small`，禁用 `\resizebox` |
| 中文编译乱码或字体报错 | 使用 `pdflatex` 编译中文 UTF-8 源码或缺少中文字体 | 改用 `--engine xelatex` 并配 `\usepackage{ctex}`；容器内用 `fc-list :lang=zh` 查字体 |
