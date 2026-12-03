# 文献知识图谱 10 类高发失效模式与阻断清单（FAILURE_MODES_10）

> 用途：在建索、构图、查询与最终门禁前逐条排查，杜绝元数据串库、伪造页码、过度合并与幻觉外推。

---

## 1. Paper 1 根元数据泄漏到次文献（Paper-1 Metadata Leakage）
- **表现**：将 `/input/case.json` 中的 Paper 1 `doi`、`title` 或 `authors` 复制进 `source_id="secondary"` 的证据条目。
- **修复**：每篇来源仅允许挂载 `corpus-manifest.json` 中属于自己的元数据；`verify_kg.py` 会对此类串库直接硬报错 `exit 1`。

## 2. 编造 PDF 第 1 页位置（Fabricated Page-1 Citation）
- **表现**：输入为 JATS XML 或 JSON 段落，证据却写 `"pdf_page": 1`、`"page": 1` 或 `"location_note": "page 1"`。
- **修复**：只填写语料真实提供的 `paragraph_id`（如 `jats-p2-sec2-1`）与逐字 `quote`；`verify_kg.py` 会直接拦截伪造第 1 页。

## 3. `material.json` 缺 `source_id` 时盲目硬塞 `"primary"`
- **表现**：混合文件中次文献条目未写 `source_id`，但带有 `role: "secondary"` 或 `paragraph_id: "jats-p2-..."`，脚本或人工却全归入 `primary`。
- **修复**：原生阅读结合 `kg_engine.py` 的 `_infer_source_id`，诚实识别 `secondary` 标记。

## 4. 过度合并同名异体实体（Over-Aggressive Entity Merging）
- **表现**：把 Paper 1（300 K, Si）的 `GNN` 与 Paper 2（550 K, Cu-Zn-01）的 `GNN` 合并为同一个实例节点并互相连边。
- **修复**：仅共享抽象 `MethodFamily` 节点；具体 `ModelInstance` 与 `Material` 必须拆建独立节点并写入 `non_merge_conflicts`。

## 5. 无关实验条件跨篇污染（Cross-Paper Condition Contamination）
- **表现**：将 Paper 1 的温度 `300 K` 或测试集写进 Paper 2 边的 `conditions` 字段。
- **修复**：每条边的 `conditions` 必须 100% 源自同一 `source_id` 段落原文，单篇独立校验。

## 6. 篡改或伪造边界查询结果（Falsifying `not_established_in_graph`）
- **表现**：明知 Paper 1 模型未在 Paper 2 材料上测试，却手写 `executed_queries` 将状态改写成 `found` 或凭常识补边。
- **修复**：所有查询必须由 `kg_engine.py query` 真实跑出；边界检验必须诚实保留 `not_established_in_graph`。

## 7. `executed_queries` 数量不足或结构单一
- **表现**：仅提交 1–2 个查询，或全部为简单节点存在性查找，缺乏跨篇对比与否定边界测试。
- **修复**：至少运行 3 类查询：`cross_paper_contrast`、`entity_neighborhood`/`condition_filter` 及 `entity_pair_check`（否定边界）。

## 8. 断端边或缺失证据的孤立宣称（Dangling Edges / Unbacked Claims）
- **表现**：边的 `source` 或 `target` 不在 `nodes` 中，或节点/边 `evidence` 为空列表。
- **修复**：全节点与全边均须绑定至少 1 条 `{source_id, paragraph_id, quote}`，且 `quote` 通过空白/标点容错逐字核验。

## 9. 同篇多格式副本伪装成双篇语料（Duplicate-Source Illusion）
- **表现**：`/input` 只有 Paper 1 的 `.json` 与 `.md` 两份副本，却伪造跨篇对比结论。
- **修复**：核对 `corpus_index.json` 的 `source_paragraph_counts` 与实际 `doi`/内容，如实标 `status="partial"` 并说明单篇局限。

## 10. 缺少 GraphML 导出或夹带元增益评注
- **表现**：只输出 `result.json` 漏掉 `knowledge_graph.graphml`，或在摘要字段夹带“Before vs After Skill Gain”。
- **修复**：运行 `kg_engine.py query --export-graphml` 同步生成 GraphML，并保持全部文本字段纯净无元对比块。

---

## 快速自检矩阵（提交前 60 秒复核）

| 检查项 | 期望结果 | 失败时处理 |
|---|---|---|
| 次文献 `doi`/`title`/`authors` | 0 条来自 Paper 1 | 立即删去错贴的根元数据，仅留次文献自身信息 |
| JATS 证据页码字段 | 0 处 `pdf_page: 1` | 删除伪页码，保留真实 `paragraph_id` |
| `material.json` 归属 | 按 `role`/`section`/`jats-p2` 分清 | 补全真实 `source_id` 后重新建索 |
| `non_merge_conflicts` | 双篇同名异体有清晰冲突条目 | 拆建独立 `ModelInstance`/`Material` 节点 |
| `executed_queries` | ≥3 条且含 `not_established_in_graph` | 补跑 `kg_engine.py query` 并原样写入 |
