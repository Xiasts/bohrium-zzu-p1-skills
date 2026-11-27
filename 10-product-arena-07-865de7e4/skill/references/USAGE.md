# 使用说明（USAGE）

- **依赖**：仅依赖 Python ≥ 3.8 标准库运行静态诊断与契约校验；多遍编译与 PNG 预览按容器预装自动探测 `xelatex` / `pdflatex` / `lualatex` / `bibtex` / `pdftoppm`。
- **三步命令**：`latex_doctor.py diagnose` → 修复后 `latex_doctor.py compile` → `latex_doctor.py verify`。
- **限制**：无 TeX 发行版的环境仅运行静态全量源码体检并诚实返回 `compiler_unavailable`；跨页复杂浮动体需结合生成的 PNG 预览人工或视觉检查排版美观度。
