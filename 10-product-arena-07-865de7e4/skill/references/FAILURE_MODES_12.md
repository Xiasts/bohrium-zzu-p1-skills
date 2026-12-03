# 12 类高发异常与边界处置手册（FAILURE_MODES_12）

> 本手册归纳 LaTeX 学术写作与编译评测中 12 类高频故障与边界情形，明确识别信号、安全修复动作与诚实 `status` 判定，防止 Agent 因误修模板或虚构编译状态丢分。

---

## 一、12 类高发异常处置矩阵

| 编号与场景 | 识别信号 | 正确处置策略 | 建议 `status` |
|---|---|---|---|
| **F1. 缺失 TeX 编译器** | `diagnose` 返回 `can_compile=false` | 完成全工程静态诊断与源码修复使 `error_count == 0`；`compile` 返回 `compiler_unavailable`；如实写入 `build_provenance` 与 `uncertainty`，**绝不伪造 PDF 或自称编译通过** | `partial` |
| **F2. 缺失期刊专用 `.cls`/`.sty`** | `File 'xxx.cls' not found` | 先全盘检查 `/input` 及其子目录是否已附带 `.cls`/`.sty` 并完整复制到 `/app/output/`；若确未提供且本地库无此包，保留原 `\documentclass` 声明不降级，静态修完语法后标 `uncertainty` | `partial` |
| **F3. 容器缺少指定系统字体** | `fontspec Error: font ... cannot be found` | 运行 `fc-list` 查可用字体；若任务允许回退字体则用 `\IfFontExistsTF` 保护原声明，否则保留原声明并标明待配字体 | `partial` |
| **F4. 级联假报错雪崩** | 1 处少 `}` 引发后续 30 行 `$ inserted` | 从 `diagnose` / `log_summary.errors` 最小行号的首个错误修起，重跑后再看余下报错；禁止乱加 `$` | `success` / `partial` |
| **F5. 多文件 `\input`/`\include` 路径错误** | `File 'sections/intro.tex' not found` | 将 `/input` 的完整相对目录结构（`sections/`、`figs/`、`.bib`）同步拷贝至 `/app/output/`；确认主 `.tex` 所在目录为编译工作目录 | `success` |
| **F6. 图片文件缺失或扩展名冲突** | `File 'fig1' not found` 或 `.eps` 在 `pdflatex` 报错 | 核对 `/input` 真实图片文件名及路径并拷入 `/app/output/`；缺图严禁造假图片，保留 `\includegraphics` 并在 `uncertainty` 注明缺图 | `partial` |
| **F7. 宽表溢出使用 `\resizebox` 遮掩** | `RESIZEBOX_OVERUSE_WARNING` 或 PNG 字号过小 | 剥离 `\resizebox` 对表格的包裹，改用补全 `{lll}`、`tabularx`、`p{...}`、`table*` 或 `\tabcolsep` | `success` |
| **F8. 数学环境与正文裸露 `&`/`_`/`%`** | `UNESCAPED_AMPERSAND` 或编译报 `Missing $` | 正文与题注中的 `&`、`_`、`%` 转义为 `\&`、`\_`、`\%`；`align`/`cases` 保持数学环境并补 `amsmath` | `success` |
| **F9. `task.md`/`case.json` 污染源码扫描** | 提示词里的示例 `\cite{foo}` 被误报 | 依赖 `latex_doctor.py` 文件名黑名单与内容指纹隔离；`case.json` 仅作契约，`task.md` 仅提取 `brief_constraints` | `success` |
| **F10. 缺少 `task.md`（无 brief）** | `/input/task.md` 不存在 | `brief_constraints` 安全返回 `[]`，**绝不降级 `status`**，直接依据 `/input` 真实 `.tex`/`.bib` 与 `case.json` 执行 | `success` / `partial` |
| **F11. 非标准/自定义 `output_contract`** | `case.json` 不含 `fixed_tex_path` 等默认键名 | `result.json` 严格对齐 `case.json` 的 `output_contract` 键名；默认 `verify` 非阻塞不因自定义字段报错退出 `1` | `success` / `partial` |
| **F12. 编码问题（GBK/BOM/CRLF）** | 中文乱码或 `.tex` 首行 `\ufeff` 报奇怪字符 | 统一以无 BOM UTF-8 读写 `.tex`/`.bib`/`result.json`；中文工程配合 `xelatex` 编译 | `success` |

---

## 二、绝对禁止的 4 种错误“修复”行为

1. **禁止篡改或剥离模板**：严禁把 `\documentclass[conference]{IEEEtran}` 改成 `article`，或删除 `\usepackage{geometry}` / `twocolumn`。
2. **禁止掩耳盗铃删内容**：严禁为了消掉编译报错而整段删除公式、表格或 `\cite{...}`（除非确认是原稿错误拼写且任务允许，否则应修对语法或记录在 `uncertainty`）。
3. **禁止在交付物中夹带元增益对比**：`.tex` 注释/正文及 `result.json` 中严禁写入 `"Baseline vs With-Skill gain"` 等元评测评论。
4. **禁止虚构编译产物**：无编译器时绝不可在 `build_provenance` 伪造 `"status": "compiled"`。
