# 学术文献翻译体裁规范与易错陷阱指南（ACADEMIC_TRANSLATION_STYLE_GUIDE）

> 说明：覆盖专业术语首现写法、英语长难句去机翻腔重组及中译常见否定/限定漏译红线；细则另见 [`SYNTAX_AND_NEGATION_RULES.md`](SYNTAX_AND_NEGATION_RULES.md) 与 [`TERMINOLOGY_AND_NOTATION_GUIDE.md`](TERMINOLOGY_AND_NOTATION_GUIDE.md)。

---

## 一、术语锁定与首现规则

- **首次定义出现时**：`中文标准译名（English Full Name, ABBR）`；后续出现统一译为同一锁定中文词，并在 `glossary.aliases` 登记规范缩写。
- **跨部位一致性核查**：**标题 ↔ 摘要 ↔ 正文 ↔ 图注 (`Fig.`) ↔ 表头 (`Table`) ↔ 结论** 中的核心方法名、材料体系与评测指标译法必须 100% 统一。
- **纯净交付要求**：`/app/output/translation.md` 与译文正文只保留可直接投稿的学术表达，严禁插入“修改前后对比”或“Skill Gain”元说明。

---

## 二、五大常见翻译扣分坑（对比自检）

| 易错类型 | 错误译法（扣分） | 正确译法（守恒） |
|---|---|---|
| **否定词 `without` / `not`** | “传统方法可扩展至 10000 合金并依赖代理模型。”（漏掉否定） | “**在没有**代理筛选的情况下，传统方法**无法**扩展至 10000 种候选合金。” |
| **数量/范围词 `only` / `at least`** | “该模型利用原子坐标和物理特征。”（擅自加料） | “该模型**仅**使用原子坐标，**并不**依赖人工设计的描述符。” |
| **术语漂移** | 前半段“均方根误差”，后半段“标准差 / RMSE误差” | 全文统一为 **均方根误差** |
| **编号格式丢失** | “表证明准确率稳定。”（丢 `Table 1` 编号和 `0.15 eV`） | “**表 1** 表明均方根误差均保持在 **0.15 eV** 以下 `[1]`。” |
| **机械腔/过度夸大** | “我们的办法超级棒，完爆旧模型 28.4%！” | “所提框架将基线均方根误差降低了 **28.4%** `[1]`。” |

---

## 三、中译英（`target_language="en-US"`）补充准则
- **时态分工**：通用理论与章节介绍用一般现在时（*Section 2 presents...*）；具体实验流程与实测指标用一般过去时（*The catalyst achieved 88% efficiency...*）。
- **术语首现**：`English Full Name (ABBR)`，后文保持同词或 `ABBR` 一致，不混用同义替换词（如 `error` vs `loss` 不可混译同一指标）。

---

## 四、中英双语高频学术动词与句式去口语化对照表

| 口语/直译表达（应避免） | 规范学术英文（`en-US`） | 规范学术中文（`zh-CN`） |
|---|---|---|
| get better results / 得到更好结果 | `achieve lower error / outperform baseline` | `降低误差 / 优于基线方法` |
| do an experiment / 做一个实验 | `conduct experiments / evaluate on` | `开展实验 / 在……上评估` |
| a lot of data / 很多数据 | `large-scale datasets / extensive samples` | `大规模数据集 / 充分样本` |
| because of X, Y fails / 因为X所以Y坏了 | `Y degrades under condition X` | `在条件 X 下，Y 性能发生退化` |
| is very important / 非常重要 | `is critical for / governs` | `对……起关键制约作用 / 决定了……` |
| show in the figure / 在图里展示了 | `illustrated in Fig. N` | `如图 N 所示` |
