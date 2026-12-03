# 本地模拟案例对照自测报告（阅读05｜跨篇文献知识图谱构建 v4.0）

> **说明**：本报告基于自建双篇模拟语料 `kg_sim_01`（`primary-material.json` + `secondary-material.json` + `corpus-manifest.json` + `secondary-publisher.xml`）的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **v4.0 范式升级**：`SKILL.md`（110 行）确立 Native-First 原生通读 `/input` 优先原则与 9 份参考指南（覆盖本体词表、跨篇隔离、查询模式、10 类失效模式及完整合成教学示例）。
- **`material.json` 归属与容错核验**：`kg_engine.py` 对缺少 `source_id` 但含 `role: "secondary"` / `section: "Secondary ..."` / `jats-p2-*` 线索的 `material.json` 诚实识别为 `{"primary": 1, "secondary": 1}`；`verify_kg.py` 空白/标点容错匹配（`Cu–Zn-01 ... 88 %` 等价 `Cu-Zn-01 ... 88%`）通过。
- **基线模拟**：默认模式保留严格门禁拦截 **3 errors + 3 warnings**（缺失 `non_merge_conflicts`、编造 PDF 第 1 页 `pdf_page: 1`、Paper 1 根 DOI 泄漏至 `secondary`）；`--strict` 拦截 **6 errors**；自定义 `output_contract` 非阻塞放行（exit 0）。
- **With Skill & 查询核验**：构建 `primary`（2 段落）+ `secondary`（2 段落）独立溯源图谱，实跑 3 条查询（`cross_paper_contrast`、`entity_neighborhood`、`entity_pair_check` 返回 `not_established_in_graph`）并导出 `knowledge_graph.graphml`（1,436 字节），`verify_kg.py --strict` **PASS（0 errors, 0 warnings）**。
- **打包核验**：`skill/` 共 13 个纯 UTF-8 文本文件（含 `GITHUB_URL.txt`），约 81 KB，0 `__pycache__`、0 软链接、0 `${SKILL_DIR}`。
