# 方法与实验章节 13 类高发失效模式与阻断策略（FAILURE_MODES_13）

> 用途：在原生阅读 `/input` 与最终审校前，逐条排查以下 13 类高频失分陷阱，确保零编造、零污染、零误报。

---

## 1. `task.md` / `case.json` 提示词污染（Prompt Leakage）
- **表现**：把 `task.md` 里的示例超参（如 *"e.g. lr=0.001"*）或 `case.json` 的契约字段名扁平化写入 `parameter_table`，甚至产生伪参数冲突。
- **修复**：严格隔离 `task.md`/`case.json`（`0 params from prompt`），只从真实工程代码/配置/日志抽取事实。

## 2. 硬件规格幻觉（Hardware Hallucination）
- **表现**：输入没有任何显卡信息，正文却习惯性写 *"All experiments are conducted on 8x NVIDIA A100 (80GB) GPUs"*。
- **修复**：未在材料中观察到的 GPU 型号、卡数、显存与训练时长一律写 `unreported` 并归入 `author_confirmation_needed`。

## 3. 单种子隐瞒方差缺失（Single-Seed Variance Blindness）
- **表现**：日志仅跑过 `seed=42`，正文却报告单次成绩并直接宣称模型稳定有效。
- **修复**：在 `reproducibility_checklist` 与 `limitations` 明确写清 *“Single fixed seed (`42`); cross-seed variance is unreported.”*。

## 4. 跨基线同名参数误判（Cross-Baseline Parameter Conflation）
- **表现**：把 `configs/train.yaml`（`lr=0.0003`）和 `configs/baseline.yaml`（`lr=0.01`）混为一谈或互相报错。
- **修复**：按 `source_file` 严格隔离每个模型/基线的参数行，审计只在同一 `source_file` 内核对。

## 5. 无依据私自仲裁冲突（Silent Conflict Averaging / Picking）
- **表现**：`train.yaml` 写 `batch_size=32`，`ablation.sh` 写 `--batch_size 64`，作者私自挑 `32` 写入正文而不说明冲突。
- **修复**：无日志裁决即属 `unexplained_conflicts`，必须在正文并列差异与 `file:line`，交入 `author_confirmation_needed` 并设 `status="partial"`。

## 6. 把已记录的日志覆盖误报为冲突（Ignoring Logged Overrides）
- **表现**：`logs/train.log:2` 明文记录 `Overriding lr from 0.0003 to 0.0001`，却仍被当成未决冲突或死扣初值。
- **修复**：识别 `configured_overrides`，以 `file:line` 为证据在正文写清“初值 → 实测生效值”闭环。

## 7. 把配置设定当成实测指标（Config-as-Execution Fabrication）
- **表现**：输入仅有 `.yaml` 和 `.py`（无 `.log`/`.csv`），正文却编造出 *"val_acc=92.4% converged at epoch 50"*。
- **修复**：走 **Path B（无日志薄案例）**，只描述配置设定与方法步骤，明确声明无实测指标日志，`status="partial"`。

## 8. 缺乏同预算证据却宣称公平超越（Unfair Baseline Claim）
- **表现**：只知道主模型配置，未知基线训练轮数/超参调优次数，却写 *"significantly outperforms baseline under fair settings"*。
- **修复**：四维公平核对缺一即不可断言公平超越，明确标明“基线同预算条件未证实”。

## 9. 数据划分与泄漏风险模糊（Split & Leakage Ambiguity）
- **表现**：仅见 `train 80% / val 20%`，正文擅自补成 `80/10/10` 或宣称已做严格零泄漏分层。
- **修复**：按实际日志写清已知划分，缺失测试集比例或划分依据如实记入 `author_confirmation_needed`。

## 10. 依赖版本号随意补全或忽略（Dependency Misattribution）
- **表现**：`requirements.txt` 写 `torch`（无版本号），正文却写 `PyTorch 2.1.0`。
- **修复**：无版本号必须标 `unpinned`，有精确版本（如 `torch==2.3.1`）必须逐字匹配。

## 11. 第 6 要素空泛套话（Vague "Future Work" Limitations）
- **表现**：`limitations` 仅写 *"In future work, we will test on more datasets"*，无具体失败场景。
- **修复**：列出可定位的失效边界（初始化方差未知、截断超限、域偏移未测、基线算力不对等）。

## 12. 主正文夹带元对比或增益块（In-Body Meta Bloat）
- **表现**：在 `methods_experiments.md` 或 `experiments_section_text` 末尾附带 `Before vs After`、`Skill Gain` 表格。
- **修复**：主交付物保持 100% 纯净学术正文，修改日志仅写入 `result.json` 的 `change_log`。

## 13. 材料不可读时错误返回 FAIL（Path C Misclassification）
- **表现**：遇到加密 PDF、纯扫描件或损坏 DOCX 无法提取文本时，直接返回 `status="failed"` 中止交付。
- **修复**：走 **Path C**——抢救可读文件事实，列出 `unreadable_files` 与作者待办，诚实交付 `status="partial"`（永不输出 `failed`）。
