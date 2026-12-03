# 异常处置手册（FALLBACK_PLAYBOOK）

| 异常情况 | 应对方式 | `status` |
|---|---|---|
| 容器未安装 TeX 引擎或缺少特定期刊 `.cls` | 运行静态全量检查修复语法并交付洁净 `.tex`，在 `build_provenance` 与 `uncertainty` 标明缺失引擎/类文件 | `partial` |
| 缺失中文/特殊字体 | 提示运行 `fc-list` 查询已装字体并切换为通用字体或标明待配字体 | `partial` |
| 报错级联（如前文缺 `}` 导致后续十余行报数学错误） | 按静态诊断定位的首个根因修复后重跑，禁止对连环报错盲目加 `$` | `success` / `partial` |
