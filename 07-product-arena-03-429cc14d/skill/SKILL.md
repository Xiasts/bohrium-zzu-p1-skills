---
name: reference-citation-manager
description: >
  Contract-first, field-level evidence academic reference and citation management skill for Harbor
  and local workspaces. Supports BibTeX/RIS/EndNote .enw/RefWorks .txt/CSV/JSON bibliographies,
  formal-first explainable deduplication while keeping same-author same-year papers separate,
  claim-level citation placement verified against immutable source excerpts, safe sequential &
  author-year sync (GB/T 7714-2015, IEEE, APA 7th, Chicago, Harvard, Vancouver), run-preserving
  DOCX patching, and non-blocking delivery auditing.
version: 4.0.0
tags: [citations, bibliography, deduplication, field-level-evidence, gbt7714, ieee, apa, docx-patching]
---

# Reference & Citation Manager (`v4.0.0`)

面向学术写作中的**参考文献与引用管理**任务，以**合同优先（Contract-First）、字段级原文证据（Field-Level Source Evidence）、零破坏精准修改（Zero-Destruction Edits）**为核心原则，直击四大评分焦点：**挂得对、编得顺、收得净、对得上**。

> **容器脚本入口**：评测容器安装于 `/skills/weekly-skill`，全部 4 个纯 Python 标准库脚本位于 `/skills/weekly-skill/scripts/`（本地调试用相对路径）。按需查阅 5 份参考手册：[`USAGE.md`](references/USAGE.md)、[`CITATION_STYLE_RULES.md`](references/CITATION_STYLE_RULES.md)、[`EVIDENCE_AND_PLACEMENT_GUIDE.md`](references/EVIDENCE_AND_PLACEMENT_GUIDE.md)、[`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)、[`EXAMPLES.md`](references/EXAMPLES.md)。

---

## 一、四项高分硬核准则

1. **契约优先与真实文件盘点**：严格遵循 `/input/case.json` 的 `output_contract` 与 `task.md`（若题目指定自定义字段名，以 `case.json` 为最高准绳，绝不强套自造字段覆盖契约）；永远先盘点真实文件，再传**显式主稿与文献库文件路径**，不盲扫无关材料。
2. **字段级原文证据闭环（Field-Level Source Evidence）**：
   - 每条参考文献的标题、作者、年份、刊名、卷期页、DOI 必须可回溯到输入文献记录的精确位置（`source_file` / `record_id`）；输入缺失的字段一律填 `"unreported"`（年份缺用 `"n.d."`）并记入 `uncertainty`，**严禁凭记忆编造 DOI、页码或刊名**。
   - 每个引用论断的匹配结论（`claim_source_links`）必须绑定输入不可变原文摘录（`source_excerpts` / `abstract`），标明 `status`（`supported` / `weak_or_partial` / `mismatch` / `metadata_only_unverified`）与真实 `evidence_locator`。
3. **论断级精准挂载与零误改**：
   - 新插入引文必须落在支撑该论断的具体句子所在段落内，拆分句末/段末堆叠 `[1-5]`，保持原文数值/单位/公式/`[0, 1]`/`[Table 1]` 原样不动；
   - **正式版优先去重（Formal-First）**：同 DOI 或同作者高相似题名归并时晋升期刊/会议正式版为 `kept_key` 记入 `merge_decisions`；同第一作者同年不同论文严禁误并，保留并记入 `non_merge_conflicts`（APA 自动加 `2024a/2024b`）；
   - **绝不盲改已有 `[N]` 编号**：正文仅含旧 `[N]` 时，默认不强行按库序乱重写；仅当核实 `[N] -> 文献条目` 一一对应（或库记录自带 `number`）后才重排。
4. **保样式定点交付与早落盘（预算 64 req / 900s）**：
   - `.docx` 原稿优先使用 `find`/`replace` 定点修补，保留原有上标 `<w:vertAlign w:val="superscript"/>`、斜体、超链接与未修改段落；
   - 拿到核心同步/核验结果后立即将完整 `output_contract` 字段写入 `/app/output/result.json`（先置 `status="partial"`），再完善证据定位、可编辑成稿与审计。

---

## 二、标准四步执行闭环

### Step 0 — 契约锁定、盘点分流与路径确认
```bash
python3 /skills/weekly-skill/scripts/inspect_inputs.py /input --out /app/work/input_manifest.json
```
精读 `/input/case.json`、`task.md` 与 `input_manifest.json`，锁定：`case_id`、`output_contract`、`requested_style`、`branch`（`docx_targeted_edit` / `text_manuscript_sync` / `lightweight_or_embedded`）、`primary_manuscript`、确切 `bibliographies` 路径与 `source_excerpts`。

### Step 1 — 文献去重与显式路径双向同步
- 若存在明确的 `\cite{}` 或带编号文献库需要批处理，传**显式文件路径**运行：
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript "/input/<PRIMARY_MANUSCRIPT>" \
  --bib "/input/<PRIMARY_BIB>" \
  --style "<REQUESTED_STYLE>" \
  --out /app/work/bib_sync.json
```
*(若为内嵌在 `case.json`/`task.md` 中的轻量任务，可传 `/input`；若稿件是纯 `[N]` 编号且已核实库序一一对应，再显式追加 `--remap-numbered`。)*

### Step 2 — 论断挂载核验、字段级证据填充与成品输出
1. 对照 `source_excerpts` 逐句核验引用支撑关系，拆分段落末尾堆积引用，检查新引文是否落在该论断所在段落；
2. 早落盘 `/app/output/result.json`（完整 `case_id` 与 `output_contract`，含 `claim_source_links`、`field_evidence`、`merge_decisions`、`non_merge_conflicts`、`uncertainty`、`change_log`）；
3. 输出对应可编辑稿件：
   - 文本/Markdown/TeX 分支：写出干净可并入论文的 `/app/output/synced_manuscript.md`（或题目指定文件名）；
   - `.docx` 分支：构造 `/app/work/docx_patches.json`（优先使用 `{"para_id": "P00X", "find": "...", "replace": "..."}` 以保留上标/斜体，并按需替换 `references_section`）运行：
     ```bash
     python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
       --docx "/input/<PRIMARY_DOCX>" \
       --patches /app/work/docx_patches.json \
       --out /app/output/edited_manuscript.docx \
       --render-dir /app/work/docx_preview
     ```
     *(无 LibreOffice 时自动记录 `skipped_tool_unavailable` 并保留已修补 `.docx`。)*

### Step 3 — 非阻塞交付审计与终态确认
```bash
python3 /skills/weekly-skill/scripts/audit_delivery.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --manifest /app/work/input_manifest.json
```
确认 `valid: true` 并检查 `warnings`（编号连续性、悬空引用、残留 `\cite{}`、段末堆积、`.docx` 成品存在性）。存在缺失文献或待作者确认冲突时诚实保持 `status="partial"`，全部闭环后更新 `status="success"` 收尾。
