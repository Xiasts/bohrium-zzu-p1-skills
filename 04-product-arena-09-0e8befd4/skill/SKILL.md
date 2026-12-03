---
name: nanopublication-extractor
description: >
  Native DeepSeek scientific reading + coverage-first atomic claim decomposition (quantitative claims,
  methodological findings, and limitations/negative results) into separated assertion/provenance/pubinfo
  graphs, strict output_contract schema alignment, whitespace-tolerant JATS/PDF evidence
  reconciliation, and 4-graph RDF TriG export.
version: 4.0.0
tags: [nanopublication, claim-extraction, evidence-reconciliation, provenance, trig, rdf]
---

# Nanopublication Extractor — 原子科研断言拆解与四图谱溯源技能

本 Skill 面向科研文献 Nanopublication 构建任务，坚持**原生深度通读优先 + 覆盖优先三轴拆解 + 三图谱严格分离 + 空格容错证据对账**，精准解决四大高发扣分痛点：
1. **读得全且细**：先原生通读 `/input` 真实论文全文，全面捕获**定量结论、方法学发现与局限/负面结果**，把并列/对比复合句拆为单一可证伪原子命题，并把条件锁入 `qualifiers`；
2. **对得上**：绑定 `para_id`、`page`、`section` 与最短充分原文 `evidence_quote`，严格区分 4 类 `evidence_type`，并用空格容错对账消除 JATS XML 与 PDF 线性化空格导致的假拒绝；
3. **追得回**：完整跟踪 `pubinfo`（`paper_id` / `doi` / `title` / `authors` / `year`），缺失项一律诚实标 `"unreported"`；
4. **读得懂**：采用 21 词受控关系词表、严格分离 `assertion` / `provenance` / `pubinfo` 子对象、严格对齐 `case.json` `output_contract`，并导出标准 4-graph RDF TriG。

> **容器路径约定**：脚本固定于 `/skills/weekly-skill/scripts/`，统一以 `python3 -B /skills/weekly-skill/scripts/...` 调用（零 `__pycache__`）。深度参考指南：
> - [`references/ATOMIC_ASSERTION_RULES.md`](references/ATOMIC_ASSERTION_RULES.md)（三轴覆盖优先、并列复合句原子拆分与 `qualifiers` 条件守恒规则）
> - [`references/CONTROLLED_PREDICATES_AND_EVIDENCE.md`](references/CONTROLLED_PREDICATES_AND_EVIDENCE.md)（21 个受控关系谓词精确语义、4 类 `evidence_type` 判别与最短充分证据规则）
> - [`references/TRIG_RDF_AND_SCHEMA_GUIDE.md`](references/TRIG_RDF_AND_SCHEMA_GUIDE.md)（`output_contract` 契约对齐、分离三图谱结构与 4-graph TriG 序列化规范）
> - [`references/FAILURE_MODES_10.md`](references/FAILURE_MODES_10.md)（Nanopublication 抽取 10 大高频失效模式与防线）
> - [`references/WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)（完整端到端合成教学示例）
> - [`references/NANOPUB_DECOMPOSITION_GUIDE.md`](references/NANOPUB_DECOMPOSITION_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md)、[`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)

---

## 一、核心原则（不可违反）

1. **原生优先通读 `/input`（`prepare_assertions.py` 仅作辅助索引）**：
   - 模型**必须先原生直接阅读 `/input` 下的真实论文文件**（`.xml`/`.nxml`/`.jats`/`.md`/`.txt`/`.tex`/`.pdf`），通盘掌握正文中的定量实验数据、方法设计、消融结果以及局限/负面发现；
   - `prepare_assertions.py` 提供准确的段落编号（`P001...`）、`page`/`section` 定位、`pubinfo_hints` 与高精度关系候选提示；
   - **切勿只机械照搬脚本 `candidates` 列表**而漏掉隐含在实验方法、表格正文或讨论局限中的重要断言。
2. **严格隔离输入指令与科学语料**：
   - `/input/case.json` 与 `/input/task.md` **仅**用于读取 `case_id`、`output_contract`（必填字段与属性类型）以及任务要求；
   - **严禁**把提示词说明、合同字段或输出格式样例当成论文科研断言抽取；
   - 仅当 `/input` 目录内没有任何独立论文文件时，才允许读取 `case.json` 中显式内嵌的科学正文（脚本自动通过文件名黑名单与内容指纹剔除 `prompt` 与指令模板）。
3. **覆盖优先（`coverage-first`）三轴原子拆解与三图谱分离**：
   - **轴 1 — 定量结论**：数值指标、百分比、统计显著性（`p` 值/置信区间）、消融差值与样本量；
   - **轴 2 — 方法学发现**：实验协议、数据集、模型架构、对比基线与关键组件角色；
   - **轴 3 — 局限与负面结果**：失效边界（`fails_under`）、反驳趋势（`contradicts`）、无显著差异或计算开销；
   - **一断言一命题**：每条 `assertion` 只承载单一独立命题 `(subject, relation, object, qualifiers, statement)`；并列复合句必须拆分，温度/气氛/数据集/基线必须锁入 `qualifiers`；
   - **三图谱严格分离**：每条 Nanopublication 必须独立包含 **`assertion`**、**`provenance`** 与 **`pubinfo`** 三个子对象，绝不平铺混写。
4. **受控关系词表、4 类证据分级与不造假原则**：
   - `assertion.relation` 优选受控集合：`{increases, decreases, improves, outperforms, causes, correlates_with, inhibits, requires, fails_under, reports_value, supports, contradicts, uses, measured_on, characterizes, predicts, achieves, compares_to, depends_on, part_of, associated_with}`；
   - 不得自造 `"makes_better"` 等自由动词短语；
   - `provenance.evidence_type` 严格区分：`direct_measurement`（本文直接测量）、`author_claim`（方法设计/定性主张/局限陈述）、`cited_work`（转引 `[N]` / `et al.`，绝不冒充本文发现）与 `inference`（间接推论，标 `confidence="low|medium"`）；
   - `pubinfo` 中缺失 `doi`、`year`、`authors` 一律填 `"unreported"` 并列入 `uncertainty`，严禁凭训练记忆捏造元数据。

---

## 二、标准执行流程（预算 45–64 req / 900s）

### Step 0 — 读取输入契约并原生通读论文
读取 `/input/case.json` 与 `/input/task.md`，确认：
- `case_id`、`output_contract` 全字段名与属性类型；
- `/input/` 下的实际论文文件列表，随即**直接原生通读论文内容**，梳理定量结论、方法学设计与局限/负面结果三轴清单。

### Step 1 — 段落溯源索引与高精度候选准备（1 条命令）
```bash
python3 -B /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
```
- 自动排除 `case.json`/`task.md` 提示词模板（仅无独立论文文件时安全回退显式内嵌正文）；
- 支持 `.pdf`/`.xml`/`.nxml`/`.jats`/`.docx`/`.md`/`.txt`/`.tex`/`.json`，输出 `paragraphs`（`P001...`、`page`、`section`）、`pubinfo_hints` 与高精度 `candidates`；
- 若返回 `encrypted`、`missing_file` 或 `empty_input`，立即参照 `references/FALLBACK_PLAYBOOK.md` 诚实写入对应 `status` 并记录原因。

### Step 2 — 三轴原子拆解、证据挂载与早落盘
结合 Step 0 原生通读理解与 Step 1 `assertion_candidates.json` 的 `para_id` 索引：
1. **早落盘防超时**：先向 `/app/output/result.json` 写出带 `status="partial"` 与 `output_contract` 全字段的初始骨架；
2. **三轴原子补全**：逐条拆分并列复合句，补全定量、方法学与局限/负面原子断言，避免漏掉重要段落或表注结论；
3. **最小充分证据与三图谱分离**：为每条断言绑定精确 `para_id`、`page`、`section`、最短充分原文 `evidence_quote`（兼容 JATS 行内标签与 PDF 断词/线性化空格）、`evidence_type` 与完整 `pubinfo`。

### Step 3 — 非阻断契约门禁、空格容错对账与 TriG 导出（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/verify_nanopubs.py \
  --result /app/output/result.json \
  --source-index /app/work/assertion_candidates.json \
  --case /input/case.json \
  --export-trig /app/output/nanopublications.trig
```
- **非阻断门禁**：默认模式下仅在真实契约/JSON 失败（文件缺失/非法 JSON、`case_id` 不匹配或缺失、缺失 `output_contract` 显式必填字段、非法 `status`）时返回退出码 `1`；其余质量检查（字段类型、`assertion`/`provenance`/`pubinfo` 分离结构、受控谓词、长复合句、空格容错引文对账、重复候选）写入 `warnings` 与 `reconciliation_summary`（追加 `--strict` 可升格阻断）。
- **空格容错证据对账**：自动规范化连字、连字符断行与 JATS/PDF 线性化空格差异（如 `0 . 25 eV` vs `0.25 eV`），避免误杀真实引文。确认 `errors` 归零、可修复告警已核实且 TriG 正常导出后，更新最终诚实 `status`（`success` / `partial`）结束。

---

## 三、三轴覆盖、图谱结构与门禁速查表

### 3.1 覆盖优先三轴自查清单
| 覆盖轴 | 必抓信息 | 典型受控关系 | 常见漏项提醒 |
|---|---|---|---|
| **定量结论** | 指标数值、`%`、`p` 值、CI、消融差值、`n` | `increases`, `decreases`, `improves`, `outperforms`, `achieves`, `reports_value` | 不可把多指标塞入一条 `object` |
| **方法学发现** | 数据集、协议、架构、对比基线、组件作用 | `uses`, `measured_on`, `compares_to`, `characterizes`, `depends_on`, `part_of` | 勿仅依赖候选正则而跳过 Methods 段 |
| **局限与负面** | 失效边界、退化条件、阴性/无显著结果、开销 | `fails_under`, `contradicts`, `requires` | 必查 Discussion / Limitations 段落 |

### 3.2 分离三图谱必填字段与退出码规范
| 子对象 | 核心字段 | 缺失/异常处理 |
|---|---|---|
| `assertion` | `subject`, `relation`, `object`, `qualifiers`, `statement` | 单命题原子句（≤ 35 词），条件锁入 `qualifiers` |
| `provenance` | `para_id`, `page`, `section`, `evidence_quote`, `evidence_type`, `confidence` | 最短充分原文引文；转引 `[N]` 标 `cited_work` |
| `pubinfo` | `paper_id`, `doi`, `title`, `authors`, `year` | 未提供一律填 `"unreported"` 并记入 `uncertainty` |

| 校验退出码 | 触发场景 |
|---|---|
| `exit 1`（默认阻断） | 文件缺失/非 UTF-8/非法 JSON、`case_id` 缺失或不匹配、缺失 `output_contract` 显式必填字段、非法 `status` |
| `exit 0`（默认告警） | 受控词表偏差、引文空格/匹配警告、类型提示、`uncertainty` 建议、重复候选（追加 `--strict` 时升格 `exit 1`） |


