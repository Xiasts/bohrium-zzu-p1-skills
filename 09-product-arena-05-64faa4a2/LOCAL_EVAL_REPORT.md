# 本地模拟案例对照自测报告（写作09｜方法与实验章节写作 v4.0）

> **说明**：本报告基于自建模拟实验工程（`configs/train.yaml` + `requirements.txt` + `logs/train.log`）的本地对照自测（非平台官方隐藏案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **v4.0 范式升级**：`SKILL.md`（118 行）确立 Native-First 原生直读 `/input` 优先原则与 10 份可复用参考库（覆盖六要素验收清单、中英骨架、覆盖/冲突仲裁、学术文风、13 类失效模式及完整合成示例），`methods_auditor.py` 保持轻量只读、非阻塞与完全向后兼容。
- **提示词隔离核验**：`task.md`、`case.json` 与提示词副本中埋设的伪参数 `0` 条抽取（`files_excluded: 3`）。
- **基线模拟**：默认非阻塞模式 `valid: true`（`0 errors, 4 warnings`，exit 0）；`--strict` 拦截 **3 errors + 1 warning**（引用不存在文件 `guessed_file.yaml`、参数值与配置矛盾、缺失 `reproducibility_checklist` 与具体失效限制）。契约/JSON 错误在默认模式下正确 `exit 1`。
- **With Skill & 回归核验**：`--strict` 下 **PASS（0 errors, 0 warnings）**，支持科学计数法 `3e-4 == 0.0003`；日志 `configured_overrides`（`run.log:1`）与未解释冲突分离通过；跨基线同名参数隔离通过；不可读 PDF Path C 返回 `status="partial_unreadable"` 且 `status="partial"` 产物通过审计。
- **打包核验**：`skill/` 共 12 个纯 UTF-8 文本文件（86,172 字节 / 84.15 KB），`SKILL.md` 118 行，0 `__pycache__`、0 软链接、0 `${SKILL_DIR}`。
