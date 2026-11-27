# Bohrium Campus Challenge · ZZU Station Period 1 — Agent Skills Suite

本目录包含 **Bohrium 校园挑战赛 · 郑州大学站第一期（AI 文献阅读与学术写作）** 全部 10 道赛题的参赛 Skill 交付物、文档说明、最小调用示例及本地模拟对照自测报告。

> **重要说明**：本仓库仅提供通用 Skill 本体与必要工具脚本，**不包含**任何平台隐藏测试案例、白板答案或预制正式评测结果；各题 `local_eval/` 下的对照实验均基于自备/合成模拟材料构建。

---

## 10 项赛题交付总览

| # | 赛题 | Challenge ID | Skill 目录（提交本体） | 核心突破与脚本工具 | 本地自测状态 |
|---|---|---|---|---|---|
| 01 | 阅读01｜文献文档解析 | `product-arena-08-3027d350` | [`01-product-arena-08-3027d350/skill`](01-product-arena-08-3027d350/skill) | 递归 XY-cut 多栏重排、页眉页脚剥离、三线表/续表与 PNG 裁剪、异常体检与溯源门禁（`run_parse_pipeline.py`, `validate_result.py`） | 3 模拟案例 + 对抗测试 PASS |
| 02 | 阅读03｜文献翻译 | `product-arena-01-5a9928c1` | [`02-product-arena-01-5a9928c1/skill`](02-product-arena-01-5a9928c1/skill) | 切段抽词、全局术语锁定、数值/引用/图表/否定保留核验（`segment_document.py`, `verify_translation.py`） | 模拟对照 + 对抗测试 PASS |
| 03 | 阅读10｜文献总结与结构化笔记 | `product-arena-06-6d8cf72b` | [`03-product-arena-06-6d8cf72b/skill`](03-product-arena-06-6d8cf72b/skill) | 原文章节骨架对齐、研究卡片+限制条件、段落级锚点校验（`build_note_skeleton.py`, `verify_notes.py`） | 模拟对照 + 对抗测试 PASS |
| 04 | 阅读14｜Nanopublication | `product-arena-09-0e8befd4` | [`04-product-arena-09-0e8befd4/skill`](04-product-arena-09-0e8befd4/skill) | 原子断言拆解、受控关系词表、最小证据校验、去重与 TriG 导出（`prepare_assertions.py`, `verify_nanopubs.py`） | 模拟对照 PASS |
| 05 | 阅读15｜文献知识图谱构建 | `product-arena-10-760d1a0b` | [`05-product-arena-10-760d1a0b/skill`](05-product-arena-10-760d1a0b/skill) | 独立多篇语料建索、防根 DOI 跨篇污染、保守实体对齐与不合并冲突、≥3 可执行查询与 GraphML 导出（`kg_engine.py`, `verify_kg.py`） | 模拟对照 PASS |
| 06 | 写作02｜学术语言润色 | `product-arena-02-7051d92d` | [`06-product-arena-02-7051d92d/skill`](06-product-arena-02-7051d92d/skill) | 最小编辑句级对照、数字/引用/限定强度守恒与术语一致审计（`polish_auditor.py`） | 模拟对照 PASS |
| 07 | 写作04｜参考文献与引用管理 | `product-arena-03-429cc14d` | [`07-product-arena-03-429cc14d/skill`](07-product-arena-03-429cc14d/skill) | BibTeX/RIS 可解释去重、正文—列表双向顺序重排、GB/T 7714—2015 格式化与悬空校验（`bib_manager.py`） | 模拟对照 PASS |
| 08 | 写作08｜引言与相关工作写作 | `product-arena-04-4b82ad21` | [`08-product-arena-04-4b82ad21/skill`](08-product-arena-04-4b82ad21/skill) | 路线分组矩阵、空白推导绑定、贡献—实证对齐与防套话/防假引用审计（`intro_auditor.py`） | 模拟对照 PASS |
| 09 | 写作09｜方法与实验章节写作 | `product-arena-05-64faa4a2` | [`09-product-arena-05-64faa4a2/skill`](09-product-arena-05-64faa4a2/skill) | 从配置/代码/日志提取参数、种子与指标，强制表格—正文一致并列出待作者确认缺口（`methods_auditor.py`） | 模拟对照 PASS |
| 10 | 写作13｜LaTeX 写作与编译 | `product-arena-07-865de7e4` | [`10-product-arena-07-865de7e4/skill`](10-product-arena-07-865de7e4/skill) | 全工程静态语法/宏包顺序/表格列溢出/引用诊断、多遍编译、日志根因定位与 PNG 预览（`latex_doctor.py`） | 模拟对照 PASS（静态全量；本机无 TeX 引擎） |

---

## 提交前收尾步骤

1. 将本 `submissions/` 仓库上传至公开 GitHub 仓库（确认在未登录无痕浏览器下可公开访问）。
2. 为第 1–5 题（阅读类，含 5 分 GitHub 公开链接附加分）在各题 `skill/GITHUB_URL.txt` 第一行填入对应目录的公开 GitHub URL（第二行可写 `SKILL.md`）。
3. 使用官方 `@paper2arm/playground-cli` 对各题分别执行 `--dry-run` 预检并提交至对应 `challenge-id`：
   ```bash
   playground submit --challenge-id <CHALLENGE_ID> --outputs <CH_DIR>/skill --trace <SESSION_JSONL> --dry-run
   playground submit --challenge-id <CHALLENGE_ID> --outputs <CH_DIR>/skill --trace <SESSION_JSONL>
   ```
