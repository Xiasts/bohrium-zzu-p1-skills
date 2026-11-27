# 使用说明（USAGE）

- **依赖**：仅依赖 Python ≥ 3.8 标准库，零外部依赖。
- **适用输入**：英文或中英混排学术草稿（`.md` / `.txt` / `.tex` 片段）。
- **步骤**：`polish_auditor.py index` 建句索引 → 锁定术语逐句最小改写写 `/app/output/result.json` → `polish_auditor.py audit` 审计数字/引用/限定词/术语一致性。
- **限制**：对纯逻辑矛盾或缺失实验数据不做主观编造补写，标记于 `uncertainty` 与 `human_review_list`。
