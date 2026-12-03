#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & regression test suite for Challenge 07 (Reference & Citation Management)."""

from __future__ import annotations

import json
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
CASES = Path(__file__).resolve().parent / "cases"

sys.path.insert(0, str(SCRIPTS))
from bib_manager import (  # noqa: E402
    _read_manuscript_text,
    audit_result,
    deduplicate_entries,
    load_bibliography,
    parse_bibtex,
    parse_enw,
    parse_ris,
    sync_manuscript_and_bib,
)
from docx_citation_patcher import inspect_docx, patch_docx  # noqa: E402


def _make_styled_docx(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body>'
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t>1. Introduction</w:t></w:r></w:p>'
        '<w:p><w:pPr><w:pStyle w:val="Normal"/></w:pPr><w:r><w:rPr><w:sz w:val="22"/></w:rPr><w:t xml:space="preserve">Early OCR failed [3]. Modern parsers improved accuracy.</w:t></w:r></w:p>'
        '<w:p><w:pPr><w:pStyle w:val="Normal"/></w:pPr><w:r><w:t xml:space="preserve">Untouched methodology paragraph stays verbatim.</w:t></w:r></w:p>'
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>References</w:t></w:r></w:p>'
        '<w:p><w:pPr><w:pStyle w:val="Normal"/></w:pPr><w:r><w:t>[1] Old entry placeholder.</w:t></w:r></w:p>'
        '<w:sectPr/>'
        '</w:body></w:document>'
    )
    ct_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
    rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("word/document.xml", doc_xml)


def run_eval() -> Dict[str, Any]:
    failures: List[str] = []

    c1 = CASES / "bib_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    bib_text = """@article{smith2024_pub,
  author = {Smith, Alice and Zhang, Wei},
  title = {Layout-Aware Parsing of Scientific PDFs},
  journal = {Journal of Document AI},
  year = {2024},
  volume = {12},
  number = {3},
  pages = {101-115},
  doi = {10.1000/jdoc.2024.001}
}

@misc{smith2024_preprint,
  author = {Smith, Alice and Zhang, Wei},
  title = {Layout Aware Parsing of Scientific PDFs},
  journal = {arXiv preprint},
  year = {2024},
  doi = {10.1000/jdoc.2024.001}
}

@inproceedings{smith2024_other,
  author = {Smith, Alice},
  title = {Benchmarking Table OCR Under Low Resolution},
  booktitle = {ICDAR Proceedings},
  year = {2024},
  pages = {45-52}
}

@article{lee2025,
  author = {Lee, Bob},
  title = {Cross-Page Table Linking with Graph Models},
  journal = {TPAMI},
  year = {2025},
  volume = {47},
  pages = {1-14}
}
"""
    bib_file = c1 / "input" / "refs.bib"
    bib_file.write_text(bib_text, encoding="utf-8")

    manuscript = "Early OCR pipelines failed on low-resolution scans \\cite{smith2024_other}. Modern layout parsers \\cite{smith2024_preprint,lee2025} fix column interleaving, while \\cite{smith2024_pub} provides full validation."
    ms_file = c1 / "input" / "manuscript.tex"
    ms_file.write_text(manuscript, encoding="utf-8")

    case_json = {
        "case_id": "bib-sim-01",
        "output_contract": {
            "required_fields": ["case_id", "status", "synced_manuscript", "references", "merge_decisions", "non_merge_conflicts", "claim_source_links", "uncertainty", "change_log"]
        },
    }
    case_path = c1 / "input" / "case.json"
    case_path.write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    # 1. Baseline simulation (non-blocking audit returns valid=True with warnings; strict=True flags >=2 errors)
    base_res = {
        "case_id": "bib-sim-01",
        "status": "success",
        "synced_manuscript": "Early OCR failed [3]. Modern parsers [1, 2] fix it, see [9].",
        "references": [
            {"number": 1, "formatted": "[1] Smith..."},
            {"number": 2, "formatted": "[2] Smith preprint..."},
            {"number": 3, "formatted": "[3] Lee..."},
        ],
        "merge_decisions": [],
        "non_merge_conflicts": [],
        "claim_source_links": [],
        "uncertainty": [],
        "change_log": ["Baseline simulation"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_lenient = audit_result(base_path, case_path=case_path, strict=False)
    base_strict = audit_result(base_path, case_path=case_path, strict=True)
    if not base_lenient["valid"] or base_strict["valid"] or base_strict["error_count"] < 2:
        failures.append(f"Baseline lenient/strict audit check failed: lenient={base_lenient}, strict={base_strict}")

    # 2. Skill execution on benchmark case
    entries = load_bibliography(bib_file)
    synced = sync_manuscript_and_bib(manuscript, entries, style="gbt7714")
    skill_res = {
        "case_id": "bib-sim-01",
        "status": "success",
        "synced_manuscript": synced["synced_manuscript"],
        "references": synced["references"],
        "merge_decisions": synced["dedup"]["merge_decisions"],
        "non_merge_conflicts": synced["dedup"]["non_merge_conflicts"],
        "claim_source_links": [
            {"citation": "[1]", "claim": "Early OCR pipelines failed on low-resolution scans", "matched_key": "smith2024_other", "status": "matched"},
            {"citation": "[2]", "claim": "Modern layout parsers fix column interleaving", "matched_key": "smith2024_pub", "status": "matched"},
            {"citation": "[3]", "claim": "Cross-page table linking", "matched_key": "lee2025", "status": "matched"},
        ],
        "uncertainty": [{"item": "DOI for smith2024_other and lee2025", "reason": "Not present in input BibTeX"}],
        "change_log": ["Parsed 4 BibTeX records via bib_manager.py.", "Merged duplicate smith2024_preprint -> smith2024_pub by DOI; kept smith2024_other separate."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_result(skill_path, case_path=case_path, strict=True)
    if not (len(synced["dedup"]["merge_decisions"]) == 1 and len(synced["dedup"]["non_merge_conflicts"]) == 1 and len(synced["references"]) == 3 and "[1]" in synced["synced_manuscript"] and "[2, 3]" in synced["synced_manuscript"] and skill_audit["valid"] and skill_audit["error_count"] == 0):
        failures.append(f"Core benchmark checks failed: synced={synced}, skill_audit={skill_audit}")

    # 3. Formal-first dedup when arXiv preprint appears BEFORE formal journal record
    pre_first = [
        {"key": "smith2024_pre", "entry_type": "misc", "author": "Smith, Alice", "title": "Graph Table Parsing", "venue": "arXiv preprint", "year": "2024", "doi": "10.1000/abc"},
        {"key": "smith2024_jnl", "entry_type": "article", "author": "Smith, Alice", "title": "Graph Table Parsing", "venue": "IEEE TPAMI", "year": "2024", "volume": "46", "pages": "10-20", "doi": "10.1000/abc"},
    ]
    ff = deduplicate_entries(pre_first)
    if ff["alias_map"].get("smith2024_pre") != "smith2024_jnl" or ff["canonical_entries"][0]["key"] != "smith2024_jnl":
        failures.append(f"Formal-first promotion failed: {ff}")

    # 4. Bug Fix #2: NEVER guess [1]/[3] from .bib order; only renumber with explicit numbered mapping!
    num_bib = [
        {"key": "k1", "entry_type": "article", "author": "Alpha, A.", "title": "Alpha First Paper", "year": "2021", "venue": "J1", "issue": "3"},
        {"key": "k2", "entry_type": "article", "author": "Beta, B.", "title": "Beta Second Paper", "year": "2022", "venue": "J2", "issue": "4"},
        {"key": "k3", "entry_type": "article", "author": "Gamma, G.", "title": "Gamma Third Paper", "year": "2023", "venue": "J3", "issue": "5"},
    ]
    raw_num_body = "Work [3] came before [1] and [2]. Combined [1, 2, 3]."
    # 4a: Without explicit mapping -> read-only diagnostics, body preserved untouched!
    ro = sync_manuscript_and_bib(raw_num_body, num_bib, style="gbt7714")
    if ro["mode"] != "read_only_diagnostics" or ro["synced_manuscript"] != raw_num_body or not ro.get("bracket_remap_skipped_reason") or not ro["numeric_diagnostics"]["out_of_order"]:
        failures.append(f"Read-only numeric diagnostics failed: {ro}")

    # 4b: With explicit numbered References section -> safely maps & renumbers while protecting References tail!
    body_with_refs = "Work [3] came before [1] and [2]. Combined [1, 2, 3].\n\n## References\n[1] Alpha A. Alpha First Paper. J1, 2021.\n[2] Beta B. Beta Second Paper. J2, 2022.\n[3] Gamma G. Gamma Third Paper. J3, 2023.\n"
    explicit_sync = sync_manuscript_and_bib(body_with_refs, num_bib, style="gbt7714")
    if explicit_sync["mode"] != "explicit_numbered_sync" or "Work [1] came before [2] and [3]. Combined [1-3]." not in explicit_sync["synced_manuscript"] or "[3] Gamma G. Gamma Third Paper." not in explicit_sync["synced_manuscript"]:
        failures.append(f"Explicit numbered reference list sync failed: {explicit_sync}")

    # 5. APA 7th author-year sync with 2024a/2024b disambiguation & alphabetical sorting
    apa_sync = sync_manuscript_and_bib("Methods \\cite{smith2024_pub,smith2024_other} precede \\cite{lee2025}.", entries, style="apa")
    if "2024a" not in apa_sync["synced_manuscript"] or "2024b" not in apa_sync["synced_manuscript"] or not apa_sync["references"][0]["key"].startswith("lee"):
        failures.append(f"APA author-year / 2024a-b / alphabetical sort failed: {apa_sync}")

    # 6. EndNote .enw, nested BibTeX, RIS (EP before SP), and math interval [0, 1]
    enw_recs = parse_enw("%0 Journal Article\n%A Wang, Lei\n%A Li, Na\n%T Transformer Citations\n%J Acta Informatica\n%D 2024\n%V 15\n%P 100-112\n%R 10.1000/enw.1\n")
    nested_bib = parse_bibtex("@article{k1,\n  author = {Doe, J.},\n  title = {{A {GNN} Study}},\n  year = {2025},\n  number = {3}\n}")
    ris_test = parse_ris("TY  - JOUR\nID  - r1\nAU  - Doe, J.\nTI  - RIS Test\nPY  - 2025\nEP  - 20\nSP  - 10\nER  - \n")
    interval_path = c1 / "work" / "interval_tmp.json"
    interval_path.write_text(json.dumps({
        "case_id": "bib-sim-01",
        "status": "success",
        "synced_manuscript": "Scores lie in [0, 1] for 2024 work [1].",
        "references": [{"number": 1, "formatted": "[1] Doe"}],
        "uncertainty": [],
    }), encoding="utf-8")
    interval_audit = audit_result(interval_path, strict=True)
    interval_path.unlink(missing_ok=True)
    if not (len(enw_recs) == 1 and enw_recs[0]["doi"] == "10.1000/enw.1" and len(nested_bib) == 1 and nested_bib[0]["title"] == "A GNN Study" and nested_bib[0]["issue"] == "3" and len(ris_test) == 1 and ris_test[0]["pages"] == "10-20" and interval_audit["valid"]):
        failures.append("Parser / math-interval regression check failed.")

    # 7. Bug Fix #1: Directory isolation & NO blind cands[0] pick + DOCX superscript patching + non-blocking audit
    with tempfile.TemporaryDirectory(prefix="ch07_fixes_") as tmp:
        td = Path(tmp)
        decoy_dir = td / "decoy_input"
        decoy_dir.mkdir()
        (decoy_dir / "aaa_excerpt.md").write_text("Decoy excerpt file.", encoding="utf-8")
        (decoy_dir / "bbb_notes.json").write_text(json.dumps(["note_a", "note_b"]), encoding="utf-8")
        (decoy_dir / "task.md").write_text("## Task Instructions\nSee output_contract and /app/output/result.json.", encoding="utf-8")
        (decoy_dir / "case.json").write_text(json.dumps({"case_id": "d-1", "output_contract": {"required": ["case_id", "status", "summary"]}}), encoding="utf-8")
        (decoy_dir / "manuscript.tex").write_text("Main manuscript uses \\cite{k1}.", encoding="utf-8")
        (decoy_dir / "refs.bib").write_text("@article{k1, author={Doe, J.}, title={Real Entry}, year={2024}}", encoding="utf-8")
        picked_ms = _read_manuscript_text(decoy_dir)
        loaded_bib = load_bibliography(decoy_dir)
        if "Main manuscript uses" not in picked_ms or len(loaded_bib) != 1 or loaded_bib[0]["key"] != "k1":
            failures.append(f"Decoy directory isolation failed: ms={picked_ms!r}, bib={loaded_bib}")

        # 7b. Multi-file directory MUST NOT raise ValueError crash; excludes README/task.md/case.json & selects primary manuscript deterministically
        ambig_dir = td / "ambig_input"
        ambig_dir.mkdir()
        (ambig_dir / "README.md").write_text("Repository readme.", encoding="utf-8")
        (ambig_dir / "aaa_appendix.md").write_text("Appendix text.", encoding="utf-8")
        (ambig_dir / "manuscript.tex").write_text("Main text \\cite{k1}.", encoding="utf-8")
        (ambig_dir / "refs.bib").write_text("@article{k1, author={Doe, J.}, title={Primary Paper}, year={2024}}", encoding="utf-8")
        multi_ms = _read_manuscript_text(ambig_dir)
        if "Main text" not in multi_ms or "Repository readme" in multi_ms:
            failures.append(f"Multi-file directory deterministic selection failed: {multi_ms!r}")

        # 7c. Custom output_contract non-blocking audit vs --strict + DOCX patching
        res_custom = td / "result_custom.json"
        res_custom.write_text(json.dumps({"case_id": "d-1", "status": "success", "summary": "Done [2]."}), encoding="utf-8")
        ad_lenient = audit_result(res_custom, case_path=decoy_dir / "case.json", strict=False)
        ad_strict = audit_result(res_custom, case_path=decoy_dir / "case.json", strict=True)
        if not ad_lenient["valid"] or ad_strict["valid"]:
            failures.append(f"Non-blocking audit check failed: lenient={ad_lenient}, strict={ad_strict}")

        sup_docx = td / "sup.docx"
        sup_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body>'
            '<w:p><w:pPr><w:pStyle w:val="Normal"/></w:pPr>'
            '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Bold </w:t></w:r>'
            '<w:r><w:rPr><w:i/></w:rPr><w:t xml:space="preserve">italic claim</w:t></w:r>'
            '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>[3]</w:t></w:r>'
            '<w:r><w:t xml:space="preserve"> holds.</w:t></w:r>'
            '</w:p><w:sectPr/></w:body></w:document>'
        )
        ct_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
        rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
        with zipfile.ZipFile(sup_docx, "w") as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", sup_xml)
        insp = inspect_docx(sup_docx)
        sup_out = td / "sup_out.docx"
        sup_patch = patch_docx(sup_docx, {"patches": [{"para_id": "P001", "find": "[3]", "replace": "[1]"}]}, sup_out)
        with zipfile.ZipFile(sup_out) as zf:
            out_doc_xml = zf.read("word/document.xml").decode("utf-8")
        if insp.get("paragraph_count") != 1 or sup_patch.get("applied_count") != 1 or "[1]" not in out_doc_xml or "[3]" in out_doc_xml or "superscript" not in out_doc_xml or "<w:b" not in out_doc_xml or "<w:i" not in out_doc_xml:
            failures.append(f"DOCX superscript/bold/italic preservation failed: {out_doc_xml}")

    summary = {
        "dedup_merges": synced["dedup"]["merge_decisions"],
        "non_merge_conflicts": synced["dedup"]["non_merge_conflicts"],
        "baseline_lenient_valid": base_lenient["valid"],
        "baseline_strict_audit": base_strict,
        "with_skill_audit": skill_audit,
        "extended_checks": "all_passed" if not failures else failures,
        "all_checks_passed": len(failures) == 0,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
