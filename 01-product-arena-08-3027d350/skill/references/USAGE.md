# 使用与方法说明（USAGE）

- **能力**：单/双/多栏科研 PDF 解析（XY-cut 排序、页眉页脚/侧边栏剥离、跨栏/跨页续接、`colspan`/`rowspan` 合并表头三线表还原、PNG 截图、扫描/CMap 乱码/旋转页处理、页码区块溯源）。
- **运行时**：纯 Python ≥ 3.8 标准库启动，自动探测 `pymupdf`/`fitz`、`pdftotext`/`pdftoppm`/`pdfinfo`、`pdfplumber`、`pypdf`、`tesseract`。
- **调用（46-req 流）**：
  ```bash
  python3 /skills/weekly-skill/scripts/run_parse_pipeline.py <INPUT_PDF> --work-dir /app/work --ocr-scanned
  python3 /skills/weekly-skill/scripts/validate_result.py --result /app/output/result.json --case /input/case.json --parsed /app/work/parsed_document.json
  ```
- **阅读与校验**：先读 `document_summary.md` 再局部查 `reading_order.md` 或 `crops/p*_t*.png`。`validate_result.py` 默认仅在缺失/非法 JSON、`case_id` 不匹配、缺失 `output_contract` 字段或非法 `status` 时返回 `1`，其余写入 `warnings` 与 `table_diagnostics`（`--strict` 可升格阻断）。
- **输入输出**：`/input/case.json` 与 `task.md` 仅作契约/指令源；最终写入 `/app/output/result.json`（含 `case_id`、`status`、`output_contract` 全字段、`evidence`、`uncertainty`、`change_log`）。
