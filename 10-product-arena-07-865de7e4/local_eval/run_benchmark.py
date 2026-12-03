#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & adversarial regression suite for Challenge 10."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
DOCTOR = SCRIPTS / "latex_doctor.py"
CASES = Path(__file__).resolve().parent / "cases"

sys.path.insert(0, str(SCRIPTS))
from latex_doctor import analyze_tex_project, compile_project, verify_latex_result  # noqa: E402


def _run_verify_cli(args: List[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(DOCTOR), "verify", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )


def run_eval() -> Dict[str, Any]:
    c1 = CASES / "latex_sim_01"
    inp = c1 / "input"
    inp.mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    broken_tex = r"""\documentclass{article}
\usepackage{cleveref}
\usepackage{hyperref}
\begin{document}
\section{Results}
\begin{align}
x &= y + 1
\end{align}
See Table~\ref{tab:res} and \cite{smith2024,missing2025}.
\begin{table}[h]
\begin{tabular}{ll}
\toprule
Method & Score & Note \\
\midrule
Skill & 95 & ok \\
\bottomrule
\end{tabular}
\caption{Results}\label{tab:res}
\end{table}
\bibliographystyle{plain}
\bibliography{refs}
\end{document}
"""
    broken_bib = """@article{smith2024,
  author = {Smith, A.},
  title = {TeX Benchmarks},
  year = {2024}
}
"""
    task_md = (
        "# Task Constraints\n"
        "- Must keep \\documentclass{article} and \\bibliographystyle{plain}.\n"
        "- Decoy example in prompt: \\cite{decoy_from_task_md} and R & D.\n"
    )
    (inp / "main.tex").write_text(broken_tex, encoding="utf-8")
    (inp / "refs.bib").write_text(broken_bib, encoding="utf-8")
    (inp / "task.md").write_text(task_md, encoding="utf-8")
    case_json = {
        "case_id": "latex-sim-01",
        "output_contract": {
            "required_fields": ["case_id", "status", "fixed_tex_path", "diff_summary", "build_provenance", "uncertainty", "change_log"]
        },
    }
    (inp / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    # Diagnose whole input dir so task.md / case.json exclusion + brief_constraints are exercised
    diag_broken = analyze_tex_project(inp)
    diag_broken_path = c1 / "work" / "baseline_diag.json"
    diag_broken_path.write_text(json.dumps(diag_broken, ensure_ascii=False, indent=2), encoding="utf-8")

    base_res = {
        "case_id": "latex-sim-01",
        "status": "success",
        "fixed_tex_path": str(inp / "main.tex"),
        "diff_summary": [],
        "build_provenance": {"compile_status": "assumed_ok"},
        "uncertainty": [],
        "change_log": ["Baseline simulation"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit_nonstrict = verify_latex_result(base_path, case_path=inp / "case.json", strict=False)
    base_audit_strict = verify_latex_result(base_path, case_path=inp / "case.json", strict=True)

    fixed_tex = r"""\documentclass{article}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{hyperref}
\usepackage{cleveref}
\begin{document}
\section{Results}
\begin{align}
x &= y + 1
\end{align}
See Table~\Cref{tab:res} and \cite{smith2024}.
\begin{table}[h]
\begin{tabular}{lll}
\toprule
Method & Score & Note \\
\midrule
Skill & 95 & ok \\
\bottomrule
\end{tabular}
\caption{Results}\label{tab:res}
\end{table}
\bibliographystyle{plain}
\bibliography{refs}
\end{document}
"""
    fixed_tex_path = c1 / "output" / "main.tex"
    fixed_tex_path.write_text(fixed_tex, encoding="utf-8")
    (c1 / "output" / "refs.bib").write_text(broken_bib, encoding="utf-8")

    diag_fixed = analyze_tex_project(fixed_tex_path)
    comp_res = compile_project(fixed_tex_path, c1 / "output" / "build")

    skill_res = {
        "case_id": "latex-sim-01",
        "status": "success" if comp_res["status"] == "compiled" else "partial",
        "fixed_tex_path": str(fixed_tex_path),
        "diff_summary": [
            {"line": 2, "fix": "Added \\usepackage{amsmath,booktabs} and moved hyperref before cleveref."},
            {"line": 10, "fix": "Removed dangling \\cite{missing2025} after verifying refs.bib."},
            {"line": 12, "fix": "Expanded tabular column spec from {ll} to {lll} to match 3-column rows."},
        ],
        "build_provenance": comp_res,
        "uncertainty": (
            [] if comp_res["status"] == "compiled"
            else [{"item": "PDF binary compilation", "reason": "Local host has no pdflatex/xelatex installed; static verification passed cleanly."}]
        ),
        "change_log": ["Diagnosed broken TeX project via latex_doctor.py", "Fixed all static errors & verified clean delivery."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = verify_latex_result(skill_path, case_path=inp / "case.json", strict=True, baseline_path=diag_broken_path)
    xelatex_res = compile_project(fixed_tex_path, c1 / "output" / "build_xe", engine="xelatex") if diag_fixed.get("toolchain", {}).get("tools", {}).get("xelatex") else None

    # Adversarial checks: template mutation, prompt fingerprint, tabular p{2.5cm}, file:line log triage, non-blocking verify
    with tempfile.TemporaryDirectory(prefix="ch10_adv_") as tmp:
        td = Path(tmp)
        # 1. No task.md -> skipping brief never degrades status + p{2.5cm} + \\% + verbatim
        p_dir = td / "clean_proj"
        p_dir.mkdir()
        (p_dir / "main.tex").write_text(
            "\\documentclass[twocolumn]{article}\n"
            "\\usepackage[margin=1in]{geometry}\n"
            "\\begin{document}\n"
            "Line break\\\\% comment with {\n"
            "\\begin{verbatim}\nraw & { unmatched\n\\end{verbatim}\n"
            "\\begin{tabular}{p{2.5cm}l}\nA & B \\\\\n\\end{tabular}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        # Disguised prompt boilerplate file that must be excluded via content fingerprint
        (p_dir / "notes.tex").write_text(
            "Runtime contract\n/app/output/result.json\n/input/case.json\noutput_contract\n\\cite{decoy_boilerplate}\n",
            encoding="utf-8",
        )
        adv_diag = analyze_tex_project(p_dir)
        adv_clean_ok = (
            adv_diag["status"] == "ok"
            and adv_diag["error_count"] == 0
            and adv_diag["brief_constraints"] == []
            and "notes.tex" in adv_diag["excluded_files"]
            and any(i["item"] == "documentclass" and "twocolumn" in i["value"] for i in adv_diag["template_required_items"])
            and any(i["item"] == "usepackage:geometry" for i in adv_diag["template_required_items"])
        )

        # 2. Template mutation detection (stripping twocolumn + geometry)
        mut_dir = td / "mut_proj"
        mut_dir.mkdir()
        mut_tex = mut_dir / "mutated.tex"
        mut_tex.write_text("\\documentclass{article}\n\\begin{document}\nHi\n\\end{document}\n", encoding="utf-8")
        mut_res = td / "mut_res.json"
        mut_res.write_text(json.dumps({"case_id": "adv-1", "status": "success", "fixed_tex_path": str(mut_tex), "uncertainty": []}), encoding="utf-8")
        mut_case = td / "mut_case.json"
        mut_case.write_text(json.dumps({"case_id": "adv-1", "output_contract": {"required": ["case_id", "status", "fixed_tex_path"]}}), encoding="utf-8")
        mut_nonstrict = _run_verify_cli(["--result", str(mut_res), "--case", str(mut_case), "--baseline", str(p_dir / "main.tex")])
        mut_strict = _run_verify_cli(["--result", str(mut_res), "--case", str(mut_case), "--baseline", str(p_dir / "main.tex"), "--strict"])
        mut_nonstrict_out = json.loads(mut_nonstrict.stdout)
        template_guard_ok = (
            mut_nonstrict.returncode == 0
            and mut_nonstrict_out["warning_count"] >= 2
            and any("TEMPLATE_CLASS_MUTATED" in w for w in mut_nonstrict_out["warnings"])
            and any("TEMPLATE_PACKAGE_STRIPPED" in w for w in mut_nonstrict_out["warnings"])
            and mut_strict.returncode == 1
        )

        # 3. Non-blocking verify exit codes (1 ONLY on missing/invalid JSON, case_id mismatch, missing contract fields)
        rc_missing = _run_verify_cli(["--result", str(td / "no_such.json")]).returncode
        bad_json = td / "bad.json"
        bad_json.write_text("{bad", encoding="utf-8")
        rc_invalid = _run_verify_cli(["--result", str(bad_json)]).returncode
        mismatch_json = td / "mismatch.json"
        mismatch_json.write_text(json.dumps({"case_id": "wrong", "status": "success", "fixed_tex_path": str(mut_tex)}), encoding="utf-8")
        rc_mismatch = _run_verify_cli(["--result", str(mismatch_json), "--case", str(mut_case)]).returncode
        miss_field = td / "miss_field.json"
        miss_field.write_text(json.dumps({"case_id": "adv-1", "status": "success"}), encoding="utf-8")
        rc_miss_field = _run_verify_cli(["--result", str(miss_field), "--case", str(mut_case)]).returncode
        heur_only = td / "heur_only.json"
        heur_only.write_text(json.dumps({"case_id": "adv-1", "status": "bogus_status", "fixed_tex_path": str(td / "missing.tex")}), encoding="utf-8")
        p_heur = _run_verify_cli(["--result", str(heur_only), "--case", str(mut_case)])
        verify_contract_ok = (
            rc_missing == 1 and rc_invalid == 1 and rc_mismatch == 1 and rc_miss_field == 1
            and p_heur.returncode == 0
            and json.loads(p_heur.stdout)["warning_count"] >= 2
        )

        # 4. file:line log triage on real TeX compile error
        err_dir = td / "err_proj"
        err_dir.mkdir()
        err_tex = err_dir / "main.tex"
        err_tex.write_text("\\documentclass{article}\n\\begin{document}\nLine3\n\\nonexistentmacroXYZ\n\\end{document}\n", encoding="utf-8")
        err_comp = compile_project(err_tex, td / "err_build")
        log_errs = err_comp.get("log_summary", {}).get("errors", [])
        log_triage_ok = (
            err_comp["status"] == "compile_errors"
            and any(e.get("file") == "main.tex" and e.get("line") == 4 for e in log_errs)
        )

    broken_codes = [i["code"] for i in diag_broken["issues"]]
    isolation_ok = (
        "task.md" in diag_broken.get("excluded_files", [])
        and "case.json" in diag_broken.get("excluded_files", [])
        and not any("decoy_from_task_md" in i.get("detail", "") for i in diag_broken["issues"])
        and "UNESCAPED_AMPERSAND" not in broken_codes
        and len(diag_broken.get("brief_constraints", [])) >= 1
        and all("file" in b and "line" in b and "verbatim" in b for b in diag_broken["brief_constraints"])
        and len(diag_broken.get("template_required_items", [])) >= 3
    )

    # Check v4.0 reference bundle & SKILL.md compliance
    skill_dir = ROOT / "skill"
    refs_dir = skill_dir / "references"
    required_refs = [
        "TEMPLATE_LOCK_AND_PREAMBLE_GUIDE.md",
        "COMPILE_TRIAGE_MATRIX.md",
        "CJK_AND_BIB_RECOVERY.md",
        "FAILURE_MODES_12.md",
        "WORKED_EXAMPLE_FULL.md",
        "LATEX_ERROR_PLAYBOOK.md",
        "USAGE.md",
        "EXAMPLES.md",
        "FALLBACK_PLAYBOOK.md",
    ]
    skill_txt = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    worked_txt = (refs_dir / "WORKED_EXAMPLE_FULL.md").read_text(encoding="utf-8") if (refs_dir / "WORKED_EXAMPLE_FULL.md").is_file() else ""
    usage_txt = (refs_dir / "USAGE.md").read_text(encoding="utf-8") if (refs_dir / "USAGE.md").is_file() else ""
    skill_lines = len(skill_txt.splitlines())
    import re as _re
    has_placeholder = bool(_re.search(r"<[A-Z0-9_]{3,}>", skill_txt + "\n" + usage_txt))
    v4_bundle_ok = (
        "version: 4.0.0" in skill_txt
        and 105 <= skill_lines <= 120
        and "/skills/weekly-skill/scripts/latex_doctor.py" in skill_txt
        and "${SKILL_DIR}" not in skill_txt
        and (not has_placeholder)
        and all((refs_dir / r).is_file() for r in required_refs)
        and "【合成教学示例 / SYNTHETIC EXAMPLE】" in worked_txt
    )

    passed = (
        diag_broken["error_count"] >= 5
        and diag_broken["warning_count"] >= 1
        and "MISSING_PACKAGE_AMSMATH" in broken_codes
        and isolation_ok
        and v4_bundle_ok
        and base_audit_nonstrict["valid"]
        and base_audit_nonstrict["warning_count"] >= 1
        and (not base_audit_strict["valid"])
        and diag_fixed["error_count"] == 0
        and diag_fixed["warning_count"] == 0
        and comp_res["status"] == "compiled"
        and bool(comp_res.get("preview_pngs"))
        and not comp_res.get("log_summary", {}).get("errors")
        and not comp_res.get("log_summary", {}).get("warnings")
        and (xelatex_res is None or xelatex_res.get("status") == "compiled")
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and adv_clean_ok
        and template_guard_ok
        and verify_contract_ok
        and log_triage_ok
    )
    summary = {
        "broken_diag": {
            "errors": diag_broken["error_count"],
            "warnings": diag_broken["warning_count"],
            "codes": broken_codes,
            "excluded_files": diag_broken.get("excluded_files", []),
            "brief_constraints_count": len(diag_broken.get("brief_constraints", [])),
            "template_required_items_count": len(diag_broken.get("template_required_items", [])),
        },
        "fixed_diag": {"errors": diag_fixed["error_count"], "warnings": diag_fixed["warning_count"]},
        "compile_probe": comp_res["status"],
        "compile_engine": comp_res.get("engine_used"),
        "preview_pngs_count": len(comp_res.get("preview_pngs", [])),
        "compile_warnings_count": len(comp_res.get("log_summary", {}).get("warnings", [])),
        "xelatex_probe": xelatex_res.get("status") if xelatex_res else "unavailable",
        "baseline_audit_nonstrict": {"valid": base_audit_nonstrict["valid"], "warnings": base_audit_nonstrict["warning_count"]},
        "baseline_audit_strict": {"valid": base_audit_strict["valid"], "errors": base_audit_strict["error_count"]},
        "with_skill_audit": skill_audit,
        "adversarial_checks": {
            "isolation_ok": isolation_ok,
            "v4_bundle_ok": v4_bundle_ok,
            "adv_clean_ok": adv_clean_ok,
            "template_guard_ok": template_guard_ok,
            "verify_contract_ok": verify_contract_ok,
            "log_triage_ok": log_triage_ok,
        },
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
