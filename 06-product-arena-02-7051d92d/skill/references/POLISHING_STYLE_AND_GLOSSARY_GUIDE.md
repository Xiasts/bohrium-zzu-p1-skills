# 学术润色体裁规范、术语治理与 `card-lite` 指南

本手册提供学术语言润色标准、体裁矩阵、中式英语最小改写模式、`card-lite` 3 卡片示范及文档级守恒清单。

---

## 一、五类目标体裁与语域规范（Register Matrix）

| 目标体裁 | 人称与时态约定 | 句法风格偏好 | 禁用表达（必须消除） |
|---|---|---|---|
| **英文期刊全文** (`journal_manuscript`) | Methods 用一般过去时、公认结论用现在时；客体主语优先 | 精确紧凑、避免主观宣传副词 | `very good`, `obviously`, `amazing`, `a lot of`, `revolutionary` |
| **英文摘要** (`abstract`) | 背景/结论用现在时，设计与实测结果用过去时 | 4 要素浓缩（目的→方法→量化结果→谨慎意义） | 长定语堆砌、未定义缩写、过度泛化 |
| **基金申请书** (`grant_proposal`) | 拟开展工作用未来时/主动预期，基础用过去/现在时 | 问题驱动、边界清晰、突出科学痛点 | 空泛铺垫 (`with the rapid development`)、口号结论 |
| **审稿回复** (`rebuttal`) | 礼貌客观 (`We thank the reviewer...`) | **原样保留审稿人引文**；作者段先结论+行号再给实证 | 防御性情绪词、空头承诺不标改动位置 |
| **中文核心/学位论文** | 避免欧化长定语与重复主语；因果严谨 | 动宾清晰、专业术语前后唯一 | 机器直译腔、口语词 (`非常好的`, `显而易见`) |

---

## 二、常见中式英语与冗余腔调最小编辑模式

| 常见原句模式 | 问题类型 | 推荐最小学术改写 |
|---|---|---|
| `With the rapid development of X, ...` | 空洞套话 | 直接入题：`Accurate modeling of X requires...` |
| `In recent years, more and more researchers focus on...` | 冗余+口语 `more and more` | `Increasing attention has centered on [specific challenge]...` |
| `X plays an important role in Y.` | 信息量过低 | 写明具体机制：`X governs / regulates Y [under condition C].` |
| `According to the above analysis, we can draw a conclusion that...` | 翻译腔+赘余 | `These results indicate that...` / `Collectively, these findings suggest...` |
| `can be able to` / `in order to achieve the purpose of` | 语法冗余 | `can` / `to` |
| `make a great contribution to` | 宣传化措辞 | `contributes substantially to` / 写明可量化提升 |

---

## 三、三阶认知限定强度守恒准则

1. **强实证级**（仅原文已给出统计显著性或严格证明时可用）：`demonstrates`, `establishes`, `confirms`
2. **中度推断级**（常规实测支持，不可升格为证明）：`indicates`, `suggests`, `supports`, `shows`
3. **谨慎探索级**（原文含 `may / might / could / partially / appears to`，润色后**必须保留同等保守级别**）：`may`, `might`, `appears to`, `tends to`, `under the tested conditions`
- 允许精简纯语义叠词（`may possibly suggest` → `suggests`），**严禁**升格为 `proves / definitively / always / guarantees`。

---

## 四、`card-lite` 规范（示范 3 张卡片；生产只记实质改稿）

1. **长稿节省预算原则**：正式交付无需为未改动或仅调标点冠词的句子逐句写 JSON 卡片；仅记录实质改稿（术语统一、去中式英语、限定修正、句式拆并）或关键改稿摘要即可。
2. **标准 3 卡片示范**：
   - **卡片 1（术语+去套话）**：`sent_id: "C001"`, `edit_type: "chinglish+terminology"`, `original -> revised`, `rationale: "Removed opening cliché, unified 'graph net'->'graph neural network', preserved 14.5% and [1]."`
   - **卡片 2（语法+语域+拆句）**：`sent_id: "C002"`, `edit_type: "grammar+register+split"`, `original -> revised`, `rationale: "Fixed subject-verb agreement, replaced 'a lot of'->'substantial', split long clause while keeping Fig. 2."`
   - **卡片 3（限定守恒）**：`sent_id: "C003"`, `edit_type: "qualifier"`, `original -> revised`, `rationale: "Condensed redundant 'may possibly suggest'->'suggests' without escalating certainty."`
3. **纯净正文与文档级守恒**：
   - `polished_text` 与 `polished_manuscript.md` **严禁夹带对比表或增益总结**；
   - 全篇统一 `glossary` 术语、美/英拼写与连字符，并通过 `verify-claim` 校验全篇数字、单位（`%`, `K`, `GB`, `eV` 等）、引用、`Fig./Table/Eq.` 与限定强度。
