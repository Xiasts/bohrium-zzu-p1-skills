# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对方式 | `status` |
|---|---|---|
| 原稿存在歧义句无法确定本意 | 保留保守最小语法修正，在 `edits[].risk_flag` 与 `uncertainty` 请作者确认 | `partial` / `success` |
| 原稿公式/代码环境混排 | 保护 `$...$`、`\cite{}` 与代码块内部符号不被改写 | `success` |
| 术语表内部冲突或目标体裁不明 | 列出冲突候选并标注推荐标准，待人工确认 | `partial` |
| 原稿缺失或编码损坏 | 如实报告无法读取位置，不凭空补写段落 | `failed` / `partial` |
