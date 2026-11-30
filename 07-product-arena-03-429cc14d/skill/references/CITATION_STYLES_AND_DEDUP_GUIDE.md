# 引文规范与去重快速速查（CITATION_STYLES_AND_DEDUP_GUIDE）

> 说明：本文件为速查索引，详细格式规则与 8 类去重矩阵请分别参阅 [`CITATION_STYLE_RULES.md`](CITATION_STYLE_RULES.md)、[`DEDUP_AND_CONFLICT_MATRIX.md`](DEDUP_AND_CONFLICT_MATRIX.md) 与 [`CLAIM_PLACEMENT_AND_AUDIT_GUIDE.md`](CLAIM_PLACEMENT_AND_AUDIT_GUIDE.md)。

---

## 一、三大格式快速对照（【示例】）

| 格式 | 文内引用 | 文末条目（期刊 `[J]` / 会议 `[C]` / 预印本 `[EB/OL]`） |
|---|---|---|
| **GB/T 7714—2015** | `[1]`, `[2, 3]`, `[2-5]` | `[1] Smith A, Zhang W. Layout-aware parsing[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.` |
| **IEEE** | `[1]`, `[2], [3]` | `[1] A. Smith and W. Zhang, "Layout-aware parsing," Journal of Document AI, vol. 12, no. 3, pp. 101-115, 2024, doi: 10.1000/jdoc.2024.001.` |
| **APA 7th** | `(Smith & Zhang, 2024)` / `(Smith, 2024a, 2024b)` | `Smith, A., & Zhang, W. (2024). Layout-aware parsing. Journal of Document AI, 12(3), 101-115. https://doi.org/10.1000/jdoc.2024.001` |

---

## 二、去重与防误并核心三条

1. **正式版优先（Formal-First）**：预印本（arXiv）在前、正式期刊/会议版在后时，通过 DOI 或题名相似度归并，并**自动晋升正式版为 `kept_key`**；
2. **同作者同年防误并**：同第一作者同年份但题名相似度 `< 0.70`，独立保留并记录到 `non_merge_conflicts`（APA 自动标记 `2024a/2024b`）；
3. **缺项与悬空诚实上报**：缺 DOI/页码保持 `"unreported"`，不存在的引用键记入 `dangling_keys` 与 `uncertainty`。
