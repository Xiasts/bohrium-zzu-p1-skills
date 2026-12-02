---
name: nanopublication-extractor
description: >
  Coverage-first atomic scientific claim decomposition (quantitative claims, methodological findings,
  and limitations/negative results) into separated assertion/provenance/pubinfo graphs, strict
  output_contract schema alignment, whitespace-tolerant JATS/PDF evidence reconciliation, and
  4-graph RDF TriG export.
version: 2.1.0
tags: [nanopublication, coverage-first, claim-extraction, evidence-reconciliation, provenance, trig, rdf]
---

# Nanopublication Extractor

原子科研断言拆解与四图谱溯源技能。脚本位于 `/skills/weekly-skill/scripts/`。指南见 [`references/NANOPUB_DECOMPOSITION_GUIDE.md`](references/NANOPUB_DECOMPOSITION_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md)、[`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

## 一、核心准则

1. **指令隔离**：`/input/case.json` 与 `task.md` 仅用于读取 `case_id`、`output_contract` 与任务约束，绝不把提示词模板当作科研语料；仅当 `/input` 无独立论文文件时允许显式内嵌正文回退（自动黑名单+内容指纹过滤）。
2. **覆盖优先（`coverage-first`）三轴原子拆解**：必须同时捕获**定量结论（`quantitative`）**、**方法学发现（`methodological`）** 与 **局限/负面结果（`limitation_or_negative`）**，拆开并列复合句并锁定 `qualifiers`。每条严格分离 **`assertion`**（`subject`, `relation`, `object`, `qualifiers`, `statement`）、**`provenance`**（`para_id`, `page`, `section`, `evidence_quote`, `evidence_type`, `confidence`）与 **`pubinfo`**（`paper_id`, `doi`, `title`, `authors`, `year`，缺失填 `"unreported"`）。
3. **受控词表与 4 类证据**：`relation` ∈ `{increases, decreases, improves, outperforms, causes, correlates_with, inhibits, requires, fails_under, reports_value, supports, contradicts, uses, measured_on, characterizes, predicts, achieves, compares_to, depends_on, part_of, associated_with}`；`evidence_type` ∈ `{direct_measurement, author_claim, cited_work, inference}`。
4. **契约对齐（`schema-consistency`）**：严格匹配 `case.json` `output_contract` 字段与类型，尽早写入 `status="partial"` 结果防超时。

## 二、执行流程

1. **Step 0 — 读取契约**：读 `/input/case.json` 与 `task.md`，锁定 `case_id`、`output_contract` 与文献路径。
2. **Step 1 — 候选抽取（1 req）**：
   ```bash
   python3 /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
   ```
   支持 `.xml`/`.nxml`/`.jats`、`.pdf`、`.docx`、`.md`、`.txt`、`.tex`、`.json` 及 `/input` 目录，输出三轴 `coverage_summary`、`pubinfo_hints` 与段落索引；异常按 `FALLBACK_PLAYBOOK.md` 处置。
3. **Step 2 — 原子拆解与早落盘**：基于 `assertion_candidates.json` 生成三轴原子 `nanopublications` 并写 `/app/output/result.json`。
4. **Step 3 — 契约校验与 TriG 导出（1 req）**：
   ```bash
   python3 /skills/weekly-skill/scripts/verify_nanopubs.py \
     --result /app/output/result.json --source-index /app/work/assertion_candidates.json \
     --case /input/case.json --export-trig /app/output/nanopublications.trig
   ```
   默认仅在文件缺失/非法 JSON、`case_id` 不匹配、缺失 `output_contract` 必填字段或非法 `status` 时返回 `1`；启发式问题与空格容错（兼容 JATS/PDF 空格差异）对账写入 `warnings` 与诊断字段（加 `--strict` 升格阻断）。确认后更新最终 `status` 结束。
