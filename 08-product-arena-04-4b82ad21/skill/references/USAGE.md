# 使用与方法说明（USAGE）

## 1. 适用范围与核心特性
- **适用任务**：科研论文引言（Introduction）、相关工作（Related Work）、研究空白（Research Gaps）及实证绑定贡献（Contributions）的构建、改写与核验；支持英语、中文及双语学术体裁。
- **提示词隔离**：`intro_auditor.py index` 通过文件名黑名单（`case.json`、`task.md`、`prompt.md` 等）与内容指纹双重屏蔽，确保**从提示词与契约中抽取 0 条文献或实证**；`case.json` 仅在 `audit` 时用于校验 `case_id` 与 `output_contract`。
- **数学区间与图表安全**：正文中的 `[0, 1]`、`[-1, 1]`、`[0.1, 0.9]` 等数值区间及 `[Table 1]`、`[Fig. 2]`、`[Eq. 3]`、`[AUTHOR CHECK]`、`[NEED_AUTHOR_CITATION]` 均不会被误判为编造文献引用。

## 2. 命令与参数参考

### 2.1 建索真实文献与本文实证
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json
```
扫描 `/input` 下 `.json`、`.bib`、`.md`、`.txt`、`.tex`、`.docx`、`.pdf` 真实材料，输出 `files_scanned`、`files_excluded`、`literature_ids` 与 `own_evidence_ids`。

### 2.2 非阻塞审计与严格门禁
```bash
python3 -B /skills/weekly-skill/scripts/intro_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/material_index.json \
  --case /input/case.json
```
- **默认模式（非阻塞）**：仅在缺失结果文件、非法 JSON、`case_id` 不匹配、缺少 `case.json` 指定的 `output_contract` 必需字段或非法 `status` 时返回 `exit 1`；完整性网格（空 `contributions`、缺失 `evidence_table`、`citation_check` 不一致、未知引用、套话或元对比块）输出为 `warnings`（`exit 0`）。
- **严格模式（`--strict`）**：将完整性网格与引用/实证绑定违规提升为 `errors`（`exit 1`），用于本地高质量压测。
