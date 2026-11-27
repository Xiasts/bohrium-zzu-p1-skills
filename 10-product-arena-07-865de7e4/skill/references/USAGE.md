# 使用与方法说明（USAGE）

## 1. 适用场景与核心能力
- **聚焦方向**：多文件 LaTeX 学术工程一次性全量静态排查（避免“改一行编一次卡在第一条”）、合规导言区与表格修复、多遍 `pdflatex/xelatex + bibtex + pdftoppm` 收敛编译与视觉预览检查。
- **依赖策略**：静态诊断与交付校验 **100% 纯 Python ≥ 3.8 标准库启动**；编译与预览按容器环境自动探测 `pdflatex`、`xelatex`、`lualatex`、`bibtex`、`biber` 与 `pdftoppm`，不存在编译器时诚实返回 `compiler_unavailable` 并输出洁净可编译源码。

## 2. 三步标准命令与自查门禁
1. **静态全量体检**：
   ```bash
   python3 /skills/weekly-skill/scripts/latex_doctor.py diagnose "<MAIN_TEX>" --out /app/work/tex_diag.json
   ```
   一次性定位未闭合大括号、错配/未闭合环境、`tabular` 列数溢出、`UNESCAPED_AMPERSAND`、`booktabs`/`amsmath` 缺失、`hyperref` vs `cleveref` 加载顺序、缺少 `\bibliography` 命令、重复 `\label`、未定义 `\ref` 与悬空 `\cite`。
2. **修复并多遍编译收敛**：将完整可编辑 `.tex`/`.bib` 写入 `/app/output/` 并先落盘 `status="partial"` 的 `result.json`；当 `can_compile=true` 时运行：
   ```bash
   python3 /skills/weekly-skill/scripts/latex_doctor.py compile "<FIXED_MAIN_TEX>" --out-dir /app/output/build
   ```
   自动检查 `aux` 中 `\bibdata` 再运行 `bibtex` 并分析 `.blg` 日志，随后多遍运行直至引用与目录收敛，并用 `pdftoppm` 渲染首页及全文 PNG 预览。
3. **最终交付验证**：
   ```bash
   python3 /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json
   ```
   确认静态 errors 为 0、编译日志无 errors 与未定义引用/标签警告（或无引擎时诚实标 `partial` 与 `compiler_unavailable`）。
