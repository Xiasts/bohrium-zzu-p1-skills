# 使用与方法说明（USAGE）

## 1. 适用场景与聚焦边界
- **核心能力**：面向单栏/双栏/多栏科研论文 PDF（含跨栏图表与题注、页眉页脚、脚注、参考文献、三线表/有线表/跨页续表、数学上下标与希腊字母）的结构化解析与页码区块级证据溯源。
- **聚焦突破方向**：
  1. **多栏阅读顺序与正文纯净度**：递归 XY-cut + 跨栏元素切分 + 跨页重复页眉页脚剥离 + 跨栏/跨页断句续接关联。
  2. **表格结构重建与视觉裁剪核验**：结合 `pdfplumber` 线框识别与自适应词坐标聚类的无竖线三线表解析，自动生成高清 PNG 裁剪图并关联跨页续表。
  3. **异常 PDF 分层处置与溯源门禁**：自动识别加密、空文字层扫描件、CMap 乱码字体、旋转页，并用 `validate_result.py` 校验 `case_id`、`output_contract` 与引用页码/区块存在性。
- **适用限制**：
  - 不对公式或实验图表的深层物理/生物科学含义做外推解释；仅做结构元素还原与原文内容提取。
  - 若环境既无 `fitz`（PyMuPDF）、`pdftotext`（Poppler）也无 `pypdf`，且 PDF 为纯图片扫描件又无 `tesseract`/视觉看图能力，则只能诚实报告 `status="unable_to_determine"` 或 `"partial"`。

---

## 2. 依赖工具、版本、路径与来源说明

本 Skill 所有 Python 脚本**仅依赖 Python ≥ 3.8 标准库即可启动**，运行时通过 `scripts/pdf_backends.py` 自动按优先级探测容器/宿主环境已安装的组件，不依赖未声明的私有文件或在线安装：

| 组件 | 类型 | 探测方式与说明 | 来源 | 使用条件 |
|---|---|---|---|---|
| `python3` | 必需运行时 | `PATH` 中的 `python3` / `python`（≥ 3.8，本地实测 3.11.7） | 系统镜像预装 | 运行全部 `scripts/*.py` |
| `fitz` (PyMuPDF) | 优先文本/渲染/线表后端 | `import fitz`（启用 `TEXTFLAGS_DICT`、`rotation_matrix`、`find_tables()`） | `scientific-python` / pip | 可选；若未安装将自动回退，仅在镜像已装时启用 |
| `pdftotext` / `pdftoppm` / `pdfinfo` / `pdfimages` | 备选/零Python依赖后端 | `PATH` 或 `environment/resources.yaml` 声明路径（本地实测 Poppler 26.02.0） | `pdf-text-tool` / `pdf-render-tool` | `fitz` 缺失时由 `pdftotext -bbox-layout` 提供坐标，`pdftoppm` 提供页面渲染 |
| `pdfplumber` | 优先有线表格后端 | `import pdfplumber`（`find_tables()` 二维重叠融合） | `scientific-python` | 可选；仅当网格行/列覆盖完整时替换几何聚类结果，缺失时退化为几何聚类 |
| `pypdf` | 纯文本保底后端 | `import pypdf` | `scientific-python` | 可选；仅当 `fitz` 与 `pdftotext` 均不可用时作为纯文本保底 |
| `Pillow` (`PIL`) | 图像裁剪/预处理 | `import PIL`（本地实测 10.2.0） | `scientific-python` | 可选；配合 `pdftoppm` 完成区域 PNG 裁剪及 OCR 对比度增强 |
| `tesseract` / `pytesseract` | OCR 兜底后端 | `PATH` 中 `tesseract` / `import pytesseract` | `ocr-tool` | 可选；仅当检测到扫描页或乱码页并传 `--ocr-scanned` 时触发 |

---

## 3. 完整调用步骤与 CLI 参数

### 3.1 一键运行全流程（推荐）
```bash
python3 -B /skills/weekly-skill/scripts/run_parse_pipeline.py /input \
  --work-dir /app/work \
  --dpi 220 \
  --ocr-scanned \
  --ocr-lang auto
```
- `--work-dir`：输出中间结构化文件目录（默认 `/app/work`）。
- `--dpi`：表格与扫描页裁剪图分辨率（默认 `220`）。
- `--ocr-scanned`：当存在无文字层或乱码页且镜像安装了 `tesseract` 时自动运行 OCR。
- `--ocr-lang`：默认 `auto`（容器同时含 `eng` 与 `chi_sim` 时自动启用 `eng+chi_sim`）。
- `--no-crops`：若预算极紧或仅需纯文本结构时跳过 PNG 裁剪。

### 3.2 分步独立调用
- **体检**：`python3 -B /skills/weekly-skill/scripts/inspect_pdf.py /input/paper.pdf -o /app/work/pdf_health.json`
- **版面解析**：`python3 -B /skills/weekly-skill/scripts/parse_layout.py /input/paper.pdf --out-json /app/work/parsed_document.json --out-md /app/work/reading_order.md`
- **表格与裁剪**：`python3 -B /skills/weekly-skill/scripts/extract_tables.py /input/paper.pdf --out-json /app/work/tables.json --crops-dir /app/work/crops --ocr-scanned`
- **提交前自检**：`python3 -B /skills/weekly-skill/scripts/validate_result.py --result /app/output/result.json --case /input/case.json --parsed /app/work/parsed_document.json`

---

## 4. 输入与输出解释

### 输入
- `/input/case.json`：仅用于读取 `case_id`、输入文件路径、`output_contract`（字段约定）及附加约束。
- `task.md`：仅用于读取具体阅读/提取/问答要求（不得当作论文语料）。
- 原始 PDF 文件（如 `/input/paper.pdf`，无预提取层）。

### 中间产物（`/app/work/`）
- `pdf_health.json`：每页文本量、图片数、预估栏数、乱码指标与异常清单。
- `parsed_document.json`：按阅读顺序排好序的 `blocks[]`（含 `block_id`、`reading_order`、`page`、`column`、`bbox`、`type`、`section`、`text`、`continues_to`/`continued_from`），以及拆出的 `sections`、`figure_captions`、`table_captions`、`equations`、`footnotes`、`references`、`headers_footers`。
- `reading_order.md`：人类和 Agent 易读的带锚点 Markdown。
- `tables.json` & `crops/*.png`：结构化表格列表与高分辨率局部校验图。

### 最终产出（`/app/output/result.json`）
必须包含：
1. `case_id`（与 `/input/case.json` 严格一致）
2. `output_contract` 声明的全部原始字段
3. `status`（`success | partial | failed | unable_to_determine | refused`）
4. `evidence` / 各条目内联定位（`page`, `block_id`, `bbox`, `section`, `quote`）
5. `uncertainty`（未报告项、未验证项、OCR低置信或不可读原因）
6. `change_log`（解析后端、修复动作如连字符合并/续表拼接、增量保存记录）

---

## 5. 自查方法
每次写入 `/app/output/result.json` 后运行 `scripts/validate_result.py`：
- 默认模式下，仅当文件缺失、非法 JSON、`case_id` 不匹配、缺失 `output_contract` 显式必填字段或非法 `status` 时返回退出码 `1`；启发式问题（重复叶列名、非首列空表头、`rows[0]` 疑似未合并子表头、引用片段未逐字匹配等）写入 `warnings` 与 `table_diagnostics`（返回码 `0`，加 `--strict` 可强制阻断）。
- 对 `warnings` 中的表头与引用片段告警，逐条对照 `crops/p*_t*.png` 或 `reading_order.md` 定向区块核实，避免引入幻觉改写。
