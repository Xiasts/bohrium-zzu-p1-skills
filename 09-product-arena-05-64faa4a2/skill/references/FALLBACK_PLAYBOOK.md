# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对方式 | 建议 `status` |
|---|---|---|
| 不同配置文件或命令行参数冲突（`parameter_conflicts`） | 正文中不擅自四选一或取平均；并列冲突文件、行号与数值，记入 `author_confirmation_needed` 交作者拍板 | `partial` |
| 缺少随机种子、GPU 型号、早停策略或数据划分比例 | 保留空缺写入 `parameter_table`（`value="unreported"`）与 `author_confirmation_needed`，绝不脑补 `seed=42` 或 `A100` | `partial` |
| 仅提供模型代码与配置，无真实运行日志 | 只陈述确定性方法步骤与配置设定，明确写明“暂无实测指标日志，不能报告性能结果” | `partial` |
| 缺少基线运行条件以证明同预算公平对照 | 显式标注“基线同预算条件未证实，当前对比不宣称严格公平超越” | `partial` |
| 输入实验说明全写在 `case.json`/`task.md` 中 | 运行 `extract` 时已自动纳入分析；引用 `source_file` 可写 `"case.json"` 或 `"task.md"` | `success` / `partial` |
