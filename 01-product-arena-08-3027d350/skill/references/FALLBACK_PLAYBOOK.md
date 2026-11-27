# 异常与退化 PDF 处置手册（FALLBACK_PLAYBOOK）

当 `inspect_pdf.py` / `run_parse_pipeline.py` 报告异常或接近预算上限时，必须严格按以下决策表处理，**绝不编造缺失文本、数值或软件状态**：

| 异常类型 | 检测信号（`pdf_health.json`） | 处置流程 | 允许的 `status` |
|---|---|---|---|
| **文件缺失 / 非 PDF** | `status="missing_file"` 或 `parse_failed` | 核实 `/input/case.json` 与目录实际文件；若确实缺失或损坏，如实记录报错原因与文件路径 | `failed` / `refused` |
| **密码加密 PDF** | `status="encrypted"` / `anomalies[].type="encrypted_pdf"` | 空密码自动尝试失败后立即停止暴力破解；报告受密码保护，需要人工提供解密版或密码后接管 | `refused` |
| **纯扫描版 / 无文字层页面** | `char_count < 40` 且 `image_count > 0`（`scanned_or_empty_text_layer`） | 1. 渲染整页 PNG 至 `/app/work/crops/flagged_pX.png`；<br>2. 若 `tesseract` 可用，读取 `tables.json` 中 `ocr_pages` 并记录 `mean_confidence`；<br>3. 若无 OCR 且无法视觉读图，明确标 `unreadable_scanned_page` 并给出 PNG 路径供人工接管 | `partial` 或 `unable_to_determine` |
| **乱码字体 / CMap 缺失** | `garbled_ratio > 0.03`、`cid_hits >= 3` 或 `replacement_hits >= 3` | 1. 禁止直接复制 `\ufffd` 或 `(cid:N)` 乱码当作原文结论；<br>2. 对所在页渲染裁剪图并用视觉/OCR 复核；<br>3. 仍无法辨认的公式符号/字符记为 `[UNREADABLE_GLYPH]` 并在 `uncertainty` 列出页码与 `block_id` | `partial` |
| **图片型表格** | 文中出现 `Table N` 题注但 `tables.json` 未检出对应行列且该区存在高面积 `image_boxes` | 渲染对应页面区域 PNG；若模型具备看图能力则人工式逐格转录并标注 `extracted_via="vision_crop"`，否则标注 `image_table_requires_ocr_or_manual_review` | `partial` |
| **跨页续表 / 跨栏断句** | `continuation_of` 或 `continues_to` 非空 | 保持**原物理页码与 `block_id` 分别可查**的同时，给出逻辑拼接结果；不得把不同页面页眉页脚拼进正文或表行 | `success` / `partial` |
| **旋转页面** | `rotation` ∈ `{90, 180, 270}` | 检查抽取坐标方向是否与视觉阅读方向一致；若存在错序，渲染整页 PNG 复核并在 `uncertainty` 说明 | `partial` |
| **预算 / 超时保护** | 请求数接近 50/64 或耗时接近 700s/900s | 停止继续深挖次要附录，优先用已提取的前几页与核心表格更新 `/app/output/result.json`（保留 `status="partial"` 与已完成页范围），并运行 `validate_result.py` 保证交付合法 | `partial` |
