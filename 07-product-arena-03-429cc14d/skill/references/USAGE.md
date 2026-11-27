# 使用说明（USAGE）

- **依赖**：仅依赖 Python ≥ 3.8 标准库，零外部依赖。
- **支持输入格式**：BibTeX (`.bib`)、RIS (`.ris`)、JSON 条目库 + Markdown/LaTeX/TXT 稿件。
- **核心命令**：
  1. `bib_manager.py sync --manuscript <file> --bib <bib> --style gbt7714 --out /app/work/bib_sync.json`
  2. `bib_manager.py audit --result /app/output/result.json --case /input/case.json`
- **限制**：本脚本校验本地文献库内部一致性和格式化，不联网抓取外部 DOI 数据库；若原文存在悬空引用或缺失元数据，如实报告于 `dangling_keys` 与 `uncertainty`。
