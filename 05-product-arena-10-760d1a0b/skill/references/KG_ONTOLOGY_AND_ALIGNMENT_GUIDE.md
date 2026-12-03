# 文献知识图谱本体设计、防混杂对齐与查询模板（KG_ONTOLOGY_AND_ALIGNMENT_GUIDE）

> 说明：提供标准实体/关系分类体系、跨篇实体合并 vs 强制分离决策规则及多跳/边界校验查询样例；细则另见 [`ENTITY_RELATION_ONTOLOGY.md`](ENTITY_RELATION_ONTOLOGY.md) 与 [`CROSS_PAPER_ISOLATION_RULES.md`](CROSS_PAPER_ISOLATION_RULES.md)。

---

## 一、推荐节点类型与关系谓词清单

- **节点类型 (`entity_type`)**：`MethodFamily`（通用方法族）、`ModelInstance`（特定文献具体模型配置）、`Material`（化学体系/样品）、`Dataset`（基准数据集）、`Condition`（温度/压力/剂量）、`Metric`（定量性能指标）、`Phenomenon`（机理现象）。
- **有向关系 (`relation`)**：`evaluated_on`、`achieves`、`outperforms`、`improves`、`reduces`、`catalyzes`、`synthesized_by`、`screens`、`fails_under`、`contradicts`。每条边必须携带 `conditions`（仅引用同篇真实条件）与 `polarity`（`positive | negative | neutral`）。

---

## 二、跨篇实体对齐红绿灯准则

| 对齐对象情形 | 决策动作 | 记录去向 |
|---|---|---|
| 同一方法概念/算法缩写全称（如 `GNN` 与 `Graph Neural Network` 作为抽象方法家族） | **允许合并为统一 `MethodFamily` 节点**，两侧分别挂载独立文献证据 | `merge_decisions` |
| 两篇论文的相同名字模型或样品，但权重/训练集/材料组分/温度条件不同 | **绝对禁止合并**；拆分为两个 `ModelInstance` / `Material` 节点 | `non_merge_conflicts` |
| `material.json` 缺 `source_id` 但带有 `secondary`/`jats-p2` 标识 | 诚实识别并归属 `secondary`，严禁强塞 `"primary"` | `corpus_index.json` |
| 同一篇内多份不同后缀源文件，或只收到单篇但接口声明两篇 | 若缺第二篇来源，立即明示单篇局限，绝不用同一文件重复充当第二篇 | `uncertainty`（`status="partial"`） |

---

## 三、推荐查询包模版（`queries.json`，至少包含正反向 3 类）

```json
[
  {"query_id": "Q1", "type": "cross_paper_contrast", "entity": "GNN", "question": "对比两篇文献中 GNN 方法的不同应用场景与条件"},
  {"query_id": "Q2", "type": "entity_neighborhood", "entity": "Si-test", "question": "查询目标材料关联的直接模型与性能指标"},
  {"query_id": "Q3", "type": "entity_pair_check", "entity": "Paper 1 GNN Potential", "target_b": "Cu-Zn-01", "question": "边界校验：Paper 1 模型是否在 Paper 2 样品上测试（应返回 not_established_in_graph）"}
]
```
此外，`kg_engine.py query` 还支持 `two_hop`（或 `path`）与 `condition_filter`，详见 [`GRAPH_QUERY_PATTERNS.md`](GRAPH_QUERY_PATTERNS.md)。

---

## 四、多条件实验对比与极端场景拆点示例

| 情形 | 错误做法 | 正确图谱建模 |
|---|---|---|
| 两篇均测同一数据集名称但划分年份不同（`2021 split` vs `2024 split`） | 合并成单一 `Dataset` 节点导致两条不同准确率直接打架 | 拆分为 `Dataset_2021` 与 `Dataset_2024`，在 `non_merge_conflicts` 说明划分版本不同 |
| 同一催化剂在 `300 K` 有效但在 `650 K` 烧结失活 | 只建 1 条 `catalyzes` 边，忽略温度上限 | 建两条带不同 `conditions` 与 `polarity` 的边：`positive`（`300 K`）与 `negative / fails_under`（`650 K`） |
| 原文明确否定某项关联（`does not improve selectivity`） | 省略不画或误建成正相关边 | 建立 `relation="does_not_improve"`（`polarity="negative"`），如实保留原文否定语义 |
