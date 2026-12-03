# 使用与方法说明（USAGE）

## 1. 适用范围与核心能力（v4.0.0）
- **协同范式**：DeepSeek 原生精读 `/input` 下真实 `.tex`/`.bib`/`.cls`/`.log` 与 `task.md` 约束在先，轻量非阻塞 `latex_doctor.py` 辅助静态扫雷、模板锁表与多遍编译在后。
- **聚焦方向**：多文件 LaTeX 学术工程全量静态排查（大括号、环境、`tabular`/`tabularx` 列数、`booktabs`/`amsmath` 依赖、加载顺序、引文/标签一致性）、`template_required_items` 模板守恒校验、`task.md` 硬约束提取（`brief_constraints`）、智能引擎识别（中文/`fontspec`/`ctex`/`xeCJK` 自动 `xelatex`，其余优先 `pdflatex`）、`bibtex`/`biber` 多遍收敛编译、`file:line` 日志根因定位及 `pdftoppm` PNG 预览生成。
- **输入隔离**：`task.md` 与 `case.json` 通过文件名黑名单及内容指纹从 TeX/Bib 源码扫描中排除；`case.json` 仅提供 `case_id`/`output_contract`，`task.md` 仅提供 `brief_constraints`（缺失时安全跳过且不降级状态）。
- **依赖策略**：静态诊断与交付校验 **100% 纯 Python ≥ 3.8 标准库**（始终使用 `python3 -B` 运行以保持零 `__pycache__`）；编译自动探测 `pdflatex`/`xelatex`/`lualatex`/`bibtex`/`biber`/`pdftoppm`。

## 2. 三步标准命令（无占位符实参示例）
1. **静态全量体检与模板锁表**：
   ```bash
   python3 -B /skills/weekly-skill/scripts/latex_doctor.py diagnose /input --out /app/work/tex_diag.json
   ```
   若传入单个主文件，可直接指定 `/input/main.tex`；可选 `--task /input/task.md` 与 `--case /input/case.json` 显式指定约束与契约文件。
2. **修复并多遍编译收敛**：修复后的完整 `.tex`/`.bib`/`.cls` 输出至 `/app/output/`，先落盘 `status="partial"` 的 `result.json`；当 `can_compile=true` 时对实际主文件（如 `/app/output/main.tex`）运行：
   ```bash
   python3 -B /skills/weekly-skill/scripts/latex_doctor.py compile /app/output/main.tex --out-dir /app/output/build
   ```
   编译自动启用 `-file-line-error`，按 `engine -> bibtex/biber -> engine -> engine` 执行并生成 `preview_page-*.png`。
3. **最终交付与模板守恒核验**：
   ```bash
   python3 -B /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json --baseline /app/work/tex_diag.json
   ```
   默认非阻塞退出策略：仅在 JSON 缺失/非法、`case_id` 不匹配或缺少 `output_contract` 必填字段时返回 `1`；其余启发式/静态/模板漂移检查写入 `warnings`/`diagnostics` 并退出 `0`（加 `--strict` 可强制退出 `1`）。
