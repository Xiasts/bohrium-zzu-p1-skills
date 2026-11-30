# 主流引文格式细则（CITATION_STYLE_RULES）

> 适用范围：支持 `gbt7714`（GB/T 7714—2015）、`ieee`、`apa`（APA 7th）、`chicago`、`harvard`、`vancouver` 与 `bibtex` 互转及中英文混排标点规范。

---

## 一、顺序编码制（Numeric Styles）

### 1. GB/T 7714—2015（中国国家标准，中文论文默认）
- **文内标注**：上标或平齐方括号，如 `[1]`；两篇连续 `[1, 2]`（部分期刊也作 `[1-2]`，同篇必须统一）；三篇及以上连续用短横线压缩为 `[2-5]`；不连续用半角逗号加空格 `[1, 4, 7]`。
- **常见文献类型标识代码**：
  - 期刊文章 `[J]` / 会议论文集析出文献 `[C]` / 专著 `[M]` / 学位论文 `[D]` / 报告 `[R]` / 标准 `[S]` / 专利 `[P]` / 电子公告或预印本 `[EB/OL]`。
- **作者署名**：3 人及以内全列；4 人及以上只列前 3 人，中文加 `，等`，英文加 `, et al`。
- **条目模板（【合成示例】）**：
  - 期刊：`[1] Smith A, Zhang W. Layout-aware parsing of scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001.`
  - 会议：`[2] 李华, 王强, 陈明, 等. 面向跨页表格的图神经解析方法[C]//中国文档智能学术会议论文集. 北京: 科学出版社, 2024: 45-52.`
  - 预印本：`[3] Wang Y. End-to-end table recovery[EB/OL]. arXiv:2401.00123, 2024.`
- **标点注意**：GB/T 7714—2015 统一采用**半角标点符号**（`.` `,` `:` `()`），句号后不留多余中文全角句号 `。`。

### 2. IEEE（工程与计算机顶会常用）
- **文内标注**：多篇并列逐一独立括号 `[1], [2], [3]`（范围可写 `[1]–[3]`），**置于句末标点前**（例如 `... improved accuracy [1], [2].`）。
- **条目模板（【合成示例】）**：
  - `[1] A. Smith and W. Zhang, "Layout-aware parsing of scientific PDFs," Journal of Document AI, vol. 12, no. 3, pp. 101-115, 2024, doi: 10.1000/jdoc.2024.001.`

### 3. Vancouver（医学/生科期刊常用）
- **文内标注**：方括号或圆括号顺序编号 `[1]` / `[1-3]`，文末不加论文类型标识 `[J]`，期刊名可用标准缩写。

---

## 二、著者—出版年制（Author-Year Styles）

### 4. APA 7th Edition
- **文内括号引文**：
  - 1 位作者：`(Smith, 2024)`；2 位作者：`(Smith & Zhang, 2024)`；3 位及以上首现即用 `(Smith et al., 2024)`；
  - 文内叙事主语：*“Smith and Zhang (2024) demonstrated...”*；
  - 同作者同一年多篇：按题名排序加字母后缀 `(Smith, 2024a, 2024b)`；
  - 句内多篇按第一作者姓氏字母序以分号隔开：`(Lee, 2025; Smith & Zhang, 2024)`。
- **文末条目排序**：按**第一作者姓氏字母序 → 年份升序 → 题名首词序**（无序号，仅以字母排序）。
- **DOI 规范**：统一使用完整 URL `https://doi.org/10.xxxx/...`（绝不自造缺失的 DOI）。
- **条目模板（【合成示例】）**：
  - `Smith, A., & Zhang, W. (2024). Layout-aware parsing of scientific PDFs. Journal of Document AI, 12(3), 101-115. https://doi.org/10.1000/jdoc.2024.001`

### 5. Chicago (Author-Date) / Harvard
- 均采用文内 `(Author Year)` 或 `(Author, Year)`，文末按作者姓氏字母序；若原稿指定 `chicago` 或 `harvard`，保持与原文已有符号习惯（逗号/分号）全篇一致。

---

## 三、数据格式互转字段映射速查

| 逻辑字段 | BibTeX | RIS | EndNote (`.enw`) | RefWorks / NoteExpress | 缺失时处理 |
|---|---|---|---|---|---|
| 文献类型 | `@article` / `@inproceedings` | `TY - JOUR / CONF` | `%0 Journal Article` | `RT Journal Article` | 默认按正文语境标或记入 `uncertainty` |
| 作者 | `author` (`and` 分隔) | 多行 `AU` / `A1` | 多行 `%A` | 多行 `A1` / `AU` | 保留 `"Unknown"` 并提醒确认 |
| 题名 | `title` | `TI` / `T1` | `%T` | `T1` / `TI` | 不可用 placeholder 编造 |
| 刊名/会议 | `journal` / `booktitle` | `JO` / `JF` / `T2` | `%J` / `%B` | `JF` / `JO` | 写 `"unreported"` |
| 年份 | `year` | `PY` / `Y1` | `%D` | `YR` | 写 `"n.d."` |
| 卷/期/页 | `volume` / `number` / `pages` | `VL` / `IS` / `SP`+`EP` | `%V` / `%N` / `%P` | `VO` / `IS` / `SP`+`OP` | **严禁脑补页码或卷期** |
| DOI | `doi` | `DO` | `%R` | `DO` | **严禁靠记忆补全 DOI** |
