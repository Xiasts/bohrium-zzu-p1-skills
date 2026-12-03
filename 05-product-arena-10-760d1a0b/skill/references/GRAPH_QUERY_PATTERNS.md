# 可执行图谱查询设计模式与 GraphML 导出指南（GRAPH_QUERY_PATTERNS）

> 要求：每份交付必须通过 `kg_engine.py query` 实跑 **至少 3 个多样图谱查询**，将原始输出完整并入 `result.json` 的 `executed_queries`，并导出可读 `knowledge_graph.graphml`。

---

## 一、五种内置查询类型（`kg_engine.py query`）

| `type` | 核心参数 | 适用问题 | 预期 `answer_status` |
|---|---|---|---|
| `cross_paper_contrast` | `entity`, optional `relation` | 对比同一方法族/主题在多篇文献中的条件、对象与结论差异 | `cross_paper_evidence`（≥2 篇）/ `single_paper_only` / `not_found` |
| `entity_neighborhood` | `entity`, optional `relation` | 提取指定材料、模型或指标的一跳直接邻居节点与证据边 | `found` / `not_found` |
| `entity_pair_check` | `entity`, `target_b`, optional `relation` | **边界/否定校验**：验证 Paper 1 模型是否曾测试在 Paper 2 样品上 | `supported` / `not_established_in_graph` |
| `two_hop` (`path`) | `entity`, `target_b`, optional `condition` | 检索两跳因果推理链（可按 `condition` 过滤，如 `300 K`） | `path_found` / `not_established_in_graph` |
| `condition_filter` | `condition`, optional `relation` | 按温度、数据集或气氛筛选所有符合条件的证据边子图 | `found` / `not_found` |

---

## 二、高分最小查询组合（≥3 条必选配比）

设计 `/app/work/queries.json` 时，务必包含以下三类，以全面覆盖正反验证维度：
1. **`Q1`（跨篇对比 `cross_paper_contrast`）**：针对共享 `MethodFamily` 或主题概念，检验是否同时覆盖 `primary` 与 `secondary` 两篇来源；
2. **`Q2`（局部邻域或条件过滤 `entity_neighborhood` / `condition_filter`）**：针对具体材料/模型，验证指标与实验条件是否精准定位到单篇证据；
3. **`Q3`（跨篇否定边界 `entity_pair_check`）**：故意查询 Paper 1 模型与 Paper 2 材料之间是否存在直接验证边——在跨篇不混并的前提下，**必须实测返回 `"not_established_in_graph"`**，以证明图谱未产生跨篇幻觉连边！

```json
[
  {"query_id": "Q1", "type": "cross_paper_contrast", "entity": "GNN", "question": "Contrast GNN usage and experimental conditions across primary and secondary papers."},
  {"query_id": "Q2", "type": "entity_neighborhood", "entity": "Si-test", "question": "Which model and quantitative metric are reported for amorphous silicon?"},
  {"query_id": "Q3", "type": "entity_pair_check", "entity": "Paper 1 GNN Potential", "target_b": "Cu-Zn-01", "question": "Boundary check: was Paper 1 GNN tested on Paper 2 Cu-Zn-01?"},
  {"query_id": "Q4", "type": "condition_filter", "condition": "550 K", "question": "Which relations and outcomes are strictly bounded to 550 K?"},
  {"query_id": "Q5", "type": "two_hop", "entity": "Paper 1 GNN Potential", "target_b": "Si-test", "condition": "300 K", "question": "Two-hop verification under 300 K condition."}
]
```

---

## 三、常见查询误区与诊断说明
- **不要混淆 `single_paper_only` 与 `cross_paper_evidence`**：若 `Q1` 返回 `single_paper_only`，先检查是否遗漏了次文献（`secondary`）节点挂载，或是否确实只有单篇文献提及该实体。
- **否定边界查询是加分项**：至少保留 1 条 `entity_pair_check` 验证“Paper 1 方法未在 Paper 2 样本上验证”（期望 `not_established_in_graph`），以明确展现跨篇边界。
- **长图谱局部输出**：若图谱超过 30 个节点，先用 `queries.json` 提取子图并在 `result.json` 保留完整 `matched_nodes`/`matched_edges`，避免人为删减证据字段。

---

## 四、查询输出数据结构示范（【示例】）

```json
[
  {
    "query_id": "Q1",
    "question": "Contrast GNN usage and experimental conditions across primary and secondary papers.",
    "type": "cross_paper_contrast",
    "answer_status": "cross_paper_evidence",
    "sources_covered": ["primary", "secondary"]
  },
  {
    "query_id": "Q3",
    "question": "Boundary check: was Paper 1 GNN tested on Paper 2 Cu-Zn-01?",
    "type": "entity_pair_check",
    "answer_status": "not_established_in_graph",
    "matched_nodes": [],
    "matched_edges": [],
    "note": "No direct evidence-backed edge connects these objects in the corpus."
  },
  {
    "query_id": "Q5",
    "question": "Two-hop verification under 300 K condition.",
    "type": "two_hop",
    "answer_status": "path_found",
    "paths": [["N_P1_GNN", "N_P1_EVAL", "N_P1_SI"]]
  }
]
```

---

## 三、严禁篡改查询结果 & GraphML 规范

1. **禁止手写或篡改 `answer_status`**：`executed_queries` 必须直接来自 `kg_engine.py query` 的运行结果；`not_established_in_graph` 是重要的合规边界证明，绝不可偷改成 `found`。
2. **GraphML 导出核验**：使用 `--export-graphml /app/output/knowledge_graph.graphml` 同步导出有向图，确保每个 `<node>` 携带 `label`、`entity_type`、`source_ids`，每条 `<edge>` 携带 `relation` 与 `source_id`，且无 HTML/XML 实体转义损坏。
