---
name: academic-language-polishing
description: >
  Minimal-edit, meaning-preserving academic language polishing skill prioritizing DeepSeek-native
  direct manuscript reading and targeted minimal edits (with 3-way routing, card-lite rationale,
  zero in-body comparison bloat, terminology/epistemic qualifier conservation, and single optional
  non-blocking conservation auditing).
version: 4.1.0
tags: [academic-polishing, minimal-edit, card-lite, qualifier-conservation, chinglish-cleanup]
---

# Academic Language Polishing — 原生精读、轻量卡片与纯净交付润色技能

本 Skill 面向科研写作润色任务：先由模型**直接通读 `/input` 原始稿件与要求**，再围绕**改得对（不跑偏原意且仅输出纯净学术正文）、说得像（去中式英语与口语夸大）、没改坏（数字/单位/引用/图表公式/限定强度守恒）、省预算（`card-lite` 轻量卡片 + 单次可选守恒核查，避免多轮脚本空转）**交付高质量成果。

> **容器路径约定**：评测容器固定于 `/skills/weekly-skill`，可选轻量核查脚本位于 `/skills/weekly-skill/scripts/polish_auditor.py`（本地用相对路径）。风格词表、3 张卡片示例与异常处理见 [`references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md`](references/POLISHING_STYLE_AND_GLOSSARY_GUIDE.md)、[`references/USAGE.md`](references/USAGE.md)、[`references/EXAMPLES.md`](references/EXAMPLES.md) 与 [`references/FALLBACK_PLAYBOOK.md`](references/FALLBACK_PLAYBOOK.md)。

---

## 一、五项核心润色铁律

1. **纯洁正文交付（Zero In-Body Comparison / Meta Gain Bloat）**：
   - `polished_text` 与 `/app/output/polished_manuscript.md` **必须是可直接并入投稿的纯净学术正文**；
   - **绝对禁止**在正文中间或末尾附带 `Before vs After`、`Key Improvements`、`润色对比` 或自夸式说明块；修改理由统一收归 `edits`（`card-lite`）与 `change_log`。
2. **`card-lite` 轻量卡片与合理句式重构**：
   - 允许为提升流畅度**拆分长难句或合并碎句**；`edits` 仅记录**实质性改稿卡片（`card-lite`）**（不必为未改动句或仅调单个空格/冠词逐句堆满 JSON，参考手册已示范 3 条精简卡片）。
3. **边界与事实 100% 守恒**：
   - 保护全部 `$...$`、`$$...$$`、`\cite{}`、`[N]`、`Fig. N`、`Table N`、`Eq. (N)` 及数值/小数/单位（仅允许修 `12.5 %` → `12.5%` 排版笔误，**严禁跨编号窜改**）。
4. **认知限定强度守恒**：
   - 严禁把 `may / might / could / suggests / indicates / partially / 可能 / 初步表明` 升级为 `proves / definitively / always / dramatically / 彻底消除 / 绝对证明`；允许删减语义重复的双重弱限定（`may possibly suggest` → `suggests`）。
5. **去中式英语、术语锁与三路分流**：
   - 消除填充空话（`with the rapid development of` / `play an important role in` / `in order to achieve the purpose of`）与口语夸大词（`a lot of` / `very good` / `amazing`）；全篇统一 `glossary` 术语、首现缩写 `Full Name (ABBR)`、美/英拼写与连字符；
   - **短篇节选（≤ 8 句）**：单轮精准润色；**完整章节/长稿**：保持 TeX/Markdown 结构逐段打磨；**审稿回复/混合体裁**：原样保留审稿人引文、只润作者回复（纯内容问答时绝不擅自篡改原稿）。

---

## 二、极简三步闭环（省预算高命中，无需多余脚本空转）

### Step 0 — 原生精读契约与原稿全文
读取 `/input/case.json`、`task.md`（仅锁定 `case_id`、`output_contract` 全字段与目标语域/体裁，**`task.md`/`case.json` 提示文本绝不当作待润色正文**），直接完整精读 `/input` 中的原稿材料，识别全部数值、引用、术语冲突、中式英语与限定词风险。

### Step 1 — 最小手术润色并同时落盘双产物（1 次搞定）
1. 完成全文最小手术润色与术语统一，将符合 `output_contract` 全字段的 `/app/output/result.json`（长稿先写 `status="partial"`，逻辑歧义句保留保守修改并在 `risk_flag`/`uncertainty` 标注）与纯净正文 `/app/output/polished_manuscript.md` 同步写出；
2. 需要独立对照表时可选运行一次：
```bash
python3 -B /skills/weekly-skill/scripts/polish_auditor.py export-diff --result /app/output/result.json --out-dir /app/output
```

### Step 2 — 单次可选轻量契约与事实守恒自检（1 条命令收尾）
```bash
python3 -B /skills/weekly-skill/scripts/polish_auditor.py audit --result /app/output/result.json --case /input/case.json
```
核对 `valid: true` 及 `warnings`（数字、引文、`Fig./Table/Eq.` 与限定词守恒及契约完整性；`audit` 对自定义契约不误阻断且允许拆并句/轻量卡片）。确认终态 `status` 后结束。

---

## 三、交付前快速自检（4 项）
1. 数值、单位、`[N]`/`\cite{}`、`Fig./Table/Eq.` 与认知限定强度是否全部守恒无窜改？
2. `polished_text` 与 `polished_manuscript.md` 是否纯净无自造对比段/元增益废话？
3. 术语译法、英美拼写与连字符是否在摘要/正文/图注中统一？
4. `/app/output/result.json` 是否严丝合缝匹配 `/input/case.json` 的 `output_contract` 全字段？
