# 交付自查清单（写作02｜学术语言润色 `product-arena-02-7051d92d` · v4.0.0）

| 维度 | 对应实现位置 | 本地核对状态 |
|---|---|---|
| Skill 本体 (`version: 4.0.0`) | `skill/SKILL.md` | 已完成（Native Reading First + `card-lite` + 3-way routing，零 `${SKILL_DIR}`） |
| 索引、3 路分流、`verify_claim` 与非阻塞审计 | `skill/scripts/polish_auditor.py` | 已完成（模板黑名单+指纹过滤、文档级守恒、非阻塞 `audit`） |
| 中式英语/夸大词典与守恒细则 | `skill/references/{CHINGLISH_AND_HYPE_LEXICON,EPISTEMIC_AND_FACT_CONSERVATION}.md` | 已完成（60+ 对照 + 四阶限定阶梯） |
| 体裁模板、`card-lite` 分流与失效防线 | `skill/references/{GENRE_AND_REGISTER_TEMPLATES,CARD_LITE_AND_ROUTING_GUIDE,FAILURE_MODES_AND_EDGE_CASES}.md` | 已完成 |
| 常规指南、使用手册、示例与全流程示范 | `skill/references/{POLISHING_STYLE_AND_GLOSSARY_GUIDE,USAGE,FALLBACK_PLAYBOOK,EXAMPLES,WORKED_EXAMPLE_FULL}.md` | 已完成（示例均标明合成示范，零正文对比块） |
| 本地对照自测 | `LOCAL_EVAL_REPORT.md` + `local_eval/eval_summary.json` | 已通过 `python -B` 全量校验 |
