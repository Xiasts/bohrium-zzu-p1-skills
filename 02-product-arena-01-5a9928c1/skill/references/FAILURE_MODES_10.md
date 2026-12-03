# 科研翻译 10 类高发失效模式与阻断策略（FAILURE_MODES_10）

> 用途：在翻译与最终 `verify_translation.py` 核验前逐项排查，确保术语零漂移、语义零反转、编号零遗漏、交付零污染。

---

## 1. 同一术语全篇译名漂移（Terminology Drift）
- **表现**：摘要写“图神经网络”，正文突然改写“图网络”或“GNN 网络”，导致 `verify_translation.py` 术语一致性掉出 `1.0`。
- **修复**：翻译前锁定 `/app/work/glossary.json`，全篇（含图题表头）机械统一使用 `term_zh`。

## 2. 首现缩写未展开全称（Missing First-Mention Expansion）
- **表现**：正文第一次出现 `GNN` 或 `RMSE` 时直接保留裸英文或只写中文不附英文原词。
- **修复**：首次定义出现严格写作 `中文标准译名（English Full Name, ABBR）`。

## 3. 否定词或条件范围丢失导致语义反转（Negation / Scope Flip）
- **表现**：把 *"do not scale ... without surrogate screening"* 漏掉否定词译成“可扩展……并结合代理筛选”；或漏掉 `only` 扩大结论范围。
- **修复**：对照 `SYNTAX_AND_NEGATION_RULES.md` 逐句核查 `not/no/never/without/unless/except/only`。

## 4. 数值、单位或科学计数法漏译/篡改（Numeric Drift）
- **表现**：把 `below 0.15 eV across all 3 test splits` 模糊概括为“均保持较低水平”，丢失 `0.15` 与 `3`。
- **修复**：禁止意译概括掉任何数字与单位，必须逐个核对 `NUM_TOKEN_RE` 抽取集合。

## 5. 公式、图表与引用编号丢失（Lost Cross-References）
- **表现**：将 `Table 1` 译成“该表”、`Eq. (1)` 译成“该公式”、或顺手删掉句末 `[2]`。
- **修复**：严格保留 `图 N`、`表 N`、`式 (N)` 及 `[N]` 原始编号。

## 6. 跳段、合段或 `para_id` 错位（Paragraph Misalignment）
- **表现**：将 `P003` 与 `P004` 合并翻译，或漏掉小标题段落 `P001`、`P005`。
- **修复**：严格按 `segmented_doc.json` 的 `P001..Pnnn` 1:1 对齐输出，标题段落亦独立保留对应 `para_id`。

## 7. 机械直译长难句（Machine-Translation Stiffness）
- **表现**：生硬保留英语倒装与多重“的”字嵌套（“被提出的一种用于预测……的框架在 300 K 时……”）。
- **修复**：按“条件前置 + 主干清晰 + 动词化”重排中文学术语序。

## 8. 把 `task.md`/`case.json` 提示词当正文翻译（Prompt Bleed）
- **表现**：/input 下已有 `paper.md` 或 `.pdf`，却把 `task.md` 的翻译要求句子也编进 `P001` 翻了一遍。
- **修复**：独立文献文件存在时严格排除 `task.md`/`case.json`；仅零独立文件时才允许内嵌正文回退。

## 9. 残缺扫描页或加密文件盲猜补译（Hallucinating Unreadable Pages）
- **表现**：PDF 某页无文本层或文件加密，却根据标题或上下文脑补出一整段译文。
- **修复**：无文字层页标 `[UNREADABLE_SCANNED_PAGE]` 记入 `uncertainty` 并置 `status="partial"`；加密或缺失直接报 `refused` / `failed`。

## 10. 主译文夹带“修改前后对比”或元增益块（In-Body Meta Bloat）
- **表现**：在 `/app/output/translation.md` 或译文正文附上 `Before vs After`、`Skill Gain Summary`。
- **修复**：译文与双语正文保持 100% 纯净学术文本，过程日志仅写 `result.json` 的 `change_log`。

---

## 交付前 60 秒自检矩阵

| 核查指标 | 目标标准 | 发现异常时处置 |
|---|---|---|
| `missing_paragraphs` | `[]`（全段落 1:1 覆盖） | 补译遗漏 `para_id`；若为扫描空白页标 `[UNREADABLE_SCANNED_PAGE]` |
| `terminology_consistency_rate` | `1.0` | 对照 `term_issues` 统一替换跑偏译名 |
| `fact_alignment_issues` | `[]` | 补回丢失的小数、单位、科学计数法、`[N]`、`式(N)`、`图N`/`表N` 与否定词 |
| `anomalies` | 若含扫描/缺字页，已入 `uncertainty` | 置 `status="partial"` 并列明页码与人工复核点 |
| 正文纯净度 | 0 元对比块、0 提示词串入 | 删除任何评估对比段落，仅留纯净学术译文 |
