# 使用与脚本调用指南（USAGE - v4.0.0）

## 1. 纯 Python 标准库脚本清单（容器路径 `/skills/weekly-skill/scripts/`）

| 脚本 | 核心职责 | 关键参数与注意事项 |
|---|---|---|
| `inspect_inputs.py` | `/input` 资产盘点、提取 `output_contract` 与 `requested_style`、抽取 `P001..Pnnn` 锚点并判定 `branch` | `inspect_inputs.py /input --out /app/work/input_manifest.json` |
| `bib_manager.py` | 解析 `.bib`/`.ris`/`.enw`/RefWorks `.txt`/`.csv`/`.json` 及内嵌文本；Formal-First 去重；`\cite` / 显式编号同步；审计 | `sync` 优先传**显式主稿与文献库路径**；已有 `[N]` 默认不盲改，核实映射后才传 `--remap-numbered`；文末 `References` 区自动受保护不被正文正则误改 |
| `docx_citation_patcher.py` | OOXML `.docx` 定点修补与可选 `soffice`/`pdftoppm` 预览渲染 | `inspect <docx> --out ...`；`patch --docx ... --patches ... --out ... --render-dir ...`；**优先使用 `find`/`replace`** 保留原有 `<w:vertAlign w:val="superscript"/>` 上标与加粗/斜体 run |
| `audit_delivery.py` | 非阻塞交付审计 | `--result /app/output/result.json --case /input/case.json --manifest /app/work/input_manifest.json`；仅 JSON 损坏/`case_id` 不符/缺失 `output_contract` 必填键/非法 `status` 返回 `exit 1`，质量提醒归入 `warnings` |

## 2. 四步容器标准命令流

```bash
# Step 0: 盘点输入与契约
python3 /skills/weekly-skill/scripts/inspect_inputs.py /input --out /app/work/input_manifest.json

# Step 1: 显式路径文献去重与同步（示例：文本/TeX 分支）
python3 /skills/weekly-skill/scripts/bib_manager.py sync \
  --manuscript "/input/<PRIMARY_MANUSCRIPT>" \
  --bib "/input/<PRIMARY_BIB>" \
  --style "<REQUESTED_STYLE>" \
  --out /app/work/bib_sync.json

# Step 2 (仅 DOCX 分支): 构造 find/replace 补丁并定点修补
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
  --docx "/input/<PRIMARY_DOCX>" \
  --patches /app/work/docx_patches.json \
  --out /app/output/edited_manuscript.docx \
  --render-dir /app/work/docx_preview

# Step 3: 非阻塞最终交付审计
python3 /skills/weekly-skill/scripts/audit_delivery.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --manifest /app/work/input_manifest.json
```

## 3. `docx_patches.json` 推荐格式（run 级保上标修补）

```json
{
  "patches": [
    {"para_id": "P002", "find": "[3]", "replace": "[1]"},
    {"para_id": "P005", "find": "improved accuracy.", "replace": "improved accuracy [2]."}
  ],
  "references_section": {
    "heading_regex": "^(?:references|参考文献|bibliography)\\b",
    "items": [
      "[1] Smith A. Benchmarking table OCR[C]//ICDAR, 2024: 45-52.",
      "[2] Lee B. Cross-page table linking[J]. TPAMI, 2025, 47: 1-14."
    ]
  }
}
```
*(若必须整段重写，`new_text` 也会自动识别原段落中的 `[N]` 上标 `<w:rPr>` 并复用，但局部修改仍首选 `find`/`replace`。)*
