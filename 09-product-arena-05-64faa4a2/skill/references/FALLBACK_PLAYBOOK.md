# 异常与降级处置手册（FALLBACK_PLAYBOOK）

| 场景路径 | 判定信号 | 处置策略 | 建议 `status` |
|---|---|---|---|
| **Path A：日志已解释的配置覆盖** | `configured_overrides` 非空（如 `logs/train.log:2` 写明 `Overriding lr from 0.0003 to 0.0001`） | 在正文与 `parameter_table` 同时写明配置初值与生效实测值，并附上 `file:line` 证据，不误判为未决冲突 | `success` / `partial` |
| **未解释的跨文件冲突** | `unexplained_conflicts` 非空（无日志裁决的同名异值） | 禁止私自挑一或取平均；在正文并列各文件 `file:line` 数值，并列入 `author_confirmation_needed` | `partial` |
| **Path B：纯文字或无实测指标（Thin Case）** | `coverage_mode` 为 `prose_only_no_metrics` 或 `config_only_no_metrics` | 仅陈述确定性算法流程与已知配置；所有缺失指标、硬件、种子和划分写 `unreported` 并记入 `author_confirmation_needed`，**绝不编造准确率和耗时** | `partial` |
| **Path C：材料不可读/加密/纯扫描 PDF** | `unreadable_files` 非空（如加密 PDF、损坏 DOCX） | **严禁输出 `status="failed"`（FAIL）**！尽可能从可读文件抢救已证实事实，明确列出不可读文件名及原因，走 Path C 降级交付 | `partial` |
| **缺少基线同预算证据** | 未给出基线训练轮数、调参次数或硬件对比条件 | 明确写明“基线同预算条件未在输入材料中证实，不作严格公平超越断言”，纳入 `limitations` | `partial` |
| **缺少跨种子方差或具体限制** | 仅见单个 `seed` 或泛泛限制说明 | 在 `reproducibility_checklist` 与 `limitations` 写清“单种子结果，缺跨种子方差”及具体失败触发条件 | `partial` |
| **自定义 `output_contract`** | `case.json` 使用陌生必需键名 | 严格按 `case.json` 要求键名构造 `result.json`，绝不硬塞未定义键破坏契约；`methods_auditor.py audit` 默认非阻塞放行 | `success` / `partial` |
