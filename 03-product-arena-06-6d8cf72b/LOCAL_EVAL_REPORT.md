# 本地模拟案例对照自测报告（阅读10｜文献总结与结构化笔记）

> **说明**：本报告基于自建模拟论文案例 `notes-sim-01`（非平台官方隐藏测试案例），全部实测数据见 `local_eval/eval_summary.json`。

## 对照结果
- **基线模拟**：`verify_notes.py` 检出 **2 errors + 4 warnings**（遗漏 `2. Methods`、`3. Results`、`4. Limitations` 章节，缺少 `paper_card` 条件与局限字段，且无原文 `para_id` 锚点）。
- **With Skill**：`build_note_skeleton.py` 精确识别 4 个正文章节、局限线索段 `P010` 与定量线索段 `P006`/`P008`；输出经 `verify_notes.py` 校验 **PASS（0 errors, 0 warnings，核验 10 条原文锚点）**。
- **对抗验证**：缺失文件返回 `missing_file`；恶意 JSON（错误 `case_id` + 伪造锚点 `P999` + 缺字段）被一次性拦截 **8 errors**；`skill/` 共 6 个纯 UTF-8 文本文件，0 `__pycache__`、0 软链接。
