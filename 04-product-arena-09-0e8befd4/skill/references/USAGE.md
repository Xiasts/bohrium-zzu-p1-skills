# 使用与方法说明（USAGE）

## 1. 适用范围与输出架构
- **聚焦方向**：先原生通读 `/input` 真实论文，再以覆盖优先策略将科研论文拆分为原子级 Nanopublication（覆盖定量结论、方法学发现、局限与负面结果），输出严格分离 `assertion` / `provenance` / `pubinfo` 三段结构的 JSON 与 4-graph RDF TriG（`Head` / `Assertion` / `Provenance` / `Pubinfo`）。
- **输入支持**：`.xml`/`.nxml`/`.jats`（JATS XML）、`.pdf`（优先 `pymupdf` 剥离侧边垂直栏，自动回退 `pdftotext`）、`.docx`、`.md`、`.txt`、`.tex`、`.json`，以及直接传 `/input` 目录（自动通过文件名黑名单与内容指纹排除 `case.json`/`task.md` 提示词模板；仅无独立论文文件时允许显式内嵌正文回退）。

## 2. 命令与参数参考
1. **抽取段落溯源索引与高精度候选句**：
   ```bash
   python3 -B /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
   ```
2. **契约校验、空格容错证据对账与 TriG 导出**：
   ```bash
   python3 -B /skills/weekly-skill/scripts/verify_nanopubs.py \
     --result /app/output/result.json \
     --source-index /app/work/assertion_candidates.json \
     --case /input/case.json \
     --export-trig /app/output/nanopublications.trig
   ```
   - **非阻断门禁**：默认模式下仅在缺失/非法 JSON、`case_id` 不匹配/缺失、缺失 `output_contract` 显式必填字段或非法 `status` 时返回退出码 `1`；启发式质量检查与 JATS/PDF 空格容错对账写入 `warnings` 与 `reconciliation_summary`（追加 `--strict` 可将全部启发式检查升格为阻断错误）。
