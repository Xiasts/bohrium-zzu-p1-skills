# 最小调用示例（仅作接口与流程示意）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，非平台正式案例。

## 示例输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "latex-example-001",
  "main_tex": "/input/main.tex",
  "output_contract": {
    "required_fields": ["case_id", "status", "fixed_tex_path", "diff_summary", "build_provenance", "uncertainty", "change_log"]
  }
}
```

## 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "latex-example-001",
  "status": "success",
  "fixed_tex_path": "/app/output/main.tex",
  "template_required_items": [
    {"item": "documentclass", "value": "\\documentclass[conference]{IEEEtran}", "locator": "main.tex:1"},
    {"item": "usepackage:hyperref", "value": "\\usepackage{hyperref}", "locator": "main.tex:3"}
  ],
  "diff_summary": [
    {"file": "main.tex", "line": 4, "fix": "Added \\usepackage{booktabs} for \\toprule/\\midrule/\\bottomrule."},
    {"file": "main.tex", "line": 12, "fix": "Updated tabular column spec from {ll} to {lll} to prevent 3-column overflow."}
  ],
  "build_provenance": {"engine_used": "pdflatex", "status": "compiled", "commands_run": ["pdflatex ...", "bibtex main", "pdflatex ...", "pdflatex ..."]},
  "uncertainty": [],
  "change_log": ["Ran static diagnose via latex_doctor.py", "Compiled multi-pass and verified via latex_doctor.py verify --baseline (0 errors)"]
}
```
