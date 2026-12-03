# 完整双篇合成教学示例（WORKED_EXAMPLE_FULL）

> **声明**：以下全部输入文件、JATS XML、查询集合、GraphML 与 `result.json` 均为 **【合成教学示例 / SYNTHETIC EXAMPLE】**，仅用于展示多篇防污染图谱构建闭环，非平台正式测试案例。

---

## 一、模拟多篇 `/input` 语料（【合成教学示例】）

1. **`corpus-manifest.json`**：
   ```json
   {
     "papers": [
       {"source_id": "primary", "doi": "10.1000/p1.syn", "title": "Paper 1: Neural Potentials for Si", "authors": ["A. Chen"]},
       {"source_id": "secondary", "doi": "10.2000/p2.syn", "title": "Paper 2: Cu-Catalyzed CO2 Reduction", "authors": ["B. Wang"]}
     ]
   }
   ```
2. **`primary-material.json`**：
   - `jats-p1-sec2-1`: *"We train a Graph Neural Network (GNN) potential on amorphous silicon at 300 K."*
   - `jats-p1-sec3-1`: *"The GNN potential achieves 1.8 meV/atom energy RMSE on the Si-test dataset."*
3. **`secondary-publisher.xml`（JATS XML，无 PDF 页码）**：
   - `<p id="jats-p2-sec2-1">A Graph Neural Network surrogate screens Cu-Zn alloys at 550 K.</p>`
   - `<p id="jats-p2-sec3-1">Sample Cu-Zn-01 exhibits 88% Faradaic efficiency using the GNN surrogate.</p>`
4. **`case.json`**：含 `case_id: "kg-synthetic-full-01"`、Paper 1 根 `doi: "10.1000/p1.syn"`（**绝不贴到 `secondary`！**）及 `output_contract`。

---

## 二、可执行查询集 `/app/work/queries.json`（【合成教学示例】）

```json
[
  {"query_id": "Q1", "type": "cross_paper_contrast", "entity": "GNN", "question": "Contrast GNN across primary and secondary papers."},
  {"query_id": "Q2", "type": "entity_neighborhood", "entity": "Si-test", "question": "Which model and RMSE are linked to Si-test?"},
  {"query_id": "Q3", "type": "entity_pair_check", "entity": "Paper 1 GNN Potential", "target_b": "Cu-Zn-01", "question": "Was Paper 1 GNN tested on Paper 2 Cu-Zn-01?"},
  {"query_id": "Q4", "type": "condition_filter", "condition": "550 K", "question": "Which edges apply strictly at 550 K?"}
]
```

---

## 三、纯净输出 `/app/output/result.json`（【合成教学示例】）

```json
{
  "case_id": "kg-synthetic-full-01",
  "status": "success",
  "knowledge_graph": {
    "nodes": [
      {
        "node_id": "N_GNN_FAMILY",
        "label": "Graph Neural Network (GNN)",
        "entity_type": "MethodFamily",
        "aliases": ["GNN"],
        "evidence": [
          {"source_id": "primary", "paragraph_id": "jats-p1-sec2-1", "quote": "Graph Neural Network (GNN) potential"},
          {"source_id": "secondary", "paragraph_id": "jats-p2-sec2-1", "quote": "Graph Neural Network surrogate"}
        ]
      },
      {
        "node_id": "N_P1_GNN",
        "label": "Paper 1 GNN Potential (Si, 300 K)",
        "entity_type": "ModelInstance",
        "aliases": [],
        "evidence": [{"source_id": "primary", "paragraph_id": "jats-p1-sec2-1", "quote": "We train a Graph Neural Network (GNN) potential on amorphous silicon at 300 K."}]
      },
      {
        "node_id": "N_P1_SI",
        "label": "Amorphous silicon (Si-test)",
        "entity_type": "Dataset",
        "aliases": ["Si-test"],
        "evidence": [{"source_id": "primary", "paragraph_id": "jats-p1-sec3-1", "quote": "1.8 meV/atom energy RMSE on the Si-test dataset."}]
      },
      {
        "node_id": "N_P2_CUZN",
        "label": "Sample Cu-Zn-01 (550 K)",
        "entity_type": "Material",
        "aliases": ["Cu-Zn-01"],
        "evidence": [{"source_id": "secondary", "paragraph_id": "jats-p2-sec3-1", "quote": "Sample Cu-Zn-01 exhibits 88% Faradaic efficiency"}]
      }
    ],
    "edges": [
      {
        "edge_id": "E1",
        "source": "N_P1_GNN",
        "relation": "evaluated_on",
        "target": "N_P1_SI",
        "conditions": "300 K; metric=1.8 meV/atom RMSE",
        "polarity": "positive",
        "evidence": [{"source_id": "primary", "paragraph_id": "jats-p1-sec3-1", "quote": "The GNN potential achieves 1.8 meV/atom energy RMSE on the Si-test dataset."}]
      },
      {
        "edge_id": "E2",
        "source": "N_GNN_FAMILY",
        "relation": "screens",
        "target": "N_P2_CUZN",
        "conditions": "550 K; Faradaic efficiency=88%",
        "polarity": "positive",
        "evidence": [{"source_id": "secondary", "paragraph_id": "jats-p2-sec3-1", "quote": "Sample Cu-Zn-01 exhibits 88% Faradaic efficiency using the GNN surrogate."}]
      }
    ]
  },
  "merge_decisions": [
    {"merged_node": "N_GNN_FAMILY", "rationale": "Shared conceptual GNN method family; Paper 1 and Paper 2 instances remain strictly separated."}
  ],
  "non_merge_conflicts": [
    {"entities": ["N_P1_GNN (300 K Si)", "Paper 2 GNN surrogate (550 K Cu-Zn)"], "reason": "Distinct model instances, datasets, and temperatures across papers; kept separate."}
  ],
  "executed_queries": [
    {"query_id": "Q1", "type": "cross_paper_contrast", "answer_status": "cross_paper_evidence", "sources_covered": ["primary", "secondary"]},
    {"query_id": "Q2", "type": "entity_neighborhood", "answer_status": "found"},
    {"query_id": "Q3", "type": "entity_pair_check", "answer_status": "not_established_in_graph"},
    {"query_id": "Q4", "type": "condition_filter", "answer_status": "found"}
  ],
  "uncertainty": [
    {"item": "Training split size of Si-test and catalyst mass of Cu-Zn-01", "reason": "Not reported in the source paragraphs."}
  ],
  "change_log": [
    "Read primary and secondary JATS paragraphs natively with zero metadata leakage.",
    "Executed 4 queries via kg_engine.py and exported GraphML.",
    "Verified via verify_kg.py (0 errors, 0 warnings)."
  ]
}
```

---

## 四、同步导出 GraphML 示例 `/app/output/knowledge_graph.graphml`（【合成教学示例】）

```xml
<?xml version="1.0" encoding="UTF-8"?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns">
  <key id="label" for="node" attr.name="label" attr.type="string"/>
  <key id="ntype" for="node" attr.name="entity_type" attr.type="string"/>
  <key id="sources" for="node" attr.name="source_ids" attr.type="string"/>
  <key id="rel" for="edge" attr.name="relation" attr.type="string"/>
  <key id="esrc" for="edge" attr.name="source_id" attr.type="string"/>
  <graph id="LiteratureKG" edgedefault="directed">
    <node id="N_GNN_FAMILY"><data key="label">Graph Neural Network (GNN)</data><data key="ntype">MethodFamily</data><data key="sources">primary,secondary</data></node>
    <node id="N_P1_GNN"><data key="label">Paper 1 GNN Potential (Si, 300 K)</data><data key="ntype">ModelInstance</data><data key="sources">primary</data></node>
    <node id="N_P1_SI"><data key="label">Amorphous silicon (Si-test)</data><data key="ntype">Dataset</data><data key="sources">primary</data></node>
    <node id="N_P2_CUZN"><data key="label">Sample Cu-Zn-01 (550 K)</data><data key="ntype">Material</data><data key="sources">secondary</data></node>
    <edge id="E1" source="N_P1_GNN" target="N_P1_SI"><data key="rel">evaluated_on</data><data key="esrc">primary</data></edge>
    <edge id="E2" source="N_GNN_FAMILY" target="N_P2_CUZN"><data key="rel">screens</data><data key="esrc">secondary</data></edge>
  </graph>
</graphml>
```

---

## 五、`material.json` 无 `source_id` 与单篇退化（Path B）示范（【合成教学示例】）

### 1. 混合 `material.json` 缺 `source_id` 的正确识别
当 `/input/material.json` 包含如下结构时（条目未写 `source_id`，但含 `role` / `section` / `jats-p2` 线索）：
```json
{
  "papers": [
    {
      "role": "primary",
      "paragraphs": [{"paragraph_id": "jats-p1-sec1-1", "text": "Primary GNN baseline on Si at 300 K."}]
    },
    {
      "section": "Secondary Paper Methods",
      "paragraphs": [{"paragraph_id": "jats-p2-sec1-1", "text": "Secondary GNN surrogate on Cu-Zn at 550 K."}]
    }
  ]
}
```
`kg_engine.py index` 与原生精读**必须**将其分别索引为 `source_id="primary"` 与 `source_id="secondary"`，绝不可全部强设为 `"primary"`。

### 2. 单篇退化处理（缺少第二篇来源）
若 `/input` 仅存在 `primary-material.json` 与 `primary-material.md`（同篇两份副本），`status` 必须设为 `"partial"`，并在 `uncertainty` 中明示 *`"Only primary paper paragraphs are present; secondary paper is absent, so cross-paper contrast is not established."`*。
