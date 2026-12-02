# 本地自测报告（阅读01｜文献文档解析）

> 本报告基于本地 3 个模拟科研 PDF 案例、`1706.03762`（*Attention Is All You Need*）实测以及对抗性门禁校验，原始数据见 `local_eval/eval_summary.json`。

## 1. 实测能力覆盖
- **Case 01 (`sim-case-01`)**：双栏 XY-cut 成对阅读顺序准确率 `1.0`，剥离 9 条页眉页脚（0 泄露），正确识别标题、二级子章节、2 组跨栏/跨页续接、1 个公式、2 条脚注与 2 条参考文献，`validate_result.py` 0 errors / 0 warnings。
- **Case 02 (`sim-case-02`)**：检出 3 张学术表格（含跨页续表 `continuation_of`、表下题注 Table 2 与表注），生成 3 张 PNG 裁剪图，行数据逐格匹配。
- **Case 03 (`sim-case-03`)**：检出全部 3 类退化信号（缺 CMap 乱码页、扫描栅格页、90° 旋转页），渲染 3 张异常页裁剪图并诚实输出 `status="partial"`。
- **真实论文 `1706.03762` (`Attention Is All You Need`)**：准确识别标题 `"Attention Is All You Need"` 与 4 张表，其中 Table 1 合并折行表头 `Sequential Operations`（4 行数据无残留子表头），Table 2 还原 5 列分组表头 `['Model', 'BLEU / EN-DE', 'BLEU / EN-FR', 'Training Cost (FLOPs) / EN-DE', 'Training Cost (FLOPs) / EN-FR']`，Table 3 还原 13 列与表内 `colspan=6` 跨列，紧凑 `document_summary.md` 为 2,746 字节。
- **非阻断校验与对抗测试**：缺失文件返回 `missing_file`；`validate_result.py` 默认仅在真实契约/JSON 失败时返回退出码 `1`，启发式与表头诊断告警返回退出码 `0`（`--strict` 模式全量收集 15 errors 并拦截前缀真实+后缀编造引文）。
