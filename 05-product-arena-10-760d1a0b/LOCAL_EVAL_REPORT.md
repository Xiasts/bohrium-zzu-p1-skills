# 本地模拟案例对照自测报告（阅读15｜文献知识图谱构建）

> **说明**：本报告基于自建模拟双篇论文语料 `kg-sim-01`（`corpus-manifest.json` + `primary-material.json` + `secondary-material.json`）的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **模拟基线**：`verify_kg.py` 检出 **6 errors, 0 warnings**（缺失 `non_merge_conflicts` 字段与非空冲突记录、Paper 1 根 DOI 污染 Paper 2、图谱证据只覆盖 `secondary` 单篇、在 JATS `paragraph_id` 上伪造 PDF 第 1 页、仅执行 1 个查询不足 3 个）。
- **With Skill**：保留两篇各自独立 `source_id` 与 JATS `paragraph_id` 证据链（7 条核验全部通过）；概念层合并 `N_GNN_CONCEPT` 同时明确将两篇物理样本/模型实例隔离记入 `non_merge_conflicts`；实际执行 3 个查询（含 1 个返回 `not_established_in_graph` 的边界负查询）并导出 `knowledge_graph.graphml`（1,436 字节）；`verify_kg.py` **PASS（0 errors, 0 warnings）**。
- **扩展与打包核验**：新增 JATS XML（`secondary-publisher.xml`）提取回归测试通过；`skill/` 共 6 个纯 UTF-8 文本文件（33,072 字节），0 `__pycache__`、0 软链接。
