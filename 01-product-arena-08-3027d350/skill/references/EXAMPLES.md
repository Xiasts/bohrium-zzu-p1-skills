# 最小调用示例（仅作接口与流程示意）

> **重要声明**：以下全部输入与输出均为**自备构造示例（EXAMPLE）**，仅用于说明调用格式与字段契约，**不代表也不冒充任何平台正式测试案例或白板结果**。

---

## 1. 示例输入

### `/input/case.json`（示例）
```json
{
  "case_id": "example-sim-001",
  "pdf_path": "/input/sample_two_col.pdf",
  "output_contract": {
    "required_fields": [
      "case_id",
      "status",
      "document_structure",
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

### `task.md`（示例）
> 请解析所附双栏科研 PDF，恢复正确阅读顺序并剥离页眉页脚，抽取标题、作者、摘要、章节结构、表 1 实验对比数据及公式 (1)，回答“模型 B 相比基线提升了多少”并给出精确页码与区块定位；若某项未报告或不可读，请如实说明。

---

## 2. 示例调用命令

```bash
# Step 1: 一键运行体检、版面重排与表格裁剪
python3 /skills/weekly-skill/scripts/run_parse_pipeline.py \
  /input/sample_two_col.pdf \
  --work-dir /app/work \
  --ocr-scanned

# Step 2-3: 阅读 /app/work/reading_order.md 与 /app/work/tables.json，按需核对 /app/work/crops/*.png
#         写出 /app/output/result.json（先保存 partial，再更新为最终结果）

# Step 4: 提交前契约与溯源校验
python3 /skills/weekly-skill/scripts/validate_result.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --parsed /app/work/parsed_document.json
```

---

## 3. 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）

```json
{
  "case_id": "example-sim-001",
  "status": "success",
  "document_structure": {
    "title": "Example Study on Multi-Column Document Parsing",
    "authors_affiliations": [
      "Alice Zhang1, Bob Li2 — 1Demo Lab, ZZU"
    ],
    "abstract": "Abstract: We present a layout-aware benchmark...",
    "sections": [
      {
        "heading": "1. Introduction",
        "page": 1,
        "block_id": "p1_b003",
        "bbox": [54.0, 210.4, 288.5, 224.1]
      },
      {
        "heading": "2. Experimental Results",
        "page": 2,
        "block_id": "p2_b001",
        "bbox": [54.0, 78.2, 288.0, 92.0]
      }
    ],
    "headers_footers_stripped_count": 4
  },
  "tables": [
    {
      "table_id": "p2_t1",
      "caption": "Table 1: Parsing accuracy (%) on synthetic multi-column pages.",
      "page": 2,
      "bbox": [54.0, 120.0, 540.0, 210.0],
      "headers": ["Method", "Reading Order Acc", "Table F1"],
      "rows": [
        ["Baseline Raw Dump", "61.2%", "0.45"],
        ["Layout XY-Cut Skill", "96.8%", "0.91"]
      ],
      "table_footnotes": ["Note: Example simulated numbers only."],
      "crop_path": "/app/work/crops/p2_t1.png"
    }
  ],
  "equations": [
    {
      "equation_number": "1",
      "text": "L_total = alpha * L_order + beta * L_cell  (1)",
      "page": 1,
      "block_id": "p1_b009",
      "bbox": [312.0, 420.0, 540.0, 440.0]
    }
  ],
  "qa_answers": [
    {
      "question": "模型 B 相比基线提升了多少？",
      "answer": "示例中 Layout XY-Cut Skill 相比 Baseline Raw Dump 在 Reading Order Acc 提升 35.6 个百分点（96.8% vs 61.2%），Table F1 提升 0.46。",
      "page": 2,
      "block_id": "p2_b002",
      "quote": "Table 1: Parsing accuracy (%) on synthetic multi-column pages."
    }
  ],
  "evidence": [
    {
      "claim": "Title and Introduction located on page 1",
      "page": 1,
      "block_id": "p1_b003",
      "bbox": [54.0, 210.4, 288.5, 224.1]
    },
    {
      "claim": "Table 1 experimental comparison on page 2",
      "page": 2,
      "block_id": "p2_b002",
      "bbox": [54.0, 120.0, 540.0, 210.0]
    }
  ],
  "uncertainty": [
    {
      "item": "Ablation hyperparameter alpha/beta values",
      "reason": "原文示例未报告具体数值，已标为未报告，未作猜测。"
    }
  ],
  "change_log": [
    "Probe backend selected pdftotext_bbox (Poppler 26.02.0).",
    "Stripped 4 repeated header/footer lines and preserved in headers_footers.",
    "Validated result.json against case.json and parsed_document.json (0 errors)."
  ]
}
```
