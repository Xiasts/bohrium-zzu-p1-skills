# 原子断言拆解、三轴覆盖与条件守恒规范（ATOMIC_ASSERTION_RULES）

构建高质量 Nanopublication 的核心不是“把段落缩写成几句话”，而是将论文所有可证伪科学命题无损拆解为**机器可索引、条件完备、证据可核验的原子命题**。

---

## 一、覆盖优先（`coverage-first`）三轴必查清单

仅抽取“正面实验指标提升”会导致严重覆盖残缺；每篇论文必须主动检查并覆盖以下三轴：

1. **定量结论（`quantitative`）**：
   - 性能数值、准确率/F1/BLEU/AUC/RMSE、统计显著性（`p < 0.05`）、置信区间、消融增减幅度（`+3.2%`, `-0.25 eV`）、样本量 `n` 与速率常数。
   - **多指标/多数据集并列必拆**：若句中同时给出多个数据集、多个指标或多种条件下的数据，逐一拆成独立 Nanopublication（不可把 `94.2% selectivity and 0.25 eV barrier drop` 塞入同一 `object`）。
   - **表格数值同步抽取**：若论文关键数值出现在主结果表或消融表中，应结合表格所在上下文与对应说明句拆为独立原子断言。
2. **方法学发现（`methodological`）**：
   - 采用的核心算法/架构/反应协议、训练/评测数据集、对比基线、关键超参数设置或消融组件作用（常用关系：`uses`, `measured_on`, `compares_to`, `characterizes`, `depends_on`, `part_of`）。
   - 例：`"We evaluate Model-X on Dataset-B under 5-fold cross-validation"` → `(Model-X, measured_on, "Dataset-B", qualifiers="under 5-fold cross-validation")`。
3. **局限与负面结果（`limitation_or_negative`）**：
   - 性能退化或失效温度/噪声/规模边界（`fails_under`）、与先前理论或预期相反的阴性结果（`contradicts`）、无显著差异（`no significant difference`）、计算开销或样本偏差。
   - **不得为了“正面叙事”而忽略 Limitations / Discussion 段落中的负面结论与适用条件**。

---

## 二、多学科复合句拆分正反例（【合成示例】）

| 领域与原句 | 错误拆法（严禁） | 正确原子拆法 |
|---|---|---|
| **催化/材料**：`"At 450 K under N2 flow, Catalyst-X reduces Ea by 0.25 eV and improves selectivity to 94.2%."` | 合并成 1 条：`object="Ea and selectivity"` | ① `(Catalyst-X, decreases, "activation energy by 0.25 eV", qualifiers="450 K, N2 flow")`；② `(Catalyst-X, improves, "selectivity to 94.2%", qualifiers="450 K, N2 flow")` |
| **生物医学**：`"Drug-M inhibited tumor growth by 42% in mice (n=24, p=0.003), but failed to extend survival in KRAS-mutant cohorts."` | 只摘 42% 抑瘤率，丢弃阴性亚组 | ① `(Drug-M, inhibits, "tumor growth by 42%", qualifiers="mice, n=24, p=0.003")`；② `(Drug-M, fails_under, "KRAS-mutant cohorts (no survival extension)", qualifiers="clinical/animal subgroup")` |
| **机器学习**：`"Model-A outperforms Model-B on clean speech (WER 3.1% vs 4.8%), whereas Smith et al. reported 5.2% [2]."` | 混为 1 条或将 `[2]` 标为 `direct_measurement` | ① `(Model-A, outperforms, "Model-B", qualifiers="clean speech; WER 3.1% vs 4.8%", evidence_type="direct_measurement")`；② `(Smith et al. [2], reports_value, "5.2% WER", evidence_type="cited_work")` |
| **计算成本与消融**：`"Removing Module-R reduces memory by 30% while degrading F1 from 88.4 to 82.1."` | 用一条 `affects` 概括两种相反效应 | ① `(removing Module-R, decreases, "memory usage by 30%")`；② `(removing Module-R, decreases, "F1 score from 88.4 to 82.1")` |

---

## 三、原子性与 `qualifiers` 条件守恒 5 条核对线
1. **单主单谓单宾**：`subject`、`relation`、`object` 均不得出现 `"A and B"` 形式的多命题打包；
2. **条件守恒**：时间、温度、压力、催化剂、物种、人群队列、数据集切分与样本数必须锁入 `assertion.qualifiers`，严禁剥离前提后泛化为无条件结论；
3. **长度与连词告警**：`assertion.statement` 原则上控制在 ≤ 35 词（> 45 词或含 `and also / moreover / furthermore / whereas / in addition` 时必查是否仍捆绑多条断言）；
4. **结构化 `statement` 自包含**：`statement` 应是一句完整、无歧义、可独立阅读的科学陈述（包含主语、谓词、客体与关键 `qualifiers`）；
5. **冲突共存不裁决**：论文内部若因条件不同或前后实验出现结论冲突，分别建两条原子断言并以 `contradicts` 互指或保留各自 `qualifiers`，不私自折中裁决。
