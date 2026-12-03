# 端到端完整教学示例（WORKED_EXAMPLE_FULL）

> **【合成教学示例 / SYNTHETIC EXAMPLE】**  
> 本文件为**完全合成的教学示范案例（SYNTHETIC WORKED EXAMPLE）**，用于完整演示从 `/input/` 原生通读、`template_required_items` 锁表、多文件修复、`pdflatex -> bibtex -> 2x pdflatex` 多遍编译、`file:line` 日志排查到 `/app/output/result.json` 交付的全流程，**非平台官方隐藏测试案例**。

---

## 一、模拟输入目录 `/input/`（【合成教学示例 / SYNTHETIC EXAMPLE】）

### 1. `/input/case.json`（仅用于读取 `case_id` 与 `output_contract`）
```json
{
  "case_id": "synth-latex-ieee-01",
  "output_contract": {
    "required_fields": [
      "case_id",
      "status",
      "fixed_tex_path",
      "template_required_items",
      "diff_summary",
      "build_provenance",
      "uncertainty",
      "change_log"
    ]
  }
}
```

### 2. `/input/task.md`（仅提取至 `brief_constraints`，不参与 TeX 扫描）
```markdown
Fix all LaTeX compilation and layout errors in the manuscript.
- Must preserve \documentclass[conference]{IEEEtran} and \bibliographystyle{IEEEtran}.
- Do not use \resizebox on tables.
```

### 3. `/input/main.tex`（含真实典型缺陷的原始稿件）
```latex
\documentclass[conference]{IEEEtran}
\usepackage{cleveref}
\usepackage{hyperref}
\begin{document}
\title{Spanning-Aware Document Layout Recovery}
\maketitle
\section{Method and Results}
Our R&D pipeline evaluates Eq.~\ref{eq:loss} and compares baselines in \Cref{tab:perf} \cite{chen2023}.
\begin{align}
\mathcal{L} &= \alpha \mathcal{L}_{\text{geo}} + (1-\alpha)\mathcal{L}_{\text{ord}
\end{align}
\begin{table}[t]
\centering
\caption{CPU Performance Comparison}\label{tab:perf}
\resizebox{\textwidth}{!}{
\begin{tabular}{ll}
\toprule
Method & Accuracy & Runtime (s) \\
\midrule
XY-Cut & 0.84 & 0.12 \\
Ours & 1.00 & 0.26 \\
\bottomrule
\end{tabular}}
\end{table}
\bibliographystyle{IEEEtran}
\bibliography{refs}
\end{document}
```

---

## 二、执行步骤与诊断分析（【合成教学示例 / SYNTHETIC EXAMPLE】）

1. **原生通读与 `diagnose` 建表**：
   运行 `python3 -B /skills/weekly-skill/scripts/latex_doctor.py diagnose /input --out /app/work/tex_diag.json`。
   锁定 `template_required_items`：
   - `documentclass`: `\documentclass[conference]{IEEEtran}` (`main.tex:1`)
   - `usepackage:cleveref`: `\usepackage{cleveref}` (`main.tex:2`)
   - `usepackage:hyperref`: `\usepackage{hyperref}` (`main.tex:3`)
   - `layout:bibliographystyle`: `\bibliographystyle{IEEEtran}` (`main.tex:25`)
   - `brief:template`: `Must preserve \documentclass[conference]{IEEEtran} and \bibliographystyle{IEEEtran}.` (`task.md:2`)
2. **定位全工程根因（禁改模板）**：
   - `main.tex:10`：`\mathcal{L}_{\text{ord}` 缺少闭合 `}`（诱发后续级联错误）；
   - `main.tex:1`：缺 `\usepackage{amsmath}` 与 `\usepackage{booktabs}`，且 `hyperref` 须先于 `cleveref` 加载；
   - `main.tex:8`：`R&D` 中 `&` 未转义；`eq:loss` 缺少 `\label{eq:loss}`；
   - `main.tex:15-16`：误用 `\resizebox` 包裹表格且 `{ll}` 只有 2 列却写了 3 列数据。
3. **修复并写入 `/app/output/main.tex`**（完整保留 `\documentclass[conference]{IEEEtran}` 与 `\bibliographystyle{IEEEtran}`）：
   - 补入 `\usepackage{amsmath,booktabs,tabularx}`，调整 `\usepackage{hyperref}` 在 `\usepackage{cleveref}` 之前；
   - 将 `R&D` 改为 `R\&D`，补全 `\label{eq:loss}` 与 `\mathcal{L}_{\text{ord}}` 的闭合 `}`；
   - 移除 `\resizebox`，将表格改为 `\begin{tabularx}{\columnwidth}{l c r}`（含 `\toprule`/`\midrule`/`\bottomrule`）。
4. **多遍编译与验证**：
   - 执行 `python3 -B /skills/weekly-skill/scripts/latex_doctor.py compile /app/output/main.tex --out-dir /app/output/build`：自动跑完 `pdflatex -> bibtex -> pdflatex -> pdflatex` 与 `pdftoppm`，核查 `preview_page-1.png` 无截断；
   - 执行 `python3 -B /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json --baseline /app/work/tex_diag.json`：返回 `valid: true, error_count: 0, warning_count: 0`。

---

## 三、交付 `/app/output/result.json`（【合成教学示例 / SYNTHETIC EXAMPLE】）

```json
{
  "case_id": "synth-latex-ieee-01",
  "status": "success",
  "fixed_tex_path": "/app/output/main.tex",
  "template_required_items": [
    {"item": "documentclass", "value": "\\documentclass[conference]{IEEEtran}", "locator": "main.tex:1"},
    {"item": "usepackage:hyperref", "value": "\\usepackage{hyperref}", "locator": "main.tex:3"},
    {"item": "usepackage:cleveref", "value": "\\usepackage{cleveref}", "locator": "main.tex:2"},
    {"item": "layout:bibliographystyle", "value": "\\bibliographystyle{IEEEtran}", "locator": "main.tex:25"}
  ],
  "diff_summary": [
    {"file": "main.tex", "line": 2, "fix": "Added amsmath, booktabs, tabularx and loaded hyperref before cleveref while preserving IEEEtran."},
    {"file": "main.tex", "line": 8, "fix": "Escaped R&D as R\\&D and added \\label{eq:loss} inside align."},
    {"file": "main.tex", "line": 10, "fix": "Closed missing '}' in \\mathcal{L}_{\\text{ord}}."},
    {"file": "main.tex", "line": 15, "fix": "Removed \\resizebox and replaced {ll} with {tabularx}{\\columnwidth}{l c r}."}
  ],
  "build_provenance": {
    "status": "compiled",
    "engine_used": "pdflatex",
    "commands_run": [
      "pdflatex -interaction=nonstopmode -file-line-error -output-directory=/app/output/build main.tex",
      "bibtex main (cwd=/app/output/build)",
      "pdflatex -interaction=nonstopmode -file-line-error -output-directory=/app/output/build main.tex",
      "pdflatex -interaction=nonstopmode -file-line-error -output-directory=/app/output/build main.tex"
    ],
    "pdf_path": "/app/output/build/main.pdf",
    "preview_pngs": ["/app/output/build/preview_page-1.png"],
    "log_summary": {"errors": [], "warnings": [], "overfull_hbox": []}
  },
  "uncertainty": [],
  "change_log": [
    "Inspected /input/main.tex, refs.bib, and task.md constraints natively.",
    "Diagnosed static root causes, preserved all template_required_items, compiled 4-pass PDF + PNG, verified 0 errors."
  ]
}
```
