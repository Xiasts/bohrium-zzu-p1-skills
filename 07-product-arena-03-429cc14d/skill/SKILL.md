---
name: reference-citation-manager
description: >
  Contract-first academic reference and citation manager focused on claim-in-paragraph placement,
  immutable excerpt verification, formal-first deduplication (keeping same-author same-year works
  separate), explicit-path multi-format sync, safe [N] read-only diagnostics, run-preserving DOCX
  patching, and non-blocking delivery auditing.
version: 4.1.0
tags: [citations, bibliography, deduplication, excerpt-verification, gbt7714, ieee, apa, docx]
---

# Reference & Citation Manager

面向学术写作中的**参考文献与引用管理**任务，围绕**契约优先、论断级同段挂载、不可变原文摘录核验、正式版优先去重、非阻塞审计**构建高分闭环。

> **容器脚本入口**：位于 `/skills/weekly-skill/scripts/`（`bib_manager.py` 与显式路径 `docx_citation_patcher.py`）。参考手册：[`USAGE.md`](references/USAGE.md)、[`CITATION_STYLES_AND_DEDUP_GUIDE.md`](references/CITATION_STYLES_AND_DEDUP_GUIDE.md)、[`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)、[`EXAMPLES.md`](references/EXAMPLES.md)。

---

## 一、五项核心准则

1. **契约锁定与显式文件路径（绝不盲猜 `cands[0]`）**：
   - 先精读 `/input/case.json` 与 `task.md`，锁定 `case_id`、`output_contract` 全字段名与目标引文格式；
   - **`task.md`/`case.json` 提示模板绝不当作待同步正文或文献库**；
   - 盘点 `/input` 真实文件后，永远向脚本传**显式主稿与文献库路径**（绝不依赖目录字母序盲挑 `cands[0]`）。
2. **论断级同段挂载（Claim-in-Paragraph Placement）**：
   - 新插入引文必须紧贴被支撑的论断句，落在**同一段落内**，拆分句末/段末堆叠 `[1-5]`；
   - 严禁把自测实验数值错误归功于基线文献，保持原文数值、单位、`[0, 1]` 与 `[Table 1]` 原样不动。
3. **不可变原文摘录核验与零编造**：
   - 对照输入 `source_excerpts`/摘要逐条核验 `claim_source_links`，如实标出 `supported`、`weak_or_partial`、`mismatch` 或 `metadata_only_unverified` 并填写 `evidence_locator`；
   - 输入缺失的 DOI、页码或刊名一律填 `"unreported"`（年份缺用 `"n.d."`）并写入 `uncertainty`，**严禁凭记忆补造**。
4. **Formal-First 去重与安全 `[N]` 处理**：
   - 同 DOI 或高相似同作者题名合并时**晋升期刊/会议正式版为 `kept_key`** 记入 `merge_decisions`；
   - 同第一作者同年不同论文严禁误并，独立保留并记入 `non_merge_conflicts`（APA 自动标 `2024a/2024b`）；
   - **绝不按 `.bib` 文件顺序盲猜 `[1]/[3]`**：仅当存在明确编号参考文献表映射（或 `--ref-map`）时才重排 `[N]`；否则保留原稿不动并输出只读诊断。
5. **纯净交付（Zero In-Body Comparison / Meta Gain Bloat）**：
   - 成稿仅输出干净学术正文与参考文献表，**零正文对比块、零 Meta Gain 自夸段**。

---

## 二、标准执行流程（预算 64 req / 900s）

### Step 1 — 显式路径文献去重与同步
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript "/input/<EXPLICIT_MANUSCRIPT>" \
  --bib "/input/<EXPLICIT_BIB>" \
  --style "<REQUESTED_STYLE>" \
  --out /app/work/bib_sync.json
```
*(若已核实 `[N]->key` 映射可追加 `--ref-map /app/work/ref_map.json`；仅当目录无独立语料文件时才传 `/input` 走内嵌抽取。)*

### Step 2 — 论断核验、早落盘与可编辑输出
1. 对照 `source_excerpts` 填全 `claim_source_links` 与 `uncertainty`，写出完整 `/app/output/result.json`（严格对齐 `output_contract`）；
2. 文本/TeX 分支输出干净 `/app/output/synced_manuscript.md`；
3. `.docx` 分支先 `inspect` 获取 `P001..Pnnn` 锚点，再用 `find`/`replace` 保上标/斜体定点修补：
   ```bash
   python3 /skills/weekly-skill/scripts/docx_citation_patcher.py inspect "/input/<EXPLICIT_DOCX>" --out /app/work/docx_anchors.json
   python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
     --docx "/input/<EXPLICIT_DOCX>" --patches /app/work/docx_patches.json --out /app/output/edited_manuscript.docx
   ```

### Step 3 — 非阻塞交付审计
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py audit --result /app/output/result.json --case /input/case.json
```
`audit` 仅在 JSON 损坏、`case_id` 不符、缺失 `output_contract` 必填键或非法 `status` 时返回 `exit 1`；编号顺序、悬空或段末堆积等质量诊断输出为 `warnings` 且返回 `exit 0`（加 `--strict` 才拦截）。存在待确认冲突或缺失摘录时诚实保持 `status="partial"`，全部闭环后置 `status="success"`。
