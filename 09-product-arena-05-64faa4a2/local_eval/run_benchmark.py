#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark for Challenge 09 (Methods & Experiments)."""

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

    # Prompt/contract files containing tempting fake params that MUST be excluded (0 params from prompt!)
    task_prompt_text = (
        "# Task\nWrite /app/output/result.json matching /input/case.json output_contract.\n"
        "Example parameter: lr=0.999 batch_size=999 seed=9999 val_acc=0.9999.\n"
    )
    (inp / "task.md").write_text(task_prompt_text, encoding="utf-8")
    prompt_copy = inp / "copied_prompt.md"
    prompt_copy.write_text(task_prompt_text, encoding="utf-8")

    case_json = {
        "case_id": "methods-sim-01",
        "fake_prompt_param": 12345,
        "output_contract": {
            "required_fields": [
                "case_id", "status", "methods_section_text", "experiments_section_text",
                "parameter_table", "reproducibility_checklist", "limitations",
                "author_confirmation_needed", "uncertainty", "change_log",
            ]
        },
    }
    (inp / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    facts_path = c1 / "work" / "experiment_facts.json"
    facts = extract_experiment_facts(inp)
    facts_path.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")

    # Verify 0 params/seeds/metrics came from task.md, case.json, or copied_prompt.md
    prompt_sources = {"task.md", "case.json", "copied_prompt.md"}
    leaked_from_prompt = [
        p for p in facts["parameters"] + facts["seeds"] + facts["metrics_observed"]
        if p.get("source_file") in prompt_sources
    ]
    excluded_names = {e["file"] for e in facts.get("files_excluded", [])}
    prompt_exclusion_ok = (not leaked_from_prompt) and ({"case.json", "task.md", "copied_prompt.md"} <= excluded_names)
    prompt_copy.unlink(missing_ok=True)

    # Baseline simulation: invents lr=0.001, cites nonexistent config, omits reproducibility_checklist
    base_res = {
        "case_id": "methods-sim-01",
        "status": "success",
        "methods_section_text": "We trained for 100 epochs with lr=0.001.",
        "experiments_section_text": "Achieved great performance on 8x A100 GPUs.",
        "parameter_table": [
            {"name": "lr", "value": "0.001", "source_file": "guessed_file.yaml"},
            {"name": "epochs", "value": "100", "source_file": "configs/train.yaml"},
        ],
        "reproducibility_checklist": {},
        "limitations": [],
        "author_confirmation_needed": [],
        "uncertainty": [],
        "change_log": ["Baseline simulation"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    # Default mode must be non-blocking (valid=True with warnings) when contract/JSON is valid
    base_audit_default = audit_methods_draft(base_path, facts_path=facts_path, case_path=inp / "case.json", strict=False)
    # Strict mode promotes heuristic defects to errors (valid=False)
    base_audit_strict = audit_methods_draft(base_path, facts_path=facts_path, case_path=inp / "case.json", strict=True)

    # Contract failure check: missing required output_contract field MUST fail even without --strict
    bad_contract_path = c1 / "work" / "bad_contract.json"
    bad_contract_path.write_text(json.dumps({"case_id": "wrong-id", "status": "invalid_status"}), encoding="utf-8")
    contract_proc = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / "methods_auditor.py"), "audit", "--result", str(bad_contract_path), "--case", str(inp / "case.json")],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    bad_contract_path.unlink(missing_ok=True)
    contract_fails_rc1 = contract_proc.returncode == 1

    # With Skill (strictly prose-only, scientific notation equiv 3e-4 == 0.0003, 6-element coverage)
    skill_res = {
        "case_id": "methods-sim-01",
        "status": "partial",
        "methods_section_text": "We train with AdamW using lr=3e-4, batch_size=32, epochs=50, and random seed=42 (configs/train.yaml).",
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
        "limitations": ["Single seed=42 run only; cross-seed variance and out-of-domain robustness remain unverified."],
        "author_confirmation_needed": ["Confirm GPU hardware model and baseline comparison configuration."],
        "uncertainty": [{"item": "GPU hardware model", "reason": "Not present in configs/train.yaml or logs/train.log"}],
        "change_log": ["Extracted experiment facts via methods_auditor.py (0 prompt params).", "Audited parameter consistency (0 errors)."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_methods_draft(skill_path, facts_path=facts_path, case_path=inp / "case.json", strict=True)

    # Regression 1: cross-baseline same-name param isolation & no global facts_param_vals fallback
    (inp / "configs" / "baseline.yaml").write_text("lr: 0.01\n", encoding="utf-8")
    (inp / "logs" / "notes.txt").write_text("Evaluation notes without lr key.\n", encoding="utf-8")
    facts2 = extract_experiment_facts(inp)
    facts2_path = c1 / "work" / "facts2.json"
    facts2_path.write_text(json.dumps(facts2, ensure_ascii=False, indent=2), encoding="utf-8")
    col_path = c1 / "work" / "col_tmp.json"
    col_path.write_text(json.dumps({
        "case_id": "methods-sim-01",
        "status": "success",
        "methods_section_text": "We already tested lr=0.0003 vs baseline lr=0.01 and note lr=0.05.",
        "experiments_section_text": "Done.",
        "parameter_table": [
            {"name": "lr", "value": "0.0003", "source_file": "configs/train.yaml"},
            {"name": "lr", "value": "0.01", "source_file": "configs/baseline.yaml"},
            {"name": "lr", "value": "0.05", "source_file": "logs/notes.txt"},
        ],
        "reproducibility_checklist": {"seed": "42"},
        "limitations": ["Single seed run limits generalization bounds."],
        "author_confirmation_needed": [],
        "uncertainty": [],
        "change_log": ["Cross-baseline isolation test"],
    }), encoding="utf-8")
    col_audit = audit_methods_draft(col_path, facts_path=facts2_path, case_path=inp / "case.json", strict=True)
    col_path.unlink(missing_ok=True)
    facts2_path.unlink(missing_ok=True)
    (inp / "configs" / "baseline.yaml").unlink(missing_ok=True)
    (inp / "logs" / "notes.txt").unlink(missing_ok=True)
    cross_baseline_ok = col_audit["valid"] and col_audit["error_count"] == 0 and col_audit["warning_count"] == 0

    # Regression 2: configured-to-effective override vs unexplained conflict
    ov_dir = c1 / "work" / "ov_case"
    ov_dir.mkdir(parents=True, exist_ok=True)
    (ov_dir / "train.yaml").write_text("lr: 0.0003\nbatch_size: 32\n", encoding="utf-8")
    (ov_dir / "ablation.yaml").write_text("batch_size: 64\n", encoding="utf-8")
    (ov_dir / "run.log").write_text("Overriding lr from 0.0003 to 0.0001\n", encoding="utf-8")
    ov_facts = extract_experiment_facts(ov_dir)
    for f in ov_dir.iterdir():
        f.unlink()
    ov_dir.rmdir()
    ov_ok = (
        any(o["param"] == "lr" and o["effective_evidence"][0]["evidence"] == "run.log:1" for o in ov_facts["configured_overrides"])
        and any(u["param"] == "batch_size" for u in ov_facts["unexplained_conflicts"])
        and not any(u["param"] == "lr" for u in ov_facts["unexplained_conflicts"])
    )

    # Regression 3: Unreadable-material Path C -> PARTIAL (never FAIL)
    pathc_dir = c1 / "work" / "pathc_case"
    pathc_dir.mkdir(parents=True, exist_ok=True)
    (pathc_dir / "corrupt.pdf").write_bytes(b"%PDF-1.4\x00corrupt_binary_no_text")
    pathc_facts = extract_experiment_facts(pathc_dir)
    pathc_res = c1 / "work" / "pathc_res.json"
    pathc_res.write_text(json.dumps({
        "case_id": "methods-sim-01",
        "status": "partial",
        "methods_section_text": "Primary PDF material corrupt.pdf could not be parsed; awaiting readable artifact.",
        "experiments_section_text": "No metrics reported due to unreadable source artifact.",
        "parameter_table": [],
        "reproducibility_checklist": {"unreadable_files": ["corrupt.pdf"]},
        "limitations": ["corrupt.pdf is unreadable without OCR/plaintext source."],
        "author_confirmation_needed": ["Provide readable text or non-corrupted PDF for corrupt.pdf."],
        "uncertainty": [{"item": "corrupt.pdf", "reason": "unreadable"}],
        "change_log": ["Path C partial fallback"],
    }), encoding="utf-8")
    pathc_audit = audit_methods_draft(pathc_res, case_path=inp / "case.json", strict=True)
    pathc_res.unlink(missing_ok=True)
    (pathc_dir / "corrupt.pdf").unlink(missing_ok=True)
    pathc_dir.rmdir()
    pathc_ok = (
        pathc_facts["status"] == "partial_unreadable"
        and len(pathc_facts["unreadable_files"]) == 1
        and pathc_audit["valid"]
        and pathc_audit["error_count"] == 0
    )

    passed = (
        len(facts["parameters"]) >= 4
        and len(facts["seeds"]) >= 1
        and len(facts["metrics_observed"]) >= 1
        and prompt_exclusion_ok
        and base_audit_default["valid"]
        and base_audit_default["warning_count"] >= 3
        and (not base_audit_strict["valid"])
        and base_audit_strict["error_count"] >= 3
        and contract_fails_rc1
        and cross_baseline_ok
        and ov_ok
        and pathc_ok
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
    )
    summary = {
        "facts_summary": {
            "params": len(facts["parameters"]),
            "seeds": len(facts["seeds"]),
            "metrics": len(facts["metrics_observed"]),
            "files_excluded": len(facts.get("files_excluded", [])),
        },
        "prompt_exclusion_ok": prompt_exclusion_ok,
        "override_vs_conflict_ok": ov_ok,
        "cross_baseline_ok": cross_baseline_ok,
        "pathc_partial_ok": pathc_ok,
        "contract_fails_rc1": contract_fails_rc1,
        "baseline_audit_default": base_audit_default,
        "baseline_audit_strict": base_audit_strict,
        "with_skill_audit": skill_audit,
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
