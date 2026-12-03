---
name: literature-pdf-parser
description: >
  Layout-aware scientific PDF parsing skill with multi-column XY-cut reading-order reconstruction,
  running header/footer & vertical margin banner stripping, section/caption/footnote/equation/reference
  structuring, colspan/rowspan merged-header academic table extraction with PNG crop verification,
  equation sub/superscript & Greek fidelity, anomaly/OCR fallback handling, and page/block provenance
  validation for /app/output/result.json under compact 45-request budgets.
version: 4.0.0
tags: [pdf-parsing, reading-order, table-extraction, merged-headers, ocr, equation-fidelity, provenance]
---

# Literature PDF Parser — 科研文献版面重排、复杂表格与全溯源解析技能

本 Skill 面向科研文献 PDF 解析与结构化问答任务，精准解决四大高发扣分痛点：
- **排得对**：双栏/跨栏/跨页严格先左后右不串栏，自动剥离页眉页脚与 arXiv 侧边竖排编号；
- **提得全**：正文、多级章节树、图表题注、脚注、公式编号与参考文献无遗漏；
- **拆得清**：区分真三线/网格表与热力图伪网格，精准还原 `colspan`/`rowspan` 合并表头与 `^{}`/`_{}` 上下标；
- **核得回**：每条结论绑定物理 `page`、`block_id`、`bbox` 及逐字短引，遇到扫描/缺 CMap 乱码/加密绝不靠猜补齐。

> **容器路径约定**：脚本固定于 `/skills/weekly-skill/scripts/`，统一以 `python3 -B /skills/weekly-skill/scripts/...` 调用（零 `__pycache__` 残留）。深度参考指南：
> - [`references/MERGED_HEADER_TABLE_GUIDE.md`](references/MERGED_HEADER_TABLE_GUIDE.md)（`colspan`/`rowspan` 多级合并表头、续表与伪网格过滤规则）
> - [`references/EQUATION_AND_OCR_RECOVERY.md`](references/EQUATION_AND_OCR_RECOVERY.md)（`^{}`/`_{}` 上下标、希腊字母、缺 CMap 乱码与扫描/旋转页恢复）
> - [`references/FAILURE_MODES_10.md`](references/FAILURE_MODES_10.md)（科研 PDF 解析 10 大高频失效模式与防线）
> - [`references/WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)（完整端到端合成教学示例）
> - [`references/LAYOUT_TABLE_EQUATION_CHECKLIST.md`](references/LAYOUT_TABLE_EQUATION_CHECKLIST.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md)、[`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)

---

## 一、核心原则（不可违反）

1. **真实 PDF 语料为唯一事实源（严格指令隔离）**：
   - `/input/case.json` 与 `/input/task.md` **仅**用于读取 `case_id`、`output_contract` 必填字段、PDF 路径与任务要求；
   - **严禁**将提示词模板、合同描述或样例文字当成论文正文抽取；
   - 严禁依据文件名、摘要推测或领域常识编造实验数值、公式系数、表头或参考文献。
2. **紧凑 45-req 预算流（`document_summary.md` 优先 + 定向局部查证）**：
   - 评测容器硬预算为 **45 次模型请求 / 900 秒 / 单次回复 16384 tokens**；
   - **Req 1**：读契约；**Req 2**：运行一键流水线；**Req 3**：**首选读取 `/app/work/document_summary.md`**（约 3–6 KB）与 `/app/work/pdf_health.json`；
   - **Req 4**：立即写出 `status="partial"` 骨架；**Req 5–16**：按章节与 `table_id` 锚点局部查看 `reading_order.md` 切片及 `crops/p*_t*.png`；
   - **绝不把数十页全文一次塞入单轮上下文**，避免爆窗或超请求上限。
3. **合并表头（`colspan` / `rowspan`）与三线表重建铁律**：
   - **跨栏父表头（`colspan`）**：遇到父表头横跨多子列（如 `BLEU` 跨 `EN-DE`/`EN-FR`，`Training Cost (FLOPs)` 跨 `EN-DE`/`EN-FR`），必须按 `"Parent / Child"` 展开消歧（`BLEU / EN-DE` vs `Training Cost (FLOPs) / EN-DE`），绝不留下重复叶列名；
   - **跨行/折行表头（`rowspan`）**：如 `Sequential` + `Operations` 垂直折行或 `Model` 垂直居中跨行，必须合并进 `headers`，严禁将子表头碎片漏入 `rows[0]`；
   - **表内跨列注释行**：正文区横跨多列的说明行（`zone="body"`, `colspan >= 2`）不得塌缩相邻数据列宽；
   - **续表与表注**：跨页续表必须保留 `continuation_of` 指针与原物理页码，完整提取 `table_footnotes`（`*`/`†`/`Note:`），同时过滤热力图伪网格。
4. **公式上下标、希腊字母与退化 PDF 异常处理铁律**：
   - 保留 `^{...}` / `_{...}`（如 `10^{20}`, `ϵ_{ls}`, `d_{model}`）与 Unicode 希腊字母（`α, β, Δ, λ, ϵ`），修复连字（`ﬁ -> fi`, `ﬂ -> fl`）；
   - 严格区分句尾发表年份 `(2024).` 与真实编号公式 `Eq. (1)`，区分正文 `"Figure 1 illustrates..."` 与真实图题注 `Figure 1:`；
   - `encrypted` / `missing_file` / `empty_pdf` → 诚实写入 `status="refused"` 或 `"failed"` 并注明原因，立即停止不重试；
   - `scanned_needs_ocr` / `garbled_font_or_missing_cmap` / `rotated_pages` → 严禁拷贝 `(cid:N)` 或 `\ufffd`，结合 `ocr_pages` 与 `crops/flagged_p*.png` 复核；仍无法辨认字符标 `[UNREADABLE_GLYPH]` 并列入 `uncertainty`。
5. **早落盘防超时**：第 ~22–28 req 前务必先把带 `status="partial"` 与 `output_contract` 全字段的基准 JSON 写入 `/app/output/result.json`，再精化细节并更新最终诚实 `status`。

---

## 二、标准执行流程（45-req 5 步闭环）

### Step 0 — 读取输入契约与目标 PDF 路径（Req 1）
读取 `/input/case.json`、`/input/task.md` 与 `/environment/resources.yaml`（若存在），确认：
- `case_id` 及 PDF 输入路径；
- `output_contract` 全字段名及期望类型（如 `title`, `sections`, `tables`, `equations`, `qa_answers`, `evidence`, `uncertainty`, `change_log`）；
- 是否需要附加 `.md` / `.csv` 文件至 `/app/output/`。

### Step 1 — 一键体检、XY-Cut 分栏重排、合并表头还原与裁剪（Req 2）
```bash
python3 -B /skills/weekly-skill/scripts/run_parse_pipeline.py /input --work-dir /app/work --ocr-scanned
```
（若已知明确单文件可直接传入，如 `/input/paper.pdf`。）脚本在 `/app/work/` 生成全套产物：
- `document_summary.md`：**首选读取**的轻量章节树、公式与表格锚点索引；
- `pdf_health.json`：后端能力、页数、旋转角、乱码率与异常清单；
- `parsed_document.json` & `reading_order.md`：XY-cut 正确分栏序区块（剥离页眉页脚与侧边竖排条、修复连字符、保留 `continues_to` 与 `^{}`/`_{}`）；
- `tables.json` & `crops/*.png`：学术表格（含 `headers`、`header_rows`、`merged_cells`、`continuation_of`、`table_footnotes`，已剔除热力图伪网格）及高清 PNG 裁剪图（自动 `eng+chi_sim`）。

### Step 2 — 读 `document_summary.md` 与 `pdf_health.json` 并早落盘（Req 3–4）
先读 `/app/work/document_summary.md` 与 `/app/work/pdf_health.json` 定位核心章节页码、`table_id` 及异常页：
- 若为 `missing_file` / `encrypted` / `empty_pdf`，按 `references/FALLBACK_PLAYBOOK.md` 诚实写 `/app/output/result.json` 后跳至 Step 4（省略 `--parsed`）；
- 否则立即写出带 `status="partial"` 与 `output_contract` 全字段的初始 `/app/output/result.json`。

### Step 3 — 定向页面、表格截图与公式核验（Req 5–16）
按 `document_summary.md` 锚点局部查看 `reading_order.md` 目标切片与 `/app/work/tables.json`：
1. **合并表头与续表核验**：对照 `crops/p*_t*.png`，确认 `colspan` 分组以 `"Parent / Child"` 展开、`rowspan` 折行表头已合并、`rows[0]` 无残余子表头碎片、续表与 `table_footnotes` 完整；
2. **跨栏/跨页与公式**：核查 `continuations` 跨栏/跨页衔接与 `equations` 的 `^{}`/`_{}`、希腊字母及量纲；
3. **异常页接管**：对 `scanned_or_empty_text_layer` / `garbled_font_or_missing_cmap` 页，结合 `ocr_pages` 与 `crops/flagged_p*.png` 核实，不可辨认处记入 `uncertainty`；
4. **逐条物理溯源**：每条 `qa_answers` / `extracted_values` / `evidence` 均绑定真实 `page`、`block_id`、`bbox` 及逐字短引（严禁前缀真实+后缀拼凑）。

### Step 4 — 非阻断契约与表头诊断校验（Final Req）
```bash
python3 -B /skills/weekly-skill/scripts/validate_result.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --parsed /app/work/parsed_document.json
```
- **非阻断门禁机制**：默认模式下，脚本**仅在真实契约/JSON 失败**（文件缺失/非 UTF-8/非法 JSON、`case_id` 不匹配或缺失、缺失 `output_contract` 显式必填字段、非法 `status`）时返回退出码 `1`；启发式问题（合并表头重复叶列名、非首列空表头、`rows[0]` 疑似未合并子表头、ragged 行宽、引用片段未逐字匹配）输出至 `warnings` 与 `table_diagnostics`（返回码 `0`；追加 `--strict` 可将全部质量检查升格为阻断错误）。
- 核实消除可修复告警后，更新最终诚实 `status`（`success` / `partial`）并确认 `/app/output/result.json` 完整落盘结束。

---

## 三、45-req 紧凑预算分配与校验速查表

| 阶段 | 请求预算 | 必读/必写动作 |
|---|---|---|
| **Step 0 契约定位** | Req 1 | 读 `/input/case.json` + `/input/task.md`，锁定 `case_id`、`output_contract`、PDF 路径 |
| **Step 1 流水线执行** | Req 2 | `run_parse_pipeline.py /input --work-dir /app/work --ocr-scanned` |
| **Step 2 导航与早落盘** | Req 3–4 | 先读 `document_summary.md` + `pdf_health.json`，立即写 `status="partial"` 骨架 |
| **Step 3 定向精校** | Req 5–26 | 局部切片读 `reading_order.md`，逐表对照 `crops/p*_t*.png` 校对 `colspan`/`rowspan` |
| **Step 4 校验收尾** | Req 27–45 | 运行 `validate_result.py`（默认 `exit 0` 仅契约错误阻断），修清 `warnings` 并写最终 `status` |

| `status` 取值 | 触发条件 |
|---|---|
| `success` | 全部可核验章节、合并表头表格、公式与问答已提取并通过校验 |
| `partial` | 存在扫描页、缺 CMap 乱码页、图片表或预算保护截断（已将未覆盖范围写入 `uncertainty`） |
| `refused` / `failed` | 密码加密、文件缺失或损坏 PDF（诚实报错并省略 `--parsed` 校验） |
| `unable_to_determine` | 全篇无文字层且无 OCR/看图能力，无法核实任何目标问题 |

