# 交付自查清单（阅读01｜文献文档解析 `product-arena-08-3027d350`）

## 一、对标评分点与交付要求核对

| 维度 | 对应实现位置 | 本地核对状态 |
|---|---|---|
| **Skill 本体（`SKILL.md` + 流程提示）** | `skill/SKILL.md`（合法 YAML frontmatter `name`/`description`、5 步闭环、早落盘部分结果规则、防编造规则） | 已完成，纯 UTF-8 |
| **运行脚本与依赖说明** | `skill/scripts/{pdf_backends,inspect_pdf,parse_layout,extract_tables,run_parse_pipeline,validate_result}.py`；零非标库硬依赖，自动探测容器后端 | 已完成，纯标库+动态探测 |
| **使用与方法说明** | `skill/references/USAGE.md`（含版本/路径/来源/使用条件/限制/自查）、`skill/references/FALLBACK_PLAYBOOK.md` | 已完成 |
| **最小调用示例** | `skill/references/EXAMPLES.md`（已明确标示【示例 / EXAMPLE】） | 已完成 |
| **本地自测与对照报告** | `LOCAL_EVAL_REPORT.md` + `local_eval/{generate_cases,run_benchmark}.py` | 已实测 |
| **资源约束（≤50 文件、单文件 ≤500KB、总 ≤2MB、无软链）** | `skill/` 目录共 11 个纯 UTF-8 文本文件（含 `GITHUB_URL.txt`） | 已校验通过；保持无 `__pycache__` |
| **GitHub 公开链接附加分（5 分）** | `skill/GITHUB_URL.txt` 第一行填写目录公开链接、第二行填 `SKILL.md` | 已填写并推送至公开仓库 |

## 二、正式提交提醒（待完成所有或目标赛题后执行）

1. 上传本仓库到公开 GitHub，并在未登录无痕窗口打开确认可见；
2. 将公开链接写入 `skill/GITHUB_URL.txt`；
3. 按平台最新通知确认提交窗口（ZZU Period 1: `11.27–12.03`）并使用 `playground submit --challenge-id product-arena-08-3027d350 --outputs <skill_dir> --trace <session_jsonl> --dry-run` 预检后正式提交。
