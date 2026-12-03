# 本地模拟案例对照自测报告（写作04｜参考文献与引用管理）

> **说明**：本报告基于自建模拟 `.tex` 稿件与含重复/同作者同名文献 `.bib` 库的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **基线模拟**：`bib_manager.py audit` 检出 **3 errors, 0 warnings**（首次出现顺序错乱 `[1]`、`[2]` 出现在 `[3]` 之后，以及悬空引用 `[9]` 未出现在文末文献表），且未合并预印本与正式版。
- **With Skill**：按 DOI 归并 `smith2024_preprint -> smith2024_pub`；同时拒绝合并同年同第一作者但题名不同的 `smith2024_other`（记录 `non_merge_conflicts`）；正文同步重排为连续 `[1]`、`[2, 3]` 与 `[2]` 并输出规范 GB/T 7714—2015 文末条目；`audit` **PASS（0 errors, 0 warnings）**。
- **回归与打包核验**：实测通过双层大括号 BibTeX `{{A {GNN} Study}}`、`parse_ris`（`EP` 先于 `SP`）与数学区间 `[0, 1]`/`[2024]` 不误判；`skill/` 共 5 个纯 UTF-8 文本文件（23,294 字节），0 `__pycache__`、0 软链接。
