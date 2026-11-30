# 使用与方法说明（USAGE）

## 1. 适用范围与能力边界
- **适用任务**：科研论文引言（Introduction）、相关工作（Related Work）、研究空白（Research Gaps）及贡献声明（Contributions）的构建、改写与核验；支持英语、中文及双语学术写作。
- **输入兼容性**：`intro_auditor.py index` 自动识别单文件或 `/input` 目录下的 `.json`、`.bib`、`.md`、`.txt`、`.tex`、`.docx`、`.pdf`，并在缺少独立文献文件时自动回退抽取 `case.json` 与 `task.md` 中嵌入的文献条目和实证信息。
- **输出兼容性**：优先满足 `/input/case.json` 指定 `output_contract` 的任意字段命名（自定义契约不会因未使用默认字段名而报错 `exit 1`），并建议同步写出可读稿件 `/app/output/intro_related_work.md`。

## 2. 命令与参数参考

### 2.1 建索文献与本文实证
```bash
python3 /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json
```
输出 `/app/work/material_index.json`，汇总 `literature_ids`、`own_evidence_ids`、已扫描文件列表及各文献的路线线索与已知局限。

### 2.2 审计草稿真伪与结构完整性
```bash
python3 /skills/weekly-skill/scripts/intro_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/material_index.json \
  --case /input/case.json
```
- **常规模式（默认）**：硬报错（`exit 1`）仅拦截 JSON 损坏、`case_id` 不一致、缺少 `case.json` 要求的 `output_contract` 字段、无效 `status`，或在默认契约下出现明显编造引用 / 缺失实证映射；当 `case.json` 使用自定义字段契约时，默认结构校验降级为 `warnings`。
- **严格模式（`--strict`）**：强制对标准五字段与全部引用/实证绑定做阻断检查，适合本地高标准压测。

## 3. 限制与维护说明
- 对仅给出 PDF 的输入，优先使用 `pymupdf` 提取文字，缺失时回退 `pdftotext`；纯图片无文字层文献需先标 `uncertainty`。
- 数学区间（如 `[0, 1]`）和图表编号（如 `[Table 1]`、`[Fig. 2]`）已在正则层排除，不会被误判为编造引用。
