#!/usr/bin/env python3
"""Experiment Artifact Fact Extractor (configs, scripts, logs, requirements, PDFs)
and Methods & Experiments Consistency Auditor for Challenge 09 (product-arena-05-64faa4a2).

Key guarantees:
- Excludes task.md / case.json and prompt copies via filename blacklist + content fingerprint.
- Distinguishes logged configured-to-effective overrides (with file:line evidence) from unexplained conflicts.
- Cross-baseline same-name parameters are audited strictly within their cited source_file.
- Non-blocking audit: exits 1 ONLY on real contract/JSON failures unless --strict is passed.
"""

from __future__ import annotations

import argparse
import hashlib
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
METRIC_RE = re.compile(
    r"\b([A-Za-z0-9_-]*(?:accuracy|acc|f1|loss|rmse|mae|bleu|auc|rouge))\s*[:=]\s*([-+]?\d+(?:\.\d+)?%?)",
    re.I,
)
SPLIT_RE = re.compile(
    r"\b(train|val|valid|validation|test)\b[^.\n]{0,40}(\d+(?:\.\d+)?%|\d+\s*/\s*\d+|\d+\s+samples)",
    re.I,
)
INLINE_KV_RE = re.compile(
    r"\b(lr|learning_rate|batch_size|epochs?|seed|dropout|hidden_size|num_layers)\s*[:=]\s*([^\s,;)\]]+)",
    re.I,
)
OVERRIDE_FROM_TO_RE = re.compile(
    r"\boverrid(?:e|ing)\s+([A-Za-z_][A-Za-z0-9_.-]*)\s+(?:from\s+([^\s,;]+)\s+to\s+([^\s,;]+)|[:=]\s*([^\s,;]+))",
    re.I,
)
EFFECTIVE_KV_RE = re.compile(
    r"\b(?:effective|resolved|applied|final|cli[_\s-]*override)\s+(?:param\s+|config\s+)?([A-Za-z_][A-Za-z0-9_.-]*)\s*[:=]\s*([^\s,;)\]]+)",
    re.I,
)
META_GAIN_RE = re.compile(
    r"\b(before\s+vs\.?\s+after|skill\s+gain|baseline\s+vs\.?\s+with[- ]skill|improvement\s+summary)\b",
    re.I,
)
VAGUE_LIMIT_RE = re.compile(r"\b(future\s+work|more\s+experiments\s+needed|will\s+improve\s+later)\b", re.I)
NUMERIC_TOKEN_RE = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?")

VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
PROMPT_FILENAME_BLACKLIST = {
    "case.json",
    "task.md",
    "task_prompt.md",
    "prompt.md",
    "prompt.txt",
    "instructions.md",
    "eval_contract.json",
    "rubric.json",
}
ALLOWED_SUFS = {
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".py", ".sh",
    ".log", ".txt", ".md", ".csv", ".tsv", ".docx", ".pdf",
}
NON_MATERIAL_SOURCES = {"author_confirmation_needed", "unreported", "not_reported", "prose_only", ""}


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


def _text_fingerprint(text: str) -> str:
    norm = re.sub(r"\s+", " ", text).strip()
    return hashlib.sha256(norm.encode("utf-8", errors="replace")).hexdigest()


def _is_prompt_or_contract_file(
    fp: Path,
    raw_text: Optional[str] = None,
    prompt_hashes: Optional[set[str]] = None,
) -> Tuple[bool, str]:
    if fp.name.lower() in PROMPT_FILENAME_BLACKLIST:
        return True, "filename_blacklist"
    if raw_text is None:
        return False, ""
    if prompt_hashes and raw_text.strip() and _text_fingerprint(raw_text) in prompt_hashes:
        return True, "prompt_hash_match"
    if fp.suffix.lower() == ".json":
        try:
            obj = json.loads(raw_text)
            if isinstance(obj, dict) and (
                ("case_id" in obj and "output_contract" in obj)
                or ("output_contract" in obj and "task_prompt" in obj)
            ):
                return True, "json_contract_fingerprint"
        except Exception:
            pass
    if (
        re.search(r'"output_contract"|\boutput_contract\b', raw_text)
        and re.search(r'"case_id"|\bcase_id\b', raw_text)
    ) or (
        re.search(r"/app/output/result\.json", raw_text)
        and re.search(r"/input/case\.json|\btask\.md\b", raw_text)
    ):
        return True, "prompt_boilerplate_fingerprint"
    return False, ""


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


def _read_artifact_with_status(fp: Path) -> Tuple[str, Optional[str]]:
    suf = fp.suffix.lower()
    if suf == ".docx":
        try:
            with zipfile.ZipFile(fp) as zf:
                if "word/document.xml" not in zf.namelist():
                    return "", "corrupt_or_missing_document_xml"
                root = ET.fromstring(zf.read("word/document.xml"))
            text = "\n".join(
                "".join(t.text or "" for t in p.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
                for p in root.iter()
                if p.tag.rsplit("}", 1)[-1] == "p"
            )
            return (text, None) if text.strip() else ("", "empty_docx_text")
        except Exception as exc:
            return "", f"unreadable_docx: {exc}"
    if suf == ".pdf":
        has_fitz = importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None
        if has_fitz:
            try:
                try:
                    import pymupdf as fitz  # type: ignore
                except ImportError:
                    import fitz  # type: ignore
                doc = fitz.open(str(fp))
                if doc.is_encrypted and not doc.authenticate(""):
                    doc.close()
                    return "", "encrypted_pdf"
                txt = "\n".join(doc[i].get_text("text") for i in range(len(doc)))
                doc.close()
                return (txt, None) if txt.strip() else ("", "unreadable_or_scanned_pdf")
            except Exception as exc:
                return "", f"unreadable_pdf: {exc}"
        if shutil.which("pdftotext"):
            try:
                proc = subprocess.run(
                    ["pdftotext", "-enc", "UTF-8", str(fp), "-"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                )
                if proc.returncode == 0:
                    return (proc.stdout, None) if proc.stdout.strip() else ("", "unreadable_or_scanned_pdf")
                return "", f"pdftotext_failed_rc_{proc.returncode}"
            except Exception as exc:
                return "", f"unreadable_pdf: {exc}"
        return "", "no_pdf_extractor_available"
    try:
        raw_bytes = fp.read_bytes()
    except Exception as exc:
        return "", f"unreadable_file: {exc}"
    if b"\x00" in raw_bytes:
        return "", "binary_or_unreadable_file"
    return raw_bytes.decode("utf-8", errors="replace"), None


def _scan_single_file(
    fp: Path,
    rel: str,
    raw: str,
    parameters: List[Dict[str, Any]],
    seeds: List[Dict[str, Any]],
    metrics_observed: List[Dict[str, Any]],
    splits_observed: List[Dict[str, Any]],
    dependencies: List[Dict[str, str]],
    log_overrides: List[Dict[str, Any]],
) -> None:
    suf = fp.suffix.lower()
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
            for it in _flatten_dict(data):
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
                    if isinstance(it["value"], (int, float, str, bool)) and len(str(it["value"])) <= 120:
                        parameters.append({"name": it["name"], "value": it["value"], "source_file": rel, "line": None})
        except Exception:
            pass

    for lno, line in enumerate(raw.splitlines(), 1):
        if suf in (".yaml", ".yml", ".ini", ".cfg", ".toml"):
            m = KEY_VAL_RE.match(line)
            if m and not any(
                p["source_file"] == rel and (p["name"] == m.group(1) or p["name"].endswith("." + m.group(1)))
                for p in parameters
            ):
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

        if suf in (".log", ".txt", ".out"):
            for om in OVERRIDE_FROM_TO_RE.finditer(line):
                pname = om.group(1).split(".")[-1].lower()
                eff_val = (om.group(3) or om.group(4) or "").strip("'\"")
                cfg_val = om.group(2).strip("'\"") if om.group(2) else None
                if eff_val:
                    log_overrides.append({
                        "param": pname,
                        "configured_value": cfg_val,
                        "effective_value": eff_val,
                        "evidence": f"{rel}:{lno}",
                        "log_excerpt": line.strip()[:180],
                    })
                    if not any(
                        p["source_file"] == rel and p.get("line") == lno and p["name"].split(".")[-1].lower() == pname
                        for p in parameters
                    ):
                        parameters.append({"name": pname, "value": eff_val, "source_file": rel, "line": lno})
            for em in EFFECTIVE_KV_RE.finditer(line):
                pname = em.group(1).split(".")[-1].lower()
                eff_val = em.group(2).strip("'\"")
                log_overrides.append({
                    "param": pname,
                    "configured_value": None,
                    "effective_value": eff_val,
                    "evidence": f"{rel}:{lno}",
                    "log_excerpt": line.strip()[:180],
                })
                if not any(
                    p["source_file"] == rel and p.get("line") == lno and p["name"].split(".")[-1].lower() == pname
                    for p in parameters
                ):
                    parameters.append({"name": pname, "value": eff_val, "source_file": rel, "line": lno})

        for sm in SEED_RE.finditer(line):
            seeds.append({"seed": sm.group(1), "source_file": rel, "line": lno})
        if suf in (".log", ".txt", ".md", ".csv", ".tsv", ".docx", ".pdf", ".json"):
            for mm in METRIC_RE.finditer(line):
                metrics_observed.append({"metric": mm.group(1), "value": mm.group(2), "source_file": rel, "line": lno})
        for spm in SPLIT_RE.finditer(line):
            splits_observed.append({"snippet": spm.group(0).strip(), "source_file": rel, "line": lno})


def _partition_conflicts(
    parameters: List[Dict[str, Any]],
    log_overrides: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Separate log-evidenced configured-to-effective overrides from unexplained conflicts."""
    by_leaf: Dict[str, List[Dict[str, Any]]] = {}
    for p in parameters:
        leaf = p["name"].split(".")[-1].lower()
        by_leaf.setdefault(leaf, []).append(p)

    overrides_by_leaf: Dict[str, List[Dict[str, Any]]] = {}
    for ov in log_overrides:
        overrides_by_leaf.setdefault(ov["param"].lower(), []).append(ov)

    configured_overrides: List[Dict[str, Any]] = []
    unexplained_conflicts: List[Dict[str, Any]] = []

    for leaf, plist in by_leaf.items():
        distinct_vals: List[str] = []
        for p in plist:
            v = str(p["value"])
            if not any(_values_equivalent(v, dv) for dv in distinct_vals):
                distinct_vals.append(v)
        if len(distinct_vals) <= 1:
            continue

        ovs = overrides_by_leaf.get(leaf, [])
        explained = False
        if ovs:
            eff_vals = [ov["effective_value"] for ov in ovs]
            # Explained when every non-effective occurrence is either the logged configured_value
            # or an upstream config/script overridden by the logged effective value.
            if any(any(_values_equivalent(str(p["value"]), ev) for ev in eff_vals) for p in plist):
                configured_overrides.append({
                    "param": leaf,
                    "configured_occurrences": [
                        p for p in plist if not any(_values_equivalent(str(p["value"]), ev) for ev in eff_vals)
                    ],
                    "effective_evidence": ovs,
                })
                explained = True
        if not explained:
            unexplained_conflicts.append({
                "param": leaf,
                "occurrences": plist,
                "action_required": "Report both values with file:line citations in author_confirmation_needed; do not silently pick one.",
            })
    return configured_overrides, unexplained_conflicts


def extract_experiment_facts(input_path: Path) -> Dict[str, Any]:
    if not input_path.exists():
        return {"status": "missing_dir", "error": f"Path not found: {input_path}"}

    parameters: List[Dict[str, Any]] = []
    seeds: List[Dict[str, Any]] = []
    metrics_observed: List[Dict[str, Any]] = []
    splits_observed: List[Dict[str, Any]] = []
    dependencies: List[Dict[str, str]] = []
    log_overrides: List[Dict[str, Any]] = []
    files_scanned: List[str] = []
    files_excluded: List[Dict[str, str]] = []
    unreadable_files: List[Dict[str, str]] = []

    prompt_hashes: set[str] = set()
    if input_path.is_dir():
        for pname in ("task.md", "case.json"):
            pf = input_path / pname
            if pf.is_file():
                try:
                    prompt_hashes.add(_text_fingerprint(pf.read_text(encoding="utf-8", errors="replace")))
                except Exception:
                    pass

    candidates: List[Tuple[Path, str]] = []
    if input_path.is_file():
        candidates.append((input_path, input_path.name))
    else:
        for f in sorted(input_path.rglob("*")):
            if f.is_file():
                candidates.append((f, str(f.relative_to(input_path)).replace("\\", "/")))

    for fp, rel in candidates:
        excluded_early, reason_early = _is_prompt_or_contract_file(fp)
        if excluded_early:
            files_excluded.append({"file": rel, "reason": reason_early})
            continue
        if fp.suffix.lower() not in ALLOWED_SUFS:
            continue
        raw, err_reason = _read_artifact_with_status(fp)
        if err_reason is not None:
            unreadable_files.append({"file": rel, "reason": err_reason})
            continue
        excluded_fp, reason_fp = _is_prompt_or_contract_file(fp, raw_text=raw, prompt_hashes=prompt_hashes)
        if excluded_fp:
            files_excluded.append({"file": rel, "reason": reason_fp})
            continue
        files_scanned.append(rel)
        _scan_single_file(fp, rel, raw, parameters, seeds, metrics_observed, splits_observed, dependencies, log_overrides)

    configured_overrides, unexplained_conflicts = _partition_conflicts(parameters, log_overrides)

    if unreadable_files and not (parameters or metrics_observed or seeds):
        status = "partial_unreadable"
        coverage_mode = "unreadable_partial"
    elif not files_scanned and not unreadable_files:
        status = "empty_materials"
        coverage_mode = "empty"
    elif not metrics_observed and not parameters:
        status = "ok"
        coverage_mode = "prose_only_no_metrics"
    elif not metrics_observed:
        status = "ok"
        coverage_mode = "config_only_no_metrics"
    else:
        status = "ok"
        coverage_mode = "full"

    return {
        "status": status,
        "coverage_mode": coverage_mode,
        "files_scanned": files_scanned,
        "files_excluded": files_excluded,
        "unreadable_files": unreadable_files,
        "parameters": parameters,
        "seeds": seeds,
        "dependencies": dependencies,
        "metrics_observed": metrics_observed,
        "splits_observed": splits_observed,
        "configured_overrides": configured_overrides,
        "unexplained_conflicts": unexplained_conflicts,
        "parameter_conflicts": unexplained_conflicts,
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


def _prose_contains_equiv_value(prose: str, pval: str) -> bool:
    if re.search(r"(?<![A-Za-z0-9_.])" + re.escape(pval) + r"(?![A-Za-z0-9_])", prose):
        return True
    for tok in NUMERIC_TOKEN_RE.findall(prose):
        if _values_equivalent(tok, pval):
            return True
    return False


def audit_methods_draft(
    result_path: Path,
    facts_path: Optional[Path] = None,
    case_path: Optional[Path] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    def _heuristic(msg: str) -> None:
        if strict:
            errors.append(msg)
        else:
            warnings.append(msg)

    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Missing result file: {result_path}"], "warnings": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": []}
    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["Root JSON value must be an object."], "warnings": []}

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
        _heuristic("Missing honesty/uncertainty or author_confirmation_needed field.")

    facts_files: set[str] = set()
    facts_by_file_exact: Dict[Tuple[str, str], List[str]] = {}
    facts_by_file_leaf: Dict[Tuple[str, str], List[str]] = {}
    if facts_path and facts_path.is_file():
        fdata = json.loads(facts_path.read_text(encoding="utf-8"))
        facts_files = set(fdata.get("files_scanned", []))
        for p in fdata.get("parameters", []):
            pname_l = str(p["name"]).lower()
            leaf = pname_l.split(".")[-1]
            src = str(p.get("source_file", ""))
            facts_by_file_exact.setdefault((src, pname_l), []).append(str(p["value"]))
            facts_by_file_leaf.setdefault((src, leaf), []).append(str(p["value"]))

    is_partial = res.get("status") == "partial"
    ptable = res.get("parameter_table") or []
    if res.get("status") == "success" and (not isinstance(ptable, list) or not ptable):
        _heuristic("Missing non-empty 'parameter_table'.")

    methods_text = (
        str(res.get("methods_section_text") or res.get("methods") or "")
        + "\n"
        + str(res.get("experiments_section_text") or res.get("experiments") or "")
    )
    if META_GAIN_RE.search(methods_text):
        _heuristic("Main prose contains meta/before-after gain commentary; keep main deliverable prose-only.")

    mismatches: List[Dict[str, Any]] = []
    for row in ptable if isinstance(ptable, list) else []:
        if not isinstance(row, dict):
            continue
        pname = str(row.get("name", "")).strip()
        pval = str(row.get("value", "")).strip()
        psrc = str(row.get("source_file", "")).strip()
        if not pname or not pval or not psrc:
            _heuristic(f"parameter_table row missing name/value/source_file: {row}")
            continue
        if Path(psrc).name.lower() in PROMPT_FILENAME_BLACKLIST:
            _heuristic(f"Parameter {pname!r} cites excluded prompt/contract file {psrc!r} as material source.")
            continue
        if facts_files and psrc not in NON_MATERIAL_SOURCES and psrc not in facts_files:
            _heuristic(f"Parameter {pname!r} cites nonexistent source_file {psrc!r}.")
            continue

        # Scoped lookup strictly within cited source_file (never cross-baseline global leaf fallback)
        leaf = pname.split(".")[-1].lower()
        candidates = facts_by_file_exact.get((psrc, pname.lower())) or facts_by_file_leaf.get((psrc, leaf)) or []
        if candidates and pval not in ("unreported", "not_reported"):
            if not any(_values_equivalent(pval, cand) for cand in candidates):
                mismatches.append({
                    "param": pname,
                    "source_file": psrc,
                    "table_value": pval,
                    "config_value": candidates[0] if len(candidates) == 1 else candidates,
                })

        if methods_text and pval not in ("unreported", "not_reported", "") and re.search(r"\b" + re.escape(pname) + r"\b", methods_text):
            if not _prose_contains_equiv_value(methods_text, pval):
                warnings.append(f"Parameter {pname}={pval} appears in parameter_table but value {pval!r} is missing alongside {pname!r} in prose.")

    if mismatches:
        _heuristic(f"Parameter table mismatches against configs/logs: {mismatches}")

    repro = res.get("reproducibility_checklist") or {}
    if res.get("status") == "success" and not repro:
        _heuristic("Missing 'reproducibility_checklist'.")

    lims = res.get("limitations") or []
    if not lims and not res.get("author_confirmation_needed"):
        warnings.append("Missing concrete failure-scenario 'limitations' or 'author_confirmation_needed'.")
    elif isinstance(lims, list) and any(VAGUE_LIMIT_RE.search(str(x)) for x in lims):
        warnings.append("Limitations include generic 'future work' phrasing; specify concrete failure boundaries.")
    if is_partial and not res.get("author_confirmation_needed") and not res.get("uncertainty"):
        warnings.append("status='partial' should explicitly list missing items in 'author_confirmation_needed' or 'uncertainty'.")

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
    p_a.add_argument("--strict", action="store_true", help="Promote heuristic/consistency diagnostics to exit-1 errors.")

    args = parser.parse_args()
    if args.cmd == "extract":
        facts = extract_experiment_facts(args.input_dir)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({
            "status": facts["status"],
            "coverage_mode": facts.get("coverage_mode"),
            "files_scanned": len(facts.get("files_scanned", [])),
            "files_excluded": len(facts.get("files_excluded", [])),
            "unreadable_files": len(facts.get("unreadable_files", [])),
            "parameters": len(facts.get("parameters", [])),
            "seeds": len(facts.get("seeds", [])),
            "metrics_observed": len(facts.get("metrics_observed", [])),
            "configured_overrides": len(facts.get("configured_overrides", [])),
            "unexplained_conflicts": len(facts.get("unexplained_conflicts", [])),
        })
    else:
        rep = audit_methods_draft(args.result, facts_path=args.facts, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
