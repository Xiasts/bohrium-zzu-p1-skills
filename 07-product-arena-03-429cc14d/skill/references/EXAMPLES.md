# 最小调用示例（仅作接口与流程示意）

> **声明**：以下内容均为**自备模拟示例（EXAMPLE）**，非平台正式案例。

## 示例输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "cite-example-001",
  "output_contract": {
    "required_fields": ["case_id", "status", "synced_manuscript", "references", "merge_decisions", "non_merge_conflicts", "claim_source_links", "uncertainty", "change_log"]
  }
}
```

## 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "cite-example-001",
  "status": "success",
  "synced_manuscript": "Transformer architectures [1] improved translation quality.",
  "references": [{"number": 1, "key": "vaswani2017", "doi": "10.5555/3295222.3295349", "formatted": "[1] Vaswani A. Attention Is All You Need[C]. NeurIPS, 2017: 5998-6008. DOI: 10.5555/3295222.3295349."}],
  "merge_decisions": [{"kept_key": "vaswani2017", "merged_key": "vaswani2017_arxiv", "reason": "title_similarity_0.98_same_author"}],
  "non_merge_conflicts": [],
  "claim_source_links": [{"citation": "[1]", "claim": "Transformer architectures improved translation quality.", "status": "matched"}],
  "uncertainty": [],
  "change_log": ["Synced 1 reference via bib_manager.py", "Audited via bib_manager.py audit (0 errors)"]
}
```
