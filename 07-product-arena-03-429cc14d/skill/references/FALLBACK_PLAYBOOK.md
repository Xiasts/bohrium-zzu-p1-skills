# 常见异常与稳健降级策略（FALLBACK_PLAYBOOK · v4.0.0）

详细 10 类失效模式剖析见 [`FAILURE_MODES_10.md`](FAILURE_MODES_10.md)；以下为现场速查表：

| 序号 | 异常场景 | 严禁做法 | 正确处置 | 建议 `status` |
|---:|---|---|---|---|
| **1** | 文献库缺失 DOI、卷期或页码 | 靠模型记忆编造 DOI/页码 | 原样写 `"unreported"`（缺年份用 `"n.d."`），记入 `uncertainty` | `success` / `partial` |
| **2** | 正文含库中不存在的 `\cite{missing}` 或悬空 `[99]` | 自造假文献凑数 | 保留原占位，写入 `dangling_keys` 与 `uncertainty` 请作者补录 | `partial` |
| **3** | 预印本排在期刊/会议正式版前面 | 保留预印本丢弃正式版 | 自动晋升正式版为 `kept_key`，回填缺失字段并记 `merge_decisions` | `success` |
| **4** | 同第一作者同年发表多篇不同论文 | 按 `(作者, 年份)` 误合并 | 各自独立保留（APA 加 `2024a/2024b`），写 `non_merge_conflicts` | `success` |
| **5** | `/input` 存在多个文本/摘录/README 文件 | 选错摘录文件或抛 `ValueError` 崩溃 | 脚本排除 `task.md`/`case.json`/摘录/README 后确定性选定主稿，建议显式传真实主稿路径 | `success` |
| **6** | 正文已有 `[N]` 编号但无明确编号列表映射 | 按 `.bib` 文件顺序盲猜 `[1]/[3]` | 保留原稿不动并输出只读 `numeric_diagnostics`；仅在核实映射或传 `--ref-map` 后重排 | `partial` / `success` |
| **7** | 文中含数学区间 `[0, 1]`、年份 `[2024]` 或 `[Table 1]` | 误判为悬空引用或重编号 | 原样保留，脚本自动跳过 | `success` |
| **8** | 正文论断与不可变原文摘录冲突或证据不足 | 悄悄删引用或伪造支持 | 在 `claim_source_links` 标 `mismatch` / `weak_or_partial` 并写 `uncertainty` | `partial` |
| **9** | 材料全内嵌在 `case.json`/`task.md`，无独立文件 | 因缺 `.bib` 报错退出 | 走内嵌抽取分支并过滤提示模板指令行，按 `output_contract` 输出 | `success` / `partial` |
| **10** | `.docx` 含上标/斜体或无 LibreOffice 预览 | 纯文本覆盖毁掉上标或虚构预览 | 用 `find`/`replace` 保上标修补；无 `soffice` 时记录 `skipped_tool_unavailable` | `success` / `partial` |
