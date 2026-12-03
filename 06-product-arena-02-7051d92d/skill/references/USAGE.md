# 使用与方法说明（USAGE）

## 1. 适用范围与工具定位
- **适用输入**：支持 `.md` / `.txt` / `.tex` / `.docx`（标准库直接解析 `word/document.xml`）/ `.pdf`（自动探测 `pymupdf` 或 `pdftotext`）/ `.json`（含 `/input/case.json` 内嵌稿件字段），也可直接传入整个 `/input` 目录自动扫描。
- **适用语种与体裁**：英文论文、中文论文、中英双语对照润色；覆盖期刊正文、摘要、基金申请书、审稿回复与学位论文，风格规范见 `POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`。
- **触发边界**：本 Skill 用于语法句法修正、语域提升、中式英语治理与术语统一；若用户仅提出纯粹科学问题问答而未请求改稿，不触发改写。

## 2. 依赖说明
- **零强依赖启动**：全部脚本均基于 Python ≥ 3.8 标准库即可直接运行（`.docx` 与 `.json`/`.md`/`.tex` 解析零三方库依赖）。
- **可选增强后端**：仅当待润色稿件为 `.pdf` 时自动探测容器中预装的 `pymupdf` (`fitz`) 或 `pdftotext`（Poppler）。

## 3. 完整调用步骤与契约要求
1. **建索与风险体检**：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py index /input --out /app/work/manuscript_index.json
   ```
   检查输出的 `chinglish_hits`、`undefined_acronyms` 与 `style_inconsistencies`。
2. **锁定术语并逐句最小编辑**：
   结合 `POLISHING_STYLE_AND_GLOSSARY_GUIDE.md` 生成 `glossary` 与 `edits[]`；先向 `/app/output/result.json` 写入初始 `status="partial"`，**必须完整保留 `/input/case.json` 中 `output_contract` 声明的每个字段**。
3. **审计与导出可编辑成品**：
   ```bash
   python3 /skills/weekly-skill/scripts/polish_auditor.py audit \
     --result /app/output/result.json \
     --index /app/work/manuscript_index.json \
     --case /input/case.json

   python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff \
     --result /app/output/result.json \
     --out-dir /app/output
   ```
4. **自查标准**：确认 `audit` 返回 `"valid": true`、`error_count: 0`、无禁用术语变体、限定词未被删改或夸大，且 `/app/output/polished_manuscript.md` 与 `/app/output/revision_diff.md` 已写入磁盘。

## 4. 已知限制
- 脚本对数字（含 `%` 空白规范化）、引用、`Fig./Table/Eq.`、禁用术语及限定词降级做确定性拦截，但**无法理解实验物理机理**；遇到疑似逻辑冲突或数据缺失时不得主观代改，必须写入 `edits[].risk_flag` 与 `uncertainty` 请作者确认。
