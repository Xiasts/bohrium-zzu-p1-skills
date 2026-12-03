# 学术润色体裁规范、术语治理与中式英语替换指南

本参考文件提供可直接复用的学术语言润色标准、语域对照规则、限定强度守恒阶梯与术语表规范，适用于期刊论文、学位论文、基金申请书、审稿回复与中英文摘要。

---

## 一、五类目标体裁与语域规范（Register Matrix）

| 目标体裁 | 人称与时态约定 | 句法风格偏好 | 禁用表达（必须消除） |
|---|---|---|---|
| **英文期刊全文** (`journal_manuscript`) | Methods 用一般过去时、公认结论用现在时；客体主语优先 | 精确紧凑、避免主观宣传副词 | `very good`, `obviously`, `amazing`, `a lot of`, `revolutionary` |
| **英文摘要** (`abstract`) | 背景/结论用现在时，研究设计与实测结果用过去时 | 4 要素浓缩（目的→方法→量化结果→谨慎意义） | 长定语堆砌、未展开的非标准缩写、夸大临床/工程泛化 |
| **基金申请书** (`grant_proposal`) | 拟开展工作用未来时/主动预期，前期基础用过去/现在时 | 问题驱动、边界清晰、突出科学痛点与验证指标 | 空泛铺垫 (`with the rapid development`)、口号式结论 |
| **审稿回复** (`rebuttal`) | 对审稿人用礼貌客观第二/第一人称复数 (`We thank...`) | 先给明确结论与改稿行号，再附实证或机制解释 | 防御性情绪词、空头承诺不标改动位置 |
| **中文核心/学位论文** | 避免欧化长定语与重复主语；因果连接严谨 | 动宾清晰、主次分明、专业术语前后严格唯一 | 机器直译腔、口语副词 (`非常好的`, `显而易见`) |

---

## 二、常见中式英语与冗余腔调最小编辑模式（Chinglish → Academic）

| 常见原句模式 | 问题类型 | 推荐最小学术改写 |
|---|---|---|
| `With the rapid development of X, ...` | 空洞套话 | 直接陈述具体问题或研究约束：`Accurate modeling of X requires...` |
| `In recent years, more and more researchers focus on...` | 冗余+口语 `more and more` | `Increasing attention has centered on [specific challenge in X]...` 或删去直接入题 |
| `X plays an important role in Y.` | 信息量过低 | 写明具体机制：`X governs / regulates / dominates Y [under condition C].` |
| `According to the above analysis, we can draw a conclusion that...` | 翻译腔+赘余 | `These results indicate that...` / `Collectively, these findings suggest...` |
| `can be able to` / `in order to achieve the purpose of` | 语法冗余 | `can` / `to` |
| `make a great contribution to` | 宣传化措辞 | `contributes substantially to` / 改写为可量化提升 |
| `how to solve this problem is very important` | 主语谓语错配 | `Addressing this limitation remains critical for...` |
| `has been proved to be`（但原文是探索性结论） | 过度拔高限定强度 | `has been suggested to` / `appears to` |

---

## 三、三阶认知限定强度守恒准则（Epistemic Qualifier Conservation）

1. **强实证级**（仅原文已给出统计显著性或严格数学证明时可用）：`demonstrates`, `establishes`, `confirms`
2. **中度推断级**（常规实测支持，不可随便升格为证明）：`indicates`, `suggests`, `supports`, `shows`
3. **谨慎探索级**（原文含 `may / might / could / partially / appears to / preliminary` 等，润色后**必须保留同等保守级别**）：`may`, `might`, `appears to`, `tends to`, `under the tested conditions`
- **精简原则**：允许合并连续叠词（如 `may possibly suggest that` → `suggests that` 或 `may indicate that`），但**严禁**将谨慎限定升级为 `proves / definitively / always / guarantees`。

---

## 四、术语表与全篇一致性检查清单

1. **术语锁 Schema**（写入 `result.json -> glossary`）：
   ```json
   [
     {
       "preferred": "graph neural network",
       "disallowed_variants": ["graph net", "GNN network", "graph-neural-net"],
       "first_occurrence_form": "graph neural network (GNN)",
       "note": "Abstract 与 Introduction 首现时展开全称，正文其余部分仅用 GNN 或保持一致"
     }
   ]
   ```
2. **缩写首次定义**：若缩写不在通用单位/常识词表（如 `MAE`, `RMSE`, `GPU`, `NMR`）中，必须在正文首次出现处检查 `"Full Name (ACRONYM)"` 是否完备。
3. **拼写与连字符**：统一全文采用美式（`optimize`, `modeling`, `behavior`, `center`）或英式（`optimise`, `modelling`, `behaviour`, `centre`），并统一复合形容词连字符（`real-time`, `end-to-end`, `state-of-the-art`）。
4. **LaTeX / 公式 / 引用保护**：保留 `$...$`、`\cite{}`、`\ref{}` 及 `[N]` 编号原样；允许将 `"12.5 %"` 规范为 `"12.5%"` 排版空格，但严禁更改数字、单位、公式与图表编号（尤须防 `Fig. 1 ↔ Table 1` 错位）。
