# 使用说明（USAGE）

- **依赖**：仅依赖 Python ≥ 3.8 标准库，零外部依赖。
- **调用流程**：`intro_auditor.py index` 索引输入文献库与本文方法实验证据 → 按分组对比表与空白推导链起草并写入 `/app/output/result.json` → `intro_auditor.py audit` 校验四要素与引用真伪。
- **限制**：若输入文献库为空或未提供本文实际实验证据，仅能生成带明确缺口标注的草稿骨架并在 `uncertainty` 中请作者补充。
