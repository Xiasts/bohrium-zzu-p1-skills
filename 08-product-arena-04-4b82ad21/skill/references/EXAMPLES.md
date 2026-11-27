# 最小调用示例（仅作接口与流程示意）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，非平台正式案例。

## 示例输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "intro-example-001",
  "output_contract": {
    "required_fields": ["case_id", "status", "introduction_text", "related_work_text", "related_work_groups", "research_gaps", "contributions", "uncertainty", "change_log"]
  }
}
```

## 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "intro-example-001",
  "status": "success",
  "introduction_text": "Two-column academic PDFs break naive linear readers [R1], motivating coordinate-aware XY-cut ordering validated by internal evidence E1.",
  "related_work_text": "Rule-based heuristics [R1] fail under spanning figures, while heavy VLMs [R2] exceed tight latency budgets.",
  "related_work_groups": [
    {"group_name": "Geometric Rule Parsers", "ref_ids": ["R1"], "comparison_dimensions": ["speed", "spanning_figures"], "shared_limitations": ["Fail on mid-page spanning captions"]},
    {"group_name": "End-to-End VLM Parsers", "ref_ids": ["R2"], "comparison_dimensions": ["GPU_cost", "latency"], "shared_limitations": ["Exceed CPU container budgets"]}
  ],
  "research_gaps": [{"gap_id": "G1", "description": "No lightweight CPU method resolves mid-page spanning blocks cleanly.", "derived_from_refs": ["R1", "R2"]}],
  "contributions": [{"claim": "Spanning-aware XY-cut improves order accuracy to 100% on synthetic splits.", "evidence_ids": ["E1"]}],
  "uncertainty": [],
  "change_log": ["Indexed 2 refs and 1 internal evidence item", "Audited via intro_auditor.py (0 errors)"]
}
```
