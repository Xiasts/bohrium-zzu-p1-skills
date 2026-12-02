# 本地模拟案例对照自测报告（阅读14｜Nanopublication）

> **说明**：本报告基于自建模拟科研文本 `nanopub-sim-01` 的本地对照自测（非平台官方隐藏测试案例），原始评测记录见 `local_eval/eval_summary.json`。

## 对照结果
- **模拟基线**：`verify_nanopubs.py` 检出 **3 errors + 1 warning**（使用非受控关系 `makes_better`、把两条复合事实塞入同一长句、伪造不匹配 `evidence_quote`、缺失 `pubinfo` 文献标识）。
- **With Skill**：将复合句拆解为 2 条原子 `direct_measurement` 断言与 1 条 `cited_work` 断言，全部携带限定条件、逐字匹配的最小充分证据及诚实标明未报告元数据的 `pubinfo`；`verify_nanopubs.py` **PASS（0 errors, 0 warnings）** 并同步导出合规 `nanopublications.trig`。
- **打包核验**：`skill/` 共 6 个纯 UTF-8 文本文件，0 `__pycache__`、0 软链接。
