# 完整端到端工作示例（【合成教学示例 / SYNTHETIC EXAMPLE】）

> **重要声明**：本文档中全部输入文件、论文片段、DOI、人物及断言输出均为**自备合成教学示例（SYNTHETIC EXAMPLE）**，仅用于演示“原生通读 `/input` → 脚本索引 → 三轴原子拆解 → 分离三图谱 → 空格容错对账与 TriG 导出”完整闭环，**绝不代表也不冒充任何平台官方测试案例**。

---

## 1. 输入文件（【合成教学示例 / SYNTHETIC EXAMPLE】）

`/input/case.json`：
```json
{
  "case_id": "synth-np-demo-001",
  "input_file": "/input/paper_excerpt.xml",
  "output_contract": {
    "required_fields": ["case_id", "status", "nanopublications", "uncertainty", "change_log"],
    "properties": {
      "case_id": {"type": "string"},
      "status": {"type": "string"},
      "nanopublications": {"type": "array"},
      "uncertainty": {"type": "array"},
      "change_log": {"type": "array"}
    }
  }
}
```

`/input/paper_excerpt.xml`（含 JATS XML 标签与空格差异演示）：
```xml
<article>
  <front><article-meta>
    <article-id pub-id-type="doi">10.1000/synth-demo-2026</article-id>
    <title-group><article-title>Synthetic Membrane Catalysis Report</article-title></title-group>
    <pub-date><year>2026</year></pub-date>
  </article-meta></front>
  <body>
    <sec><title>2. Methods</title>
      <p>We evaluated <italic>Catalyst-W</italic>(450 K) on the Bench-2026 flow reactor under N2 atmosphere.</p>
    </sec>
    <sec><title>3. Results and Limitations</title>
      <p>Catalyst-W reduces activation energy by 0 . 18 eV and improves selectivity to 93.5% (p &lt; 0.01) [1]. However, selectivity degrades below 75% above 650 K due to sintering. Previous work reported 80.2% selectivity for Catalyst-Y [2].</p>
    </sec>
  </body>
</article>
```

---

## 2. Step 0–1：原生通读 `/input` 并生成 `para_id` 索引

先原生直接阅读 `/input/paper_excerpt.xml`，梳理三轴要点：
- **方法学**：`Catalyst-W` 在 `Bench-2026` 反应器上于 `450 K, N2` 条件下评测；
- **定量结论**：活化能降低 `0.18 eV`，选择性提升至 `93.5%`（`p < 0.01`），以及转引基线 `Catalyst-Y` 为 `80.2%`；
- **局限与负面**：温度超过 `650 K` 时因烧结导致选择性退化至 `< 75%`。

随后运行索引脚本：
```bash
python3 -B /skills/weekly-skill/scripts/prepare_assertions.py /input --out /app/work/assertion_candidates.json
```
脚本自动排除 `case.json`/`task.md`，抽取 `pubinfo_hints`（`doi="10.1000/synth-demo-2026"`, `year=2026`）并为每个段落分配精确 `para_id`（`P001`–`P003`）。

---

## 3. Step 2–3：输出 `/app/output/result.json` 与 4-Graph TriG 校验（【合成教学示例 / SYNTHETIC EXAMPLE】）

```json
{
  "case_id": "synth-np-demo-001",
  "status": "success",
  "nanopublications": [
    {
      "nanopub_id": "NP-001",
      "assertion": {
        "subject": "Catalyst-W",
        "relation": "measured_on",
        "object": "Bench-2026 flow reactor",
        "qualifiers": "450 K under N2 atmosphere",
        "statement": "Catalyst-W was evaluated on the Bench-2026 flow reactor at 450 K under N2 atmosphere."
      },
      "provenance": {
        "para_id": "P002",
        "page": null,
        "section": "2. Methods",
        "evidence_quote": "evaluated Catalyst-W (450 K) on the Bench-2026 flow reactor under N2 atmosphere",
        "evidence_type": "author_claim",
        "confidence": "high"
      },
      "pubinfo": {"paper_id": "10.1000/synth-demo-2026", "doi": "10.1000/synth-demo-2026", "title": "Synthetic Membrane Catalysis Report", "authors": ["unreported"], "year": 2026}
    },
    {
      "nanopub_id": "NP-002",
      "assertion": {
        "subject": "Catalyst-W",
        "relation": "decreases",
        "object": "activation energy by 0.18 eV",
        "qualifiers": "450 K under N2 flow; p < 0.01",
        "statement": "Catalyst-W decreases activation energy by 0.18 eV (p < 0.01)."
      },
      "provenance": {
        "para_id": "P003",
        "page": null,
        "section": "3. Results and Limitations",
        "evidence_quote": "Catalyst-W reduces activation energy by 0.18 eV",
        "evidence_type": "direct_measurement",
        "confidence": "high"
      },
      "pubinfo": {"paper_id": "10.1000/synth-demo-2026", "doi": "10.1000/synth-demo-2026", "title": "Synthetic Membrane Catalysis Report", "authors": ["unreported"], "year": 2026}
    },
    {
      "nanopub_id": "NP-003",
      "assertion": {
        "subject": "Catalyst-W",
        "relation": "improves",
        "object": "selectivity to 93.5%",
        "qualifiers": "450 K under N2 flow; p < 0.01",
        "statement": "Catalyst-W improves selectivity to 93.5% (p < 0.01)."
      },
      "provenance": {
        "para_id": "P003",
        "page": null,
        "section": "3. Results and Limitations",
        "evidence_quote": "improves selectivity to 93.5% (p < 0.01) [1]",
        "evidence_type": "direct_measurement",
        "confidence": "high"
      },
      "pubinfo": {"paper_id": "10.1000/synth-demo-2026", "doi": "10.1000/synth-demo-2026", "title": "Synthetic Membrane Catalysis Report", "authors": ["unreported"], "year": 2026}
    },
    {
      "nanopub_id": "NP-004",
      "assertion": {
        "subject": "Catalyst-W",
        "relation": "fails_under",
        "object": "temperatures above 650 K (selectivity degrades below 75% due to sintering)",
        "qualifiers": "thermal stability limit",
        "statement": "Catalyst-W selectivity degrades below 75% above 650 K due to sintering."
      },
      "provenance": {
        "para_id": "P003",
        "page": null,
        "section": "3. Results and Limitations",
        "evidence_quote": "selectivity degrades below 75% above 650 K due to sintering",
        "evidence_type": "direct_measurement",
        "confidence": "high"
      },
      "pubinfo": {"paper_id": "10.1000/synth-demo-2026", "doi": "10.1000/synth-demo-2026", "title": "Synthetic Membrane Catalysis Report", "authors": ["unreported"], "year": 2026}
    },
    {
      "nanopub_id": "NP-005",
      "assertion": {
        "subject": "Catalyst-Y",
        "relation": "reports_value",
        "object": "80.2% selectivity",
        "qualifiers": "cited prior work [2]",
        "statement": "Catalyst-Y achieved 80.2% selectivity in prior work [2]."
      },
      "provenance": {
        "para_id": "P003",
        "page": null,
        "section": "3. Results and Limitations",
        "evidence_quote": "Previous work reported 80.2% selectivity for Catalyst-Y [2]",
        "evidence_type": "cited_work",
        "confidence": "medium"
      },
      "pubinfo": {"paper_id": "10.1000/synth-demo-2026", "doi": "10.1000/synth-demo-2026", "title": "Synthetic Membrane Catalysis Report", "authors": ["unreported"], "year": 2026}
    }
  ],
  "uncertainty": [
    {"item": "authors", "reason": "Author list omitted in synthetic XML excerpt."}
  ],
  "change_log": [
    "Read /input/paper_excerpt.xml natively and indexed paragraphs via prepare_assertions.py.",
    "Decomposed methodological, quantitative, limitation, and cited_work claims into separated graphs.",
    "Verified schema, controlled relations, whitespace-tolerant reconciliation, and TriG export."
  ]
}
```

运行门禁校验与 TriG 导出：
```bash
python3 -B /skills/weekly-skill/scripts/verify_nanopubs.py \
  --result /app/output/result.json \
  --source-index /app/work/assertion_candidates.json \
  --case /input/case.json \
  --export-trig /app/output/nanopublications.trig
```
输出示例报告（即使原文存在 `0 . 18 eV` 与 `<italic>Catalyst-W</italic>(450 K)` 空格差异）：
```json
{
  "valid": true,
  "error_count": 0,
  "warning_count": 0,
  "nanopub_count": 5,
  "reconciliation_summary": {"exact_ws": 4, "whitespace_tolerant": 1, "unmatched": 0},
  "overbroad_candidates": [],
  "duplicate_candidates": [],
  "errors": [],
  "warnings": []
}
```
并同步生成合法的 `/app/output/nanopublications.trig` 4-graph 文件。

---

## 4. 退化与对抗边界示例（【合成教学示例 / SYNTHETIC EXAMPLE】）

### 场景 A：`/input` 仅含 `task.md` 与 `case.json` 提示词模板（无真实论文）
若 `/input/case.json` 只包含 `{"case_id": "empty-01", "prompt": "Extract nanopublications per output_contract..."}` 且 `/input/task.md` 只含操作指令而没有任何科学段落：
- `prepare_assertions.py /input --out /app/work/assertion_candidates.json` 会通过文件名黑名单与内容指纹自动剔除指令模板，返回 `total_paragraphs: 0, candidate_count: 0, status: "empty_input"`；
- 此时绝不把提示词当作断言输出，而是写入 `status: "unable_to_determine"`（或 `"failed"`）并在 `uncertainty` 说明缺少可读论文正文。

### 场景 B：PDF 连字符断词与数字空格线性化（`whitespace_tolerant` 生效）
若 PDF 文本层抽出 `"Catalyst-W achieved 0 . 18 eV activa-\ntion barrier drop"`，而作者引文写 `"Catalyst-W achieved 0.18 eV activation barrier drop"`：
- 传统严格子串匹配会误判为 `evidence_quote not verbatim`；
- `verify_nanopubs.py` 的 `_preclean` + `_reconcile_quote` 先修复断行连字符并执行紧凑字符序列对齐，将其归入 `reconciliation_summary.whitespace_tolerant += 1`，既避免假拒绝，又严格拦截虚构摘要（如 `"fabricated summary"` 仍被标记不匹配）。

### 场景 C：自定义 `output_contract` 非阻断门禁
若 `case.json` 仅要求 `["case_id", "status", "claims_summary"]` 而未使用 `nanopublications` 键名，默认运行 `verify_nanopubs.py` 会检查 `case_id`、`status` 与 `claims_summary` 均合法后返回 `valid: true, exit 0`，不会因为未提供默认 `nanopublications` 键而错误卡死。

