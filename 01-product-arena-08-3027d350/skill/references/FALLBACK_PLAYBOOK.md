# 异常与退化 PDF 处置手册（FALLBACK_PLAYBOOK）

当 `inspect_pdf.py` / `run_parse_pipeline.py` 报告异常或接近预算上限（46 req / 900s）时，按以下决策表处置，严禁编造文本、数值或状态：

| 异常类型 | 检测信号（`pdf_health.json`） | 处置流程 | 允许 `status` |
|---|---|---|---|
| **文件缺失 / 非 PDF** | `status="missing_file"` / `parse_failed` | 核实 `/input/case.json` 与目录文件；如实记录报错与路径 | `failed` / `refused` |
| **密码加密 PDF** | `status="encrypted"` | 空密码失败后立即停止；报告受密码保护需提供解密版 | `refused` |
| **纯扫描版** | `char_count < 40` 且 `image_count > 0` | 渲染 `/app/work/crops/flagged_pX.png`；读取 `ocr_pages` 及置信度；无法识别标 `unreadable_scanned_page` | `partial` / `unable_to_determine` |
| **乱码字体 / 缺 CMap** | `garbled_ratio > 0.03` 或 `cid_hits >= 3` | 禁抄 `\ufffd`/`(cid:N)`；结合裁剪图与 OCR 复核；不可辨认记 `[UNREADABLE_GLYPH]` 入 `uncertainty` | `partial` |
| **图片型表格** | 有 `Table N` 题注但未检出行列且区有 `image_boxes` | 渲染局部 PNG；看图转录标 `extracted_via="vision_crop"`，否则标人工复核 | `partial` |
| **跨页续表 / 旋转页** | `continuation_of` / `rotation` ∈ `{90,180,270}` | 保留原页码与 `block_id` 分别可查并作逻辑拼接；核对旋转方向与渲染图 | `success` / `partial` |
| **预算保护** | 请求近 38/46 或耗时近 700s/900s | 先保存已提取页与核心表格至 `/app/output/result.json` 并运行 `validate_result.py` | `partial` |

