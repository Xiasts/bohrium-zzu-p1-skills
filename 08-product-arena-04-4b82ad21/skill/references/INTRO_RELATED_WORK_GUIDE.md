# 引言与相关工作高分写作、完整性网格与绑定模板（INTRO_RELATED_WORK_GUIDE）

> 说明：本指南沉淀分组比较矩阵、研究空白因果句式、`completeness_grid`、`evidence_table` 与 `citation_check` 绑定格式，正文交付须保持纯净学术文本（不含元增益对比块）。

---

## 一、完整性网格（Completeness Grid）自检表

| 网格栏目 | 核心要求 | 缺失材料兜底规则 |
|---|---|---|
| 1. `background_framing` | 2 句内直击研究对象与物理/计算约束，零套话 | 保持问题边界真实，不编造背景数据 |
| 2. `grouped_related_work` | ≥2 条方法路线 + 2–3 个统一维度横比 + `shared_limitations` | 缺局限描述时仅写已知机制差异并标 `uncertainty` |
| 3. `research_gaps` | 每条空白绑定 `derived_from_refs` 真实文献出处 | 缺文献时用 `[NEED_AUTHOR_CITATION]` 占位 |
| 4. `contributions` + `evidence_table` | **`contributions` 永不为空**；逐条映射 `evidence_ids` | 无实证指标时填 `[AUTHOR CHECK]` 并设 `status="partial"` |

---

## 二、相关工作分组比较矩阵模板

| 对比维度 | 路线 A：传统几何/规则方法 | 路线 B：端到端视觉语言大模型 |
|---|---|---|
| **代表文献 (`ref_ids`)** | `[R1, R3]` | `[R2, R4]` |
| **核心假设** | 版面矩形对齐、空白缝隙可分 | 大规模监督数据覆盖目标版式 |
| **算力/硬件需求** | 纯 CPU 毫秒级，无显存依赖 | 需 GPU，长文档吞吐成本高 |
| **共同局限 (`shared_limitations`)** | 跨栏图注易串栏且难以泛化 | 计算成本超限且缺少区块锚点 |

---

## 三、`evidence_table` 与 `citation_check` 绑定模板

```json
"evidence_table": [
  {
    "contribution_id": "C1",
    "claim": "Spanning-aware XY-cut improves reading order to 1.00 accuracy in 0.26s CPU.",
    "evidence_ids": ["E1"],
    "source_file": "materials.json",
    "status": "verified"
  },
  {
    "contribution_id": "C2",
    "claim": "Confidence-weighted header filter [AUTHOR CHECK: confirm ablation F1 on noisy scans].",
    "evidence_ids": ["[AUTHOR CHECK]"],
    "source_file": "author_confirmation_needed",
    "status": "[AUTHOR CHECK]"
  }
],
"citation_check": {
  "cited_refs": ["R1", "R2"],
  "all_valid": true,
  "math_intervals_preserved": ["[0, 1]", "[Table 1]"]
}
```
