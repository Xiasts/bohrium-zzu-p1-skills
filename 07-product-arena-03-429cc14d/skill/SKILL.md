---
name: reference-citation-manager
description: >
  Deterministic reference deduplication, sequential citation renumbering & manuscript-bibliography
  bidirectional sync, BibTeX/RIS to GB/T 7714-2015 formatting, dangling/out-of-order citation
  auditing, and claim-to-reference alignment skill. Trigger when managing citations, deduplicating
  bibliographies, renumbering references, or producing /app/output/result.json from /input/case.json.
version: 1.0.0
tags: [citations, bibliography, deduplication, gbt7714, reference-sync]
---

# Reference & Citation Manager — 文献去重、顺序重排与引用一致性技能

本 Skill 解决学术写作引用管理中的四大高频失分：**引用挂错位置（挂得对）、增删调序后正文与文末序号断链错乱（编得顺）、预印本与正式版或中英文条目重复（收得净）、编造条目的论断与原文不匹配（对得上）**。

---

## 一、核心原则

1. **只用输入真实文献库，严禁补造 DOI 或条目**：缺失 DOI/卷期页一律标 `unreported` 并记入 `uncertainty`，遇到悬空引用 `\cite{missing}` 必须显式拦截报错。
2. **可解释去重与同作者防误并**：依据 DOI 完全匹配或“题名高相似（≥0.90）+ 同第一作者”归并预印本与正式版，并在 `merge_decisions` 记清依据；同作者同年份但题名不同必须保留为独立条目并记入 `non_merge_conflicts`。
3. **正文—列表双向顺序同步**：严格按正文首次出现顺序重排 `[1], [2], ...` 并按目标规范（如 `GB/T 7714—2015`）输出文末列表。
4. **论断与出处逐条映射**：在 `claim_source_links` 中核对关键引用句的主张是否与所引条目主题匹配，证据不足明确提示人工核查。

---

## 二、标准执行流程

> 评测环境中本 Skill 安装于 `/skills/weekly-skill`，以下命令直接调用 `/skills/weekly-skill/scripts/`（本地调试用相对路径）。格式模板与冲突案例见 `references/`。

### Step 0 — 读取契约、稿件与文献库
读取 `/input/case.json`、`task.md` 与 `/environment/resources.yaml`（若存在），锁定 `case_id`、稿件路径（支持 `.md`/`.tex`/`.txt`/`.docx`/`.json` 或 `/input` 目录）、文献库路径（`.bib` / `.ris` / `.json`）、目标格式（`gbt7714` / `ieee` / `apa`）与 `output_contract`；同时导出可继续编辑的成品稿件与参考列表至 `/app/output/`。

### Step 1 — 文献去重与正文—参考文献同步重排（1 条命令）
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript "<MANUSCRIPT_FILE_OR_DIR>" \
  --bib "<BIB_OR_RIS_OR_DIR>" \
  --style gbt7714 \
  --out /app/work/bib_sync.json
```
脚本确定性输出：去重映射 `alias_map`、`merge_decisions`、`non_merge_conflicts`、按首次引用重排后的 `synced_manuscript`、格式化 `references` 以及 `dangling_keys` / `uncited_keys`。

### Step 2 — 论断级引用核对并写入 `/app/output/result.json`
结合 `/app/work/bib_sync.json` 检查每处引用是否挂在真正需要支撑的句子（而非堆在整段末尾），补充 `claim_source_links`、`uncertainty` 与 `change_log` 后写入 `/app/output/result.json`（先存 `partial` 再核验转 `success`，确保保留 `output_contract` 全部字段，并同步写入可编辑正文 `/app/output/synced_manuscript.md`）。

### Step 3 — 编号连续性、悬空与无序引用审计（必跑）
```bash
python3 /skills/weekly-skill/scripts/bib_manager.py audit \
  --result /app/output/result.json \
  --case /input/case.json
```
门禁检查：编号是否连续 `1..N`、首次出现是否严格递增、是否存在悬空 `[N]` 或未解析 `\cite{}`。确认 `valid: true` 后结束。
