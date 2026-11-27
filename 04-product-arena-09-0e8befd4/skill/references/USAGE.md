# 使用说明（USAGE）

- **依赖**：仅用 Python ≥ 3.8 标准库即可运行；读取 `.pdf` 时自动探测 `fitz` 或 `pdftotext -bbox-layout`。
- **受控关系词表**：`increases`, `decreases`, `improves`, `outperforms`, `causes`, `correlates_with`, `inhibits`, `requires`, `fails_under`, `reports_value`, `supports`, `contradicts`, `uses`, `measured_on`。
- **调用流程**：`prepare_assertions.py` 切分句子并抽线索 → 拆解原子断言并写 `/app/output/result.json` → `verify_nanopubs.py` 校验字段、证据逐字匹配、去重并导出 `.trig`。
- **限制**：纯文本规则无法理解跨图表隐含视觉数值；遇到图表中才出现的数字且文本未述及时，应在 `uncertainty` 中说明需结合图件人工确认。
