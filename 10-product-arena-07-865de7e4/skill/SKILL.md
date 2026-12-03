---
name: latex-writing-compiler
description: >
  Reproducible LaTeX academic authoring, template_required_items preservation, whole-project static
  root-cause diagnosis, multi-pass pdflatex/xelatex + bibtex/biber compilation, file:line log
  triage, and PDF/PNG visual inspection skill for /app/output/result.json.
version: 2.1.0
tags: [latex, compilation, template-guard, tabular, cross-references, reproducible-build, xelatex]
---

# LaTeX Writing & Compilation — 模板守恒、全量静检与可复现多遍构建

本 Skill 面向学术 LaTeX 撰写、模板迁移与编译排错任务：在锁定原工程模板必填项的前提下，一次性静检全工程语法/宏包/表格/引用根因，执行多遍编译与 `pdftoppm` 视觉核验，并交付洁净可编辑的 `.tex`/`.bib` 源码与可复核构建证据。

> **路径与运行约定**：容器内通过 `python3 -B /skills/weekly-skill/scripts/latex_doctor.py` 调用（`python -B` 不生成 `__pycache__`）。报错对照与兜底见 [`references/LATEX_ERROR_PLAYBOOK.md`](references/LATEX_ERROR_PLAYBOOK.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

## 一、输入隔离、模板守恒与输出洁净铁律

1. **输入边界隔离（防 prompt 污染）**：
   - `/input/case.json` **仅**用于读取 `case_id` 与 `output_contract`；`/input/task.md` **仅**用于提取硬性约束至 `brief_constraints`（`file:line` + `verbatim`）。二者均已通过文件名黑名单与内容指纹排除在 `.tex`/`.bib`/科研语料扫描之外；若无 `task.md`，跳过约束提取且不降级 `status`。
2. **模板守恒清单（`template_required_items`）— 严禁为凑编译剥离或篡改模板**：
   - 修改任何源码前，先从原工程与 `brief_constraints` 锁定下表三类条目并在修复后用 `--baseline` 复核：

| `item` | `value`（须原样保留） | `locator`（来源定位） | 保护要求 |
|---|---|---|---|
| `documentclass` | 完整 `\documentclass[opts]{cls}` | `<main>.tex:<line>` / `task.md:<line>` | 严禁降级为 `article` 或删除 `conference`/`twocolumn`/`11pt` 等选项 |
| `usepackage:<pkg>` | 原导言区或任务要求的 `\usepackage[opts]{pkg}` | `<file>.tex:<line>` / `task.md:<line>` | 严禁删除原模板依赖包；仅允许补缺或调整加载顺序 |
| `layout:<constraint>` | `\geometry`、`linespread`、`pagestyle`、`bibliographystyle`、`setmainfont`、页数/栏数约束 | `<file>.tex:<line>` / `task.md:<line>` | 修复溢出须改表格/断词，不得删改页面边距、字号或行距 |

3. **先全工程静检首因，再规范修表与宏包顺序**：
   - 优先按 `diagnose` 输出的**首个**语法根因（缺 `}`、环境错位、缺 `amsmath`/`booktabs`）清理级联报错；禁止盲加 `$`。
   - 宽表溢出禁用 `\resizebox` 压扁字体，改用真实列定义、`tabularx`（`X` 列）、`p{...}` 与 `\tabcolsep`；确保 `hyperref` 先于 `cleveref` 加载；CJK/`fontspec` 工程自动选用 `xelatex`。
4. **洁净交付与诚实边界**：
   - 交付 `.tex`/`.bib` 正文及 `result.json` 仅包含学术内容、改动记录与构建证据，**严禁夹带任何对比评价或元增益说明块**。
   - 若无 TeX 编译器（`can_compile=false`）或缺少特定 `.cls`/字体，须在 `build_provenance` 与 `uncertainty` 诚实标注并置 `status="partial"`，严禁虚构编译通过。

## 二、标准执行流程（预算 64 req / 900s）

### Step 0 — 读取契约与锁定模板必填项
读取 `/input/case.json`（仅取 `case_id` 与 `output_contract`）及 `/input/task.md`（若存在），盘点主 `.tex`、`.bib`、`.cls`/`.sty` 与图表路径。

### Step 1 — 全工程静态诊断与基线模板建表（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/latex_doctor.py diagnose /input --out /app/work/tex_diag.json
```
一次性输出 `issues`、`brief_constraints`、`template_required_items`（`item / value / locator`）、`excluded_files` 及编译器探测结果。

### Step 2 — 源码修复、多遍编译、日志 `file:line` 定位与 PNG 预览
1. 按根因修复 `.tex`/`.bib` 后完整写入 `/app/output/`（保留所有 `.cls`/`.sty`/图表），先落盘含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json`。
2. 当 `can_compile=true` 时运行多遍编译（自动执行 `pdflatex`/`xelatex` -> `bibtex`/`biber` -> `2x pass`，并开启 `-file-line-error`）与 `pdftoppm` 渲染：
```bash
python3 -B /skills/weekly-skill/scripts/latex_doctor.py compile "<FIXED_MAIN_TEX>" --out-dir /app/output/build
```
3. 核对 `log_summary.errors`（含精确 `file:line` 与 `context`）、`warnings`、`overfull_hbox`、`bibtex_summary` 及 `preview_pngs` 视觉排版效果。

### Step 3 — 交付与模板守恒核验（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json --baseline /app/work/tex_diag.json
```
- 强效实锤门禁：遇缺失/非法 JSON、`case_id` 不符、缺 `output_contract` 必填键，或已交付 `.tex` 仍存在静态/编译错误与模板篡改（`TEMPLATE_*`）时直接返回 `exit 1` 逼迫修复；自定义契约与软性建议仅报 `warnings`（`--strict` 全量拦截）。

## 三、交付前快速自检（5 项）
1. `/app/output/` 是否包含完整可编译 `.tex`/`.bib` 且静态错误为 `0`、无多余元评论？
2. 对照 `template_required_items` 表，`\documentclass`、必备 `\usepackage` 与页面/版式约束是否零剥离、零篡改？
3. 宽表是否通过列规范/`tabularx`/`p{}` 治本而非 `\resizebox` 缩放？
4. 是否完成 `TeX -> Bib/Biber -> TeX -> TeX` 多遍收敛并排查 `file:line` 日志与 `pdftoppm` PNG 预览？
5. 无编译器或缺少 `.cls`/字体时，是否诚实标注 `compiler_unavailable`/`uncertainty` 与 `status="partial"`？
