# 12 类常见异常与稳健降级策略（FAILURE_MODES_AND_FALLBACKS）

| 序号 | 异常场景 | 错误做法（严禁） | 正确处置 | 建议 `status` |
|---:|---|---|---|---|
| **1** | 文献库缺失 DOI、卷期或页码 | 凭印象“记忆补全”页码或 DOI | 原样置 `"unreported"`（年份缺用 `"n.d."`），记入 `uncertainty` | `success` / `partial` |
| **2** | 正文出现库中不存在的 `\cite{unknown}` 或悬空 `[99]` | 自己编造一条文献放进列表凑齐编号 | 保持原占位并在 `dangling_keys` 与 `uncertainty` 明示缺失键 | `partial` |
| **3** | 同一文献先出现 arXiv 预印本、后出现期刊正式版 | 只因预印本排在前就保留 arXiv 丢弃正式版 | 用正式版晋升为主条目，从预印本回填缺项并记 `merge_decisions` | `success` |
| **4** | 同作者同年发表 2 篇以上不同论文 | 按 `(作者, 年份)` 误合并成 1 条 | 按题名差异分开保留（APA 加 `2024a/2024b`），写 `non_merge_conflicts` | `success` |
| **5** | 文献库为多格式混杂（BibTeX + RIS + `.enw` + RefWorks） | 只读 `.bib` 导致漏条目 | 用 `bib_manager.py` 统一加载合并后再运行去重 | `success` |
| **6** | 正文仅含旧顺序号 `[3]`, `[1]`, `[2]` 而无 `\cite{}` | 放弃重排或人工数错位 | 按原有文献表序号建立 `number -> key` 映射再按首现重排 | `success` |
| **7** | 文中出现数学区间 `[0, 1]`、年份 `[2024]` 或 `[Table 1]` | 当成悬空引文报错或误重编号为 `[1]` | 原样跳过不改写，审计器自动豁免 | `success` |
| **8** | 正文论断与所引文献主题明显冲突或无根据（如综述顶替定量实测） | 悄悄把引用删掉或编造“文献中测试了 XX” | 保持显式标注 `claim_source_links[].status="mismatch"` 并请作者核实 | `partial` |
| **9** | 输入文件仅内嵌在 `case.json` 或 `task.md`，无独立 `.bib` | 因找不到 `.bib` 文件直接报错退出 | 自动触发 `inspect_inputs.py` / `bib_manager.py` 内嵌回退提取 | `success` / `partial` |
| **10** | `.docx` 文件损坏、加密或非目标格式 | 强行用纯文本覆盖破坏排版 | 尝试只读解析；若失败如实报告并输出 Markdown 文本兜底 | `partial` / `failed` |
| **11** | 未安装 LibreOffice (`soffice`) 无法渲染 `.docx` 预览图 | 伪造“视觉预览无误”日志 | 记录 `preview_status="skipped_tool_unavailable"` 并保留修补 XML 检查结果 | `success` / `partial` |
| **12** | 文献库完全为空或语法严重截断无有效记录 | 虚构参考文献表交差 | 如实写入 `status="failed"` 与具体文件路径/截断报错 | `failed` |
