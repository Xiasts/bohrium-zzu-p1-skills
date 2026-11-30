#!/usr/bin/env python3
"""LaTeX Project Static Analyzer, Multi-Pass Compiler, Log Root-Cause Parser,
and PDF/PNG Preview Generator for Challenge 10 (LaTeX Writing & Compilation / product-arena-07-865de7e4).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


ENV_BEGIN_RE = re.compile(r"\\begin\{([A-Za-z0-9_*]+)\}")
ENV_END_RE = re.compile(r"\\end\{([A-Za-z0-9_*]+)\}")
USEPACKAGE_RE = re.compile(r"\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}")
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:eq|page|auto|c|C)?ref\{([^}]+)\}")
CITE_RE = re.compile(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}")
BIBITEM_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")
TABULAR_COL_RE = re.compile(r"\\begin\{(?:tabular|tabularx|longtable)\}(?:\{[^}]*\})?\{([^}]+)\}")
AMSMATH_ENV_RE = re.compile(r"\\begin\{(?:align\*?|aligned|alignat\*?|gather\*?|multline\*?|cases|split|pmatrix|bmatrix|vmatrix|Bmatrix)\}")
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def safe_print_json(obj: Any) -> None:
    configure_utf8_stdio()
    try:
        sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    except UnicodeEncodeError:
        sys.stdout.write(json.dumps(obj, ensure_ascii=True, indent=2) + "\n")


def probe_tex_toolchain() -> Dict[str, Any]:
    tools = {t: shutil.which(t) for t in ("pdflatex", "xelatex", "lualatex", "latexmk", "bibtex", "biber", "kpsewhich", "pdftoppm", "fc-list")}
    versions: Dict[str, str] = {}
    for t in ("pdflatex", "xelatex", "latexmk"):
        if tools.get(t):
            try:
                p = subprocess.run([t, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
                versions[t] = (p.stdout.splitlines()[0] if p.stdout else "").strip()
            except Exception:
                pass
    return {"tools": tools, "versions": versions, "can_compile": any(tools.get(k) for k in ("xelatex", "pdflatex", "lualatex", "latexmk"))}


def _strip_tex_comment(line: str) -> str:
    out = []
    i = 0
    while i < len(line):
        if line[i] == "%" and (i == 0 or line[i - 1] != "\\"):
            break
        out.append(line[i])
        i += 1
    return "".join(out)


def _count_tabular_spec_cols(spec: str) -> int:
    cleaned = re.sub(r"@\{[^}]*\}", "", spec)
    def expand_mult(m: re.Match[str]) -> str:
        return m.group(2) * int(m.group(1))
    cleaned = re.sub(r"\*\{(\d+)\}\{([^}]*)\}", expand_mult, cleaned)
    return sum(1 for ch in cleaned if ch in "lcrpbmX")


def _resolve_main_tex(tex_or_dir: Path) -> Optional[Path]:
    if tex_or_dir.is_file():
        return tex_or_dir
    if tex_or_dir.is_dir():
        texs = sorted(p for p in tex_or_dir.rglob("*.tex") if p.is_file())
        if not texs:
            return None
        with_dc = [p for p in texs if "\\documentclass" in p.read_text(encoding="utf-8", errors="replace")]
        pool = with_dc or texs
        for preferred in ("main.tex", "paper.tex", "manuscript.tex"):
            for p in pool:
                if p.name.lower() == preferred:
                    return p
        return pool[0]
    return None


def analyze_tex_project(tex_path: Path) -> Dict[str, Any]:
    resolved = _resolve_main_tex(tex_path)
    if resolved is None or not resolved.is_file():
        return {"status": "missing_file", "error": f"Main .tex file not found: {tex_path}"}
    tex_path = resolved

    project_dir = tex_path.parent
    tex_files = [tex_path] + sorted(p for p in project_dir.rglob("*.tex") if p.resolve() != tex_path.resolve())
    bib_files = sorted(project_dir.rglob("*.bib"))

    issues: List[Dict[str, Any]] = []
    labels: Dict[str, List[str]] = {}
    refs: List[Tuple[str, str, int]] = []
    cites: List[Tuple[str, str, int]] = []
    packages: List[Tuple[str, str, int]] = []
    uses_booktabs_cmd = False
    uses_amsmath_env = False
    uses_cjk_chars = False
    has_bib_cmd = False

    bib_keys = set()
    for bf in bib_files:
        for m in BIBITEM_RE.finditer(bf.read_text(encoding="utf-8", errors="replace")):
            bib_keys.add(m.group(1).strip())

    for tf in tex_files:
        rel = str(tf.relative_to(project_dir)).replace("\\", "/")
        lines = tf.read_text(encoding="utf-8", errors="replace").splitlines()
        brace_balance = 0
        env_stack: List[Tuple[str, str, int]] = []
        tabular_cols_stack: List[int] = []

        for lno, raw in enumerate(lines, 1):
            code = _strip_tex_comment(raw)
            if not code.strip():
                continue
            if re.search(r"[\u4e00-\u9fff]", code):
                uses_cjk_chars = True
            if re.search(r"\\(?:toprule|midrule|bottomrule)\b", code):
                uses_booktabs_cmd = True
            if AMSMATH_ENV_RE.search(code):
                uses_amsmath_env = True
            if re.search(r"\\(?:bibliography|addbibresource|printbibliography)\b|\\begin\{thebibliography\}", code):
                has_bib_cmd = True

            # Ignore \{ and \} only when not preceded by another \ (so \\{ counts as newline + '{')
            stripped_esc = re.sub(r"(?<!\\)\\[{}]", "", code)
            brace_balance += stripped_esc.count("{") - stripped_esc.count("}")
            if brace_balance < 0:
                issues.append({"severity": "error", "code": "UNMATCHED_CLOSING_BRACE", "file": rel, "line": lno, "detail": "Extra '}' found."})
                brace_balance = 0

            for m in ENV_BEGIN_RE.finditer(code):
                ename = m.group(1)
                env_stack.append((ename, rel, lno))
                if ename in ("tabular", "tabularx", "longtable"):
                    tm = TABULAR_COL_RE.search(code[m.start():])
                    if tm:
                        tabular_cols_stack.append(_count_tabular_spec_cols(tm.group(1)))
            for m in ENV_END_RE.finditer(code):
                ename = m.group(1)
                if ename in ("tabular", "tabularx", "longtable") and tabular_cols_stack:
                    tabular_cols_stack.pop()
                if not env_stack:
                    issues.append({"severity": "error", "code": "STRAY_END_ENV", "file": rel, "line": lno, "detail": f"\\end{{{ename}}} without matching \\begin"})
                elif env_stack[-1][0] != ename:
                    top_name, top_f, top_l = env_stack.pop()
                    issues.append({"severity": "error", "code": "MISMATCHED_ENV", "file": rel, "line": lno, "detail": f"Expected \\end{{{top_name}}} (opened {top_f}:{top_l}), got \\end{{{ename}}}"})
                else:
                    env_stack.pop()

            cur_tab_cols = tabular_cols_stack[-1] if tabular_cols_stack else None
            if cur_tab_cols and "&" in code and "\\begin" not in code and "\\multicolumn" not in code:
                amps = len(re.findall(r"(?<!\\)&", code))
                if amps + 1 > cur_tab_cols:
                    issues.append({"severity": "error", "code": "TABULAR_COL_OVERFLOW", "file": rel, "line": lno, "detail": f"Row has {amps + 1} columns (& count={amps}), but spec declares {cur_tab_cols}."})

            in_align_env = any(e[0].rstrip("*") in ("tabular", "tabularx", "longtable", "align", "aligned", "alignat", "eqnarray", "cases", "split", "matrix", "pmatrix", "bmatrix", "vmatrix", "array") for e in env_stack)
            if cur_tab_cols is None and not in_align_env and "$" not in code and "\\(" not in code and not re.search(r"\\(?:includegraphics|url|href|label|ref|cite|input|include)\b", code):
                if re.search(r"(?<!\\)&", code):
                    issues.append({"severity": "error", "code": "UNESCAPED_AMPERSAND", "file": rel, "line": lno, "detail": "Unescaped '&' outside tabular/align environment."})

            for pm in USEPACKAGE_RE.finditer(code):
                for pk in pm.group(1).split(","):
                    packages.append((pk.strip(), rel, lno))
            for lm in LABEL_RE.finditer(code):
                labels.setdefault(lm.group(1).strip(), []).append(f"{rel}:{lno}")
            for rm in REF_RE.finditer(code):
                for rk in rm.group(1).split(","):
                    if rk.strip():
                        refs.append((rk.strip(), rel, lno))
            for cm in CITE_RE.finditer(code):
                for ck in cm.group(1).split(","):
                    if ck.strip():
                        cites.append((ck.strip(), rel, lno))

        if brace_balance > 0:
            issues.append({"severity": "error", "code": "UNCLOSED_BRACE_EOF", "file": rel, "line": len(lines), "detail": f"{brace_balance} unclosed '{{' at end of file."})
        for ename, ef, el in env_stack:
            issues.append({"severity": "error", "code": "UNCLOSED_ENV", "file": ef, "line": el, "detail": f"\\begin{{{ename}}} never closed."})

    pkg_names = [p[0] for p in packages]
    if uses_booktabs_cmd and "booktabs" not in pkg_names:
        issues.append({"severity": "error", "code": "MISSING_PACKAGE_BOOKTABS", "file": tex_path.name, "line": 1, "detail": "Uses \\toprule/\\midrule/\\bottomrule without \\usepackage{booktabs}."})
    if uses_amsmath_env and not any(p in pkg_names for p in ("amsmath", "mathtools")):
        issues.append({"severity": "error", "code": "MISSING_PACKAGE_AMSMATH", "file": tex_path.name, "line": 1, "detail": "Uses align/cases/matrix environment without \\usepackage{amsmath} or mathtools."})
    if "hyperref" in pkg_names and "cleveref" in pkg_names and pkg_names.index("hyperref") > pkg_names.index("cleveref"):
        issues.append({"severity": "warning", "code": "PACKAGE_ORDER_HYPERREF_CLEVEREF", "file": tex_path.name, "line": 1, "detail": "cleveref should normally be loaded AFTER hyperref."})
    if uses_cjk_chars and not any(p in pkg_names for p in ("ctex", "xeCJK")):
        issues.append({"severity": "warning", "code": "CJK_PACKAGE_RECOMMENDED", "file": tex_path.name, "line": 1, "detail": "Document contains CJK characters; consider \\usepackage{ctex} or xeCJK with xelatex."})

    for tf in tex_files:
        rel = str(tf.relative_to(project_dir)).replace("\\", "/")
        for lno, raw in enumerate(tf.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            code = _strip_tex_comment(raw)
            if "\\resizebox" in code and ("tabular" in code or "table" in tf.read_text(encoding="utf-8", errors="replace")):
                issues.append({"severity": "warning", "code": "RESIZEBOX_OVERUSE_WARNING", "file": rel, "line": lno, "detail": "Avoid wrapping wide tables in \\resizebox; prefer tabularx / p{width} / \\tabcolsep."})
                break

    for lbl, locs in labels.items():
        if len(locs) > 1:
            issues.append({"severity": "error", "code": "DUPLICATE_LABEL", "file": locs[1].split(":")[0], "line": int(locs[1].split(":")[1]), "detail": f"Duplicate \\label{{{lbl}}} at {locs}"})
    for rkey, rf, rl in refs:
        if rkey not in labels:
            issues.append({"severity": "warning", "code": "UNDEFINED_REF", "file": rf, "line": rl, "detail": f"ref{{{rkey}}} has no matching \\label."})
    if cites and not has_bib_cmd:
        issues.append({"severity": "error", "code": "MISSING_BIBLIOGRAPHY_CMD", "file": tex_path.name, "line": 1, "detail": "Uses \\cite{...} without \\bibliography, \\addbibresource, or thebibliography."})
    if bib_files:
        for ckey, cf, cl in cites:
            if ckey not in bib_keys:
                issues.append({"severity": "error", "code": "UNDEFINED_CITE", "file": cf, "line": cl, "detail": f"\\cite{{{ckey}}} not found in .bib files."})

    return {
        "status": "ok",
        "main_tex": str(tex_path),
        "tex_files_count": len(tex_files),
        "bib_files_count": len(bib_files),
        "packages": pkg_names,
        "uses_cjk": uses_cjk_chars,
        "issues": issues,
        "error_count": sum(1 for i in issues if i["severity"] == "error"),
        "warning_count": sum(1 for i in issues if i["severity"] == "warning"),
        "toolchain": probe_tex_toolchain(),
    }


def parse_tex_log(log_text: str) -> Dict[str, Any]:
    errors = []
    warnings = []
    overfulls = []
    for idx, ln in enumerate(log_text.splitlines(), 1):
        if ln.startswith("!"):
            errors.append({"line": idx, "message": ln})
        elif "LaTeX Warning:" in ln or "Undefined" in ln:
            warnings.append({"line": idx, "message": ln.strip()})
        elif "Overfull \\hbox" in ln:
            overfulls.append({"line": idx, "message": ln.strip()})
    return {"errors": errors, "warnings": warnings, "overfull_hbox": overfulls}


def compile_project(tex_path: Path, out_dir: Path, engine: str = "auto") -> Dict[str, Any]:
    resolved_tex = _resolve_main_tex(tex_path)
    if resolved_tex is None:
        return {"status": "missing_file", "error": f"Main .tex file not found: {tex_path}"}
    tex_path = resolved_tex
    tc = probe_tex_toolchain()
    tools = tc["tools"]
    if not tc["can_compile"]:
        return {"status": "compiler_unavailable", "toolchain": tc, "note": "No pdflatex/xelatex/lualatex/latexmk found; return static diagnostics only."}

    chosen = engine
    if chosen == "auto":
        diag = analyze_tex_project(tex_path)
        chosen = "xelatex" if (diag.get("uses_cjk") and tools.get("xelatex")) else ("pdflatex" if tools.get("pdflatex") else "xelatex")
    if not tools.get(chosen):
        chosen = next(k for k in ("pdflatex", "xelatex", "lualatex") if tools.get(k))

    resolved_out = out_dir.resolve()
    resolved_out.mkdir(parents=True, exist_ok=True)
    proj_dir = tex_path.resolve().parent
    commands_run: List[str] = []

    def run_pass(cmd: List[str], work_cwd: Path) -> subprocess.CompletedProcess[str]:
        commands_run.append(" ".join(cmd))
        return subprocess.run(cmd, cwd=str(work_cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)

    p_last = run_pass([chosen, "-interaction=nonstopmode", f"-output-directory={resolved_out}", tex_path.name], proj_dir)
    has_bib = any(proj_dir.glob("*.bib"))
    aux_stem = tex_path.stem
    aux_file = resolved_out / f"{aux_stem}.aux"
    bcf_file = resolved_out / f"{aux_stem}.bcf"
    bibtex_summary: Optional[Dict[str, Any]] = None
    aux_text = aux_file.read_text(encoding="utf-8", errors="replace") if aux_file.is_file() else ""
    if has_bib and bcf_file.is_file() and tools.get("biber"):
        commands_run.append(f"biber --output-directory={resolved_out} {aux_stem}")
        bproc = subprocess.run(["biber", f"--output-directory={resolved_out}", aux_stem], cwd=str(proj_dir), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        b_issues = [ln.strip() for ln in (bproc.stdout or "").splitlines() if "ERROR" in ln or "WARN" in ln]
        bibtex_summary = {"tool": "biber", "returncode": bproc.returncode, "issues": b_issues}
        run_pass([chosen, "-interaction=nonstopmode", f"-output-directory={resolved_out}", tex_path.name], proj_dir)
        p_last = run_pass([chosen, "-interaction=nonstopmode", f"-output-directory={resolved_out}", tex_path.name], proj_dir)
    elif has_bib and tools.get("bibtex") and "\\bibdata{" in aux_text:
        # Run bibtex inside resolved_out with BIBINPUTS pointing to proj_dir so openout_any=p works safely
        import os
        env_bib = os.environ.copy()
        env_bib["BIBINPUTS"] = str(proj_dir) + os.pathsep + env_bib.get("BIBINPUTS", "")
        commands_run.append(f"bibtex {aux_stem} (cwd={resolved_out})")
        bib_proc = subprocess.run(["bibtex", aux_stem], cwd=str(resolved_out), env=env_bib, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        blg_file = resolved_out / f"{aux_stem}.blg"
        blg_text = blg_file.read_text(encoding="utf-8", errors="replace") if blg_file.is_file() else (bib_proc.stdout or "")
        blg_warnings = [ln.strip() for ln in blg_text.splitlines() if ln.strip().startswith(("Warning--", "I found no", "I didn't find")) or "error message" in ln.lower()]
        bibtex_summary = {"returncode": bib_proc.returncode, "issues": blg_warnings}
        run_pass([chosen, "-interaction=nonstopmode", f"-output-directory={resolved_out}", tex_path.name], proj_dir)
        p_last = run_pass([chosen, "-interaction=nonstopmode", f"-output-directory={resolved_out}", tex_path.name], proj_dir)
    elif aux_file.is_file() and re.search(r"Rerun to get (?:cross-references|outline) right|Label\(s\) may have changed", p_last.stdout or ""):
        p_last = run_pass([chosen, "-interaction=nonstopmode", f"-output-directory={resolved_out}", tex_path.name], proj_dir)

    pdf_out = resolved_out / f"{aux_stem}.pdf"
    log_file = resolved_out / f"{aux_stem}.log"
    log_summary = parse_tex_log(log_file.read_text(encoding="utf-8", errors="replace")) if log_file.is_file() else {}

    previews: List[str] = []
    if pdf_out.is_file() and tools.get("pdftoppm"):
        try:
            subprocess.run(["pdftoppm", "-png", "-r", "150", str(pdf_out), str(resolved_out / "preview_page")], check=True, capture_output=True, timeout=60)
            previews = [str(p) for p in sorted(resolved_out.glob("preview_page*.png"))]
        except Exception:
            pass

    bib_failed = bool(bibtex_summary and bibtex_summary.get("returncode", 0) != 0)
    has_log_errors = bool(log_summary.get("errors"))
    return {
        "status": "compiled" if (pdf_out.is_file() and p_last.returncode == 0 and not has_log_errors and not bib_failed) else "compile_errors",
        "engine_used": chosen,
        "commands_run": commands_run,
        "pdf_path": str(pdf_out) if pdf_out.is_file() else None,
        "preview_pngs": previews,
        "bibtex_summary": bibtex_summary,
        "log_summary": log_summary,
    }


def _extract_contract_keys(case_data: Dict[str, Any]) -> List[str]:
    oc = case_data.get("output_contract")
    if isinstance(oc, dict):
        for k in ("required", "required_fields", "fields"):
            if isinstance(oc.get(k), list):
                return [str(x) for x in oc[k]]
        if isinstance(oc.get("properties"), dict):
            return [str(x) for x in oc["properties"].keys()]
        return [str(x) for x in oc.keys() if str(x) not in {"type", "format", "description", "title"}]
    if isinstance(oc, list):
        return [str(x) for x in oc]
    return []


def verify_latex_result(result_path: Path, case_path: Optional[Path] = None, strict: bool = False) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []
    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "errors": [f"Missing result file: {result_path}"], "warnings": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": []}
    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "errors": ["Root JSON value must be an object."], "warnings": []}

    req_keys: List[str] = []
    if case_path and case_path.is_file():
        cdata = json.loads(case_path.read_text(encoding="utf-8"))
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: {res.get('case_id')!r}")
        req_keys = _extract_contract_keys(cdata)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")
    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations")):
        if not req_keys or any(k in req_keys for k in ("uncertainty", "uncertainties", "limitations")):
            errors.append("Missing honesty/uncertainty field.")
        else:
            warnings.append("Recommended adding an explicit 'uncertainty' field.")

    enforce_default_schema = strict or (not req_keys) or ("fixed_tex_path" in req_keys)
    tex_out = res.get("fixed_tex_path") or res.get("output_tex_path") or res.get("tex_path") or res.get("main_tex")
    if not tex_out:
        if res.get("status") == "success":
            if enforce_default_schema:
                errors.append("Missing 'fixed_tex_path' for status='success'.")
            else:
                warnings.append("No 'fixed_tex_path' key provided (ok under custom output_contract).")
    elif not Path(tex_out).is_file():
        errors.append(f"Delivered TeX file does not exist: {tex_out}")
    else:
        diag = analyze_tex_project(Path(tex_out))
        if diag.get("error_count", 0) > 0:
            errors.append(f"Delivered TeX {tex_out} still has {diag['error_count']} static errors: {diag['issues']}")
    bp = res.get("build_provenance")
    if isinstance(bp, dict) and bp.get("status") == "compiled":
        lsum = bp.get("log_summary") or {}
        if lsum.get("errors"):
            errors.append(f"Compile log still contains errors: {lsum['errors']}")
        for w in lsum.get("warnings", []):
            msg = str(w.get("message", ""))
            if "undefined" in msg.lower():
                warnings.append(f"Compile warning: {msg}")
    return {"valid": len(errors) == 0, "error_count": len(errors), "warning_count": len(warnings), "errors": errors, "warnings": warnings}


def main() -> None:
    parser = argparse.ArgumentParser(description="LaTeX static analyzer, multi-pass compiler, and delivery verifier.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_d = sub.add_parser("diagnose")
    p_d.add_argument("tex_file", type=Path)
    p_d.add_argument("--out", type=Path, required=True)

    p_c = sub.add_parser("compile")
    p_c.add_argument("tex_file", type=Path)
    p_c.add_argument("--out-dir", type=Path, required=True)
    p_c.add_argument("--engine", type=str, default="auto")

    p_v = sub.add_parser("verify")
    p_v.add_argument("--result", type=Path, required=True)
    p_v.add_argument("--case", type=Path, default=None)
    p_v.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")

    args = parser.parse_args()
    if args.cmd == "diagnose":
        res = analyze_tex_project(args.tex_file)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({"status": res.get("status"), "errors": res.get("error_count", 0), "warnings": res.get("warning_count", 0), "can_compile": res.get("toolchain", {}).get("can_compile")})
    elif args.cmd == "compile":
        res = compile_project(args.tex_file, args.out_dir, engine=args.engine)
        safe_print_json(res)
    else:
        rep = verify_latex_result(args.result, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
