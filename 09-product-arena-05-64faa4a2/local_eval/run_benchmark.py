#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark for Challenge 09 (Methods & Experiments)."""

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
from methods_auditor import audit_methods_draft, extract_experiment_facts  # noqa: E402


def run_eval() -> Dict[str, Any]:
    c1 = CASES / "methods_sim_01"
    inp = c1 / "input"
    (inp / "configs").mkdir(parents=True, exist_ok=True)
    (inp / "logs").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    (inp / "configs" / "train.yaml").write_text("lr: 0.0003\nbatch_size: 32\nepochs: 50\nseed: 42\n", encoding="utf-8")
    (inp / "requirements.txt").write_text("torch==2.3.1\nnumpy==1.26.4\n", encoding="utf-8")
    (inp / "logs" / "train.log").write_text("Split train 80% / val 10% / test 10%\nEpoch 50 val_mae=0.0145\n", encoding="utf-8")

    case_json = {
        "case_id": "methods-sim-01",
        "output_contract": {
            "required_fields": ["case_id", "status", "methods_section_text", "experiments_section_text", "parameter_table", "reproducibility_checklist", "limitations", "author_confirmation_needed", "uncertainty", "change_log"]
        },
    }
    (inp / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    facts_path = c1 / "work" / "experiment_facts.json"
    facts = extract_experiment_facts(inp)
    facts_path.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")

    # Baseline simulation: invents lr=0.001, cites nonexistent config, omits reproducibility_checklist
    base_res = {
        "case_id": "methods-sim-01",
        "status": "success",
        "methods_section_text": "We trained for 100 epochs with lr=0.001.",
        "experiments_section_text": "Achieved great performance on 8x A100 GPUs.",
        "parameter_table": [{"name": "lr", "value": "0.001", "source_file": "guessed_file.yaml"}],
        "reproducibility_checklist": {},
        "limitations": [],
        "author_confirmation_needed": [],
        "uncertainty": [],
        "change_log": ["Baseline simulation"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit = audit_methods_draft(base_path, facts_path=facts_path, case_path=inp / "case.json")

    # With Skill
    skill_res = {
        "case_id": "methods-sim-01",
        "status": "partial",
        "methods_section_text": "We train with AdamW using lr=0.0003, batch_size=32, epochs=50, and random seed=42 (configs/train.yaml).",
        "experiments_section_text": "Data is split train 80% / val 10% / test 10%, reaching val_mae=0.0145 at Epoch 50 (logs/train.log) under torch==2.3.1 and numpy==1.26.4 (requirements.txt).",
        "parameter_table": [
            {"name": "lr", "value": "0.0003", "unit": "dimensionless", "target": "optimizer", "source_file": "configs/train.yaml"},
            {"name": "batch_size", "value": "32", "unit": "samples", "target": "dataloader", "source_file": "configs/train.yaml"},
            {"name": "epochs", "value": "50", "unit": "epochs", "target": "training loop", "source_file": "configs/train.yaml"},
            {"name": "seed", "value": "42", "unit": "integer", "target": "PRNG", "source_file": "configs/train.yaml"},
        ],
        "reproducibility_checklist": {
            "dependencies": ["torch==2.3.1", "numpy==1.26.4"],
            "seed": "42",
            "data_split": "train 80% / val 10% / test 10%",
            "missing_for_author": ["GPU hardware model", "baseline run command"],
        },
        "limitations": ["Single seed=42 run only; cross-seed variance unreported in logs/train.log."],
        "author_confirmation_needed": ["Confirm GPU hardware model and baseline comparison configuration."],
        "uncertainty": [{"item": "GPU hardware model", "reason": "Not present in configs/train.yaml or logs/train.log"}],
        "change_log": ["Extracted experiment facts via methods_auditor.py.", "Audited parameter consistency against configs & logs (0 errors)."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_methods_draft(skill_path, facts_path=facts_path, case_path=inp / "case.json")

    # Regression: cross-file param isolation (baseline.yaml lr=0.01 vs train.yaml lr=0.0003) and word-boundary prose check
    (inp / "configs" / "baseline.yaml").write_text("lr: 0.01\n", encoding="utf-8")
    facts2 = extract_experiment_facts(inp)
    facts2_path = c1 / "work" / "facts2.json"
    facts2_path.write_text(json.dumps(facts2, ensure_ascii=False, indent=2), encoding="utf-8")
    col_path = c1 / "work" / "col_tmp.json"
    col_path.write_text(json.dumps({
        "case_id": "methods-sim-01",
        "status": "success",
        "methods_section_text": "We already tested lr=0.0003.",
        "experiments_section_text": "Done.",
        "parameter_table": [{"name": "lr", "value": "0.0003", "source_file": "configs/train.yaml"}],
        "reproducibility_checklist": {"seed": "42"},
        "limitations": ["Single seed"],
        "author_confirmation_needed": [],
        "uncertainty": [],
        "change_log": ["Regression test"],
    }), encoding="utf-8")
    col_audit = audit_methods_draft(col_path, facts_path=facts2_path, case_path=inp / "case.json")
    col_path.unlink(missing_ok=True)
    facts2_path.unlink(missing_ok=True)
    (inp / "configs" / "baseline.yaml").unlink(missing_ok=True)
    reg_ok = col_audit["valid"] and col_audit["error_count"] == 0 and col_audit["warning_count"] == 0

    passed = (
        len(facts["parameters"]) >= 4
        and len(facts["seeds"]) >= 1
        and len(facts["metrics_observed"]) >= 1
        and (not base_audit["valid"])
        and base_audit["error_count"] >= 3
        and reg_ok
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
    )
    summary = {
        "facts_summary": {"params": len(facts["parameters"]), "seeds": len(facts["seeds"]), "metrics": len(facts["metrics_observed"])},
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
