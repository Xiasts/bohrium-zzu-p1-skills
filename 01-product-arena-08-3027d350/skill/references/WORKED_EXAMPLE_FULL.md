# 完整端到端工作示例（【合成教学示例 / SYNTHETIC EXAMPLE】）

> **重要声明**：本文档中全部输入文件、PDF 内容、页码区块及实验数值均为**自备合成教学示例（SYNTHETIC EXAMPLE）**，仅用于演示 45-req 紧凑工作流、`colspan`/`rowspan` 合并表头重建与非阻断校验交互，**绝不代表也不冒充任何平台官方测试案例**。

---

## 1. 输入契约 `/input/case.json` & `/input/task.md`（【合成教学示例 / SYNTHETIC EXAMPLE】）

`/input/case.json`：
```json
{
  "case_id": "synth-pdf-demo-001",
  "pdf_path": "/input/demo_transformer_study.pdf",
  "output_contract": {
    "required_fields": [
      "case_id",
      "status",
      "title",
      "sections",
      "tables",
      "equations",
      "qa_answers",
      "evidence",
      "uncertainty",
      "change_log"
    ]
  }
}
```

`/input/task.md`：
> 请解析 `/input/demo_transformer_study.pdf`，剥离页眉页脚与侧边竖排栏，正确重建双栏阅读顺序、Table 1（含 `colspan`/`rowspan` 合并表头）及公式 `(1)`，回答“模型在 EN-DE 上的 BLEU 分数与 FLOPs 开销是多少”，并给出 `page`、`block_id`、`bbox` 与逐字短引。

---

## 2. Step 1–2：一键流水线运行与读 `document_summary.md`（Req 1–3）

```bash
python3 -B /skills/weekly-skill/scripts/run_parse_pipeline.py /input/demo_transformer_study.pdf --work-dir /app/work --ocr-scanned
```

先读取 `/app/work/document_summary.md`（仅约 2.5 KB，节省大量请求与上下文）：
```markdown
# Document Summary: demo_transformer_study.pdf
- **Title**: Synthetic Multi-Column Layout Study
- **Backend**: `fitz` | **Pages**: 4 | **Blocks**: 42 | **Tables**: 1 | **Equations**: 1

## Section Outline
- [p.1 | p1_b004] 1. Introduction
- [p.2 | p2_b001] 2. Model Architecture
- [p.3 | p3_b001] 3. Experimental Results

## Equations
- [p.2 | p2_b006 | Eq.1] `Attention(Q, K, V) = softmax((Q K^T) / sqrt(d_k)) V  (1)`

## Tables
- [p3_t1 | p.3 | 5x3] Table 1: Synthetic translation quality and training cost comparison.
```

结合 `pdf_health.json`（`status="ok"`，`anomalies=[]`），立即向 `/app/output/result.json` 写出带 `status="partial"` 的骨架，避免后续预算紧张时无结果交付。

---

## 3. Step 3：核验合并表头（`tables.json` + `crops/p3_t1.png`）与局部正文

读取 `/app/work/tables.json` 中 `p3_t1` 并查看 `/app/work/crops/p3_t1.png`：
```json
{
  "table_id": "p3_t1",
  "table_number": "1",
  "page": 3,
  "bbox": [110.0, 98.0, 495.0, 185.0],
  "num_columns": 5,
  "num_rows": 2,
  "headers": [
    "Model",
    "BLEU / EN-DE",
    "BLEU / EN-FR",
    "Training Cost (FLOPs) / EN-DE",
    "Training Cost (FLOPs) / EN-FR"
  ],
  "header_rows": [
    ["", "BLEU", "", "Training Cost (FLOPs)", ""],
    ["Model", "", "", "", ""],
    ["", "EN-DE", "EN-FR", "EN-DE", "EN-FR"]
  ],
  "merged_cells": [
    {"row": 0, "col": 1, "colspan": 2, "rowspan": 1, "text": "BLEU", "zone": "header"},
    {"row": 0, "col": 3, "colspan": 2, "rowspan": 1, "text": "Training Cost (FLOPs)", "zone": "header"},
    {"row": 1, "col": 0, "colspan": 1, "rowspan": 2, "text": "Model", "zone": "header"}
  ],
  "rows": [
    ["SynthBase", "25.8", "39.4", "3.3 · 10^{18}", ""],
    ["SynthBig", "28.4", "41.8", "2.3 · 10^{19}", ""]
  ],
  "table_footnotes": ["Note: Synthetic example numbers only."],
  "crop_path": "/app/work/crops/p3_t1.png"
}
```
可见：`colspan=2` 的 `BLEU` 与 `Training Cost (FLOPs)` 已分别以 `"Parent / Child"` 展开消歧；垂直居中 `rowspan=2` 的 `Model` 归入第 0 列且 `rows[0]` 无任何子表头残留。

---

## 4. Step 4：交付 `/app/output/result.json` 与非阻断校验（【合成教学示例 / SYNTHETIC EXAMPLE】）

```json
{
  "case_id": "synth-pdf-demo-001",
  "status": "success",
  "title": "Synthetic Multi-Column Layout Study",
  "sections": [
    {"heading": "1. Introduction", "level": 1, "parent_block_id": null, "page": 1, "block_id": "p1_b004", "bbox": [54.0, 220.0, 285.0, 234.0]},
    {"heading": "2. Model Architecture", "level": 1, "parent_block_id": null, "page": 2, "block_id": "p2_b001", "bbox": [54.0, 72.0, 285.0, 86.0]},
    {"heading": "3. Experimental Results", "level": 1, "parent_block_id": null, "page": 3, "block_id": "p3_b001", "bbox": [54.0, 72.0, 285.0, 86.0]}
  ],
  "tables": [
    {
      "table_id": "p3_t1",
      "table_number": "1",
      "caption": "Table 1: Synthetic translation quality and training cost comparison.",
      "page": 3,
      "bbox": [110.0, 98.0, 495.0, 185.0],
      "headers": ["Model", "BLEU / EN-DE", "BLEU / EN-FR", "Training Cost (FLOPs) / EN-DE", "Training Cost (FLOPs) / EN-FR"],
      "header_rows": [["", "BLEU", "", "Training Cost (FLOPs)", ""], ["Model", "", "", "", ""], ["", "EN-DE", "EN-FR", "EN-DE", "EN-FR"]],
      "merged_cells": [
        {"row": 0, "col": 1, "colspan": 2, "rowspan": 1, "text": "BLEU", "zone": "header"},
        {"row": 0, "col": 3, "colspan": 2, "rowspan": 1, "text": "Training Cost (FLOPs)", "zone": "header"},
        {"row": 1, "col": 0, "colspan": 1, "rowspan": 2, "text": "Model", "zone": "header"}
      ],
      "rows": [
        ["SynthBase", "25.8", "39.4", "3.3 · 10^{18}", ""],
        ["SynthBig", "28.4", "41.8", "2.3 · 10^{19}", ""]
      ],
      "table_footnotes": ["Note: Synthetic example numbers only."],
      "crop_path": "/app/work/crops/p3_t1.png"
    }
  ],
  "equations": [
    {"equation_number": "1", "text": "Attention(Q, K, V) = softmax((Q K^T) / sqrt(d_k)) V  (1)", "page": 2, "block_id": "p2_b006", "bbox": [72.0, 310.0, 275.0, 330.0]}
  ],
  "qa_answers": [
    {
      "question": "模型在 EN-DE 上的 BLEU 分数与 FLOPs 开销是多少？",
      "answer": "合成示例中 SynthBase 在 BLEU / EN-DE 为 25.8（Training Cost 3.3·10^{18} FLOPs），SynthBig 为 28.4（2.3·10^{19} FLOPs）。",
      "page": 3,
      "block_id": "p3_t1",
      "quote": "Table 1: Synthetic translation quality and training cost comparison."
    }
  ],
  "evidence": [
    {"claim": "Formula (1) on page 2", "page": 2, "block_id": "p2_b006", "bbox": [72.0, 310.0, 275.0, 330.0]},
    {"claim": "Table 1 results on page 3", "page": 3, "block_id": "p3_t1", "bbox": [110.0, 98.0, 495.0, 185.0]}
  ],
  "uncertainty": [
    {"item": "EN-FR Training Cost breakdown", "reason": "Merged cell spans EN-DE/EN-FR in synthetic table excerpt; per-language split unreported."}
  ],
  "change_log": [
    "Ran run_parse_pipeline.py (backend=fitz) and consulted document_summary.md first.",
    "Reconstructed colspan/rowspan hierarchical headers for Table 1 and verified via crops/p3_t1.png.",
    "Validated /app/output/result.json via validate_result.py (0 errors, 0 warnings)."
  ]
}
```

运行提交前校验：
```bash
python3 -B /skills/weekly-skill/scripts/validate_result.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --parsed /app/work/parsed_document.json
```
输出 `"valid": true, "error_count": 0, "warning_count": 0` 即可完成交付。
