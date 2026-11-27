---
name: literature-pdf-parser
description: >
  Layout-aware scientific PDF parsing skill with multi-column XY-cut reading-order reconstruction,
  running header/footer stripping, section/caption/footnote/equation/reference structuring,
  academic table extraction with PNG crop verification, anomaly/OCR fallback handling, and
  page/block provenance validation. Trigger whenever reading or parsing scientific PDFs,
  extracting multi-column text, tables, equations, citations, or producing /app/output/result.json
  from /input/case.json and task.md.
version: 1.0.0
tags: [pdf-parsing, reading-order, table-extraction, provenance, scientific-literature]
---

# Literature PDF Parser — 科研文献版面解析与溯源技能

本 Skill 面向科研 PDF 解析任务，重点解决基础 Agent 直接解析论文 PDF 时的四类高发失真：**多栏串栏/错行（排得对）、页眉页脚/脚注/题注混杂与漏段（提得全）、学术表格与上下标/希腊字母失真（拆得清）、页码区块无法回溯与扫描件/乱码盲猜补全（核得回）**。

> 详细依赖清单、参数说明与最小示例见 `references/USAGE.md`、`references/EXAMPLES.md`；加密/扫描/乱码/跨页续表处置规范见 `references/FALLBACK_PLAYBOOK.md`。

---

## 一、核心原则（不可违反）

1. **实事依据**：只读取实际 `/input/case.json`、`task.md`、`environment/resources.yaml`（若存在）与真实 PDF 文件，**严禁**依据错误领域标签、文件名或记忆猜补论文内容与数值。
2. **先落盘诚实部分成果，再增量完善**：评测预算为 **64 次模型请求 / 900 秒 / 单次回复 16384 tokens**。拿到初步解析骨架后先写出包含合法 `case_id`、`output_contract` 全字段和 `status="partial"` 的 `/app/output/result.json`，再逐项细化表格、公式与核验。
3. **诚实标注边界**：遇到加密 PDF、无文字层扫描件、缺失 CMap 的乱码字体（`\ufffd` / `(cid:N)`）或纯图片表格时，**必须先走裁剪图/OCR 核验**；仍无法确认的内容必须在 `uncertainty` / `anomalies` 如实标明位置与原因，绝不脑补。
4. **每条结论可核验**：每段正文、每张表格、每个公式与关键结论均需保留 `page`（物理页码）、`block_id`、`bbox` 及对应 `section` / `quote` 原文定位。

---

## 二、标准执行流程（5 步闭环，节省请求次数）

> **路径约定**：评测环境中本 Skill 安装于 `/skills/weekly-skill`，所有命令默认直接调用 `/skills/weekly-skill/scripts/`（本地调试时切换为当前 Skill 目录即可）。脚本只使用 Python 标准库即可启动，并自动探测 `pymupdf` (`fitz`)、`pdfplumber`、`pdftotext`、`pdftoppm`、`tesseract` 等预装后端。

### Step 0 — 读契约与探路径（1 次查看）
1. 读取 `/input/case.json` 与 `task.md`，锁定：
   - `case_id`
   - 输入 PDF 文件路径列表（注意是否有补充附件或指定页码范围）
   - `output_contract`（必须原样保留全部顶层字段名与嵌套类型；若题目另要求 `.md`/`.csv` 等可编辑成品，同步输出至 `/app/output/`）
   - 若存在 `/environment/resources.yaml` 或 `environment/resources.yaml`，查看已声明工具路径或附件资产。

### Step 1 — 一键体检、版面重排与表格裁剪（1 条命令）
在 `/app/work` 下执行统一流水线（将体检、XY-cut 分栏排序、表格重构、PNG 裁剪与可选 OCR 合并为单次工具调用）：

```bash
python3 /skills/weekly-skill/scripts/run_parse_pipeline.py "<PDF_PATH>" --work-dir /app/work --ocr-scanned
```

脚本会在 `/app/work/` 下生成：
- `pdf_health.json`：后端能力探测、每页字符密度、图片数、预估栏数、旋转角度、乱码率与异常列表（`encrypted_pdf` / `scanned_or_empty_text_layer` / `garbled_font_or_missing_cmap`）。
- `parsed_document.json`：按真实阅读顺序排列的结构化区块（`title`、`authors_affiliations`、`abstract`、`section_heading`、`body_paragraph`、`figure_caption`、`table_caption`、`equation`、`footnote`、`reference_entry`、`headers_footers`），每块均含 `block_id`、`page`、`column`、`bbox`、`section`、`continues_to`/`continued_from` 跨栏跨页续接指针。
- `reading_order.md`：带 `[p.2 | col1 | p2_b004 | body_paragraph]` 锚点标签的阅读顺序文本，便于快速定位与逐字引用。
- `tables.json` 与 `crops/*.png`：结构化表格（`headers`、`rows`、`markdown`、`table_footnotes`、`continuation_of`）及对应区域高清裁剪图。

### Step 2 — 早落盘与异常分流
1. 查看 `run_parse_pipeline.py` 返回的 `health_status` 与 `anomalies`：
   - 若为 `encrypted` / `missing_file` / `empty_pdf`：立即按 `references/FALLBACK_PLAYBOOK.md` 在 `/app/output/result.json` 如实输出 `status="refused"` 或 `"failed"` 及可人工接管位置，不空转重试。
   - 若为 `scanned_needs_ocr` 或存在 `garbled_font_or_missing_cmap`：检查 `tables.json` 中的 `ocr_pages` 及 `crops/` 下的渲染图；若容器无 OCR 且文字层损坏，只采信图像中清晰可辨的文字，看不清的字段标 `unreadable`。
2. 基于 `parsed_document.json` 先向 `/app/output/result.json` 写入一版完整的 `status="partial"` 初始结果（保证随时不丢分）。

### Step 3 — 复杂结构人工/视觉复核（按需局部精查）
重点核对以下四处最易失分的细节（无需重读整份 PDF）：
1. **跨栏/跨页续接段**：检索 `parsed_document.json` 中的 `continuations`，确认左右栏或翻页衔接句无丢失、无页眉页脚插入。
2. **复杂表格与跨页续表**：对照 `crops/table_*.png`（若环境支持视觉看图）与 `tables.json`，核对合并单元格、多层表头、符号（`±`、`≤`、`%`）与 `continuation_of` 跨页合并表，并在结果中同时提供结构化行列与 `table_footnotes`。
3. **公式与特殊字符**：核查 `equations` 列表及带 `^{...}`/`_{...}` 上下标标记与希腊字母的段落；若 `garbled_ratio > 0`，对照对应页面局部渲染图核实。
4. **题目特定问答/字段提取**：结合 `reading_order.md` 中的 `[p.X | colY | pX_bZZZ]` 锚点逐一回答 `task.md` 或 `/input/case.json` 问题，确保无“未报告写成事实”。

### Step 4 — 全字段组装与可核验性自检（必跑）
更新最终 `/app/output/result.json` 后（若题目要求附加可编辑文档如 Markdown/CSV 产物，同步输出至 `/app/output/`），运行自检脚本一次收集全部问题（若 Step 1 因加密/缺文件/解析失败提前中止而未生成 `parsed_document.json`，可省略 `--parsed` 参数）：

```bash
python3 /skills/weekly-skill/scripts/validate_result.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --parsed /app/work/parsed_document.json
```

自检检查：`result.json` UTF-8 JSON 合法性、`case_id` 一致性、`output_contract` 必需字段齐备、`status`/`evidence`/`uncertainty`/`change_log` 诚实字段齐全，以及所有引用的 `page` 和 `block_id` 在 `parsed_document.json` 中真实存在且未越界。存在任何 error 必须修复后再完成任务。
