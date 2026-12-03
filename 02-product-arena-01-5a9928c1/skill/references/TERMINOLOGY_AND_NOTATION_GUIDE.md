# 术语锁定、首现格式与数理编号守恒指南（TERMINOLOGY_AND_NOTATION_GUIDE）

> 目标：建立从切段抽词、全局 `glossary` 锁定、首次出现格式到跨章节与数理公式/图表/引用编号完全等价的全链路标准。

---

## 一、术语首现与全局锁定三步法

1. **提取与建表（`/app/work/glossary.json`）**：
   - 通读全篇并结合 `segment_document.py` 输出的 `candidate_terms`，汇总全篇关键方法名、材料体系、数据集、评价指标与缩写；
   - 每条记录必须包含 `term_en`、`term_zh`、`aliases`（如缩写 `["GNN"]`）、`first_seen`（首次出现段落 `para_id`）。
2. **首次出现标准格式（First-Mention Rule）**：
   - **正文中首次出现完整术语+缩写**：一律写为 `中文标准译名（English Full Name, ABBR）`，例如：
     - *“图神经网络（Graph Neural Network, GNN）”*
     - *“均方根误差（Root Mean Square Error, RMSE）”*
     - *“密度泛函理论（Density Functional Theory, DFT）”*
   - **后续出现**：统一使用锁定的中文全称（如 `图神经网络`、`均方根误差`）或已登记的规范简称，**全篇禁止同一英文概念混用两个以上中文译名**（如不得在摘要译“图神经网络”、在引言改译“图网络”）。
3. **五位一体一致性（标题 ↔ 摘要 ↔ 正文 ↔ 图表 ↔ 结论）**：
   - 论文标题、摘要、章节小标题、图题（`Fig.`）、表题/表头（`Table`）及结论中的核心术语，必须严格服从同一份 `glossary`；
   - 若某缩写在同一文献不同章节对应不同含义（罕见多义冲突），禁止强行合并，应按章节拆建词条并在 `human_review_list` 明示。

---

## 二、常见科研缩略词与跨学科高频译法参考（仅作格式示范，以原文定义为准）

| 英文缩写 / 术语 | 首现示范写法 | 锁定译名（后续正文统一用词） |
|---|---|---|
| `Graph Neural Network (GNN)` | 图神经网络（Graph Neural Network, GNN） | 图神经网络 |
| `Root Mean Square Error (RMSE)` | 均方根误差（Root Mean Square Error, RMSE） | 均方根误差 |
| `Faradaic Efficiency (FE)` | 法拉第效率（Faradaic Efficiency, FE） | 法拉第效率 |
| `Attention Mechanism` | 注意力机制（Attention Mechanism） | 注意力机制 |
| `Density Functional Theory (DFT)` | 密度泛函理论（Density Functional Theory, DFT） | 密度泛函理论 |
| `Ablation Study` | 消融实验（Ablation Study） | 消融实验 |

---

## 三、数值、单位、公式与交叉编号 100% 守恒表

| 原文元素 | 译文等价写法（`verify_translation.py` 可核验） | 严禁操作（报错拦截） |
|---|---|---|
| **小数与整数** | `0.14` → `0.14`；`10000` → `10000`；`3` → `3` | 擅自四舍五入（`0.14` 变 `0.1`）或把 `3` 译成“若干” |
| **百分比** | `28.4%` → `28.4%`（兼容 `28.4 %`） | 改写成小数 `0.284` 或省略 `%` |
| **科学计数法与负号** | `1e-4` → `1e-4`；`-0.52` → `-0.52` | 擅自改写或丢失负号 |
| **物理量与单位** | `0.14 eV` → `0.14 eV`；`300 K` → `300 K` | 擅自把 `K` 换算成 `°C`（除非括号补充原值同时保留） |
| **公式编号** | `Eq. (1)` / `Equation 2` → `式 (1)` / `公式 (2)` / `Eq. (1)` | 写成“上式”而丢失编号 `(1)` |
| **图与表编号** | `Fig. 1` → `图 1`；`Table 2` → `表 2` | 写成“下图”、“该表”而漏掉编号 `1`/`2` |
| **文献方括号引用** | `[1]`、`[2]`、`[1-3]` → 原样保留 `[1]`、`[2]`、`[1-3]` | 漏译文献序号或改成上标丢失方括号结构 |

---

## 四、`/app/work/glossary.json` 标准结构与多学科符号保护

1. **标准词典结构**：每条同时保留英文全称与缩写的独立映射（确保 `verify_translation.py` 无论段落出现全称还是缩写都能校验）：
```json
[
  {"term_en": "Graph Neural Network", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"},
  {"term_en": "GNN", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"}
]
```
2. **行内公式与物理符号保护**：
   - LaTeX 行内公式（`$O(N^2)$`、`\alpha = 0.05`）、化学式（`Cu-Zn`、`CO2`）、基因/蛋白标识符与代码标志符（`train.yaml`、`val_mae`）**保持原样不翻**；
   - 中文与数字/英文缩写之间保持规范空格（如 `达到 0.14 eV`、`图 1`、`式 (1)`），同时注意 `verify_translation.py` 兼容 `如图1所示` 与 `如图 1 所示`。

---

## 五、跨学科专有表达与缩写边界处理规范

| 领域 | 专有形式示例 | 翻译处理准则 |
|---|---|---|
| **机器学习与优化** | `AdamW`、`ResNet-50`、`F1-score`、`BLEU` | 算法/模型代号及标准指标缩写保留原样；全称首次出现时加中文译名 |
| **化学与材料** | `Cu-Zn-01`、`CO2`、`eV`、`meV/atom`、`300 K` | 化学式、样品编号与国际单位制（SI）严格原样保留，禁止私自换算温标 |
| **医学与生物** | `AUC`、`p < 0.05`、`CI 95%`、`HR` | 统计检验符号与不等号（`<`、`≤`、`±`）原样保留，置信区间数字逐字对齐 |
| **工程与软件配置** | `--lr 1e-4`、`configs/train.yaml`、`seed=42` | 命令行标志、文件名与键名保持原样不翻译，防止代码路径损坏 |

---

## 六、常见缩写多义冲突与图表题注锁定示范

| 易冲突场景 | 正确处理规则 | 禁止操作 |
|---|---|---|
| **同一缩写在全文有不同定义**（如 Section 2 `CRF = Conditional Random Field`，Section 4 `CRF = Carbon Reduction Factor`） | 在 `glossary` 中拆建两个独立词条并附注章节范围，写入 `human_review_list` 明示 | 强行用同一个中文译名覆盖全文导致严重学术错误 |
| **图注与表头中的英文术语缩写**（如 `Fig. 1: RMSE vs. Epoch for GNN`） | 图注与表头必须严格使用全局锁定的 `term_zh`（如 `图 1：图神经网络在不同轮次下的均方根误差对比`） | 图注偷懒只留裸英文或换用未登记的同义译法 |
| **混合编号区间与列表**（如 `Refs. [1–3]`, `Tables 1 and 2`） | 保留连续区间与复数编号（`文献 [1–3]`、`表 1 与表 2`），确保正则检测逐个命中 | 合并成“若干文献”或省略第二个编号 `2` |
