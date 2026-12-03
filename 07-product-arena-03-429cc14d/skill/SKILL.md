---
name: reference-citation-manager
description: >
  Native-reading academic reference and citation manager (v4.0.0) focused on claim-in-paragraph
  placement, immutable excerpt verification, formal-first deduplication (keeping same-author
  same-year works separate), multi-format BibTeX/RIS/.enw/CSV/JSON sync, safe [N] read-only
  diagnostics, run-preserving DOCX patching, and non-blocking delivery auditing.
version: 4.0.0
tags: [citations, bibliography, deduplication, excerpt-verification, gbt7714, ieee, apa, docx]
---

# Reference & Citation Manager (`v4.0.0` · Native-Reading + Evidence-First)

本 Skill 面向科研写作中的**参考文献核验、引文插入与格式同步**任务，采用 **Native Reading First（先原生通读 `/input` 真实主稿、文献库与不可变摘录，再用脚本辅助去重/同步/保样式修补）** 的高分范式。

> **容器脚本入口**：`/skills/weekly-skill/scripts/bib_manager.py` 与 `/skills/weekly-skill/scripts/docx_citation_patcher.py`。
> **完整可复用参考库（按需直查）**：
> - 引文格式细则与字段映射（GB/T 7714 / IEEE / APA / Chicago / Harvard / Vancouver）：[`CITATION_STYLE_RULES.md`](references/CITATION_STYLE_RULES.md)
> - 论断级同段挂载与不可变摘录核验细则：[`CLAIM_PLACEMENT_AND_EXCERPTS.md`](references/CLAIM_PLACEMENT_AND_EXCERPTS.md)
> - Formal-First 去重与格式概览：[`CITATION_STYLES_AND_DEDUP_GUIDE.md`](references/CITATION_STYLES_AND_DEDUP_GUIDE.md)
> - 10 类失效模式与边界防线：[`FAILURE_MODES_10.md`](references/FAILURE_MODES_10.md) 与 [`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)
> - 接口说明与全流程合成示范：[`USAGE.md`](references/USAGE.md)、[`EXAMPLES.md`](references/EXAMPLES.md)、[`WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)

---

## 一、五项不可妥协的高分铁律

1. **原生通读 `/input` 真实材料 + 隔离提示模板**：
   - 先读 `/input/case.json` 与 `task.md` 锁定 `case_id`、`output_contract` 全字段与目标引文格式；再直接列出并通读 `/input` 真实主稿、文献库（`.bib`/`.ris`/`.enw`/`.txt`/`.csv`/`.json`）与 `source_excerpts`；
   - **`task.md` 与 `case.json` 提示模板绝不当作待同步正文或文献库**（仅当目录无独立文件时才走内嵌抽取）；调用 `bib_manager.py` 时优先传具体文件路径（如 `/input/manuscript.tex`），传入目录 `/input` 时脚本自动排除提示/摘录/README 文件并优先选定主稿。
2. **论断级同段挂载（Claim-in-Paragraph Placement）**：
   - 新插入引文必须紧贴支撑该论断的具体句子，落在**同一段落内**（严禁把引文挂到邻段、摘要或图注末尾）；
   - 拆散段末堆叠 `[1-5]`；严禁把本文自测实验数值错误归功于基线文献；保持原文数值、单位、`[0, 1]` 与 `[Table 1]` 原样不动。
3. **不可变原文摘录核验与零编造**：
   - 对照输入 `source_excerpts`/摘要逐条核验 `claim_source_links`，如实标出 `supported`、`weak_or_partial`、`mismatch` 或 `metadata_only_unverified` 并填写 `evidence_locator`（如 `source_excerpts.json:smith2024_pub`）；
   - 遇到 `mismatch` 时**绝不伪造支撑或私删引用**，保留原位并在 `uncertainty` 提示作者；
   - 输入缺失的 DOI、卷期或页码一律填 `"unreported"`（缺年份用 `"n.d."`）写入 `uncertainty`，**严禁凭记忆补造**。
4. **Formal-First 去重与安全 `[N]` 处理**：
   - 同 DOI 或高相似同作者题名归并时，**晋升期刊/会议正式版为 `kept_key`** 记入 `merge_decisions`（并从预印本回填缺失字段）；
   - 同第一作者同年不同题名论文严禁误并，独立保留并记入 `non_merge_conflicts`（APA 自动标 `2024a/2024b`）；
   - **绝不按 `.bib` 文件顺序盲猜 `[1]/[3]`**：仅当稿件含可匹配编号参考文献表或提供 `--ref-map` 时才重排 `[N]`；否则保留原稿不动并输出只读 `numeric_diagnostics`。
5. **纯净交付（Zero In-Body Comparison / Meta Gain Bloat）**：
   - 成稿（`synced_manuscript` / `synced_manuscript.md` / `edited_manuscript.docx`）仅含干净学术正文与参考文献表，**零 `Before vs After` 对比块、零 `Meta Gain` 自夸段**。

---

## 二、核心格式与摘录判定速查（直接内化，不走多余空转）

| 维度 | 规范要点 |
|---|---|
| **GB/T 7714—2015** | 顺序编码 `[1]`、`[1, 2]`、`[2-5]`；类型 `[J]/[C]/[M]/[D]/[EB/OL]`；作者 3 人全列，4+ 人取前 3 加 `，等` / `, et al` |
| **IEEE / Vancouver** | IEEE 独立方括号 `[1], [2]`；Vancouver 连续压缩 `[1-3]`、文末无 `[J]` |
| **APA 7th / Harvard** | `(Smith, 2024)` / `(Smith & Zhang, 2024)` / `(Smith et al., 2024)`；同作者同年 `(2024a, 2024b)`；文末按一作姓氏字母序 |
| **`claim_source_links`** | 仅填 `supported`（附 `evidence_locator`）、`weak_or_partial`、`mismatch`（不伪造不私删）或 `metadata_only_unverified` |
| **字段级溯源 & 缺失值** | 保留 `source_file` / `record_id`；缺 DOI/刊名/页码写 `"unreported"`，缺年份写 `"n.d."`，严禁脑补 |

---

## 三、多格式输入与 `[N]` 编号安全边界

- **多格式解析**：`bib_manager.py` 原生支持 `.bib`（含嵌套花括号）、RIS（`SP`/`EP` 乱序）、EndNote `.enw`、RefWorks `.txt`、`.csv` 与 `.json`；
- **无编号 `[N]` 只读诊断**：正文仅含 `[3]`/`[1]` 且无匹配编号参考文献表或 `--ref-map` 时，输出 `mode: "read_only_diagnostics"` 并保留正文原样不动，绝不按 `.bib` 条目顺序或刊期 `number` 盲猜重排；
- **非引文括号保护**：数学区间 `[0, 1]`、年份 `[2024]`、`[Table 1]`、`[Fig. 2]` 全程自动跳过，不被误判为悬空引用或重编号；
- **文末参考文献区保护**：正文同步前自动切分 trailing `References`/`Bibliography`/`参考文献` 区，正文重排正则绝不破坏文末已有参考列表。

---

## 四、四步轻量执行闭环（64 req / 900s 预算）

### Step 0 — 原生通读 `/input` 资产与契约
先读 `/input/case.json`、`task.md`（提取 `case_id`、`output_contract` 与要求引文格式），再盘点并原生通读真实主稿、文献库与 `source_excerpts`。

### Step 1 — 显式路径（或已过滤目录）文献去重与同步
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript /input/manuscript.tex \
  --bib /input/refs.bib \
  --style gbt7714 \
  --out /app/work/bib_sync.json
```
*(若主稿名为 `paper.md`/`draft.docx` 或直接传 `--manuscript /input --bib /input` 均可正常安全运行，绝不因多文件目录崩溃；若已核实 `[N]->key` 映射可追加 `--ref-map /app/work/ref_map.json`。)*

### Step 2 — 论断级核验、早落盘与可编辑成稿输出
1. 对照 `source_excerpts` 填全 `claim_source_links`、`merge_decisions`、`non_merge_conflicts` 与 `uncertainty`，先早落盘 `/app/output/result.json`（严格对齐 `case.json` 的 `output_contract`）；
2. **文本/Markdown/TeX 分支**：输出干净 `/app/output/synced_manuscript.md`（或题目指定文件名），零正文对比块；
3. **`.docx` 分支**：先 `inspect` 获取 `P001..Pnnn` 锚点，再用 `find`/`replace` 保上标/粗斜体定点修补：
   ```bash
   python3 /skills/weekly-skill/scripts/docx_citation_patcher.py inspect /input/manuscript.docx --out /app/work/docx_anchors.json
   python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
     --docx /input/manuscript.docx \
     --patches /app/work/docx_patches.json \
     --out /app/output/edited_manuscript.docx
   ```

### Step 3 — 非阻塞交付审计与终态确认
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py audit \
  --result /app/output/result.json \
  --case /input/case.json
```
`audit` 仅在 JSON 损坏、`case_id` 不符、缺失 `output_contract` 必填键或非法 `status` 时返回 `exit 1`；编号顺序、悬空或段末堆积等质量诊断输出为 `warnings` 且返回 `exit 0`（加 `--strict` 才拦截）。存在待确认冲突或缺失摘录时诚实保持 `status="partial"`，全部闭环后置 `status="success"`。

---

## 五、交付前终检（4 项硬核标准）
1. `/app/output/result.json` 是否严丝合缝匹配 `/input/case.json` 的 `output_contract` 与 `case_id`？
2. 每条新引文是否落在对应论断句所在段落内，且 `claim_source_links` 忠实反映 `source_excerpts`？
3. 是否零编造 DOI/页码、无盲猜 `[N]`、无误并同作者同年不同论文？
4. 成稿是否纯净无正文对比冗余块？
