#!/usr/bin/env python3
"""Experiment Artifact Fact Extractor (configs, scripts, logs, requirements, PDFs, case.json/task.md)
and Methods & Experiments Consistency Auditor for Challenge 09 (product-arena-05-64faa4a2).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


KEY_VAL_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*[:=]\s*([^#\r\n]+?)\s*(?:#.*)?$")
CLI_FLAG_RE = re.compile(r"(?:^|\s)--([A-Za-z0-9_-]+)(?:\s*=|\s+)([^\s\\'\"`]+)")
PY_DEFAULT_RE = re.compile(r"add_argument\([^)]*--([A-Za-z0-9_-]+)[^)]*default\s*=\s*([^,\)]+)")
SEED_RE = re.compile(r"\b(?:seed|random_state|manual_seed)\s*[:=]\s*(\d+)", re.I)
METRIC_RE = re.compile(r"\b([A-Za-z0-9_-]*(?:accuracy|acc|f1|loss|rmse|mae|bleu|auc|rouge))\s*[:=]\s*([-+]?\d+(?:\.\d+)?%?)", re.I)
SPLIT_RE = re.compile(r"\b(train|val|valid|validation|test)\b[^.\n]{0,40}(\d+(?:\.\d+)?%|\d+\s*/\s*\d+|\d+\s+samples)", re.I)
INLINE_KV_RE = re.compile(r"\b(lr|learning_rate|batch_size|epochs?|seed|dropout|hidden_size|num_layers)\s*[:=]\s*([^\s,;)\]]+)", re.I)
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}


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


def _values_equivalent(v1: str, v2: str) -> bool:
    if v1 == v2:
        return True
    c1 = v1.replace(",", "").strip()
    c2 = v2.replace(",", "").strip()
    if c1.lower() == c2.lower():
        return True
    try:
        f1 = float(c1.rstrip("%"))
        f2 = float(c2.rstrip("%"))
        if c1.endswith("%") == c2.endswith("%"):
            return abs(f1 - f2) <= 1e-12 * max(1.0, abs(f1), abs(f2))
    except ValueError:
        pass
    return False


def _flatten_dict(obj: Any, prefix: str = "") -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            npref = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (dict, list)):
                items.extend(_flatten_dict(v, npref))
            else:
                items.append({"name": npref, "value": v})
    elif isinstance(obj, list):
        items.append({"name": prefix, "value": obj})
    return items


def _read_artifact_text(fp: Path) -> str:
    suf = fp.suffix.lower()
    if suf == ".docx":
        try:
            with zipfile.ZipFile(fp) as zf:
                root = ET.fromstring(zf.read("word/document.xml")) if "word/document.xml" in zf.namelist() else None
            return "\n".join(
                "".join(t.text or "" for t in p.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
                for p in root.iter()
                if p.tag.rsplit("}", 1)[-1] == "p"
            ) if root is not None else ""
        except Exception:
            return ""
    if suf == ".pdf":
        if importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None:
            try:
                try:
                    import pymupdf as fitz  # type: ignore
                except ImportError:
                    import fitz  # type: ignore
                doc = fitz.open(str(fp))
                if doc.is_encrypted and not doc.authenticate(""):
                    doc.close()
                    return ""
                txt = "\n".join(doc[i].get_text("text") for i in range(len(doc)))
                doc.close()
                return txt
            except Exception:
                pass
        if shutil.which("pdftotext"):
            try:
                proc = subprocess.run(["pdftotext", "-enc", "UTF-8", str(fp), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
                if proc.returncode == 0:
                    return proc.stdout
            except Exception:
                pass
        return ""
    return fp.read_text(encoding="utf-8", errors="replace")


def _scan_single_file(
    fp: Path,
    rel: str,
    parameters: List[Dict[str, Any]],
    seeds: List[Dict[str, Any]],
    metrics_observed: List[Dict[str, Any]],
    splits_observed: List[Dict[str, Any]],
    dependencies: List[Dict[str, str]],
    skip_json_top_keys: Optional[set[str]] = None,
) -> None:
    suf = fp.suffix.lower()
    raw = _read_artifact_text(fp)
    if not raw.strip():
        return

    if fp.name == "requirements.txt":
        for ln in raw.splitlines():
            s = ln.strip()
            if s and not s.startswith("#"):
                dependencies.append({"package": s, "source_file": rel})
        return

    if suf == ".json":
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and skip_json_top_keys:
                filtered = {k: v for k, v in data.items() if k not in skip_json_top_keys}
            else:
                filtered = data
            for it in _flatten_dict(filtered):
                if isinstance(it["value"], (int, float, str, bool)) and len(str(it["value"])) <= 120:
                    parameters.append({"name": it["name"], "value": it["value"], "source_file": rel, "line": None})
        except Exception:
            pass
    elif suf in (".yaml", ".yml") and importlib.util.find_spec("yaml") is not None:
        try:
            import yaml  # type: ignore
            data = yaml.safe_load(raw)
            if isinstance(data, dict):
                for it in _flatten_dict(data):
                    parameters.append({"name": it["name"], "value": it["value"], "source_file": rel, "line": None})
        except Exception:
            pass

    for lno, line in enumerate(raw.splitlines(), 1):
        if suf in (".yaml", ".yml", ".ini", ".cfg", ".toml"):
            m = KEY_VAL_RE.match(line)
            if m and not any(p["source_file"] == rel and (p["name"] == m.group(1) or p["name"].endswith("." + m.group(1))) for p in parameters):
                parameters.append({"name": m.group(1), "value": m.group(2).strip("'\""), "source_file": rel, "line": lno})
        elif suf == ".sh":
            for cm in CLI_FLAG_RE.finditer(line):
                parameters.append({"name": cm.group(1).replace("-", "_"), "value": cm.group(2), "source_file": rel, "line": lno})
        elif suf == ".py":
            for pm in PY_DEFAULT_RE.finditer(line):
                parameters.append({"name": pm.group(1).replace("-", "_"), "value": pm.group(2).strip("'\""), "source_file": rel, "line": lno})
            m = KEY_VAL_RE.match(line)
            if m and len(m.group(2).strip()) <= 40 and not m.group(2).strip().endswith("("):
                if any(k in m.group(1).lower() for k in ("lr", "rate", "batch", "epoch", "seed", "dim", "layers", "dropout")):
                    parameters.append({"name": m.group(1), "value": m.group(2).strip("'\""), "source_file": rel, "line": lno})
        else:
            for im in INLINE_KV_RE.finditer(line):
                parameters.append({"name": im.group(1).lower(), "value": im.group(2).strip("'\""), "source_file": rel, "line": lno})

        for sm in SEED_RE.finditer(line):
            seeds.append({"seed": sm.group(1), "source_file": rel, "line": lno})
        if suf in (".log", ".txt", ".md", ".csv", ".tsv", ".docx", ".pdf", ".json"):
            for mm in METRIC_RE.finditer(line):
                metrics_observed.append({"metric": mm.group(1), "value": mm.group(2), "source_file": rel, "line": lno})
        for spm in SPLIT_RE.finditer(line):
            splits_observed.append({"snippet": spm.group(0).strip(), "source_file": rel, "line": lno})


def extract_experiment_facts(input_path: Path) -> Dict[str, Any]:
    if not input_path.exists():
        return {"status": "missing_dir", "error": f"Path not found: {input_path}"}

    parameters: List[Dict[str, Any]] = []
    seeds: List[Dict[str, Any]] = []
    metrics_observed: List[Dict[str, Any]] = []
    splits_observed: List[Dict[str, Any]] = []
    dependencies: List[Dict[str, str]] = []
    files_scanned: List[str] = []
    conflicts: List[Dict[str, Any]] = []

    allowed_sufs = (".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".py", ".sh", ".log", ".txt", ".md", ".csv", ".tsv", ".docx", ".pdf")
    if input_path.is_file():
        files_scanned.append(input_path.name)
        _scan_single_file(input_path, input_path.name, parameters, seeds, metrics_observed, splits_observed, dependencies)
    else:
        for f in sorted(input_path.rglob("*")):
            if not f.is_file() or f.name in ("case.json", "task.md"):
                continue
            rel = str(f.relative_to(input_path)).replace("\\", "/")
            if f.suffix.lower() not in allowed_sufs:
                continue
            files_scanned.append(rel)
            _scan_single_file(f, rel, parameters, seeds, metrics_observed, splits_observed, dependencies)

        # Also inspect case.json & task.md for embedded materials/parameters without polluting schema metadata
        task_f = input_path / "task.md"
        if task_f.is_file():
            files_scanned.append("task.md")
            _scan_single_file(task_f, "task.md", parameters, seeds, metrics_observed, splits_observed, dependencies)
        case_f = input_path / "case.json"
        if case_f.is_file():
            files_scanned.append("case.json")
            _scan_single_file(
                case_f,
                "case.json",
                parameters,
                seeds,
                metrics_observed,
                splits_observed,
                dependencies,
                skip_json_top_keys={"case_id", "output_contract", "schema_version"},
            )

    # Detect cross-file parameter conflicts
    by_leaf: Dict[str, List[Dict[str, Any]]] = {}
    for p in parameters:
        leaf = p["name"].split(".")[-1].lower()
        by_leaf.setdefault(leaf, []).append(p)
    for leaf, plist in by_leaf.items():
        vals = {str(p["value"]) for p in plist}
        if len(vals) > 1:
            conflicts.append({"param": leaf, "occurrences": plist})

    return {
        "status": "ok" if files_scanned else "empty_materials",
        "files_scanned": files_scanned,
        "parameters": parameters,
        "seeds": seeds,
        "dependencies": dependencies,
        "metrics_observed": metrics_observed,
        "splits_observed": splits_observed,
        "parameter_conflicts": conflicts,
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


def audit_methods_draft(
    result_path: Path,
    facts_path: Optional[Path] = None,
    case_path: Optional[Path] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "errors": [f"Missing result file: {result_path}"], "warnings": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": []}
    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "errors": ["Root JSON value must be an object."], "warnings": []}

    req_keys: List[str] = []
    if case_path and case_path.is_file():
        cdata = json.loads(case_path.read_text(encoding="utf-8"))
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: {res.get('case_id')!r}")
        req_keys = _extract_contract_keys(cdata)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations", "author_confirmation_needed")):
        if not req_keys or any(k in req_keys for k in ("uncertainty", "uncertainties", "limitations", "author_confirmation_needed")):
            errors.append("Missing honesty/uncertainty or author_confirmation_needed field.")
        else:
            warnings.append("Recommended adding an explicit 'uncertainty' or 'author_confirmation_needed' list.")

    default_struct_keys = {"parameter_table", "reproducibility_checklist", "methods_section_text", "experiments_section_text"}
    enforce_default_schema = strict or (not req_keys) or bool(set(req_keys) & default_struct_keys)

    facts_files: set[str] = set()
    facts_by_file_leaf: Dict[Tuple[str, str], str] = {}
    facts_param_vals: Dict[str, str] = {}
    if facts_path and facts_path.is_file():
        fdata = json.loads(facts_path.read_text(encoding="utf-8"))
        facts_files = set(fdata.get("files_scanned", []))
        for p in fdata.get("parameters", []):
            leaf = p["name"].split(".")[-1].lower()
            src = str(p.get("source_file", ""))
            facts_by_file_leaf[(src, leaf)] = str(p["value"])
            facts_by_file_leaf[(src, p["name"].lower())] = str(p["value"])
            facts_param_vals.setdefault(leaf, str(p["value"]))

    ptable = res.get("parameter_table") or []
    if res.get("status") == "success" and (not isinstance(ptable, list) or not ptable):
        if enforce_default_schema:
            errors.append("Missing non-empty 'parameter_table'.")
        else:
            warnings.append("No 'parameter_table' field provided (ok under custom output_contract).")

    methods_text = str(res.get("methods_section_text") or res.get("methods") or "") + "\n" + str(res.get("experiments_section_text") or res.get("experiments") or "")
    mismatches: List[Dict[str, Any]] = []
    for row in ptable if isinstance(ptable, list) else []:
        if not isinstance(row, dict):
            continue
        pname = str(row.get("name", "")).strip()
        pval = str(row.get("value", "")).strip()
        psrc = str(row.get("source_file", "")).strip()
        if not pname or not pval or not psrc:
            errors.append(f"parameter_table row missing name/value/source_file: {row}")
            continue
        if facts_files and psrc not in ("author_confirmation_needed", "unreported", "case.json", "task.md") and psrc not in facts_files:
            errors.append(f"Parameter {pname!r} cites nonexistent source_file {psrc!r}.")
        leaf = pname.split(".")[-1].lower()
        expected_val = facts_by_file_leaf.get((psrc, pname.lower())) or facts_by_file_leaf.get((psrc, leaf)) or facts_param_vals.get(leaf)
        if expected_val is not None and not _values_equivalent(pval, expected_val) and pval != "unreported":
            mismatches.append({"param": pname, "source_file": psrc, "table_value": pval, "config_value": expected_val})
        if methods_text and pval not in ("unreported", "") and re.search(r"\b" + re.escape(pname) + r"\b", methods_text):
            if not re.search(r"(?<![A-Za-z0-9_.])" + re.escape(pval) + r"(?![A-Za-z0-9_])", methods_text):
                warnings.append(f"Parameter {pname}={pval} appears in parameter_table but value {pval!r} is missing alongside {pname!r} in prose.")

    if mismatches:
        errors.append(f"Parameter table mismatches against configs/logs: {mismatches}")

    repro = res.get("reproducibility_checklist") or {}
    if res.get("status") == "success" and not repro:
        if enforce_default_schema:
            errors.append("Missing 'reproducibility_checklist'.")
        else:
            warnings.append("Recommended adding 'reproducibility_checklist' summary.")
    if not res.get("limitations") and not res.get("author_confirmation_needed"):
        warnings.append("Missing concrete failure-scenario 'limitations' or 'author_confirmation_needed'.")

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "parameter_rows_checked": len(ptable) if isinstance(ptable, list) else 0,
        "parameter_mismatches": mismatches,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract experiment facts and audit Methods & Experiments chapters.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_e = sub.add_parser("extract")
    p_e.add_argument("input_dir", type=Path)
    p_e.add_argument("--out", type=Path, required=True)

    p_a = sub.add_parser("audit")
    p_a.add_argument("--result", type=Path, required=True)
    p_a.add_argument("--facts", type=Path, default=None)
    p_a.add_argument("--case", type=Path, default=None)
    p_a.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")

    args = parser.parse_args()
    if args.cmd == "extract":
        facts = extract_experiment_facts(args.input_dir)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({
            "status": facts["status"],
            "files_scanned": len(facts.get("files_scanned", [])),
            "parameters": len(facts.get("parameters", [])),
            "seeds": len(facts.get("seeds", [])),
            "metrics_observed": len(facts.get("metrics_observed", [])),
            "conflicts": len(facts.get("parameter_conflicts", [])),
        })
    else:
        rep = audit_methods_draft(args.result, facts_path=args.facts, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
