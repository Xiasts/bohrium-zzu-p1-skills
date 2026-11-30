---
name: academic-language-polishing
description: >
  Minimal-edit, meaning-preserving academic language polishing skill with direct sentence-level diff
  rationale, terminology/acronym/US-UK/hyphenation unification across sections, epistemic qualifier
  conservation, genre/register calibration (EN & ZH journal/abstract/grant/rebuttal), multi-format
  (.md/.txt/.tex/.docx/.pdf/.json) ingestion, and non-blocking fact-conservation auditing.
version: 2.0.0
tags: [academic-polishing, minimal-edit, terminology-consistency, qualifier-conservation, chinglish-cleanup]
---

# Academic Language Polishing — 最小编辑、限定守恒与学术语域润色技能

本 Skill 面向科研写作润色与修改任务，围绕**改得对（不跑偏原意且交付干净可入稿成品）、说得像（精准学术语域与去中式英语）、没改坏（数字/单位/引用/图表公式/限定强度绝对守恒）、讲得清（句级理由与可疑处显式标注）**构建轻量高增益工作流。

> **容器路径约定**：评测容器安装于 `/skills/weekly-skill`，脚本通过 `/skills/weekly-skill/scripts/polish_auditor.py` 调用（本地测试用相对路径）。详细体裁风格与中英词表见 [`references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`](references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、五步精准润色工艺（直接内化，不走多余空转）

1. **边界锁死：数值、公式、引用、图表零修改**
   - 保护全部 `$...$`、`$$...$$`、`\cite{}`、`[N]`、`Fig. N`、`Table N`、`Eq. (N)` 及具体数值/小数/单位原样对齐（仅允许修正明显格式笔误如 `12.5 %` → `12.5%`）；
   - **禁止跨编号窜改**（绝不把 `Fig. 1` 写成 `Table 1`）。
2. **认知限定强度守恒（Epistemic Qualifier Conservation）**
   - 原句中的真实科学限度词 `may / might / could / suggests / indicates / partially / under these conditions / 可能 / 初步表明 / 在该条件下` **绝对禁止升级为** `proves / definitively / always / dramatically / 彻底解决 / 证明`；
   - 允许精简纯语义重复的双重弱限定（如 `may possibly suggest` → `suggests`），但严禁删光全部限定。
3. **外科手术式最小编辑 + 去中式英语/口语夸大**
   - 优先保留原作者合理句式骨架，只修主谓一致、冠词/介词误用、歧义指代、冗余填充词（*with the rapid development of / in order to achieve the purpose of / play an important role in* → 直接给出科学动词主干）与口语/宣传词（*a lot of / very good / amazing / revolutionary* → *substantial / notable / pronounced*）；
   - 不得把干净段落大拆重写成陌生译文；遇到逻辑断裂或实证歧义处不主观脑补，仅修显性语法并将疑问标入 `risk_flag` 与 `uncertainty`。
4. **全篇术语、缩写与拼写一致性锁定**
   - 建立固定 `glossary`（`preferred` + `disallowed_variants`），跨标题/摘要/正文/图注统一术语译名或英美拼写（美式 `-ize/-or` 或英式 `-ise/-our` 二选一贯通）、连字符（`real-time` vs `real time`）及缩写规则（非通用缩写在首次出现处定义 `Full Name (ABBR)`）。
5. **体裁与交付纯净度**：
   - 自动按 `task.md` 匹配体裁：期刊正文（中性客观）/ 摘要（高信息密度）/ 基金申请（明确问题与可行性）/ 审稿回复（礼貌实证逐条回应）/ 中文论文（书面规范、长短句拆顺）；
   - **`/app/output/polished_manuscript.md`（及 `polished_text`）必须是可直接并入原稿的干净学术正文，绝不在正文尾部自造冗余对比说明或自夸段落**（修改理由统一放在 `edits[].rationale` 与 `revision_diff.md`）。

---

## 二、轻量四步执行流程（64 req / 900s 预算优化）

### Step 0 — 读取契约、体裁与语料
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），明确 `case_id`、目标体裁/语种及 **`output_contract` 全字段名**（若使用自定义字段名，以 `case.json` 契约为准）。仅在用户要求润色/改稿时改写正文；纯内容问答不触发文本篡改。

### Step 1 — 建索与体检（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/polish_auditor.py index /input --out /app/work/manuscript_index.json
```
脚本支持 `.md/.txt/.tex/.docx/.pdf/.json` 及内嵌文本，确定性编号 `S001..Snnn`，同时标出中式英语、未定义缩写与英美混写风险。

### Step 2 — 锁定术语并完成润色、落盘与 Diff 导出
基于 `manuscript_index.json` 完成最小编辑，写出 `/app/output/result.json`（严格匹配 `case.json` 的 `output_contract` 全字段；长稿分批先行写出 `status="partial"`），并导出可编辑成品与对照报告：
```bash
python3 /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output
```

### Step 3 — 事实守恒与术语一致自检（1 条命令收尾）
```bash
python3 /skills/weekly-skill/scripts/polish_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/manuscript_index.json \
  --case /input/case.json
```
核验全部 `errors` 为零（数字、`[N]`、`Fig./Table/Eq.`、限定强度、禁用术语与契约完整度），确认最终诚实 `status`（`success` 或待作者确认歧义时保持 `partial`）后完成任务（无需重复多遍无意义重跑）。

---

## 三、交付前快速自检清单（5 项）
1. 原文数值、单位、科学计数法、引文与图表编号是否 100% 守恒、零窜改？
2. 是否保留了科学的限定强度，无口语词与虚假“大幅超越”夸大词？
3. 术语译法、英美拼写、连字符与首现缩写是否在全篇锁定统一？
4. 每句实质改稿是否在 `edits` 中给清了具体 `edit_type` 与可核验 `rationale`？
5. `polished_manuscript.md` 是否干净无自造对比废话，且 `result.json` 严丝合缝匹配 `output_contract`？
