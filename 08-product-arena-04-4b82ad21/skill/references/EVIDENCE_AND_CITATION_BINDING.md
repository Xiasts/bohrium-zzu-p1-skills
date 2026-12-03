# 实证映射与引用绑定规范（EVIDENCE_AND_CITATION_BINDING）

> 本规范定义 Ch08「对得上」评分维度的核心数据结构与核验规则：确保每一项贡献可回溯至输入内部实证（或 `[AUTHOR CHECK]`）、每一条正文中出现的引用可在真实文献索引中闭环核验，同时保护数学区间与图表编号不被误伤。

---

## 一、`evidence_table` 逐条绑定规范

### 1. 必填字段与语义约束
当 `contributions` 非空时，`result.json` 必须提供与 `contributions` 等长（或全覆盖）的 `evidence_table` 数组，每行包含：
- `contribution_id`：与贡献条目序号对应（如 `"C1"`, `"C2"`）；
- `claim`：简明陈述该贡献的核心论断与适用条件，不得超出内部材料实测范围；
- `evidence_ids`：字符串数组，引用 `/input` 中真实存在的内部实证标识（如 `["E1"]`、`["EV1", "EV2"]`）；若输入未提供实测数据，必须填 `["[AUTHOR CHECK]"]`；
- `source_file`：该实证所在真实输入文件名（如 `"materials.json"`、`"experiment_log.md"`），缺失实证时填 `"author_confirmation_needed"`；
- `status`：`"verified"`（已对照内部材料核实）或 `"[AUTHOR CHECK]"`（待作者补充/确认）。

### 2. 边界忠实度检查（防止贡献越界夸大）
| 输入实证情况 | 允许写入 `claim` 的内容 | 禁止写入的内容 |
|---|---|---|
| 仅在单一数据集 `D1` 测得 `F1=0.91` | `"achieves 0.91 F1 on D1"` | `"achieves SOTA across all benchmarks"` |
| 仅有定性架构描述，无消融指标 | `"introduces module X to decouple Y [AUTHOR CHECK: confirm ablation metrics]"` | 自行估算百分比提升或虚构耗时数据 |
| 输入给出对比基线范围 `0.78–0.82` | `"improves over baselines (0.78–0.82) to 0.91 on D1"` | 篡改基线数值或省略评估指标名称 |

---

## 二、`citation_check` 闭环绑定规范

### 1. 正文引用与结构化字段对齐
`citation_check` 必须如实汇总正文（`introduction_text`、`related_work_text`）及分组矩阵（`related_work_groups[].ref_ids`、`research_gaps[].derived_from_refs`）中出现的全部文献 Key：
```json
"citation_check": {
  "cited_refs": ["R1", "R2", "R3"],
  "verified_in_index": ["R1", "R2", "R3"],
  "unknown_citations": [],
  "placeholders": [],
  "all_valid": true
}
```
- **一致性铁律**：不得在正文中引用 `R4` 却在 `citation_check.cited_refs` 中遗漏；更严禁在存在未知引用时声明 `"all_valid": true`。
- **多文献并列写法**：支持 `[R1, R2]`、`\cite{smith2023,lee2024}`、`[1, 2]` 等格式；若使用数字型 `[1]`，应确保 `/input` 文献列表真实采用数字编号，而非随意编造序号。

### 2. 文献覆盖率（Literature Coverage）策略
- 若 `/input` 提供了 2–15 篇核心文献，应尽量全部纳入相关工作分组横比与引言铺垫，使 `coverage_ratio` 接近 `1.0`；
- 若输入材料为大型文献池（例如 >20 篇），可聚焦与研究空白最相关的核心代表作，并在 `uncertainty` 或 `change_log` 说明筛选依据（不硬凑无关文献）。

---

## 三、数学区间与图表标记安全保护规则

学术论文引言中高频出现非引用的方括号表达式，**必须原样保留且不得被静态校验误判为编造引用**：

| 方括号类型 | 典型示例 | 处理规则 |
|---|---|---|
| **数学闭/开区间与坐标** | `[0, 1]`、`[-1, 1]`、`[0.0, 0.95]`、`[10, 50]` | `intro_auditor.py` 自动识别数值列表与小数/负数/非引用整型范围，保持零误报 |
| **图表/公式/章节引用** | `[Table 1]`、`[Tab. 2]`、`[Fig. 3]`、`[Eq. 1]`、`[Sec. 2]`、`[Algorithm 1]` | 命中 `NON_CITE_PREFIX_RE` 前缀白名单，不进入 `cited_refs` |
| **诚实占位标记** | `[AUTHOR CHECK]`、`[NEED_AUTHOR_CITATION]` | 计入 `placeholders`，不视为编造引用；存在未确认占位时建议将 `status` 置为 `"partial"` |
| **真实文献引用与混合误用** | `[R1, R99]`、`[smith2024]` | 含未入库 Key（如 `R99`）时标记为 `unknown_citations`，须移除或改标 `[NEED_AUTHOR_CITATION]` |

---

## 四、提示词与契约隔离核对清单（Zero Prompt Contamination）

1. 运行 `intro_auditor.py index /input --out /app/work/material_index.json` 后，第一时间核查返回 JSON 的 `files_excluded`；
2. 确认 `task.md`、`case.json` 及任何含 `output_contract` / `case_id` / `/app/output/result.json` 指纹的副本均已被屏蔽；
3. 检查 `literature_ids` 与 `own_evidence_ids`，确认其中没有任何仅出现在任务描述中的示例编号。
