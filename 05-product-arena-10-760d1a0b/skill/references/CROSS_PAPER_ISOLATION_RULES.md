# 跨篇隔离、反元数据泄漏与合并冲突裁决（CROSS_PAPER_ISOLATION_RULES）

> 目标：彻底阻断多篇文献图谱构建中的三大零分/重扣分事故——Paper 1 元数据串库、编造 PDF 第 1 页页码、以及把同名异质对象强行并成一条伪边。

---

## 一、元数据与来源隔离三铁律

1. **根 `case.json` 元数据仅归属主文献**：
   - 评测容器常将 Paper 1 的 `doi`、`title`、`authors` 放在根 `/input/case.json` 中，而将 Paper 2 放在 `secondary-material.json` 或 `secondary-publisher.xml`；
   - **绝对禁止**将根 `case.json` 的 `doi`/`title`/`authors` 写入 `source_id="secondary"`（或任何非主文献）的 `evidence` 对象中！`verify_kg.py` 会直接硬报错拦截。
2. **`material.json` 无 `source_id` 时的诚实归属判定**：
   - 当混合文件 `material.json` 中某些条目未显式提供 `source_id` 时，必须检查 `role`、`paper`、`section`、`title` 或 `paragraph_id` 前缀（如 `jats-p2-*`、`Secondary`、`Paper 2`）；
   - 绝不可一刀切全标 `"primary"`，从而掩盖次文献或导致跨篇数量失真。
3. **JATS `paragraph_id` 完整性（严禁编造 `pdf_page: 1`）**：
   - 若输入为 JATS XML（`<p id="jats-p2-sec2-1">`）或 JSON 段落，在 `evidence` 中填写精确 `paragraph_id` 与逐字 `quote`；
   - 禁止输出 `"pdf_page": 1`、`"page": 1` 或 `"location_note": "page 1"` 等无中生有的页码猜测。

---

## 二、实体对齐决策树：`merge_decisions` vs `non_merge_conflicts`

| 对比维度 | 可合并（写入 `merge_decisions`） | 必须分离（写入 `non_merge_conflicts`） |
|---|---|---|
| **术语性质** | 抽象算法家族/通用概念（如 `GNN` 与 `Graph Neural Network`） | 具体训练实例、物理样品、特定实验组 |
| **实验条件** | 不绑定特定数值，仅作上层方法节点聚合两边 | 温度（`300 K` vs `550 K`）、底物（`Si` vs `Cu-Zn-01`）或指标口径不同 |
| **图谱结构** | 共享 1 个 `MethodFamily` 节点，节点 `evidence` 分别列明 `primary` 与 `secondary` 段落 | 保留 2 个独立 `ModelInstance` / `Material` 节点，禁止跨篇连成同源实验边 |
| **缺失冲突记录** | 若未发生任何合并，保留空列表 `[]` 并说明原因 | 多篇存在同名异体对象时，`non_merge_conflicts` **必须非空**，写明 `entities` 与分离理由 |

---

## 三、好坏对齐示范（Good vs Bad Cross-Paper Provenance）

- **Bad（串库泄漏 + 编造页码 + 强制合并）**：
  ```json
  {
    "node_id": "N_GNN_MERGED",
    "evidence": [{"source_id": "secondary", "paragraph_id": "jats-p2-sec2-1", "doi": "10.1000/paper1.demo", "pdf_page": 1, "quote": "Graph Neural Network surrogate"}]
  }
  ```
  *问题*：把 Paper 1 DOI 贴到 `secondary`；在 JATS 段落上编造 `pdf_page: 1`；且缺少 `non_merge_conflicts`。
- **Good（来源纯净 + 概念共享 + 实例分离）**：
  - `N_GNN_FAMILY`（`MethodFamily`）：分别挂载 `primary`（`jats-p1-sec2-1`）与 `secondary`（`jats-p2-sec2-1`）纯净 `evidence`（不含跨篇 DOI/页码）；
  - `N_P1_GNN`（`ModelInstance`, `300 K Si`）与 `N_P2_CUZN`（`Material`, `550 K Cu-Zn-01`）保持独立，并在 `non_merge_conflicts` 说明两者训练目标、材料与温度均不同。

---

## 四、单篇特定问题与条件零污染规则

- 当被问及“Paper 1 的 GNN 在什么条件下测试”或“Paper 2 的催化剂表现如何”时：
  - **严格只引用对应 `source_id` 的边与条件**；
  - 绝不将 Paper 1 的 `300 K / Si-test` 漏进 Paper 2 的条件描述，也不把 Paper 2 的 `550 K / 88% Faradaic efficiency` 挂在 Paper 1 的 `ModelInstance` 节点下。
- 若多篇输入中第二篇为空、不可读或仅含单篇多格式副本（如 `paper1.json` + `paper1.md`）：
  - 诚实置 `status="partial"`，在 `uncertainty` 明示“仅存在单篇可核实语料，缺少第二篇独立来源”。

---

## 五、JATS XML 解析与 `corpus-manifest.json` 映射对照表

| 输入形态 | 段落 ID 来源 | 元数据归属规则 | 严禁操作 |
|---|---|---|---|
| `primary-material.json` + `secondary-material.json` | JSON `paragraph_id` / `para_id` / `p_001` | 各自对应 `corpus-manifest.json` 条目 | 把根 `case.json` DOI 贴到 `secondary` |
| `secondary-publisher.xml` (JATS) | 原生 `<p id="...">` 属性 | `source_id="secondary"` + manifest 元数据 | 编造 `"pdf_page": 1` 或 `"page": 1` |
| `material.json` 无 `source_id` | 段落自身 `id` 或 `p_001` | 结合 `role`、`section`、`jats-p2` 线索诚实判定 | 一刀切强制全部标 `"primary"` |
| 单篇 `.docx` + `.md` | `stem_p001` | 按文件所属来源独立索引 | 用同篇双文件伪装“双篇对比” |
