#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & anti-contamination tests for Challenge 05 (Knowledge Graph)."""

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
from kg_engine import execute_queries, export_graphml, index_corpus  # noqa: E402
from verify_kg import verify_kg_result  # noqa: E402


def build_corpus() -> Path:
    c1 = CASES / "kg_sim_01"
    inp = c1 / "input"
    inp.mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    manifest = {
        "papers": [
            {"source_id": "primary", "doi": "10.1000/paper1.demo", "title": "Paper 1: Neural Potentials for Si", "authors": ["A. Chen"], "license": "CC-BY-4.0"},
            {"source_id": "secondary", "doi": "10.2000/paper2.demo", "title": "Paper 2: Cu-Catalyzed CO2 Reduction", "authors": ["B. Wang"], "license": "CC-BY-4.0"},
        ]
    }
    (inp / "corpus-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    primary = {
        "source_id": "primary",
        "paragraphs": [
            {"paragraph_id": "jats-p1-sec2-1", "section": "Methods", "text": "We train a Graph Neural Network (GNN) potential on amorphous silicon at 300 K."},
            {"paragraph_id": "jats-p1-sec3-1", "section": "Results", "text": "The GNN potential achieves 1.8 meV/atom energy RMSE on the Si-test dataset."},
        ],
    }
    secondary = {
        "source_id": "secondary",
        "paragraphs": [
            {"paragraph_id": "jats-p2-sec2-1", "section": "Methods", "text": "A Graph Neural Network surrogate screens Cu-Zn alloys at 550 K."},
            {"paragraph_id": "jats-p2-sec3-1", "section": "Results", "text": "Sample Cu-Zn-01 exhibits 88% Faradaic efficiency using the GNN surrogate."},
        ],
    }
    (inp / "primary-material.json").write_text(json.dumps(primary, ensure_ascii=False, indent=2), encoding="utf-8")
    (inp / "secondary-material.json").write_text(json.dumps(secondary, ensure_ascii=False, indent=2), encoding="utf-8")

    case_json = {
        "case_id": "kg-sim-01",
        "doi": "10.1000/paper1.demo",
        "output_contract": {
            "required_fields": ["case_id", "status", "knowledge_graph", "merge_decisions", "non_merge_conflicts", "executed_queries", "uncertainty", "change_log"]
        },
    }
    (inp / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")
    return c1


def run_eval() -> Dict[str, Any]:
    c1 = build_corpus()
    inp = c1 / "input"
    idx_path = c1 / "work" / "corpus_index.json"
    cidx = index_corpus(inp)
    idx_path.write_text(json.dumps(cidx, ensure_ascii=False, indent=2), encoding="utf-8")

    # Baseline simulation: leaks Paper 1 DOI onto secondary, cites fabricated PDF page 1, omits non_merge_conflicts, 1 query
    base_res = {
        "case_id": "kg-sim-01",
        "status": "success",
        "knowledge_graph": {
            "nodes": [
                {"node_id": "N1", "label": "GNN", "evidence": [{"source_id": "secondary", "paragraph_id": "jats-p2-sec2-1", "doi": "10.1000/paper1.demo", "pdf_page": 1, "quote": "Graph Neural Network surrogate"}]}
            ],
            "edges": [],
        },
        "merge_decisions": [],
        "executed_queries": [{"query_id": "Q1", "answer_status": "found"}],
        "uncertainty": [],
        "change_log": ["Baseline simulation"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    # Default mode still catches strict contract + DOI leakage + page-1 fabrication (>=3 errors) + heuristic warnings
    base_audit_default = verify_kg_result(base_path, corpus_index_path=idx_path, case_path=inp / "case.json", strict=False)
    # Strict mode promotes all heuristic errors too (>=6 errors)
    base_audit_strict = verify_kg_result(base_path, corpus_index_path=idx_path, case_path=inp / "case.json", strict=True)

    # With Skill (also tests whitespace/punctuation-tolerant quote: "Cu–Zn-01 exhibits 88 % Faradaic efficiency")
    kg = {
        "nodes": [
            {
                "node_id": "N_GNN_CONCEPT",
                "label": "Graph Neural Network (GNN)",
                "entity_type": "MethodFamily",
                "aliases": ["GNN"],
                "evidence": [
                    {"source_id": "primary", "paragraph_id": "jats-p1-sec2-1", "quote": "Graph Neural Network (GNN) potential"},
                    {"source_id": "secondary", "paragraph_id": "jats-p2-sec2-1", "quote": "Graph Neural Network surrogate"},
                ],
            },
            {
                "node_id": "N_P1_GNN_POT",
                "label": "Paper 1 GNN Potential (Si, 300 K)",
                "entity_type": "ModelInstance",
                "evidence": [{"source_id": "primary", "paragraph_id": "jats-p1-sec2-1", "quote": "We train a Graph Neural Network (GNN) potential on amorphous silicon at 300 K."}],
            },
            {
                "node_id": "N_P1_SI",
                "label": "Amorphous silicon (Si-test)",
                "entity_type": "Material",
                "evidence": [{"source_id": "primary", "paragraph_id": "jats-p1-sec3-1", "quote": "1.8 meV/atom energy RMSE on the Si-test dataset."}],
            },
            {
                "node_id": "N_P2_CUZN",
                "label": "Sample Cu-Zn-01 (550 K)",
                "entity_type": "Material",
                "evidence": [{"source_id": "secondary", "paragraph_id": "jats-p2-sec3-1", "quote": "Sample Cu\u2013Zn-01 exhibits 88 % Faradaic efficiency"}],
            },
        ],
        "edges": [
            {
                "edge_id": "E1",
                "source": "N_P1_GNN_POT",
                "relation": "evaluated_on",
                "target": "N_P1_SI",
                "conditions": "300 K; metric=1.8 meV/atom RMSE",
                "evidence": [{"source_id": "primary", "paragraph_id": "jats-p1-sec3-1", "quote": "The GNN potential achieves 1.8 meV/atom energy RMSE on the Si-test dataset."}],
            },
            {
                "edge_id": "E2",
                "source": "N_GNN_CONCEPT",
                "relation": "screens",
                "target": "N_P2_CUZN",
                "conditions": "550 K; Faradaic efficiency=88%",
                "evidence": [{"source_id": "secondary", "paragraph_id": "jats-p2-sec3-1", "quote": "Sample Cu-Zn-01 exhibits 88% Faradaic efficiency using the GNN surrogate."}],
            },
        ],
    }

    queries_spec = [
        {"query_id": "Q1", "type": "cross_paper_contrast", "entity": "GNN", "question": "Which papers use Graph Neural Network methods?"},
        {"query_id": "Q2", "type": "entity_neighborhood", "entity": "Si-test", "question": "What model and metric are associated with amorphous silicon?"},
        {"query_id": "Q3", "type": "entity_pair_check", "entity": "Paper 1 GNN Potential", "target_b": "Cu-Zn-01", "question": "Was Paper 1's GNN potential tested on Cu-Zn-01?"},
    ]
    executed = execute_queries(kg, queries_spec)

    skill_res = {
        "case_id": "kg-sim-01",
        "status": "success",
        "knowledge_graph": kg,
        "merge_decisions": [
            {"merged_node": "N_GNN_CONCEPT", "rationale": "Shared conceptual method family label; model instances kept distinct."}
        ],
        "non_merge_conflicts": [
            {"entities": ["N_P1_GNN_POT (300 K Si)", "Paper 2 GNN surrogate (550 K Cu-Zn)"], "reason": "Shared GNN terminology does not imply identical model weights, training data, or operating temperature."}
        ],
        "executed_queries": executed,
        "uncertainty": [{"item": "Training split size of Si-test and Cu-Zn-01 sample mass", "reason": "Not reported in input paragraphs."}],
        "change_log": ["Indexed primary and secondary materials cleanly via kg_engine.py.", "Executed 3 queries and exported GraphML.", "Verified via verify_kg.py (0 errors, 0 warnings)."],
    }
    skill_path = c1 / "output" / "result.json"
    graphml_path = c1 / "output" / "knowledge_graph.graphml"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    graphml_text = export_graphml(kg)
    graphml_path.write_text(graphml_text, encoding="utf-8")

    skill_audit = verify_kg_result(skill_path, corpus_index_path=idx_path, case_path=inp / "case.json", strict=True)

    # Regression 1: JATS XML secondary-publisher.xml parsing
    jats_dir = c1 / "work" / "jats_test"
    jats_dir.mkdir(parents=True, exist_ok=True)
    (jats_dir / "secondary-publisher.xml").write_text(
        "<article><body><sec><title>Methods</title><p id=\"jats-xml-p1\">Verified JATS XML paragraph.</p></sec></body></article>",
        encoding="utf-8",
    )
    jats_idx = index_corpus(jats_dir)
    jats_ok = any(p["paragraph_id"] == "jats-xml-p1" for p in jats_idx["paragraphs"])

    # Regression 2: material.json without source_id MUST NOT blindly force 'primary' when secondary markers exist
    mat_dir = c1 / "work" / "mat_infer_test"
    mat_dir.mkdir(parents=True, exist_ok=True)
    (mat_dir / "material.json").write_text(json.dumps({
        "papers": [
            {"role": "primary", "paragraphs": [{"paragraph_id": "p1-1", "text": "Primary paragraph."}]},
            {"section": "Secondary Paper Results", "paragraphs": [{"paragraph_id": "jats-p2-1", "text": "Secondary paragraph."}]},
        ]
    }), encoding="utf-8")
    mat_idx = index_corpus(mat_dir)
    (mat_dir / "material.json").unlink(missing_ok=True)
    mat_dir.rmdir()
    mat_infer_ok = mat_idx["source_paragraph_counts"] == {"primary": 1, "secondary": 1}

    # Regression 3: non-blocking custom contract + heuristic warning (no --strict -> exit 0)
    cust_case = c1 / "work" / "cust_case.json"
    cust_res = c1 / "work" / "cust_res.json"
    cust_case.write_text(json.dumps({"case_id": "c-cust", "output_contract": {"required": ["case_id", "status", "custom_deliverable"]}}), encoding="utf-8")
    cust_res.write_text(json.dumps({"case_id": "c-cust", "status": "success", "custom_deliverable": {"ok": True}}), encoding="utf-8")
    cust_proc = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / "verify_kg.py"), "--result", str(cust_res), "--case", str(cust_case)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    cust_case.unlink(missing_ok=True)
    cust_res.unlink(missing_ok=True)
    non_blocking_ok = cust_proc.returncode == 0

    passed = (
        cidx["source_paragraph_counts"] == {"primary": 2, "secondary": 2}
        and jats_ok
        and mat_infer_ok
        and non_blocking_ok
        and (not base_audit_default["valid"])
        and base_audit_default["error_count"] >= 3
        and base_audit_default["warning_count"] >= 2
        and (not base_audit_strict["valid"])
        and base_audit_strict["error_count"] >= 6
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and skill_audit["sources_represented"] == ["primary", "secondary"]
        and executed[0]["answer_status"] == "cross_paper_evidence"
        and executed[2]["answer_status"] == "not_established_in_graph"
        and "<graphml" in graphml_text
    )
    summary = {
        "corpus_counts": cidx["source_paragraph_counts"],
        "material_infer_ok": mat_infer_ok,
        "non_blocking_custom_ok": non_blocking_ok,
        "baseline_audit_default": base_audit_default,
        "baseline_audit_strict": base_audit_strict,
        "with_skill_audit": skill_audit,
        "query_statuses": [q["answer_status"] for q in executed],
        "graphml_bytes": graphml_path.stat().st_size,
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
