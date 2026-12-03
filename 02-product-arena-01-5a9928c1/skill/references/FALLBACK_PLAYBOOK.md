# 异常与退化场景处置手册（FALLBACK_PLAYBOOK）

| 异常场景 | 识别信号 | 处置规范 | 输出 `status` |
|---|---|---|---|
| **加密或文件缺失** | `segment_document.py` 返回 `encrypted` / `missing_file` | 停止翻译并如实写入原因与接管路径，严禁凭标题或文件名编造译文 | `refused` / `failed` |
| **扫描版 PDF / 无文字层页** | `anomalies` 含 `low_text_or_scanned_page` | 保留正常可读页的翻译结果；无文本层页在 `bilingual_paragraphs` 标 `[UNREADABLE_SCANNED_PAGE]` 并记入 `uncertainty` | `partial` / `unable_to_determine` |
| **图片型公式/表格** | 原文仅有 `Fig. N` / `Table N` 占位或图片 | 不猜测未见单元格数值或公式推导，保留编号对照并标 `image_only_requires_manual_check` | `partial` |
| **术语多义冲突** | 同一英文缩写在多章节指向不同物理实体 | 禁止强行合并；按章节拆建独立 `aliases` 并在 `human_review_list` 显式列出 | `success` / `partial` |
| **仅内嵌正文（无独立文献文件）** | `/input` 仅含 `case.json`（带 `source_text`）或 `task.md` | 仅在无独立文件时启用内嵌正文切段；`case.json` 的 `output_contract` 与 `prompt` 字段始终排除 | `success` / `partial` |
| **预算/超时临近** | 已使用请求接近 50/64 或 700s/900s | 立即保存已翻译段落至 `/app/output/result.json`，将 `status` 标 `partial` 并写明剩余未译 `para_id` 区间，跑一次 `verify_translation.py` 收尾 | `partial` |

---

## 降级交付 `uncertainty` 与 `human_review_list` 标准模板（【示例】）

```json
{
  "status": "partial",
  "uncertainty": [
    {"item": "Page 4 scanned table", "reason": "low_text_or_scanned_page reported by segment_document.py; numbers not extractable."},
    {"item": "Acronym 'CRF' in Section 3", "reason": "Could refer to Conditional Random Field or Carbon Reduction Factor; needs domain review."}
  ],
  "human_review_list": [
    "Verify cell values in Table 2 on scanned Page 4 against original PDF.",
    "Confirm intended expansion of 'CRF' in paragraph P018."
  ]
}
```
