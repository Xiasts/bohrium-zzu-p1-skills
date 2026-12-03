# 合并表头（colspan / rowspan）学术表格重建与核验指南

科研论文中三线表、多模型对比表与消融实验表极易在 PDF 抽取时因跨列父表头（`colspan`）、垂直居中/折行表头（`rowspan`）或表内跨列说明行导致整表错列或表头漏进数据区。

---

## 一、四类高发合并表头陷阱与标准还原规则

| 陷阱类型 | 典型原貌 | 错误抽取表现 | 正确重建结果 |
|---|---|---|---|
| **1. `colspan` 跨栏父表头折叠列边界** | `Training Cost (FLOPs)` 横跨 `EN-DE` 与 `EN-FR` | 水平投影把父表头与两侧子列合并为 1 列，导致 `EN-DE EN-FR` 挤进同格 | 识别跨越 ≥2 原子列的父单元格后排除其对列区间聚类的合并影响，拆分出独立子列 `Training Cost (FLOPs) / EN-DE` 与 `Training Cost (FLOPs) / EN-FR` |
| **2. 同名子表头未消歧** | `BLEU` 下有 `EN-DE / EN-FR`，`FLOPs` 下也有 `EN-DE / EN-FR` | `headers` 出现两个 `"EN-DE"` 与两个 `"EN-FR"` | 使用 `"Parent / Child"` 层级拼接：`["Model", "BLEU / EN-DE", "BLEU / EN-FR", "Training Cost (FLOPs) / EN-DE", "Training Cost (FLOPs) / EN-FR"]` |
| **3. `rowspan` 垂直折行表头漏入 `rows[0]`** | `Sequential` 在第一行、`Operations` 在第二行；或 `Model` 垂直居中跨越 3 行表头 | `rows[0]` 变成 `["", "", "Operations", ""]`，`headers[2]` 仅剩 `"Sequential"` | 合并前导非数据表头行（无小数/百分号/复杂度指标），将同列折行拼接为 `"Sequential Operations"`，`rows[0]` 直接从真实首条数据行开始 |
| **4. 表内跨列注释行破坏列数** | 如消融表 `(E)` 行 `"positional embedding instead of sinusoids"` 横跨 6 个超参列 | 把 6 个超参列（`d_model, d_ff, h, d_k, d_v, P_drop`）塌缩成 1 列 | 排除表内 `colspan >= 2` 单元格参与原子列宽聚类；正文中跨列说明保留在起始列并记入 `merged_cells`（`zone="body"`, `colspan=6`） |

---

## 二、对照 `tables.json` 与 `crops/p*_t*.png` 核验清单

1. **查看 `header_rows` 与 `merged_cells`**：确认每张复杂表的 `colspan`、`rowspan` 跨度与 `crops/p*_t*.png` 图像完全一致。
2. **检查 `validate_result.py` 的 `table_diagnostics`**：
   - 若出现 `duplicate leaf header(s)`，说明有 `colspan` 父表头未拼接到子列；
   - 若出现 `rows[0] is sparse and non-numeric`，说明仍有折行子表头漏入数据体；
   - 若出现 `empty non-stub column name(s)`，核对对应列是否丢失上层表头文字（第 0 列首列为空属于合法的学术表行标 stub 留白）。
3. **跨页续表与表注**：核对 `Table N (continued)` 的 `continuation_of` 指针是否指向前页主表 `table_id`，并确保 `Notes:` / `*` / `†` 保留在 `table_footnotes` 中，不混入正文或末行数据。
4. **热力图伪网格识别**：若论文附录包含 attention 可视化热力图或矩阵散点图（通常无 `Table N` 题注、≥12 列且含大量空单元格或短字符），流水线会自动剔除；若人工发现误检伪表，应从交付 `tables` 列表中移除并在 `change_log` 说明。
