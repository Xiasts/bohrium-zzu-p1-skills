# 中文排版（XeLaTeX）与参考文献多遍收敛恢复指南（CJK_AND_BIB_RECOVERY）

> **核心原则**：中文与 `fontspec` 工程必须使用 **`xelatex`** 并声明合法系统字体；参考文献必须严格走完 **`TeX -> BibTeX/Biber -> TeX -> TeX`** 收敛闭环，绝不允许跳过 `.blg` 日志检查或遗留悬空 `\cite{...}`。

---

## 一、中文 / `fontspec` 工程与字体恢复（`xelatex`）

### 1. 何时必须切换 `xelatex`
只要工程出现以下任一特征，`latex_doctor.py compile` 在 `--engine auto` 下会自动选择 `xelatex`（若显式调用也可传入 `--engine xelatex`）：
- 正文或注释外包含中文字符（`[\u4e00-\u9fff]`）；
- 导言区加载了 `ctex`、`xeCJK` 或 `fontspec`；
- 源码使用了 `\setmainfont`、`\setsansfont`、`\setmonofont` 或 `\setCJKmainfont`。

### 2. `pdflatex` 误编中文与缺字体排查
| 常见报错 | 根因 | 标准恢复策略 |
|---|---|---|
| `! Package inputenc Error: Unicode character ... not set up for use with LaTeX` | 用 `pdflatex` 编译了含 UTF-8 中文的文档 | ① 改用 `xelatex`；② 若原模板不含中文支持且任务允许，补充 `\usepackage{ctex}` 或 `\usepackage{xeCJK}`（保留原 `\documentclass`） |
| `! Package fontspec Error: The font "SimSun/Times New Roman" cannot be found` | Linux 容器（TinyTeX/TeX Live）未安装 Windows 商业字体 | ① 运行 `fc-list :lang=zh`（中文）或 `fc-list` 探测容器真实可用字体（如 `Noto Serif CJK SC`、`FandolSong`、`Liberation Serif`、`TeX Gyre Termes`）；② 若需保留原字体声明用于他处复现，可用 `\IfFontExistsTF` 回退或在 `uncertainty` 与 `status="partial"` 中说明缺失字体 |
| 中文标点或换行溢出 | 未使用 `ctex`/`xeCJK` 导致整段中文不自动断行 | 确保引入 `ctex` 或 `xeCJK`，避免手插强制空格 |

---

## 二、参考文献多遍收敛与 `.blg` 排错（`bibtex` / `biber`）

### 1. `bibtex` vs `biber` 自动判定规则
- **`biblatex` 工作流**：导言区存在 `\usepackage{biblatex}` 与 `\addbibresource{refs.bib}`（含 `.bib` 后缀）且正文含 `\printbibliography` 时，第一遍 TeX 生成 `.bcf` 文件，随后执行 **`biber`**，再跑 **2 遍 TeX**。
- **传统 `bibtex` 工作流**：导言区/文末使用 `\bibliographystyle{plain|IEEEtran|unsrt}` 与 `\bibliography{refs}`（**不带 `.bib` 后缀**）时，第一遍 TeX 将 `\bibdata{refs}` 写入 `.aux` 文件，随后在输出目录配合 `BIBINPUTS` 执行 **`bibtex`**，再跑 **2 遍 TeX**。

### 2. 高频 BibTeX / Biber 报错与修复
| `.blg` / 静态诊断信号 | 根因 | 标准修法 |
|---|---|---|
| `MISSING_BIBLIOGRAPHY_CMD` / `I found no \bibdata command` | 正文用了 `\cite{...}` 但漏写了 `\bibliography{refs}` 或 `\addbibresource{...}` | 按原模板风格补全 `\bibliographystyle{...}` + `\bibliography{refs}`（与 `.bib` 真实文件名一致） |
| `I couldn't open database file refs.bib` | `\bibliography{...}` 名字与 `.bib` 文件不一致，或只拷了 `.tex` 漏拷 `.bib` 到 `/app/output/` | 将完整 `.bib` 一并写入 `/app/output/` 并核对文件名；确保 `\bibliography{refs}` 不多余套一层不存在的子路径 |
| `UNDEFINED_CITE` / `Warning--I didn't find a database entry for "key"` | `.tex` 中 `\cite{key}` 在 `.bib` 中拼写不匹配或条目缺失 | **严禁凭记忆编造 `.bib` 条目**；先核对 `.bib` 内相近拼写（大小写/年份差），确属缺失时记录到 `uncertainty` 或按任务指令清理悬空引用 |
| `Warning--empty journal / empty year` | `.bib` 条目字段不完整导致样式告警 | 若 `/input` 材料未给出期刊/年份，保留原信息勿编造，并在 `uncertainty` 提示作者补齐元数据 |
| 正文引用仍显示 `[?]` | 只跑了 1 遍 `pdflatex` + `bibtex`，未跑第 2、3 遍 `pdflatex` | 完整执行 `engine -> bibtex/biber -> engine -> engine` 共 4 步，直至 `.log` 无 `Rerun to get cross-references right` |

---

## 三、可复现构建证据（`build_provenance`）记录规范

为保证他人或评审方可在相同 TeX 发行版下复现同一 PDF，`/app/output/result.json` 的 `build_provenance` 必须如实保存以下字段（由 `latex_doctor.py compile` 直接返回）：
- `status`：`"compiled"` / `"compile_errors"` / `"compiler_unavailable"`；
- `engine_used`：实际调用的引擎（`"pdflatex"` / `"xelatex"` / `"lualatex"`）；
- `commands_run`：完整按顺序执行的多遍命令列表（含 `-interaction=nonstopmode -file-line-error` 与 `bibtex`/`biber` 步骤）；
- `bibtex_summary`：`.blg` 或 `biber` 返回码与告警摘要；
- `log_summary`：`errors`（`file:line` + `context`）、`warnings` 与 `overfull_hbox`；
- `preview_pngs`：`pdftoppm -png -r 150` 生成的逐页 PNG 预览文件路径列表。
