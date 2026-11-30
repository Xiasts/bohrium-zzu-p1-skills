# 使用与方法说明（USAGE）

## 1. 适用范围与支持格式
- **聚焦方向**：文献库可解释去重、同作者同年不同论文防误并、正文—参考文献双向顺序重排、论断—引用精准挂载核对、`GB/T 7714—2015` / `IEEE` / `APA` 格式化，以及悬空/乱序/错配引用审计。
- **输入兼容性**：
  - 稿件（`--manuscript`）：`.md`、`.tex`、`.txt`、`.docx`（标准库 XML 解析）、`.pdf` 或 `/input` 目录（自动回退至 `case.json`/`task.md` 内嵌文本）；
  - 文献库（`--bib`）：`.bib`（支持任意层嵌套大括号）、`.ris`（SP/EP 顺序无关）、`.json` 或目录（自动回退至 `case.json`/`task.md` 内嵌条目）。

## 2. 命令与自查参数
1. **文献去重与正文—参考文献同步重排**：
   ```bash
   python3 /skills/weekly-skill/scripts/bib_manager.py sync \
     --manuscript "<MANUSCRIPT_FILE_OR_DIR>" \
     --bib "<BIB_OR_RIS_OR_DIR>" \
     --style gbt7714 \
     --out /app/work/bib_sync.json
   ```
2. **输出汇编与可编辑文本落盘**：生成满足 `case.json` `output_contract` 的 `/app/output/result.json`（先存 `partial`）并写出 `/app/output/synced_manuscript.md`。
3. **一致性与顺序审计**：
   ```bash
   python3 /skills/weekly-skill/scripts/bib_manager.py audit \
     --result /app/output/result.json \
     --case /input/case.json
   ```
   自动忽略 `[0, 1]` 数学区间与 `[2024]` 年份干扰；在自定义 `output_contract` 下不会因字段命名不同而错误阻塞，追加 `--strict` 可强制执行默认契约门禁。
