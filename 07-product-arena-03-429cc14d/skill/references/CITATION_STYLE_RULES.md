# 引文格式细则与多格式字段映射（CITATION_STYLE_RULES）

本文件提供 6 种主流学术引文规范（GB/T 7714—2015、IEEE、Vancouver、APA 7th、Chicago/Harvard、BibTeX）的精确标点、作者截断、排序与多库字段映射规则。

---

## 一、主流引文格式规范矩阵（【合成教学示例】）

### 1. GB/T 7714—2015（顺序编码制，中文/国内期刊默认）
- **文内标注**：上标或平齐方括号 `[1]`；两篇 `[1, 2]`；三篇及以上连续压缩 `[2-5]`；混合 `[1, 3-5, 8]`。
- **文献类型标识**：期刊 `[J]` / 会议录 `[C]` / 专著 `[M]` / 学位论文 `[D]` / 报告 `[R]` / 标准 `[S]` / 专利 `[P]` / 电子资源或预印本 `[EB/OL]`。
- **作者规则**：3 人及以内全列；4 人及以上保留前 3 人，中文加 `，等`，英文加 `, et al`；统一半角标点（`.` `,` `:` `()`），条末不加中文句号 `。`。
- **标准示例**：
  `[1] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.`

### 2. IEEE & Vancouver（顺序编码制）
- **IEEE**：文内独立方括号置于句末标点前（`... accuracy [1], [2].`）；条目格式：
  `[1] A. Smith and W. Zhang, "Layout-Aware Parsing of Scientific PDFs," Journal of Document AI, vol. 12, no. 3, pp. 101-115, 2024, doi: 10.1000/jdoc.2024.001.`
- **Vancouver**：文内连续压缩 `[1-3]`；文末不加 `[J]` 等类型标识。

### 3. APA 7th / Chicago / Harvard（著者—出版年制）
- **文内标注**：
  - 单作者：`(Smith, 2024)` / 叙事 `Smith (2024)`
  - 双作者：`(Smith & Zhang, 2024)` / 叙事 `Smith and Zhang (2024)`
  - 3+ 作者：`(Smith et al., 2024)`
  - 同第一作者同年多篇消歧：`(Smith, 2024a, 2024b)`
  - 多篇并列按第一作者姓氏字母序分号隔开：`(Lee, 2025; Smith & Zhang, 2024)`
- **文末列表排序**：按**第一作者姓氏字母序 → 年份 → 题名**升序排列，无编号；DOI 用完整 URL `https://doi.org/10.xxxx/...`（缺失不补造）。

---

## 二、多格式文献库字段映射与缺失处理

| 逻辑字段 | BibTeX | RIS | EndNote (`.enw`) | RefWorks / NoteExpress | CSV 列名 | 缺失处置（绝不编造） |
|---|---|---|---|---|---|---|
| 文献类型 | `@article` / `@inproceedings` | `TY - JOUR` / `CONF` | `%0 Journal Article` | `RT Journal Article` | `entry_type` / `type` | 保持未知或按现有上下文标注 |
| 作者 | `author` (`and` 分隔) | `AU` / `A1` | `%A` | `A1` / `AU` | `author` / `authors` | 写 `"Unknown"` 并记 `uncertainty` |
| 题名 | `title`（保大括号专名） | `TI` / `T1` | `%T` | `T1` / `TI` | `title` | 不可缺省猜补 |
| 刊名/会议 | `journal` / `booktitle` | `JO` / `JF` / `T2` | `%J` / `%B` | `JF` / `JO` | `venue` / `journal` | 写 `"Unreported Venue"` 或 `"unreported"` |
| 年份 | `year` | `PY` / `Y1` | `%D` | `YR` | `year` | 写 `"n.d."` 并记 `uncertainty` |
| 卷 / 期 / 页 | `volume` / `number` / `pages` | `VL` / `IS` / `SP`+`EP` | `%V` / `%N` / `%P` | `VO` / `IS` / `SP`+`OP` | `volume` / `issue` / `pages` | 缺失字段留空，严禁靠记忆补全 |
| DOI | `doi` | `DO` | `%R` | `DO` | `doi` | 写 `"unreported"`，**严禁脑补 DOI** |

---

## 三、Formal-First 去重与冲突消歧判定矩阵

| 场景 | 判据 | 处理决策 | 必须记录位置 |
|---|---|---|---|
| **预印本（arXiv/bioRxiv/SSRN）+ 期刊/会议正式版**（无论谁排在前） | 同标准化 DOI 或 `title_sim >= 0.88` 且一作姓氏一致 | **合并；正式版晋升为 `kept_key`**，从预印本回填缺失字段 | `merge_decisions` |
| **跨库同篇重复导出**（BibTeX + RIS / CNKI `.enw`） | 同标准化 DOI 或高相似题名 + 同一作 | **合并**；保留卷期页码更完整者 | `merge_decisions` |
| **同第一作者、同年份但不同题名论文** | `surname` 同、`year` 同、`title_sim < 0.70` | **严禁合并**；各自独立保留（APA 加 `2024a/2024b`） | `non_merge_conflicts` |
| **无 DOI 的疑似中英互译条目** | 仅作者年份接近但无明确 DOI/卷期对应 | **保守拆分**，写入 `non_merge_conflicts` 与 `uncertainty` 请作者确认 | `non_merge_conflicts` + `uncertainty` |
