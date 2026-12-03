# 引言与相关工作正反对照示例集（GOOD_VS_BAD_FEW_SHOT）

> **说明**：以下所有对比片段均属于**教学示范用例（TEACHING EXAMPLES）**，用于明确展示高分学术写作标准与常见扣分误区，非平台官方测试数据。

---

## 一、开篇领域切入（CARS Move 1a）：去套话 vs 具体约束

### Case 1：计算与文档解析领域
- **Bad（扣分写法）**：
  > *"In recent years, with the rapid development of artificial intelligence, PDF document parsing has attracted widespread attention and plays an important role in many fields [R99]."*
  - **问题诊断**：① 使用三连套话（`In recent years`、`with the rapid development`、`attracted widespread attention`）；② 未交代任何研究对象约束或失效机理；③ 编造未在文献库中出现的 `[R99]`。
- **Good（高分写法）**：
  > *"Multi-column scientific PDFs frequently interleave body paragraphs with spanning figures and tables, causing linear text extractors to scramble reading order even when token-level OCR scores lie in [0, 1] [R1]. Under strict CPU container budgets, layout parsers must reconstruct global reading order without prohibitive vision-language inference latency [R2]."*
  - **优势要点**：2 句内直击核心技术约束（跨栏混排、CPU 预算、推理延迟），保留数学区间 `[0, 1]`，且引用严格对应真实文献 `[R1]`、`[R2]`。

### Case 2：材料 / 催化实验领域（中文学术体裁）
- **Bad（扣分写法）**：
  > *"近年来，清洁能源催化剂受到了学术界的广泛关注，相关研究取得了长足进步，但仍有很多问题亟待解决。"*
  - **问题诊断**：完全空转铺垫，未指明催化反应体系、温压条件、失活原因或性能矛盾。
- **Good（高分写法）**：
  > *"质子交换膜电解水阳极析氧反应（OER）在强酸性与高电位工况下要求催化剂兼顾低过电位与长期溶解稳定性 [R1]。然而，常规非贵金属氧化物在提升表面活性位点密度的同时往往伴随晶格氧析出导致的快速失活 [R2]。"*
  - **优势要点**：直接锚定反应体系、工况约束（强酸高电位）及核心科学权衡（活性 vs 稳定性）。

---

## 二、相关工作组织（CARS Move 1b）：逐篇流水账 vs 路线分组横比

- **Bad（逐篇摘要流水账）**：
  > *"Smith et al. [R1] proposed a geometric XY-cut rule to parse pages. Later, Wang et al. [R3] improved heuristic thresholds for two-column layouts. Recently, Lee et al. [R2] introduced a vision-language model for end-to-end parsing. Chen et al. [R4] trained a larger multimodal transformer."*
  - **问题诊断**：按时间线逐篇报幕，既无技术路线分类，也没有在统一维度下比较取舍，更未提炼各自路线无法消除的共同局限。
- **Good（≥2 条路线 + 统一维度 + 共同局限）**：
  > *"Existing layout parsers fall into two methodological lines: geometric rule systems [R1, R3] and end-to-end vision-language models (VLMs) [R2, R4]. Across computational cost, structural assumptions, and failure boundaries, the two lines exhibit complementary trade-offs. Geometric methods [R1, R3] execute in milliseconds on CPU by assuming clean Manhattan whitespace gaps, yet their greedy projection cuts fracture when mid-page spanning captions bridge adjacent columns. Conversely, VLM pipelines [R2, R4] relax explicit whitespace assumptions via dense visual attention, but incur multi-gigabyte GPU memory footprints and lack deterministic block-level provenance needed for verifiable downstream extraction."*
  - **优势要点**：清晰划分为 2 条路线，围绕**算力成本、核心假设、失效边界**三个统一维度对比，并提炼每组的 `shared_limitations`。

---

## 三、研究空白推导（CARS Move 2）：空泛拍脑袋 vs 因果链绑定

- **Bad（空泛断言，无因果链）**：
  > *"However, existing methods still have low accuracy and cannot meet practical needs. Therefore, we propose a new method."*
  - **问题诊断**：未说明“为何”现有路线在特定条件下失效，也未绑定任何已引文献。
- **Good（从 `shared_limitations` 因果推导并绑定 `derived_from_refs`）**：
  > *"Because geometric rules [R1, R3] fail on spanning blocks while VLMs [R2, R4] exceed CPU-only latency budgets and omit deterministic layout anchors, a concrete gap persists: no lightweight CPU-native framework simultaneously isolates spanning regions prior to recursive splitting and preserves traceable coordinate provenance [R1, R2, R3, R4]."*
  - **优势要点**：空白由两条路线的共同局限直接推出，读者可顺着 `[R1, R2, R3, R4]` 独立核验空白成立性。

---

## 四、贡献表述（Completeness Grid）：空贡献/吹嘘 vs 实证绑定/`[AUTHOR CHECK]`

- **Bad 1（空贡献数组）**：`"contributions": []`（输入缺实验表时直接交白卷）。
- **Bad 2（无中生有夸大指标）**：
  > *"Our method achieves 99.9% accuracy across all academic benchmarks and completely solves layout parsing."*
- **Good（有实证绑定 `E1`，缺实证明确标注 `[AUTHOR CHECK]`）**：
  - **有实证时**：
    > *"We propose a spanning-aware recursive XY-cut algorithm that detects cross-column captions before projection splitting, achieving 1.00 pairwise reading-order accuracy in 0.26s per document on CPU (`evidence_ids: ["E1"]`)."*
  - **缺实证时（薄案例兜底）**：
    > *"We design a spanning-block isolation gate prior to recursive projection splitting to eliminate column interleaving under CPU budgets [AUTHOR CHECK: confirm pairwise order accuracy and runtime on target benchmark split] (`evidence_ids: ["[AUTHOR CHECK]"]`)."*

---

## 五、交付正文洁净度（Prose-only）：禁止夹带元对比或增益说明

- **Bad（正文中夹带元对比块）**：
  > *"## Introduction\n... \n## Before vs After Skill Gain Summary\nCompared with baseline, our skill improved citation coverage by +40% and eliminated 5 errors."*
  - **问题诊断**：把工具评测元信息混入学术正稿，污染可直接投稿的文本。
- **Good（纯净可并入论文的正文）**：
  - `introduction_text` / `related_work_text` / `intro_related_work.md` 仅包含学术正文与合法引用；修改日志与审计摘要仅写入 `result.json` 的 `change_log` 与 `uncertainty`。

---

## 六、文献结论冲突处理（Conflicting Findings）：主观站队 vs 并列条件

- **Bad（主观删改或替作者裁决）**：
  > *"Although [R1] claims pre-normalization helps, [R2] proved this wrong, so pre-normalization should never be used."*
  - **问题诊断**：忽略两者数据集、信噪比或超参前提差异，强行下绝对化否定结论。
- **Good（客观并列双方前提与边界）**：
  > *"Prior findings diverge on pre-normalization: [R1] reports improved convergence on clean 16-bit benchmarks, whereas [R2] observes accuracy drops under heavy quantization noise, indicating sensitivity to input SNR rather than universal benefit."*
  - **优势要点**：保留双方真实出处与各自生效条件，无臆测。

---

## 七、数学区间与图表编号保留：误删方括号 vs 精准共处

- **Bad（为避开引用检查擅自改写原符号）**：
  > *"scores lie in zero to one and shown in Table one"*（破坏专业学术表达与数字区间）。
- **Good（原样保留并绑定真实引文）**：
  > *"calibrated confidence scores lie in [0, 1] [R1, R2], as detailed in [Table 1] and [Fig. 2]."*
  - **优势要点**：`[0, 1]`、`[Table 1]`、`[Fig. 2]` 原样保留且被 `intro_auditor.py` 安全跳过，同时真实引文 `[R1, R2]` 进入 `citation_check`。
