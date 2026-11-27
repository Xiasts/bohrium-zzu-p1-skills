---
name: latex-writing-compiler
description: >
  Reproducible LaTeX academic authoring, multi-file static diagnosis (environments, braces, package
  load order, tabular column alignment, \\ref/\\label/\\cite matching), multi-pass TeX compilation
  with full log root-cause localization, and PDF/PNG preview verification skill. Trigger when
  editing, fixing, or compiling LaTeX manuscripts or producing /app/output/result.json.
version: 1.0.0
tags: [latex, compilation, tabular, cross-references, reproducible-build]
---

# LaTeX Writing & Compilation — 源码诊断、多遍编译收敛与可复现构建技能

本 Skill 面向 LaTeX 论文源码编写与编译排错任务，重点解决基础 Agent 的四个痛点：**逐行猜错停在第一条（编译得通）、表格列溢出与宏包冲突改坏版式（改得对）、只交碎片不交完整可编辑源码（交得可用）、缺失 TeX 版本与编译轮次记录（复现得了）**。

---

## 一、核心原则

1. **先静态全量体检，再动手改码**：在调编译器前先跑 `latex_doctor.py diagnose`，一次性收集全工程所有文件/行号级错漏（未闭合环境、缺失宏包、`tabular` 列溢出、重复/未定义 `\label` 与 `\cite`、`hyperref`/`cleveref` 加载顺序），不靠单条报错反复盲试。
2. **禁止掩盖溢出与伪造编译成功**：禁止用强行 `\resizebox` 掩盖宽表错误；若容器中不存在 `pdflatex` / `xelatex` 等 TeX 引擎，必须诚实报告 `compiler_unavailable` 并交付静态全量校验通过的 `.tex` 源码，绝不假称“已编译通过”。
3. **保存可编辑源码 + 渲染预览**：完整 `.tex` / `.bib` 源码输出至 `/app/output/`；编译成功时通过 `pdftoppm` 生成 PNG 预览图供视觉核对表格/公式溢出。
4. **记录构建环境与多遍轮次**：在 `build_provenance` 记录发动机（`xelatex` / `pdflatex`）、编译命令序列、引用收敛情况与宏包依赖。

---

## 二、标准执行流程

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，以下命令直接调用 `/skills/weekly-skill/scripts/`（本地调试用相对路径）。错误代码手册与兼容策略见 `references/`。

### Step 0 — 读取契约与工程结构
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），定位主 `.tex` 文件、`.bib` 文件、模板 `.cls`/`.sty` 与 `output_contract` 全部必需字段。

### Step 1 — 静态全量诊断与工具链探测（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/latex_doctor.py diagnose "<MAIN_TEX>" --out /app/work/tex_diag.json
```

### Step 2 — 修复源码并多遍编译收敛
先向 `/app/output/` 写入修复后的完整 `.tex`/`.bib` 源码与初始 `status="partial"` 的 `result.json`；若 `can_compile=true`，运行多遍编译（`pdflatex/xelatex -> bibtex -> 多遍收敛`）与 PNG 预览：
```bash
python3 /skills/weekly-skill/scripts/latex_doctor.py compile "<FIXED_MAIN_TEX>" --out-dir /app/output/build
```
读取日志摘要与 PNG 预览修复全部 `errors`、`bibtex` 警告与 `Overfull \hbox` 警告，确保引用收敛且无表格裁切溢出。

### Step 3 — 交付前源码复查与契约校验（必跑）
```bash
python3 /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json
```
确认交付 `.tex` 零静态错误、`output_contract` 全字段完备且 `build_provenance` 诚实记录编译环境后结束。
