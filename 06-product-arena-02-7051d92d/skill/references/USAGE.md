# 使用与方法说明（USAGE · v4.0.0）

## 1. 原生精读优先 + 轻量脚本辅助
- **先原生通读真实 `/input` 原稿**：直接阅读 `/input` 下的 `.md`/`.tex`/`.txt`/`.docx`/`.pdf`/`.json` 原稿与 `case.json` 契约，避免只靠脚本切片丢失段落上下文或体裁线索。
- **提示模板隔离**：`polish_auditor.py` 自动通过文件名黑名单（`case.json`/`task.md`/`resources.yaml`/`prompt.md`/`instructions.md`）与内容指纹过滤提示模板；仅当目录内完全无其他语料文件时才允许显式内嵌回退。
- **三路分流**：`short_excerpt`（短摘录）、`full_section`（长章节 `card-lite` 关键卡片）、`rebuttal_or_mixed`（审稿回复原样锁定审稿人引文 / 混合问答不擅改）。

## 2. 零强依赖说明
- 全部脚本仅依赖 Python ≥ 3.8 标准库；仅当待润色原稿为 `.pdf` 时自动探测容器内预装的 `pymupdf` (`fitz`) 或 `pdftotext`。

## 3. 容器标准命令流（`/skills/weekly-skill/scripts/polish_auditor.py`）
```bash
# 1) 可选建索、三路探测与 Chinglish/缩写/拼写体检
python3 /skills/weekly-skill/scripts/polish_auditor.py index /input --out /app/work/manuscript_index.json

# 2) 原生润色写出 /app/output/result.json 后导出纯净正文与独立 diff
python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output

# 3) 文档级可重算守恒核验（允许拆并句与 card-lite 部分卡片）
python3 /skills/weekly-skill/scripts/polish_auditor.py verify-claim --index /app/work/manuscript_index.json --result /app/output/result.json

# 4) 非阻塞契约审计（仅 JSON/case_id/output_contract/status 报错 exit 1；加 --strict 才拦截质量警告）
python3 /skills/weekly-skill/scripts/polish_auditor.py audit --result /app/output/result.json --index /app/work/manuscript_index.json --case /input/case.json
```

## 4. 交付自检要点
1. `/app/output/polished_manuscript.md` 与 `polished_text` 仅含纯净学术正文，**零 `Before/After` 对比块、零 `Meta Gain` 自夸段**。
2. `edits` 采用 **`card-lite`**（只记实质改动或关键改稿摘要；允许合理拆句/并句）。
3. 严守 `case.json` 的 `output_contract` 字段名与诚实 `uncertainty` 标注。更多细节见 `CARD_LITE_AND_ROUTING_GUIDE.md` 与 `FAILURE_MODES_AND_EDGE_CASES.md`。
