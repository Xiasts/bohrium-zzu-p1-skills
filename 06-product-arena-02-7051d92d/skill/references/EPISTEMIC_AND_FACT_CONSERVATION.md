# 认知限定强度与文档级事实守恒准则（EPISTEMIC_AND_FACT_CONSERVATION）

学术润色最严重的扣分项不是语法小瑕疵，而是**改变数值/单位/引用/图表编号**或**擅自拔高作者原本谨慎的科学结论**。本文件定义可重算（recomputable）的守恒边界，与 `polish_auditor.py verify-claim` 规则一一对齐。

---

## 一、五类硬守恒实体（100% 零失真）

1. **数值与百分比（Numbers & `%`）**：
   - 所有整数、小数、科学计数法（`1.2e-4`）、区间（`[0, 1]`、`10–20`）、p 值（`p < 0.05`）、倍比（`2.3x`）必须与原稿完全一致；
   - **唯一允许的排版修正常态**：修正明显空格/转义笔误（如 `12.5 %` → `12.5%`、`12.5 \%` → `12.5%`），不得四舍五入（`14.5%` 绝不可改为 `15%`）。
2. **物理与工程单位（Units）**：
   - `K` ↔ `°C`、`ms` ↔ `s`、`GB` ↔ `MB`、`eV` ↔ `keV`、`mmol` ↔ `mol`、`Hz` ↔ `kHz` 等单位严禁更换或丢弃；
   - 例：`300 K` 润色后仍须为 `300 K`，绝不可改为 `300 C` 或 `room temperature`。
3. **引文标注（Citations）**：
   - 保留全部 `[1]`、`[1, 2]`、`[2-5]` 及 `\cite{}` / `\citep{}` / `\citet{}`，**禁止擅自删引用或脑补新引用编号**；
   - 若将两句合并为一句或将长句拆为两句，对应的引文必须随其支撑的论断子句一同迁移，全篇引文多重集保持守恒。
4. **图表与公式编号（`Fig. N` / `Table N` / `Eq. (N)` / `$...$`）**：
   - `Fig. 1`、`Figure 2`、`Table 3`、`Eq. (4)` 等编号与类别严禁互换（绝不可把 `Fig. 1` 写成 `Table 1`）；
   - `$...$`、`$$...$$`、`\begin{equation}...\end{equation}` 内部数学符号、上下标与变量名一字不动。
5. **代码标识符与专有模型名**：
   - 行内代码 `` `batch_size` ``、超参名、数据集与基线名称保持原拼写与大小写。

---

## 二、四阶认知限定强度守恒阶梯（Epistemic Qualifier Ladder）

润色时先识别原句所在层级，**只允许同级替换或合并冗余叠词，严禁跨级升格**：

| 级别 | 典型英文信号词 | 典型中文信号词 | 润色允许动作 | 严禁违规操作 |
|---|---|---|---|---|
| **Tier 1 · 强证明级** | `proves`, `establishes`, `guarantees`, `definitively` | 证明、确立、必然导致 | 仅当原文已有严格定理或统计学证明时保留 | 不可把 Tier 3/4 结论升格到此级 |
| **Tier 2 · 实证支持级** | `demonstrates`, `shows`, `confirms`, `reveals` | 表明、显示、证实 | 可微调词形（如 `show that` → `demonstrate that`） | 不可删去前置限定条件（如 `under condition X`） |
| **Tier 3 · 谨慎推断级** | `suggests`, `indicates`, `implies`, `supports` | 提示、意味着、支持 | 同级优化句法；允许精简叠词 `may possibly suggest` → `suggests` 或 `may indicate` | **禁止**改为 `proves / confirms / definitively shows` |
| **Tier 4 · 探索/条件限定级** | `may`, `might`, `could`, `appears to`, `tends to`, `partially`, `under these conditions`, `likely` | 可能、或许、倾向于、在一定程度上、初步表明、尚需验证 | **必须保留至少一个同等保守限定词及实验条件边界** | **严禁剥光全部限定词**（如 `may reduce` → `reduces` 即违规） |

---

## 三、常见守恒陷阱与正反对照

- **陷阱 A（叠词精简 vs 剥光限定）**：
  - 原句：`These results may possibly suggest a 12.5 % drop under these conditions.`
  - 合法：`These results suggest a 12.5% drop under these conditions.`（或 `These results may indicate a 12.5% drop under these conditions.`）
  - 违规：`These results prove a 12.5% drop.`（剥光限定 + 丢条件 + 加过断言 `prove`）
- **陷阱 B（句式拆分迁移）**：
  - 原句：`Our model achieves 92.4% accuracy at 300 K [1], and it may reduce latency by 12 ms [2].`
  - 合法拆分：`Our model achieves 92.4% accuracy at 300 K [1]. Furthermore, it may reduce latency by 12 ms [2].`
  - 说明：`verify-claim` 在全篇文档级统计数值、单位、引文与限定，拆并句完全守恒，不会误报。
- **陷阱 C（原稿自带物理/数据矛盾）**：
  - 若摘要写 `14.5%` 而正文写 `15.4%`，**绝不擅自把其中之一改成一致**；保留两处原数并在 `uncertainty` 标出冲突待作者核对。
