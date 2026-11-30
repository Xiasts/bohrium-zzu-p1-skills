# 使用与方法说明（USAGE - v3.0.0）

## 1. 脚本清单与职责分工（全部纯 Python 标准库）

| 脚本 | 核心用途 |
|---|---|
| `scripts/inspect_inputs.py` | 盘点 `/input` 目录、`output_contract` 必需字段、目标引用规范（`gbt7714`/`ieee`/`apa` 等）、抽取 `P001..Pnnn` 段落锚点与路由分支（`docx_targeted_edit` / `text_manuscript_sync` / `lightweight_or_embedded`） |
| `scripts/bib_manager.py` | 解析 `.bib`/`.ris`/`.enw`/RefWorks `.txt`/`.csv`/`.json`（含 `case.json`/`task.md` 内嵌回退）；正式版优先去重；支持 `\cite` 与已编号 `[N]` 双向同步重排；检测段落末尾堆叠引文 |
| `scripts/docx_citation_patcher.py` | 纯标准库 XML 定点修补 `.docx` 指定段落及参考文献列表（保留原有 `<w:pPr>`/`<w:rPr>` 与表格）；可选调用 `soffice` + `pdftoppm` 渲染预览 |
| `scripts/audit_delivery.py` | 非阻塞交付体检：仅在缺失 JSON/`case_id`/`output_contract` 必填键/非法 `status` 时返回 `exit 1`；编号连续性、悬空引用、打包告警、DOCX 缺失等输出到 `warnings`/`diagnostics`（`--strict` 可升级拦截） |

## 2. 标准容器调用命令

```bash
# Step 0: 盘点输入与契约
python3 /skills/weekly-skill/scripts/inspect_inputs.py /input --out /app/work/input_manifest.json

# Step 1: 解析、正式版优先去重与双向同步
python3 /skills/weekly-skill/scripts/bib_manager.py sync --manuscript /input --bib /input --style gbt7714 --out /app/work/bib_sync.json

# Step 2 (仅当输入含 .docx 时): 定点修补并可选渲染预览
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch --docx /input/manuscript.docx --patches /app/work/docx_patches.json --out /app/output/edited_manuscript.docx --render-dir /app/work/docx_preview

# Step 3: 非阻塞交付体检
python3 /skills/weekly-skill/scripts/audit_delivery.py --result /app/output/result.json --case /input/case.json --manifest /app/work/input_manifest.json
```
