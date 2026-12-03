# 模板守恒与导言区加载顺序指南（TEMPLATE_LOCK_AND_PREAMBLE_GUIDE）

> **核心原则**：在 LaTeX 排错任务中，**绝对禁止通过降级 `\documentclass`（如把 `IEEEtran`/`acmart`/`elsarticle` 改为 `article`）、删掉 `twocolumn`/`11pt`/`a4paper` 选项或剥离原宏包来掩盖编译错误**。所有修复必须在不破坏原模板契约的前提下完成。

---

## 一、`template_required_items` 锁表结构与提取方法

运行 `python3 -B /skills/weekly-skill/scripts/latex_doctor.py diagnose /input --out /app/work/tex_diag.json` 后，首先将输出中的 `template_required_items` 整理并锁定为如下三类条目（`item / value / locator`）：

| `item` 类别 | 需锁定的原文指令示例 | 来源 `locator` | 修复阶段禁止行为 |
|---|---|---|---|
| **`documentclass`** | `\documentclass[conference,10pt]{IEEEtran}` | `main.tex:1` | 禁改类名为 `article`；禁删 `conference`、`twocolumn`、`preprint`、`11pt` 等选项 |
| **`usepackage:<pkg>`** | `\usepackage[margin=1in]{geometry}`、`\usepackage{natbib}` | `main.tex:3`, `task.md:4` | 禁删原模板已声明的宏包或其必选参数；仅可补全缺失包或调整加载顺序 |
| **`layout:<constraint>`** | `\bibliographystyle{IEEEtran}`、`\linespread{1.25}`、`\pagestyle{plain}` | `main.tex:18`, `task.md:7` | 禁为消除 `Overfull \hbox` 擅自改大页边距、改小全文字号或删除双栏设置 |

- **只增不减原则**：允许在原导言区**增补**缺失的功能包（如 `\usepackage{amsmath}`、`booktabs`、`tabularx`、`graphicx`），但**绝不剥离**基线已有的模板类、类选项、页面几何、字体或参考文献样式。
- **对比验证**：修复完成后务必执行 `verify --baseline /app/work/tex_diag.json`，确认零 `TEMPLATE_CLASS_MUTATED`、`TEMPLATE_PACKAGE_STRIPPED`、`TEMPLATE_LAYOUT_MUTATED` 告警。

---

## 二、主流期刊/会议模板导言区冲突与正确修法

### 1. `IEEEtran` / `acmart` / `elsarticle` / `revtex4-2`
| 常见冲突现象 | 常见错误做法（严禁） | 正确保真修法 |
|---|---|---|
| `IEEEtran` 报错 `\overrideIEEEmargins` 或双栏表格溢出 | 删掉 `[conference]` 或改用 `\documentclass{article}` | 保留 `\documentclass[conference]{IEEEtran}`，用 `table*` 跨双栏或用 `tabularx`/`p{...}` 压缩列宽 |
| `acmart` 已内置 `booktabs`/`natbib`/`hyperref` 报选项冲突 | 直接删掉 `\documentclass[sigconf]{acmart}` | 保留 `acmart`；去掉与类内部重复且带冲突选项的 `\usepackage[...]{hyperref}`，改为 `\hypersetup{...}` |
| `elsarticle` 与 `cite` 包冲突 | 改换文档类或删除 `\bibliographystyle{elsarticle-num}` | 保留 `elsarticle`（已内置 `natbib`），改用 `\citep{}`/`\citet{}` 并保留 `elsarticle-num` |
| 自定义 `.cls` 自带 `\theorem` 与 `amsthm` 冲突 | 删除原 `.cls` | 若类已定义 `proof`/`theorem`，去掉重复加载的 `amsthm` 或用 `\let\proof\relax\let\endproof\relax` |

### 2. 宏包加载顺序黄金法则（防止“加一个包坏一处”）
从前到后推荐顺序如下（**同级内先加载基础能力，再加载增强钩子**）：
1. **底层编码与字体**：`inputenc`/`fontenc`（仅 `pdflatex`）或 `fontspec`/`ctex`/`xeCJK`（`xelatex`）
2. **页面与图形基础**：`geometry`（仅当原模板/任务允许且未与期刊类冲突）、`graphicx`、`xcolor`
3. **数学与表格**：`amsmath` / `mathtools`、`amssymb`、`booktabs`、`array`、`tabularx`、`multirow`
4. **参考文献**：`natbib` 或 `biblatex`
5. **超链接与智能引用（顺序刚性）**：**`hyperref` 必须在 `cleveref`、`algorithm` 等之前或按规定顺序加载**——具体而言：**`hyperref` 务必先于 `cleveref` 加载**（否则 `\Cref{...}` 链接错位或报宏包顺序警告）。

---

## 三、表格与浮动体版式保真守则（禁用 `\resizebox`）

- **为何禁用 `\resizebox{\textwidth}{!}{...}`**：会把本来列数写错或表头过长的表格硬压缩至 4–6pt 不可读字号，在视觉 PNG 审阅中直接判为版式毁损。
- **四步治本法**：
  1. **先核列数**：统计每行未转义 `&` 个数（列数 = `&` 数 + 1），补齐 `\begin{tabular}{...}` 列声明（如 `{ll}` → `{lll}`），正文与表格内的字面 `&`（如 `R\&D`）必须转义。
  2. **自动换行列**：长文本列改用 `p{3.2cm}` 或 `\begin{tabularx}{\textwidth}{l X X}`。
  3. **跨双栏浮动**：`twocolumn` 模板中的宽表优先改用 `\begin{table*}...\end{table*}` 并保持三线表（`\toprule`/`\midrule`/`\bottomrule`）。
  4. **微调间距与表内字号**：局部使用 `\small` 与 `\setlength{\tabcolsep}{4pt}`，绝不改动正文全局字号或页面 `\geometry`。

---

## 四、数学公式、编号与物理单位规范

1. **多行公式与对齐**：多行推导使用 `\begin{align}...\end{align}` 或 `aligned`/`split`（必须配合 `\usepackage{amsmath}`），切勿用已废弃且间距异常的 `eqnarray`；单行无需编号用 `\[...\]` 或 `equation*`。
2. **变量斜体 vs 正体常量/单位**：
   - 多字母下标/文字标签使用 `\text{...}` 或 `\mathrm{...}`（如 `\mathcal{L}_{\text{ord}}`、`T_{\text{max}}`），避免被排成连乘斜体；
   - 物理单位（如 `10\,\text{ms}`、`400\,\text{K}`）与标准数学算子（`\sin`、`\log`、`\arg\min`）保持正体与适当空格 `\,`。
3. **交叉引用闭环**：每条被正文 `\ref{eq:...}` / `\Cref{eq:...}` 引用的公式必须在同一环境内保留对应 `\label{eq:...}`，且全工程不得出现重复 `\label`（`DUPLICATE_LABEL`）。
