# 异常与边界处置手册（FALLBACK_PLAYBOOK）

| 异常/边界场景 | 识别信号 | 标准化处置动作 | 推荐 `status` |
|---|---|---|---|
| **原稿存在语义歧义或逻辑矛盾** | 数据前后矛盾、指代对象不明（如 “it improves both” 不清指哪个方法） | 仅做最小语法修正，禁止擅自挑选其一替换；写入 `edits[].risk_flag="ambiguity"` 与 `uncertainty` / `human_review_list` 请求作者确认 | `partial` / `success` |
| **术语表内部冲突或跨节漂移** | 同批输入既有 `graph net` 又有 `GNN` 或英美混写 (`optimize`/`optimise`) | 在 `uncertainty` 列出全部冲突变体与建议主词；按建议锁定一版输出并标明待作者复核确认 | `partial` |
| **目标文体/受众不明** | `task.md` 与 `case.json` 均未指定体裁或语言 | 默认采用中性英文学术期刊正文体裁（`journal_manuscript`）并在 `uncertainty` 说明默认假设与可切换项 | `success` / `partial` |
| **LaTeX 公式、代码块或复杂引用混杂** | 句中含 `$...$`、`\begin{equation}`、`\cite{}`、`\ref{}` 或内联代码 | 保护数学宏、引用命令与代码变量原样不改动，仅润色自然语言连接成分 | `success` |
| **超长多章节稿件接近预算上限** | 超过 250 句或接近 64 次请求/时间限制 | 分批落盘：每完成一节立即写 `/app/output/result.json`（保留 `status="partial"` + 已完成句范围），再运行 `audit` 验证已落盘部分无事实损坏 | `partial` |
| **输入原稿缺失或加密损坏** | `polish_auditor.py index` 返回 `missing_file` / `parse_failed` | 如实记录缺失路径或失败原因并立即中止，绝不凭文件名或领域标签自行编造待润色原文 | `failed` / `unable_to_determine` |
