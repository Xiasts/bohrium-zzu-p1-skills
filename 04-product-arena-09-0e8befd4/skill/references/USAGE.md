# 使用与方法说明（USAGE）

- **聚焦方向**：`coverage-first` 原子断言拆解（定量结论、方法学发现、局限与负面结果），分离 `assertion` / `provenance` / `pubinfo` 图谱，空格容错证据对账与 4-graph RDF TriG 导出。
- **输入支持**：`.xml`/`.nxml`/`.jats`、`.pdf`、`.docx`、`.md`、`.txt`、`.tex`、`.json` 及 `/input` 目录（黑名单+内容指纹排除 `case.json`/`task.md` 提示词模板；仅无独立论文文件时允许显式内嵌正文回退）。
- **命令**：
  ```bash
  python3 /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
  python3 /skills/weekly-skill/scripts/verify_nanopubs.py --result /app/output/result.json --source-index /app/work/assertion_candidates.json --case /input/case.json --export-trig /app/output/nanopublications.trig
  ```
- **门禁与对账**：默认仅在缺失/非法 JSON、`case_id` 不匹配、缺失 `output_contract` 字段或非法 `status` 时退出 `1`；启发式诊断与 JATS/PDF 空格容错对账写入 `warnings`（`--strict` 升格阻断）。
