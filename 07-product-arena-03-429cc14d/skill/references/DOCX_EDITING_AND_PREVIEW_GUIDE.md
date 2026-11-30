# Word (`.docx`) 定点修补与渲染预览指南（DOCX_EDITING_AND_PREVIEW_GUIDE）

> 适用场景：当 `/input` 中的原稿为 `.docx` 文件时，使用纯标准库工具 `docx_citation_patcher.py` **只修补目标段落与文末参考文献节**，完好保留原稿其余章节样式、表格边框、字体大小、页眉页脚和图片关系。

---

## 一、三步无损修补工作流

### Step 1 — 抽出 DOCX 确定性段落锚点 `P001..Pnnn`
```bash
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py inspect \
  "<PRIMARY_DOCX_PATH>" \
  --out /app/work/docx_paragraphs.json
```
核查每段的 `para_id`（`P001`, `P002`, ...）、样式名 `style`（如 `Heading1`, `Normal`, `TableCell`）与原段落全文。

### Step 2 — 构造定点修补清单 `/app/work/docx_patches.json`
推荐采用 `find` + `replace` 精确替换短语或整段 `new_text`（注意避免误伤无关段落），并用 `references_section.items` 统一重写参考文献标题下方列表：

```json
{
  "patches": [
    {
      "para_id": "P003",
      "find": "低分辨率扫描件上误识率较高 [3]。",
      "replace": "低分辨率扫描件上误识率较高 [1]。"
    },
    {
      "para_id": "P005",
      "new_text": "图模型方法改善了跨页表格连接效果 [2]，多栏布局解析流程完成了结构验证 [3]。"
    }
  ],
  "references_section": {
    "heading_regex": "^(?:References|参考文献|Bibliography)\\b",
    "items": [
      "[1] Smith A. Benchmarking Table OCR Under Low Resolution[C]. ICDAR Proceedings, 2024: 45-52.",
      "[2] Lee B. Cross-Page Table Linking with Graph Models[J]. TPAMI, 2025, 47: 1-14.",
      "[3] Smith A, Zhang W. Layout-Aware Parsing of Scientific PDFs[J]. Journal of Document AI, 2024, 12(3): 101-115. DOI: 10.1000/jdoc.2024.001."
    ]
  }
}
```

### Step 3 — 执行定点写入并尝试渲染视觉预览
```bash
python3 /skills/weekly-skill/scripts/docx_citation_patcher.py patch \
  --docx "<PRIMARY_DOCX_PATH>" \
  --patches /app/work/docx_patches.json \
  --out /app/output/edited_manuscript.docx \
  --render-dir /app/work/docx_preview
```
- **样式保真机制**：保留原 `<w:pPr>`（缩进、行距、居中、标题级别）并克隆首个 `<w:rPr>`（字体、字号、颜色），未列入 `patches` 的正文、表格、图表题注与页面设置字节级原样保留；
- **渲染兜底**：若容器装有 `soffice` 与 `pdftoppm`，自动输出 PDF 与每页 PNG 供检查换页或参考文献溢出；若缺渲染工具则如实输出 `preview_status: "skipped_tool_unavailable"`。
