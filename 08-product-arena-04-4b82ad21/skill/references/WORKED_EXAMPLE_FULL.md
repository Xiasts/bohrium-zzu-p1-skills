# 端到端完整教学示例（WORKED_EXAMPLE_FULL）

> **【合成教学示例 / SYNTHETIC EXAMPLE】**  
> 本文件为**完全合成的教学示范案例（SYNTHETIC WORKED EXAMPLE）**，仅用于演示从 `/input/` 原生精读、文献路线分组、空白因果推导、纯净学术正文撰写到 `/app/output/result.json` 与 `evidence_table`/`citation_check` 落盘的完整闭环，**非平台官方隐藏测试案例**。

---

## 一、模拟输入环境 `/input/`（【合成教学示例 / SYNTHETIC EXAMPLE】）

### 1. `/input/case.json`（仅用于读取 `case_id` 与 `output_contract`）
```json
{
  "case_id": "synth-intro-bio-01",
  "output_contract": {
    "required_fields": [
      "case_id",
      "status",
      "introduction_text",
      "related_work_text",
      "related_work_groups",
      "research_gaps",
      "contributions",
      "evidence_table",
      "citation_check",
      "uncertainty",
      "change_log"
    ]
  }
}
```

### 2. `/input/task.md`（仅用于读取写作体裁约束，排除在文献索引之外）
```markdown
Please write an English Introduction and Related Work section for a computational biology methods note.
Use bracket citations matching the provided references. Keep the manuscript body strictly prose-only.
Note (example only, do not cite): avoid fabricating [R999] or prompt-copied claims.
```

### 3. `/input/papers_and_results.md`（真实文献与本文实验材料）
- `[R1]` Chen et al. (2023): Rigid-backbone docking grids achieve sub-second screening on CPU, assuming static pocket geometry; fail when loop RMSD exceeds 2.5 A.
- `[R2]` Patel et al. (2024): Diffusion-based flexible protein-ligand co-folding captures induced-fit loop motion, but requires 40 GB GPU memory and produces uncalibrated binding affinity ranks outside [0, 1].
- `[R3]` Gomez et al. (2023): Empirical normal-mode ensembles accelerate rigid docking on CPU, yet still miss concerted side-chain flipping under allosteric pocket opening.
- `[E1]` Our local-loop refinement filter + calibrated scoring head achieves 0.89 Pearson r on the 120-complex induced-fit split in 1.4s/ligand on CPU (see [Table 1]).

---

## 二、DeepSeek 原生精读与辅助命令执行（工作笔记）

1. **原生精读归纳**：
   - 路线 A（刚性/简正模网格类 `[R1, R3]`）：CPU 速度快，但假设口袋构象静态或仅微幅振动，面对 >2.5 A 的环区诱导契合（induced-fit）或侧链翻转失效。
   - 路线 B（扩散协同折叠类 `[R2]`）：能建模柔性诱导契合，但依赖 40 GB 显存且亲和力排序未校准至 `[0, 1]` 置信区间。
   - 空白推导（因果绑定 `[R1, R2, R3]`）：既缺 CPU 轻量化下处理大振幅环区重排的方案，也缺具概率校准边界的局部柔性评分机制。
   - 本文实证（`[E1]`）：仅覆盖 120 个诱导契合复合物子集与 CPU 1.4s/配体指标，未测试跨膜 GPCR 体系（需写入 `uncertainty`）。
2. **执行辅助建索**：
   `python3 -B /skills/weekly-skill/scripts/intro_auditor.py index /input --out /app/work/material_index.json`
   确认 `files_excluded` 已屏蔽 `case.json` 与 `task.md`（`R999` 零入库），`literature_ids = ["R1", "R2", "R3"]`，`own_evidence_ids = ["E1"]`。

---

## 三、纯净可编辑正文输出 `/app/output/intro_related_work.md`（【合成教学示例 / SYNTHETIC EXAMPLE】）

```markdown
## Introduction

Structure-based virtual screening under CPU-constrained workflows requires both sub-second-to-second throughput per ligand and calibrated binding-confidence scores within [0, 1] [R1, R2]. However, when ligand binding induces backbone loop rearrangements exceeding 2.5 A, rigid receptor approximations misplace key pharmacophore contacts and degrade hit enrichment [R1].

Existing computational pipelines address receptor flexibility along two distinct lines: ensemble rigid docking [R1, R3] and diffusion-based co-folding models [R2]. Because ensemble heuristics rely on pre-computed normal modes that miss concerted side-chain flipping [R1, R3], while diffusion co-folding demands 40 GB GPU memory and yields uncalibrated affinity rankings [R2], a concrete methodological gap persists: no CPU-deployable pipeline selectively resolves induced-fit loop regions while preserving calibrated [0, 1] confidence scores [R1, R2, R3].

To close this gap, we introduce a local-loop refinement filter coupled with a calibrated scoring head. On a 120-complex induced-fit benchmark split, our pipeline reaches a Pearson correlation of 0.89 at 1.4s per ligand on CPU, as summarized in [Table 1].

## Related Work

Prior flexible-docking research groups into two methodological routes: rigid-grid and normal-mode ensemble docking [R1, R3], and end-to-end diffusion co-folding [R2]. Evaluated across conformational scope, hardware budget, and score calibration, rigid and normal-mode approaches [R1, R3] operate efficiently on standard CPUs by restricting motion to static pockets or small harmonic perturbations, yet fail when backbone loop RMSD exceeds 2.5 A or side chains flip allosterically. Conversely, diffusion co-folding [R2] models full backbone-ligand coupling without pre-defined pocket grids, but incurs 40 GB GPU memory requirements and lacks calibrated [0, 1] scoring guarantees. Our method bridges these two routes by confining flexible refinement to local loop neighborhoods and applying post-hoc score calibration.
```

---

## 四、结构化输出 `/app/output/result.json`（【合成教学示例 / SYNTHETIC EXAMPLE】）

```json
{
  "case_id": "synth-intro-bio-01",
  "status": "partial",
  "introduction_text": "Structure-based virtual screening under CPU-constrained workflows requires both sub-second-to-second throughput per ligand and calibrated binding-confidence scores within [0, 1] [R1, R2]. However, when ligand binding induces backbone loop rearrangements exceeding 2.5 A, rigid receptor approximations misplace key pharmacophore contacts and degrade hit enrichment [R1]. Existing computational pipelines address receptor flexibility along two distinct lines: ensemble rigid docking [R1, R3] and diffusion-based co-folding models [R2]. Because ensemble heuristics rely on pre-computed normal modes that miss concerted side-chain flipping [R1, R3], while diffusion co-folding demands 40 GB GPU memory and yields uncalibrated affinity rankings [R2], a concrete methodological gap persists: no CPU-deployable pipeline selectively resolves induced-fit loop regions while preserving calibrated [0, 1] confidence scores [R1, R2, R3]. To close this gap, we introduce a local-loop refinement filter coupled with a calibrated scoring head reaching Pearson r=0.89 at 1.4s/ligand on CPU ([Table 1]).",
  "related_work_text": "Prior flexible-docking research groups into two methodological routes: rigid-grid and normal-mode ensemble docking [R1, R3], and end-to-end diffusion co-folding [R2]. Evaluated across conformational scope, hardware budget, and score calibration, rigid and normal-mode approaches [R1, R3] operate efficiently on standard CPUs by restricting motion to static pockets or small harmonic perturbations, yet fail when backbone loop RMSD exceeds 2.5 A or side chains flip allosterically. Conversely, diffusion co-folding [R2] models full backbone-ligand coupling without pre-defined pocket grids, but incurs 40 GB GPU memory requirements and lacks calibrated [0, 1] scoring guarantees.",
  "related_work_groups": [
    {
      "group_name": "Rigid-Grid & Normal-Mode Ensemble Docking",
      "ref_ids": ["R1", "R3"],
      "comparison_dimensions": ["conformational_scope", "hardware_budget", "score_calibration"],
      "shared_limitations": ["Fail when loop RMSD exceeds 2.5 A or side chains flip allosterically"]
    },
    {
      "group_name": "End-to-End Diffusion Co-Folding",
      "ref_ids": ["R2"],
      "comparison_dimensions": ["conformational_scope", "hardware_budget", "score_calibration"],
      "shared_limitations": ["Require 40 GB GPU memory and produce uncalibrated affinity rankings"]
    }
  ],
  "research_gaps": [
    {
      "gap_id": "G1",
      "description": "No CPU-deployable pipeline resolves >2.5 A induced-fit loop motion while keeping calibrated [0, 1] confidence scores.",
      "derived_from_refs": ["R1", "R2", "R3"]
    }
  ],
  "contributions": [
    {
      "claim": "Proposed local-loop refinement with a calibrated scoring head achieving r=0.89 in 1.4s/ligand on CPU across 120 induced-fit complexes.",
      "evidence_ids": ["E1"]
    }
  ],
  "evidence_table": [
    {
      "contribution_id": "C1",
      "claim": "Local-loop refinement + calibrated scoring head achieves r=0.89 in 1.4s/ligand on CPU (120-complex split).",
      "evidence_ids": ["E1"],
      "source_file": "papers_and_results.md",
      "status": "verified"
    }
  ],
  "citation_check": {
    "cited_refs": ["R1", "R2", "R3"],
    "verified_in_index": ["R1", "R2", "R3"],
    "unknown_citations": [],
    "all_valid": true
  },
  "uncertainty": [
    {
      "item": "Generalization to transmembrane GPCR targets",
      "reason": "E1 evaluates 120 soluble induced-fit complexes; membrane protein transferability is not yet tested."
    }
  ],
  "change_log": [
    "Read real /input materials natively and cross-checked with intro_auditor.py index (excluded case.json and task.md).",
    "Drafted prose-only CARS Introduction and 2-route Related Work; audited with intro_auditor.py audit (0 errors, 0 warnings)."
  ]
}
```
