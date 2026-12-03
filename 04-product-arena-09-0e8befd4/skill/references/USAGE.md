# 使用与方法说明（USAGE）

## 1. 适用范围与输出架构
- **聚焦方向**：把科研论文/段落切分为可机读、单主张、强条件绑定的原子 Nanopublication，附带逐字最短原文证据与 4-graph RDF TriG（`Head` / `Assertion` / `Provenance` / `Pubinfo`）可导出格式。
- **输入支持**：`.pdf`（优先 `pymupdf` 剥离侧边垂直水印，自动回退 `pdftotext`）、`.docx`、`.md`、`.txt`、`.tex`、`.json`，以及直接传 `/input` 目录（缺独立论文文件时自动读取 `case.json`/`task.md`）。

## 2. 命令与参数参考
1. **抽取候选句与段落溯源索引**：
   ```bash
   python3 /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
   ```
2. **校验原子性与 TriG 导出**：
   ```bash
   python3 /skills/weekly-skill/scripts/verify_nanopubs.py \
     --result /app/output/result.json \
     --source-index /app/work/assertion_candidates.json \
     --case /input/case.json \
     --export-trig /app/output/nanopublications.trig
   ```
   支持标准 `output_contract` 严格检查，并在自定义 `output_contract` 下对可选默认结构字段降级为友好 warnings（追加 `--strict` 可强制严格检查）。
