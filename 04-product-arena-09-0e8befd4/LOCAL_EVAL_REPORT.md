# 本地自测报告（阅读04｜Nanopublication v4.0）

> 本报告基于本地模拟案例 `nanopub_sim_01`、JATS XML 案例 `nanopub_sim_02` 及提示词隔离/空目录回退测试，原始数据见 `local_eval/eval_summary.json`。

## 实测结果
- **`nanopub_sim_01`（复合句原子拆解与非阻断门禁）**：将复合句拆为 2 条 `direct_measurement` 断言与 1 条 `cited_work` 断言，`verify_nanopubs.py --strict` 通过（0 errors, 0 warnings）并导出 4-graph TriG（2,027 字节）；默认非阻断模式下仅对真实契约/JSON 失败返回退出码 `1`，启发式告警返回退出码 `0`。
- **`nanopub_sim_02`（JATS XML + 空格容错对账 + 提示词隔离）**：
  - 排除 `case.json` 与 `task.md` 提示词模板（纯提示词目录 `prompt_only_candidates == 0`），保留空目录 `case.json` 显式内嵌正文回退（`embedded_fallback_candidates == 1`）；
  - 从 JATS 提取 `pubinfo_hints`（`doi="10.1000/jats-demo-2026"`, `year=2026`）；
  - 覆盖方法学、定量与局限断言并严格分离 `assertion` / `provenance` / `pubinfo`；
  - 空格容错对账（`0 . 18 eV` vs `0.18 eV`）零误杀（`exact_ws: 2, whitespace_tolerant: 1, unmatched: 0`），`verify_nanopubs.py --strict` 0 errors, 0 warnings。
