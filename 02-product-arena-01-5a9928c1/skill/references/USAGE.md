# 使用与方法说明（USAGE）

## 1. v4.0 工作流定位：原生通读 + 确定性段落核验
- **原生精读为主**：先直接通读 `/input` 原始文献（`.pdf`/`.docx`/`.md`/`.txt`/`.tex`/`.json`），理清全文逻辑链与术语首现定义，再借助切段脚本建立稳定的 `P001..Pnnn` 锚点。
- **提示词与内嵌回退边界**：当 `/input` 存在独立文献文件时，`segment_document.py` 自动跳过 `case.json`、`task.md`、`prompt.md`；仅当目录下无独立文献文件时，才回退提取 `case.json`（`source_text` 等正文键，不含 `prompt`）或 `task.md` 内嵌段落。
- **双交付产物**：写入 `/app/output/result.json`（严格满足 `output_contract`），并同步输出纯净可读译文 `/app/output/translation.md`。

## 2. 命令与参数参考

### 2.1 版面切段与候选术语抽取
```bash
python3 -B /skills/weekly-skill/scripts/segment_document.py /input --out /app/work/segmented_doc.json --max-words-per-chunk 800
```
- **零外部包强依赖**：仅靠 Python ≥ 3.8 标准库即可解析 `.docx`（`word/document.xml`）、`.md`/`.txt`/`.tex`/`.json`；
- **PDF 双栏重排**：自动探测 `pymupdf`（`fitz`）或 `pdftotext -bbox-layout`，按 XY 阅读顺序重排双栏、剥离页眉页脚并修复断行连字符。

### 2.2 非阻塞一致性与事实核验
```bash
python3 -B /skills/weekly-skill/scripts/verify_translation.py \
  --result /app/output/result.json \
  --segmented /app/work/segmented_doc.json \
  --case /input/case.json
```
- **默认模式（非阻塞 `exit 0/1`）**：仅在文件缺失、非法 UTF-8 JSON、`case_id` 不符、缺失 `case.json` 的 `output_contract` 必需字段、或非法 `status` 时返回 `exit 1`；段落漏译、术语一致性、数值/引用/公式/图表/否定词偏差均输出至 `warnings`（`exit 0`）。
- **严格模式（`--strict`）**：将术语、完整性与事实对齐违规提升为 `errors`（`exit 1`），适合本地回归门禁。
- **自定义契约适配**：若 `case.json` 指定了自定义 `output_contract` 键名（如 `custom_deliverable`），按契约输出即可；默认 `verify_translation.py` 友好放行。

## 3. 输出字段与阅读顺序保障说明
1. **`bilingual_paragraphs` 必填键**：每条建议包含 `para_id`、`section`、`page`、`original`、`translation`、`back_refs`、`uncertainty`；确保 `para_id` 与 `segmented_doc.json` 一一对应且无重复。
2. **`segmented_doc.json` 分批切块（`chunks`）**：默认 `--max-words-per-chunk 800`，将长文献拆成连续不重叠的 `C01..Cnn` 批次，避免单次请求上下文超限；翻译中每完成 1–2 个批次即落盘更新 `/app/output/result.json`。
3. **`verification_report` 自查字段**：写入 `terminology_consistency_rate` 与 `fact_alignment_issues`，必须与 `verify_translation.py` 实跑返回的 `metrics` 一致，禁止手动伪造 `1.0`。
