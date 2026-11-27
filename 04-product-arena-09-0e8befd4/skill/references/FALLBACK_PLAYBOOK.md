# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 处置规则 | `status` |
|---|---|---|
| 原文加密或文件缺失 | 如实输出错误与文件路径，禁止编造断言 | `refused` / `failed` |
| 扫描页无文字层 | 仅导出可读页断言，不可读页范围记入 `uncertainty` | `partial` |
| 某结论在文中找不到直接证据 | 不写入正式断言或明确标 `evidence_type="inference"` 并说明证据不足 | `partial` |
| 论文内部结论冲突 | 拆建两条独立断言并互相标注 `contradicts`，不私自裁决折中 | `success` / `partial` |
| 文献 DOI/年份缺失 | 在 `pubinfo` 如实填 `"unreported"`，严禁凭记忆猜填元数据 | `success` / `partial` |
