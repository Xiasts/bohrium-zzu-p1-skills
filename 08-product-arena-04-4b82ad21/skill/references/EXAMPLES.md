# 最小调用与正反对照示例（EXAMPLES）

> **声明**：以下内容均为**合成教学示例（SYNTHETIC EXAMPLE）**，仅作接口与流程示意，非平台正式测试案例。端到端完整长示例见 [`WORKED_EXAMPLE_FULL.md`](WORKED_EXAMPLE_FULL.md)。

## 一、输入 `/input/case.json`（【合成教学示例 / SYNTHETIC EXAMPLE】）
```json
{
  "case_id": "intro-example-001",
  "output_contract": {
    "required_fields": [
      "case_id", "status", "introduction_text", "related_work_text",
      "related_work_groups", "research_gaps", "contributions",
      "evidence_table", "citation_check", "uncertainty", "change_log"
    ]
  }
}
```

## 二、标准输出 `/app/output/result.json`（【合成教学示例 / SYNTHETIC EXAMPLE】）
```json
{
  "case_id": "intro-example-001",
  "status": "success",
  "introduction_text": "Multi-column academic PDFs break linear extractors under CPU budgets and normalized score bounds [0, 1] [R1], as summarized in [Table 1].",
  "related_work_text": "Rule-based heuristics [R1] fail under spanning figures, while heavy VLMs [R2] exceed tight latency budgets.",
  "related_work_groups": [
    {"group_name": "Geometric Rule Parsers", "ref_ids": ["R1"], "comparison_dimensions": ["speed", "spanning_figures"], "shared_limitations": ["Fail on mid-page spanning captions"]},
    {"group_name": "End-to-End VLM Parsers", "ref_ids": ["R2"], "comparison_dimensions": ["GPU_cost", "latency"], "shared_limitations": ["Exceed CPU container budgets"]}
  ],
  "research_gaps": [{"gap_id": "G1", "description": "No lightweight CPU method resolves mid-page spanning blocks cleanly.", "derived_from_refs": ["R1", "R2"]}],
  "contributions": [{"claim": "Spanning-aware XY-cut achieves 1.00 order accuracy in 0.26s CPU.", "evidence_ids": ["E1"]}],
  "evidence_table": [{"contribution_id": "C1", "claim": "Spanning-aware XY-cut achieves 1.00 order accuracy in 0.26s CPU.", "evidence_ids": ["E1"], "status": "verified"}],
  "citation_check": {"cited_refs": ["R1", "R2"], "all_valid": true},
  "uncertainty": [],
  "change_log": ["Read /input materials natively + indexed 2 refs and 1 internal evidence item", "Audited via intro_auditor.py (0 errors)"]
}
```

## 三、关键正反写法速览（更多见 [`GOOD_VS_BAD_FEW_SHOT.md`](GOOD_VS_BAD_FEW_SHOT.md)）

1. **开篇约束（Move 1a）**：禁 *"In recent years... Before vs After Skill Gain"*；须首段直击具体约束并保留 `[0, 1]` 等真实数值区间。
2. **相关工作对比（Move 1b）**：禁逐篇流水账；须归并 ≥2 条技术路线并在统一维度下对比共同局限。
3. **薄案例贡献声明**：禁输出 `"contributions": []`；须保留聚焦方法贡献并标注 `[AUTHOR CHECK]` 与 `status="partial"`。
