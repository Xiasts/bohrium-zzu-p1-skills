# 最小调用示例（仅作接口与流程示意）

> **声明**：以下全部输入输出均为**自备模拟示例（EXAMPLE）**，非平台正式测试案例。

## 输入 `/input/case.json`（【示例】）
```json
{
  "case_id": "nanopub-example-001",
  "input_file": "/input/demo.md",
  "output_contract": {
    "required_fields": ["case_id", "status", "nanopublications", "uncertainty", "change_log"]
  }
}
```

## 示例输出 `/app/output/result.json`（【示例 / EXAMPLE】）
```json
{
  "case_id": "nanopub-example-001",
  "status": "success",
  "nanopublications": [
    {
      "nanopub_id": "NP-001",
      "assertion": {
        "subject": "Catalyst-X",
        "relation": "decreases",
        "object": "activation energy by 0.25 eV",
        "qualifiers": "measured at 450 K under N2 flow",
        "statement": "Catalyst-X decreases activation energy by 0.25 eV at 450 K under N2 flow."
      },
      "provenance": {
        "para_id": "P002",
        "page": 1,
        "section": "3. Results",
        "evidence_quote": "At 450 K under N2 flow, Catalyst-X reduces activation energy by 0.25 eV.",
        "evidence_type": "direct_measurement",
        "confidence": "high"
      },
      "pubinfo": {
        "paper_id": "demo-2026",
        "doi": "unreported",
        "title": "Example Catalysis Study",
        "authors": ["Demo Author"],
        "year": 2026
      }
    }
  ],
  "uncertainty": [],
  "change_log": ["Prepared candidates via prepare_assertions.py", "Verified via verify_nanopubs.py (0 errors)"]
}
```
