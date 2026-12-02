# 原子断言拆解与三轴覆盖指南

- **示例原句**：*"We train Catalyst-X on Bench-2025 under 450 K N2 flow. Catalyst-X reduces activation energy by 0.25 eV and improves selectivity to 94.2% [1], though performance degrades above 600 K due to sintering. Previous work reported 81.0% selectivity using Catalyst-Y [2]."*
- **正确拆法（覆盖三轴 + 分离三图谱）**：
  1. `methodological`：`(Catalyst-X, measured_on, "Bench-2025", qualifiers="at 450 K under N2 flow", evidence_type="author_claim")`
  2. `quantitative`：`(Catalyst-X, decreases, "activation energy by 0.25 eV", qualifiers="at 450 K under N2 flow", evidence_type="direct_measurement")`
  3. `quantitative`：`(Catalyst-X, improves, "selectivity to 94.2%", qualifiers="at 450 K under N2 flow", evidence_type="direct_measurement")`
  4. `limitation_or_negative`：`(Catalyst-X, fails_under, "temperatures above 600 K due to sintering", qualifiers="thermal limit", evidence_type="author_claim")`
  5. `cited_work`：`(Catalyst-Y, reports_value, "81.0% selectivity", qualifiers="cited prior work [2]", evidence_type="cited_work")`

| `evidence_type` | 触发特征 | 推荐 `confidence` |
|---|---|---|
| `direct_measurement` | 正文实测数据、图表数值、消融结果 | `high` |
| `author_claim` | 实验协议、方法设计、机制归因或明确局限 | `medium` / `high` |
| `cited_work` | 含 `[N]`、`et al.`、`previous work` 转引 | `medium` |
| `inference` | 含 `may / suggest / indicate` 推论 | `low` / `medium` |
