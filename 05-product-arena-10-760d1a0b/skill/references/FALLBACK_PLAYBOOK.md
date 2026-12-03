# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对规则 | `status` |
|---|---|---|
| 两篇中仅一篇可读或仅有同篇多格式文件 | 如实说明仅存在单篇来源证据，不将同篇 JSON+MD 伪装为跨篇证据 | `partial` |
| `material.json` 混排且部分条目缺 `source_id` | 根据 `role`、`section`、`paragraph_id`（如 `jats-p2-*`）诚实归类为 `secondary`，绝不硬塞 `"primary"` | `success` / `partial` |
| 实体同名但实验条件/物理样本不一致 | 拆建独立节点并在 `non_merge_conflicts` 记录不合并依据 | `success` / `partial` |
| 查询在图谱中无证据支撑 | 返回 `not_established_in_graph`，严禁凭常识外推连接边 | `success` / `partial` |
| 原文仅有 JATS `paragraph_id` 而无 PDF 页码 | 保留真实 `paragraph_id`，禁止自填第 1 页 | `success` / `partial` |
| 引文含轻微空白或连字符/破折号格式差异 | 保留忠实原文片段，`verify_kg.py` 已内置空白/标点容错匹配 | `success` / `partial` |
| 自定义 `output_contract` 字段 | 严格按 `case.json` 要求键名构造 `result.json`；默认 `verify_kg.py` 非阻塞通过 | `success` / `partial` |

---

## 单篇退化与缺失字段时的 `uncertainty` 标准写法（【示例】）

```json
{
  "status": "partial",
  "non_merge_conflicts": [
    {
      "entities": ["Paper 1 Catalyst-X (300 K)"],
      "reason": "Only primary source is present in /input; no secondary paper exists to align or merge against."
    }
  ],
  "uncertainty": [
    {"item": "Secondary paper corpus", "reason": "Missing or empty in /input; cross-paper contrast is not established."},
    {"item": "Sample mass & catalyst loading", "reason": "Not reported in indexed primary paragraphs."}
  ]
}
```
