#!/usr/bin/env python3
"""LaTeX Project Static Analyzer, Template Guard, Multi-Pass Compiler,
file:line Log Triager, and Non-Blocking Delivery Verifier for Challenge 10.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


ENV_BEGIN_RE = re.compile(r"\\begin\{([A-Za-z0-9_*]+)\}")
ENV_END_RE = re.compile(r"\\end\{([A-Za-z0-9_*]+)\}")
DOC_CLASS_RE = re.compile(r"\\documentclass(?:\[([^\]]*)\])?\{([^}]+)\}")
USEPACKAGE_RE = re.compile(r"\\usepackage(?:\[([^\]]*)\])?\{([^}]+)\}")
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:eq|page|auto|c|C)?ref\{([^}]+)\}")
CITE_RE = re.compile(r"\\cite[a-zA-Z*]*(?:\[[^\]]*\])*\{([^}]+)\}")
BIBITEM_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")
AMSMATH_ENV_RE = re.compile(
    r"\\begin\{(?:align\*?|aligned|alignat\*?|gather\*?|multline\*?|cases|split|pmatrix|bmatrix|vmatrix|Bmatrix)\}"
)
UNESCAPED_AMP_RE = re.compile(r"(?<!\\)(?:\\\\)*&")
FILE_LINE_ERR_RE = re.compile(r"^((?:[A-Za-z]:)?[^:\r\n]+?\.(?:tex|sty|cls|bib|bbl|aux)):(\d+):\s*(.+)$")
TEX_LINE_REF_RE = re.compile(r"^l\.(\d+)\s*(.*)$")
INPUT_LINE_RE = re.compile(r"on input line (\d+)")
OVERFULL_LINE_RE = re.compile(r"at lines? (\d+(?:--\d+)?)")

VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
EXCLUDED_FILENAMES = {"task.md", "case.json"}
EXCLUDED_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules"}
VERBATIM_ENVS = {"verbatim", "verbatim*", "lstlisting", "minted", "comment"}
STANDARD_CLASSES = {
    "article", "report", "book", "letter", "proc", "minimal",
    "ctexart", "ctexrep", "ctexbook",
}
LAYOUT_CMDS_RE = re.compile(
    r"\\(?:geometry|linespread|pagestyle|thispagestyle|bibliographystyle|setmainfont|setCJKmainfont|hypersetup)\{([^}]*)\}"
)
SPACING_SWITCH_RE = re.compile(r"\\(onehalfspacing|doublespacing|singlespacing)\b")
SETLENGTH_LAYOUT_RE = re.compile(r"\\setlength\{\\(textwidth|textheight|oddsidemargin|evensidemargin|topmargin|headheight|footskip|columnsep)\}\{([^}]*)\}")
CONSTRAINT_LINE_RE = re.compile(
    r"(?:\\documentclass|\\usepackage|\\bibliographystyle|\\geometry|\\setmainfont|\\setCJKmainfont|"
    r"\b(?:IEEEtran|acmart|elsarticle|revtex\S*|ctex\S*|xeCJK|natbib|biblatex|amsmath|booktabs|hyperref|cleveref|"
    r"pdflatex|xelatex|lualatex|bibtex|biber|latexmk|twocolumn|onecolumn|a4paper|letterpaper)\b|"
    r"\b\d+\s*(?:pages?|pt|mm|cm|in)\b|\d+\s*页|"
    r"\b(?:must|shall|required|never|do not|prohibited|margin|font|citation|bibliography)\b|"
    r"必须|不得|严禁|禁止|不能|不超过|不少于|模板|边距|字体|行距|页数|双栏|单栏)",
    re.IGNORECASE,
)
META_BLOAT_RE = re.compile(
    r"(?:with[\s_-]+skill\s+vs\.?\s+baseline|baseline\s+vs\.?\s+with[\s_-]+skill|"
    r"gain\s+summary|benchmark\s+score\s+gain|our\s+skill\s+outperforms|技能增益|基线对比增益)",
    re.IGNORECASE,
)
PROMPT_BOILERPLATE_MARKERS = (
    "output_contract",
    "/app/output/result.json",
    "/input/case.json",
    "Runtime contract",
    "official DeepSeek Harness",
    "execution-contract",
    "## Harbor技术提交约定",
    "## 评分维度",
    "## 交付要求",
)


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


def _is_prompt_boilerplate(text: str) -> bool:
    """Detect task/contract prompt files by content fingerprint."""
    if "\\documentclass" in text or "\\begin{document}" in text:
        return False
    stripped = text.strip()
    if stripped.startswith("{") and '"case_id"' in stripped and '"output_contract"' in stripped:
        return True
    hits = sum(1 for m in PROMPT_BOILERPLATE_MARKERS if m in text)
    return hits >= 2


def _is_excluded_source_file(path: Path, text: Optional[str] = None) -> bool:
    """Exclude task.md, case.json, and prompt-boilerplate files from TeX/material scanning."""
    if path.name.lower() in EXCLUDED_FILENAMES:
        return True
    if any(part in EXCLUDED_DIRS for part in path.parts):
        return True
    if text is None:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return False
    return _is_prompt_boilerplate(text)


def extract_brief_constraints(task_path: Optional[Path]) -> List[Dict[str, Any]]:
    """Extract hard constraints from task.md with file:line + verbatim; never fails if missing."""
    if not task_path or not task_path.is_file():
        return []
    try:
        lines = task_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []
    constraints: List[Dict[str, Any]] = []
    for lno, raw in enumerate(lines, 1):
        clean = raw.strip()
        if not clean or clean.startswith("<!--") or not CONSTRAINT_LINE_RE.search(clean):
            continue
        cat = "template" if re.search(r"documentclass|usepackage|IEEEtran|acmart|elsarticle|revtex|ctex|模板", clean, re.I) else (
            "compiler" if re.search(r"pdflatex|xelatex|lualatex|bibtex|biber", clean, re.I) else (
                "layout" if re.search(r"page|页|margin|边距|twocolumn|onecolumn|font|字体|pt|行距", clean, re.I) else "constraint"
            )
        )
        constraints.append({"file": task_path.name, "line": lno, "verbatim": clean, "category": cat})
    return constraints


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
    """Strip unescaped % comments while preserving \\% and treating \\\\% as newline + comment."""
    out: List[str] = []
    i = 0
    bs_run = 0
    while i < len(line):
        ch = line[i]
        if ch == "%" and bs_run % 2 == 0:
            break
        bs_run = bs_run + 1 if ch == "\\" else 0
        out.append(ch)
        i += 1
    return "".join(out)


def _strip_verbatim_inlines(line: str) -> str:
    """Mask \\verb|...| and \\url{...} so literal & or braces inside are not misflagged."""
    cleaned = re.sub(r"\\verb\*?([^A-Za-z0-9\s]).*?\1", " ", line)
    cleaned = re.sub(r"\\url\{[^}]*\}", " ", cleaned)
    return cleaned


def _extract_brace_group(text: str, pos: int) -> Tuple[Optional[str], int]:
    """Read a balanced {...} group starting at pos (skipping leading whitespace)."""
    n = len(text)
    while pos < n and text[pos].isspace():
        pos += 1
    if pos >= n or text[pos] != "{":
        return None, pos
    depth = 0
    start = pos + 1
    i = pos
    while i < n:
        if text[i] == "\\" and i + 1 < n:
            i += 2
            continue
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i], i + 1
        i += 1
    return None, pos


def _extract_tabular_spec(code: str, begin_pos: int) -> Optional[str]:
    """Extract column spec from \\begin{tabular}[pos]{spec} or \\begin{tabularx}{w}{spec}."""
    m = ENV_BEGIN_RE.match(code, begin_pos)
    if not m:
        return None
    ename = m.group(1)
    pos = m.end()
    n = len(code)
    if ename == "tabularx":
        _, pos = _extract_brace_group(code, pos)
    while pos < n and code[pos].isspace():
        pos += 1
    if pos < n and code[pos] == "[":
        end_br = code.find("]", pos)
        if end_br != -1:
            pos = end_br + 1
    spec, _ = _extract_brace_group(code, pos)
    return spec


def _count_tabular_spec_cols(spec: str) -> int:
    """Count tabular columns accurately, ignoring p{2.5cm} units and >{...}/@{...} modifiers."""
    cols = 0
    i = 0
    n = len(spec)
    while i < n:
        ch = spec[i]
        if ch in "@!><":
            _, nxt = _extract_brace_group(spec, i + 1)
            i = nxt if nxt > i + 1 else i + 1
            continue
        if ch == "*" :
            mult_s, pos = _extract_brace_group(spec, i + 1)
            sub_s, pos2 = _extract_brace_group(spec, pos)
            if mult_s and mult_s.strip().isdigit() and sub_s is not None:
                cols += int(mult_s.strip()) * _count_tabular_spec_cols(sub_s)
                i = pos2
                continue
        if ch in "pmb":
            cols += 1
            _, nxt = _extract_brace_group(spec, i + 1)
            i = nxt if nxt > i + 1 else i + 1
            continue
        if ch in "SD":
            cols += 1
            j = i + 1
            while j < n and spec[j].isspace():
                j += 1
            if j < n and spec[j] == "[":
                eb = spec.find("]", j)
                j = eb + 1 if eb != -1 else j + 1
            while j < n and spec[j] == "{":
                _, j = _extract_brace_group(spec, j)
            i = j
            continue
        if ch in "lcrX":
            cols += 1
        i += 1
    return cols


def _resolve_main_tex(tex_or_dir: Path) -> Optional[Path]:
    if tex_or_dir.is_file():
        if _is_excluded_source_file(tex_or_dir):
            return None
        return tex_or_dir
    if tex_or_dir.is_dir():
        texs = []
        for p in sorted(tex_or_dir.rglob("*.tex")):
            if p.is_file() and not _is_excluded_source_file(p):
                texs.append(p)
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


def _extract_template_required_items(
    tex_files: List[Path],
    project_dir: Path,
    brief_constraints: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """Build item / value / locator table for documentclass, required packages, and layout constraints."""
    items: List[Dict[str, str]] = []
    seen = set()

    def add_item(item: str, value: str, locator: str) -> None:
        key = (item, value)
        if key not in seen:
            seen.add(key)
            items.append({"item": item, "value": value, "locator": locator})

    for tf in tex_files:
        rel = str(tf.relative_to(project_dir)).replace("\\", "/")
        for lno, raw in enumerate(tf.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            code = _strip_tex_comment(raw).strip()
            if not code:
                continue
            dm = DOC_CLASS_RE.search(code)
            if dm:
                add_item("documentclass", dm.group(0), f"{rel}:{lno}")
            for pm in USEPACKAGE_RE.finditer(code):
                for pk in pm.group(2).split(","):
                    p_name = pk.strip()
                    if p_name:
                        add_item(f"usepackage:{p_name}", pm.group(0), f"{rel}:{lno}")
            for lm in LAYOUT_CMDS_RE.finditer(code):
                cmd = lm.group(0).split("{", 1)[0].lstrip("\\")
                add_item(f"layout:{cmd}", lm.group(0), f"{rel}:{lno}")
            for sm in SPACING_SWITCH_RE.finditer(code):
                add_item(f"layout:{sm.group(1)}", sm.group(0), f"{rel}:{lno}")
            for slm in SETLENGTH_LAYOUT_RE.finditer(code):
                add_item(f"layout:{slm.group(1)}", slm.group(0), f"{rel}:{lno}")

    for bc in brief_constraints:
        if bc.get("category") in ("template", "layout", "compiler"):
            add_item(f"brief:{bc['category']}", bc["verbatim"], f"{bc['file']}:{bc['line']}")
    return items


def compare_template_items(
    baseline_items: List[Dict[str, str]],
    current_items: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    """Verify fixing compile errors did not strip or mutate required template items."""
    drifts: List[Dict[str, str]] = []
    cur_by_item: Dict[str, List[Dict[str, str]]] = {}
    for ci in current_items:
        cur_by_item.setdefault(ci["item"], []).append(ci)

    for bi in baseline_items:
        item = bi["item"]
        if item.startswith("brief:"):
            continue
        if item == "documentclass":
            cur_dc = cur_by_item.get("documentclass", [])
            if not cur_dc:
                drifts.append({"code": "TEMPLATE_CLASS_MUTATED", "item": item, "expected": bi["value"], "actual": "<missing>", "locator": bi["locator"]})
                continue
            bm, cm = DOC_CLASS_RE.search(bi["value"]), DOC_CLASS_RE.search(cur_dc[0]["value"])
            b_cls = bm.group(2).strip() if bm else bi["value"]
            c_cls = cm.group(2).strip() if cm else cur_dc[0]["value"]
            b_opts = {o.strip() for o in (bm.group(1) or "").split(",") if o.strip()} if bm else set()
            c_opts = {o.strip() for o in (cm.group(1) or "").split(",") if o.strip()} if cm else set()
            if b_cls != c_cls or not b_opts.issubset(c_opts):
                drifts.append({"code": "TEMPLATE_CLASS_MUTATED", "item": item, "expected": bi["value"], "actual": cur_dc[0]["value"], "locator": cur_dc[0]["locator"]})
        elif item.startswith("usepackage:") and item not in cur_by_item:
            drifts.append({"code": "TEMPLATE_PACKAGE_STRIPPED", "item": item, "expected": bi["value"], "actual": "<stripped>", "locator": bi["locator"]})
        elif item.startswith("layout:"):
            cur_vals = [c["value"] for c in cur_by_item.get(item, [])]
            if bi["value"] not in cur_vals:
                drifts.append({"code": "TEMPLATE_LAYOUT_MUTATED", "item": item, "expected": bi["value"], "actual": cur_vals[0] if cur_vals else "<stripped>", "locator": bi["locator"]})
    return drifts


def _read_case_contract(case_path: Optional[Path]) -> Dict[str, Any]:
    """Read ONLY case_id and output_contract from case.json."""
    if not case_path or not case_path.is_file():
        return {}
    cdata = json.loads(case_path.read_text(encoding="utf-8"))
    return {
        "case_id": cdata.get("case_id"),
        "output_contract": cdata.get("output_contract"),
    }


def analyze_tex_project(
    tex_path: Path,
    task_path: Optional[Path] = None,
    case_path: Optional[Path] = None,
) -> Dict[str, Any]:
    resolved = _resolve_main_tex(tex_path)
    if resolved is None or not resolved.is_file():
        return {"status": "missing_file", "error": f"Main .tex file not found: {tex_path}"}

    base_dir = tex_path if tex_path.is_dir() else resolved.parent
    tex_path = resolved
    project_dir = tex_path.parent

    # Detect excluded files (task.md, case.json, boilerplate) for explicit provenance
    excluded_files: List[str] = []
    for cand in sorted(base_dir.rglob("*")):
        if not cand.is_file() or any(part in EXCLUDED_DIRS for part in cand.parts):
            continue
        if cand.name.lower() in EXCLUDED_FILENAMES:
            excluded_files.append(str(cand.relative_to(base_dir)).replace("\\", "/"))
        elif cand.suffix.lower() in {".md", ".txt", ".json", ".tex", ".bib"}:
            if _is_excluded_source_file(cand):
                excluded_files.append(str(cand.relative_to(base_dir)).replace("\\", "/"))

    eff_task = task_path if (task_path and task_path.is_file()) else (
        base_dir / "task.md" if (base_dir / "task.md").is_file() else (project_dir / "task.md" if (project_dir / "task.md").is_file() else None)
    )
    eff_case = case_path if (case_path and case_path.is_file()) else (
        base_dir / "case.json" if (base_dir / "case.json").is_file() else (project_dir / "case.json" if (project_dir / "case.json").is_file() else None)
    )

    brief_constraints = extract_brief_constraints(eff_task)
    contract_info: Dict[str, Any] = {}
    if eff_case and eff_case.is_file():
        try:
            contract_info = _read_case_contract(eff_case)
        except Exception:
            contract_info = {}

    tex_files = [tex_path]
    for p in sorted(project_dir.rglob("*.tex")):
        if p.is_file() and p.resolve() != tex_path.resolve() and not _is_excluded_source_file(p):
            p_txt = p.read_text(encoding="utf-8", errors="replace")
            if "\\documentclass" not in p_txt:
                tex_files.append(p)
    bib_files = sorted(
        p for p in project_dir.rglob("*.bib")
        if p.is_file() and not _is_excluded_source_file(p)
    )

    template_required_items = _extract_template_required_items(tex_files, project_dir, brief_constraints)
    doc_class_name = "article"
    for ti in template_required_items:
        if ti["item"] == "documentclass":
            dm = DOC_CLASS_RE.search(ti["value"])
            if dm:
                doc_class_name = dm.group(2).strip()
            break

    issues: List[Dict[str, Any]] = []
    labels: Dict[str, List[str]] = {}
    refs: List[Tuple[str, str, int]] = []
    cites: List[Tuple[str, str, int]] = []
    packages: List[Tuple[str, str, int]] = []
    uses_booktabs_cmd = False
    uses_amsmath_env = False
    uses_graphicx_cmd = False
    uses_fontspec_cmd = False
    uses_cjk_chars = False
    has_bib_cmd = False

    bib_keys = set()
    for bf in bib_files:
        for m in BIBITEM_RE.finditer(bf.read_text(encoding="utf-8", errors="replace")):
            bib_keys.add(m.group(1).strip())

    for tf in tex_files:
        rel = str(tf.relative_to(project_dir)).replace("\\", "/")
        tf_text = tf.read_text(encoding="utf-8", errors="replace")
        has_table = "tabular" in tf_text or "\\begin{table" in tf_text
        resizebox_flagged = False
        lines = tf_text.splitlines()
        brace_balance = 0
        env_stack: List[Tuple[str, str, int]] = []
        tabular_cols_stack: List[int] = []
        verbatim_depth = 0

        for lno, raw in enumerate(lines, 1):
            if verbatim_depth > 0:
                for em in ENV_END_RE.finditer(raw):
                    if em.group(1) in VERBATIM_ENVS:
                        verbatim_depth = max(0, verbatim_depth - 1)
                        if env_stack and env_stack[-1][0] == em.group(1):
                            env_stack.pop()
                continue

            code = _strip_tex_comment(raw)
            if not code.strip():
                continue
            if re.search(r"[\u4e00-\u9fff]", code):
                uses_cjk_chars = True
            if re.search(r"\\(?:toprule|midrule|bottomrule)\b", code):
                uses_booktabs_cmd = True
            if AMSMATH_ENV_RE.search(code):
                uses_amsmath_env = True
            if re.search(r"\\includegraphics(?:\[[^\]]*\])?\{", code):
                uses_graphicx_cmd = True
            if re.search(r"\\(?:setmainfont|setsansfont|setmonofont|setCJKmainfont)\b", code):
                uses_fontspec_cmd = True
            if re.search(r"\\(?:bibliography|addbibresource|printbibliography)\b|\\begin\{thebibliography\}", code):
                has_bib_cmd = True
            if not resizebox_flagged and "\\resizebox" in code and ("tabular" in code or has_table):
                issues.append({"severity": "warning", "code": "RESIZEBOX_OVERUSE_WARNING", "file": rel, "line": lno, "detail": "Avoid wrapping wide tables in \\resizebox; prefer tabularx / p{width} / \\tabcolsep."})
                resizebox_flagged = True
            if META_BLOAT_RE.search(code):
                issues.append({"severity": "warning", "code": "META_GAIN_BLOAT", "file": rel, "line": lno, "detail": "TeX source contains meta gain/benchmark comparison commentary; keep deliverables clean."})

            for m in ENV_BEGIN_RE.finditer(code):
                ename = m.group(1)
                env_stack.append((ename, rel, lno))
                if ename in VERBATIM_ENVS:
                    verbatim_depth += 1
                    break
                if ename in ("tabular", "tabularx", "longtable"):
                    spec = _extract_tabular_spec(code, m.start())
                    if spec is not None:
                        tabular_cols_stack.append(_count_tabular_spec_cols(spec))
            if verbatim_depth > 0:
                continue

            scan_code = _strip_verbatim_inlines(code)
            stripped_esc = re.sub(r"(?<!\\)\\[{}]", "", scan_code)
            brace_balance += stripped_esc.count("{") - stripped_esc.count("}")
            if brace_balance < 0:
                issues.append({"severity": "error", "code": "UNMATCHED_CLOSING_BRACE", "file": rel, "line": lno, "detail": "Extra '}' found."})
                brace_balance = 0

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
            if cur_tab_cols and "&" in scan_code and "\\begin" not in scan_code and "\\multicolumn" not in scan_code:
                amps = len(UNESCAPED_AMP_RE.findall(scan_code))
                if amps + 1 > cur_tab_cols:
                    issues.append({
                        "severity": "error",
                        "code": "TABULAR_COL_OVERFLOW",
                        "file": rel,
                        "line": lno,
                        "detail": f"Row has {amps + 1} columns (& count={amps}), but spec declares {cur_tab_cols}.",
                    })

            in_align_env = any(
                e[0].rstrip("*") in ("tabular", "tabularx", "longtable", "align", "aligned", "alignat", "eqnarray", "cases", "split", "matrix", "pmatrix", "bmatrix", "vmatrix", "array")
                for e in env_stack
            )
            if cur_tab_cols is None and not in_align_env and "$" not in scan_code and "\\(" not in scan_code and not re.search(r"\\(?:includegraphics|url|href|label|ref|cite|input|include)\b", scan_code):
                if UNESCAPED_AMP_RE.search(scan_code):
                    issues.append({"severity": "error", "code": "UNESCAPED_AMPERSAND", "file": rel, "line": lno, "detail": "Unescaped '&' outside tabular/align environment."})

            for pm in USEPACKAGE_RE.finditer(code):
                for pk in pm.group(2).split(","):
                    if pk.strip():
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
    is_std_cls = doc_class_name in STANDARD_CLASSES
    if uses_booktabs_cmd and "booktabs" not in pkg_names:
        issues.append({"severity": "error" if is_std_cls else "warning", "code": "MISSING_PACKAGE_BOOKTABS", "file": tex_path.name, "line": 1, "detail": "Uses \\toprule/\\midrule/\\bottomrule without \\usepackage{booktabs}."})
    if uses_amsmath_env and not any(p in pkg_names for p in ("amsmath", "mathtools")):
        issues.append({"severity": "error" if (is_std_cls and doc_class_name != "beamer") else "warning", "code": "MISSING_PACKAGE_AMSMATH", "file": tex_path.name, "line": 1, "detail": "Uses align/cases/matrix environment without \\usepackage{amsmath} or mathtools."})
    if uses_graphicx_cmd and not any(p in pkg_names for p in ("graphicx", "graphics", "epsfig")):
        issues.append({"severity": "warning", "code": "MISSING_PACKAGE_GRAPHICX", "file": tex_path.name, "line": 1, "detail": "Uses \\includegraphics without explicit \\usepackage{graphicx}."})
    if "hyperref" in pkg_names and "cleveref" in pkg_names and pkg_names.index("hyperref") > pkg_names.index("cleveref"):
        issues.append({"severity": "warning", "code": "PACKAGE_ORDER_HYPERREF_CLEVEREF", "file": tex_path.name, "line": 1, "detail": "cleveref should normally be loaded AFTER hyperref."})
    if uses_cjk_chars and not any(p in pkg_names for p in ("ctex", "xeCJK")) and not doc_class_name.startswith("ctex"):
        issues.append({"severity": "warning", "code": "CJK_PACKAGE_RECOMMENDED", "file": tex_path.name, "line": 1, "detail": "Document contains CJK characters; consider \\usepackage{ctex} or xeCJK with xelatex."})

    for lbl, locs in labels.items():
        if len(locs) > 1:
            parts = locs[1].rsplit(":", 1)
            issues.append({"severity": "error", "code": "DUPLICATE_LABEL", "file": parts[0], "line": int(parts[1]), "detail": f"Duplicate \\label{{{lbl}}} at {locs}"})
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
        "status": "ok", "main_tex": str(tex_path), "documentclass": doc_class_name,
        "tex_files_count": len(tex_files), "bib_files_count": len(bib_files),
        "excluded_files": excluded_files, "contract_info": contract_info,
        "brief_constraints": brief_constraints, "template_required_items": template_required_items,
        "packages": pkg_names, "uses_cjk": uses_cjk_chars,
        "needs_xelatex": bool(uses_cjk_chars or uses_fontspec_cmd or any(p in pkg_names for p in ("ctex", "xeCJK", "fontspec")) or doc_class_name.startswith("ctex")),
        "issues": issues,
        "error_count": sum(1 for i in issues if i["severity"] == "error"),
        "warning_count": sum(1 for i in issues if i["severity"] == "warning"),
        "toolchain": probe_tex_toolchain(),
    }


def _update_log_file_stack(line: str, stack: List[str]) -> None:
    """Track TeX log (...) open-file stack to attribute errors to source filenames."""
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "(":
            rest = line[i + 1:].lstrip()
            m = re.match(r"([^\s()\r\n]+\.(?:tex|sty|cls|cfg|def|fd|aux|bbl))", rest)
            if m:
                stack.append(m.group(1))
            else:
                stack.append("")
        elif line[i] == ")" and stack:
            stack.pop()
        i += 1


def _current_log_file(stack: List[str], default_file: str) -> str:
    for item in reversed(stack):
        if item:
            return Path(item).name
    return default_file


def parse_tex_log(log_text: str, main_tex_name: str = "main.tex") -> Dict[str, Any]:
    """Parse TeX .log with file:line triage from both -file-line-error and !/l.<N> blocks."""
    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    overfulls: List[Dict[str, Any]] = []
    lines = log_text.splitlines()
    file_stack: List[str] = []
    seen_errors = set()

    idx = 0
    while idx < len(lines):
        ln = lines[idx]
        _update_log_file_stack(ln, file_stack)
        cur_file = _current_log_file(file_stack, main_tex_name)

        flm = FILE_LINE_ERR_RE.match(ln.strip())
        if flm:
            f_name = Path(flm.group(1)).name
            tex_lno = int(flm.group(2))
            msg = flm.group(3).strip()
            ctx = ""
            for look in range(idx + 1, min(idx + 5, len(lines))):
                lm = TEX_LINE_REF_RE.match(lines[look].strip())
                if lm:
                    ctx = lm.group(2).strip()
                    break
            key = (f_name, tex_lno, msg)
            if key not in seen_errors:
                seen_errors.add(key)
                errors.append({"file": f_name, "line": tex_lno, "log_line": idx + 1, "message": msg, "context": ctx})
            idx += 1
            continue

        if ln.startswith("!"):
            msg = ln.strip()
            tex_lno: Optional[int] = None
            ctx = ""
            for look in range(idx + 1, min(idx + 8, len(lines))):
                lm = TEX_LINE_REF_RE.match(lines[look].strip())
                if lm:
                    tex_lno = int(lm.group(1))
                    ctx = lm.group(2).strip()
                    break
            key = (cur_file, tex_lno, msg)
            if key not in seen_errors:
                seen_errors.add(key)
                errors.append({"file": cur_file, "line": tex_lno, "log_line": idx + 1, "message": msg, "context": ctx})
        elif "LaTeX Warning:" in ln or "Undefined" in ln or ("Package " in ln and "Warning:" in ln):
            lm = INPUT_LINE_RE.search(ln)
            warnings.append({"file": cur_file, "line": int(lm.group(1)) if lm else None, "log_line": idx + 1, "message": ln.strip()})
        elif "Overfull \\hbox" in ln or "Overfull \\vbox" in ln:
            lm = OVERFULL_LINE_RE.search(ln)
            overfulls.append({"file": cur_file, "lines": lm.group(1) if lm else None, "log_line": idx + 1, "message": ln.strip()})
        idx += 1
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
        chosen = "xelatex" if (diag.get("needs_xelatex") and tools.get("xelatex")) else ("pdflatex" if tools.get("pdflatex") else "xelatex")
    if not tools.get(chosen):
        chosen = next(k for k in ("pdflatex", "xelatex", "lualatex") if tools.get(k))

    resolved_out = out_dir.resolve()
    resolved_out.mkdir(parents=True, exist_ok=True)
    proj_dir = tex_path.resolve().parent
    commands_run: List[str] = []

    def run_pass(cmd: List[str], work_cwd: Path) -> subprocess.CompletedProcess[str]:
        commands_run.append(" ".join(cmd))
        return subprocess.run(cmd, cwd=str(work_cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)

    base_cmd = [chosen, "-interaction=nonstopmode", "-file-line-error", f"-output-directory={resolved_out}", tex_path.name]
    p_last = run_pass(base_cmd, proj_dir)

    has_bib = any(p for p in proj_dir.glob("*.bib") if not _is_excluded_source_file(p))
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
        run_pass(base_cmd, proj_dir)
        p_last = run_pass(base_cmd, proj_dir)
    elif has_bib and tools.get("bibtex") and "\\bibdata{" in aux_text:
        env_bib = os.environ.copy()
        env_bib["BIBINPUTS"] = str(proj_dir) + os.pathsep + env_bib.get("BIBINPUTS", "")
        commands_run.append(f"bibtex {aux_stem} (cwd={resolved_out})")
        bib_proc = subprocess.run(["bibtex", aux_stem], cwd=str(resolved_out), env=env_bib, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        blg_file = resolved_out / f"{aux_stem}.blg"
        blg_text = blg_file.read_text(encoding="utf-8", errors="replace") if blg_file.is_file() else (bib_proc.stdout or "")
        blg_warnings = [ln.strip() for ln in blg_text.splitlines() if ln.strip().startswith(("Warning--", "I found no", "I didn't find")) or "error message" in ln.lower()]
        bibtex_summary = {"tool": "bibtex", "returncode": bib_proc.returncode, "issues": blg_warnings}
        run_pass(base_cmd, proj_dir)
        p_last = run_pass(base_cmd, proj_dir)
    elif aux_file.is_file() and re.search(r"Rerun to get (?:cross-references|outline) right|Label\(s\) may have changed", p_last.stdout or ""):
        p_last = run_pass(base_cmd, proj_dir)

    pdf_out = resolved_out / f"{aux_stem}.pdf"
    log_file = resolved_out / f"{aux_stem}.log"
    log_summary = parse_tex_log(log_file.read_text(encoding="utf-8", errors="replace"), main_tex_name=tex_path.name) if log_file.is_file() else {}

    previews: List[str] = []
    if pdf_out.is_file() and tools.get("pdftoppm"):
        for old_png in resolved_out.glob("preview_page*.png"):
            old_png.unlink(missing_ok=True)
        try:
            subprocess.run(["pdftoppm", "-png", "-r", "150", str(pdf_out), str(resolved_out / "preview_page")], check=True, capture_output=True, timeout=60)
            previews = [str(p) for p in sorted(resolved_out.glob("preview_page*.png"))]
        except Exception:
            pass

    bib_failed = bool(bibtex_summary and bibtex_summary.get("returncode", 0) != 0)
    has_log_errors = bool(log_summary.get("errors"))
    return {
        "status": "compiled" if (pdf_out.is_file() and p_last.returncode == 0 and not has_log_errors and not bib_failed) else "compile_errors",
        "engine_used": chosen, "commands_run": commands_run,
        "pdf_path": str(pdf_out) if pdf_out.is_file() else None,
        "preview_pngs": previews, "bibtex_summary": bibtex_summary, "log_summary": log_summary,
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


def _load_baseline_template_items(baseline_path: Optional[Path]) -> List[Dict[str, str]]:
    if not baseline_path or not baseline_path.is_file():
        return []
    if baseline_path.suffix.lower() == ".json":
        try:
            data = json.loads(baseline_path.read_text(encoding="utf-8"))
            items = data.get("template_required_items")
            return items if isinstance(items, list) else []
        except Exception:
            return []
    diag = analyze_tex_project(baseline_path)
    return diag.get("template_required_items", [])


def verify_latex_result(
    result_path: Path,
    case_path: Optional[Path] = None,
    strict: bool = False,
    baseline_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Verify result.json. Exits non-valid on contract/JSON failures AND hard TeX defects
    (missing delivered TeX, unresolved TeX static/compile errors, or stripped template items);
    other heuristic checks emit warnings unless --strict.
    """
    errors: List[str] = []
    warnings: List[str] = []
    diagnostics: List[Dict[str, Any]] = []

    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Missing result file: {result_path}"], "warnings": [], "diagnostics": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": [], "diagnostics": []}
    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["Root JSON value must be an object."], "warnings": [], "diagnostics": []}

    req_keys: List[str] = []
    if case_path and case_path.is_file():
        try:
            cdata = json.loads(case_path.read_text(encoding="utf-8"))
        except Exception as exc:
            return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid case.json: {exc}"], "warnings": [], "diagnostics": []}
        if not isinstance(cdata, dict):
            return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["case.json root must be an object."], "warnings": [], "diagnostics": []}
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: {res.get('case_id')!r} != {cdata['case_id']!r}")
        req_keys = _extract_contract_keys(cdata)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    def record_heuristic(code: str, msg: str) -> None:
        diagnostics.append({"code": code, "message": msg})
        if strict:
            errors.append(msg)
        else:
            warnings.append(msg)

    def record_tex_defect(code: str, msg: str) -> None:
        diagnostics.append({"code": code, "message": msg})
        errors.append(msg)

    if res.get("status") not in VALID_STATUSES:
        record_heuristic("INVALID_STATUS", f"Invalid or non-standard status: {res.get('status')!r}")

    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations")):
        record_heuristic("MISSING_UNCERTAINTY", "Recommended adding an explicit 'uncertainty' field.")

    if META_BLOAT_RE.search(json.dumps(res, ensure_ascii=False)):
        record_heuristic("META_GAIN_BLOAT", "result.json contains meta gain/comparison commentary.")

    tex_out = res.get("fixed_tex_path") or res.get("output_tex_path") or res.get("tex_path") or res.get("main_tex")
    baseline_items = _load_baseline_template_items(baseline_path)
    if not baseline_items and isinstance(res.get("template_required_items"), list):
        baseline_items = res["template_required_items"]

    if not tex_out:
        if res.get("status") == "success":
            record_heuristic("MISSING_TEX_PATH", "No 'fixed_tex_path' key provided for status='success'.")
    elif not Path(tex_out).is_file():
        record_tex_defect("TEX_FILE_NOT_FOUND", f"Delivered TeX file does not exist: {tex_out}")
    else:
        diag = analyze_tex_project(Path(tex_out))
        if diag.get("error_count", 0) > 0:
            record_tex_defect("TEX_STATIC_ERRORS", f"Delivered TeX {tex_out} still has {diag['error_count']} static errors: {diag['issues']}")
        if baseline_items:
            drifts = compare_template_items(baseline_items, diag.get("template_required_items", []))
            for d in drifts:
                record_tex_defect(d["code"], f"Template mutation [{d['code']}] {d['item']} at {d['locator']}: expected {d['expected']!r}, got {d['actual']!r}")

    bp = res.get("build_provenance")
    if isinstance(bp, dict) and bp.get("status") == "compiled":
        lsum = bp.get("log_summary") or {}
        if lsum.get("errors"):
            record_tex_defect("COMPILE_LOG_ERRORS", f"Compile log still contains errors: {lsum['errors']}")
        for w in lsum.get("warnings", []):
            msg = str(w.get("message", ""))
            if "undefined" in msg.lower():
                record_heuristic("COMPILE_UNDEFINED_WARNING", f"Compile warning: {msg}")

    return {
        "valid": len(errors) == 0,
        "strict": strict,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "diagnostics": diagnostics,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="LaTeX static analyzer, template guard, multi-pass compiler, and non-blocking verifier.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_d = sub.add_parser("diagnose")
    p_d.add_argument("tex_file", type=Path)
    p_d.add_argument("--out", type=Path, required=True)
    p_d.add_argument("--task", type=Path, default=None, help="Optional task.md path for brief_constraints extraction.")
    p_d.add_argument("--case", type=Path, default=None, help="Optional case.json path for case_id/output_contract lookup.")

    p_c = sub.add_parser("compile")
    p_c.add_argument("tex_file", type=Path)
    p_c.add_argument("--out-dir", type=Path, required=True)
    p_c.add_argument("--engine", type=str, default="auto")

    p_v = sub.add_parser("verify")
    p_v.add_argument("--result", type=Path, required=True)
    p_v.add_argument("--case", type=Path, default=None)
    p_v.add_argument("--baseline", type=Path, default=None, help="Optional original .tex or tex_diag.json to verify template_required_items preservation.")
    p_v.add_argument("--strict", action="store_true", help="Promote heuristic/template/static diagnostics to exit-1 errors.")

    args = parser.parse_args()
    if args.cmd == "diagnose":
        res = analyze_tex_project(args.tex_file, task_path=args.task, case_path=args.case)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({
            "status": res.get("status"),
            "errors": res.get("error_count", 0),
            "warnings": res.get("warning_count", 0),
            "template_required_items": len(res.get("template_required_items", [])),
            "brief_constraints": len(res.get("brief_constraints", [])),
            "can_compile": res.get("toolchain", {}).get("can_compile"),
        })
    elif args.cmd == "compile":
        res = compile_project(args.tex_file, args.out_dir, engine=args.engine)
        safe_print_json(res)
    else:
        rep = verify_latex_result(args.result, case_path=args.case, strict=args.strict, baseline_path=args.baseline)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
