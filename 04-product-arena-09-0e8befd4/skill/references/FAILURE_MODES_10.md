# Nanopublication 抽取 10 大高频失效模式与防线（FAILURE_MODES_10）

| # | 失效模式 | 典型扣分现象 | 本 Skill 确定性防线 |
|---|---|---|---|
| 1 | **把 `case.json`/`task.md` 提示词当论文抽取** | 把 `"output_contract"`、`"Please extract nanopublications..."` 当作科研断言抽取 | 文件名黑名单 + 内容指纹过滤；移除 `prompt` 键；仅无独立文件时允许显式内嵌正文回退 |
| 2 | **只跑脚本候选列表、未原生通读 `/input`** | 漏掉脚本未标出的关键方法设计、消融实验或局限边界结论 | `SKILL.md` 强制要求先原生通读 `/input` 全文，再用脚本做 `para_id` 定位与对账 |
| 3 | **报喜不报忧：漏方法学与局限/负面结果** | `nanopublications` 清一色正面精度提升，0 条协议/基线与失效条件 | `ATOMIC_ASSERTION_RULES.md` 明确三轴覆盖（定量 + 方法学 + 局限/负面结果） |
| 4 | **复合句打包导致非原子断言** | 单条 `statement` 塞入 2 个以上独立指标或 `and also / whereas` | 强制拆分为单命题条目；`verify_nanopubs.py` 标记 `overbroad_candidates` |
| 5 | **丢失限定条件造成以偏概全** | 删掉温度 `450 K`、反应气氛、数据集版本或对比基线 | 强制锁入 `assertion.qualifiers`，维持原命题精确真值边界 |
| 6 | **使用非受控自由动词谓词** | `relation="makes_better"` 或 `"shows_significant_gain_over"` | 严格限定 21 个标准 `CONTROLLED_RELATIONS` 谓词集合 |
| 7 | **把前人转引 `[N]` 冒充本文实测发现** | `Previous work reported 81% [2]` 被标为 `direct_measurement` | 严格区分 `cited_work`、`inference`、`author_claim` 与 `direct_measurement` |
| 8 | **JATS/PDF 空格与断词导致引文假拒绝** | `0 . 25 eV`、`Catalyst-W(450 K)` 或 `activa- tion` 被误报不匹配 | `_reconcile_quote` 两级规范化（含 `whitespace_tolerant` 紧凑匹配） |
| 9 | **猜测捏造缺失的 DOI / 年份 / 作者** | 凭模型记忆猜填不存在的 DOI 或年份 | 强制缺失元数据填 `"unreported"` 并记入顶层 `uncertainty` |
| 10 | **非契约启发式告警导致脚本阻断失败** | 因轻微风格或引文空格告警使校验脚本返回 `exit 1` | `verify_nanopubs.py` 默认仅在真实契约/JSON 错误时返回 `1`（`--strict` 严格阻断） |

---

## 交付前 6 项快速自检表（Pre-Submission Checklist）

1. **指令语料隔离**：确认 `nanopublications` 中没有任何一条源自 `/input/case.json` 合同字段或 `/input/task.md` 指令语句；
2. **三轴覆盖检查**：对照 `/input` 原文确认同时涵盖**定量结论**、**方法学发现**与**局限/负面结果**（若原文确实无负面结果则记入 `uncertainty` 说明）；
3. **复合句全拆**：所有含多指标、多基线或转引对比的句子均已拆分为独立单命题断言，且 `qualifiers` 完整保留实验温度、气氛、数据集与统计检验前提；
4. **三图谱分离与 `unreported` 诚实标注**：每条均含独立 `assertion` / `provenance` / `pubinfo` 对象，未给出 DOI/作者/年份一律写 `"unreported"`；
5. **契约与类型对齐**：全部字段名与 `case.json` `output_contract`（含 `properties` 类型）完全一致，`case_id` 准确无误；
6. **TriG 导出与零残留**：运行 `python3 -B /skills/weekly-skill/scripts/verify_nanopubs.py ... --export-trig /app/output/nanopublications.trig` 确认 `"valid": true` 且目录无 `__pycache__`。

