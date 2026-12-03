# 文献知识图谱本体设计、防混杂对齐与查询模板（KG_ONTOLOGY_AND_ALIGNMENT_GUIDE）

> 说明：提供标准实体/关系分类体系、跨篇实体合并 vs 强制分离决策规则及多跳/边界校验查询样例。

---

## 一、推荐节点类型与关系谓词清单

- **节点类型 (`entity_type`)**：`MethodFamily`（通用方法族）、`ModelInstance`（特定文献具体模型配置）、`Material`（化学体系/样品）、`Dataset`（基准数据集）、`Condition`（温度/压力/剂量）、`Metric`（定量性能指标）。
- **有向关系 (`relation`)**：`evaluated_on`、`achieves`、`outperforms`、`improves`、`reduces`、`catalyzes`、`synthesized_by`、`screens`、`fails_under`、`contradicts`。每条边建议携带 `conditions` 字段锁定适用温度、溶剂、样本划分与预算前提。

---

## 二、跨篇实体对齐红绿灯准则

| 对齐对象情形 | 决策动作 | 记录去向 |
|---|---|---|
| 同一方法概念/算法缩写全称（如 `GNN` 与 `Graph Neural Network` 作为抽象方法家族） | **允许合并为统一 `MethodFamily` 节点**，两侧分别挂载独立文献证据 | `merge_decisions` |
| 两篇论文的相同名字模型或样品，但权重/训练集/材料组分/温度条件不同 | **绝对禁止合并**；拆分为两个 `ModelInstance` / `Material` 节点 | `non_merge_conflicts` |
| 同一篇内多份不同后缀源文件，或只收到单篇但接口声明两篇 | 若缺第二篇来源，立即明示单篇局限，绝不用同一文件重复充当第二篇 | `uncertainty` |

---

## 三、推荐查询包模版（`queries.json`，至少包含正反向 3 类）

```json
[
  {"query_id": "Q1", "type": "cross_paper_contrast", "entity": "GNN", "question": "对比两篇文献中 GNN 方法的不同应用场景与条件"},
  {"query_id": "Q2", "type": "entity_neighborhood", "entity": "Si-test", "question": "查询目标材料关联的直接模型与性能指标"},
  {"query_id": "Q3", "type": "entity_pair_check", "entity": "Paper 1 GNN Potential", "target_b": "Cu-Zn-01", "question": "边界校验：Paper 1 模型是否在 Paper 2 样品上测试（应返回 not_established_in_graph）"}
]
```
此外，`kg_engine.py query` 还内置支持 `two_hop`（跨两跳推理链检查）和 `condition_filter`（按温度/实验条件筛选子图）。
