# 编译日志 `file:line` 根因分诊矩阵（COMPILE_TRIAGE_MATRIX）

> **核心理念**：TeX 编译器在遇到第一个未闭合 `{`、错位 `\end{...}` 或缺失宏包后，后续几十行会雪崩式产生假性报错（如 `$ inserted`、`Missing \endgroup`）。**严禁对第 2–20 条级联报错盲加 `$` 或删段落**，必须先按静态 `diagnose` 与 `.log` 中 `-file-line-error` 定位到的**首个 `file:line` 根因**修复后重编。

---

## 一、`file:line` 日志读取与级联截断策略

`latex_doctor.py compile` 默认传入 `-interaction=nonstopmode -file-line-error`，并将 `.log` 解析为结构化 `log_summary`：
- **`errors`**：每条含 `file`、`line`（TeX 源文件精确行号）、`log_line`、`message` 与 `context`（`l.<N>` 上下文）；
- **`warnings`**：含 `LaTeX Warning:`、`Package ... Warning:` 与 `Undefined references/citations`；
- **`overfull_hbox`**：含超宽 `pt` 数值与 `at lines N--M` 行范围。

**三步排错节奏**：
1. 先看 `diagnose` 的 `issues`（静态根因往往比编译报错更靠前）；
2. 编译后只处理 `log_summary.errors` 中行号**最小**的 1–2 个根因（尤其是括号失衡、宏包未加载、控制序列未定义）；
3. 每修完一轮根因即重跑 `compile`，观察报错数是否成片归零。

---

## 二、常见报错与 `file:line` 根因分诊表

| 日志报错关键词 / 静态诊断码 | 真实根因 | 精准修法 | 禁止操作 |
|---|---|---|---|
| `! Undefined control sequence` + `\toprule` / `\midrule` | 缺少三线表宏包 | 导言区补 `\usepackage{booktabs}` | 把 `\toprule` 删成 `\hline` 或删掉表格 |
| `Environment align undefined` / `MISSING_PACKAGE_AMSMATH` | 使用 `align`/`cases`/`bmatrix` 未引数学包 | 导言区补 `\usepackage{amsmath}` 或 `mathtools` | 改用老旧 `eqnarray` 或拆成普通文本 |
| `Extra alignment tab has been changed to \cr` / `TABULAR_COL_OVERFLOW` | 行内未转义 `&` 超过 `{ll...}` 声明列数，或公司名 `A & B` 未转义 | 核对每行字段数补齐 `{lll}`，或将字面 `&` 改为 `\&` | 删掉数据列或用 `\resizebox` 遮掩 |
| `Misplaced alignment tab character &` / `UNESCAPED_AMPERSAND` | 正文或 `\caption{...}` 中出现裸露 `&` | 改为 `\&` | 包裹进 `$...$` 数学模式 |
| `Missing $ inserted` 伴随前文 `UNCLOSED_BRACE_EOF` / 下划线 `_` | 往往是前文某处少 `}`，或文件名/变量名里的 `_` 未转义 | 先修首个缺 `}` 行；文本里的变量名下划线改为 `\_` 或 `\texttt{foo\_bar}` | 到处盲目插入 `$` |
| `\begin{...} on input line X ended by \end{...}` / `MISMATCHED_ENV` | 环境嵌套顺序错位或漏写 `\end{...}` | 回到错误提示的 `opened file:line` 补全对应 `\end{...}` | 直接删掉整个环境块 |
| `File 'xxx.sty' not found` / `Class 'xxx.cls' not found` | 缺失本地或容器 TeX 发行版宏包/类文件 | 先查 `/input` 子目录是否自带 `.cls`/`.sty` 并随源码完整拷贝至 `/app/output/`；若确缺发行版包，如实记录 `uncertainty` 并设 `status="partial"` | 替换为 `article` 假装编译成功 |
| `Overfull \hbox (XX.Xpt too wide) in paragraph/tabular` | 长 URL、无断词长代码、或宽表列宽总和超 `\textwidth` | URL 用 `\url{...}`（`hyperref`/`url` 包）；代码用 `\seqsplit`/折行；表格改 `tabularx`/`p{...}` + `\small` | 放宽 `\geometry` 页边距 |
| `Package cleveref Warning` / 引用显示 `??` | `cleveref` 早于 `hyperref` 加载，或未跑够多遍交叉引用 | 确保 `hyperref` 在 `cleveref` 之前；完整跑足 `engine -> bib -> engine -> engine` | 写死静态数字 `Table 1` 替代 `\ref{}` |

---

## 三、视觉 PNG 预览核查清单（`pdftoppm`）

编译状态 `status="compiled"` 且 `errors=[]` 后，**必须**检查 `/app/output/build/preview_page-*.png`：
1. **表格与公式裁切**：检查页边是否出现文字/表格线被截断、列内容重叠或因误用 `\resizebox` 导致字号畸小；
2. **中文字体与符号**：检查是否出现空白方框（豆腐块 `□`）、乱码或数学上下标错位；
3. **引用与目录收敛**：检查正文不存在 `[?]`、`??` 或空白 `References` 章节。

---

## 四、多文件工程（`\input`/`\include`）、图表与 TikZ 排错细则

| 故障类型 | 常见日志报错 | 根因与修复要点 |
|---|---|---|
| **子文件相对路径丢失** | `! LaTeX Error: File 'sections/method.tex' not found.` | 拷贝修复工程到 `/app/output/` 时必须完整保留 `sections/`、`tables/`、`figs/` 等相对子目录；禁止把所有路径扁平化后却未同步改主 `.tex` 的 `\input{}` 与 `\graphicspath{}` |
| **`\include` 嵌套报错** | `! LaTeX Error: \include cannot be nested.` | 子文件内部再次调用 `\include{...}` 会报错；子文件内一律改用 `\input{...}` |
| **EPS 图片与 `pdflatex` 冲突** | `! LaTeX Error: Unknown graphics extension: .eps.` | 若原工程使用 `.eps` 插图且 `pdflatex` 未加载 `epstopdf`，优先检查是否有同名 `.pdf`/`.png` 或在导言区补 `\usepackage{epstopdf}`（不更改原 `\includegraphics` 文件名逻辑） |
| **脆弱命令进 `\caption`/`\section`** | `! Argument of \@caption has an extra }.` | `\caption{...}` 与 `\section{...}` 内的 `\cite`/`\ref`/`\textbf` 等脆弱指令遇到异常展开时在前面加 `\protect`，或检查标题内是否误带未闭合 `{` 与未转义 `&`/`_` |
| **TikZ / PGFPlots 编译超时或缺少库** | `! Package pgfkeys Error: I do not know the key '/tikz/...'` | 检查是否漏载 `\usetikzlibrary{positioning,arrows.meta,calc}` 或 `\pgfplotsset{compat=1.18}`；切勿直接删掉整个 `tikzpicture` |
