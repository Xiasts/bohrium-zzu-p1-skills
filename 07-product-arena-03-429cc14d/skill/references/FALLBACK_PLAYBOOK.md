# 常见异常与稳健降级策略（FALLBACK_PLAYBOOK - 12 类故障速查）

| 序号 | 异常场景 | 严禁做法 | 正确处置 | 建议 `status` |
|---:|---|---|---|---|
| **1** | 文献库缺失 DOI、卷期或页码 | 靠模型记忆编造 DOI/页码 | 原样置 `"unreported"`（缺年份写 `"n.d."`），记入 `uncertainty` | `success` / `partial` |
| **2** | 正文含库中不存在的 `\cite{missing}` 或悬空 `[99]` | 自造一条假文献凑齐列表 | 保留原占位，写入 `dangling_keys` 与 `uncertainty` 请作者补录 | `partial` |
| **3** | 预印本排在期刊/会议正式版前面 | 保留预印本丢弃正式版 | 自动晋升正式版为 `kept_key`，回填缺失字段并记 `merge_decisions` | `success` |
| **4** | 同第一作者同年发表多篇不同论文 | 按 `(作者, 年份)` 误合并 | 各自独立保留（APA 自动标 `2024a/2024b`），写 `non_merge_conflicts` | `success` |
| **5** | `/input` 混有摘录/笔记 JSON 与多格式文献库 | 盲扫目录把摘录 JSON 当成主稿或文献库 | 先用 `inspect_inputs.py` 锁定路径，传**显式文件路径**调 `bib_manager.py` | `success` |
| **6** | 正文已有旧 `[N]` 编号但文献库无显式编号 | 不核对直接按库顺序重排导致全篇错引 | 默认保持正文 `[N]` 原样；仅在核实 `[N]->条目` 映射后加 `--remap-numbered` | `partial` / `success` |
| **7** | 文中含数学区间 `[0, 1]`、年份 `[2024]` 或 `[Table 1]` | 误判为悬空引用或重编号 | 原样保留，审计器自动跳过 | `success` |
| **8** | 正文论断与所引文献摘录冲突或证据不足 | 悄悄删除引用或伪造“原文支持” | 在 `claim_source_links` 标 `mismatch` / `weak_or_partial` 并写入 `uncertainty` | `partial` |
| **9** | 材料全内嵌在 `case.json` 或 `task.md`，无独立 `.bib` | 因缺 `.bib` 报错退出 | 走内嵌抽取分支并严格按 `output_contract` 输出 | `success` / `partial` |
| **10** | `.docx` 原稿含上标/斜体或文件加密损坏 | 用纯文本覆盖毁掉上标，或损坏时强写假 DOCX | 正常稿件用 `find`/`replace` 保上标修补；损坏如实降级输出 Markdown 并说明 | `partial` / `failed` |
| **11** | 容器无 LibreOffice (`soffice`) 无法渲染预览 | 虚构“已视觉预览无误” | 记录 `preview_status="skipped_tool_unavailable"` 并交付已校验 `.docx` | `success` / `partial` |
| **12** | 文献库完全为空或题目使用陌生自定义 `output_contract` | 编造文献列表，或拒收自定义字段 | 空库如实报 `failed`；自定义契约以 `/input/case.json` 为准，非阻塞审计放行 | `failed` / `success` |
