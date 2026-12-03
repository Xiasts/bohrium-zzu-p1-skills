# 最小调用示例（EXAMPLES）

> **声明**：以下全部输入输出均为**自备模拟示例（EXAMPLE）**，非平台正式测试案例；完整长篇教学示例请见 [`WORKED_EXAMPLE_FULL.md`](WORKED_EXAMPLE_FULL.md)。

## 输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "kg-example-001",
  "output_contract": {
    "required_fields": ["case_id", "status", "knowledge_graph", "merge_decisions", "non_merge_conflicts", "executed_queries", "uncertainty", "change_log"]
  }
}
```

## 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "kg-example-001",
  "status": "success",
  "knowledge_graph": {
    "nodes": [
      {"node_id": "N_GNN", "label": "Graph Neural Network", "entity_type": "MethodFamily", "aliases": ["GNN"], "evidence": [{"source_id": "primary", "paragraph_id": "sec2-p1", "quote": "We employ a Graph Neural Network (GNN)"}]},
      {"node_id": "N_CAT_A", "label": "Sample-A (Paper 1 Cu catalyst)", "entity_type": "Material", "evidence": [{"source_id": "primary", "paragraph_id": "sec3-p1", "quote": "Cu catalyst Sample-A achieved 90% yield"}]},
      {"node_id": "N_CAT_B", "label": "Sample-B (Paper 2 Cu catalyst)", "entity_type": "Material", "evidence": [{"source_id": "secondary", "paragraph_id": "p_002", "quote": "Commercial Cu catalyst achieved 72% yield at 500 K"}]}
    ],
    "edges": [
      {"edge_id": "E1", "source": "N_GNN", "relation": "predicts_for", "target": "N_CAT_A", "conditions": "Paper 1 split", "polarity": "positive", "evidence": [{"source_id": "primary", "paragraph_id": "sec3-p1", "quote": "GNN predicts yield for Sample-A"}]}
    ]
  },
  "merge_decisions": [{"merged_node": "N_GNN", "rationale": "Conceptual GNN architecture family referenced consistently."}],
  "non_merge_conflicts": [{"entities": ["N_CAT_A", "N_CAT_B"], "reason": "Shared Cu term refers to distinct physical samples tested under different conditions; kept separate."}],
  "executed_queries": [
    {"query_id": "Q1", "question": "What does N_GNN connect to?", "answer_status": "found"},
    {"query_id": "Q2", "question": "Contrast Cu catalyst across papers", "answer_status": "cross_paper_evidence"},
    {"query_id": "Q3", "question": "Does Paper 1 report Sample-B?", "answer_status": "not_established_in_graph"}
  ],
  "uncertainty": [{"item": "Paper 2 catalyst surface area", "reason": "Not reported in text."}],
  "change_log": ["Read primary & secondary materials natively", "Executed 3 queries via kg_engine.py", "Verified via verify_kg.py (0 errors)"]
}
```

## 自定义 `output_contract` 最小适配示例（【示例】）
当 `/input/case.json` 要求 `{"required": ["case_id", "status", "custom_deliverable"]}` 时，直接输出：
```json
{
  "case_id": "kg-custom-001",
  "status": "success",
  "custom_deliverable": {
    "summary": "Primary GNN potential evaluated on Si-test (1.8 meV/atom RMSE, 300 K); secondary GNN surrogate screens Cu-Zn-01 (88% FE, 550 K). Kept separate in non_merge_conflicts."
  }
}
```
运行 `verify_kg.py`（不加 `--strict`）将返回 `valid: true`、`exit 0`。
