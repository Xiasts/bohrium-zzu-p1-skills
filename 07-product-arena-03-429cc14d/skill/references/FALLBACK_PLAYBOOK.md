# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对方式 | `status` |
|---|---|---|
| 文献库缺失关键字段或 DOI 缺失 | 保留 `unreported` 并记入 `uncertainty`，严禁伪造 DOI 或页码 | `partial` / `success` |
| 正文出现文献库不存在的 `\cite{missing}` | 在 `dangling_keys` 与 `uncertainty` 明示悬空引用，交作者补充条目 | `partial` |
| 同作者同年份不同论文 | 在 `non_merge_conflicts` 保留独立条目，禁止强行归并 | `success` |
| 文献库完全为空或无法解析 | 如实记录解析失败原因与文件路径 | `failed` |
