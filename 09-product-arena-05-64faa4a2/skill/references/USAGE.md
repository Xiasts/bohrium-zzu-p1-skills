# 使用说明（USAGE）

- **依赖**：仅依赖 Python ≥ 3.8 标准库，零外部依赖（若存在 `PyYAML` 则自动增强 `.yaml` 解析，缺失时内置正则键值解析照常工作）。
- **调用步骤**：`methods_auditor.py extract <input_dir> --out /app/work/experiment_facts.json` → 写入 `/app/output/result.json` → `methods_auditor.py audit` 核验。
- **限制**：不对二进制权重文件或未提供的私有服务器硬件配置做猜写，未知参数统一入 `author_confirmation_needed`。
