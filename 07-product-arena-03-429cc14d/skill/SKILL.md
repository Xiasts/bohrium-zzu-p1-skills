---
name: reference-citation-manager
description: >
  Deterministic reference deduplication, sequential citation renumbering & manuscript-bibliography
  bidirectional sync, GB/T 7714-2015 / IEEE / APA formatting, claim-level citation placement
  (fixing paragraph-end citation dumping), dangling/out-of-order audit, and claim-to-reference
  consistency verification for /app/output/result.json.
version: 2.0.0
tags: [citations, bibliography, deduplication, gbt7714, ieee, apa, reference-sync]
---

# Reference & Citation Manager — 文献去重、双向顺序同步与论断挂载治理技能

本 Skill 面向学术写作文献与引用治理任务，直击四大高分扣分点：**挂得对（按句级论断精准挂载，告别“整段末尾堆一堆序号”）、编得顺（增删调序后正文与文末双向连续递增同步）、收得净（预印本与正式版可解释归并，且严防误并同作者不同论文）、对得上（严查论断与原文主题偏差及虚假/悬空引文）**。

> **容器路径约定**：评测容器安装于 `/skills/weekly-skill`，脚本通过 `python3 /skills/weekly-skill/scripts/bib_manager.py` 调用（本地调试用相对路径）。详细去重矩阵、三大引文规范样例见 [`references/CITATION_STYLES_AND_DEDUP_GUIDE.md`](references/CITATION_STYLES_AND_DEDUP_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、引用治理与排版核心准则

1. **论断级精准挂载（拒绝“句末/段末大礼包”）**：
   - 把堆积在段落末尾的 `[1-5]` 拆回真正需要实证支撑的具体子句：区分**背景事实引用**（领域现状）、**方法来源引用**（算子/算法出处）与**对比/指标引用**（具体基线结果）。
   - 对每处重点引用记录 `claim_source_links`（句子主张 + 所引 Key + 主题是否匹配）；发现“张冠李戴”（如用理论综述文献支撑特定硬件实测数据）必须在 `uncertainty` / `warnings` 明确指出，禁止强行圆谎。
2. **可解释去重 + 同作者同年防误并**：
   - **真合并条件**：`doi` 完全一致，或 `norm(title)` 相似度 `>= 0.90` 且第一作者姓氏一致（典型场景：arXiv 预印本 + 期刊/顶会正式版 → 优先保留正式版元数据并用未缺失字段补全，写入 `merge_decisions`）。
   - **禁止误并**：同第一作者、同年份但题名不同，必须拆为独立条目并记入 `non_merge_conflicts`；作者-年份制（APA/Chicago）下自动加注 `2024a / 2024b` 区分。
3. **正文—文末列表双向同步重排**：
   - **顺序编码制（`gbt7714` / `ieee`）**：严格以正文首次出现先后重新编号 `[1], [2], ...`；保证正文首次引用递增、合并连续序号（如 `[2, 3]` 或 `[2-4]`）、文末列表连续 `1..N` 且零未引条目/零悬空引用。
   - **著者—出版年制（`apa`）**：正文采用 `(Author, Year)`，文末按第一作者姓氏字母序与年份排列，保留 DOI 完整 URL。
4. **只用真实输入库、严禁补造 DOI/卷期页**：
   - 任何 DOI、卷期、起止页码缺失时统一标 `"unreported"` 并记入 `uncertainty`，**绝不凭记忆瞎猜页码或 DOI**。遇到文献库中不存在的 `\cite{missing}` 或悬空 `[99]`，显式保留警告与缺口定位。

---

## 二、标准执行流程（预算 64 req / 900s）

### Step 0 — 读取契约、稿件与文献库
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），锁定 `case_id`、目标引文格式（默认 `gbt7714`，按题要求切换 `ieee`/`apa`）、稿件与文献库路径（支持 `.md/.tex/.txt/.docx/.pdf` + `.bib/.ris/.json` 或 `/input` 目录）以及 **`output_contract` 全字段名**。

### Step 1 — 文献解析、去重与双向顺序重排（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript "<MANUSCRIPT_FILE_OR_DIR>" \
  --bib "<BIB_OR_RIS_OR_DIR>" \
  --style gbt7714 \
  --out /app/work/bib_sync.json
```
核查脚本输出的：`dedup.merge_decisions`、`dedup.non_merge_conflicts`、`dangling_keys`、`uncited_keys` 与 `synced_manuscript`。

### Step 2 — 论断挂载审计、组装成稿并早落盘
1. 若正文存在整段堆叠引用或错位挂载，结合文献库题名/摘要对 `synced_manuscript` 进行句级精准拆挂；
2. 先将含 `status="partial"` 与 `output_contract` 全字段的 `/app/output/result.json` 落盘，同时输出可直接并入论文的可编辑成品 `/app/output/synced_manuscript.md`（附完整格式化文末文献表）。

### Step 3 — 编号连续性、悬空与残留命令审计（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py audit \
  --result /app/output/result.json \
  --case /input/case.json
```
核验编号连续、顺序递增、无悬空引用、无残留 `\cite{...}` 命令且不误报 `[0, 1]` 数学区间与 `[2024]` 年份。确认最终状态（存在真实悬空引文时诚实标 `partial`，全部对清置 `success`）后收尾。

---

## 三、交付前快速自检清单（6 项）
1. 预印本与正式版是否已合并且给出理由（保留正式版卷期页/DOI）？
2. 同作者同年不同论文是否独立保留在 `non_merge_conflicts` 中？
3. 顺序编码制正文首次引用是否严格 `[1], [2], ...` 递增且文末列表 `1..N` 无断号？
4. 堆积在句末/段末的引用是否已按论断拆分至具体科学陈述？
5. 是否存在任何一个凭记忆编造的 DOI、页码或期刊名？
6. `/app/output/result.json`（严格满足 `output_contract`）与 `/app/output/synced_manuscript.md` 是否同时就位？
