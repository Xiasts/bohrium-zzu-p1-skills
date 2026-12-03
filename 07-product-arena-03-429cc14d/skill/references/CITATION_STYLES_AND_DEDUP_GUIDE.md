# 引文规范对照与文献去重决策指南（CITATION_STYLES_AND_DEDUP_GUIDE）

> 说明：提供 GB/T 7714—2015、IEEE 与 APA 三类主流规范速查，以及文献合并与论断挂载冲突核查模板。

---

## 一、三大格式快速对照表（【示例】）

| 格式 | 文内引用 | 文末期刊格式 `[J]` / Conference `[C]` / 预印本 `[EB/OL]` |
|---|---|---|
| **GB/T 7714—2015** | `[1]`, `[2, 3]`, `[2-5]` | `[1] Smith A, Zhang W. Layout-aware parsing[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.` |
| **IEEE** | `[1]`, `[2], [3]` | `[1] A. Smith and W. Zhang, "Layout-aware parsing," Journal of Document AI, vol. 12, no. 3, pp. 101-115, 2024, doi: 10.1000/jdoc.2024.001.` |
| **APA 7th** | `(Smith & Zhang, 2024)` / `(Smith, 2024a, 2024b)` | `Smith, A., & Zhang, W. (2024). Layout-aware parsing. Journal of Document AI, 12(3), 101-115. https://doi.org/10.1000/jdoc.2024.001` |

---

## 二、去重与同作者防误并决策表

| 场景 | 判定依据 | 执行动作 | 记录字段 |
|---|---|---|---|
| **预印本 + 正式发表版（同 DOI）** | `doi_A == doi_B` 且非空 | 归并；优先保留期刊/会议条目，补全缺失字段 | `merge_decisions` |
| **arXiv + 正式发表版（无 DOI）** | `title_sim >= 0.90` 且第一作者姓氏一致 | 归并；若年份或题名副标题微调，注明“高相似保留正式版” | `merge_decisions` |
| **同作者同年不同论文** | `author` + `year` 相同，但 `title_sim < 0.70` | **严禁归并**；全部独立保留；APA 格式自动编号 `2024a / 2024b` | `non_merge_conflicts` |
| **正文 `\cite{k}` 不在库中** | 库中无匹配 key | 不得编造补库；保持原文占位并标入缺口清单 | `dangling_keys`, `uncertainty` |

---

## 三、论断—引用精准挂载反例 vs 正例

- **错误写法（段末打包堆叠）**：*“双栏解析容易串栏。后续工作引入了视觉定位并减少了表格错位。我们在低分辨率扫描件上测试发现 OCR 错误率较高 [1-3]。”*
- **正确写法（按主张拆回具体句）**：*“早期 OCR 流程在低分辨率扫描件上失效 [1]。近代版面解析器 [2, 3] 通过协调多栏顺序与图块关系降低了错位，而 [2] 提供了完整结构验证。”*
