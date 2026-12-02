# 使用与方法说明（USAGE）

## 1. 适用范围与输入隔离
- **支持格式**：`.md` / `.txt` / `.tex` / `.docx`（标准库解析 `word/document.xml`）/ `.pdf`（自动探测 `pymupdf` 或 `pdftotext`）/ `.json`（仅抽取 `manuscript`/`draft`/`source_text`/`text`/`body` 等原稿字段，忽略 `prompt`）。
- **提示模板黑名单与指纹过滤**：扫描目录时自动排除 `case.json`、`task.md`、`resources.yaml`、`prompt.md` 及含 `output_contract`/`/app/output/` 指纹的提示文件；仅当目录内完全无其他语料文件时才允许显式内嵌回退（且自动剥离提示指令行）。
- **三路路由**：`short_excerpt`（短摘录）、`full_section`（长章节 `card-lite` 关键卡片）、`rebuttal_or_mixed`（审稿回复/混合任务）。

## 2. 零强依赖说明
- 全流程仅依赖 Python ≥ 3.8 标准库；仅当输入为 `.pdf` 时可选调用容器中预装的 `pymupdf` (`fitz`) 或 `pdftotext`。

## 3. 容器标准命令流（`/skills/weekly-skill/scripts/polish_auditor.py`）
```bash
# 1) 建索与分流探测
python3 /skills/weekly-skill/scripts/polish_auditor.py index /input --out /app/work/manuscript_index.json

# 2) 写出 /app/output/result.json 后导出纯净正文与独立 diff
python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output

# 3) 文档级守恒核验（支持拆并句与 card-lite 部分卡片）
python3 /skills/weekly-skill/scripts/polish_auditor.py verify-claim --index /app/work/manuscript_index.json --result /app/output/result.json

# 4) 非阻塞契约审计（仅 JSON/case_id/output_contract/status 报错 exit 1；质量检查加 --strict 才拦截）
python3 /skills/weekly-skill/scripts/polish_auditor.py audit --result /app/output/result.json --index /app/work/manuscript_index.json --case /input/case.json
```

## 4. 交付自检要点
1. `/app/output/polished_manuscript.md` 与 `polished_text` 为纯洁可入稿正文，**零 `Before/After` 对比块、零 `Meta Gain` 自夸段**。
2. `edits` 采用 **`card-lite`**：只记实质改动或关键改稿卡片，允许合理拆句/并句。
3. 严守 `case.json` 的 `output_contract` 字段名与诚实 `uncertainty` 标注。
