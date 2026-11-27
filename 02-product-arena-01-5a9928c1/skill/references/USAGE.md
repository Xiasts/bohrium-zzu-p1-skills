# 使用与方法说明（USAGE）

## 1. 适用场景与聚焦方向
- **聚焦方向**：术语一致性锁定 + 段落级双语对照 + 确定性事实/关系自动核验。
- **适用输入**：科研论文 PDF（单栏/双栏）、Markdown、TXT 或带段落结构的 JSON；支持全文或按 `task.md` 指定章节范围翻译。
- **限制**：`verify_translation.py` 对数值、引用、图表号与否定词做确定性规则对齐，能够高效拦截漏译、漏数、改写数字和术语漂移，但无法替代学科专家对极端细微语义修辞的审校；对公式本身复杂的图像型公式建议人工或视觉确认并标记在 `human_review_list`。

## 2. 依赖工具与运行环境
本 Skill 脚本**仅用 Python ≥ 3.8 标准库即可启动**，不强制依赖任何外部三方包或私有文件：
- `python3`（必需，≥ 3.8）：运行 `scripts/segment_document.py` 与 `scripts/verify_translation.py`。
- `fitz` (PyMuPDF) / `pdftotext`（Poppler）：仅当输入为 `.pdf` 时自动探测使用（优先 `fitz`，否则回退 `pdftotext -bbox-layout`）；若输入为 `.md`/`.txt`/`.json` 则零外部依赖。

## 3. 调用步骤与自查方法
1. 切段与抽词：`python3 scripts/segment_document.py <INPUT_FILE> --out /app/work/segmented_doc.json`
2. 构建全局术语表 `glossary`，逐块翻译并在 `/app/output/result.json` 先写 `status="partial"`，再增量补全。
3. 核验：`python3 scripts/verify_translation.py --result /app/output/result.json --segmented /app/work/segmented_doc.json --case /input/case.json`
4. 确认输出 `"valid": true`、`error_count == 0`、`terminology_consistency_rate == 1.0` 且所有 `fact_alignment_issues` 均已修复或诚实列入 `human_review_list`。
