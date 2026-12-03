---
name: reference-citation-manager
description: >
  Contract-first academic reference and citation manager focused on DeepSeek-native reading of real
  /input files, claim-in-paragraph citation placement, immutable excerpt verification, formal-first
  deduplication (keeping same-author same-year works separate), bidirectional sequential/author-year
  sync, and non-blocking auditing for /app/output/result.json.
version: 2.2.0
tags: [citations, bibliography, deduplication, gbt7714, ieee, apa, reference-sync]
---

# Reference & Citation Manager — 论断挂载、正式版去重与双向同步技能

本 Skill 面向学术写作文献与引用管理任务：**先由模型原生通读 `/input` 稿件与文献库全文**，再用 `bib_manager.py` 做确定性去重与同步校验，直击四大高分痛点：**挂得对（新引文落到对应论断句同一段落内，拆分段末 `[1-5]` 堆叠）、收得净（预印本与正式版可解释归并且晋升正式版为主条目，严防误并同作者同年不同论文）、编得顺（增删调序后正文与文末同步连续更新）、对得上（对照不可变原文摘录核查论断一致性并标定位）**。

> **容器路径约定**：评测容器固定于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/bib_manager.py` 调用。三大格式与去重矩阵见 [`references/CITATION_STYLES_AND_DEDUP_GUIDE.md`](references/CITATION_STYLES_AND_DEDUP_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、五项核心准则

1. **原生通读 + 显式契约优先（绝不把提示词当作正文）**：
   - 先完整阅读 `/input/case.json`、`task.md` 与实际稿件/文献库/原文摘录；`task.md`/`case.json` 提示文案绝不混入待同步文本或文献库（仅无独立语料文件时走内嵌提取）。
   - 存在多个文本文件时向 `bib_manager.py` 传入确认后的真实主稿与文献库文件，避免盲目依赖目录排序。
2. **论断级同段挂载（Claim-in-Paragraph Placement）**：
   - 拆分堆在句末/段末的 `[1-5]`，按**背景事实**、**方法/算子来源**、**基线对比数值**精准插入同一段落内对应论断句；
   - 严禁把自测数值错归到基线文献；原样保留 `[0, 1]` 数学区间、`[2024]` 年份与 `[Table 1]`。
3. **不可变原文摘录核验与零编造**：
   - 逐条对照输入摘录/摘要核验 `claim_source_links`（标明 `matched | mismatch | metadata_only_unverified` 与精确出处定位）；
   - 输入缺失的 DOI、卷期、页码统一填 `"unreported"`（年份缺用 `"n.d."`）并写入 `uncertainty`，**绝不凭记忆补全**。
4. **Formal-First 去重与同作者防误并**：
   - 同 DOI 或高相似同作者题名归并时**优先保留正式期刊/会议版为主条目**（即使预印本排在前面），回填缺失字段并写入 `merge_decisions`；
   - 同第一作者同年份不同题名严禁归并，拆开保留并写入 `non_merge_conflicts`（APA 自动标 `2024a/2024b`）。
5. **洁净交付（Zero In-Body Comparison / Meta Gain Bloat）**：
   - 同步后的稿件 `/app/output/synced_manuscript.md` 仅交付干净学术正文与格式化文末文献表，绝不夹带对比评价或元增益段落。

---

## 二、标准执行流程（预算 64 req / 900s）

### Step 0 — 原生读取契约、主稿、文献库与摘录
读取 `/input/case.json`（锁定 `case_id`、`output_contract` 全字段与目标格式，默认 `gbt7714`，按需切换 `ieee`/`apa`/`chicago`）、`task.md` 及真实稿件与文献条目。

### Step 1 — 文献去重与同步计算（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript /input \
  --bib /input \
  --style gbt7714 \
  --out /app/work/bib_sync.json
```
*(若 `/input` 存在多份文档导致主次区分需求，将 `--manuscript`/`--bib` 改为具体文件名；`style` 按题目要求替换为 `ieee`/`apa` 等。)*
核对 `dedup.merge_decisions`、`dedup.non_merge_conflicts`、`dangling_keys`、`uncited_keys` 与 `synced_manuscript`。

### Step 2 — 论断拆挂、早落盘与双件产出
1. 对段落末尾堆积引用做句级精准拆挂，填写 `claim_source_links` 与 `uncertainty`；
2. 先将含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json` 落盘，并导出干净可编辑成品 `/app/output/synced_manuscript.md`（若原稿为 `.docx`，可用标准库 `zipfile`+`xml.etree` 仅更新相关段落并保持其余格式完整）。

### Step 3 — 编号连续与悬空一致性核验（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/bib_manager.py audit \
  --result /app/output/result.json \
  --case /input/case.json
```
核验编号 1..N 连续递增、无悬空引文、无残留 `\cite{...}` 且不误报 `[0, 1]` 与 `[2024]`。存在未决冲突或真悬空引文时诚实置 `status="partial"`，全部闭环后置 `status="success"` 结束。
