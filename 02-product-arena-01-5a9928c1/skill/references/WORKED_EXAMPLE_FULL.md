# 完整端到端科研翻译合成教学示例（WORKED_EXAMPLE_FULL）

> **声明**：以下全部输入文献、切段输出、术语表、纯净双语译文与校验结果均为 **【合成教学示例 / SYNTHETIC EXAMPLE】**，仅用于演示 Native-First 翻译闭环，非平台正式测试案例。

---

## 一、模拟输入文献 `/input/paper.md`（【合成教学示例】）

```markdown
# Title: Graph Neural Networks for Catalyst Discovery

Abstract: We propose a Graph Neural Network (GNN) framework for predicting adsorption energies. The GNN reduces Root Mean Square Error (RMSE) to 0.14 eV, representing a 28.4% improvement over baseline [1].

## 1. Introduction

Traditional DFT pipelines do not scale to 10000 candidate alloys without surrogate screening [2]. As illustrated in Fig. 1 and derived in Eq. (1), our GNN requires only atomic coordinates at lr=1e-4 and does not rely on hand-crafted descriptors.

## 2. Results

Table 1 shows that RMSE stays below 0.15 eV across all 3 test splits [1]. However, accuracy decreases when coordination numbers are omitted.
```

---

## 二、锁定全局术语表 `glossary`（【合成教学示例】）

```json
[
  {"term_en": "Graph Neural Network", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"},
  {"term_en": "GNN", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"},
  {"term_en": "Root Mean Square Error", "term_zh": "均方根误差", "aliases": ["RMSE"], "first_seen": "P002", "source": "auto_extracted"},
  {"term_en": "RMSE", "term_zh": "均方根误差", "aliases": ["RMSE"], "first_seen": "P002", "source": "auto_extracted"}
]
```

---

## 三、纯净可读译文 `/app/output/translation.md`（【合成教学示例】）

> 注：纯净译文不含任何“翻译前后对比”或“Skill Gain”元说明。

```markdown
# 标题：用于催化剂发现的图神经网络

摘要：我们提出了一种用于预测吸附能的图神经网络（Graph Neural Network, GNN）框架。该图神经网络将均方根误差（Root Mean Square Error, RMSE）降低至 0.14 eV，相较基线提升 28.4% [1]。

## 1. 引言

在缺乏代理筛选的条件下，传统 DFT 流程无法扩展至 10000 种候选合金 [2]。如图 1 所示并由式 (1) 推导可得，我们的图神经网络在学习率为 1e-4 时仅需原子坐标，并不依赖人工设计的描述符。

## 2. 结果

表 1 显示在全部 3 个测试划分上，均方根误差均保持在 0.15 eV 以下 [1]。然而，当省略配位数特征时准确率会下降。
```

---

## 四、配套结构化交付 `/app/output/result.json`（【合成教学示例】）

```json
{
  "case_id": "trans-synthetic-full-01",
  "status": "success",
  "glossary": [
    {"term_en": "Graph Neural Network", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"},
    {"term_en": "GNN", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"},
    {"term_en": "Root Mean Square Error", "term_zh": "均方根误差", "aliases": ["RMSE"], "first_seen": "P002", "source": "auto_extracted"},
    {"term_en": "RMSE", "term_zh": "均方根误差", "aliases": ["RMSE"], "first_seen": "P002", "source": "auto_extracted"}
  ],
  "bilingual_paragraphs": [
    {"para_id": "P001", "section": "Title", "original": "# Title: Graph Neural Networks for Catalyst Discovery", "translation": "# 标题：用于催化剂发现的图神经网络", "back_refs": ["P001"], "uncertainty": "低"},
    {"para_id": "P002", "section": "Abstract", "original": "Abstract: We propose a Graph Neural Network (GNN) framework for predicting adsorption energies. The GNN reduces Root Mean Square Error (RMSE) to 0.14 eV, representing a 28.4% improvement over baseline [1].", "translation": "摘要：我们提出了一种用于预测吸附能的图神经网络（Graph Neural Network, GNN）框架。该图神经网络将均方根误差（Root Mean Square Error, RMSE）降低至 0.14 eV，相较基线提升 28.4% [1]。", "back_refs": ["[1]", "0.14 eV", "28.4%"], "uncertainty": "低"},
    {"para_id": "P003", "section": "1. Introduction", "original": "## 1. Introduction", "translation": "## 1. 引言", "back_refs": ["P003"], "uncertainty": "低"},
    {"para_id": "P004", "section": "1. Introduction", "original": "Traditional DFT pipelines do not scale to 10000 candidate alloys without surrogate screening [2]. As illustrated in Fig. 1 and derived in Eq. (1), our GNN requires only atomic coordinates at lr=1e-4 and does not rely on hand-crafted descriptors.", "translation": "在缺乏代理筛选的条件下，传统 DFT 流程无法扩展至 10000 种候选合金 [2]。如图 1 所示并由式 (1) 推导可得，我们的图神经网络在学习率为 1e-4 时仅需原子坐标，并不依赖人工设计的描述符。", "back_refs": ["[2]", "10000", "Fig. 1 -> 图 1", "Eq. (1) -> 式 (1)", "1e-4"], "uncertainty": "低"},
    {"para_id": "P005", "section": "2. Results", "original": "## 2. Results", "translation": "## 2. 结果", "back_refs": ["P005"], "uncertainty": "低"},
    {"para_id": "P006", "section": "2. Results", "original": "Table 1 shows that RMSE stays below 0.15 eV across all 3 test splits [1]. However, accuracy decreases when coordination numbers are omitted.", "translation": "表 1 显示在全部 3 个测试划分上，均方根误差均保持在 0.15 eV 以下 [1]。然而，当省略配位数特征时准确率会下降。", "back_refs": ["Table 1 -> 表 1", "0.15 eV", "3", "[1]"], "uncertainty": "低"}
  ],
  "verification_report": {
    "terminology_consistency_rate": 1.0,
    "fact_alignment_issues": []
  },
  "uncertainty": [],
  "change_log": [
    "Read input/paper.md natively and segmented into 6 paragraphs via segment_document.py.",
    "Locked glossary terms (GNN -> 图神经网络, RMSE -> 均方根误差) across all sections.",
    "Verified via verify_translation.py (0 errors, 0 warnings)."
  ]
}
```

---

## 五、残缺扫描页 / 部分降级（`status="partial"`）示范（【合成教学示例】）

当第 3 页为纯图像扫描页（`segment_document.py` 返回 `anomalies: [{"type": "low_text_or_scanned_page", "page": 3}]`）时：
- **正常可读页**：完整按 `P001..Pnnn` 翻译；
- **不可读扫描页与缺失公式**：绝不猜测补译，按如下格式诚实交付：
```json
{
  "para_id": "P007",
  "section": "3. Derivation",
  "page": 3,
  "original": "[SCANNED_IMAGE_ONLY_PAGE_3]",
  "translation": "[UNREADABLE_SCANNED_PAGE: 第 3 页为无文字层扫描图像，需人工 OCR 或核对原图公式]",
  "back_refs": [],
  "uncertainty": "高（无文字层）"
}
```
并在顶层设置 `"status": "partial"` 与 `"uncertainty": [{"item": "Page 3 scanned equations", "reason": "No extractable text layer in source PDF."}]`。

---

## 六、中译英（`zh-CN -> en-US`）反向示范（【合成教学示例】）

- **原文（`P001`）**：*“在未引入额外正则项的情况下，该模型在 550 K 下取得了 88% 的法拉第效率，优于基线方法 [3]（见表 2）。”*
- **优质英译（`en-US`）**：*"Without introducing additional regularization terms, the model achieved a Faradaic efficiency (FE) of 88% at 550 K, outperforming the baseline [3] (see Table 2)."*
- **核验要点**：保留否定词 `Without`、温度 `550 K`、百分比 `88%`、引用 `[3]`、表号 `Table 2`，且过去时态准确自然。

---

## 七、`segment_document.py` 分段与候选词输出示范（【合成教学示例】）

```json
{
  "status": "ok",
  "source_file": "/input/paper.md",
  "backend": "plain_text",
  "total_paragraphs": 6,
  "chunks": [{"chunk_id": "C01", "para_ids": ["P001", "P002", "P003", "P004", "P005", "P006"], "word_count": 106}],
  "candidate_terms": [
    {"term": "Graph Neural Network", "abbreviation": "GNN", "first_seen": "P002", "occurrences": 3, "kind": "defined_abbreviation"},
    {"term": "Root Mean Square Error", "abbreviation": "RMSE", "first_seen": "P002", "occurrences": 2, "kind": "defined_abbreviation"}
  ]
}
```

---

## 八、`verify_translation.py` 实跑校验输出示范（【合成教学示例】）

```json
{
  "valid": true,
  "error_count": 0,
  "warning_count": 0,
  "errors": [],
  "warnings": [],
  "metrics": {
    "paragraphs_translated": 6,
    "missing_paragraphs": [],
    "terminology_checks": 6,
    "terminology_consistent": 6,
    "terminology_consistency_rate": 1.0,
    "term_issues": [],
    "fact_alignment_issues": []
  }
}
```

## 九、自定义 `output_contract` 最小 JSON 输出示范（【合成教学示例】）

当 `/input/case.json` 指定自定义结构 `{"required": ["case_id", "status", "translated_report"]}` 时，直接输出：
```json
{
  "case_id": "trans-custom-demo-01",
  "status": "success",
  "translated_report": {
    "title_zh": "用于催化剂发现的图神经网络",
    "summary_zh": "该图神经网络（Graph Neural Network, GNN）框架将均方根误差（RMSE）降低至 0.14 eV，较基线提升 28.4% [1]。",
    "locked_terms": {"GNN": "图神经网络", "RMSE": "均方根误差"}
  }
}
```
