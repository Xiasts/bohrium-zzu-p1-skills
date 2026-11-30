# 原子断言拆解正反例与关系词表指南（NANOPUB_DECOMPOSITION_GUIDE）

> 说明：提供复合科研句拆解示例、证据分级判断标准及受控关系谓词速查。

---

## 一、复合句 → 多条原子断言拆解正反例（【示例】）

**原句**：*"At 450 K under N2 flow, Catalyst-X reduces activation energy by 0.25 eV and improves selectivity to 94.2% [1]. Previous work reported 81.0% selectivity using Catalyst-Y [2]."*

- **错误拆法（塞成 1 条大杂烩）**：`subject="Catalyst-X", relation="makes_better", object="activation energy and selectivity"`（无法机器检索判断真伪，且混入引用文献 `[2]`）。
- **正确拆法（拆为 3 条原子断言）**：
  1. `(Catalyst-X, decreases, "activation energy by 0.25 eV", qualifiers="At 450 K under N2 flow", evidence_type="direct_measurement")`
  2. `(Catalyst-X, improves, "selectivity to 94.2%", qualifiers="At 450 K under N2 flow", evidence_type="direct_measurement")`
  3. `(Catalyst-Y, reports_value, "81.0% selectivity", qualifiers="cited prior work [2]", evidence_type="cited_work")`

---

## 二、证据强度四分类判别准则

| `evidence_type` | 触发特征 | 推荐 `confidence` |
|---|---|---|
| `direct_measurement` | 正文实测数据、图表数值、消融实验结果（无推测词、非转引 `[N]`） | `high` |
| `author_claim` | 作者基于设计/观察提出机制描述或结论主张 | `medium` / `high` |
| `cited_work` | 含 `[N]`、`et al.`、`previous work` 等明显引用前人发现 | `medium`（注明转引） |
| `inference` | 含 `may / suggest / indicate / 可能 / 推测` 等间接推论 | `low` / `medium` |
