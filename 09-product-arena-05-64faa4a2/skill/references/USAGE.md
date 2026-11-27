# 使用与方法说明（USAGE）

## 1. 适用场景与核心能力
- **聚焦方向**：以项目真实配置文件、训练脚本、依赖清单、数据与日志为唯一事实源撰写 Methods & Experiments 章节；强校验参数表—正文一致性，缺失条件与无法证实的同预算对照必须转入作者待确认清单，绝不私自补数。
- **支持格式**：`.yaml` / `.yml`（无 `PyYAML` 时内置键—值降级解析）/ `.json` / `.toml` / `.ini` / `.cfg` / `.py` / `.sh` / `.log` / `.txt` / `.md` / `.csv` / `.tsv` / `.docx`（标准库 XML）。

## 2. 调用步骤与自查门禁
1. **自动抽取配置、种子、依赖与指标事实**：
   ```bash
   python3 /skills/weekly-skill/scripts/methods_auditor.py extract /input --out /app/work/experiment_facts.json
   ```
   检查 `parameters`、`seeds`、`dependencies`、`metrics_observed`、`splits_observed` 与 `parameter_conflicts`（跨文件参数不一致清单）。
2. **起草章节、参数表与追问清单**：写入 `/app/output/result.json`（保留 `output_contract` 全字段），参数表每行须注明 `source_file`；同步保存可编辑 Markdown 稿 `/app/output/methods_experiments.md`。
3. **跨文件按源溯源与数值一致性审计**：
   ```bash
   python3 /skills/weekly-skill/scripts/methods_auditor.py audit \
     --result /app/output/result.json \
     --facts /app/work/experiment_facts.json \
     --case /input/case.json
   ```
   校验引用文件存在性、按 `(source_file, param)` 精确对齐配置值（支持 `0.0003 == 3e-4` 科学计数等价）、正文中出现参数名时的数值一致、以及复现核查表完整性。
