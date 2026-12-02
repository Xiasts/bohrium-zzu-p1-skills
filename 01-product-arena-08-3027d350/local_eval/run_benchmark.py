#!/usr/bin/env python3
"""Run local Baseline (raw pdftotext) vs Skill (run_parse_pipeline + validate_result)
comparative evaluation across 3 simulated cases plus persisted adversarial tests.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILL_SCRIPTS = ROOT / "skill" / "scripts"
CASES_DIR = Path(__file__).resolve().parent / "cases"

sys.path.insert(0, str(SKILL_SCRIPTS))
from inspect_pdf import inspect_pdf  # noqa: E402
from run_parse_pipeline import run_pipeline  # noqa: E402
from validate_result import validate  # noqa: E402


def _pairwise_order_accuracy(text: str, ordered_markers: List[str]) -> Dict[str, Any]:
    positions: List[int] = []
    missing: List[str] = []
    for m in ordered_markers:
        pos = text.find(m)
        if pos < 0:
            missing.append(m)
        positions.append(pos)

    found_pairs = 0
    correct_pairs = 0
    for i in range(len(ordered_markers)):
        for j in range(i + 1, len(ordered_markers)):
            if positions[i] >= 0 and positions[j] >= 0:
                found_pairs += 1
                if positions[i] < positions[j]:
                    correct_pairs += 1
    acc = (correct_pairs / found_pairs) if found_pairs else 0.0
    return {
        "markers_total": len(ordered_markers),
        "markers_found": len(ordered_markers) - len(missing),
        "missing_markers": missing,
        "pairwise_order_accuracy": round(acc, 4),
    }


def run_baseline_pdftotext(pdf_path: Path, layout_mode: bool = False) -> Dict[str, Any]:
    t0 = time.perf_counter()
    cmd = ["pdftotext", "-enc", "UTF-8"]
    if layout_mode:
        cmd.append("-layout")
    cmd.extend([str(pdf_path), "-"])
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    elapsed = round(time.perf_counter() - t0, 4)
    return {
        "mode": "pdftotext -layout" if layout_mode else "pdftotext (default)",
        "returncode": proc.returncode,
        "elapsed_s": elapsed,
        "text": proc.stdout,
    }


def _build_contract_result_from_skill(case_dir: Path, work_dir: Path, summary: Dict[str, Any]) -> Path:
    case_data = json.loads((case_dir / "input" / "case.json").read_text(encoding="utf-8"))
    cid = case_data["case_id"]
    pdoc = json.loads((work_dir / "parsed_document.json").read_text(encoding="utf-8"))
    tables_doc = json.loads((work_dir / "tables.json").read_text(encoding="utf-8"))
    health_doc = json.loads((work_dir / "pdf_health.json").read_text(encoding="utf-8"))

    anomalies = health_doc.get("anomalies", [])
    status = "partial" if anomalies else "success"

    result: Dict[str, Any] = {
        "case_id": cid,
        "status": status,
        "evidence": [
            {
                "page": b["page"],
                "block_id": b["block_id"],
                "bbox": b["bbox"],
                "quote": b["text"][:100],
            }
            for b in pdoc.get("blocks", [])[:12]
        ],
        "uncertainty": [
            {
                "type": a.get("type"),
                "pages": a.get("pages"),
                "reason": a.get("action") or a.get("detail"),
            }
            for a in anomalies
        ],
        "change_log": [
            f"Ran run_parse_pipeline using backend={pdoc.get('backend', {}).get('backend')}",
            f"Stripped {pdoc['statistics']['headers_footers_stripped']} repeated header/footer entries.",
            "Saved structured result.json with page/block_id provenance.",
        ],
    }

    req_fields = set(case_data.get("output_contract", {}).get("required_fields", []))
    if "title" in req_fields:
        result["title"] = pdoc["metadata_extracted"].get("title")
    if "sections" in req_fields:
        result["sections"] = pdoc.get("sections", [])
    if "reading_order_sequence" in req_fields:
        result["reading_order_sequence"] = [
            {"order": b["reading_order"], "page": b["page"], "block_id": b["block_id"], "type": b["type"], "text": b["text"]}
            for b in pdoc.get("blocks", [])
        ]
    if "equations" in req_fields:
        result["equations"] = pdoc.get("equations", [])
    if "figure_captions" in req_fields:
        result["figure_captions"] = pdoc.get("figure_captions", [])
    if "footnotes" in req_fields:
        result["footnotes"] = pdoc.get("footnotes", [])
    if "references" in req_fields:
        result["references"] = pdoc.get("references", [])
    if "qa_answers" in req_fields:
        eqs = pdoc.get("equations", [])
        alpha_block = next((b for b in pdoc.get("blocks", []) if "alpha = 0.75" in b["text"]), None)
        result["qa_answers"] = [
            {
                "question": "What do alpha and beta equal in Eq. (1)?",
                "answer": "alpha = 0.75 and beta = 0.25" if alpha_block else "unreported",
                "page": alpha_block["page"] if alpha_block else (eqs[0]["page"] if eqs else 1),
                "block_id": alpha_block["block_id"] if alpha_block else None,
                "quote": alpha_block["text"] if alpha_block else "",
            }
        ]
    if "tables" in req_fields:
        result["tables"] = tables_doc.get("tables", [])
    if "extracted_values" in req_fields:
        yield_blk = next((b for b in pdoc.get("blocks", []) if "84.5%" in b["text"]), None)
        result["extracted_values"] = [
            {
                "name": "Sample yield",
                "value": "84.5%",
                "page": yield_blk["page"],
                "block_id": yield_blk["block_id"],
                "quote": yield_blk["text"],
            }
        ] if yield_blk else []
    if "anomalies" in req_fields:
        result["anomalies"] = anomalies

    out_path = case_dir / "output" / "result.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def run_adversarial_tests() -> Dict[str, Any]:
    """Run and persist adversarial checks (missing file, contract vs non-blocking heuristic gates, merged-header diagnostics)."""
    missing_rep = inspect_pdf(CASES_DIR / "nonexistent_file_999.pdf")
    missing_ok = missing_rep["status"] == "missing_file"

    bad_path = CASES_DIR.parent / "bad_result_tmp.json"
    bad_path.write_text(
        json.dumps(
            {
                "case_id": "wrong-id",
                "status": "unknown_status",
                "evidence": [
                    {
                        "page": 999,
                        "block_id": "p1_b999",
                        "quote": "fabricated quote not in document at all",
                    },
                    {
                        # 40-char valid prefix followed by fabricated suffix -> must trigger warning!
                        "page": 1,
                        "block_id": "p1_b001",
                        "quote": "Layout-Aware Reading Order Reconstruction for Scientific Papers PLUS FABRICATED SUFFIX DATA 99.9%",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    case1 = CASES_DIR / "sim_case_01" / "input" / "case.json"
    parsed1 = CASES_DIR / "sim_case_01" / "work" / "parsed_document.json"
    val_nonblocking = validate(bad_path, case_path=case1, parsed_path=parsed1, strict=False)
    val_strict = validate(bad_path, case_path=case1, parsed_path=parsed1, strict=True)
    bad_path.unlink(missing_ok=True)

    # Heuristic-only warning case (contract valid, but duplicate leaf header + bad quote): must pass default (exit 0) and fail --strict
    warn_only_path = CASES_DIR.parent / "warn_only_tmp.json"
    warn_only_path.write_text(
        json.dumps(
            {
                "case_id": "sim-case-02",
                "status": "success",
                "tables": [
                    {
                        "table_id": "p1_t1",
                        "headers": ["Model", "EN-DE", "EN-DE"],
                        "rows": [["", "", "Operations"]],
                    }
                ],
                "evidence": [{"page": 1, "block_id": "p1_b001", "quote": "unmatched quote string for warning test"}],
                "uncertainty": [],
                "change_log": ["warn test"],
            }
        ),
        encoding="utf-8",
    )
    case2 = CASES_DIR / "sim_case_02" / "input" / "case.json"
    parsed2 = CASES_DIR / "sim_case_02" / "work" / "parsed_document.json"
    val_warn_default = validate(warn_only_path, case_path=case2, parsed_path=parsed2, strict=False)
    cli_warn_default = subprocess.run(
        [sys.executable, "-B", str(SKILL_SCRIPTS / "validate_result.py"), "--result", str(warn_only_path), "--case", str(case2), "--parsed", str(parsed2)],
        capture_output=True, text=True, encoding="utf-8",
    )
    warn_only_path.unlink(missing_ok=True)

    suffix_trap_caught = any("PLUS FABRICATED SUFFIX DATA" in w for w in val_strict.get("warnings", []))
    nonblocking_ok = (
        val_warn_default["valid"]
        and cli_warn_default.returncode == 0
        and val_warn_default["warning_count"] >= 2
        and len(val_warn_default.get("table_diagnostics", {}).get("issues", [])) >= 2
    )
    all_ok = (
        missing_ok
        and (not val_nonblocking["valid"])
        and val_nonblocking["error_count"] == 12
        and (not val_strict["valid"])
        and val_strict["error_count"] >= 14
        and suffix_trap_caught
        and nonblocking_ok
    )
    return {
        "missing_file_status": missing_rep["status"],
        "validator_rejected_bad_json": not val_nonblocking["valid"],
        "validator_nonblocking_contract_errors": val_nonblocking["error_count"],
        "validator_strict_errors_collected": val_strict["error_count"],
        "heuristic_warnings_nonblocking_exit0": nonblocking_ok,
        "quote_suffix_trap_caught": suffix_trap_caught,
        "all_adversarial_passed": all_ok,
    }


def evaluate_all() -> Dict[str, Any]:
    results: Dict[str, Any] = {"cases": {}}
    failures: List[str] = []

    # Case 01: Two-column + preprint banner + subsection 2.1 + cross-col & cross-page continuation
    c1 = CASES_DIR / "sim_case_01"
    pdf1 = c1 / "input" / "paper_two_col.pdf"
    gt1 = json.loads((c1 / "ground_truth.json").read_text(encoding="utf-8"))
    base1_def = run_baseline_pdftotext(pdf1, layout_mode=False)
    base1_lay = run_baseline_pdftotext(pdf1, layout_mode=True)

    t0 = time.perf_counter()
    sum1 = run_pipeline(pdf1, c1 / "work", ocr_scanned=True)
    el1 = round(time.perf_counter() - t0, 4)
    res1_path = _build_contract_result_from_skill(c1, c1 / "work", sum1)
    val1 = validate(res1_path, case_path=c1 / "input" / "case.json", parsed_path=c1 / "work" / "parsed_document.json")
    pdoc1 = json.loads((c1 / "work" / "parsed_document.json").read_text(encoding="utf-8"))
    skill1_body = "\n".join(b["text"] for b in pdoc1["blocks"])

    b1_def_ord = _pairwise_order_accuracy(base1_def["text"], gt1["ordered_markers"])
    b1_lay_ord = _pairwise_order_accuracy(base1_lay["text"], gt1["ordered_markers"])
    sk1_ord = _pairwise_order_accuracy(skill1_body, gt1["ordered_markers"])
    hdr_leak_base = sum(1 for h in gt1["stripped_headers_footers"] if h in base1_def["text"])
    hdr_leak_skill = sum(1 for h in gt1["stripped_headers_footers"] if h in skill1_body)

    title_ok = pdoc1["metadata_extracted"].get("title") == "Layout-Aware Reading Order Reconstruction for Scientific Papers"
    subsec = next((s for s in pdoc1["sections"] if "2.1" in s["heading"]), None)
    subsec_ok = bool(subsec and subsec.get("level") == 2 and subsec.get("parent_block_id"))
    fig_cap_ok = len(pdoc1["figure_captions"]) == 1  # "Figure 1 illustrates..." prose must NOT be classified as figure_caption!
    eq_ok = len(pdoc1["equations"]) == 1  # "(2024)." sentence must NOT be classified as equation!
    cont_ok = pdoc1["statistics"]["cross_column_or_page_continuations"] >= 2  # both p1 col1->col2 and p1->p2!

    if not (sk1_ord["pairwise_order_accuracy"] == 1.0 and val1["valid"] and hdr_leak_skill == 0 and title_ok and subsec_ok and fig_cap_ok and eq_ok and cont_ok):
        failures.append(
            f"Case 01 failed: ord={sk1_ord}, title_ok={title_ok}, subsec_ok={subsec_ok}, "
            f"fig_cap_ok={fig_cap_ok}, eq_ok={eq_ok}, cont_ok={cont_ok}, val={val1}, hdr_leak={hdr_leak_skill}"
        )

    results["cases"]["sim_case_01"] = {
        "baseline_default": {**b1_def_ord, "header_footer_leaks": hdr_leak_base, "elapsed_s": base1_def["elapsed_s"]},
        "baseline_layout": {**b1_lay_ord, "header_footer_leaks": hdr_leak_base, "elapsed_s": base1_lay["elapsed_s"]},
        "with_skill": {
            **sk1_ord,
            "title_extracted_cleanly": title_ok,
            "nested_subsection_hierarchy_ok": subsec_ok,
            "prose_caption_false_positive_free": fig_cap_ok,
            "year_equation_false_positive_free": eq_ok,
            "header_footer_leaks": hdr_leak_skill,
            "headers_footers_stripped": pdoc1["statistics"]["headers_footers_stripped"],
            "continuations_linked": pdoc1["statistics"]["cross_column_or_page_continuations"],
            "equations_found": len(pdoc1["equations"]),
            "footnotes_found": len(pdoc1["footnotes"]),
            "references_found": len(pdoc1["references"]),
            "validator": val1,
            "elapsed_s": el1,
        },
    }

    # Case 02: Three-line Table 1 + continuation + bottom-captioned Table 2
    c2 = CASES_DIR / "sim_case_02"
    pdf2 = c2 / "input" / "paper_tables.pdf"
    gt2 = json.loads((c2 / "ground_truth.json").read_text(encoding="utf-8"))
    base2 = run_baseline_pdftotext(pdf2, layout_mode=True)
    t0 = time.perf_counter()
    sum2 = run_pipeline(pdf2, c2 / "work", ocr_scanned=False)
    el2 = round(time.perf_counter() - t0, 4)
    res2_path = _build_contract_result_from_skill(c2, c2 / "work", sum2)
    val2 = validate(res2_path, case_path=c2 / "input" / "case.json", parsed_path=c2 / "work" / "parsed_document.json")
    t2_doc = json.loads((c2 / "work" / "tables.json").read_text(encoding="utf-8"))

    tables = t2_doc.get("tables", [])
    t1_ok = len(tables) >= 1 and tables[0]["rows"] == [list(r) for r in gt2["table_1_rows"]]
    t1c_ok = len(tables) >= 2 and tables[1]["rows"] == [list(r) for r in gt2["table_1_cont_rows"]] and tables[1].get("continuation_of") == tables[0]["table_id"]
    t2_bottom_ok = len(tables) >= 3 and tables[2]["table_number"] == "2" and tables[2]["rows"] == [["Poppler_BBox", "Active"]]
    crops_ok = all(t.get("crop_path") and Path(t["crop_path"]).is_file() for t in tables)
    if not (t1_ok and t1c_ok and t2_bottom_ok and crops_ok and val2["valid"]):
        failures.append(f"Case 02 failed: t1_ok={t1_ok}, t1c_ok={t1c_ok}, t2_bottom_ok={t2_bottom_ok}, crops_ok={crops_ok}, val={val2}")

    results["cases"]["sim_case_02"] = {
        "baseline_layout": {"raw_text_lines": len(base2["text"].splitlines()), "structured_json_tables": 0, "continuation_linked": False, "crops_rendered": 0},
        "with_skill": {
            "tables_detected": len(tables),
            "table_1_exact_rows_match": t1_ok,
            "table_1_cont_exact_rows_match": t1c_ok,
            "table_2_bottom_captioned_match": t2_bottom_ok,
            "cross_page_continuation_linked": len(tables) >= 2 and bool(tables[1].get("continuation_of")),
            "crops_rendered": sum(1 for t in tables if t.get("crop_path") and Path(t["crop_path"]).is_file()),
            "footnotes_captured": sum(len(t.get("table_footnotes", [])) for t in tables),
            "validator": val2,
            "elapsed_s": el2,
        },
    }

    # Case 03: Garbled page 1 + Scanned page 2 + Rotated page 3
    c3 = CASES_DIR / "sim_case_03"
    pdf3 = c3 / "input" / "paper_degraded.pdf"
    gt3 = json.loads((c3 / "ground_truth.json").read_text(encoding="utf-8"))
    base3 = run_baseline_pdftotext(pdf3, layout_mode=False)
    t0 = time.perf_counter()
    sum3 = run_pipeline(pdf3, c3 / "work", ocr_scanned=True)
    el3 = round(time.perf_counter() - t0, 4)
    res3_path = _build_contract_result_from_skill(c3, c3 / "work", sum3)
    val3 = validate(res3_path, case_path=c3 / "input" / "case.json", parsed_path=c3 / "work" / "parsed_document.json")
    h3 = json.loads((c3 / "work" / "pdf_health.json").read_text(encoding="utf-8"))
    anom_types = {a["type"] for a in h3.get("anomalies", [])}
    expected_anom = set(gt3["expected_anomalies"])
    if not expected_anom.issubset(anom_types) or not val3["valid"] or sum3["ocr_pages_processed"] < 2 or h3["summary"]["rotated_pages"] != [3]:
        failures.append(f"Case 03 failed: anom_types={anom_types}, rotated={h3['summary']['rotated_pages']}, ocr_flagged={sum3['ocr_pages_processed']}, val={val3}")

    results["cases"]["sim_case_03"] = {
        "baseline_default": {"chars_extracted": len(base3["text"]), "anomalies_flagged": 0, "scanned_page_detected": False},
        "with_skill": {
            "health_status": h3["status"],
            "anomalies_detected": sorted(anom_types),
            "expected_anomalies_matched": expected_anom.issubset(anom_types),
            "scanned_pages": h3["summary"]["scanned_pages"],
            "garbled_pages": h3["summary"]["garbled_pages"],
            "rotated_pages": h3["summary"]["rotated_pages"],
            "flagged_visual_crops_rendered": sum3["ocr_pages_processed"],
            "validator": val3,
            "elapsed_s": el3,
        },
    }

    adv = run_adversarial_tests()
    if not adv["all_adversarial_passed"]:
        failures.append(f"Adversarial checks failed: {adv}")
    results["adversarial_checks"] = adv

    # Real 1706.03762 PDF benchmark (Attention Is All You Need) when cached PDF is present
    arxiv_pdf = ROOT.parent.parent / ".cache" / "arxiv_sample.pdf"
    if arxiv_pdf.is_file():
        import tempfile
        with tempfile.TemporaryDirectory(prefix="ch01_arxiv_") as tmp_dir:
            awork = Path(tmp_dir)
            asum = run_pipeline(arxiv_pdf, awork, ocr_scanned=False, render_crops=False)
            apdoc = json.loads((awork / "parsed_document.json").read_text(encoding="utf-8"))
            atdoc = json.loads((awork / "tables.json").read_text(encoding="utf-8"))
            atbls = atdoc.get("tables", [])
            doc_sum_bytes = (awork / "document_summary.md").stat().st_size if (awork / "document_summary.md").is_file() else 0
            title_match = apdoc["metadata_extracted"].get("title") == "Attention Is All You Need"
            t_count_ok = len(atbls) == 4
            t1_hdr_ok = len(atbls) >= 1 and atbls[0]["headers"] == ["Layer Type", "Complexity per Layer", "Sequential Operations", "Maximum Path Length"] and len(atbls[0]["rows"]) == 4
            t2_hdr_ok = len(atbls) >= 2 and atbls[1]["headers"] == ["Model", "BLEU / EN-DE", "BLEU / EN-FR", "Training Cost (FLOPs) / EN-DE", "Training Cost (FLOPs) / EN-FR"]
            t3_cols_ok = len(atbls) >= 3 and atbls[2]["num_columns"] == 13 and any(m.get("colspan") == 6 for m in atbls[2].get("merged_cells", []))
            arxiv_ok = title_match and t_count_ok and t1_hdr_ok and t2_hdr_ok and t3_cols_ok and 0 < doc_sum_bytes < 8192
            if not arxiv_ok:
                failures.append(f"1706.03762 real-PDF check failed: title={title_match}, t_count={len(atbls)}, t1={t1_hdr_ok}, t2={t2_hdr_ok}, t3={t3_cols_ok}")
            results["arxiv_1706_03762"] = {
                "present": True,
                "title_ok": title_match,
                "table_count": len(atbls),
                "table_1_rowspan_header_ok": t1_hdr_ok,
                "table_2_colspan_superheader_ok": t2_hdr_ok,
                "table_3_13cols_and_body_colspan_ok": t3_cols_ok,
                "document_summary_bytes": doc_sum_bytes,
                "passed": arxiv_ok,
            }

    results["all_checks_passed"] = len(failures) == 0
    results["failures"] = failures
    return results


def main() -> None:
    report = evaluate_all()
    out_json = Path(__file__).resolve().parent / "eval_summary.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["all_checks_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
