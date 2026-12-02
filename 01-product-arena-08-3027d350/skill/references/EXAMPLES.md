# 最小调用示例（EXAMPLE）

> 声明：以下输入输出均为**自备模拟示例**，仅作接口与契约示意。

## 1. 输入 `/input/case.json` & `task.md`（【示例】）
```json
{
  "case_id": "example-sim-001",
  "pdf_path": "/input/sample_two_col.pdf",
  "output_contract": {"required_fields": ["case_id", "status", "tables", "equations", "qa_answers", "evidence", "uncertainty", "change_log"]}
}
```
> `task.md`（示例）：解析双栏 PDF，还原 Table 1（含 `colspan` 分组表头）与公式 `(1)`，输出 `page`/`block_id` 定位。

## 2. 调用命令与示例输出 `/app/output/result.json`（【示例】）
```bash
python3 /skills/weekly-skill/scripts/run_parse_pipeline.py /input/sample_two_col.pdf --work-dir /app/work --ocr-scanned
python3 /skills/weekly-skill/scripts/validate_result.py --result /app/output/result.json --case /input/case.json --parsed /app/work/parsed_document.json
```
```json
{
  "case_id": "example-sim-001",
  "status": "success",
  "tables": [{
    "table_id": "p2_t1", "caption": "Table 1: Simulated accuracy.", "page": 2, "bbox": [54.0, 120.0, 540.0, 210.0],
    "headers": ["Method", "Score / EN-DE", "Score / EN-FR"],
    "header_rows": [["", "Score", ""], ["Method", "EN-DE", "EN-FR"]],
    "merged_cells": [{"row": 0, "col": 1, "colspan": 2, "rowspan": 1, "text": "Score", "zone": "header"}],
    "rows": [["Baseline", "24.6", "39.9"], ["XY-Cut", "28.4", "41.8"]],
    "table_footnotes": ["Note: Example only."], "crop_path": "/app/work/crops/p2_t1.png"
  }],
  "equations": [{"equation_number": "1", "text": "L = alpha * D_col (1)", "page": 1, "block_id": "p1_b009", "bbox": [312.0, 420.0, 540.0, 440.0]}],
  "qa_answers": [{"question": "XY-Cut EN-DE score?", "answer": "28.4", "page": 2, "block_id": "p2_t1", "quote": "Table 1: Simulated accuracy."}],
  "evidence": [{"claim": "Table 1 on p.2", "page": 2, "block_id": "p2_b002", "bbox": [54.0, 120.0, 540.0, 210.0]}],
  "uncertainty": [{"item": "alpha", "reason": "Unreported in excerpt."}],
  "change_log": ["Ran run_parse_pipeline.py", "Verified merged headers", "Validated result.json (0 errors)."]
}
```
