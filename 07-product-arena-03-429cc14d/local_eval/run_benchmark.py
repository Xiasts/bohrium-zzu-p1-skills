#!/usr/bin/env python3
"""Comprehensive Local Baseline vs Skill benchmark & v3.0.0 feature test suite
for Challenge 07 (Reference & Citation Management).

Covers:
1. Original baseline-vs-skill workflow benchmark (GB/T 7714-2015 sequential sync + audit)
2. Formal-first deduplication when arXiv preprint appears BEFORE formal journal record
3. Already-numbered [3], [1], [2] renumbering sync (with [2, 3] vs [2-4] compression)
4. APA 7th author-year sync with 2024a/2024b disambiguation & alphabetical sorting
5. EndNote/CNKI .enw & nested BibTeX & RIS (EP before SP) parsing + math interval [0, 1] safety
6. Inspect_inputs + DOCX targeted XML citation patching (preserving styles & untouched paragraphs)
7. Non-blocking audit_delivery vs --strict behavior on custom output_contract
"""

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
from audit_delivery import audit_delivery  # noqa: E402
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
from inspect_inputs import inspect_input_dir  # noqa: E402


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
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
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
    (c1 / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    # 1. Baseline simulation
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
    base_audit = audit_result(base_path, case_path=c1 / "input" / "case.json")
    if base_audit["valid"] or base_audit["error_count"] < 2:
        failures.append(f"Baseline should fail >=2 checks: {base_audit}")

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
        "change_log": ["Parsed 4 BibTeX records via bib_manager.py.", "Merged duplicate smith2024_preprint -> smith2024_pub by DOI; kept smith2024_other separate.", "Synchronized sequential numbering [1],[2],[3] in GB/T 7714-2015 format."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_result(skill_path, case_path=c1 / "input" / "case.json")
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

    # 4. Already-numbered [3], [1] renumbering sync + range compression [2-4]
    num_bib = [
        {"key": "k1", "entry_type": "article", "author": "Alpha, A.", "title": "First", "year": "2021", "venue": "J1"},
        {"key": "k2", "entry_type": "article", "author": "Beta, B.", "title": "Second", "year": "2022", "venue": "J2"},
        {"key": "k3", "entry_type": "article", "author": "Gamma, G.", "title": "Third", "year": "2023", "venue": "J3"},
    ]
    num_sync = sync_manuscript_and_bib(
        "Work [3] came before [1] and [2]. Combined [1, 2, 3].",
        num_bib,
        style="gbt7714",
        allow_bracket_remap=True,
    )
    if "Work [1] came before [2] and [3]. Combined [1-3]." != num_sync["synced_manuscript"]:
        failures.append(f"Already-numbered sync mismatch: {num_sync['synced_manuscript']!r}")

    # 5. APA 7th author-year sync with 2024a/2024b disambiguation & alphabetical sorting
    apa_sync = sync_manuscript_and_bib("Methods \\cite{smith2024_pub,smith2024_other} precede \\cite{lee2025}.", entries, style="apa")
    if "2024a" not in apa_sync["synced_manuscript"] or "2024b" not in apa_sync["synced_manuscript"] or not apa_sync["references"][0]["key"].startswith("lee"):
        failures.append(f"APA author-year / 2024a-b / alphabetical sort failed: {apa_sync}")

    # 6. EndNote .enw, nested BibTeX, RIS (EP before SP), and math interval [0, 1]
    enw_recs = parse_enw("%0 Journal Article\n%A Wang, Lei\n%A Li, Na\n%T Transformer Citations\n%J Acta Informatica\n%D 2024\n%V 15\n%P 100-112\n%R 10.1000/enw.1\n")
    nested_bib = parse_bibtex("@article{k1,\n  author = {Doe, J.},\n  title = {{A {GNN} Study}},\n  year = {2025}\n}")
    ris_test = parse_ris("TY  - JOUR\nID  - r1\nAU  - Doe, J.\nTI  - RIS Test\nPY  - 2025\nEP  - 20\nSP  - 10\nER  - \n")
    interval_path = c1 / "work" / "interval_tmp.json"
    interval_path.write_text(json.dumps({
        "case_id": "bib-sim-01",
        "status": "success",
        "synced_manuscript": "Scores lie in [0, 1] for 2024 work [1].",
        "references": [{"number": 1, "formatted": "[1] Doe"}],
        "uncertainty": [],
    }), encoding="utf-8")
    interval_audit = audit_result(interval_path)
    interval_path.unlink(missing_ok=True)
    if not (len(enw_recs) == 1 and enw_recs[0]["doi"] == "10.1000/enw.1" and len(nested_bib) == 1 and nested_bib[0]["title"] == "A GNN Study" and len(ris_test) == 1 and ris_test[0]["pages"] == "10-20" and interval_audit["valid"]):
        failures.append("Parser / math-interval regression check failed.")

    # 7. Inspect_inputs + DOCX targeted patching + non-blocking audit_delivery vs --strict
    with tempfile.TemporaryDirectory(prefix="ch07_docx_") as tmp:
        td = Path(tmp)
        in_dir = td / "input"
        in_docx = in_dir / "manuscript.docx"
        _make_styled_docx(in_docx)
        (in_dir / "case.json").write_text(json.dumps({
            "case_id": "docx-sim-01",
            "citation_style": "GB/T 7714-2015",
            "output_contract": {"required": ["case_id", "status", "summary"]},
        }), encoding="utf-8")
        manifest = inspect_input_dir(in_dir)
        insp = inspect_docx(in_docx)
        out_docx = td / "output" / "edited_manuscript.docx"
        patch_res = patch_docx(
            in_docx,
            {
                "patches": [{"para_id": "P002", "find": "[3]", "replace": "[1]"}],
                "references_section": {"items": ["[1] Patched Reference Entry."]},
            },
            out_docx,
        )
        insp_after = inspect_docx(out_docx)
        texts_after = [p["text"] for p in insp_after["paragraphs"]]
        # Check custom contract non-blocking audit_delivery vs --strict
        res_custom = td / "output" / "result.json"
        res_custom.write_text(json.dumps({"case_id": "docx-sim-01", "status": "success", "summary": "Done [2]."}), encoding="utf-8")
        ad_lenient = audit_delivery(res_custom, case_path=in_dir / "case.json", strict=False)
        ad_strict = audit_delivery(res_custom, case_path=in_dir / "case.json", strict=True)
        # Verify XML well-formedness & style preservation on P002
        with zipfile.ZipFile(out_docx) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
            p_tags = list(root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"))
            has_sz22 = b'w:val="22"' in zf.read("word/document.xml")

        if (
            manifest.get("branch") != "docx_targeted_edit"
            or insp.get("paragraph_count") != 5
            or patch_res.get("applied_count") != 2
            or "Early OCR failed [1]. Modern parsers improved accuracy." not in texts_after
            or "Untouched methodology paragraph stays verbatim." not in texts_after
            or "[1] Patched Reference Entry." not in texts_after
            or not has_sz22
            or len(p_tags) != 5
            or not ad_lenient["valid"]
            or ad_strict["valid"]
        ):
            failures.append(f"DOCX patch / inspect / audit_delivery check failed: branch={manifest.get('branch')} texts={texts_after} ad_lenient={ad_lenient} ad_strict={ad_strict}")

    # 8. v4.0.0 regressions: decoy /input files, safe [N] preservation, References protection, DOCX superscript preservation
    with tempfile.TemporaryDirectory(prefix="ch07_v4_") as tmp4:
        t4 = Path(tmp4)
        decoy_dir = t4 / "decoy_input"
        decoy_dir.mkdir(parents=True, exist_ok=True)
        (decoy_dir / "aaa_excerpt.md").write_text("Decoy excerpt file.", encoding="utf-8")
        (decoy_dir / "bbb_notes.json").write_text(json.dumps(["note_a", "note_b"]), encoding="utf-8")
        (decoy_dir / "manuscript.tex").write_text("Main manuscript uses \\cite{k1}.", encoding="utf-8")
        (decoy_dir / "refs.bib").write_text("@article{k1, author={Doe, J.}, title={Real Entry}, year={2024}}", encoding="utf-8")
        picked_ms = _read_manuscript_text(decoy_dir)
        loaded_bib = load_bibliography(decoy_dir)
        if "Main manuscript uses" not in picked_ms or len(loaded_bib) != 1 or loaded_bib[0]["key"] != "k1":
            failures.append(f"v4 decoy directory isolation failed: ms={picked_ms!r}, bib={loaded_bib}")

        # 8b. Unnumbered bib_entries + existing [N] without allow_bracket_remap must NOT scramble body
        body_and_refs = "Claim A [3] and Claim B [1].\n\n## References\n[1] Original ref one.\n[3] Original ref three.\n"
        no_remap = sync_manuscript_and_bib(body_and_refs, num_bib, style="gbt7714", allow_bracket_remap=False)
        if no_remap["synced_manuscript"] != body_and_refs or not no_remap.get("bracket_remap_skipped_reason"):
            failures.append(f"v4 safe [N] preservation failed: {no_remap}")

        # 8c. Explicit allow_bracket_remap=True must renumber body while leaving trailing References untouched
        yes_remap = sync_manuscript_and_bib(body_and_refs, num_bib, style="gbt7714", allow_bracket_remap=True)
        if "Claim A [1] and Claim B [2]." not in yes_remap["synced_manuscript"] or "[3] Original ref three." not in yes_remap["synced_manuscript"]:
            failures.append(f"v4 References-section protection failed: {yes_remap['synced_manuscript']!r}")

        # 8d. DOCX run-level find/replace preserves superscript, bold, and italic <w:rPr>
        sup_docx = t4 / "sup.docx"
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
        ct_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
        rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
        with zipfile.ZipFile(sup_docx, "w") as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", sup_xml)
        sup_out = t4 / "sup_out.docx"
        sup_patch = patch_docx(sup_docx, {"patches": [{"para_id": "P001", "find": "[3]", "replace": "[1]"}]}, sup_out)
        with zipfile.ZipFile(sup_out) as zf:
            out_doc_xml = zf.read("word/document.xml").decode("utf-8")
        if (
            sup_patch.get("applied_count") != 1
            or "[1]" not in out_doc_xml
            or "[3]" in out_doc_xml
            or "superscript" not in out_doc_xml
            or "<w:b" not in out_doc_xml
            or "<w:i" not in out_doc_xml
        ):
            failures.append(f"v4 DOCX superscript/bold/italic preservation failed: {out_doc_xml}")

    summary = {
        "dedup_merges": synced["dedup"]["merge_decisions"],
        "non_merge_conflicts": synced["dedup"]["non_merge_conflicts"],
        "baseline_audit": base_audit,
        "with_skill_audit": skill_audit,
        "v4_extended_checks": "all_passed" if not failures else failures,
        "all_checks_passed": len(failures) == 0,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
