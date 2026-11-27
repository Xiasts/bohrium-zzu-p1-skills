# 使用与方法说明（USAGE）

## 1. 适用场景与支持格式
- **聚焦方向**：文献库可解释去重、同作者不同论文防误并、正文—参考文献双向首次引用顺序重排、`GB/T 7714—2015` / `IEEE` / `APA` 格式化、悬空与乱序引用拦截。
- **输入支持**：
  - 稿件（`--manuscript`）：`.md`、`.tex`、`.txt`、`.docx`（标准库 XML 解析）或目录；
  - 文献库（`--bib`）：`.bib`（支持任意嵌套大括号）、`.ris`、`.json` 或含多文献文件的目录。

## 2. 调用步骤与自查门禁
1. **去重与双向重排**：
   ```bash
   python3 /skills/weekly-skill/scripts/bib_manager.py sync \
     --manuscript "<MANUSCRIPT_FILE_OR_DIR>" \
     --bib "<BIB_OR_RIS_OR_DIR>" \
     --style gbt7714 \
     --out /app/work/bib_sync.json
   ```
   审查 `dedup.merge_decisions`、`dedup.non_merge_conflicts`（同作者同年不同论文保留独立）、`dangling_keys` 与 `uncited_keys`。
2. **汇编成品并早落盘**：在 `/app/output/result.json` 保留 `output_contract` 全字段并补充 `claim_source_links` 论断—引用语义绑定；同时写入可继续编辑的正文 `/app/output/synced_manuscript.md`。
3. **一致性与顺序审计**：
   ```bash
   python3 /skills/weekly-skill/scripts/bib_manager.py audit \
     --result /app/output/result.json \
     --case /input/case.json
   ```
   校验编号连续 `1..N`、正文首次引用严格递增、`[0, 1]` 数学区间与 `[2024]` 年份不误报、无悬空引用与残留 `\cite{}` 后结束。

## 3. 已知限制
- 本地脚本只核对提供文献库内的字段与编号一致性，不联网查询 Crossref/DOI；缺失页码/DOI 字段一律标 `unreported` 并记入 `uncertainty`。
