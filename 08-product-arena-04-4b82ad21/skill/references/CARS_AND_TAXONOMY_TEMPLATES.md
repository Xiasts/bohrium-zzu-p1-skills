# CARS 四步法与相关工作路线分组模板（CARS_AND_TAXONOMY_TEMPLATES）

> 本模板库提供科研论文 **Introduction（CARS 四步模型）** 与 **Related Work（主题/方法路线分组矩阵）** 的跨学科可复用结构，旨在杜绝空泛开篇与逐篇流水账，确保每条研究空白均可回溯至已引文献的共同局限。

---

## 一、CARS 四步法学术句型模板（中 / 英双语）

### 1. Move 1a — 领域与硬约束切入（Establish Territory）
**目标**：前 2 句直接交代具体研究对象、物理/计算/实验边界与核心失效机制；禁止使用 *"In recent years / With the rapid development / 近年来引起广泛关注"*。

- **英文模板**：
  - `[Domain task / physical system] requires [specific quantitative or structural property, e.g., sub-millisecond inference / bounded error in [0, 1]] under [concrete constraint, e.g., CPU-only containers / sparse labeled data].`
  - `When [challenging condition, e.g., cross-column spanning tables or out-of-distribution inputs] occurs, conventional pipelines suffer from [specific failure mechanism] [R1].`
- **中文模板**：
  - `在[具体约束，如纯 CPU 容器/低标注预算/高通量筛选]条件下，[研究任务]需要保证[具体指标或结构约束，如跨栏阅读顺序还原与 [0, 1] 置信度校准]。`
  - `然而，当输入包含[具体难点，如跨页合并表头或强耦合非线性项]时，现有流程易出现[具体失效机理] [R1]。`

### 2. Move 1b — 主线技术进展归纳（State of Play）
**目标**：按技术路线概括现有工作解决该约束的方式与适用条件，避免仅罗列作者姓名与年份。

- **英文模板**：
  - `Existing efforts broadly follow two paradigms: [Route A] approaches [R1, R3], which exploit [core assumption], and [Route B] approaches [R2, R4], which learn [mechanism] at the cost of [resource/data requirement].`
- **中文模板**：
  - `既有研究主要沿两条技术路线推进：其一为基于[核心假设]的[路线 A]方法 [R1, R3]；其二为依赖[数据/算力条件]的[路线 B]方法 [R2, R4]。`

### 3. Move 2 — 因果研究空白推导（Establish Niche）
**目标**：从 `related_work_groups` 的 `shared_limitations` 因果推导出具体空白，并显式绑定 `derived_from_refs`。

- **因果连接句式**：
  - `Because [Route A] relies on [assumption X] [R1] while [Route B] requires [resource Y] [R2], neither paradigm resolves [specific scenario Z] under [target constraint].`
  - `Consequently, a concrete gap persists: [precise unaddressed capability], leaving [observable bottleneck] unresolved [R1, R2].`
  - `由于[路线 A]受限于[假设 X] [R1]，而[路线 B]难以满足[预算/边界条件 Y] [R2]，二者均未能在[目标场景 Z]下同时兼顾[双重要求]，由此形成本文聚焦的研究空白。`
- **缺文献兜底**：若当前背景陈述缺少真实文献支持，立即在空白出处标 `[NEED_AUTHOR_CITATION]` 并记录至 `uncertainty`，严禁编造 `[R99]`。

### 4. Move 3 — 填补方案与贡献锚定（Occupy Niche）
**目标**：精准回应 Move 2 的每条空白，并与 `contributions`、`evidence_table` 一一对应。

- **模板**：
  - `To bridge this gap, we introduce [Method/Module], which [core mechanism addressing gap G1]. Specifically, our contributions are summarized as follows:`
  - **带实证条目**：`We propose [mechanism], achieving [metric/outcome] under [exact experimental condition] (backed by [E1]).`
  - **薄案例缺实证条目**：`We design [mechanism] to address [gap G1] [AUTHOR CHECK: confirm quantitative metric and dataset split].`

---

## 二、跨学科相关工作分组矩阵模板（≥2 条路线 × 统一维度）

写作前先在草稿纸或 `/app/work/` 中填好如下三维横比表，再展开为连贯段落：

### 示例模板 A：计算方法 / 算法与系统类
| 统一对比维度 | 路线 1：规则 / 解析启发式方法 | 路线 2：端到端大模型 / 深度神经方法 | 本文定位（Bridge） |
|---|---|---|---|
| **核心假设 (`core_assumption`)** | 局部几何或结构规律显式可微/可列举 | 大规模配对数据隐式覆盖目标分布 | 结合轻量结构约束与局部判别 |
| **算力与数据前提 (`regime`)** | 纯 CPU 毫秒级，零训练样本 | 高显存 GPU，需大量标注微调 | 单核 CPU 可复现，仅需小规模校验 |
| **主要失效边界 (`shared_limitations`)** | 跨栏/非规则例外触发级联错序 | 长上下文推理延迟高且缺少可解释锚点 | 保留局部置信度回溯，缺实证处显式标注 |
| **代表文献 (`ref_ids`)** | `[R1, R3]` | `[R2, R4]` | `[E1]`（或 `[AUTHOR CHECK]`） |

### 示例模板 B：实验科学 / 材料、化学与生物医学类
| 统一对比维度 | 路线 1：传统合成 / 经验筛选路线 | 路线 2：高通量计算 / 数据驱动筛选 | 本文定位（Bridge） |
|---|---|---|---|
| **作用机理 / 建模尺度** | 宏观反应条件或单一配体调控 | 原子级描述符或表征空间映射 | 机理约束与实验条件联合校核 |
| **实验条件与成本** | 需多轮湿实验试错，周期长 | 依赖预计算基准集与近似泛函 | 聚焦目标温压窗口，保留未测条件边界 |
| **共同局限 (`shared_limitations`)** | 溶剂/湿度跨体系迁移稳定性不足 | 计算预测与实际产率/毒性存在偏差 | 仅报告实测覆盖区间，未验证体系标 `[AUTHOR CHECK]` |

---

## 三、段落衔接与转折词检查表

- **避免逐篇罗列信号**：同一段内不得连续 3 句以 `"Author A [R1] proposed... Author B [R2] proposed... Author C [R3] proposed..."` 开头。
- **推荐路线内聚合句型**：
  - 共性归纳：`Both [R1] and [R3] adopt [shared design], which excels when [condition] yet degrades when [shared limitation].`
  - 路线对比：`In contrast to [Route A] [R1, R3], [Route B] methods [R2, R4] relax [assumption], trading [advantage] for [cost].`
  - 冲突并列（当文献结论矛盾时）：`While [R1] reports gains on [Dataset A], [R2] observes degradation under [Condition B], highlighting sensitivity to [factor].`

---

## 四、中英文高频学术连接与限定强度词表（防夸大与防绝对化）

| 写作场景 | 推荐英文表达（严谨可核验） | 推荐中文表达（客观学术体裁） | 禁用绝对化/套话词 |
|---|---|---|---|
| **引出约束** | `under [budget/regime] constraints`, `bounded within [0, 1]` | `在[给定算力/工况]约束下`、`处于 [0, 1] 置信区间内` | `in recent years`, `nowadays`, `众所周知` |
| **路线归类** | `fall into two methodological lines`, `broadly divide into` | `主要沿两条技术路线演进`、`可归纳为两类范式` | `Zhang did A; Wang did B`（纯罗列） |
| **指出共同局限** | `share a common bottleneck when...`, `degrade under...` | `在[特定边界]下存在共性瓶颈`、`跨场景泛化仍受限于...` | `completely fail`, `useless`, `毫无价值` |
| **因果推导空白** | `Consequently, a gap persists between...`, `leave unresolved` | `由此导致……之间仍存在方法空白`、`尚缺乏兼顾……的方案` | `nobody has ever studied`, `首次彻底解决` |
| **限定贡献范围** | `within the tested split`, `subject to [condition] ([E1])` | `在本文验证集与限定工况下`、`实测见 [E1]` | `universally outperforms`, `完美解决所有问题` |
