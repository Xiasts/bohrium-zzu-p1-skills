---
name: latex-writing-compiler
description: >
  Reproducible LaTeX academic authoring, DeepSeek-native TeX/log/brief inspection,
  template_required_items preservation, whole-project static root-cause diagnosis, multi-pass
  pdflatex/xelatex + bibtex/biber compilation, file:line log triage, and PDF/PNG visual inspection
  for /app/output/result.json.
version: 4.0.0
tags: [latex, compilation, template-guard, tabular, cross-references, reproducible-build, xelatex]
---

# LaTeX Writing & Compilation — 原生精读、模板守恒与可复现多遍构建

本 Skill 面向学术 LaTeX 撰写、模板迁移与编译排错任务，采用 **「DeepSeek 原生精读 `/input` 源码/日志/任务约束 + 轻量非阻塞静态与编译工具 + 结构化模板/排错参考库」** 协同流程，确保改得对、编得通、不丢模板且可复现。

> **容器路径与运行约定**：Skill 安装于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/latex_doctor.py` 调用（使用 `python3 -B` 避免生成 `__pycache__`）。完整模板锁表、日志分诊、CJK/Bib 恢复与合成端到端示例见文末 `references/` 索引表。

---

## 一、原生精读优先、输入隔离与模板守恒铁律

1. **原生直读 `/input` 源码、日志与约束（不盲信脚本代替理解）**：
   - 动手修改前，必须原生通读 `/input` 下的主 `.tex`、子章节 `\input`/`\include` 文件、`.bib` 数据库、`.cls`/`.sty` 样式文件、既有 `.log` 编译日志及 `task.md` 任务要求，准确掌握模板边界、宏包依赖、字体设定与写作目标。
   - `latex_doctor.py` 仅作轻量全工程静态扫雷、模板锁表与多遍编译辅助，**不得**不看原文语义就机械删改公式、表格、参考文献或模板声明。
2. **输入边界隔离（防 prompt 污染）**：
   - `/input/case.json` **仅**用于读取 `case_id` 与 `output_contract`；`/input/task.md` **仅**用于提取硬性约束至 `brief_constraints`（`file:line` + `verbatim`）。
   - 二者均通过文件名黑名单与内容指纹排除在 `.tex`/`.bib` 源码扫描之外；若 `/input/task.md` 不存在，跳过约束提取且绝不降级 `status`。
3. **模板守恒清单（`template_required_items`）— 严禁为凑编译剥离或篡改模板**：
   - 修改任何源码前，先从原工程与 `brief_constraints` 锁定下表三类必填项，并在修复后通过 `--baseline` 校验零漂移：

| `item` | `value`（须原样保留） | `locator`（来源定位示例） | 保护要求 |
|---|---|---|---|
| `documentclass` | 完整 `\documentclass[opts]{cls}` | `main.tex:1` / `task.md:3` | 严禁降级为 `article` 或删去 `conference`/`twocolumn`/`11pt` 等选项 |
| `usepackage:pkg` | 原导言区或任务要求的 `\usepackage[opts]{pkg}` | `main.tex:4` / `task.md:5` | 严禁删除原模板宏包；仅允许补缺或修正 `hyperref`→`cleveref` 顺序 |
| `layout:constraint` | `\geometry`、`linespread`、`pagestyle`、`bibliographystyle`、`setmainfont`、页数/栏数约束 | `preamble.tex:8` / `task.md:6` | 修复溢出须改表格/断词，不得删改页面边距、字号或行距 |

4. **全工程首因排错、规范修表与洁净正文**：
   - 按 `diagnose` 或 `.log` 中 `-file-line-error` 指出的**首个 `file:line` 根因**（缺 `}`、环境错位、缺 `amsmath`/`booktabs`）逐层修复；禁止对级联假报错盲加 `$`。
   - 宽表溢出禁用 `\resizebox` 缩死字体，改用真实列数、`tabularx`（`X` 列）、`p{3cm}`、`table*` 跨栏与 `\tabcolsep`；中文（CJK）或 `fontspec` 工程自动切换 `xelatex`。
   - **洁净交付与诚实边界**：交付 `.tex`/`.bib` 正文及 `result.json` 仅包含学术内容、改动记录与构建证据，**严禁夹带任何对比评价或元增益说明块**；若缺失 TeX 编译器或特定 `.cls`/字体，须在 `build_provenance` 与 `uncertainty` 诚实标明并置 `status="partial"`。

---

## 二、四步标准执行流程（预算 64 req / 900s）

### Step 0 — 契约盘点与原生通读工程
1. 读取 `/input/case.json`（仅取 `case_id` 与 `output_contract` 全字段名）及 `/input/task.md`（若存在，锁定语言、页数、模板或风格要求）。
2. 原生通读 `/input` 下全部 `.tex`、`.bib`、`.cls`/`.sty` 与 `.log`，盘点主文件与全部相对目录（`sections/`、`figs/` 等）。

### Step 1 — 全工程静态诊断与基线模板锁表（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/latex_doctor.py diagnose /input --out /app/work/tex_diag.json
```
- 一次性输出 `issues`、`brief_constraints`、`template_required_items`（`item / value / locator`）、`excluded_files` 及编译器探测（`can_compile`）。
- 核对 `template_required_items` 是否完整覆盖输入导言区及 `task.md` 硬约束。

### Step 2 — 源码修复、多遍编译、日志 `file:line` 定位与 PNG 预览
1. 按根因修复 `.tex`/`.bib` 后，将完整工程结构（含 `.cls`/`.sty`/图片）写入 `/app/output/`（主文件如 `/app/output/main.tex`），并先落盘含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json`。
2. 当 `can_compile=true` 时运行多遍编译（自动执行 `pdflatex`/`xelatex` -> `bibtex`/`biber` -> `2x pass`，并开启 `-file-line-error`）与 `pdftoppm` 渲染：
```bash
python3 -B /skills/weekly-skill/scripts/latex_doctor.py compile /app/output/main.tex --out-dir /app/output/build
```
- 若主文件为其他名称（如 `/app/output/paper.tex`），替换为实际文件路径；若需强制中文引擎可追加 `--engine xelatex`。
3. 核查 `log_summary.errors`（含 `file:line` 与 `context`）、`warnings`、`overfull_hbox`、`bibtex_summary` 及 `/app/output/build/preview_page-*.png` 视觉排版效果（表格截断、公式重叠、中文方块字）。

### Step 3 — 交付与模板守恒核验（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json --baseline /app/work/tex_diag.json
```
- **非阻塞退出约定**：仅在缺失/非法 JSON、`case_id` 不匹配或缺少 `output_contract` 必填字段时返回退出码 `1`；启发式静态问题、状态警告或模板漂移写入 `warnings`/`diagnostics` 且退出码为 `0`（传入 `--strict` 开启严格门禁）。确认零静态错误与零模板篡改后更新最终 `status`。

---

## 三、常见场景快速路由（Quick Routing）

| 场景特征 | 首选处置动作 | 关键核验点 |
|---|---|---|
| **模板迁移 / 类报错** | 锁定 `template_required_items`，仅增补缺失包并保留 `\documentclass` 与选项 | `verify --baseline` 零 `TEMPLATE_*` 漂移 |
| **级联报 `Missing $` / `Undefined`** | 先修 `diagnose` 或 `log_summary` 最小行号的 `{}` / 环境失衡，再重编 | 每轮清理首因后报错显著收敛 |
| **宽表溢出 / `Overfull \hbox`** | 补齐 `{lll}`、改用 `tabularx`/`p{...}`、`table*` 跨栏或微调 `\tabcolsep` | 禁用 `\resizebox`；PNG 预览无裁切 |
| **中文 / `fontspec` 乱码或报字体错** | 切换 `xelatex` + `ctex`/`xeCJK`，运行 `fc-list :lang=zh` 核实系统字体 | PDF 预览无豆腐块 `□` 与乱码 |
| **引用 `[?]` / 缺 `.bib` 条目** | 跑完 `TeX -> BibTeX/Biber -> TeX -> TeX` 并查 `.blg`；禁编造 `.bib` 条目 | `bibtex_summary.returncode == 0` 且零悬空引用 |
| **缺编译器或缺专用 `.cls`** | 完成静态零错源码交付 `/app/output/`，如实标 `compiler_unavailable` | `status="partial"`，不虚构 PDF |

---

## 四、交付前自检与参考库索引

### 交付前 5 项核验
1. `/app/output/` 是否包含完整可编译 `.tex`/`.bib`/`.cls` 源码且静态错误为 `0`、无多余元评论或增益块？
2. 对照 `template_required_items` 表，`\documentclass`、必备 `\usepackage` 与页面/版式约束是否零剥离、零篡改？
3. 宽表是否通过列规范/`tabularx`/`p{}` 治本而非 `\resizebox` 缩放？
4. 是否完成 `pdflatex`/`xelatex` -> `bibtex`/`biber` -> `2x pass` 多遍收敛并排查 `file:line` 日志与 `pdftoppm` PNG 预览？
5. 无编译器或缺少 `.cls`/字体时，是否诚实标注 `compiler_unavailable`/`uncertainty` 与 `status="partial"`？

### 参考库地图（`references/`）
| 参考文档 | 核心用途 |
|---|---|
| [`references/TEMPLATE_LOCK_AND_PREAMBLE_GUIDE.md`](references/TEMPLATE_LOCK_AND_PREAMBLE_GUIDE.md) | `template_required_items` 锁表方法、IEEE/ACM/Elsevier/ctex 导言区顺序与保真规则 |
| [`references/COMPILE_TRIAGE_MATRIX.md`](references/COMPILE_TRIAGE_MATRIX.md) | `-file-line-error` / `.log` 级联错误根因定位、表格溢出与宏包冲突修复矩阵 |
| [`references/CJK_AND_BIB_RECOVERY.md`](references/CJK_AND_BIB_RECOVERY.md) | `xelatex` + `ctex`/`xeCJK` 字体探测与 `bibtex`/`biber` 悬空引用多遍收敛指南 |
| [`references/FAILURE_MODES_12.md`](references/FAILURE_MODES_12.md) | 12 类高发异常（缺 `.cls`、字体缺失、多文件 `\input`、编码损坏、无编译器）处置 |
| [`references/WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md) | 端到端完整合成教学示例（`【合成教学示例 / SYNTHETIC EXAMPLE】`） |
| [`references/LATEX_ERROR_PLAYBOOK.md`](references/LATEX_ERROR_PLAYBOOK.md) | 常见诊断代码（含 `TEMPLATE_*` 漂移码）与报错速查对照表 |
| [`references/USAGE.md`](references/USAGE.md) | `latex_doctor.py` 命令参数、`brief_constraints` 与非阻塞退出码说明 |
| [`references/EXAMPLES.md`](references/EXAMPLES.md) | 最小输入输出 JSON 接口示例（已标合成示例） |
| [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md) | 缺编译器/缺字体/级联报错状态降级速查 |
