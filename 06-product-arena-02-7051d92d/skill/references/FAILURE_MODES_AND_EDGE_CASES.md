# 常见失败模式与边界案例处置库（FAILURE_MODES_AND_EDGE_CASES · 12 项避坑）

本文件汇集历次实测中最易导致大幅扣分的 12 类失败模式与对应防线。

| # | 失败模式 | 触发表现 | 根因与扣分点 | 标准化防线 |
|---:|---|---|---|---|
| 1 | **正文夹带对比块 / Meta Gain 自夸段** | 在 `polished_text` 或 `polished_manuscript.md` 末尾加 `## Before vs After`、`## Key Improvements` | 直接破坏“可直接入稿成品”要求（`j1-无正文对照节`） | 主正文只留纯净学术文本；改动解释统一放 `edits`（`card-lite`）与 `revision_diff.md` |
| 2 | **把 `task.md` / `case.json` 提示文本当作原稿润色** | `polished_text` 里出现 `"output_contract"` 或任务要求句 | 污染待润色语料与字数统计 | 黑名单+内容指纹过滤 `task.md`/`case.json`/`prompt.md`；仅零独立文件时兜底抽取原稿键 |
| 3 | **剥光弱限定或拔高认知确定性** | `may reduce` → `reduces` / `suggests` → `proves` | 歪曲作者科学边界，引发审稿人拒稿级硬伤 | 严守四阶限定阶梯；`verify-claim` 检查全篇弱限定与强断言差值 |
| 4 | **数值、百分比或物理单位漂移** | `14.5%` → `15%`、`300 K` → `300 °C`、`12 ms` → `0.012 s` | 篡改实验原始数据 | `verify-claim` 校验全篇数字与数+单位对守恒，仅允许 `12.5 %` → `12.5%` 去空格 |
| 5 | **图表或公式编号错位 / 丢引用** | `Fig. 1` 误改 `Table 1`、漏掉 `[1]` 或 `\cite{a}` | 破坏交叉引用一致性 | `_norm_ref_pairs` 与 `_extract_citation_tokens` 全篇守恒核验 |
| 6 | **硬写全篇逐句 JSON 导致配额耗尽或截断** | 对 80 句全文每句写卡片导致输出截断、字段缺失 | 超出输出长度或轮次预算 | 启用 **`card-lite`**：长稿仅记实质改动卡片；超过 250 句先写 `status="partial"` 分段推进 |
| 7 | **因拆句/并句被脚本误杀** | 把长难句拆成两句后旧版逐句校验报错退出 | 抑制合理的句法流畅度优化 | `verify-claim` 与 `audit` 在文档级核算守恒，对拆并句与部分卡片零误报 |
| 8 | **审稿回复中误改审稿人原话** | 把 `Reviewer #1` 的提问一并润色改写了 | 违反审稿回复学术伦理 | 走 `rebuttal_or_mixed` 路线，锁定审稿人引用块原字不变 |
| 9 | **纯问答任务被强行改稿** | 用户仅问“这段有哪些 Chinglish？”却输出整篇篡改稿 | 违背用户意图边界 | 非改稿请求仅给诊断说明，不篡改原稿 |
| 10 | **原稿自带数据矛盾却擅自统一** | 摘要写 `91.2%` 正文写 `92.1%`，助手私自改成一致 | 掩盖真实手稿错误，无权替作者选数 | 两处保留原数，写入 `uncertainty` 与 `risk_flag="ambiguity"` |
| 11 | **全篇术语、缩写或英美拼写飘移** | 前文 `graph net` 后文 `GNN`、`optimize` 与 `optimise` 混用 | 降低期刊专业度 | 锁定 `glossary` 与单一拼写制，非通用缩写首现展开 `Full Name (ABBR)` |
| 12 | **跨编号/自定义 `output_contract` 死锁** | 题目要求自定义字段名，或因质量警告让 `audit` 返回 `exit 1` | 阻塞流水线、未能输出合法 `result.json` | `audit` 仅在 JSON/契约/`case_id`/`status` 失败时 `exit 1`，质量提醒归 `warnings` |
