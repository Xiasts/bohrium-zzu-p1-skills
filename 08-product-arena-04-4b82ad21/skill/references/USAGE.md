# 使用与方法说明（USAGE）

## 1. 适用场景与四要素闭环
- **聚焦方向**：避免流水账式综述与空洞开篇套话，强制按技术路线分组对比、由参考文献真实局限推导研究空白、并将本文每条宣称贡献严格绑定到真实方法/实验证据条目。
- **支持输入**：结构化材料 `.json`（含参考文献表与本文实证表）、`.bib` 或直接扫描 `/input` 目录自动聚合。

## 2. 调用流程与自查门禁
1. **语料与内部实证建索**：
   ```bash
   python3 /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json
   ```
2. **分组比较矩阵、空白、贡献组装**：
   - 将已有工作划入 ≥ 2 条路线组（`related_work_groups`），每组写清统一对比维度（`comparison_dimensions`）与共同局限（`shared_limitations`）；
   - 每条 `research_gaps` 写明 `derived_from_refs`；每条 `contributions` 绑定 `evidence_ids`；
   - 写入 `/app/output/result.json`（保留 `output_contract` 全字段），并导出可继续编辑稿件 `/app/output/intro_related_work.md`。
3. **引用真伪、覆盖率与空话审计**：
   ```bash
   python3 /skills/weekly-skill/scripts/intro_auditor.py audit \
     --result /app/output/result.json \
     --index /app/work/material_index.json \
     --case /input/case.json
   ```
   拦截未知/编造引用 Key、缺失空白推导链、缺少实证绑定、单组综述及套话开篇警告。
