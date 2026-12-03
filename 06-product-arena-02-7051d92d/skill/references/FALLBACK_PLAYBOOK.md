# 异常与边界处置手册（FALLBACK_PLAYBOOK · v4.0.0）

详细 12 类失效模式剖析见 [`FAILURE_MODES_AND_EDGE_CASES.md`](FAILURE_MODES_AND_EDGE_CASES.md)；以下为现场速查表：

| 异常/边界场景 | 识别信号 | 标准化处置动作 | 推荐 `status` |
|---|---|---|---|
| **原稿存在语义歧义或数据矛盾** | 摘要写 `14.5%` 正文写 `15.4%`、指代不明 | 仅修显性语法，保留两处原数；写入 `uncertainty` 与 `card-lite` `risk_flag="ambiguity"` | `partial` |
| **术语表内部冲突或英美混写** | 同篇混用 `graph net`/`GNN` 或 `optimize`/`optimise` | 在 `uncertainty` 列出冲突变体并按推荐主词全篇锁定统一 | `partial` / `success` |
| **审稿回复或“纯问答+节选”混合输入** | 含 `Reviewer #1`、审稿人原话或仅要求语言诊断 | 走 `rebuttal_or_mixed`：**审稿人引文原字不动**；纯问答请求不擅自改写原稿 | `success` |
| **长章节涉及合理拆句/并句** | 长难句拆为两句或两句合并增强衔接 | 正常拆并句，`edits` 用 `card-lite` 记明实质改动，靠 `verify-claim` 在文档级核验守恒 | `success` |
| **超长多章节稿件接近预算上限** | 超过 250 句或接近 64 req/900s 限制 | 分段润色并及时写出 `/app/output/result.json`（先标 `status="partial"`），仅记关键 `card-lite` | `partial` |
| **输入目录含 `task.md`/`case.json` 干扰或文件缺失** | 提示模板混在 `/input`，或 `index` 返回 `missing_file` | 自动黑名单+指纹隔离提示模板；缺失/损坏时如实中止并报 `failed`，绝不编造原文 | `failed` / `unable_to_determine` |
