#!/usr/bin/env python3
"""Literature grouping index builder & Introduction / Related Work groundedness auditor
for Challenge 08 (Writing the Introduction and Related Work / product-arena-04-4b82ad21).

Key guarantees:
- Excludes task.md / case.json and prompt copies via filename blacklist + content fingerprint.
- Preserves math intervals ([0, 1], [-1, 1]) and figure/table markers ([Table 1], [Fig. 2]).
- Enforces completeness grid (contributions NEVER empty; [AUTHOR CHECK] placeholder when unverified),
  explicit evidence_table mapping, and citation_check binding.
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


CITE_KEY_RE = re.compile(r"(?:\[([A-Za-z0-9_.:-]+(?:\s*,\s*[A-Za-z0-9_.:-]+)*)\]|\\cite[tp]?\{([^}]+)\})")
EMPTY_CLICHE_RE = re.compile(
    r"\b(in\s+recent\s+years|has\s+attracted\s+wide(?:spread)?\s+attention|with\s+the\s+rapid\s+development|plays?\s+an?\s+important\s+role)\b|(近年来|引起了广泛关注|随着.*快速发展)",
    re.I,
)
META_GAIN_RE = re.compile(
    r"\b(before\s+vs\.?\s+after|skill\s+gain|baseline\s+vs\.?\s+with[- ]skill|improvement\s+summary)\b",
    re.I,
)
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
NON_CITE_PREFIX_RE = re.compile(
    r"^(?:Table|Tab\.|Fig\.|Figure|Eq\.|Equation|Sec\.|Section|Alg\.|Algorithm|Appendix|Note)\b",
    re.I,
)
PLACEHOLDER_TOKENS = {"NEED_AUTHOR_CITATION", "AUTHOR_CHECK", "AUTHOR CHECK"}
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
ALLOWED_SUFS = {".json", ".bib", ".md", ".txt", ".tex", ".docx", ".pdf"}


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
                proc = subprocess.run(
                    ["pdftotext", "-enc", "UTF-8", str(fp), "-"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                )
                if proc.returncode == 0:
                    return proc.stdout
            except Exception:
                pass
        return ""
    return fp.read_text(encoding="utf-8", errors="replace")


def _extract_refs_and_evidence_from_text(
    txt: str,
    src_name: str,
    existing_papers: List[Any],
    existing_own: List[Any],
) -> None:
    for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,", txt):
        key = m.group(1).strip()
        if not any(isinstance(p, dict) and (p.get("ref_id") == key or p.get("key") == key) for p in existing_papers):
            existing_papers.append({"ref_id": key, "title": key, "source_file": src_name})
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


def _pull_json_payload(data: Any, src_name: str, papers: List[Any], own_work: List[Any]) -> None:
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                papers.append({**item, "source_file": item.get("source_file", src_name)})
    elif isinstance(data, dict):
        for k in ("literature", "references", "papers", "citations", "related_papers", "bibliography"):
            val = data.get(k)
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict):
                        papers.append({**item, "source_file": item.get("source_file", src_name)})
        for k in ("own_work", "manuscript_evidence", "evidence", "results", "contributions_source", "experiments"):
            val = data.get(k)
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict):
                        own_work.append({**item, "source_file": item.get("source_file", src_name)})
            elif isinstance(val, dict) and val:
                own_work.append({**val, "source_file": val.get("source_file", src_name)})
        for tk in ("materials", "context", "notes", "summary", "manuscript", "draft"):
            tv = data.get(tk)
            if isinstance(tv, str) and len(tv) > 20:
                _extract_refs_and_evidence_from_text(tv, src_name, papers, own_work)
            elif isinstance(tv, dict):
                _pull_json_payload(tv, src_name, papers, own_work)


def _load_material_payload(input_path: Path) -> Dict[str, Any]:
    papers: List[Any] = []
    own_work: List[Any] = []
    files_scanned: List[str] = []
    files_excluded: List[Dict[str, str]] = []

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
        for fp in sorted(input_path.rglob("*")):
            if fp.is_file():
                candidates.append((fp, str(fp.relative_to(input_path)).replace("\\", "/")))

    for fp, rel in candidates:
        excluded_early, reason_early = _is_prompt_or_contract_file(fp)
        if excluded_early:
            files_excluded.append({"file": rel, "reason": reason_early})
            continue
        suf = fp.suffix.lower()
        if suf not in ALLOWED_SUFS:
            continue
        raw = _extract_text_file(fp)
        if not raw.strip():
            continue
        excluded_fp, reason_fp = _is_prompt_or_contract_file(fp, raw_text=raw, prompt_hashes=prompt_hashes)
        if excluded_fp:
            files_excluded.append({"file": rel, "reason": reason_fp})
            continue
        files_scanned.append(rel)
        if suf == ".json":
            try:
                _pull_json_payload(json.loads(raw), rel, papers, own_work)
            except Exception:
                pass
        else:
            _extract_refs_and_evidence_from_text(raw, rel, papers, own_work)

    return {
        "literature": papers,
        "own_work": own_work,
        "files_scanned": sorted(set(files_scanned)),
        "files_excluded": files_excluded,
    }


def index_materials(input_path: Path) -> Dict[str, Any]:
    if not input_path.exists():
        return {"status": "missing_file", "error": f"Path not found: {input_path}"}
    payload = _load_material_payload(input_path)
    papers = payload["literature"]
    own_work = payload["own_work"]
    files_excluded = payload.get("files_excluded", [])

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
                "source_file": p.get("source_file", ""),
            }

    own_ids: List[str] = []
    for idx, item in enumerate(own_work, 1):
        if isinstance(item, dict):
            oid = str(item.get("evidence_id") or item.get("id") or f"E{idx}")
            if oid not in own_ids:
                own_ids.append(oid)

    if input_path.is_file() and files_excluded and not payload["files_scanned"]:
        status = "excluded_prompt_file"
    else:
        status = "ok" if lit_index else "empty_literature"

    return {
        "status": status,
        "source_file": str(input_path),
        "files_scanned": payload.get("files_scanned", []),
        "files_excluded": files_excluded,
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
    if not tok or len(tok) > 48 or tok in PLACEHOLDER_TOKENS:
        return False
    if NON_CITE_PREFIX_RE.match(tok):
        return False
    if tok.isdigit():
        n = int(tok)
        return not (n <= 0 or (1900 <= n <= 2100) or n > 500)
    if re.match(r"^[-+]?\d+(?:\.\d+)?$", tok) or (len(tok) == 1 and tok.islower()):
        return False
    return bool(re.match(r"^(?:[A-Za-z][A-Za-z0-9_.:-]*|\d{1,3})$", tok))


def _is_author_check_marker(val: Any) -> bool:
    s = str(val).strip()
    return "AUTHOR CHECK" in s.upper() or "AUTHOR_CHECK" in s.upper()


def audit_intro_related(
    result_path: Path,
    material_index_path: Optional[Path] = None,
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
        try:
            cdata = json.loads(case_path.read_text(encoding="utf-8"))
        except Exception as exc:
            return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid case.json: {exc}"], "warnings": []}
        if not isinstance(cdata, dict):
            return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["case.json root must be an object."], "warnings": []}
        if cdata.get("case_id") and res.get("case_id") != cdata["case_id"]:
            errors.append(f"case_id mismatch: {res.get('case_id')!r}")
        req_keys = _extract_contract_keys(cdata)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations", "human_review_list")):
        _heuristic("Missing honesty/uncertainty or limitations field.")

    valid_refs: set[str] = set()
    valid_own: set[str] = set()
    if material_index_path and material_index_path.is_file():
        try:
            midx = json.loads(material_index_path.read_text(encoding="utf-8"))
            if isinstance(midx, dict):
                valid_refs = set(midx.get("literature_ids", []))
                valid_own = set(midx.get("own_evidence_ids", []))
        except Exception:
            pass

    intro_text = str(res.get("introduction_text") or res.get("introduction") or "").strip()
    related_text = str(res.get("related_work_text") or res.get("related_work") or "").strip()
    groups = res.get("related_work_groups") or res.get("literature_groups") or res.get("method_groups") or []
    gaps = res.get("research_gaps") or res.get("gaps") or []
    contribs = res.get("contributions") or res.get("claimed_contributions") or []
    ev_table = res.get("evidence_table")
    cite_check_in = res.get("citation_check")

    if res.get("status") == "success":
        if not intro_text or not related_text:
            _heuristic("Missing non-empty 'introduction_text' or 'related_work_text'.")
        if not isinstance(groups, list) or len(groups) < 2:
            _heuristic("Related work must organize literature into >=2 thematic/methodological comparison groups ('related_work_groups').")
        if not isinstance(gaps, list) or not gaps:
            _heuristic("Missing 'research_gaps' derived from literature limitations.")

    # Completeness grid: contributions must NEVER be empty (use [AUTHOR CHECK] when empirical metrics are absent)
    if not isinstance(contribs, list) or not contribs:
        _heuristic("Completeness grid requires non-empty 'contributions' (use '[AUTHOR CHECK]' placeholder when empirical metrics are absent).")

    combined_prose = (intro_text + "\n" + related_text) if (intro_text or related_text) else "\n".join(
        str(v) for v in res.values() if isinstance(v, str)
    )

    if EMPTY_CLICHE_RE.findall(combined_prose):
        warnings.append("Found generic cliché opening phrase(s); replace with concrete domain problem framing.")
    if META_GAIN_RE.search(combined_prose):
        _heuristic("Main prose contains meta/before-after gain commentary; keep main deliverable prose-only.")

    cited_ids: set[str] = set()
    unknown_cites: set[str] = set()
    placeholders_found: set[str] = set()
    has_numeric_refs = any(r.isdigit() for r in valid_refs)

    for marker in PLACEHOLDER_TOKENS:
        if f"[{marker}]" in combined_prose:
            placeholders_found.add(marker)

    for m in CITE_KEY_RE.finditer(combined_prose):
        raw = m.group(1) or m.group(2) or ""
        parts = [t.strip() for t in re.split(r"\s*,\s*", raw) if t.strip()]
        is_math_num_list = (
            all(re.match(r"^[-+]?\d+(?:\.\d+)?$", p) for p in parts)
            and not any(p in valid_refs for p in parts)
            and (any(p == "0" or p.startswith("-") or "." in p for p in parts) or (len(parts) >= 2 and not has_numeric_refs))
        )
        if is_math_num_list:
            continue
        for tok in parts:
            if tok in PLACEHOLDER_TOKENS:
                placeholders_found.add(tok)
                continue
            if not _is_plausible_citation_token(tok, valid_refs):
                continue
            cited_ids.add(tok)
            if valid_refs and tok not in valid_refs:
                unknown_cites.add(tok)
                _heuristic(f"Fabricated or unknown citation {tok!r} not in provided literature index.")

    for grp in groups if isinstance(groups, list) else []:
        if not isinstance(grp, dict):
            continue
        if not grp.get("comparison_dimensions") or not grp.get("shared_limitations"):
            warnings.append(f"Group {grp.get('group_name')!r} missing 'comparison_dimensions' or 'shared_limitations'.")
        for rid in (grp.get("ref_ids") or []):
            srid = str(rid)
            cited_ids.add(srid)
            if valid_refs and srid not in valid_refs:
                unknown_cites.add(srid)
                _heuristic(f"Group {grp.get('group_name')!r} references unknown ref_id {rid!r}.")

    for g in gaps if isinstance(gaps, list) else []:
        if isinstance(g, dict) and not (g.get("derived_from_refs") or g.get("evidence_refs")):
            _heuristic(f"Research gap {g.get('gap_id') or g.get('description', '')[:30]!r} lacks 'derived_from_refs'.")

    # Validate contributions + [AUTHOR CHECK] placeholder + evidence_table binding
    for c in contribs if isinstance(contribs, list) else []:
        if not isinstance(c, dict):
            continue
        claim_txt = str(c.get("claim", ""))
        ev_refs = c.get("evidence_ids") or c.get("backed_by") or []
        has_placeholder = _is_author_check_marker(claim_txt) or any(_is_author_check_marker(e) for e in ev_refs)
        if not ev_refs and not has_placeholder:
            _heuristic(f"Contribution {claim_txt[:40]!r} lacks internal 'evidence_ids' or '[AUTHOR CHECK]' placeholder.")
        elif valid_own:
            for e in ev_refs:
                se = str(e)
                if _is_author_check_marker(se):
                    placeholders_found.add("AUTHOR CHECK")
                    continue
                if se not in valid_own:
                    _heuristic(f"Contribution references unknown internal evidence_id {e!r}.")

    if isinstance(contribs, list) and contribs:
        if ev_table is None:
            _heuristic("Missing explicit 'evidence_table' mapping each contribution to internal evidence or '[AUTHOR CHECK]'.")
        elif isinstance(ev_table, list):
            if len(ev_table) < len(contribs):
                _heuristic("'evidence_table' does not cover all declared 'contributions'.")
            for row in ev_table:
                if not isinstance(row, dict):
                    continue
                row_evs = row.get("evidence_ids") or ([row.get("evidence_id")] if row.get("evidence_id") else [])
                if not row_evs and not _is_author_check_marker(row.get("status", "")):
                    _heuristic(f"evidence_table row {row!r} lacks 'evidence_ids' or '[AUTHOR CHECK]'.")
                elif valid_own:
                    for e in row_evs:
                        if not _is_author_check_marker(e) and str(e) not in valid_own:
                            _heuristic(f"evidence_table references unknown internal evidence_id {e!r}.")

    uncovered = sorted(valid_refs - cited_ids) if valid_refs else []
    if uncovered:
        warnings.append(f"Provided literature refs not cited in draft: {uncovered}")

    cov_ratio = round(len(cited_ids & valid_refs) / len(valid_refs), 4) if valid_refs else 1.0
    computed_cite_check = {
        "cited_refs": sorted(cited_ids),
        "verified_in_index": sorted(cited_ids & valid_refs) if valid_refs else sorted(cited_ids),
        "unknown_citations": sorted(unknown_cites),
        "placeholders": sorted(placeholders_found),
        "uncovered_index_refs": uncovered,
        "coverage_ratio": cov_ratio,
    }

    if cite_check_in is None:
        if res.get("status") == "success":
            _heuristic("Missing 'citation_check' binding in result JSON.")
    elif isinstance(cite_check_in, dict):
        reported_cited = {str(x) for x in (cite_check_in.get("cited_refs") or cite_check_in.get("verified_refs") or [])}
        if cited_ids and reported_cited and not (cited_ids <= reported_cited):
            _heuristic(f"citation_check mismatch: prose/groups cite {sorted(cited_ids - reported_cited)} not listed in citation_check.")
        if unknown_cites and cite_check_in.get("all_valid") is True:
            _heuristic("citation_check claims all_valid=True despite unknown citations detected.")

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "cited_refs": sorted(cited_ids),
        "literature_coverage_ratio": cov_ratio,
        "citation_check": computed_cite_check,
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
    p_a.add_argument("--strict", action="store_true", help="Promote heuristic/completeness diagnostics to exit-1 errors.")

    args = parser.parse_args()
    if args.cmd == "index":
        res = index_materials(args.input_file)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({
            "status": res["status"],
            "files_scanned": len(res.get("files_scanned", [])),
            "files_excluded": len(res.get("files_excluded", [])),
            "literature_count": res.get("literature_count", 0),
            "own_evidence_count": res.get("own_evidence_count", 0),
        })
    else:
        rep = audit_intro_related(args.result, material_index_path=args.index, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
