# 受控关系谓词表与四类证据强度分级（CONTROLLED_PREDICATES_AND_EVIDENCE）

---

## 一、21 个受控关系谓词（`assertion.relation`）精确语义表

| 类别 | 受控谓词 | 精确适用场景 | 典型反例与纠偏 |
|---|---|---|---|
| **变化与因果** | `increases` | 某因素使度量/指标/浓度升高（可配幅度） | 勿用 `"makes_higher"` |
| | `decreases` | 某因素使能耗/误差/活化能/表达量降低 | 勿用 `"brings_down"` |
| | `improves` | 性能/精度/稳定性提升 | 勿用 `"makes_better"` |
| | `causes` | 直接因果诱导或触发机制 | 观察性关联未证因果时改用 `correlates_with` |
| | `inhibits` | 抑制、阻断或拮抗生物/化学/信号过程 | — |
| | `requires` | 目标成立或运行所需的必要前置条件 | — |
| | `depends_on` | 性能/结果依赖于特定参数、先验或输入质量 | — |
| **对比与验证** | `outperforms` | 在同一评测集/条件下显著优于指定基线方法 | 未设对比基线时改用 `achieves` |
| | `compares_to` | 中性比较两个模型/方法/实验组（无单向碾压时） | — |
| | `supports` | 实验或统计证据支持某假设/既有理论 | — |
| | `contradicts` | 实验结果反驳既有假说、或呈现阴性/相反趋势 | — |
| **数值与失效** | `reports_value` | 陈述某实体测得的具体数值、参数或历史文献报道值 | — |
| | `achieves` | 方法/系统在某基准任务上达到特定得分/指标 | — |
| | `predicts` | 模型/生物标志物能够预测目标结局或性质 | — |
| | `fails_under` | 方法/材料在特定边界（高温/高噪声/长序列/域偏移）下失效或显著退化 | 勿把负面失效硬写成 `decreases` 掩盖局限 |
| **方法与结构** | `correlates_with` | 统计学相关性（无因果证实） | — |
| | `associated_with` | 观察性伴随/关联关系 | — |
| | `uses` | 方法/流程采用某数据集、损失函数、试剂或工具 | — |
| | `measured_on` | 在指定基准、设备或队列上完成评测/测定 | — |
| | `characterizes` | 对结构、动力学、分布或性质进行表征/建模 | — |
| | `part_of` | 模块、亚基或步骤属于更大系统/流程的组成部分 | — |

---

## 二、四类证据分级（`provenance.evidence_type`）判别准则

| `evidence_type` | 触发特征与语境 | 推荐 `confidence` | 常见误标纠偏 |
|---|---|---|---|
| `direct_measurement` | 本文实验实测数据、表格数值、消融结果、统计检验（无转引 `[N]`、无 `may/suggest`） | `high` | 必须能在原文找到对应定量/实测语句 |
| `author_claim` | 作者提出的方法架构设计、定性观察、操作协议或明确陈述的局限条件 | `medium` / `high` | 用于方法学设定与局限声明 |
| `cited_work` | 含 `[N]`、`et al.`、`previous work`、`prior studies`、`reported by` 的前人转引 | `medium` | **绝不能把前人基线成果标成 `direct_measurement`** |
| `inference` | 含 `may`、`might`、`could`、`suggests`、`indicates`、`likely` 的作者推测性解释 | `low` / `medium` | 必须保留推测语气与降级置信度 |

---

## 三、最短充分 `evidence_quote` 与空格容错对账规则

1. **最短充分（Minimal Sufficient）**：截取足以完整支撑 `(subject, relation, object, qualifiers)` 的最短连续原文句子或从句（英文 ≥ 12 字符，中文 ≥ 5 字符）。**严禁**照抄整段 200 词原文，也**严禁**自行改写同义词、删改数值或拼接不相邻片段。
2. **JATS XML / PDF 空格容错对账机制**：
   - **JATS XML 场景**：行内标签如 `<italic>Catalyst-W</italic>(450 K)` 或 `<xref ref-type="bibr">[1]</xref>` 解析后可能出现粘连或额外空格；
   - **PDF 线性化场景**：双栏/公式提取常出现 `0 . 25 eV`、`94.2 %`、`1 . 0 · 10^{20}`、连字符跨行断词 `activa- tion` 与 Unicode 连字 `ﬁ`/`ﬂ`；
   - `verify_nanopubs.py` 先修复断词连字符与 Unicode 规范化，再执行两级对账：`exact_ws`（空白规范化精确匹配）与 `whitespace_tolerant`（紧凑非空白字符序列匹配），并在输出 JSON 的 `reconciliation_summary` 字段透明统计各模式命中数，既彻底消除空格假拒绝，又严格拦截虚构摘要。

---

## 四、空格容错对账与跨语种引文边界示例（【合成示例】）

| 原文线性化形态 | 输出 `evidence_quote` | 对账判定 | 说明 |
|---|---|---|---|
| JATS XML：`<italic>Catalyst-W</italic>(450 K)` | `Catalyst-W (450 K)` | `exact_ws` PASS | XML 标签剥离后带可选空格，词序与字符一致 |
| PDF 公式：`achieved 0 . 18 eV barrier drop` | `achieved 0.18 eV barrier drop` | `whitespace_tolerant` PASS | 紧凑序列 `achieved0.18evbarrierdrop` 精确对齐 |
| PDF 跨行：`improved activa-\ntion selectivity` | `improved activation selectivity` | `exact_ws` PASS | `_preclean` 自动合并英文行尾连字符断词 |
| 中文实验：`在 450 K 下选择性提升至 94.2%` | `选择性提升至 94.2%` | `exact_ws` PASS | 满足中文最短充分长度阈值（≥ 5 字符） |
| 幻觉摘要：`Catalyst-X reached 99% yield` | `Catalyst-X reached 99% yield` | **REJECTED** | 原文为 `0.25 eV` 与 `94.2%`，无中生有必然拦截 |

