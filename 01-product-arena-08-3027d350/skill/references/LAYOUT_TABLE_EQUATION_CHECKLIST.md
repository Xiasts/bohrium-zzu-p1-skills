# 版面、复杂表格与公式保真复核清单（LAYOUT_TABLE_EQUATION_CHECKLIST）

> 说明：配合 `run_parse_pipeline.py` 输出产物，用最小上下文轮次快速排查跨栏、复杂表与公式乱码问题。

---

## 一、快速复核四步表

| 排查对象 | 查看位置 | 高频隐患与核验动作 |
|---|---|---|
| **目录与分栏序** | `document_summary.md` → `reading_order.md` | 核对双栏正文是否先左后右；检查 `continuations` 跨页句尾连字符是否无缝拼接 |
| **学术三线/跨页表** | `tables.json` + `crops/table_*.png` | 若发现表头分两行、`±` 符号或 `continuation_of` 续表，以截图为准修正并保留 `table_footnotes` |
| **公式与上下标** | `parsed_document.json["equations"]` | 确认 `^{}` / `_{}` 与希腊字母（`α, β, Δ, λ`）未变成方框或乱码；`garbled_ratio > 0` 时必查渲染图 |
| **扫描件与侧边栏** | `pdf_health.json["anomalies"]` | 确认页眉页脚及 arXiv 竖排时间戳未混入正文句子；低字符页走 `ocr_pages` 与裁剪图确认 |
