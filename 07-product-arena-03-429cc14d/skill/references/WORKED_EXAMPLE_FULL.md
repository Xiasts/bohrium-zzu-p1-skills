# 完整端到端合成教学示例（WORKED_EXAMPLE_FULL）

> **重要声明**：以下全部输入、中间步骤与输出结果均为**自备合成教学示例（【合成教学示例 / SYNTHETIC EXAMPLE】）**，仅用于演示接口调用与高质量输出格式，绝非任何平台正式测试案例。

---

## 一、模拟输入场景（【合成教学示例】）

- **`/input/manuscript.md`**：
  > 图神经解析器在大规模跨页文档上显著提升了结构恢复率，早期光学字符识别在低分辨率场景容易断裂 [1-3]。后续研究进一步补充了高阶对比实验。
- **`/input/refs.bib`**（前 2 条恰好把 arXiv 预印本排在正式期刊版之前，且同作者 2024 年有 2 篇不同论文）：
  1. `smith2024_arxiv`（preprint, `doi = 10.1000/jdoc.2024.001`）
  2. `smith2024_pub`（Journal of Document AI, vol 12(3), pp 101-115, `doi = 10.1000/jdoc.2024.001`）
  3. `smith2024_ocr`（ICDAR Proceedings, 2024, title="Benchmarking Table OCR Under Low Resolution"，无 DOI）
  4. `lee2025`（TPAMI, 2025, Cross-Page Table Linking）

---

## 二、执行流转与关键中间判断

1. **`inspect_inputs.py`**：识别为 `branch = "text_manuscript_sync"`，`requested_style = "gbt7714"`。
2. **`bib_manager.py sync`**：
   - `deduplicate_entries` 检测到 `smith2024_arxiv` 与 `smith2024_pub` DOI 相同，**将正式版 `smith2024_pub` 晋升为主条目**；
   - 检测到 `smith2024_pub` 与 `smith2024_ocr` 同作者同年份但题名不同（`sim < 0.70`），**写入 `non_merge_conflicts` 分开保留**；
   - `placement_warnings` 告警第一段句末出现打包引用 `[1-3]`。
3. **论断级拆挂人工精修**：
   - 把 `[1-3]` 按具体论断拆开：`早期光学字符识别在低分辨率场景容易断裂` → `[1]`（`smith2024_ocr`）；`大规模跨页文档结构恢复` → `[2, 3]`（`smith2024_pub` 与 `lee2025`）。
   - 同步重新按首次出现排序，保证正文中先出现 `[1]`、再出现 `[2, 3]`，文末参考文献严格 `[1]`、`[2]`、`[3]` 连续对应。

---

## 三、最终产出示意 `/app/output/synced_manuscript.md`（【合成教学示例】）

```markdown
早期光学字符识别在低分辨率场景容易断裂 [1]。针对该问题，图神经解析器与跨页关联模型在大规模跨页文档上显著提升了结构恢复率 [2, 3]。后续研究进一步补充了高阶对比实验。

## 参考文献（References）

[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]. ICDAR Proceedings, 2024: 45-52.
[2] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.
[3] Lee B. Cross-Page Table Linking with Graph Models[J]. TPAMI, 2025, 47: 1-14.
```

> 缺口透明保留：`smith2024_ocr` 与 `lee2025` 在输入 BibTeX 中未提供 DOI，保持 `"unreported"` 并写入 `uncertainty`，不凭记忆补全。
