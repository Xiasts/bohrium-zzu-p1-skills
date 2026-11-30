# 输出契约适配与标准化产物模板（OUTPUT_CONTRACT_AND_TEMPLATES）

> 核心原则：**以 `/input/case.json` 声明的 `output_contract` 为最高契约准绳**；先匹配字段名与嵌套结构并早落盘，再补充人类可直接使用的 Markdown/DOCX 成稿。

---

## 一、`/app/output/result.json` 标准结构模板（默认推荐字段）

> **说明**：若某道题目的 `case.json` `output_contract` 使用不同字段名（例如 `reconciled_manuscript` 或 `bibliography_list`），**优先按 `output_contract` 命名写入**，不要硬塞冲突键名或随意改名。

```json
{
  "case_id": "<EXACT case_id FROM /input/case.json>",
  "status": "success",
  "style": "gbt7714",
  "synced_manuscript": "<可继续编辑的正文（不含 \\cite{} 残留与悬空伪编号）>",
  "references": [
    {
      "number": 1,
      "key": "smith2024_other",
      "doi": "unreported",
      "formatted": "[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]. ICDAR Proceedings, 2024: 45-52."
    }
  ],
  "merge_decisions": [
    {
      "kept_key": "smith2024_pub",
      "merged_key": "smith2024_preprint",
      "reason": "exact_doi_match (10.1000/jdoc.2024.001); formal_version_promoted"
    }
  ],
  "non_merge_conflicts": [
    {
      "keys": ["smith2024_pub", "smith2024_other"],
      "reason": "Same author (smith) and year (2024) but distinct titles (sim=0.31); kept separate."
    }
  ],
  "claim_source_links": [
    {
      "citation": "[1]",
      "para_id": "P001",
      "claim": "Early OCR pipelines failed on low-resolution scans.",
      "matched_key": "smith2024_other",
      "evidence_locator": "refs.bib:smith2024_other",
      "status": "matched"
    }
  ],
  "uncertainty": [
    {
      "item": "DOI for smith2024_other",
      "reason": "Missing in input BibTeX; kept unreported without guessing."
    }
  ],
  "change_log": [
    "Inspected /input manifest and verified GB/T 7714-2015 contract.",
    "Merged preprint smith2024_preprint into formal record smith2024_pub; separated distinct 2024 paper.",
    "Renumbered in-text citations and reference list sequentially [1]-[3]."
  ]
}
```

---

## 二、可读 Markdown 成稿模板（`/app/output/synced_manuscript.md`）

```markdown
<同步重排且已按论断拆挂的干净正文>

## 参考文献（References）

[1] ...
[2] ...
```

*(若同时产出修补审计说明，可单独写入 `/app/output/citation_audit_report.md`，保持主稿件正文纯净可直接提交排版。)*
