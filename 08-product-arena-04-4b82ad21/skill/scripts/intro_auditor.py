#!/usr/bin/env python3
"""Literature grouping index builder & Introduction / Related Work groundedness auditor
for Challenge 08 (Writing the Introduction and Related Work / product-arena-04-4b82ad21).

Features:
1. Multi-format corpus ingestion (.json, .bib, .md, .txt, .tex, .docx, .pdf) + fallback to case.json / task.md
2. Four-part structure check (background, grouped_related_work, research_gaps, contributions)
3. Non-blocking custom output_contract awareness (strict errors only on contract violations / --strict)
4. Safe citation extraction avoiding false positives on [0, 1], [Table 1], [Fig. 2], footnotes, etc.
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
from typing import Any, Dict, List, Optional


CITE_KEY_RE = re.compile(r"(?:\[([A-Za-z0-9_.:-]+(?:\s*,\s*[A-Za-z0-9_.:-]+)*)\]|\\cite[tp]?\{([^}]+)\})")
AUTHOR_YEAR_RE = re.compile(r"\(([A-Z][A-Za-z'-]+(?:\s+et\s+al\.)?(?:\s*(?:&|and)\s*[A-Z][A-Za-z'-]+)?),\s*((?:19|20)\d{2}[a-z]?)\)")
EMPTY_CLICHE_RE = re.compile(
    r"\b(in\s+recent\s+years|has\s+attracted\s+wide(?:spread)?\s+attention|with\s+the\s+rapid\s+development|plays?\s+an?\s+important\s+role)\b|(近年来|引起了广泛关注|随着.*快速发展)",
    re.I,
)
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
NON_CITE_PREFIX_RE = re.compile(r"^(?:Table|Tab\.|Fig\.|Figure|Eq\.|Equation|Sec\.|Section|Alg\.|Algorithm|Appendix|Note)\b", re.I)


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


def _extract_text_file(fp: Path) -> str:
    suf = fp.suffix.lower()
    if suf == ".docx":
        try:
            with zipfile.ZipFile(fp) as zf:
                if "word/document.xml" not in zf.namelist():
                    return ""
                root = ET.fromstring(zf.read("word/document.xml"))
            return "\n".join(
                "".join(t.text or "" for t in p.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
                for p in root.iter()
                if p.tag.rsplit("}", 1)[-1] == "p"
            )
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
                out = "\n".join(doc[i].get_text("text") for i in range(len(doc)))
                doc.close()
                return out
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


def _extract_refs_and_evidence_from_text(txt: str, src_name: str, existing_papers: List[Any], existing_own: List[Any]) -> None:
    # 1. BibTeX blocks inside markdown/txt/tex
    for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,", txt):
        key = m.group(1).strip()
        if not any(isinstance(p, dict) and (p.get("ref_id") == key or p.get("key") == key) for p in existing_papers):
            existing_papers.append({"ref_id": key, "title": key, "source_file": src_name})
    # 2. Markdown / numbered reference lines like "[R1] ...", "[1] ...", "- R1: ..."
    for ln in txt.splitlines():
        s = ln.strip()
        m_ev = re.match(r"^(?:[-*]\s*)?(?:\[?(E\d+|EV\d+|evidence_\d+)\]?)\s*[:：.\-]?\s+(.{6,})$", s, re.I)
        if m_ev:
            eid = m_ev.group(1).strip()
            if not any(isinstance(e, dict) and (e.get("evidence_id") == eid or e.get("id") == eid) for e in existing_own):
                existing_own.append({"evidence_id": eid, "description": m_ev.group(2).strip(), "source_file": src_name})
            continue
        m_ref = re.match(r"^(?:[-*]\s*)?(?:\[([A-Za-z0-9_.:-]+)\]|([R]\d+|ref_\d+))\s*[:：.\-]?\s+(.{8,})$", s)
        if m_ref:
            rid = (m_ref.group(1) or m_ref.group(2) or "").strip()
            body = m_ref.group(3).strip()
            if rid and not NON_CITE_PREFIX_RE.match(rid):
                if not any(isinstance(p, dict) and (p.get("ref_id") == rid or p.get("id") == rid) for p in existing_papers):
                    ym = re.search(r"\b((?:19|20)\d{2}[a-z]?)\b", body)
                    existing_papers.append({
                        "ref_id": rid,
                        "title": body[:180],
                        "year": ym.group(1) if ym else "unreported",
                        "source_file": src_name,
                    })


def _pull_json_payload(data: Any, papers: List[Any], own_work: List[Any]) -> None:
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                papers.append(item)
    elif isinstance(data, dict):
        for k in ("literature", "references", "papers", "citations", "related_papers", "bibliography"):
            val = data.get(k)
            if isinstance(val, list):
                papers.extend(val)
        for k in ("own_work", "manuscript_evidence", "evidence", "results", "contributions_source", "experiments"):
            val = data.get(k)
            if isinstance(val, list):
                own_work.extend(val)
            elif isinstance(val, dict) and val:
                own_work.append(val)
        # Fallback if text blobs live inside case.json (e.g. prompt / background / notes / materials)
        for tk in ("materials", "context", "notes", "summary", "manuscript", "draft", "prompt"):
            tv = data.get(tk)
            if isinstance(tv, str) and len(tv) > 20:
                _extract_refs_and_evidence_from_text(tv, "case.json", papers, own_work)
            elif isinstance(tv, dict):
                _pull_json_payload(tv, papers, own_work)


def _load_material_payload(input_path: Path) -> Dict[str, Any]:
    papers: List[Any] = []
    own_work: List[Any] = []
    files_scanned: List[str] = []

    if input_path.is_dir():
        for jf in sorted(input_path.rglob("*.json")):
            if jf.name == "case.json":
                continue
            try:
                d = json.loads(jf.read_text(encoding="utf-8", errors="replace"))
                _pull_json_payload(d, papers, own_work)
                files_scanned.append(str(jf.relative_to(input_path)).replace("\\", "/"))
            except Exception:
                pass
        for fp in sorted(input_path.rglob("*")):
            if not fp.is_file() or fp.name in ("case.json", "task.md"):
                continue
            suf = fp.suffix.lower()
            if suf in (".bib", ".md", ".txt", ".tex", ".docx", ".pdf"):
                txt = _extract_text_file(fp)
                if txt.strip():
                    rel = str(fp.relative_to(input_path)).replace("\\", "/")
                    files_scanned.append(rel)
                    _extract_refs_and_evidence_from_text(txt, rel, papers, own_work)

        # Fallback: extract materials embedded inside case.json / task.md when standalone files yield nothing or are partial
        case_f = input_path / "case.json"
        if case_f.is_file() and (not papers or not own_work):
            try:
                cdata = json.loads(case_f.read_text(encoding="utf-8", errors="replace"))
                _pull_json_payload(cdata, papers, own_work)
                files_scanned.append("case.json")
            except Exception:
                pass
        task_f = input_path / "task.md"
        if task_f.is_file() and (not papers or not own_work):
            txt = task_f.read_text(encoding="utf-8", errors="replace")
            _extract_refs_and_evidence_from_text(txt, "task.md", papers, own_work)
            files_scanned.append("task.md")
        return {"literature": papers, "own_work": own_work, "files_scanned": sorted(set(files_scanned))}

    suf = input_path.suffix.lower()
    files_scanned.append(input_path.name)
    if suf == ".json":
        try:
            data = json.loads(input_path.read_text(encoding="utf-8", errors="replace"))
            _pull_json_payload(data, papers, own_work)
        except Exception:
            pass
    else:
        txt = _extract_text_file(input_path)
        _extract_refs_and_evidence_from_text(txt, input_path.name, papers, own_work)
    return {"literature": papers, "own_work": own_work, "files_scanned": files_scanned}


def index_materials(input_path: Path) -> Dict[str, Any]:
    if not input_path.exists():
        return {"status": "missing_file", "error": f"Path not found: {input_path}"}
    payload = _load_material_payload(input_path)
    papers = payload["literature"]
    own_work = payload["own_work"]

    lit_index: Dict[str, Dict[str, Any]] = {}
    for idx, p in enumerate(papers, 1):
        if isinstance(p, dict):
            pid = str(p.get("ref_id") or p.get("key") or p.get("id") or f"R{idx}")
            lit_index[pid] = {
                "ref_id": pid,
                "authors": p.get("authors", "unreported"),
                "year": p.get("year", "unreported"),
                "title": p.get("title", ""),
                "route_hint": p.get("method_route") or p.get("category") or "",
                "limitation": p.get("limitation") or "",
            }

    own_ids = []
    for idx, item in enumerate(own_work, 1):
        if isinstance(item, dict):
            oid = str(item.get("evidence_id") or item.get("id") or f"E{idx}")
            if oid not in own_ids:
                own_ids.append(oid)

    return {
        "status": "ok" if lit_index else "empty_literature",
        "source_file": str(input_path),
        "files_scanned": payload.get("files_scanned", []),
        "literature_count": len(lit_index),
        "own_evidence_count": len(own_ids),
        "literature_ids": sorted(lit_index.keys()),
        "own_evidence_ids": own_ids,
        "literature": lit_index,
        "own_work": own_work,
    }


def _is_plausible_citation_token(tok: str, valid_refs: set[str]) -> bool:
    if tok in valid_refs:
        return True
    if not tok or len(tok) > 48:
        return False
    if NON_CITE_PREFIX_RE.match(tok):
        return False
    if tok.isdigit():
        n = int(tok)
        if n <= 0 or (1900 <= n <= 2100) or n > 500:
            return False
        return True
    # Pure decimal / negative / single lower letter like [a], [0.5], [x] -> likely math/list marker
    if re.match(r"^[-+]?\d+(?:\.\d+)?$", tok) or (len(tok) == 1 and tok.islower()):
        return False
    # Accept cite-like keys such as R1, R99, smith2024, Chen_2023, 1-3 -> keep R99!
    return bool(re.match(r"^(?:[A-Za-z][A-Za-z0-9_.:-]*|\d{1,3})$", tok))


def audit_intro_related(
    result_path: Path,
    material_index_path: Optional[Path] = None,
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
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations", "human_review_list")):
        if not req_keys or any(k in req_keys for k in ("uncertainty", "uncertainties", "limitations")):
            errors.append("Missing honesty/uncertainty field.")
        else:
            warnings.append("Recommended adding an explicit 'uncertainty' or 'limitations' list.")

    # Detect whether case.json uses our default schema or a custom container output_contract
    default_struct_keys = {"introduction_text", "related_work_text", "related_work_groups", "research_gaps", "contributions"}
    enforce_default_schema = strict or (not req_keys) or bool(set(req_keys) & default_struct_keys)

    valid_refs: set[str] = set()
    valid_own: set[str] = set()
    if material_index_path and material_index_path.is_file():
        midx = json.loads(material_index_path.read_text(encoding="utf-8"))
        valid_refs = set(midx.get("literature_ids", []))
        valid_own = set(midx.get("own_evidence_ids", []))

    intro_text = str(res.get("introduction_text") or res.get("introduction") or "").strip()
    related_text = str(res.get("related_work_text") or res.get("related_work") or "").strip()
    groups = res.get("related_work_groups") or res.get("literature_groups") or res.get("method_groups") or []
    gaps = res.get("research_gaps") or res.get("gaps") or []
    contribs = res.get("contributions") or res.get("claimed_contributions") or []

    def _diag(msg: str, hard: bool) -> None:
        if hard:
            errors.append(msg)
        else:
            warnings.append(msg)

    if res.get("status") == "success":
        if not intro_text or not related_text:
            _diag("Missing non-empty 'introduction_text' or 'related_work_text'.", enforce_default_schema)
        if not isinstance(groups, list) or len(groups) < 2:
            _diag("Related work must organize literature into >=2 thematic/methodological comparison groups ('related_work_groups').", enforce_default_schema)
        if not isinstance(gaps, list) or not gaps:
            _diag("Missing 'research_gaps' derived from literature limitations.", enforce_default_schema)
        if not isinstance(contribs, list) or not contribs:
            _diag("Missing 'contributions' mapped to internal evidence.", enforce_default_schema)

    # Also inspect custom string values if default keys were not used
    if not intro_text and not related_text:
        combined_prose = "\n".join(str(v) for v in res.values() if isinstance(v, str))
    else:
        combined_prose = intro_text + "\n" + related_text

    cliches = EMPTY_CLICHE_RE.findall(combined_prose)
    if cliches:
        warnings.append(f"Found {len(cliches)} generic cliché opening phrase(s); replace with concrete domain problem framing.")

    cited_ids: set[str] = set()
    for m in CITE_KEY_RE.finditer(combined_prose):
        raw = m.group(1) or m.group(2) or ""
        # Skip multi-number math intervals/vectors like [0, 1], [-1, 1], [0.1, 0.9]
        parts = [t.strip() for t in re.split(r"\s*,\s*", raw) if t.strip()]
        is_math_num_list = (
            all(re.match(r"^[-+]?\d+(?:\.\d+)?$", p) for p in parts)
            and any(p == "0" or p.startswith("-") or "." in p for p in parts)
            and not any(p in valid_refs for p in parts)
        )
        if is_math_num_list:
            continue
        for tok in parts:
            if not _is_plausible_citation_token(tok, valid_refs):
                continue
            cited_ids.add(tok)
            if valid_refs and tok not in valid_refs:
                _diag(f"Fabricated or unknown citation {tok!r} not in provided literature index.", enforce_default_schema)

    for grp in groups if isinstance(groups, list) else []:
        if not isinstance(grp, dict):
            continue
        if not grp.get("comparison_dimensions") or not grp.get("shared_limitations"):
            warnings.append(f"Group {grp.get('group_name')!r} missing 'comparison_dimensions' or 'shared_limitations'.")
        for rid in (grp.get("ref_ids") or []):
            cited_ids.add(str(rid))
            if valid_refs and str(rid) not in valid_refs:
                _diag(f"Group {grp.get('group_name')!r} references unknown ref_id {rid!r}.", enforce_default_schema)

    for g in gaps if isinstance(gaps, list) else []:
        if isinstance(g, dict) and not (g.get("derived_from_refs") or g.get("evidence_refs")):
            _diag(f"Research gap {g.get('gap_id') or g.get('description', '')[:30]!r} lacks 'derived_from_refs'.", enforce_default_schema)

    for c in contribs if isinstance(contribs, list) else []:
        if not isinstance(c, dict):
            continue
        ev_refs = c.get("evidence_ids") or c.get("backed_by") or []
        if not ev_refs:
            _diag(f"Contribution {c.get('claim', '')[:40]!r} lacks internal 'evidence_ids' mapping.", enforce_default_schema)
        elif valid_own:
            for e in ev_refs:
                if str(e) not in valid_own:
                    _diag(f"Contribution references unknown internal evidence_id {e!r}.", enforce_default_schema)

    uncovered = sorted(valid_refs - cited_ids) if valid_refs else []
    if uncovered:
        warnings.append(f"Provided literature refs not cited in draft: {uncovered}")

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "cited_refs": sorted(cited_ids),
        "literature_coverage_ratio": round(len(cited_ids & valid_refs) / len(valid_refs), 4) if valid_refs else 1.0,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Index literature/evidence and audit Introduction & Related Work drafts.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_i = sub.add_parser("index")
    p_i.add_argument("input_file", type=Path)
    p_i.add_argument("--out", type=Path, required=True)

    p_a = sub.add_parser("audit")
    p_a.add_argument("--result", type=Path, required=True)
    p_a.add_argument("--index", type=Path, default=None)
    p_a.add_argument("--case", type=Path, default=None)
    p_a.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")

    args = parser.parse_args()
    if args.cmd == "index":
        res = index_materials(args.input_file)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({"status": res["status"], "literature_count": res["literature_count"], "own_evidence_count": res["own_evidence_count"]})
    else:
        rep = audit_intro_related(args.result, material_index_path=args.index, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
