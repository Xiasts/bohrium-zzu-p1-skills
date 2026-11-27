# 使用与方法说明（USAGE）

## 1. 适用场景与核心能力
- **聚焦方向**：科学命题原子化拆解（单条 Nanopublication 只含唯一可判真假命题）、受控关系词表约束、最小充分证据匹配、来源文献元数据完整绑定，以及标准 TriG RDF 命名图导出。
- **受控关系词表（14 词）**：`increases`, `decreases`, `improves`, `outperforms`, `causes`, `correlates_with`, `inhibits`, `requires`, `fails_under`, `reports_value`, `supports`, `contradicts`, `uses`, `measured_on`。
- **支持输入**：`.pdf`、`.docx`、`.md`、`.txt`、`.json` 或 `/input` 目录。

## 2. 调用步骤与自查门禁
1. **分句与候选命题线索抽取**：
   ```bash
   python3 /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
   ```
   自动标注推荐受控关系、`detected_conditions`（条件/限定子句线索）及 `evidence_type_hint`（区分直接实验测定与转引/推测）。
2. **原子拆解与早落盘**：写入 `/app/output/result.json`（保留 `output_contract` 全字段与 `assertion` / `provenance` / `pubinfo`），避免把多个并发命题捆绑为长复合句。
3. **质量核验与 TriG 序列化导出**：
   ```bash
   python3 /skills/weekly-skill/scripts/verify_nanopubs.py \
     --result /app/output/result.json \
     --source-index /app/work/assertion_candidates.json \
     --case /input/case.json \
     --export-trig /app/output/nanopublications.trig
   ```
   门禁校验全部 `errors` 归零，且 `/app/output/nanopublications.trig` 合法可读后完成。

## 3. 已知限制与诚实原则
- 对于仅在图表像素中给出数值而正文未提及的结论，若容器无可读 OCR 或原文未陈述具体数字，应降级标为不确定并在 `uncertainty` 明示。
