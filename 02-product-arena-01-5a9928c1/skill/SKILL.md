---
name: scientific-literature-translator
description: >
  Terminology-locked, paragraph-aligned scientific literature translation skill (v4.0). Instructs
  DeepSeek to read real /input documents natively FIRST (isolating task.md/case.json when standalone
  files exist), enforces first-mention Chinese+English+abbr notation, zero negation/scope/numeric/
  equation/citation drift, fluent de-stiffened academic prose, and non-blocking verification.
version: 4.0.0
tags: [literature-translation, terminology-consistency, bilingual-alignment, verification, scientific-writing]
---

# Scientific Literature Translator (v4.0) — 原生直读、术语锁定与零失真科研翻译规范

本 Skill 采用 **Native-First（原生直读优先）+ 确定性段落核验** 范式：先由模型直接通读 `/input` 原始文献掌握全篇语境与术语定义，按 `P001..Pnnn` 逐段生成术语统一、句法地道（去机翻腔）的双语学术译文，再通过 `/skills/weekly-skill/scripts/{segment_document,verify_translation}.py` 完成非阻塞完整性与数值/否定一致性核验。

> **容器路径约定**：评测容器固定挂载于 `/skills/weekly-skill`，脚本通过 `python3 -B /skills/weekly-skill/scripts/{segment_document,verify_translation}.py` 调用。全套参考指南位于 `references/`（8 份）：
> - 句法与术语：[`SYNTAX_AND_NEGATION_RULES.md`](references/SYNTAX_AND_NEGATION_RULES.md)、[`TERMINOLOGY_AND_NOTATION_GUIDE.md`](references/TERMINOLOGY_AND_NOTATION_GUIDE.md)、[`ACADEMIC_TRANSLATION_STYLE_GUIDE.md`](references/ACADEMIC_TRANSLATION_STYLE_GUIDE.md)
> - 防错与示例：[`FAILURE_MODES_10.md`](references/FAILURE_MODES_10.md)、[`WORKED_EXAMPLE_FULL.md`](references/WORKED_EXAMPLE_FULL.md)、[`EXAMPLES.md`](references/EXAMPLES.md)
> - 操作与兜底：[`USAGE.md`](references/USAGE.md)、[`FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)

---

## 一、核心原则与提示词隔离铁律

1. **原生直读优先（Native-First Reading）**：切段工具辅助建立稳定的 `P001..Pnnn` 段落锚点，但翻译质量取决于模型先通读全篇标题、摘要、实验设置与图表语境；禁止只看孤立单句硬译导致代词指代或学科术语跑偏。
2. **提示词与契约隔离（Prompt Isolation）**：`case.json` 仅用于提取 `case_id`、`target_language`、`output_contract`；`task.md` 仅用于读取翻译目标与篇幅要求。仅当 `/input` 目录不存在独立文献文件时，才允许从 `case.json`/`task.md` 内嵌正文回退抽取。
3. **纯净双件交付（Prose-only Deliverable）**：`/app/output/translation.md` 与 `bilingual_paragraphs` 必须保持纯净学术译文与双语对照，**严禁夹带“翻译前后对比（Before vs After）”或“Skill Gain / 元评估增益块”**；所有审计记录仅写入 `change_log`。

---

## 二、科研翻译四项硬核工艺（详规见 `references/`）

1. **全篇术语锁定与首现规范（详见 `TERMINOLOGY_AND_NOTATION_GUIDE.md`）**：
   - **首次定义出现时**一律规范写作：`中文标准译名（English Full Name, ABBR）`（例如 *“图神经网络（Graph Neural Network, GNN）”*）；
   - 后续全篇（标题 ↔ 摘要 ↔ 正文 ↔ 图注 ↔ 表头 ↔ 结论）严格锁定同一中文译名，**严禁前段译“图神经网络”、后段偷懒改译“图网络”或“GNN模型”**；已在 `glossary.json` 登记的词条必须 `100%` 一致。
2. **长难句学术重构与去机翻腔（详见 `SYNTAX_AND_NEGATION_RULES.md`）**：
   - 遇到英译中多层定语从句、被动语态、分词状语，先按**实验主语 → 前提/条件状语 → 核心操作/模型 → 实测结果**拆解主干，重排为自然凝练的学术中文；
   - **拒绝直译腔**：禁止堆砌“被……所执行”、“在……的情况下通过利用……的方式”、“该……的”等机械腔结构；
   - 中译英时（若 `task.md` 要求 `en-US`）保持主动/被动恰当、时态一致（方法一般现在/过去、实测结果过去时）及学术动词精准搭配。
3. **否定、条件限定与数量词 100% 守恒**：
   - 原文中的 `not / no / never / without / unless / except / fail to / lack / only / solely / at least` 必须在译文中明确兑现；**绝不可漏掉 `without`/`not` 导致肯定与否定语义颠倒**。
4. **数值、科学计数、公式与交叉编号零失真**：
   - 小数、百分比（`28.4%`）、物理单位（`0.14 eV`）、科学计数法（`1e-4`）、公式号（`Eq. (1)` → `式 (1)`）、图表（`Fig. 1` → `图 1`、`Table 1` → `表 1`）及文献方括号 `[1]`、`[2]` 必须一一保留，**严禁四舍五入、换算改写或漏译编号**。

---

## 三、标准执行流程（预算 64 req / 900s，4 步闭环）

### Step 0 — 读取契约、目标语种与输出结构（1 轮）
读取 `/input/case.json` 与 `task.md`（若存在），锁定：`case_id`、目标语种（`zh-CN` / `en-US`）、要求翻译范围（全文或指定章节）及 **`output_contract` 全字段名**。
- 若题目使用自定义 `output_contract`（如 `custom_deliverable`），严格按契约字段名输出，不强行塞入未定义键；
- 若使用默认结构，确保以下 7 个核心键齐全：`case_id`、`status`、`glossary`、`bilingual_paragraphs`、`verification_report`、`uncertainty`、`change_log`。

### Step 1 — 原生精读 + 版面切段与术语线索抽取
1. 通读 `/input` 原始文献（`.pdf`/`.docx`/`.md`/`.txt`/`.tex`/`.json`），建立全文术语、体裁与公式背景认知；
2. 明确各输入格式处理策略：双栏 PDF 按 XY 阅读顺序重排并去页眉页脚；`.docx` 保留自然段；仅在零独立文献文件时才回退至 `case.json`/`task.md` 内嵌正文；
3. 运行切段脚本生成稳定 `para_id`（`P001...`）、分批 `chunks` 与 `candidate_terms`：
```bash
python3 -B /skills/weekly-skill/scripts/segment_document.py /input --out /app/work/segmented_doc.json --max-words-per-chunk 800
```

### Step 2 — 锁定 `glossary`、分批双语翻译并增量落盘
1. 确立全局锁定术语表 `/app/work/glossary.json`（含 `term_en`、`term_zh`、`aliases`、`first_seen`）；
2. 按 `chunks` 逐批翻译全部 `P001..Pnnn`（每段含 `para_id`、`section`、`page`、`original`、`translation`、`back_refs`、`uncertainty`）；
3. 遇扫描模糊页（`low_text_or_scanned_page`）或图片型公式，标 `[UNREADABLE_SCANNED_PAGE]` 并记入 `uncertainty` / `human_review_list`，绝不凭标题脑补译文；
4. 及时增量落盘 `/app/output/result.json`（先标 `status="partial"` 防超时），并输出纯净可读译文 `/app/output/translation.md`。

### Step 3 — 术语、数值与否定关系非阻塞校验（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/verify_translation.py \
  --result /app/output/result.json \
  --segmented /app/work/segmented_doc.json \
  --case /input/case.json
```
- **硬拦截（默认即 `exit 1`）**：文件缺失、非法 UTF-8 JSON、`case_id` 不符、缺 `output_contract` 必需字段、非法 `status`；
- **质量核查（默认 `warnings` / `--strict` 升级为 `errors`）**：段落漏译/重复、术语一致性 `< 1.0`、数值/引用/`Eq.`/`Fig.`/`Table`/否定词丢失。确认 `0 errors` 且全部 `warnings` 清零后置 `status="success"`（存在不可读扫描页或未决术语时诚实保持 `status="partial"`）。

---

## 四、双向语种切换准则（`zh-CN` vs `en-US`）

| 翻译方向 | 核心语序与风格约束 | 时态与首现规则 |
|---|---|---|
| **英译中（`zh-CN`）** | 按“条件前置 + 主干清晰 + 动词化”重排长定语与被动句，消除“被……所……”直译腔 | 首次定义写 `中文标准译名（English Full Name, ABBR）`，后续全文统一用锁定中文名 |
| **中译英（`en-US`）** | 保持客观科研被动/主动均衡，避免中式流水句（comma splice）与绝对化夸大词 | 通用理论/结构介绍用一般现在时，实验操作与实测指标用一般过去时；首现 `Full Name (ABBR)` |

---

## 五、交付前六项快速核对 & 反模式拦截

| 常见错误 | 即时拦截规则 |
|---|---|
| 同一术语前后译名漂移 | `glossary` 全局锁定，标题/摘要/正文/图注 100% 一致 |
| 漏译 `without` / `not` / `only` | 逐句对照 `NEG_EN_RE` 与中文否定/限定词，严禁语义反转 |
| 丢失 `0.15 eV`、`1e-4`、`[2]`、`式 (1)` | 全部数值、单位、科学计数法、引文及图表号逐一保留 |
| 机械直译长难句（英文语序硬搬） | 按“主语→条件→动作→结果”重排中文学术语序 |
| 扫描页缺字硬靠猜测补全 | 如实标 `[UNREADABLE_SCANNED_PAGE]` + `uncertainty`（`partial`） |
| 正文附带“翻译前后对比/Skill Gain” | 只交付纯净双语对照与 `/app/output/translation.md` |

**核验清单**：① `para_id` 完整无跳段；② 首现 `中文全称（English Term, ABBR）` 规范；③ 术语一致性 `1.0`；④ 数值/公式/引用/否定 0 丢失；⑤ 双件（`result.json` + `translation.md`）纯净就位；⑥ 加密/扫描/预算缺口诚实标注 `status`。

---

## 六、多格式输入原生阅读与切段预算路由

| `/input` 输入格式 | 切段与读取策略 | 特殊保护 |
|---|---|---|
| **双栏/单栏 `.pdf`** | `fitz` 或 `pdftotext -bbox-layout` 按 XY 顺序重排，剥离页眉页脚与断词连字符 | 无文字层页标 `[UNREADABLE_SCANNED_PAGE]`，加密直接报 `encrypted` |
| **`.docx` / `.md` / `.txt` / `.tex`** | 直接按自然段切分；保留 LaTeX 公式 `$...$`、`\cite{}` 与 Markdown 标题层级 | 原生通读全篇标题至结论，锁定跨节指代与缩写定义 |
| **结构化 `.json`** | 提取 `paragraphs` / `sections` / `source_text` 等正文键 | 独立文件存在时严格排除 `case.json`/`task.md`，仅零文件时回退 |
| **长篇分批（>2400 词）** | 按 `chunks`（800 词/批）逐批翻译并每批落盘 `status="partial"` | 接近请求/时间上限时优先保全已译 `para_id` 并运行终检 |
