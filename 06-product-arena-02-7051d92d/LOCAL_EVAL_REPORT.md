# 本地模拟案例对照自测报告（写作02｜学术语言润色 · v4.0.0）

> **说明**：本报告基于自建模拟英文科研草稿 `polish-sim-01` 及 v4.0.0 回归用例的本地对照自测（非平台官方隐藏案例），实测数据见 `local_eval/eval_summary.json`。

## 实测结果
- **基线模拟（自由重写）**：非阻塞 `audit` 默认放行（`baseline_lenient_valid: true`），`--strict` 精准检出 **4 项文档级守恒问题 + 1 项术语漂移**（`14.5% -> 15%`、`[1]` 丢失、弱限定剥离 + `prove` 过断言、`graph net` 残留）。
- **With Skill（Native Reading + `card-lite` + 纯净正文 + `verify_claim`）**：仅记实质改稿卡片，`polished_manuscript.md` 零对比冗余块，`audit(..., strict=True)` **0 errors, 0 warnings**。
- **专项回归**：
  - 拆句/并句 + 部分 `card-lite` 卡片通过 `verify_claim` 与 `audit(..., strict=True)`，零误报；
  - `verify_claim` 精准检出单位篡改（`300 K -> 300 C`）、`Fig. 1 -> Table 1` 错位、引文丢失与正文对比块膨胀；
  - `/input` 混入 `task.md`/`case.json` 提示模板时被黑名单与内容指纹彻底隔离，且正确识别 `rebuttal_or_mixed` 路由。
- **打包核验**：`skill/` 共 **12 个**纯 UTF-8 文本文件（~81 KB），0 `__pycache__`、0 软链接、0 `${SKILL_DIR}`。
