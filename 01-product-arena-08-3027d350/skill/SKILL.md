---
name: literature-pdf-parser
description: >
  Layout-aware scientific PDF parsing skill with multi-column XY-cut reading-order reconstruction,
  running header/footer & vertical margin banner stripping, section/caption/footnote/equation/reference
  structuring, academic table extraction with heatmap false-grid filtering & PNG crop verification,
  anomaly/OCR fallback handling, and page/block provenance validation for /app/output/result.json.
version: 2.0.0
tags: [pdf-parsing, reading-order, table-extraction, ocr, equation-fidelity, provenance]
---

# Literature PDF Parser — 科研文献版面重排、表格复原与全溯源解析技能

本 Skill 面向科研文献 PDF 解析与结构化问答任务，精准解决基础 Agent 直接解析论文 PDF 时的四大扣分痛点：**排得对（双栏/跨栏/跨页不串栏不错行，剥离页眉页脚与 arXiv 侧边竖排编号）、提得全（正文、图表题注、脚注、公式编号与参考文献无遗漏）、拆得清（区分真三线/网格表格与统计热力图伪网格，还原 `^{}`/`_{}` 上下标与希腊字母）、核得回（每条结论绑定物理 `page`、`block_id`、`bbox` 及短引，遇到扫描/缺CMap乱码/加密绝不靠猜补齐）**。

> **容器路径约定**：评测容器固定于 `/skills/weekly-skill`，脚本通过 `python3 /skills/weekly-skill/scripts/` 调用（本地测试用相对路径）。核心后端自动探测 `pymupdf` (`fitz`)、`pdfplumber`、`pdftotext`、`pdftoppm`、`tesseract`。复核清单与退化处置见 [`references/LAYOUT_TABLE_EQUATION_CHECKLIST.md`](references/LAYOUT_TABLE_EQUATION_CHECKLIST.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、核心原则（不可违反）

1. **真实材料为唯一事实源**：严禁依据文件命名、领域常识或预设答案臆造论文内容、公式系数或实验数值。
2. **先读紧凑索引 `document_summary.md`（省请求、防上下文撑爆）**：长论文优先阅读流水线生成的 `document_summary.md`（约 3–6 KB，含全文章节树、页码/`block_id` 范围、表格概览与公式清单），再按问题定位局部重读 `reading_order.md` 或查看表截图，绝不盲目整本塞入单轮上下文。
3. **跨页/扫描/乱码异常处理铁律**：
   - `encrypted` / `missing_file` / `empty_pdf` → 诚实写入 `status="refused"` 或 `"failed"` 并标明原因，立即停止不重试；
   - `scanned_needs_ocr` / `garbled_font_or_missing_cmap` → 结合 `ocr_pages` 及 `crops/` 高清 PNG 复核；仍无法识别字符标 `unreadable` 并写入 `uncertainty`。
4. **早落盘防超时**：预算为 **64 次模型请求 / 900 秒 / 单次回复 16384 tokens**。拿到骨架后即落盘符合 `output_contract` 且带 `status="partial"` 的 `/app/output/result.json`，再精化表格、公式与答案。

---

## 二、标准执行流程（5 步闭环）

### Step 0 — 读取输入契约与资产清单
读取 `/input/case.json`、`task.md` 及 `/environment/resources.yaml`（若存在），确认：`case_id`、PDF 路径/页码范围、**`output_contract` 全字段名及结构**，以及是否需要附加交付 `.md`/`.csv` 文件至 `/app/output/`。

### Step 1 — 一键体检、版面分栏重排、假网格过滤与表格裁剪（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/run_parse_pipeline.py "<PDF_PATH_OR_DIR>" --work-dir /app/work --ocr-scanned
```
脚本一次性输出 `/app/work/` 下全套结构化产物：
- `document_summary.md`：轻量章节与表格导航索引（**首选读取**）；
- `pdf_health.json`：后端能力、旋转页、乱码率与异常信号；
- `parsed_document.json` & `reading_order.md`：XY-cut 正确分栏序区块（已剥离侧边垂直栏、保留上下标 `^{}`/`_{}`、`continues_to` 跨栏跨页指针）；
- `tables.json` & `crops/*.png`：学术表格（已剔除单列空框与热力图密集伪网格）及高清区域截图（自动 `eng+chi_sim`）。

### Step 2 — 早落盘与异常分流
核对 `health_status` 与 `anomalies`；基于 `parsed_document.json` 先向 `/app/output/result.json` 保存带 `status="partial"` 与 `output_contract` 全字段的基准版本。

### Step 3 — 精准复核四类高分细节
结合 `document_summary.md` 锚点局部查看：
1. **跨栏/跨页续接**：检查 `continuations` 与题注附近段落衔接；
2. **复杂/续页表格**：对照 `tables.json` 与 `crops/table_*.png`，核查合并单元格、`continuation_of` 跨页合表与 `table_footnotes`；
3. **公式与符号**：核查 `equations`、`^{...}`/`_{...}` 与希腊字母保真度；
4. **任务问答精准定位**：每条 `qa_answers` / `extracted_values` / `evidence` 均绑定真实 `page`、`block_id` 与逐字短引。

### Step 4 — 契约与物理区块溯源校验（1 条命令收尾）
```bash
python3 /skills/weekly-skill/scripts/validate_result.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --parsed /app/work/parsed_document.json
```
核对 `case_id`、`output_contract` 全字段、所有 `page`/`block_id` 在 `parsed_document.json` 中真实存在且未越界，修复 `errors` 后更新最终诚实 `status` 结束（提前因加密/缺文件终止时省略 `--parsed`）。
