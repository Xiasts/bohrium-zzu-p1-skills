# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对方式 | `status` |
|---|---|---|
| 文献库为空或仅提供标题 | 禁止自创文献；用 `[NEED_AUTHOR_CITATION]` 占位并在 `uncertainty` 明示 | `partial` / `unable_to_determine` |
| 某条贡献缺少本文实验结果支持 | 降级为预期设计目标或移至人工确认清单，严禁写成已验证提升 | `partial` |
| 两篇相关文献结论矛盾 | 在比较组中如实并列矛盾及各自实验条件，不主观裁决 | `success` / `partial` |
