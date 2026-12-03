# 契约对齐、分离图谱与 4-Graph RDF TriG 规范（TRIG_RDF_AND_SCHEMA_GUIDE）

---

## 一、`schema-consistency` 契约严格对齐指南

1. **顶层字段与 `/input/case.json -> output_contract` 完全一致**：
   - 读取 `case.json` 中的 `output_contract`（支持 `required`、`required_fields`、`fields`、`properties` 或列表形态），确保最终 `/app/output/result.json` 包含全部显式必填键；
   - 若 `output_contract.properties.<field>.type` 声明了预期类型（`array`, `object`, `string`, `boolean`, `integer`, `number`），必须严格匹配类型（例如不得把 `nanopublications` 写成单个字典，也不得把 `uncertainty` 写成纯字符串当约定为数组时）；
   - `case_id` 必须与 `case.json` 完全一致；`status` 必须属于 `{"success", "partial", "failed", "unable_to_determine", "refused"}`。
2. **三图谱严格分离存储**：每条 Nanopublication 必须由以下三个独立子对象组成，禁止把引文、DOI 或页码塞进 `assertion`：
   - **`assertion`**：`{"subject": str, "relation": str, "object": str, "qualifiers": str, "statement": str}`
   - **`provenance`**：`{"para_id": "P001", "page": int|null, "section": str, "evidence_quote": str, "evidence_type": str, "confidence": "high|medium|low"}`
   - **`pubinfo`**：`{"paper_id": str, "doi": str, "title": str, "authors": list[str], "year": int|str}`（任何缺失的 DOI/作者/年份一律写 `"unreported"` 并补充到顶层 `uncertainty`）。

---

## 二、标准 4-Graph RDF TriG 序列化结构

调用 `python3 -B /skills/weekly-skill/scripts/verify_nanopubs.py --result /app/output/result.json --source-index /app/work/assertion_candidates.json --case /input/case.json --export-trig /app/output/nanopublications.trig` 会将每条 Nanopublication 序列化为四个命名图（Named Graphs）：

```turtle
@prefix : <http://example.org/nanopub/> .
@prefix np: <http://www.nanopub.org/nschema#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix sio: <http://semanticscience.org/resource/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

:NP_001_head {
  :NP_001 a np:Nanopublication ;
    np:hasAssertion :NP_001_assertion ;
    np:hasProvenance :NP_001_prov ;
    np:hasPublicationInfo :NP_001_pubinfo .
}
:NP_001_assertion {
  :NP_001_claim sio:subject "Catalyst-X" ;
    sio:predicate "decreases" ;
    sio:object "activation energy by 0.25 eV" ;
    sio:statement "Catalyst-X decreases activation energy by 0.25 eV at 450 K under N2 flow." .
}
:NP_001_prov {
  :NP_001_assertion prov:wasQuotedFrom "At 450 K under N2 flow, Catalyst-X reduces activation energy by 0.25 eV" ;
    prov:hadPrimarySource "paper-id" .
}
:NP_001_pubinfo {
  :NP_001 prov:generatedAtTime "unreported" .
}
```

### TriG 导出防错与非阻断校验要点
- **Prefix 完整性**：首部固定声明 `@prefix : <http://example.org/nanopub/> .` 与 `np:`、`prov:`、`sio:`、`xsd:` 前缀；
- **ID 清洗与字符串转义**：`nanopub_id` 经 `[^A-Za-z0-9_-]` 归一化为合法 Turtle/TriG 本地名；字符串字面量经 `_trig_escape` 转义 `\\`、`\"` 与 `\n`/`\r`/`\t`；
- **非阻断门禁机制**：默认校验仅在真实契约/JSON 失败时返回退出码 `1`，TriG 导出同步执行并输出 `reconciliation_summary` 与 `warnings`；若需全部启发式质量项均按错误阻断，显式追加 `--strict`。

---

## 三、常见自定义 `output_contract` 适配模式

不同评测任务可能在 `/input/case.json` 中使用不同的 `output_contract` 形态，`verify_nanopubs.py` 通过 `_extract_contract_spec` 统一解析并严格对齐：

| `output_contract` 形态 | 解析方式 | 对齐要求 |
|---|---|---|
| `{"required_fields": [...]}` | 提取 `required_fields` 列表 | 顶层必须包含列表内全部字段 |
| `{"required": [...], "properties": {...}}` | 同时提取必填键与每个字段 `type` | 必须同时满足字段存在性与 JSON 类型一致性（`array`/`object`/`string`/`integer`/`number`/`boolean`） |
| `{"fields": [...]}` 或 JSON 列表 `["case_id", ...]` | 按顺序提取声明键 | 缺失任意显式声明字段即触发阻塞错误（`exit 1`） |
| 自定义扩展交付字段（不含 `nanopublications`） | 在默认模式下跳过对未声明默认字段的强制阻塞 | 仍对 `case_id`、`status` 与显式声明字段做严格契约检查 |

### 分离图谱与扁平误区对比
- **错误（扁平混写）**：`{"nanopub_id": "NP-1", "subject": "...", "relation": "...", "evidence_quote": "...", "doi": "..."}` — 下游 TriG 导出与图谱审计无法区分断言主体、证据溯源与文献元数据；
- **正确（严格分离）**：每条条目顶层仅保留 `nanopub_id` 以及相互独立的 `assertion`、`provenance`、`pubinfo` 三个子字典。

