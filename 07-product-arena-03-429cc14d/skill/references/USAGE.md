# 使用与脚本调用指南（USAGE · v4.0.0）

## 1. 脚本清单（`/skills/weekly-skill/scripts/`）

| 脚本 | 核心职责 | 关键约定 |
|---|---|---|
| `bib_manager.py` | 解析 `.bib`/`.ris`/`.enw`/RefWorks `.txt`/`.csv`/`.json`；Formal-First 去重；`\cite` / 显式编号同步；非阻塞契约审计 | 优先传具体文件路径（如 `/input/manuscript.tex`）；传入目录 `/input` 时自动排除 `task.md`/`case.json`/摘录/README 并确定性选定主稿（绝不抛 `ValueError` 崩溃）；绝不按 `.bib` 顺序盲猜 `[N]`；质量诊断不阻塞 `exit 0` |
| `docx_citation_patcher.py` | `.docx` 锚点探测（`inspect`）与 run 级保样式修补（`patch`）+ 可选预览渲染 | 首选 `{"para_id": "P00X", "find": "...", "replace": "..."}` 保留 `<w:vertAlign w:val="superscript"/>` 与粗斜体 |

## 2. 标准命令流（可直接替换具体路径运行，零占位符）

```bash
# 1) 文献去重与引文同步（文本/TeX 分支）
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript /input/manuscript.tex \
  --bib /input/refs.bib \
  --style gbt7714 \
  --out /app/work/bib_sync.json

# 2) 若输入为内嵌或单主稿目录，亦可直接传入 /input
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript /input \
  --bib /input \
  --style apa \
  --out /app/work/bib_sync.json

# 3) 可选 DOCX 分支：先获取 P001..Pnnn 锚点，再按 find/replace 修补
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py inspect /input/manuscript.docx --out /app/work/docx_anchors.json
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
  --docx /input/manuscript.docx --patches /app/work/docx_patches.json \
  --out /app/output/edited_manuscript.docx --render-dir /app/work/docx_preview

# 4) 非阻塞交付审计（仅 JSON/case_id/output_contract/status 错误返回 exit 1）
python3 /skills/weekly-skill/scripts/bib_manager.py audit \
  --result /app/output/result.json --case /input/case.json
```

## 3. 安全护栏
- 仅依赖 Python ≥ 3.8 标准库（可选 PDF 探测 `pymupdf`/`pdftotext`、DOCX 预览探测 `soffice`/`pdftoppm`）。
- 若稿件含现有 `[N]` 且正文未附带可匹配编号参考文献表，请传 `--ref-map /app/work/ref_map.json`；未提供映射时脚本自动保持原稿不动并输出只读诊断 `numeric_diagnostics`。
- 交付正文严禁附带 `Before vs After` 或 `Meta Gain` 对比块。更多细节见 [`FAILURE_MODES_10.md`](FAILURE_MODES_10.md)。
