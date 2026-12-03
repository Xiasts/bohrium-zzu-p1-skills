# 端到端全流程合成示范（WORKED_EXAMPLE_FULL）

> **声明**：以下全部输入、去重过程、摘录核验与交付产物均为**【合成教学示例 / SYNTHETIC EXAMPLE】**，仅用于展示标准接口与交付质量，不代表官方隐藏测试数据。

---

## 一、输入样例 `/input/`（【合成教学示例】）

- `/input/case.json`：
```json
{
  "case_id": "cite-worked-synth-01",
  "citation_style": "GB/T 7714-2015",
  "output_contract": {
    "required_fields": [
      "case_id", "status", "synced_manuscript", "references",
      "merge_decisions", "non_merge_conflicts", "claim_source_links", "uncertainty", "change_log"
    ]
  }
}
```
- `/input/manuscript.tex`（含预印本+正式版重复键、同作者同年不同论文、且未在摘录中核实 `lee2025` 的具体数值）：
> Early OCR pipelines degraded on low-resolution scans \cite{smith2024_other}. Layout-aware transformers improved reading order recovery \cite{smith2024_preprint,lee2025}, while normalized scores remained in [0, 1] \cite{smith2024_pub}.
- `/input/refs.bib`（4 条记录：`smith2024_preprint` 排在 `smith2024_pub` 之前，另有 `smith2024_other` 与 `lee2025`）。
- `/input/source_excerpts.json`（仅提供 `smith2024_other` 与 `smith2024_pub` 原文摘录；`lee2025` 仅含元数据无摘录）。

---

## 二、同步后的纯净交付 `/app/output/synced_manuscript.md`（【合成教学示例】）

> **注意**：正文纯净可入稿——**零 `Before vs After` 对比段、零 `Meta Gain` 段落**，`[0, 1]` 数学区间原样保留。

Early OCR pipelines degraded on low-resolution scans [1]. Layout-aware transformers improved reading order recovery [2, 3], while normalized scores remained in [0, 1] [2].

## References
[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]//ICDAR Proceedings, 2024: 45-52.
[2] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.
[3] Lee B. Cross-Page Table Linking with Graph Models[J]. TPAMI, 2025, 47: 1-14.

---

## 三、规范 `/app/output/result.json`（【合成教学示例】）

```json
{
  "case_id": "cite-worked-synth-01",
  "status": "partial",
  "synced_manuscript": "Early OCR pipelines degraded on low-resolution scans [1]. Layout-aware transformers improved reading order recovery [2, 3], while normalized scores remained in [0, 1] [2].\n\n## References\n[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]//ICDAR Proceedings, 2024: 45-52.\n[2] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.\n[3] Lee B. Cross-Page Table Linking with Graph Models[J]. TPAMI, 2025, 47: 1-14.",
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
      "reason": "Same author (smith) and year (2024) but distinct titles; kept separate."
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
    },
    {
      "para_id": "P001",
      "citation": "[2]",
      "claim": "Layout-aware transformers improved reading order recovery.",
      "matched_key": "smith2024_pub",
      "status": "supported",
      "evidence_locator": "source_excerpts.json:smith2024_pub"
    },
    {
      "para_id": "P001",
      "citation": "[3]",
      "claim": "Layout-aware transformers improved reading order recovery.",
      "matched_key": "lee2025",
      "status": "metadata_only_unverified",
      "evidence_locator": "metadata_only (no excerpt provided for lee2025)"
    }
  ],
  "uncertainty": [
    {"item": "DOI missing for smith2024_other and lee2025", "reason": "Not reported in input refs.bib; left as unreported."},
    {"item": "Full-text excerpt missing for lee2025", "reason": "Marked metadata_only_unverified; awaiting source excerpt confirmation."}
  ],
  "change_log": [
    "Promoted formal journal entry smith2024_pub over arXiv preprint smith2024_preprint.",
    "Kept smith2024_other separate in non_merge_conflicts and synchronized [1], [2, 3], [2] in GB/T 7714-2015 while preserving [0, 1]."
  ]
}
```

---

## 四、扩展分支速览：APA 7th 排序消歧与 DOCX 定点修补（【合成教学示例】）

1. **APA 7th 同作者同年消歧 + 字母序输出**：
   - 文内：`Methods (Smith, 2024a, 2024b) precede (Lee, 2025).`
   - 文末（按第一作者姓氏字母序 `Lee -> Smith (2024a) -> Smith (2024b)`）：
     - `Lee, Bob (2025). Cross-Page Table Linking with Graph Models. TPAMI, 47, 1-14.`
     - `Smith, Alice, & Zhang, Wei (2024a). Layout-Aware Parsing of Scientific PDFs. Journal of Document AI, 12(3), 101-115. https://doi.org/10.1000/jdoc.2024.001`
     - `Smith, Alice (2024b). Benchmarking Table OCR Under Low Resolution. ICDAR Proceedings, 45-52.`
2. **DOCX 保上标修补 `/app/work/docx_patches.json`**：
   ```json
   {
     "patches": [
       {"para_id": "P002", "find": "[3]", "replace": "[1]"},
       {"para_id": "P005", "find": "reading order recovery.", "replace": "reading order recovery [2, 3]."}
     ],
     "references_section": {
       "heading_regex": "^(?:references|参考文献|bibliography)\\b",
       "items": [
         "[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]//ICDAR Proceedings, 2024: 45-52.",
         "[2] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.",
         "[3] Lee B. Cross-Page Table Linking with Graph Models[J]. TPAMI, 2025, 47: 1-14."
       ]
     }
   }
   ```
