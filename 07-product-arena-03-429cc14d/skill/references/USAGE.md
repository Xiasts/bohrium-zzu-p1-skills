# 使用与脚本调用指南（USAGE）

## 1. 脚本清单（`/skills/weekly-skill/scripts/`）

| 脚本 | 核心职责 | 关键约定 |
|---|---|---|
| `bib_manager.py` | 解析 `.bib`/`.ris`/`.enw`/RefWorks `.txt`/`.csv`/`.json`；Formal-First 去重；`\cite` / 显式编号同步；非阻塞契约审计 | 永远优先传**显式主稿与文献库文件路径**；绝不按目录字母序盲猜 `cands[0]`，绝不按 `.bib` 顺序盲猜 `[N]`；质量诊断不阻塞 `exit 0` |
| `docx_citation_patcher.py` | 显式路径 `.docx` 锚点探测（`inspect`）与 run 级保样式修补（`patch`）+ 可选预览渲染 | 首选 `{"para_id": "P00X", "find": "...", "replace": "..."}` 保留 `<w:vertAlign w:val="superscript"/>` 与粗斜体 |

## 2. 标准命令流

```bash
# 1) 显式路径去重与引文同步（文本/TeX 分支）
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript "/input/<EXPLICIT_MANUSCRIPT>" \
  --bib "/input/<EXPLICIT_BIB>" \
  --style "<REQUESTED_STYLE>" \
  --out /app/work/bib_sync.json

# 2) 可选 DOCX 分支：先获取 P001..Pnnn 锚点，再按 find/replace 修补
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py inspect "/input/<EXPLICIT_DOCX>" --out /app/work/docx_anchors.json
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
  --docx "/input/<EXPLICIT_DOCX>" --patches /app/work/docx_patches.json \
  --out /app/output/edited_manuscript.docx --render-dir /app/work/docx_preview

# 3) 非阻塞交付审计（仅 JSON/case_id/output_contract/status 错误返回 exit 1）
python3 /skills/weekly-skill/scripts/bib_manager.py audit \
  --result /app/output/result.json --case /input/case.json
```

## 3. 安全护栏
- 仅依赖 Python ≥ 3.8 标准库（可选 PDF 探测 `pymupdf`/`pdftotext`、DOCX 预览探测 `soffice`/`pdftoppm`）。
- 若稿件含现有 `[N]` 且正文未附带可匹配编号参考文献表，请传 `--ref-map /app/work/ref_map.json`；未提供映射时脚本自动保持原稿不动并输出只读诊断 `numeric_diagnostics`。
- 交付正文严禁附带 `Before vs After` 或 `Meta Gain` 对比块。
