---
name: scientific-literature-translator
description: >
  Terminology-locked, paragraph-aligned scientific literature translation skill with deterministic
  document segmentation, bilingual back-referencing, and automated verification of numbers, units,
  equations, citations, figure/table refs, and negation/scope fidelity. Trigger whenever translating
  academic papers or producing /app/output/result.json from /input/case.json and task.md.
version: 1.0.0
tags: [literature-translation, terminology-consistency, bilingual-alignment, verification]
---

# Scientific Literature Translator — 术语锁定与可核验双语翻译技能

本 Skill 面向科研文献翻译任务，围绕**术语稳、段落全、关系准、可核验**四个核心目标，将“预处理分段抽词 → 术语锁定生成 → 逐段双语翻译 → 自动化事实一致性核验”固化为可重复、可审计的流水线。

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，以下脚本直接通过 `/skills/weekly-skill/scripts/` 调用（本地测试时换为当前目录相对路径）。详细规则见 `references/USAGE.md`、`references/EXAMPLES.md` 与 `references/FALLBACK_PLAYBOOK.md`。

---

## 一、核心准则

1. **禁止大意改写或跳段**：必须按 `para_id`（`P001, P002...`）逐段保留原文与译文一一对应关系，不得漏译、合段丢句或凭常识脑补未报告内容。
2. **术语全篇强制锁定**：先由原文抽出统一术语表（`glossary`）并写入 `/app/work/glossary.json`，标题、摘要、正文、图注、表头与结论中的同一术语必须保持译名一致；仅存歧义处可附英文原词及备注。
3. **数值/公式/引用/否定零丢失**：数字、单位、`Eq. (N)`、`Fig. N`、`Table N`、`[12]` 及 `not / only / unless / without` 等否定限定关系必须精准保留。
4. **严格契约适配与双交付**：先读 `/input/case.json` 的 `output_contract` 与 `task.md`，确保 `result.json` 覆盖所有契约要求字段，并同步将可读的双语/译文 Markdown 稿写入 `/app/output/`（如 `/app/output/translation.md`）。
5. **早落盘防超时**：预算为 **64 次模型请求 / 900 秒 / 16384 tokens**。长论文分批翻译时，每完成一批即更新 `/app/output/result.json`（保留 `status="partial"` 与已完成段号），最后再核验转 `success`。

---

## 二、标准执行流程（5 步闭环）

### Step 0 — 读契约与边界
读取 `/input/case.json`、 `task.md` 与 `/environment/resources.yaml`（若存在），明确 `case_id`、输入文件（支持 `.pdf`/`.docx`/`.md`/`.txt`/`.json` 或直接传 `/input` 目录）、指定翻译范围（全文或特定章节）与 `output_contract` 必需字段。

### Step 1 — 结构化切段与候选术语抽取（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/segment_document.py "<INPUT_FILE_OR_DIR>" --out /app/work/segmented_doc.json --max-words-per-chunk 800
```
- 若输入为双栏 PDF，脚本自动按 XY 阅读顺序拆段、剥离页眉页脚页码、修复换行连字符，并输出 `chunks` 翻译批次和 `candidate_terms`（已定义的缩略语全称与高频术语）。
- 若返回 `encrypted` / `missing_file` / `low_text_or_scanned_page`，立即参照 `references/FALLBACK_PLAYBOOK.md` 如实标记状态与不可读段。

### Step 2 — 建立并锁定全局术语表
结合 `/app/work/segmented_doc.json` 的 `candidate_terms` 与题目自带术语要求，形成全局 `glossary` 列表（每条含 `term_en`, `term_zh`, `aliases`, `first_seen`, `source`），写入 `/app/work/glossary.json` 并在后续全部翻译批次中作为强约束字典携带。

### Step 3 — 分批双语对照翻译 + 增量落盘
按 `chunks` 顺序逐批翻译：
- 严格保留每个段落的 `para_id`、`section`、`page`、`original`、`translation`、`back_refs`、`translation_notes` 与 `uncertainty`；
- 对图注、表头、公式编号中的术语与正文术语保持完全一致；
- 对无法确信的歧义句或疑似源文残缺，在 `uncertainty` 与 `human_review_list` 中如实列出，不强行润色成确定结论；
- 每次完成 1–2 个 chunk 即写入/更新 `/app/output/result.json`（含 `case_id`、`output_contract` 全字段、`status="partial"`）。

### Step 4 — 确定性事实与术语一致性自动核验（必跑）
```bash
python3 /skills/weekly-skill/scripts/verify_translation.py \
  --result /app/output/result.json \
  --segmented /app/work/segmented_doc.json \
  --case /input/case.json
```
核验项包括：
- `case_id` 与 `output_contract` 字段齐备性；
- `bilingual_paragraphs` 与 `segmented_doc.json` 的段落覆盖率、重复检查、空译文检查；
- `terminology_consistency_rate`（逐段扫描原文命中的锁定术语是否在译文中一致出现）；
- `fact_alignment_issues`（逐段核对数字、文献引用 `[N]`、图表编号 `Fig./Table N` 与否定/限定关系）。

发现任何 `errors` 或 `term_issues` / `fact_alignment_issues` 后局部回修对应段落并重跑核验，确认 `valid: true` 且告警已处置或记入 `human_review_list` 后结束。
