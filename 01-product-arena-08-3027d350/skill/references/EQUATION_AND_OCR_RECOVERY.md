# 公式上下标、希腊字母与 OCR / 退化页恢复指南

科研 PDF 常见三大文本保真陷阱：**上下标粘连退化（`10^20` 变成 `1020`、`d_{model}` 变成 `dmodel`）、缺 CMap/ToUnicode 映射导致 `(cid:N)` 或 `\ufffd` 乱码、以及纯扫描栅格页或 90°/270° 旋转页文字缺失**。

---

## 一、数学公式与上下标保真规则

1. **显式上下标还原**：
   - `pdf_backends.py` 基于字体字号比（`size <= 0.82 * med_size`）与基线偏移（`±0.14 * line_h`）自动将上标/下标聚合为 `^{...}` 与 `_{...}`（如 `10^{20}`, `O(n^2 · d)`, `ϵ_{ls}`）。
   - 核对 `parsed_document.json["equations"]` 时，若发现 PDF 原始排版把基线偏移极小的下标拆成普通字（如 `d model`、`P drop`），对照对应页 `reading_order.md` 或页面渲染图确认语义后保持原文符号严谨性，**不得凭猜测修改公式系数**。
2. **希腊字母与算符保护**：
   - 保留 Unicode 希腊字母（`α, β, γ, Δ, ϵ, λ, μ, σ, θ`）与数学符号（`±, ×, ·, ≤, ≥, ≈, ≠, ∑, ∏, ∂, ∇`），修复连字（`ﬁ -> fi`, `ﬂ -> fl`）并剔除零宽字符 `\u200b`/`\ufeff`。
3. **区分真实编号公式与年份括号**：
   - 正文行末引用文献年份如 `... against cross-page flow (2024).` **不是公式**；真实独立公式需具备数学算符（`=`, `≈`, `≤`, `≥`, `∑`, `∫`, `∂`, `∇`）且以编号 `(1)` / `(A.1)` / `Eq. (1)` 结尾。

---

## 二、缺 CMap 乱码、扫描页与旋转页恢复流程

1. **查看 `pdf_health.json` 异常分级**：
   - `missing_file` / `encrypted` / `parse_failed` / `empty_pdf` → 诚实写入 `status="refused"` 或 `"failed"`，立即停止；
   - `scanned_or_empty_text_layer`（`char_count < 40` 且 `image_count > 0`）→ 检查 `/app/work/tables.json["ocr_pages"]` 与 `/app/work/crops/flagged_pX.png`；
   - `garbled_font_or_missing_cmap`（`garbled_ratio > 0.03`、`cid_hits >= 3` 或 `replacement_hits >= 3`）→ **严禁**把 `(cid:12)` 或 `\ufffd` 直接当原文写进结论！必须结合 `flagged_pX.png` 视觉/OCR 核对。
2. **旋转页坐标校验**：
   - `fitz` 通过 `page.rotation_matrix` 将 90°/180°/270° 旋转页坐标映射回视觉阅读方向；若降级至无旋转矩阵的纯文本后端，务必渲染 `flagged_pX.png` 验证阅读顺序。
3. **不可恢复内容的诚实标注**：
   - 经过 OCR 与 PNG 裁剪图核对后仍无法辨认的公式字符或低清扫描行，统一标记为 `[UNREADABLE_GLYPH]` 或 `"unreadable"`，并将页码、`block_id` 与 crop 路径记录到 `uncertainty`，同时设置 `status="partial"`（或全篇不可读时 `status="unable_to_determine"`）。
