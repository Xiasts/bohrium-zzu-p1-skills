---
name: literature-pdf-parser
description: >
  Layout-aware scientific PDF parsing skill with multi-column XY-cut reading-order reconstruction,
  running header/footer & vertical margin banner stripping, section/caption/footnote/equation/reference
  structuring, colspan/rowspan merged-header academic table extraction with PNG crop verification,
  anomaly/OCR fallback handling, and page/block provenance validation for /app/output/result.json.
version: 2.1.0
tags: [pdf-parsing, reading-order, table-extraction, merged-headers, ocr, equation-fidelity, provenance]
---

# Literature PDF Parser

科研文献版面重排、合并表头还原与全溯源解析技能。脚本位于 `/skills/weekly-skill/scripts/`（本地可用相对路径）。复核与退化手册见 [`references/LAYOUT_TABLE_EQUATION_CHECKLIST.md`](references/LAYOUT_TABLE_EQUATION_CHECKLIST.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md)、[`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

## 一、核心原则

1. **指令隔离与事实唯一性**：`/input/case.json` 与 `task.md` 仅用于读取 `case_id`、`output_contract`、PDF 路径与任务要求，绝不把提示词当作论文语料，严禁臆造数值。
2. **紧凑 46-req 预算流**：预算 **46 req / 900s / 16384 tokens**。**先读 `document_summary.md`**（约 3–6 KB），再按章节/表号锚点定向读取 `reading_order.md` 或查看 `crops/p*_t*.png`，严禁整本通读。
3. **异常处理铁律**：
   - `encrypted` / `missing_file` / `empty_pdf` → 写明原因并输出 `status="refused"` 或 `"failed"`，立即停止；
   - `scanned_needs_ocr` / `garbled_font_or_missing_cmap` → 结合 `ocr_pages` 与 `crops/flagged_p*.png` 复核；仍无法识别标 `[UNREADABLE_GLYPH]` 入 `uncertainty`。
4. **早落盘**：第 ~25 req 前先保存含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json`，再精化细节。

## 二、46-req 五步执行流

1. **Step 0 — 契约定位（1 req）**：读 `/input/case.json` 与 `task.md`，锁定 `case_id`、`output_contract` 与 PDF 路径。
2. **Step 1 — 一键流水线（1 req）**：
   ```bash
   python3 /skills/weekly-skill/scripts/run_parse_pipeline.py "<PDF_PATH_OR_DIR>" --work-dir /app/work --ocr-scanned
   ```
   输出 `document_summary.md`、`pdf_health.json`、`parsed_document.json`、`reading_order.md`、`tables.json` 与 `crops/*.png`。
3. **Step 2 — 读索引并早落盘（1–2 req）**：先读 `document_summary.md` 定位页码与 `table_id`，立即写入 `status="partial"` 骨架。
4. **Step 3 — 定向复核与合并表头精校（按需 2–8 req）**：
   - **合并表头（`colspan`/`rowspan`）**：对照 `tables.json`（`headers`, `header_rows`, `merged_cells`）与 `crops/p*_t*.png`，确认跨栏父表头展开为 `"Parent / Child"`（消除重复叶列名如 `EN-DE`）、多行折行表头已合并（如 `Sequential Operations`）、`rows[0]` 无残余子表头、续表带 `continuation_of` 与 `table_footnotes`；
   - **跨栏/公式/溯源**：按锚点局部查 `reading_order.md` 与 `equations`（`^{}`/`_{}` 及希腊字母），每条结论绑定 `page`、`block_id`、`bbox` 与短引。
5. **Step 4 — 非阻断契约校验（1 req）**：
   ```bash
   python3 /skills/weekly-skill/scripts/validate_result.py \
     --result /app/output/result.json --case /input/case.json --parsed /app/work/parsed_document.json
   ```
   默认仅在文件缺失/非法 JSON、`case_id` 不匹配、缺失 `output_contract` 必填字段或非法 `status` 时退出码为 `1`；表头/引文/启发式诊断输出至 `warnings` 与 `table_diagnostics`（加 `--strict` 升格阻断）。消除告警后更新最终 `status` 结束。
