# 学术润色体裁规范、术语治理与 `card-lite` 总览（POLISHING_STYLE_AND_GLOSSARY_GUIDE）

本文件为总览索引；完整细则已拆分为可直查专项库：
- 60+ 中式英语与口语夸大对照表 → [`CHINGLISH_AND_HYPE_LEXICON.md`](CHINGLISH_AND_HYPE_LEXICON.md)
- 四阶限定守恒阶梯与五类硬守恒实体 → [`EPISTEMIC_AND_FACT_CONSERVATION.md`](EPISTEMIC_AND_FACT_CONSERVATION.md)
- 五类体裁模板与 IMRaD / Rebuttal 骨架 → [`GENRE_AND_REGISTER_TEMPLATES.md`](GENRE_AND_REGISTER_TEMPLATES.md)
- `card-lite` 规范与三路薄案例分流 → [`CARD_LITE_AND_ROUTING_GUIDE.md`](CARD_LITE_AND_ROUTING_GUIDE.md)

---

## 一、术语锁与缩写一致性标准（`glossary` Schema）

```json
[
  {
    "preferred": "graph neural network (GNN)",
    "disallowed_variants": ["graph net", "GNN network", "graph-neural-net"],
    "note": "First occurrence expands full name; remaining text uses GNN or full form consistently."
  }
]
```

## 二、全篇一致性 4 项硬检查
1. **缩写首次定义**：非通用缩写（不在 `MAE`, `RMSE`, `GPU`, `NMR` 等常识表中）在正文首次出现时须展开为 `Full Name (ACRONYM)`；若原文全篇未提供全称，严禁凭空猜测，标 `[AUTHOR CHECK]` 并写入 `uncertainty`。
2. **英美拼写二选一贯通**：美式（`analyze`, `behavior`, `modeling`, `optimize`）或英式（`analyse`, `behaviour`, `modelling`, `optimise`）全篇一致。
3. **复合形容词连字符统一**：`real-time`, `end-to-end`, `large-scale`, `state-of-the-art` 作前置定语时统一加连字符。
4. **纯净交付与零对比块**：`polished_text` 与 `polished_manuscript.md` 只留干净学术正文，绝不夹带对比总结或 `Meta Gain` 段。
