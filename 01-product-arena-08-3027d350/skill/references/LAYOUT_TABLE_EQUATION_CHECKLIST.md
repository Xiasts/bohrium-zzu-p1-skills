# 版面、合并表头与公式保真复核清单（LAYOUT_TABLE_EQUATION_CHECKLIST）

> 说明：配合 `run_parse_pipeline.py` 输出产物，在 46 次请求预算内用最小上下文轮次快速排查跨栏、合并表头与公式乱码问题。

---

## 一、快速复核四步表

| 排查对象 | 查看位置 | 高频隐患与核验动作 |
|---|---|---|
| **目录与分栏序** | `document_summary.md` → 定向 `reading_order.md` 片段 | 核对双栏正文是否先左后右；检查 `continuations` 跨页句尾连字符是否无缝拼接 |
| **合并表头 (`colspan`/`rowspan`) 与续表** | `tables.json`（`headers`, `header_rows`, `merged_cells`）+ `crops/p*_t*.png` | 1. 跨栏父表头需展开为 `"Parent / Child"`（避免出现重复 `EN-DE` 列名）；<br>2. 垂直折行/`rowspan` 表头需合并（如 `Sequential Operations`），不得把子表头残留在 `rows[0]`；<br>3. 核对表内跨列说明行、`continuation_of` 跨页合表与 `table_footnotes` |
| **公式与上下标** | `document_summary.md` → `parsed_document.json["equations"]` | 确认 `^{}` / `_{}` 与希腊字母（`α, β, Δ, λ`）未变成方框或乱码；`garbled_ratio > 0` 时必查渲染图 |
| **扫描件与侧边栏** | `pdf_health.json["anomalies"]` | 确认页眉页脚及 arXiv 竖排时间戳未混入正文句子；低字符页走 `ocr_pages` 与 `crops/flagged_p*.png` 确认 |
