---
name: intro-related-work-writer
description: >
  Evidence-grounded academic Introduction and Related Work authoring skill. Organizes literature
  by methodological/problem-setting groups rather than chronological summaries, derives explicit
  research gaps from cited limitations, aligns every contribution claim to real paper methods/results,
  and audits against fabricated citations or generic filler cliches.
version: 1.0.0
tags: [academic-writing, introduction, related-work, research-gaps, citation-grounding]
---

# Intro & Related Work Writer — 分组对比、空白推导与实证贡献写作技能

本 Skill 针对论文引言与相关工作写作的四个关键得分点：**背景具体立得住、相关工作按技术路线分组对比分得清、研究空白由引用文献局限推导说得实、每条贡献对应正文方法/实验对得上**。

---

## 一、核心原则

1. **拒绝空转铺垫**：开篇直切具体科学问题、技术约束与已验证脉络；禁止使用“近年来引起广泛关注”等空洞套话。
2. **按路线/维度分组比较，禁止逐篇流水账**：相关工作必须分为 ≥2 个明确路线组，并在统一比较维度（假设、数据、精度/算力权衡、共同局限）下对比。
3. **空白与贡献严格回溯**：每条 `research_gaps` 须写明推导出处的 `derived_from_refs`；每条 `contributions` 须绑定本文实测/方法 `evidence_ids`，不夸大范围。
4. **只引输入真实文献**：严禁编造文献 key 或作者年份；先落盘 `partial` 的 `/app/output/result.json` 再运行审计脚本。

---

## 二、标准执行流程

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，以下命令直接调用 `/skills/weekly-skill/scripts/`（本地调试用相对路径）。写法规范、模板与异常处置见 `references/`。

### Step 0 — 读取契约与材料清单
读取 `/input/case.json`、`task.md` 及 `/environment/resources.yaml`（若存在），明确 `case_id`、文献材料目录/文件与本文方法/实验摘要、以及 `output_contract` 全部必需字段。

### Step 1 — 建索文献与本文实证条目（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/intro_auditor.py index "<MATERIALS_JSON_OR_DIR>" --out /app/work/material_index.json
```

### Step 2 — 构造分组比较矩阵、空白、贡献与成稿
写入 `/app/output/result.json`（先写 `status="partial"` 并严格保留 `output_contract` 全字段，同时同步保存可编辑 Markdown 成稿 `/app/output/intro_related_work.md`；默认含 `case_id`、`status`、`introduction_text`、`related_work_text`、`related_work_groups`、`research_gaps`、`contributions`、`uncertainty`、`change_log`）。

### Step 3 — 四要素、引用真伪与贡献对齐审计（必跑）
```bash
python3 /skills/weekly-skill/scripts/intro_auditor.py audit \
  --result /app/output/result.json \
  --index /app/work/material_index.json \
  --case /input/case.json
```
门禁检查：≥2 组对比、空白是否绑定 `derived_from_refs`、贡献是否绑定本文 `evidence_ids`、是否出现未在语料库中的编造引用、以及空泛套话告警。全部 `errors` 归零后结束。
