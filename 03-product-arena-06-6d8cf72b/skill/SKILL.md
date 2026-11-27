---
name: structured-literature-notes
description: >
  Section-aligned scientific paper summarization and structured note-taking skill producing unified
  paper cards (question, data, methods/conditions, findings, limitations), section-by-section notes,
  and deduplicated knowledge items with exact para_id/page/quote provenance anchors. Trigger when
  summarizing papers, creating reading notes, extracting paper cards, or building /app/output/result.json
  from /input/case.json and task.md.
version: 1.0.0
tags: [summarization, structured-notes, paper-card, provenance-anchors]
---

# Structured Literature Notes — 章节对齐与强溯源文献笔记技能

本 Skill 解决基础 Agent 读论文写笔记时的四类常见缺陷：**脱离原文章节乱套模板（对得上）、丢失方法前提与实验限制条件（留得住）、出处笼统无法定位回看（找得回）、术语缩写混乱难以跨篇复用（用得上）**。

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，所有脚本均通过 `/skills/weekly-skill/scripts/` 直接调用（本地测试用相对路径）。详细依赖与对照模版见 `references/USAGE.md`、`references/EXAMPLES.md` 与 `references/FALLBACK_PLAYBOOK.md`。

---

## 一、核心原则

1. **按论文真实章节构建骨架**：禁止用万能模板覆盖原文章节流；必须先运行 `build_note_skeleton.py` 锁定章节顺序与段落编号 `P001, P002...`。
2. **结论必须携带成立条件与限制**：记录研究问题、数据/样本条件、核心方法、主要数值发现及局限条件；不把特定条件下的结果写成普适结论。
3. **条目级原文锚点回链**：每条 `section_notes`、`paper_card` 核心字段与 `knowledge_items` 均须绑定 `para_id`、`page`、`section` 与短引 `quote`。
4. **契约全对齐 + 双产出 + 早落盘**：先按 `/input/case.json` 保留全字段先存 `status="partial"`，并同步生成可读 Markdown 笔记 `/app/output/notes.md`，最后校验转 `success`。

---

## 二、标准执行流程

### Step 0 — 读取输入契约
读取 `/input/case.json`、`task.md` 及 `/environment/resources.yaml`（若存在），锁定 `case_id`、源文献路径（支持 `.pdf`/`.docx`/`.md`/`.txt`/`.json` 或 `/input` 目录）与 `output_contract` 必需字段。

### Step 1 — 抽取章节骨架与线索索引（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/build_note_skeleton.py "<INPUT_FILE_OR_DIR>" --out /app/work/note_skeleton.json
```
输出包含：`section_outline`（真实章节序）、`paragraphs`（每段 `para_id`/`page`/`section`）、`limitation_candidate_para_ids`（局限/假设线索段）及 `quantitative_candidate_para_ids`（关键数值段）。

### Step 2 — 生成三层结构化笔记并早落盘
基于 `/app/work/note_skeleton.json` 写出 `/app/output/result.json`（先存 `partial` 再完善）：
1. **`paper_card`**：包含 `research_question`、`data`、`methods_and_conditions`、`key_findings`、`limitations` 五大可横向对比字段，每项带 `anchors`（`para_id` + `page` + `quote`）。
2. **`section_notes`**：严格按 `section_outline` 顺序逐章提炼目的、方法、结果、结论与承接关系，每章附 `anchors`。
3. **`knowledge_items`**：抽取可检索知识点（概念/方法/指标/结论），合并同义缩写并指明来源 `para_id`。
4. **`uncertainty` & `change_log`**：标明原文未报告项（如超参数、置信区间或样本量缺失）及生成过程记录。

### Step 3 — 锚点与章节对齐核验（必跑）
```bash
python3 /skills/weekly-skill/scripts/verify_notes.py \
  --result /app/output/result.json \
  --skeleton /app/work/note_skeleton.json \
  --case /input/case.json
```
核验全部 `section_outline` 非空章节覆盖、所有 `para_id` 存在性、`quote` 逐字匹配性及 `output_contract` 完整性；修复全部 `errors` 后收尾。
