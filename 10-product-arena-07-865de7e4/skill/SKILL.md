---
name: latex-writing-compiler
description: >
  Reproducible LaTeX academic authoring, whole-project static root-cause diagnosis (braces,
  environments, missing packages, hyperref/cleveref load order, tabular column overflow, duplicate
  labels, undefined refs/cites), multi-pass pdflatex/xelatex + bibtex/biber compilation, and
  PDF/PNG visual inspection skill for /app/output/result.json.
version: 2.0.0
tags: [latex, compilation, tabular, cross-references, reproducible-build, xelatex]
---

# LaTeX Writing & Compilation — 全量静态根因诊断与可复现多遍构建技能

本 Skill 面向学术 LaTeX 撰写、模板适配与编译排错任务，重点突破四大高发丢分项：**编译得通（全工程一次性静态扫出首因错误，不再遇错停步逐条盲改）、改得对（不靠盲加 `$` 凑数，也不用 `\resizebox` 缩死宽表毁版式）、交得可用（交付能直接并入投稿包的可编译 `.tex`/`.bib` 源码与预览）、复现得了（精准记录 TeX 引擎、编译轮次序列、宏包与日志证据）**。

> **容器路径约定**：评测容器安装于 `/skills/weekly-skill`，脚本通过 `python3 /skills/weekly-skill/scripts/latex_doctor.py` 调用（本地调试用相对路径）。详细常见报错根因对照见 [`references/LATEX_ERROR_PLAYBOOK.md`](references/LATEX_ERROR_PLAYBOOK.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、排错优先级与版式保护铁律

1. **先全工程静态扫清语法/宏包根因，再调编译器（严禁“盲试第一条报错”）**：
   - 单个未闭合 `{`、错位 `\end{...}` 或缺失 `\usepackage{booktabs/amsmath}` 往往诱发后续数十行级联假报错。先跑 `latex_doctor.py diagnose` 按行号从根因一次性清理全工程错误。
2. **表格列溢出与宽表规范治本**：
   - **禁止用 `\resizebox{\textwidth}{!}{...}` 掩盖列定义错误或压扁字体**；优先补齐真实列数 `{lll}`、`tabularx`（`X` 列）、`p{...}` 自动换行、`booktabs`（`\toprule/\midrule/\bottomrule`）及适度缩小 `\tabcolsep` 与调整表头缩写。
3. **宏包加载顺序与交叉引用多遍收敛**：
   - 确保 `hyperref` 先于 `cleveref` 加载；引用完整走 **`TeX -> BibTeX/Biber -> TeX -> TeX`**（或至少两遍 TeX 直至日志不再出现 `Rerun to get cross-references right` / `Undefined references`）；
   - 中文（CJK）或 `fontspec` 工程自动使用 **`xelatex`** 并声明 `\usepackage{ctex}` 或 `xeCJK`，缺失系统字体时用 `fc-list` 核查可用字体。
4. **诚实汇报构建状态（绝不编造“已编译通过”）**：
   - 若容器内无 TeX 编译器（`can_compile=false`）或缺少特定期刊 `.cls` 文件，必须在 `build_provenance` 标 `"compiler_unavailable"` 并保持诚实 `status="partial"`，同时交付静态零报错的可编译源码；禁止虚构编译 PDF 产物。

---

## 二、标准执行流程（预算 64 req / 900s）

### Step 0 — 读取契约与盘点工程文件
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），锁定 `case_id`、`output_contract` 全字段名、主 `.tex`、`.bib`、`.cls/.sty` 与图表附件路径。

### Step 1 — 全工程静态诊断与编译器探测（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/latex_doctor.py diagnose "<MAIN_TEX_OR_DIR>" --out /app/work/tex_diag.json
```
脚本支持传入主 `.tex` 文件或 `/input` 目录，一次性定位：大括号失衡、环境错位/未闭合、`tabular` 列数溢出、段落裸露未转义 `&`、缺失 `amsmath`/`booktabs`、`hyperref`/`cleveref` 顺序、`RESIZEBOX_OVERUSE_WARNING`、重复 `\label`、缺少 `\bibliography` 及悬空 `\cite`，并探测 `pdflatex`/`xelatex`/`bibtex`/`biber`/`pdftoppm` 可用性。

### Step 2 — 修复源码、输出可编辑稿件并多遍编译渲染
1. 按根因修改 `.tex` / `.bib` 后完整写入 `/app/output/`（保留所有相关样式文件与源码目录结构），并先写一版包含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json`；
2. 若 `can_compile=true`，运行多遍构建与 PNG 预览渲染：
```bash
python3 /skills/weekly-skill/scripts/latex_doctor.py compile "<FIXED_MAIN_TEX>" --out-dir /app/output/build
```
检查返回的 `log_summary`（`errors`、`warnings`、`overfull_hbox`）、`bibtex_summary` 及 `preview_pngs`（可用时直接目视检查页面表格裁剪与公式对齐）。

### Step 3 — 交付源码与构建证据核验（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json
```
确认交付 `.tex` 零静态错误、`build_provenance` 记录真实引擎/命令序列/日志摘要且 `output_contract` 全字段齐全后更新最终 `status` 收尾。

---

## 三、交付前快速自检清单（5 项）
1. 所有交付 `.tex`/`.bib` 源码是否已完整输出至 `/app/output/` 且静态错误数为 `0`？
2. 宽表是否通过修正列规范/`tabularx`/`p{}` 治本，而非用 `\resizebox` 粗暴缩字号？
3. 是否按 `TeX -> Bib/Biber -> TeX -> TeX` 收敛交叉引用与参考文献，且零未定义引用/标签？
4. 若产生真实编译，是否保存了 `build_provenance`、日志证据及 PNG 渲染预览图？
5. 若无 TeX 编译器或缺字体/模板，是否如实标明 `compiler_unavailable` / `uncertainty` 而不假称编译成功？
