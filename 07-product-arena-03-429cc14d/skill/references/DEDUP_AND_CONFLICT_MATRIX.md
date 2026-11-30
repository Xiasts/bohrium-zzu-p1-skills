# 文献去重与冲突判定矩阵（DEDUP_AND_CONFLICT_MATRIX）

> 目标：精准合并**真正重复的同一篇文献**（哪怕预印本排在前面、字段格式各异），同时**坚决拆开同名/同作者的不同文献**，做到每一项合并与保留均有可核查依据。

---

## 一、8 类高频去重与不合并场景判定表

| 编号 | 场景 | 判定判据 | 是否合并 | 优先保留谁 & 如何补全 | 记录字段 |
|---:|---|---|---:|---|---|
| **1** | **预印本（arXiv）在前 + 期刊/顶会正式版在后** | 同 DOI 或 `title_sim >= 0.88` 且一作姓氏一致 | **合并** | **正式版晋升为主记录（Formal-First）**，用预印本缺失字段补全（如有） | `merge_decisions` |
| **2** | **不同数据库导出同篇期刊文（如 WoS + CNKI / BibTeX + RIS）** | `doi` 标准化（去前缀、全小写）后严格相等 | **合并** | 保留元数据更完整条目（有卷期页码者优先），缺失字段双向回填 | `merge_decisions` |
| **3** | **连字符/副标题大小写微小差异的同题论文** | `norm(title)` 去标点后相似度 `>= 0.88` 且一作一致 | **合并** | 保留正式期刊/完整副标题条目，旧引用 key 自动重映射至 `kept_key` | `merge_decisions` |
| **4** | **同第一作者、同年份，但研究内容不同** | `surname` 相同、`year` 相同，但 `title_sim < 0.70` | **严禁合并** | 两条各自独立保留；著者-年制下自动加标 `2024a`、`2024b` | `non_merge_conflicts` |
| **5** | **同一作者的系列工作 Part I vs Part II** | 仅末尾罗马数字/编号或数据集后缀不同（内容实验不同） | **严禁合并** | 若题名差异虽小但明确出现 `Part I/II`、`Dataset A/B` 区分，保持两条 | `non_merge_conflicts` |
| **6** | **中英文互译重复条目（未共享 DOI）** | 中文译题与英文原题作者、年份、页码高度对应但无 DOI | **保守待确认** | 若页码+卷期+年份完全一致可建议合并并在 `uncertainty` 明示；否则不合并 | `non_merge_conflicts` / `uncertainty` |
| **7** | **同一团队发布的会议短文 vs 期刊扩展版（题名大改，实验增补）** | 两篇真实均在正文中因不同贡献点被分别引用 | **谨慎拆分** | 若题名差异大且在文中承载不同实验证据，保留两条并在说明中区分 | `non_merge_conflicts` |
| **8** | **同名不同人作者（如不同机构 Wei Zhang）** | 仅作者名拼音重合，题名、年份或合著者全不同 | **严禁合并** | 独立保留，严禁按姓氏单独归并 | — |

---

## 二、`merge_decisions` 与 `non_merge_conflicts` 推荐数据结构

```json
{
  "merge_decisions": [
    {
      "kept_key": "smith2024_pub",
      "merged_key": "smith2024_preprint",
      "reason": "exact_doi_match (10.1000/jdoc.2024.001); formal_version_promoted"
    }
  ],
  "non_merge_conflicts": [
    {
      "keys": ["smith2024_pub", "smith2024_other"],
      "reason": "Same author (smith) and year (2024) but distinct titles (sim=0.31); kept separate."
    }
  ]
}
```
