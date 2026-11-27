---
name: methods-experiments-writer
description: >
  Fact-grounded Methods and Experiments authoring skill that extracts parameters, seeds, software
  versions, dataset splits, and logged metrics directly from configs/code/logs, aligns prose with
  a provenance-backed parameter table, surfaces missing details for author confirmation rather than
  inventing values, and verifies reproducibility checklists.
version: 1.0.0
tags: [academic-writing, methods-section, experiments-section, reproducibility, parameter-audit]
---

# Methods & Experiments Writer — 代码/配置驱动与零编造实验章节写作技能

本 Skill 针对论文方法与实验章节写作的四大核心要点：**要素齐全（写得全）、参数与配置日志严格一致（写得准）、步步可执行可复现（做得着）、材料缺口明确追问作者而不为了流畅补数（说得住）**。

---

## 一、核心准则

1. **配置/代码/日志为唯一事实源**：编写任何超参数、训练轮数、学习率、数据集划分或硬件参数前，必须先从输入配置文件、代码和日志中自动抽取，**严禁为了行文顺畅私自填数**。
2. **表格—正文数值强一致**：`parameter_table` 中每个参数必须带有 `name`、`value`、`unit`、`target` 与 `source_file`，且正文中提到的数值必须与配置日志和表格一致。
3. **训练/验证/测试条件分开说清**：明确划分流程、随机种子、重复次数、基线版本与同预算对照条件；缺失信息全部写入 `author_confirmation_needed` 与 `uncertainty`。
4. **早落盘防超时**：先保存带 `status="partial"` 的 `/app/output/result.json`，再经 `methods_auditor.py audit` 校验收尾。

---

## 二、标准执行流程

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，以下命令直接调用 `/skills/weekly-skill/scripts/`（本地调试用相对路径）。详细模板、参数表结构与异常处理见 `references/`。

### Step 0 — 读取契约与实验材料目录
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），明确 `case_id`、`output_contract` 全部必需字段与输入材料目录。

### Step 1 — 自动扫描配置、脚本、依赖与日志（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/methods_auditor.py extract /input --out /app/work/experiment_facts.json
```
脚本确定性抽出参数、随机种子、依赖包版本、日志实测指标、数据集划分线索及跨文件参数冲突（支持 `.yaml`/`.json`/`.toml`/`.ini`/`.py`/`.sh`/`.log`/`.csv`/`.pdf`/`.docx`）。

### Step 2 — 起草方法步骤、实验设置、参数表、复现清单与追问列表
写入 `/app/output/result.json`（先存 `status="partial"` 并严格匹配 `output_contract`，同时输出可编辑稿件 `/app/output/methods_experiments.md`；默认含 `case_id`、`status`、`methods_section_text`、`experiments_section_text`、`parameter_table`、`reproducibility_checklist`、`limitations`、`author_confirmation_needed`、`uncertainty`、`change_log`）。

### Step 3 — 参数溯源与一致性审计（必跑）
```bash
python3 /skills/weekly-skill/scripts/methods_auditor.py audit \
  --result /app/output/result.json \
  --facts /app/work/experiment_facts.json \
  --case /input/case.json
```
门禁检查：参数表来源文件真实存在、参数值与配置文件零冲突、正文提及参数不改数、复现清单齐全。确认 `valid: true` 后结束。
