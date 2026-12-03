# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对规则 | `status` |
|---|---|---|
| 两篇中仅一篇可读或仅有同篇多格式文件 | 如实说明仅存在单篇来源证据，不将同篇 JSON+MD 伪装为跨篇证据 | `partial` |
| 实体同名但实验条件/物理样本不一致 | 拆建独立节点并在 `non_merge_conflicts` 记录不合并依据 | `success` / `partial` |
| 查询在图谱中无证据支撑 | 返回 `not_established_in_graph`，严禁凭常识外推连接边 | `success` / `partial` |
| 原文仅有 JATS `paragraph_id` 而无 PDF 页码 | 保留真实 `paragraph_id`，禁止自填第 1 页 | `success` / `partial` |
