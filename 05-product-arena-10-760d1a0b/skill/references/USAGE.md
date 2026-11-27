# 使用说明（USAGE）

- **依赖**：仅依赖 Python ≥ 3.8 标准库，零外部依赖。
- **两步确定性工作流**：
  1. `kg_engine.py index <input_dir> --out /app/work/corpus_index.json`：按独立 `source_id` 与 JATS `paragraph_id` 为多篇材料建索；
  2. `kg_engine.py query --kg-json ... --queries-json ... --out ... --export-graphml /app/output/knowledge_graph.graphml`：执行实际子图/跨篇对比/关系查询并导出可读 GraphML；
  3. `verify_kg.py --result /app/output/result.json --corpus-index /app/work/corpus_index.json --case /input/case.json`：校验防跨篇污染与溯源闭环。
- **限制**：不对输入未提供像素或未附带补充附件数据的图表数值做盲目推断，未报告内容明确保留于 `uncertainty`。
