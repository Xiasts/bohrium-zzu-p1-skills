# 最小调用与端到端输出示例（EXAMPLES）

> **声明**：以下内容均为**【合成教学示例 / SYNTHETIC EXAMPLE】**，仅用于说明接口契约、字段级原文证据结构与交付样式，不代表平台任何正式案例或真实测试成绩。

---

## 一、示例输入 `/input/case.json`（【合成教学示例】）

```json
{
  "case_id": "cite-synthetic-example-01",
  "citation_style": "GB/T 7714-2015",
  "output_contract": {
    "required_fields": [
      "case_id",
      "status",
      "synced_manuscript",
      "references",
      "merge_decisions",
      "non_merge_conflicts",
      "claim_source_links",
      "field_evidence",
      "uncertainty",
      "change_log"
    ]
  }
}
```

## 二、示例输出 `/app/output/result.json`（【合成教学示例】）

```json
{
  "case_id": "cite-synthetic-example-01",
  "status": "partial",
  "synced_manuscript": "Early OCR pipelines degraded on low-resolution scans [1]. Layout-aware transformers improved multi-column reading order recovery [2, 3].\n\n## References\n[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]//ICDAR Proceedings, 2024: 45-52.\n[2] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.\n[3] Lee B. Cross-Page Table Linking with Graph Models[J]. TPAMI, 2025, 47: 1-14.",
  "references": [
    {"number": 1, "key": "smith2024_other", "doi": "unreported", "formatted": "[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]//ICDAR Proceedings, 2024: 45-52."},
    {"number": 2, "key": "smith2024_pub", "doi": "10.1000/jdoc.2024.001", "formatted": "[2] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001."},
    {"number": 3, "key": "lee2025", "doi": "unreported", "formatted": "[3] Lee B. Cross-Page Table Linking with Graph Models[J]. TPAMI, 2025, 47: 1-14."}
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
      "reason": "Same first author (smith) and year (2024) with distinct titles; kept separate."
    }
  ],
  "claim_source_links": [
    {
      "para_id": "P001",
      "citation": "[1]",
      "claim": "Early OCR pipelines degraded on low-resolution scans.",
      "matched_key": "smith2024_other",
      "status": "supported",
      "evidence_locator": "source_excerpts.json:smith2024_other"
    }
  ],
  "field_evidence": [
    {"key": "smith2024_pub", "field": "doi", "value": "10.1000/jdoc.2024.001", "source_file": "refs.bib"},
    {"key": "lee2025", "field": "doi", "value": "unreported", "source_file": "refs.bib"}
  ],
  "uncertainty": [
    {"item": "DOI missing for smith2024_other and lee2025", "reason": "Not reported in input refs.bib; left as unreported."}
  ],
  "change_log": [
    "Promoted formal journal entry smith2024_pub over arXiv preprint smith2024_preprint.",
    "Synchronized sequential citations [1], [2, 3] and exported clean /app/output/synced_manuscript.md."
  ]
}
```
