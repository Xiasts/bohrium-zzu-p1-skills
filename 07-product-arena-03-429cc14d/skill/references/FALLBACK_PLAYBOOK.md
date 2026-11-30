# 异常处置快速索引（FALLBACK_PLAYBOOK）

> 完整 12 类异常应对细则详见 [`FAILURE_MODES_AND_FALLBACKS.md`](FAILURE_MODES_AND_FALLBACKS.md)。

| 异常情况 | 应对方式 | 建议 `status` |
|---|---|---|
| **文献库缺失 DOI、页码或出版年** | 保持 `"unreported"` 并列入 `uncertainty`，严禁靠模型记忆补造 DOI/页码 | `partial` / `success` |
| **正文出现文献库不存在的 `\cite{missing}` 或悬空 `[99]`** | 在 `dangling_keys` 与 `uncertainty` 明示缺失键名与位置，交作者补充条目前不得私自造库 | `partial` |
| **预印本排在正式版前面** | 自动将正式版晋升为 `kept_key` 并回填缺失字段，记入 `merge_decisions` | `success` |
| **同作者同年份不同论文** | 保留为独立条目并写入 `non_merge_conflicts`；APA 风格加 `2024a/2024b` 后缀 | `success` |
| **原稿引文论断与所引文献主题明显不符** | 在 `claim_source_links` 中标注 `status="mismatch"` 并在 `uncertainty` 提示作者核实 | `partial` |
| **无 LibreOffice 无法预览 `.docx`** | 记录 `preview_status="skipped_tool_unavailable"`，交付已校验 OOXML `.docx` + `result.json` | `success` / `partial` |
| **文献库完全为空或格式损坏** | 如实记录失败原因与文件路径，绝不虚构参考文献清单 | `failed` |
