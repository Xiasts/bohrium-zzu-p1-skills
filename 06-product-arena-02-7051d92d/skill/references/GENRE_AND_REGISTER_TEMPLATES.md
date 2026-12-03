# 学术体裁与语域校准模板（GENRE_AND_REGISTER_TEMPLATES）

针对不同投稿或沟通体裁，语域、时态、人称与句式骨架存在显著差异。先依据 `/input/case.json` 与 `task.md` 识别体裁，再套用对应规范（未知体裁默认采用 `journal_manuscript`）。

---

## 一、五大体裁核心规范矩阵

| 体裁标识 | 时态约定 | 人称与语态 | 句式骨架与重点 | 禁忌红线 |
|---|---|---|---|---|
| **1. 英文期刊正文** (`journal_manuscript`) | Intro 公认事实用现在时、前人具体实验用过去时；Methods/Results 用一般过去时；Discussion 解释机理用现在时 | 客体主语优先，适量使用 `We` 避免全篇僵硬被动 | 逻辑连接精确（`Whereas`, `Consistent with`, `To evaluate`），去中式套话 | 禁用 `very good`, `a lot of`, `obviously`, `amazing`, `revolutionary` |
| **2. 英文摘要** (`abstract`) | 背景/结论一般现在时；研究设计与实测结果一般过去时 | 紧凑客观，多用主动实意动词 | 四要素结构：Background/Gap → Objective/Method → Quantitative Results → Conservative Implication | 忌长定语堆砌、未定义缩写（`XYZM`）、泛化超出样本范围 |
| **3. 基金申请书** (`grant_proposal`) | 前期基础过去/现在时；拟开展研究未来时/预期结构 (`will evaluate`, `aims to`) | 可用 `we` 体现研究团队可控性，边界严谨 | Pain Point → Hypothesis → Specific Aims → Measurable Validation Criteria | 忌空洞宏观铺垫与口号式“国际领先/填补空白” |
| **4. 审稿回复** (`rebuttal`) | 致谢与当前修正用现在完成/现在时；已完成补充实验用过去时 | `We thank the reviewer...` 第一人称复数，礼貌实证 | **原样锁定审稿人引文** → 先给直接结论与改稿位置（Section/Page/Line）→ 再给机理与数据 | **严禁改写审稿人原话**；忌防御性情绪或空口承诺 |
| **5. 中文核心/学位论文** (`zh_academic`) | 客观陈述事实与机理，避免滥用“了/着/过”口语时态 | 第三人称或“本文”，避免“我们认为非常……” | 短句化拆顺欧化长定语，动宾搭配准确，术语唯一 | 忌直译腔、“大约……左右”、口语夸大词 |

---

## 二、IMRaD 各节润色微调要点（Journal Manuscript）

1. **Introduction**：
   - 删去 `With the rapid development of...`，直接从具体科学挑战或技术瓶颈切入；
   - 保持对前人工作的尊重与客观比较，避免使用 `completely fails` 等极端措辞，改用 `degrades under...` / `remains limited by...`。
2. **Methods**：
   - 保持全部超参、仪器型号、试剂浓度、样本量与统计检验方法原样；
   - 修正中式动宾搭配（`use X to do Y` → `apply X to...`；`do experiment` → `perform experiments`）。
3. **Results**：
   - 严格区分**观测事实**（过去时 + 原数 + `Fig. X`/`Table Y`）与**推断解释**（留到 Discussion 或保留 `suggests`/`indicates`）；
   - 消除 `dramatically outperforms` 等主观副词，改写为 `outperforms [baseline] by [exact metric]`（或保留原比较关系）。
4. **Discussion & Conclusion**：
   - 守住全部局限性说明与谨慎限定（`may`, `partially`, `under the tested conditions`）；
   - 不把相关性表述（`correlates with`）改成因果断言（`causes`）。

---

## 三、审稿回复（Rebuttal）专项模板

- **不可变区**：`Reviewer #1:` / `Comment 1:` / `> ...` 引用块必须原字保留（哪怕原句有拼写笔误也不修改）。
- **作者回复标准三段式骨架**：
  1. **致谢与直接表态**：`We thank the reviewer for this insightful comment. We agree that...`
  2. **精准修改定位**：`Accordingly, we have revised Section X (Page Y, Lines Z1–Z2) to clarify that [exact change].`
  3. **实证依据补充**：`Specifically, Table N shows that [metric] remains [value] under [condition], suggesting that...`
