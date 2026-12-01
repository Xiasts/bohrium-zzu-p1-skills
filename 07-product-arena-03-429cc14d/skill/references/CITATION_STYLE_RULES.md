# 引文格式细则与去重判定矩阵（CITATION_STYLE_RULES）

> 适用范围：`gbt7714`、`ieee`、`vancouver`、`apa`（APA 7th）、`chicago`、`harvard`、`bibtex`，以及 Formal-First 去重与同作者冲突防误并规则。

---

## 一、主流引文格式规范（【合成示例】）

### 1. GB/T 7714—2015（顺序编码制，中文默认）
- **文内标注**：上标或平齐方括号 `[1]`；两篇 `[1, 2]`；三篇及以上连续压缩为 `[2-5]`；不连续 `[1, 4, 7]`。
- **类型代码**：期刊 `[J]` / 会议 `[C]` / 专著 `[M]` / 学位论文 `[D]` / 报告 `[R]` / 标准 `[S]` / 专利 `[P]` / 预印本或电子资源 `[EB/OL]`。
- **作者署名**：3 人及以内全列；4 人及以上保留前 3 人，中文加 `，等`，英文加 `, et al`。采用半角标点（`.` `,` `:` `()`），句尾不加多余 `。`。
- **示例**：`[1] Smith A, Zhang W. Layout-aware parsing of scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.`

### 2. IEEE / Vancouver（顺序编码制）
- **IEEE**：文内独立方括号置于句末标点前（`... accuracy [1], [2].`）；条目格式 `[1] A. Smith and W. Zhang, "Title," Journal, vol. 12, no. 3, pp. 101-115, 2024, doi: 10.1000/xxx.`。
- **Vancouver**：文内 `[1]` / `[1-3]`，文末不加 `[J]` 类型标识。

### 3. APA 7th / Chicago / Harvard（著者—出版年制）
- **文内标注**：1 作者 `(Smith, 2024)`；2 作者 `(Smith & Zhang, 2024)`；3+ 作者 `(Smith et al., 2024)`；叙事引用 `Smith and Zhang (2024)`；同作者同年多篇自动消歧 `(Smith, 2024a, 2024b)`；多篇按一作姓氏字母序分号隔开 `(Lee, 2025; Smith & Zhang, 2024)`。
- **文末排序**：按**第一作者姓氏字母序 → 年份 → 题名**排序，无编号；DOI 使用 `https://doi.org/10.xxxx/...`（缺失不补造）。

---

## 二、多格式字段映射与缺失处理

| 逻辑字段 | BibTeX | RIS | EndNote (`.enw`) | RefWorks / NoteExpress | 缺失处置 |
|---|---|---|---|---|---|
| 文献类型 | `@article`/`@inproceedings` | `TY - JOUR/CONF` | `%0 Journal Article` | `RT Journal Article` | 不编造，按上下文或标 `uncertainty` |
| 作者 | `author` (`and` 分隔) | `AU` / `A1` | `%A` | `A1` / `AU` | 写 `"Unknown"` 并提示确认 |
| 题名 | `title` | `TI` / `T1` | `%T` | `T1` / `TI` | 不可缺省猜补 |
| 刊名/会议 | `journal`/`booktitle` | `JO`/`JF`/`T2` | `%J`/`%B` | `JF`/`JO` | 写 `"unreported"` |
| 年/卷/期/页 | `year`/`volume`/`number`/`pages` | `PY`/`VL`/`IS`/`SP`+`EP` | `%D`/`%V`/`%N`/`%P` | `YR`/`VO`/`IS`/`SP`+`OP` | 年缺用 `"n.d."`；卷期页严禁脑补 |
| DOI | `doi` | `DO` | `%R` | `DO` | **严禁靠记忆补全 DOI** |

---

## 三、Formal-First 去重与冲突防误并矩阵

| 场景 | 判据 | 处理决策 | 记录字段 |
|---|---|---|---|
| **预印本（arXiv/bioRxiv/SSRN）+ 期刊/会议正式版**（无论谁排在前） | 同标准化 DOI 或 `title_sim >= 0.88` 且一作姓氏一致 | **合并；正式版晋升为 `kept_key`**，从预印本回填缺失字段 | `merge_decisions` |
| **不同数据库导出同篇期刊文**（BibTeX + RIS / CNKI） | 同标准化 DOI 或高相似题名+同一作 | **合并**；保留卷期页码更完整者 | `merge_decisions` |
| **同第一作者、同年份但不同题名论文** | `surname` 同、`year` 同、`title_sim < 0.70`（或 Part I/II、不同数据集） | **严禁合并**；独立保留（APA 加 `2024a/2024b`） | `non_merge_conflicts` |
| **无 DOI 的中英文互译条目** | 仅作者年份页码疑似对应 | **保守处理**：页码+卷期+年一致才建议并在 `uncertainty` 明示，否则拆分 | `non_merge_conflicts` |
| **同名不同人作者** | 题名、年份或合著者均不同 | **严禁合并** | — |
