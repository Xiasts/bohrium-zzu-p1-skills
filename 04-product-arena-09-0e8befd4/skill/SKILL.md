---
name: nanopublication-extractor
description: >
  Atomic scientific claim decomposition, minimal sufficient verbatim evidence binding, 4-class
  evidence provenance (direct_measurement / author_claim / cited_work / inference), full paper
  pubinfo tracking, controlled scientific relation normalization, and machine-readable
  Nanopublication JSON + 4-graph RDF TriG (Head/Assertion/Provenance/Pubinfo) export.
version: 2.0.0
tags: [nanopublication, claim-extraction, evidence-binding, provenance, trig, rdf]
---

# Nanopublication Extractor — 原子科研断言拆解与四图谱溯源技能

本 Skill 针对科研文献 Nanopublication 构建任务，精准解决四大高发扣分：**拆得细（一断言一可证伪命题，把复合/对比句拆开并保住条件限定）、对得上（最短充分原文 `evidence_quote` + 四类证据强度分级）、追得回（论文 ID/DOI/作者/年份/`para_id`/`page` 完整闭环）、读得懂（受控关系词表 + 标准 4 命名图谱 TriG 序列化）**。

> **容器路径约定**：评测容器固定于 `/skills/weekly-skill`，脚本通过 `python3 /skills/weekly-skill/scripts/{prepare_assertions,verify_nanopubs}.py` 调用。原子拆分正反例与关系词表见 [`references/NANOPUB_DECOMPOSITION_GUIDE.md`](references/NANOPUB_DECOMPOSITION_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、四维构建准则（决定评分的关键工艺）

1. **原子断言粒度与条件守恒**：
   - 每条 Nanopublication 的 `assertion` 只承载**单一独立命题** `(subject, relation, object, qualifiers, statement)`；遇到 `"A reduces X by 0.25 eV and improves Y to 94.2%"` 等并列/递进句，**必须拆为两条独立原子断言**；
   - 原文携带的实验温度、气氛、数据集版本、对照基线与局限前提必须锁入 `assertion.qualifiers`，**绝不允许为了简洁把局部结论泛化为无条件真理**。
2. **受控关系词表（Controlled Relations）**：
   - `assertion.relation` 优选受控集合：`{increases, decreases, improves, outperforms, causes, correlates_with, inhibits, requires, fails_under, reports_value, supports, contradicts, uses, measured_on, characterizes, predicts, achieves, compares_to, depends_on, part_of, associated_with}`；不得自造冗长自然语言动词短语（如 `"makes_better"`）。
3. **最小充分证据 + 4 类证据溯源分级**：
   - `provenance` 须绑定精确段落 `para_id`（`P001...`）、`page`、`section` 与**逐字匹配的最短充分原文引文** `evidence_quote`（非整段照搬，也非主观缩写）；
   - 严格区分 `evidence_type`：
     - `direct_measurement`（本文直接观测数据/实验表格/日志测定）
     - `author_claim`（作者提出的方法假设或定性主张）
     - `cited_work`（转引自前人文献 `[N]`，绝不冒充本文发现）
     - `inference`（作者跨观测推理结论，需标注 `confidence="low|medium"`）。
4. **完整四图谱机制（Head / Assertion / Provenance / Pubinfo）与不造假**：
   - 缺失 `doi`、`year` 或 `authors` 一律标 `"unreported"` 并列入 `uncertainty`，绝不捏造元数据。

---

## 二、标准执行流程（预算 64 req / 900s）

### Step 0 — 读取输入契约与论文元数据
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），记录 `case_id`、`output_contract` 全字段，以及已给定的标题/DOI/作者/年份/版本（未给标 `unreported`）。

### Step 1 — 全格式分句索引与信号句抽取（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
```
支持 `.pdf`/`.docx`/`.md`/`.txt`/`.tex`/`.json` 或 `/input` 目录（缺独立文件时自动回退至 `case.json`/`task.md`），输出带 `para_id`/`page`/`section` 索引、关系提示及引用/条件线索。若返回 `encrypted` 或 `empty_input`，立即参照 `references/FALLBACK_PLAYBOOK.md` 诚实处理。

### Step 2 — 原子拆解、证据挂载与早落盘
基于 `assertion_candidates.json` 将复合句逐条拆为原子 `nanopublications` 列表，先向 `/app/output/result.json` 写出带 `status="partial"` 与 `output_contract` 全字段的初始结果，再补充去重与边界标注。

### Step 3 — 门禁校验与标准 TriG 导出（1 条命令收尾）
```bash
python3 /skills/weekly-skill/scripts/verify_nanopubs.py \
  --result /app/output/result.json \
  --source-index /app/work/assertion_candidates.json \
  --case /input/case.json \
  --export-trig /app/output/nanopublications.trig
```
自动校验：主客体/谓词完整度、受控关系词表、长复合句警告、最小引文逐字原文匹配（中英文自适应长度）、`pubinfo` 元数据、语义重复候选与 TriG 4 命名图导出。全部 `errors` 归零后确认最终 `status` 结束。
