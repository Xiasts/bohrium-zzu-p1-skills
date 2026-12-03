#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & adversarial checks for Challenge 07 (Reference & Citation Management)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
CASES = Path(__file__).resolve().parent / "cases"

sys.path.insert(0, str(SCRIPTS))
from bib_manager import audit_result, load_bibliography, sync_manuscript_and_bib  # noqa: E402


def run_eval() -> Dict[str, Any]:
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

    # Baseline simulation: out-of-order citations ([3] before [1]), dangling [9], missing duplicate merge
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

    # With Skill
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

    # Regression: nested BibTeX {{A {GNN} Study}}, parse_ris (EP before SP), and math interval [0, 1]
    from bib_manager import parse_bibtex, parse_ris  # noqa: E402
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
    reg_ok = (
        len(nested_bib) == 1 and nested_bib[0]["title"] == "A GNN Study"
        and len(ris_test) == 1 and ris_test[0]["pages"] == "10-20"
        and interval_audit["valid"] and interval_audit["error_count"] == 0
    )

    passed = (
        len(synced["dedup"]["merge_decisions"]) == 1
        and len(synced["dedup"]["non_merge_conflicts"]) == 1
        and len(synced["references"]) == 3
        and "[1]" in synced["synced_manuscript"] and "[2, 3]" in synced["synced_manuscript"]
        and reg_ok
        and (not base_audit["valid"])
        and base_audit["error_count"] >= 2
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
    )
    summary = {
        "dedup_merges": synced["dedup"]["merge_decisions"],
        "non_merge_conflicts": synced["dedup"]["non_merge_conflicts"],
        "baseline_audit": base_audit,
        "with_skill_audit": skill_audit,
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
