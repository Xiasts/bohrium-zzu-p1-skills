# 引言与相关工作高分写作与自检模板（INTRO_RELATED_WORK_GUIDE）

> 说明：本指南沉淀可直接复用的分组比较矩阵、研究空白因果推导句式、贡献实证映射模版及中英开篇去套话对照，适用于计算机、工程、材料及生命科学等学科。

---

## 一、相关工作分组比较矩阵模板

撰写 `related_work` 正文前，先按技术路线填充下表（至少 2 条路线）：

| 对比维度 | 路线 A：例·传统几何/规则方法 | 路线 B：例·端到端深度学习/VLM |
|---|---|---|
| **代表文献 (`ref_ids`)** | `[R1, R3]` | `[R2, R4]` |
| **核心假设** | 假设版面矩形对齐、空白缝隙可分 | 假设大规模监督数据覆盖目标版式 |
| **算力/硬件需求** | 纯 CPU 毫秒级，无显存依赖 | 需 GPU，长文档吞吐成本高 |
| **边界失效场景** | 跨栏图注与无边框无线表易串栏 | 小样本新领域易幻觉漏行 |
| **共同局限 (`shared_limitations`)** | 无法兼顾 CPU 轻量与复杂跨栏结构 | 成本超限且缺少区块级可回溯锚点 |

**段落织法**：每组先用 1 句总括路线思想，再用 2 句横向对比组内代表工作的差异与共同局限，最后用 1 句把不同路线的“盲区交集”引向本文方案。

---

## 二、研究空白（Research Gaps）因果推导句式

- **英文模板**：
  - *"Although [Group A] preserves [strength A] (`[R1]`), it degrades under [failure condition] due to [root mechanism]; conversely, [Group B] handles [scenario] (`[R2]`) at the cost of [constraint]. Consequently, there remains a lack of [capability] that simultaneously achieves [target 1] under [constraint 2]."*
- **中文模板**：
  - *“现有 [路线 A] 在 [前提] 下具有 [优势]（`[R1]`），但在面对 [临界条件] 时因 [原因] 而失效；[路线 B] 虽缓解了上述问题（`[R2]`），却受制于 [代价]。因此，在 [约束] 下同时兼顾 [需求 1] 与 [需求 2] 的方法仍属空白。”*

---

## 三、本文贡献与内部实证映射表（防夸大红线）

| 宣称角度 | 合格写法（绑定 `evidence_ids`） | 禁区写法（禁止） |
|---|---|---|
| **方法创新** | “提出感知跨栏图注的改进 XY-cut 分割策略，消除跨栏插图导致的栏序错乱（见方法章节 / `E1`）。” | “首次彻底解决了所有学术 PDF 排版问题。” |
| **实验性能** | “在测试集上实现 1.00 成对阅读顺序准确率，CPU 单篇耗时 0.26s（`E1`）。” | “在全部公开基准上大幅领先所有 SOTA（无对应基准数据）。” |
| **边界说明** | “未涵盖强畸变手写扫描件，该条件已列入 `uncertainty`。” | 隐瞒未测数据集与前置条件。 |

---

## 四、高频空话开篇替换对照表

| 应删除的套话 | 替换写法（直击约束） |
|---|---|
| *In recent years, X has attracted widespread attention...* | *Reliable extraction of X under [constraint Y] is essential for [downstream scientific task Z] [refs].* |
| *With the rapid development of deep learning...* | *While neural models improve [metric] on clean benchmarks [refs], their deployment in [domain environment] remains bottlenecked by [factor].* |
| *近年来，X 领域取得了快速发展并受到广泛关注……* | *在 [具体研究问题] 中，如何在 [约束条件] 下准确实现 [核心目标]，直接决定了后续 [下游分析] 的可靠性 [refs]。* |
| *Our method achieves superior performance.* | *Our method achieves [X] on [dataset/condition] (`E1`), reducing [error/cost] by [Y] relative to [baseline].* |
