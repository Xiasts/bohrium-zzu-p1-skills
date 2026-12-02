# 本地模拟案例对照自测报告（阅读01｜文献文档解析）

> **说明**：本报告基于本地自建的 3 个模拟科研 PDF 案例与持久化对抗测试（非平台官方隐藏测试案例），按 `/input/case.json` + `task.md` 契约格式执行**相同输入条件下的对照实验**：对比基础命令行工具直出（`pdftotext` 默认顺序 / `-layout` 保版面模式）与加载本 Skill 确定性流水线（`run_parse_pipeline.py` + `validate_result.py`）的实际表现。所有实测原始 JSON 结果已保存于 `local_eval/eval_summary.json`。

---

## 1. 本地测试环境与后端探测结果

- 运行平台：Windows + Python 3.11.7
- 实际启用的抽取与渲染后端：`pymupdf` / `fitz`（PyMuPDF 2.2 / MuPDF 1.28.6）、`pdfplumber 0.11.11`、`pypdf 7.2.0`、Poppler `pdftotext` / `pdftoppm` / `pdfinfo -f 1 -l 9999` `26.02.0`、`Pillow 13.0.0`、`pytesseract 0.3.13` + `tesseract v5.5.3.20260724`（`tessdata` 含 `eng` / `chi_sim` 等 162 种语言）
- 降级链（`pdftotext_bbox`、`pypdf_plain`、`_extract_tables_fitz` 与 `pytesseract`/`tesseract_cli`）与主路径 `pymupdf` (`fitz`) 均已完成本机实跑验证。

---

## 2. 三个模拟案例对照结果（均取自 `local_eval/eval_summary.json` 实测数据）

### Case 01 (`sim-case-01`)：双栏论文 + 首页预印本横幅 + 多级子章节 + 跨栏/跨页续接 + 页眉页脚 + 公式/脚注/参考文献

| 指标 | Baseline (`pdftotext` 默认) | Baseline (`pdftotext -layout`) | **With Skill (`run_parse_pipeline`)** |
|---|---:|---:|---:|
| 成对阅读顺序准确率 (`pairwise_order_accuracy`) | 0.9869 | 0.9085（左右栏行内交错混拼） | **1.0000**（18/18 锚点全序正确） |
| 重复页眉页脚泄露到正文数 | 2 类 | 2 类 | **0**（已剥离 9 条并另存于 `headers_footers`） |
| 首页 `Preprint:` 横幅误判防护（准确识别 `title`） | 未区分 | 未区分 | **True** |
| 多级章节树（含 `2.1 Loss Decomposition` `level=2` 及 `parent_block_id`） | 无 | 无 | **True** |
| 正文句首 `"Figure 1 illustrates..."` 与句尾 `"(2024)."` 误判防护 | — | — | **True**（仅识别出真实 `Figure 1:` 与 `Eq. (1)`） |
| 跨栏与跨页断句自动关联 (`continues_to`) | 无 | 无 | **2 组**（`p1 col1->col2` 及 `p1->p2`） |
| 独立结构抽取（公式 / 脚注 / 参考文献） | 混在纯文本中 | 混在纯文本中 | **1 公式 / 1 脚注 / 2 条参考文献**（均带 `page` + `bbox` + `block_id`） |
| 契约与溯源校验 (`validate_result.py`) | 未执行 | 未执行 | **PASS（0 errors, 0 warnings, 核验 50 条证据）** |
| 运行耗时 | 0.0446 s | 0.0507 s | 2.3234 s |

### Case 02 (`sim-case-02`)：无竖线三线表 + 跨页续表 + 表下题注 `Table 2` + 表注

| 指标 | Baseline (`pdftotext -layout`) | **With Skill (`run_parse_pipeline`)** |
|---|---:|---:|
| 结构化表格检出数 | 0（仅 37 行纯文本） | **3 张**（`p1_t1`, `p2_t2`, `p2_t3`） |
| Table 1 数据行 & 续表行逐格精确匹配 | — | **True / True** |
| 跨页续表关联 (`continuation_of`) | False | **True**（`p2_t2 -> p1_t1`） |
| 表下题注（Bottom-captioned）`Table 2` 向上回扫精确匹配 | — | **True** |
| 表注独立剥离 (`table_footnotes`) | 混在正文流中 | **1 条** |
| 视觉核验裁剪图 (`crops/*.png`) | 0 | **3 张** |
| 契约与溯源校验 (`validate_result.py`) | — | **PASS（0 errors, 0 warnings, 核验 15 条证据）** |
| 运行耗时 | — | 1.5120 s |

### Case 03 (`sim-case-03`)：缺失 CMap 乱码页 + 纯栅格图像扫描页 + 90° 旋转页

| 指标 | Baseline (`pdftotext`) | **With Skill (`run_parse_pipeline`)** |
|---|---:|---:|
| 文本提取字符数 | 200 | 正常提取第 1/3 页并触发全页体检 |
| 异常识别类型 (`anomalies`) | 0 | **3 类全命中**：`garbled_font_or_missing_cmap`（P1）、`scanned_or_empty_text_layer`（P2）、`rotated_pages`（P3） |
| 异常页渲染供接管/OCR (`flagged_visual_crops_rendered`) | 0 | **3 张**（覆盖全部异常页；实启 `--ocr-scanned` 时 `pytesseract` + `tesseract 5.5.3` 3 页全出字，如 P2 检出 `Measured Density. 2.71 g/cm3`） |
| 诚实状态与契约校验 | — | `status="partial"`，**PASS（0 errors, 0 warnings, 核验 4 条证据）** |
| 运行耗时 | — | 2.1405 s |
| 打包规范 | — | 10 个纯 UTF-8 文本文件，119,324 字节 |

---

## 3. 持久化对抗性测试结果（`eval_summary.json -> adversarial_checks`）

- 缺失 PDF 文件检查：`inspect_pdf` 返回 `status="missing_file"`。
- 恶意 JSON 校验：构造同时含错误 `case_id`、缺失 `output_contract` 字段、缺失 `uncertainty`、越界页码 `999`、虚假 `block_id="p1_b999"` 以及**前 65 字符真实但后缀编造（`PLUS FABRICATED SUFFIX DATA 99.9%`）** 的测试 JSON，验证 `validate_result.py` 单次全量收集并报告 **14 errors + 3 warnings**，成功拦截后缀拼接幻觉（`quote_suffix_trap_caught: true`）。
- Skill 打包边界核验：`skill/` 下共 **10 个纯 UTF-8 文本文件**，总计 **119,324 字节**（≤ 2 MB），0 软链接，0 `__pycache__` 二进制残留。

---

## 4. 已实测范围与尚未在本机实测项（诚实声明）

- **已实测**：
  - `pymupdf`（2.2，零 `FutureWarning`）、`pdfplumber 0.11.11`（含 `_extract_tables_fitz` 与 `_extract_tables_pdfplumber`）、`pypdf 7.2.0`（`pypdf_plain` 降级）、Poppler `26.02.0`（`pdftotext_bbox` / `pdftoppm` / `pdfinfo`）、`Pillow 13.0.0` 及 `pytesseract 0.3.13` + `tesseract v5.5.3.20260724`（3 页异常页实跑 OCR + 合成栅格图 OCR）均在本机实测通过（`all_checks_passed: true`）。
  - 90° 旋转页视觉坐标转换（`page.rotation_matrix`）经本机实测与 `pdftotext_bbox` 一致（Case 03 P3 `[709.82, 54.0, 724.97, 222.7]`）。
- **尚未覆盖（`UNVERIFIED at runtime`）**：
  - 平台官方 Harbor DeepSeek Harness 容器中的 3 个固定隐藏科研论文 PDF 尚未直接运行（待正式提交后由平台 Harbor worker 评测）。
