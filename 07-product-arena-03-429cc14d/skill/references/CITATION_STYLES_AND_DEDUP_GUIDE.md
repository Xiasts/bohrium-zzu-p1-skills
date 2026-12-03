# 引文格式、去重与论断挂载总览（CITATION_STYLES_AND_DEDUP_GUIDE · v4.0.0）

本文件为快速总览；完整细则已扩充至以下专项手册：
- 六大引文格式、多库字段映射与 Formal-First 判定矩阵 → [`CITATION_STYLE_RULES.md`](CITATION_STYLE_RULES.md)
- 论断级同段挂载、不可变摘录四态判定与 DOCX 修补 → [`CLAIM_PLACEMENT_AND_EXCERPTS.md`](CLAIM_PLACEMENT_AND_EXCERPTS.md)

---

## 一、三项日常快速核对口诀

1. **格式核对**：GB/T 7714—2015 顺序编码制连续 3 篇以上压缩为 `[2-5]`（`[J]`/`[C]`/`[EB/OL]` 半角标点）；IEEE 独立方括号 `[1], [2]`；APA 7th 文内 `(Smith, 2024a, 2024b)`、文末按第一作者姓氏字母序排列。
2. **去重防误并**：预印本 + 正式版必晋升正式版为 `kept_key` 记入 `merge_decisions`；同第一作者同年不同题名论文严禁合并，记入 `non_merge_conflicts`。
3. **挂载与纯净成稿**：新引文必落同一论断句所在段落；缺失字段写 `"unreported"` / `"n.d."`；成稿严禁附带 `Before vs After` 或 `Meta Gain` 对比段落。
