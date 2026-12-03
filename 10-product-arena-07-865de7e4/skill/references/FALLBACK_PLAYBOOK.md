# 异常处置速查手册（FALLBACK_PLAYBOOK）

> 详细 12 类高发故障与恢复策略见 [`FAILURE_MODES_12.md`](FAILURE_MODES_12.md)。

| 异常情况 | 应对方式 | `status` |
|---|---|---|
| 容器未安装 TeX 引擎或缺少特定期刊 `.cls` | 先排查 `/input` 是否自带 `.cls`/`.sty`；确缺时运行静态全量检查修复语法并交付洁净 `.tex`（保留原 `\documentclass` 不降级），在 `build_provenance` 与 `uncertainty` 如实标明 | `partial` |
| 缺失中文/特殊字体 | 运行 `fc-list` 查询容器已装字体并使用 `\IfFontExistsTF` 回退，或保留原声明并标明待配字体 | `partial` |
| 报错级联（如前文缺 `}` 导致后续十余行报数学错误） | 按静态 `diagnose` 或 `file:line` 日志定位的首个根因修复后重跑，禁止对连环报错盲目加 `$` | `success` / `partial` |
| 无 `task.md` 或自定义 `output_contract` | 缺失 `task.md` 时安全跳过 `brief_constraints` 且不降级 `status`；严格按 `case.json` 指定键名输出 `result.json` | `success` / `partial` |
