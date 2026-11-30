---
name: reference-citation-manager
description: >
  Contract-first, zero-fabrication academic reference and citation management skill for Harbor and
  local workspaces. Handles multi-format bibliographies (BibTeX, RIS, EndNote .enw, RefWorks .txt,
  CSV, JSON), formal-first explainable deduplication (arXiv vs journal/conference merge while keeping
  same-author same-year papers separate), claim-level citation placement (breaking paragraph-end
  citation dumps and verifying against immutable source excerpts), bidirectional sequential &
  author-year numbering sync (GB/T 7714-2015, IEEE, APA 7th, Chicago, Harvard, Vancouver, BibTeX),
  and format-preserving targeted DOCX patching plus non-blocking delivery auditing.
version: 3.0.0
tags: [citations, bibliography, deduplication, gbt7714, ieee, apa, docx-patching, reference-sync]
---

# Reference & Citation Manager (`v3.0.0`) — 文献去重、论断挂载与双向引用同步技能

本 Skill 面向学术写作与审校中的**参考文献与引用管理**任务，严格遵循合同优先（Contract-First）、事实零编造（Zero-Fabrication）、定向保格式修改（Targeted Edit）与非阻塞诊断原则，重点突破四大高分核心问题：
1. **挂得对（Claim-Level Placement）**：拒绝“段末/句末堆叠 `[1-5]`”，按背景事实、方法算子出处、对比基线指标将引文精准挂到具体论断句，并与输入不变证据/原文片段（`source_excerpts`）逐句核验主题一致性。
2. **收得净（Formal-First Deduplication）**：自动将预印本（arXiv/bioRxiv/SSRN）与正式期刊/会议版归并并**优先保留正式版为主记录**，补全缺失字段并输出 `merge_decisions`；对**同第一作者同年份不同题名**严禁误并，独立保留并写入 `non_merge_conflicts`（APA 自动加 `2024a/2024b`）。
3. **编得顺（Bidirectional Sync）**：增删调序或跨章合并后，同步更新正文引用、`[2, 3]` / `[2-4]` 连号压缩、图表注/附录交叉引用以及文末文献表（支持 `gbt7714`、`ieee`、`apa`、`chicago`、`harvard`、`vancouver`、`bibtex`）。
4. **交得稳（Targeted DOCX + Clean Delivery）**：遇到 `.docx` 原稿时只定点修补相关段落并保留原始 XML 样式/表格/页眉页脚；无论何种输出契约，均早落盘 `status="partial"` 并交出可直接编辑的终稿与完整溯源字段。

> **容器脚本约定**：在评测容器 `/skills/weekly-skill` 下直接调用 `/skills/weekly-skill/scripts/` 中全部纯标准库脚本：`inspect_inputs.py`、`bib_manager.py`、`docx_citation_patcher.py`、`audit_delivery.py`（本地调试用相对路径）。详细规则见 `references/` 目录。

---

## 一、三路场景自适应分流（Contract-First）

运行前优先以 `/input/case.json` 中的 `output_contract` 与 `task.md` 要求为准，并按 `inspect_inputs.py` 探测的 `branch` 分流：

| 分支 (`branch`) | 典型输入特征 | 处理策略 |
|---|---|---|
| **`docx_targeted_edit`** | `/input` 含 `.docx` 原稿 | 先抽 `P001..Pnnn` 段落锚点 → 用 `bib_manager.py` 去重与映射 → 仅对目标段落和参考文献节生成 `patches.json` → 用 `docx_citation_patcher.py` 定点改 `.docx` 并尝试渲染预览，同时产出 `/app/output/result.json` 与同步文本副本 |
| **`text_manuscript_sync`** | `/input` 含 `.tex`/`.md`/`.txt`/`.pdf` 稿件 + `.bib`/`.ris`/`.enw`/`.json`/`.csv` | 运行 `bib_manager.py sync` 完成去重、顺序/著者-年重排，再人工逐句检查段落末尾集中引用拆挂与 `claim_source_links` 一致性，输出 `/app/output/result.json` 与 `/app/output/synced_manuscript.md` |
| **`lightweight_or_embedded`** | 材料内嵌于 `case.json`/`task.md`，或仅要求局部引用核查/格式转换 | 直接从 `case.json`/`task.md` 抽条与格式化核验，不强迫走复杂外部转换；严格填充 `output_contract` 指定字段与 `uncertainty` |

---

## 二、不可突破的四条事实红线

1. **绝不凭记忆编造文献元数据**：DOI、卷（volume）、期（number）、起止页码、出版年或期刊名若输入中不存在，统一写 `"unreported"` 并记入 `uncertainty` 或 `author_confirmation_needed`，严禁靠先验知识补齐。
2. **绝不删除或篡改未授权悬空引用**：遇到库中无匹配的 `\cite{missing}`、悬空 `[99]` 或论断与所引文献主题明显不符的条目，保留原占位或标为 `status="mismatch"` / `dangling_keys`，在 `uncertainty` 中请作者确认。
3. **仅按真实材料与 `source_excerpts` 判定论断支撑**：每条 `claim_source_links` 必须写明依据来自哪篇输入文献的标题/摘要/原文片段；非引用方括号如数学区间 `[0, 1]`、年份 `[2024]`、`[Table 1]` 原样保留，不得误删。
4. **早落盘防超时（预算 64 req / 900s）**：拿到同步与去重结果后立即将符合 `output_contract` 的初版写入 `/app/output/result.json`（`status="partial"`），再细化论断级拆挂、`.docx` 修补与最终审计。

---

## 三、标准四步执行闭环

### Step 0 — 全量输入盘点、契约锁定与分流识别
```bash
python3 /skills/weekly-skill/scripts/inspect_inputs.py /input --out /app/work/input_manifest.json
```
核对返回摘要中的 `case_id`、`requested_style`、`required_fields`、`branch`、`primary_manuscript`、`bibliographies` 与 `source_excerpts`；同步精读 `/input/case.json` 与 `/input/task.md` 中的特殊体裁、标点或文件命名约定。

### Step 1 — 文献解析、正式版优先去重与双向同步
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript /input \
  --bib /input \
  --style "<REQUESTED_STYLE>" \
  --out /app/work/bib_sync.json
```
*(若有多份独立稿件或库文件，将 `--manuscript` / `--bib` 指向实际主文件路径；`style` 取 Step 0 返回的 `requested_style`，如 `gbt7714`、`ieee`、`apa`、`chicago`、`harvard`、`vancouver`。)*
检查 `/app/work/bib_sync.json` 中的：`dedup.merge_decisions`、`dedup.non_merge_conflicts`、`dangling_keys`、`uncited_keys`、`placement_warnings` 与 `synced_manuscript`。

### Step 2 — 论断级精准拆挂、产物生成与早落盘
1. **拆解“段末打包引用”**：若 `placement_warnings` 或原文段落末尾堆叠多条引用（如句末 `[1-4]`），结合文献题目/摘要/原文摘录逐句重定位（详细正反例见 [`references/CLAIM_PLACEMENT_AND_AUDIT_GUIDE.md`](references/CLAIM_PLACEMENT_AND_AUDIT_GUIDE.md)），并填写 `claim_source_links`。
2. **保存结构化 JSON 与可编辑终稿**：
   - 先写入 `/app/output/result.json`（严格保留 `case_id` 与 `output_contract` 全部字段，初版置 `status="partial"`）；
   - 若为 `text_manuscript_sync`，同时写出可直接并入论文的 `/app/output/synced_manuscript.md`（正文 + 同步格式化参考文献表）；
   - 若为 `docx_targeted_edit`，构造 `/app/work/docx_patches.json`（仅改需插入/重排引用的 `para_id` 及 `references_section`）并执行定点修补与可选预览渲染：
     ```bash
     python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
       --docx "<PRIMARY_DOCX_PATH>" \
       --patches /app/work/docx_patches.json \
       --out /app/output/edited_manuscript.docx \
       --render-dir /app/work/docx_preview
     ```
     *(无 LibreOffice 时脚本会自动跳过渲染并记录 `skipped_tool_unavailable`，不影响主结果。)*

### Step 3 — 非阻塞交付审计与终态确认
```bash
python3 /skills/weekly-skill/scripts/audit_delivery.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --manifest /app/work/input_manifest.json
```
核对 `valid: true` 及 `warnings`（编号连续性、悬空引用、残留 `\cite{}`、段落末尾打包告警、`.docx` 成品存在性）。若有实际缺口（缺失文献、真实悬空 key、待确认元数据）则诚实保持 `status="partial"` 并写清 `uncertainty`；全部闭环后更新 `status="success"` 并复核输出后收尾。

---

## 四、按需查阅的参考资源索引（`references/`）

- 引文格式细则（GB/T 7714-2015 / IEEE / APA 7th / Chicago / BibTeX）：[`CITATION_STYLE_RULES.md`](references/CITATION_STYLE_RULES.md)
- 去重、正式版晋升与同作者同年冲突判定矩阵：[`DEDUP_AND_CONFLICT_MATRIX.md`](references/DEDUP_AND_CONFLICT_MATRIX.md)
- 论断级精准挂载与原文依据核验指南：[`CLAIM_PLACEMENT_AND_AUDIT_GUIDE.md`](references/CLAIM_PLACEMENT_AND_AUDIT_GUIDE.md)
- Word (`.docx`) 定点修补与渲染预览规范：[`DOCX_EDITING_AND_PREVIEW_GUIDE.md`](references/DOCX_EDITING_AND_PREVIEW_GUIDE.md)
- 输入契约适配与标准化 JSON/Markdown 模板：[`OUTPUT_CONTRACT_AND_TEMPLATES.md`](references/OUTPUT_CONTRACT_AND_TEMPLATES.md)
- 常见异常与退化处置表（12 类故障）：[`FAILURE_MODES_AND_FALLBACKS.md`](references/FAILURE_MODES_AND_FALLBACKS.md)
- 完整端到端合成教学示例：[`WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)
- 快速用法、简例与兼容指南：[`USAGE.md`](references/USAGE.md)、[`EXAMPLES.md`](references/EXAMPLES.md)、[`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)、[`CITATION_STYLES_AND_DEDUP_GUIDE.md`](references/CITATION_STYLES_AND_DEDUP_GUIDE.md)
