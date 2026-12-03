# 最小调用与自定义契约示例（EXAMPLES）

> **声明**：以下全部输入与输出均为**自备构造示例（EXAMPLE）**，仅说明接口与数据结构，**不冒充任何平台正式测试案例**；完整长篇示范见 [`WORKED_EXAMPLE_FULL.md`](WORKED_EXAMPLE_FULL.md)。

## 1. 示例输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "trans-example-001",
  "input_file": "/input/demo_paper.md",
  "target_language": "zh-CN",
  "output_contract": {
    "required_fields": [
      "case_id", "status", "glossary", "bilingual_paragraphs",
      "verification_report", "uncertainty", "change_log"
    ]
  }
}
```

## 2. 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "trans-example-001",
  "status": "success",
  "glossary": [
    {"term_en": "attention mechanism", "term_zh": "注意力机制", "aliases": [], "first_seen": "P001", "source": "auto_extracted"}
  ],
  "bilingual_paragraphs": [
    {
      "para_id": "P001",
      "section": "Abstract",
      "page": 1,
      "original": "The model relies solely on the attention mechanism and does not use recurrence [1]. As shown in Fig. 1, BLEU reaches 28.4.",
      "translation": "该模型仅依赖注意力机制，并未采用循环结构 [1]。如图 1 所示，BLEU 达到 28.4。",
      "back_refs": ["[1]", "Fig. 1 -> 图 1"],
      "translation_notes": ["solely -> 仅；does not use -> 并未采用（保持否定限定关系）"],
      "uncertainty": "低"
    }
  ],
  "verification_report": {"terminology_consistency_rate": 1.0, "fact_alignment_issues": []},
  "uncertainty": [],
  "change_log": [
    "Read demo_paper.md natively and segmented via segment_document.py (1 paragraph).",
    "Locked glossary term 'attention mechanism' -> '注意力机制'.",
    "Verified via verify_translation.py (0 errors, 0 warnings)."
  ]
}
```

## 3. 自定义 `output_contract` 最小适配（【示例】）
当 `case.json` 要求 `{"required": ["case_id", "status", "custom_deliverable"]}` 时，直接输出：
```json
{
  "case_id": "trans-custom-001",
  "status": "success",
  "custom_deliverable": {"summary": "纯净双语译文交付内容（不含元对比块）。"}
}
```
运行 `verify_translation.py`（默认非阻塞模式）将返回 `valid: true`、`exit 0`。

## 4. 负例与正例快速对比（【示例】）
- **Bad（丢否定词 + 术语漂移 + 丢数字）**：原文 *"Traditional DFT pipelines do not scale to 10000 candidate alloys without surrogate screening [2]."* → 错译 *"传统 DFT 流程能扩展到 10000 种合金并结合代理筛选。"*（漏掉 `do not`、`without` 和 `[2]`，语义完全反转）。
- **Good（语义守恒 + 术语一致 + 编号齐全）**：*"在缺乏代理筛选的条件下，传统 DFT 流程无法扩展至 10000 种候选合金 [2]。"*

## 5. 纯净可读译文 `/app/output/translation.md` 最小结构（【示例】）
```markdown
# 标题：注意力机制研究

摘要：该模型仅依赖注意力机制，并未采用循环结构 [1]。如图 1 所示，BLEU 达到 28.4。
```
