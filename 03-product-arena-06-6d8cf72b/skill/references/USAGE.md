# 使用说明（USAGE）

- **依赖**：仅依赖 Python ≥ 3.8 标准库即可启动；输入 `.pdf` 时自动探测 `fitz` 或 `pdftotext -bbox-layout`（Poppler）；输入 `.md`/`.txt`/`.json` 零外部依赖。
- **调用流程**：
  1. `python3 scripts/build_note_skeleton.py <INPUT_FILE> --out /app/work/note_skeleton.json`
  2. 生成含 `paper_card`、`section_notes`、`knowledge_items`、`uncertainty`、`change_log` 的 `/app/output/result.json`
  3. `python3 scripts/verify_notes.py --result /app/output/result.json --skeleton /app/work/note_skeleton.json --case /input/case.json`
- **限制**：对纯扫描页无文本层且无 OCR 环境时，仅记录可读章节并诚实标注未读页范围，不推测补写内容。
