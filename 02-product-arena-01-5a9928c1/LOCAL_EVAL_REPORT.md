# 本地模拟案例对照自测报告（阅读03｜文献翻译）

> **说明**：本报告为基于自建模拟科研文献案例 `trans-sim-01` 的本地对照自测（非平台官方隐藏案例），全部原始核验结果见 `local_eval/eval_summary.json`。

## 1. 对照结果摘要

| 指标 | 模拟基线（未锁术语/未核验） | **With Skill（分段锁定+核验闭环）** |
|---|---|---|
| 缩写术语自动抽取 (`GNN`, `RMSE`) | 无 | **100% 检出** |
| 术语一致率 (`terminology_consistency_rate`) | **0.6667**（`P004`、`P006` 术语漏译/漂移） | **1.0000**（全篇锁定一致） |
| 数值/引用/图表号/否定保留问题 (`fact_alignment_issues`) | **3 项**（`P004` 漏 `2` 与 `[2]`；`P006` 漏 `0.15` 与 `3`） | **0 项** |
| 契约与完整性校验 (`verify_translation.py`) | **2 errors（`valid=false`）** | **PASS（0 errors, 0 warnings）** |

## 2. 对抗性校验
- 缺失输入文件：`segment_document.py` 返回 `status="missing_file"`。
- 残缺与空译文恶意 JSON：`verify_translation.py` 单次全量拦截 **8 errors**（错误 `case_id`、缺失合同字段、缺 `uncertainty`、空译文、漏译段落 `P002..P006`）。
- 边界回归：实测通过中文图号 `"如图1所示"`、科学计数法 `"1e-4"`、公式引用 `Eq. (1) -> 式(1)` 对齐检验。
- Skill 打包约束：`skill/` 共 6 个纯 UTF-8 文本文件（35,314 字节），0 软链接与 `__pycache__`。
