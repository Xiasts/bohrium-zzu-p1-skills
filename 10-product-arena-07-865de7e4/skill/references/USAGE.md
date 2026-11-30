# 使用与方法说明（USAGE）

## 1. 适用范围与核心能力
- **聚焦方向**：多文件 LaTeX 学术工程全量静态排查（大括号、环境、列数、宏包依赖与加载顺序、引文/标签一致性）、智能引擎识别（中文/fontspec 自动 `xelatex`，其余优先 `pdflatex`）、`bibtex`/`biber` 多遍收敛编译及 `pdftoppm` PNG 视觉预览生成。
- **依赖策略**：静态诊断与交付校验 **100% 纯 Python ≥ 3.8 标准库启动**；编译按实际容器自动探测 `pdflatex`/`xelatex`/`lualatex`/`bibtex`/`biber`/`pdftoppm`，缺失编译器时诚实返回 `compiler_unavailable` 并输出静检洁净 `.tex` 源码。

## 2. 三步标准命令与自查门禁
1. **静态全量体检**（支持主 `.tex` 文件或直接传工程目录）：
   ```bash
   python3 /skills/weekly-skill/scripts/latex_doctor.py diagnose "<MAIN_TEX_OR_DIR>" --out /app/work/tex_diag.json
   ```
2. **修复并多遍编译收敛**：修复后的完整 `.tex`/`.bib` 输出至 `/app/output/`，先落盘 `status="partial"` 的 `result.json`；当 `can_compile=true` 时运行：
   ```bash
   python3 /skills/weekly-skill/scripts/latex_doctor.py compile "<FIXED_MAIN_TEX>" --out-dir /app/output/build
   ```
3. **最终交付验证**：
   ```bash
   python3 /skills/weekly-skill/scripts/latex_doctor.py verify --result /app/output/result.json --case /input/case.json
   ```
   支持常见 `fixed_tex_path`/`output_tex_path`/`tex_path`/`main_tex` 字段及自定义 `output_contract` 友好检查（加 `--strict` 可开启默认结构严格模式）。
