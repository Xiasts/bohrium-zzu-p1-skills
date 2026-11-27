---
name: nanopublication-extractor
description: >
  Atomic scientific claim decomposition, minimal sufficient evidence binding, full provenance
  metadata attachment, controlled-relation verification, and machine-readable Nanopublication
  (JSON + TriG) export skill. Trigger when extracting nanopublications, atomic assertions,
  evidence-linked scientific claims, or producing /app/output/result.json from /input/case.json.
version: 1.0.0
tags: [nanopublication, claim-extraction, evidence-binding, provenance, trig]
---

# Nanopublication Extractor — 原子科研断言拆解与证据溯源技能

本 Skill 针对科研 Nanopublication 构建任务，聚焦解决四个痛点：**整段塞入不原子（拆得细）、证据片段不匹配或缺失（对得上）、论文/作者/年份/位置链路断裂（追得回）、关系词表随意且下游难解析（读得懂）**。

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，以下命令均直接调用 `/skills/weekly-skill/scripts/`（本地调试改用相对路径）。详细用法、词表与异常处理见 `references/`。

---

## 一、核心准则

1. **原子断言粒度**：每条 Nanopublication 只表达**一条可独立判断真假的单一断言** `(subject, relation, object, qualifiers)`；禁止把含多个并列/因果分句的长段塞进同一个 `assertion.statement`。
2. **受控关系词表**：`assertion.relation` 必须选自受控集合 `{increases, decreases, improves, outperforms, causes, correlates_with, inhibits, requires, fails_under, reports_value, supports, contradicts, uses, measured_on}`，不得自造自由动词短语。
3. **最小充分证据 + 区分证据类型**：必须绑定能直接支撑该断言的最短原文片段（`evidence_quote`）与 `para_id`/`page`/`section`，并区分 `direct_measurement`、`author_claim`、`cited_work`、`inference`。
4. **契约适配 + 早落盘**：先按 `/input/case.json` 写出含 `status="partial"` 与全字段契约的 `/app/output/result.json`，再运行 `verify_nanopubs.py` 并导出 `.trig`。

---

## 二、标准执行流程

### Step 0 — 读取输入契约与文献元数据
读取 `/input/case.json`、`task.md` 及 `/environment/resources.yaml`（若存在），记录 `case_id`、`output_contract` 与源论文元数据（`paper_id`, `doi`, `title`, `authors`, `year`, `version`；未提供则诚实标 `unreported`）。

### Step 1 — 切分句子与抽取候选断言位置（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/prepare_assertions.py "<INPUT_FILE_OR_DIR>" --out /app/work/assertion_candidates.json
```
脚本将全文切分为带 `para_id`、`page`、`section` 的索引，并标出包含定量/关系信号与限定条件线索的候选句子及 `evidence_type_hint`。

### Step 2 — 原子拆解与 Nanopublication 组装
对每个候选句子拆出一条或多条原子断言并写入 `/app/output/result.json`（先存 `partial` 再补充完整）：
- `assertion`: `{subject, relation, object, qualifiers, statement}`（保留实验条件/适用范围，不去掉限定词）
- `provenance`: `{para_id, page, section, evidence_quote, evidence_type, confidence, rationale}`
- `pubinfo`: `{paper_id, doi, title, authors, year, version}`

### Step 3 — 质量门禁核验与 TriG 导出（必跑）
```bash
python3 /skills/weekly-skill/scripts/verify_nanopubs.py \
  --result /app/output/result.json \
  --source-index /app/work/assertion_candidates.json \
  --case /input/case.json \
  --export-trig /app/output/nanopublications.trig
```
门禁会自动拦截：**空主客体、非受控词表关系、过宽长复合句、缺失条件或定位、伪造/不匹配 `evidence_quote`、来源元数据缺失与重复断言**。全部 `errors` 归零后收尾。
