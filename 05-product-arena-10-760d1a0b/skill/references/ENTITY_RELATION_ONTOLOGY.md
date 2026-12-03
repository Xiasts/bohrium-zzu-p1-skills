# 文献知识图谱实体与关系本体规范（ENTITY_RELATION_ONTOLOGY）

> 用途：定义科研文献知识图谱的标准节点类型、有向关系谓词、条件与极性属性及单篇独立校验约束，确保实体归类统一、边条件可回溯且跨篇零混同。

---

## 一、七类标准节点类型（`entity_type`）与属性契约

| `entity_type` | 语义定义 | 跨篇合并策略 | 必备属性建议 | 示例 |
|---|---|---|---|---|
| `MethodFamily` | 抽象算法家族或通用理论框架 | 同名同概念可合并（记入 `merge_decisions`），两侧挂独立证据 | `node_id`, `label`, `aliases`, `evidence` | `Graph Neural Network (GNN)` |
| `ModelInstance` | 特定文献中具体架构/权重/训练配置的模型实例 | **禁止跨篇合并**（记入 `non_merge_conflicts`） | `node_id`, `label`, `evidence` | `Paper 1 GNN Potential (Si, 300 K)` |
| `Material` | 具体化学体系、催化剂样品、合金或器件原型 | 组分/批次/处理工艺不同时**禁止合并** | `node_id`, `label`, `aliases`, `evidence` | `Sample Cu-Zn-01 (550 K)` |
| `Dataset` | 基准数据集、划分版本或模拟集合 | 版本/切分不同时独立建点 | `node_id`, `label`, `evidence` | `Si-test dataset` |
| `Condition` | 温度、压力、气氛、算力预算、学习率等实验前提 | 严格绑定所属文献，禁止跨篇迁移 | `node_id`, `label`, `evidence` | `300 K; amorphous Si` |
| `Metric` | 定量评估指标与单位口径 | 保留原始指标名与单位，禁止偷换口径 | `node_id`, `label`, `evidence` | `1.8 meV/atom energy RMSE` |
| `Phenomenon` | 物理效应、失效模式或机制结论 | 附带成立条件与极性 | `node_id`, `label`, `evidence` | `Coordination omission degradation` |

---

## 二、标准有向关系谓词（`relation`）与极性（`polarity`）

1. **核心关系词表（可控谓词集）**：
   - **评估与性能**：`evaluated_on`（模型→数据集/材料）、`achieves`（模型→指标）、`outperforms` / `underperforms`（模型→基线）、`improves` / `reduces`（方法→指标/误差）
   - **机制与反应**：`catalyzes`（催化剂→反应）、`synthesized_by`（材料→制备法）、`screens`（模型→候选材料）、`exhibits`（样品→性能/现象）、`depends_on`（性能→前提条件）
   - **边界与冲突**：`fails_under`（方法→失效条件）、`contradicts`（论文 A 结论→论文 B 结论）
2. **极性取值（`polarity`）**：
   - `positive`：促进、提升、降低误差（如 `reduces RMSE`、`exhibits 88% Faradaic efficiency`）；
   - `negative`：抑制、失效、性能退化（如 `fails_under high humidity`）；
   - `neutral`：描述性归属、条件筛选或数据集测试（如 `evaluated_on`）。
3. **边级条件（`conditions`）铁律**：每条边必须用 `conditions` 锁定原文实际提及的温度、数据集、样品或预算前提；**严禁把 Paper 1 的条件字段贴到 Paper 2 的边上**。

---

## 三、单篇独立边校验清单（Per-Paper Edge Validation）

在提交图谱前，逐条检查每条边 `e`：
1. **端点存在**：`e.source` 与 `e.target` 均在 `knowledge_graph.nodes` 中声明，无悬空端点；
2. **条件同源**：`e.conditions` 中的所有温度、样本量、基线名称均出现在 `e.evidence` 所指同一 `source_id` 段落中；
3. **数值保真**：边或节点中的定量数值（如 `1.8 meV/atom`、`88%`、`300 K`、`550 K`）必须与引文逐字数值一致，不可四舍五入或换算篡改；
4. **证据闭环**：`e.evidence` 至少包含 1 条 `{source_id, paragraph_id, quote}`，且 `quote` 可在对应段落原文中找到（允许空白与标点差异）。

---

## 四、条件表述中英对照模板（Condition Formatting）

| 条件要素 | 英文标准写法 | 中文标准写法 |
|---|---|---|
| 温度与气氛 | `300 K; amorphous silicon` / `550 K; CO2 reduction` | `300 K；非晶硅体系` / `550 K；CO2 还原条件` |
| 定量指标绑定 | `metric=1.8 meV/atom RMSE on Si-test` | `指标：Si-test 测试集能量 RMSE=1.8 meV/atom` |
| 失效/限制条件 | `when coordination numbers are omitted` | `当省略配位数特征时（性能下降）` |
| 缺失条件留白 | `sample mass unreported in source paragraph` | `样品质量在原文段落中未报告` |

---

## 五、实体拆分边界示例（何时建新节点而非加属性）
1. **跨论文同缩写模型**：Paper 1 的 `GNN`（训练于非晶硅 300 K）与 Paper 2 的 `GNN`（用于 Cu-Zn 合金 550 K）分别建为独立 `ModelInstance` 节点，仅共享上层 `MethodFamily` 节点 `N_GNN_FAMILY`。
2. **同一论文内消融变体**：若 Paper 1 同时比较 `GNN (with coordination)` 与 `GNN (without coordination)`，应建两个独立 `ModelInstance` 节点（或一条标注明确条件的对比边），绝不将两种消融得分写进同一节点而丢失前提差异。
3. **跨论文矛盾结论**：当 Paper A 在条件 C1 下报告 `improves` 而 Paper B 在条件 C2 下报告 `degrades` 时，同时保留两条携带完整 `conditions` 与各自 `polarity` 的边，并用 `contradicts` 关联双方结论节点而非删除其一。
