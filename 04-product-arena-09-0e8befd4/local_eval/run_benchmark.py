#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & adversarial checks for Challenge 04 (Nanopublication)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
CASES = Path(__file__).resolve().parent / "cases"

sys.path.insert(0, str(SCRIPTS))
from prepare_assertions import prepare_assertion_candidates  # noqa: E402
from verify_nanopubs import export_trig, verify_nanopubs  # noqa: E402


def run_eval() -> Dict[str, Any]:
    # --- Case 1: Compound decomposition + non-blocking vs --strict ---
    c1 = CASES / "nanopub_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    paper = """# Catalyst-X Performance Study

## 3. Results

At 450 K under N2 flow, Catalyst-X reduces activation energy by 0.25 eV and improves selectivity to 94.2% [1]. Previous work reported 81.0% selectivity using Catalyst-Y [2].
"""
    src_file = c1 / "input" / "paper.md"
    src_file.write_text(paper, encoding="utf-8")
    case_json = {
        "case_id": "nanopub-sim-01",
        "input_file": str(src_file),
        "output_contract": {
            "required_fields": ["case_id", "status", "nanopublications", "uncertainty", "change_log"]
        },
    }
    (c1 / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    cand_path = c1 / "work" / "assertion_candidates.json"
    cands = prepare_assertion_candidates(src_file)
    cand_path.write_text(json.dumps(cands, ensure_ascii=False, indent=2), encoding="utf-8")

    base_res = {
        "case_id": "nanopub-sim-01",
        "status": "success",
        "nanopublications": [
            {
                "nanopub_id": "NP-BASE-1",
                "assertion": {
                    "subject": "Catalyst-X",
                    "relation": "makes_better",
                    "object": "activation energy and selectivity",
                    "statement": "Catalyst-X reduces activation energy and also moreover improves selectivity in one big claim.",
                },
                "provenance": {"para_id": "P003", "evidence_quote": "fabricated summary text not verbatim"},
                "pubinfo": {},
            }
        ],
        "uncertainty": [],
        "change_log": ["Simulated baseline"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit_strict = verify_nanopubs(base_path, source_index_path=cand_path, case_path=c1 / "input" / "case.json", strict=True)
    base_audit_nonblocking = verify_nanopubs(base_path, source_index_path=cand_path, case_path=c1 / "input" / "case.json", strict=False)

    skill_res = {
        "case_id": "nanopub-sim-01",
        "status": "success",
        "nanopublications": [
            {
                "nanopub_id": "NP-001",
                "assertion": {
                    "subject": "Catalyst-X",
                    "relation": "decreases",
                    "object": "activation energy by 0.25 eV",
                    "qualifiers": "At 450 K under N2 flow",
                    "statement": "Catalyst-X decreases activation energy by 0.25 eV at 450 K under N2 flow.",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": 1,
                    "section": "3. Results",
                    "evidence_quote": "At 450 K under N2 flow, Catalyst-X reduces activation energy by 0.25 eV",
                    "evidence_type": "direct_measurement",
                    "confidence": "high",
                },
                "pubinfo": {"paper_id": "nanopub-sim-01", "doi": "unreported", "title": "Catalyst-X Performance Study", "year": "unreported"},
            },
            {
                "nanopub_id": "NP-002",
                "assertion": {
                    "subject": "Catalyst-X",
                    "relation": "improves",
                    "object": "selectivity to 94.2%",
                    "qualifiers": "At 450 K under N2 flow",
                    "statement": "Catalyst-X improves selectivity to 94.2% at 450 K under N2 flow.",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": 1,
                    "section": "3. Results",
                    "evidence_quote": "improves selectivity to 94.2% [1]",
                    "evidence_type": "direct_measurement",
                    "confidence": "high",
                },
                "pubinfo": {"paper_id": "nanopub-sim-01", "doi": "unreported", "title": "Catalyst-X Performance Study", "year": "unreported"},
            },
            {
                "nanopub_id": "NP-003",
                "assertion": {
                    "subject": "Catalyst-Y",
                    "relation": "reports_value",
                    "object": "81.0% selectivity",
                    "qualifiers": "cited prior work [2]",
                    "statement": "Catalyst-Y achieved 81.0% selectivity in prior work [2].",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": 1,
                    "section": "3. Results",
                    "evidence_quote": "Previous work reported 81.0% selectivity using Catalyst-Y [2]",
                    "evidence_type": "cited_work",
                    "confidence": "medium",
                },
                "pubinfo": {"paper_id": "nanopub-sim-01", "doi": "unreported", "title": "Catalyst-X Performance Study", "year": "unreported"},
            },
        ],
        "uncertainty": [{"item": "DOI and publication year", "reason": "Unreported in excerpt"}],
        "change_log": ["Extracted candidates via prepare_assertions.py", "Split compound claims atomically and exported TriG."],
    }
    skill_path = c1 / "output" / "result.json"
    trig_path = c1 / "output" / "nanopublications.trig"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    trig_text = export_trig(skill_res["nanopublications"])
    trig_path.write_text(trig_text, encoding="utf-8")
    skill_audit = verify_nanopubs(skill_path, source_index_path=cand_path, case_path=c1 / "input" / "case.json", strict=True)

    # --- Case 2: JATS XML + prompt isolation + whitespace-tolerant reconciliation + schema-consistency ---
    c2 = CASES / "nanopub_sim_02"
    (c2 / "input").mkdir(parents=True, exist_ok=True)
    (c2 / "work").mkdir(parents=True, exist_ok=True)
    (c2 / "output").mkdir(parents=True, exist_ok=True)
    jats_xml = """<?xml version="1.0" encoding="UTF-8"?>
<article>
  <front><article-meta>
    <article-id pub-id-type="doi">10.1000/jats-demo-2026</article-id>
    <title-group><article-title>Coverage-First Catalyst Extraction</article-title></title-group>
    <pub-date><year>2026</year></pub-date>
  </article-meta></front>
  <body>
    <sec><title>2. Methods</title>
      <p>We evaluated <italic>Catalyst-W</italic>(450 K) on the Bench-2026 reactor protocol.</p>
    </sec>
    <sec><title>3. Results and Limitations</title>
      <p>Catalyst-W reduces barrier by 0 . 18 eV (p &lt; 0.01). However, performance degrades above 650 K due to sintering.</p>
    </sec>
  </body>
</article>
"""
    (c2 / "input" / "paper.xml").write_text(jats_xml, encoding="utf-8")
    (c2 / "input" / "task.md").write_text("Read /input/case.json and write /app/output/result.json per output_contract.", encoding="utf-8")
    c2_case = {
        "case_id": "nanopub-sim-02",
        "prompt": "Follow output_contract required_fields and extract assertions.",
        "output_contract": {
            "required_fields": ["case_id", "status", "nanopublications", "uncertainty", "change_log"],
            "properties": {"nanopublications": {"type": "array"}, "status": {"type": "string"}},
        },
    }
    (c2 / "input" / "case.json").write_text(json.dumps(c2_case, ensure_ascii=False, indent=2), encoding="utf-8")
    c2_cands = prepare_assertion_candidates(c2 / "input")
    c2_cand_path = c2 / "work" / "assertion_candidates.json"
    c2_cand_path.write_text(json.dumps(c2_cands, ensure_ascii=False, indent=2), encoding="utf-8")

    c2_res = {
        "case_id": "nanopub-sim-02",
        "status": "success",
        "nanopublications": [
            {
                "nanopub_id": "NP-C2-M1",
                "assertion": {
                    "subject": "Catalyst-W",
                    "relation": "measured_on",
                    "object": "Bench-2026 reactor protocol",
                    "qualifiers": "450 K",
                    "statement": "Catalyst-W was evaluated on the Bench-2026 reactor protocol at 450 K.",
                },
                "provenance": {
                    "para_id": "P002",
                    "page": None,
                    "section": "2. Methods",
                    "evidence_quote": "evaluated Catalyst-W (450 K) on the Bench-2026 reactor protocol",
                    "evidence_type": "author_claim",
                    "confidence": "high",
                },
                "pubinfo": {"paper_id": "10.1000/jats-demo-2026", "doi": "10.1000/jats-demo-2026", "title": "Coverage-First Catalyst Extraction", "year": 2026},
            },
            {
                "nanopub_id": "NP-C2-Q1",
                "assertion": {
                    "subject": "Catalyst-W",
                    "relation": "decreases",
                    "object": "barrier by 0.18 eV",
                    "qualifiers": "p < 0.01",
                    "statement": "Catalyst-W decreases barrier by 0.18 eV (p < 0.01).",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": None,
                    "section": "3. Results and Limitations",
                    "evidence_quote": "Catalyst-W reduces barrier by 0.18 eV (p < 0.01)",
                    "evidence_type": "direct_measurement",
                    "confidence": "high",
                },
                "pubinfo": {"paper_id": "10.1000/jats-demo-2026", "doi": "10.1000/jats-demo-2026", "title": "Coverage-First Catalyst Extraction", "year": 2026},
            },
            {
                "nanopub_id": "NP-C2-L1",
                "assertion": {
                    "subject": "Catalyst-W",
                    "relation": "fails_under",
                    "object": "temperatures above 650 K due to sintering",
                    "qualifiers": "thermal stability limit",
                    "statement": "Catalyst-W performance degrades above 650 K due to sintering.",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": None,
                    "section": "3. Results and Limitations",
                    "evidence_quote": "performance degrades above 650 K due to sintering",
                    "evidence_type": "author_claim",
                    "confidence": "high",
                },
                "pubinfo": {"paper_id": "10.1000/jats-demo-2026", "doi": "10.1000/jats-demo-2026", "title": "Coverage-First Catalyst Extraction", "year": 2026},
            },
        ],
        "uncertainty": [],
        "change_log": ["Verified JATS XML extraction, 3-axis coverage, and whitespace-tolerant reconciliation."],
    }
    c2_res_path = c2 / "output" / "result.json"
    c2_res_path.write_text(json.dumps(c2_res, ensure_ascii=False, indent=2), encoding="utf-8")
    c2_audit = verify_nanopubs(c2_res_path, source_index_path=c2_cand_path, case_path=c2 / "input" / "case.json", strict=True)

    # Empty-dir embedded case.json fallback (preserving plan_c_stress_test.py) + prompt-only exclusion
    emb_dir = c2 / "work" / "emb_only"
    emb_dir.mkdir(parents=True, exist_ok=True)
    (emb_dir / "case.json").write_text(json.dumps({"case_id": "c4", "paper": "Catalyst-Z improves conversion rate to 92% under 400 K nitrogen flow."}), encoding="utf-8")
    emb_cands = prepare_assertion_candidates(emb_dir)

    prompt_only_dir = c2 / "work" / "prompt_only"
    prompt_only_dir.mkdir(parents=True, exist_ok=True)
    (prompt_only_dir / "case.json").write_text(json.dumps({"case_id": "p-only", "prompt": "Please extract nanopublications per output_contract."}), encoding="utf-8")
    (prompt_only_dir / "task.md").write_text("Read /input/case.json and write /app/output/result.json following required_fields.", encoding="utf-8")
    prompt_only_cands = prepare_assertion_candidates(prompt_only_dir)

    missing_cand = prepare_assertion_candidates(CASES / "missing_np.md")
    bad_json_in = c1 / "work" / "bad_input.json"
    bad_json_in.write_text(json.dumps([{"heading": "Intro"}, {"text": "Catalyst reduces energy by 10%."}]), encoding="utf-8")
    cand_dict_safe = prepare_assertion_candidates(bad_json_in)
    bad_json_in.unlink(missing_ok=True)

    cli_nonblocking = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / "verify_nanopubs.py"), "--result", str(base_path), "--source-index", str(cand_path), "--case", str(c1 / "input" / "case.json")],
        capture_output=True, text=True, encoding="utf-8",
    )
    trig_valid = ("@prefix : " in trig_text) and ('\\"' not in trig_text.split("\n")[0])

    passed = (
        cands["candidate_count"] >= 2
        and cand_dict_safe["status"] == "ok"
        and (not base_audit_strict["valid"])
        and base_audit_strict["error_count"] >= 3
        and base_audit_nonblocking["valid"]
        and cli_nonblocking.returncode == 0
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and skill_audit["nanopub_count"] == 3
        and c2_cands.get("pubinfo_hints", {}).get("doi") == "10.1000/jats-demo-2026"
        and c2_audit["valid"]
        and c2_audit["error_count"] == 0
        and c2_audit["warning_count"] == 0
        and c2_audit.get("reconciliation_summary", {}).get("whitespace_tolerant", 0) >= 1
        and c2_audit.get("reconciliation_summary", {}).get("unmatched", 1) == 0
        and emb_cands.get("candidate_count", 0) >= 1
        and prompt_only_cands.get("candidate_count", -1) == 0
        and trig_path.is_file() and "@prefix np:" in trig_text and trig_valid
        and missing_cand["status"] == "missing_file"
    )
    summary = {
        "candidates_detected": cands["candidate_count"],
        "baseline_audit_strict": base_audit_strict,
        "baseline_audit_nonblocking_valid": base_audit_nonblocking["valid"],
        "with_skill_audit": skill_audit,
        "jats_case": {"pubinfo_hints": c2_cands.get("pubinfo_hints"), "excluded_prompt_files": c2_cands.get("excluded_prompt_files"), "audit": c2_audit},
        "embedded_fallback_candidates": emb_cands.get("candidate_count"),
        "prompt_only_candidates": prompt_only_cands.get("candidate_count"),
        "trig_exported_bytes": trig_path.stat().st_size,
        "missing_file_status": missing_cand["status"],
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
