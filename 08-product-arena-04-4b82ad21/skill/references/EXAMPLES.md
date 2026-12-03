# 最小调用与正反对照示例（EXAMPLES）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，非平台正式案例。

## 一、输入 `/input/case.json`（【示例】）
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

## 二、标准输出 `/app/output/result.json`（【示例 / EXAMPLE】）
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
  "change_log": ["Indexed 2 refs and 1 internal evidence item", "Audited via intro_auditor.py (0 errors)"]
}
```

## 三、好坏写法对照（Good vs. Bad Few-Shot Examples）

1. **开篇约束（Move 1）**：
   - **Bad**: *"In recent years, PDF parsing has attracted widespread attention [R99]. Before vs After Skill Gain: +20%."*（空洞套话 + 编造文献 + 正文夹带元增益块）
   - **Good**: *"Multi-column academic PDFs require sub-second reading-order recovery under strict CPU memory limits and normalized [0, 1] confidence bounds [R1]."*（具体约束 + 保留数学区间 `[0, 1]` + 真实文献）
2. **相关工作对比（Move 2a）**：
   - **Bad**: *"Smith [R1] proposed XY-cut. Lee [R2] proposed a VLM."*（逐篇流水账，无分组无维度）
   - **Good**: *"Prior parsers split into geometric heuristics [R1] and VLMs [R2]; while heuristics run on CPU yet break on spanning captions, VLMs handle complex layouts at prohibitive GPU latency."*（双路线 + 统一维度 + 共同局限）
3. **无实证薄案例的贡献声明（Completeness Grid Fallback）**：
   - **Bad**: `"contributions": []` 或 `"Our method beats all SOTA by 15%."`（空贡献或凭空编造指标）
   - **Good**: `"contributions": [{"claim": "Proposed layout-graph fusion module [AUTHOR CHECK: confirm F1 and runtime on benchmark split].", "evidence_ids": ["[AUTHOR CHECK]"]}]` + `"status": "partial"`（贡献永不为空 + 诚实占位）
