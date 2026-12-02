# 引文格式、Formal-First 去重与论断挂载指南（CITATION_STYLES_AND_DEDUP_GUIDE）

---

## 一、主流引文格式规范（【合成示例】）

1. **GB/T 7714—2015（顺序编码制）**：
   - 文内标注：`[1]`、`[1, 2]`、三篇以上连续压缩 `[2-5]`；
   - 类型代码：`[J]` 期刊 / `[C]` 会议 / `[M]` 专著 / `[D]` 学位论文 / `[EB/OL]` 预印本或在线资源；
   - 作者 3 人及以内全列，4 人及以上取前 3 加 `，等` 或 `, et al`；
   - 示例：`[1] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.`
2. **IEEE / Vancouver（顺序编码制）**：
   - IEEE 文内独立方括号 `[1], [2]`；Vancouver 连续压缩 `[1-3]`、文末无 `[J]`。
3. **APA 7th / Chicago / Harvard（著者—出版年制）**：
   - 文内：`(Smith, 2024)` / `(Smith & Zhang, 2024)` / `(Smith et al., 2024)`；同作者同年消歧 `(Smith, 2024a, 2024b)`；文末按一作姓氏字母序 → 年份 → 题名排序。

---

## 二、Formal-First 去重与防误并规则

| 场景 | 判据 | 处理决策 |
|---|---|---|
| **预印本 + 正式期刊/会议版** | 同 DOI 或题名相似度 `>= 0.88` 且一作姓氏一致 | **合并；正式版晋升 `kept_key`**，从预印本回填缺失字段，写 `merge_decisions` |
| **同第一作者同年不同论文** | 姓氏相同、年份相同、`title_sim < 0.70` | **严禁合并**；各自独立保留（APA 标 `2024a/2024b`），写 `non_merge_conflicts` |

---

## 三、论断级同段挂载与不可变摘录核验

1. **同段论断挂载**：新插入引文必须紧贴支撑该论断的具体句子、落在**同一段落内**；禁止将多篇引文一股脑堆在段末 `[1-4]`，也禁止把自测实验数值错误归功于基线文献。
2. **不可变原文摘录核验（`claim_source_links`）**：
   - `supported`：对象、条件与结论在 `source_excerpts`/摘要中有直接依据，附 `evidence_locator`；
   - `weak_or_partial`：主题相关但缺少关键数值或实验条件，记入 `uncertainty`；
   - `mismatch`：结论与原文矛盾或张冠李戴，**不伪造支撑、不私自删引用**，标 `mismatch` 请作者确认；
   - `metadata_only_unverified`：仅有题名/作者元数据无摘录，诚实标注待核对原文。
3. **纯净成稿**：交付稿件绝不附带 `Before vs After` 或 `Meta Gain` 对比段落。
