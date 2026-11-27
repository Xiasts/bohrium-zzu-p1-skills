# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对方式 | `status` |
|---|---|---|
| 不同配置文件或代码默认值冲突 | 在正文不强选，列出冲突文件行号并交作者确认 | `partial` |
| 缺少随机种子、GPU 型号或数据划分比例 | 保留空缺写入 `author_confirmation_needed` 与 `uncertainty`，绝不自行补写 | `partial` |
| 缺少基线运行条件证明是否同预算 | 明确标为“同预算未核实，当前对比不可直接宣称公平” | `partial` |
