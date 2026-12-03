#!/usr/bin/env python3
"""Deterministic Bibliography Parser (BibTeX nested-brace safe + RIS), Explainable
Deduplicator, Sequential Renumbering Sync Engine, Formatter (GB/T 7714-2015 / IEEE / APA),
and Integrity Auditor for Challenge 07 (product-arena-03-429cc14d).
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional


CITE_CMD_RE = re.compile(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}")
BRACKET_CITE_RE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")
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


def _parse_bib_fields(body: str) -> Dict[str, str]:
    """Parse arbitrary-depth nested-brace and quoted BibTeX fields cleanly."""
    fields: Dict[str, str] = {}
    i = 0
    n = len(body)
    while i < n:
        while i < n and body[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break
        m = re.match(r"([A-Za-z0-9_-]+)\s*=\s*", body[i:])
        if not m:
            i += 1
            continue
        fk = m.group(1).lower()
        i += m.end()
        if i >= n:
            break
        val = ""
        if body[i] == "{":
            depth = 1
            i += 1
            start = i
            while i < n and depth > 0:
                if body[i] == "{":
                    depth += 1
                elif body[i] == "}":
                    depth -= 1
                i += 1
            val = body[start : i - 1]
        elif body[i] == '"':
            i += 1
            start = i
            while i < n and body[i] != '"':
                if body[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
            val = body[start:i]
            i += 1
        else:
            start = i
            while i < n and body[i] not in ",\r\n":
                i += 1
            val = body[start:i]
        fields[fk] = re.sub(r"\s+", " ", val.replace("{", "").replace("}", "")).strip()
    return fields


def parse_bibtex(text: str) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    idx = 0
    n = len(text)
    while idx < n:
        at = text.find("@", idx)
        if at < 0:
            break
        m_head = re.match(r"@(\w+)\s*\{\s*", text[at:])
        if not m_head:
            idx = at + 1
            continue
        etype = m_head.group(1).lower()
        pos = at + m_head.end()
        depth = 1
        start_block = pos
        while pos < n and depth > 0:
            if text[pos] == "{":
                depth += 1
            elif text[pos] == "}":
                depth -= 1
            pos += 1
        if etype in ("comment", "preamble", "string"):
            idx = pos
            continue
        block = text[start_block : pos - 1]
        comma_idx = block.find(",")
        if comma_idx < 0:
            idx = pos
            continue
        key = block[:comma_idx].strip()
        fields = _parse_bib_fields(block[comma_idx + 1 :])
        entries.append({
            "key": key,
            "entry_type": etype,
            "title": fields.get("title", ""),
            "author": fields.get("author", ""),
            "year": fields.get("year", ""),
            "venue": fields.get("journal") or fields.get("booktitle") or fields.get("publisher") or "",
            "volume": fields.get("volume", ""),
            "number": fields.get("number", ""),
            "pages": fields.get("pages", ""),
            "doi": fields.get("doi", "").lower().strip(),
            "raw_fields": fields,
        })
        idx = pos
    return entries


def parse_ris(text: str) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    cur: Dict[str, Any] = {}
    authors: List[str] = []
    sp, ep = "", ""

    def flush() -> None:
        nonlocal cur, authors, sp, ep
        if not cur:
            return
        cur["author"] = " and ".join(authors)
        if sp and ep:
            cur["pages"] = f"{sp}-{ep}"
        elif sp or ep:
            cur["pages"] = sp or ep
        cur.setdefault("key", cur.get("id") or cur.get("doi") or f"ris_{len(entries)+1}")
        entries.append(cur)
        cur = {}
        authors = []
        sp, ep = "", ""

    for raw in text.splitlines():
        m = re.match(r"^([A-Z0-9]{2})\s+-\s*(.*)$", raw)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "TY":
            flush()
            cur = {"entry_type": val.lower()}
        elif tag == "ER":
            flush()
        elif tag == "ID":
            cur["id"] = val
        elif tag in ("AU", "A1"):
            authors.append(val)
        elif tag in ("TI", "T1"):
            cur["title"] = val
        elif tag in ("PY", "Y1"):
            ym = re.search(r"\d{4}", val)
            cur["year"] = ym.group(0) if ym else val
        elif tag in ("JO", "JF", "T2"):
            cur["venue"] = val
        elif tag == "VL":
            cur["volume"] = val
        elif tag == "IS":
            cur["number"] = val
        elif tag == "SP":
            sp = val
        elif tag == "EP":
            ep = val
        elif tag == "DO":
            cur["doi"] = val.lower()
    flush()
    return entries


def _read_manuscript_text(ms_path: Path) -> str:
    if not ms_path.exists():
        return ""
    if ms_path.is_dir():
        cands = sorted(
            p for p in ms_path.rglob("*")
            if p.is_file()
            and p.name not in ("case.json", "task.md", "resources.yaml")
            and p.suffix.lower() in (".md", ".tex", ".txt", ".docx", ".pdf")
        )
        if cands:
            ms_path = cands[0]
        elif (ms_path / "case.json").is_file():
            try:
                cd = json.loads((ms_path / "case.json").read_text(encoding="utf-8", errors="replace"))
                for k in ("manuscript", "draft", "text", "manuscript_text", "body"):
                    if isinstance(cd.get(k), str) and cd[k].strip():
                        return cd[k]
            except Exception:
                pass
            if (ms_path / "task.md").is_file():
                return (ms_path / "task.md").read_text(encoding="utf-8", errors="replace")
            return ""
        elif (ms_path / "task.md").is_file():
            ms_path = ms_path / "task.md"
        else:
            return ""
    suf = ms_path.suffix.lower()
    if suf == ".docx":
        with zipfile.ZipFile(ms_path) as zf:
            if "word/document.xml" in zf.namelist():
                root = ET.fromstring(zf.read("word/document.xml"))
                return "\n\n".join("".join(t.text or "" for t in p.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip() for p in root.iter() if p.tag.rsplit("}", 1)[-1] == "p")
        return ""
    if suf == ".pdf":
        import importlib.util, shutil, subprocess
        if importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None:
            try:
                try:
                    import pymupdf as fitz  # type: ignore
                except ImportError:
                    import fitz  # type: ignore
                doc = fitz.open(str(ms_path))
                txt = "\n\n".join(doc[i].get_text("text") for i in range(len(doc)))
                doc.close()
                return txt
            except Exception:
                pass
        if shutil.which("pdftotext"):
            proc = subprocess.run(["pdftotext", "-enc", "UTF-8", str(ms_path), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            if proc.returncode == 0:
                return proc.stdout
        return ""
    return ms_path.read_text(encoding="utf-8", errors="replace")


def load_bibliography(bib_path: Path) -> List[Dict[str, Any]]:
    if not bib_path.exists():
        return []
    if bib_path.is_dir():
        all_ents: List[Dict[str, Any]] = []
        for f in sorted(bib_path.rglob("*")):
            if f.is_file() and f.suffix.lower() in (".bib", ".ris", ".json") and f.name != "case.json":
                all_ents.extend(load_bibliography(f))
        if not all_ents and (bib_path / "case.json").is_file():
            try:
                cd = json.loads((bib_path / "case.json").read_text(encoding="utf-8", errors="replace"))
                for k in ("references", "bibliography", "entries", "literature"):
                    if isinstance(cd.get(k), list):
                        all_ents.extend(cd[k])
                for k in ("bib", "bibtex", "refs_text"):
                    if isinstance(cd.get(k), str):
                        all_ents.extend(parse_bibtex(cd[k]))
            except Exception:
                pass
        if not all_ents and (bib_path / "task.md").is_file():
            t = (bib_path / "task.md").read_text(encoding="utf-8", errors="replace")
            all_ents.extend(parse_bibtex(t))
            if not all_ents:
                all_ents.extend(parse_ris(t))
        return all_ents
    raw = bib_path.read_text(encoding="utf-8", errors="replace")
    suf = bib_path.suffix.lower()
    if suf == ".json":
        data = json.loads(raw)
        return data if isinstance(data, list) else (data.get("entries") or data.get("references") or [])
    if suf == ".ris":
        return parse_ris(raw)
    return parse_bibtex(raw)


def _norm_title(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\u4e00-\u9fff]+", " ", t)).strip().lower()


def _first_author_surname(author: str) -> str:
    if not author:
        return ""
    first = re.split(r"\s+and\s+|,|;", author.strip())[0].strip()
    parts = first.split()
    return parts[-1].lower() if parts else ""


PREPRINT_HINT_RE = re.compile(r"\b(arxiv|biorxiv|medrxiv|ssrn|preprint|chemrxiv|techrxiv)\b", re.I)


def _pub_priority(ent: Dict[str, Any]) -> tuple[int, int]:
    """Rank publication completeness so formal journal/conference records outrank preprints."""
    et = str(ent.get("entry_type") or "").lower()
    venue = str(ent.get("venue") or "").lower()
    is_preprint = (et in ("misc", "unpublished", "preprint")) or bool(PREPRINT_HINT_RE.search(venue)) or ("preprint" in str(ent.get("key") or "").lower())
    has_vol_or_pages = int(bool(ent.get("volume")) or bool(ent.get("pages")))
    tier = 1 if is_preprint else (3 if et in ("article", "inproceedings", "conference", "cpaper") and has_vol_or_pages else 2)
    completeness = sum(int(bool(ent.get(k))) for k in ("doi", "venue", "volume", "number", "pages", "year", "author", "title"))
    return (tier, completeness + int(bool(ent.get("doi"))))


def deduplicate_entries(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    canonical: List[Dict[str, Any]] = []
    alias_to_canonical: Dict[str, str] = {}
    merge_decisions: List[Dict[str, Any]] = []
    non_merge_conflicts: List[Dict[str, Any]] = []

    for ent in entries:
        ekey = str(ent.get("key") or "")
        doi = str(ent.get("doi") or "").strip().lower()
        ntitle = _norm_title(str(ent.get("title") or ""))
        surname = _first_author_surname(str(ent.get("author") or ""))
        year = str(ent.get("year") or "").strip()

        matched_idx: Optional[int] = None
        match_reason = ""

        for idx, can in enumerate(canonical):
            c_doi = str(can.get("doi") or "").strip().lower()
            c_ntitle = _norm_title(str(can.get("title") or ""))
            c_surname = _first_author_surname(str(can.get("author") or ""))
            c_year = str(can.get("year") or "").strip()

            if doi and c_doi and doi == c_doi:
                matched_idx = idx
                match_reason = f"exact_doi_match ({doi})"
                break
            if ntitle and c_ntitle:
                sim = difflib.SequenceMatcher(None, ntitle, c_ntitle).ratio()
                if sim >= 0.88 and (not surname or not c_surname or surname == c_surname):
                    matched_idx = idx
                    match_reason = f"title_similarity_{sim:.2f}_same_author"
                    break
                if surname and surname == c_surname and year and year == c_year and sim < 0.70:
                    non_merge_conflicts.append({
                        "keys": [can["key"], ekey],
                        "reason": f"Same author ({surname}) and year ({year}) but distinct titles (sim={sim:.2f}); kept separate.",
                    })

        if matched_idx is not None:
            can = canonical[matched_idx]
            if _pub_priority(ent) > _pub_priority(can):
                promoted = dict(ent)
                old_key = can["key"]
                for fld in ("doi", "venue", "volume", "number", "pages", "year", "author", "title"):
                    if not promoted.get(fld) and can.get(fld):
                        promoted[fld] = can[fld]
                canonical[matched_idx] = promoted
                for ak, av in list(alias_to_canonical.items()):
                    if av == old_key:
                        alias_to_canonical[ak] = promoted["key"]
                for md in merge_decisions:
                    if md.get("kept_key") == old_key:
                        md["kept_key"] = promoted["key"]
                alias_to_canonical[old_key] = promoted["key"]
                alias_to_canonical[ekey] = promoted["key"]
                merge_decisions.append({"kept_key": promoted["key"], "merged_key": old_key, "reason": f"{match_reason}; formal_version_promoted"})
            else:
                for fld in ("doi", "venue", "volume", "number", "pages", "year", "author", "title"):
                    if not can.get(fld) and ent.get(fld):
                        can[fld] = ent[fld]
                alias_to_canonical[ekey] = can["key"]
                merge_decisions.append({"kept_key": can["key"], "merged_key": ekey, "reason": match_reason})
        else:
            copy_ent = dict(ent)
            canonical.append(copy_ent)
            alias_to_canonical[ekey] = ekey

    return {
        "canonical_entries": canonical,
        "alias_map": alias_to_canonical,
        "merge_decisions": merge_decisions,
        "non_merge_conflicts": non_merge_conflicts,
    }


def format_reference(entry: Dict[str, Any], num: int, style: str = "gbt7714", year_label: Optional[str] = None) -> str:
    authors = entry.get("author") or "Unknown"
    title = entry.get("title") or "Untitled"
    venue = entry.get("venue") or "Unreported Venue"
    year = year_label or entry.get("year") or "n.d."
    vol = entry.get("volume", "")
    issue = entry.get("number", "")
    pages = entry.get("pages", "")
    doi = entry.get("doi", "")

    st = style.lower()
    if st in ("apa", "chicago", "harvard"):
        vp = f", {vol}" + (f"({issue})" if issue else "") if vol else ""
        pp = f", {pages}" if pages else ""
        dp = f" https://doi.org/{doi}" if doi else ""
        return f"{authors} ({year}). {title}. {venue}{vp}{pp}.{dp}"
    if st in ("ieee", "vancouver"):
        vp = f", vol. {vol}" if vol else ""
        ip = f", no. {issue}" if issue else ""
        pp = f", pp. {pages}" if pages else ""
        dp = f", doi: {doi}" if doi else ""
        return f"[{num}] {authors}, \"{title},\" {venue}{vp}{ip}{pp}, {year}{dp}."

    et = str(entry.get("entry_type", "")).lower()
    type_code = "C" if et in ("inproceedings", "conference", "cpaper") else ("M" if et in ("book", "inbook") else ("EB/OL" if "arxiv" in venue.lower() else "J"))
    loc = f"{year}"
    if vol:
        loc += f", {vol}" + (f"({issue})" if issue else "")
    if pages:
        loc += f": {pages}"
    doi_part = f" DOI: {doi}." if doi else ""
    return f"[{num}] {authors}. {title}[{type_code}]. {venue}, {loc}.{doi_part}"


def sync_manuscript_and_bib(manuscript_text: str, bib_entries: List[Dict[str, Any]], style: str = "gbt7714") -> Dict[str, Any]:
    dedup = deduplicate_entries(bib_entries)
    can_map = {e["key"]: e for e in dedup["canonical_entries"]}
    alias_map = dedup["alias_map"]

    order_keys: List[str] = []
    dangling_keys: List[str] = []

    def repl_cite(m: re.Match[str]) -> str:
        raw_keys = [k.strip() for k in m.group(1).split(",") if k.strip()]
        nums: List[int] = []
        for rk in raw_keys:
            ck = alias_map.get(rk, rk)
            if ck not in can_map:
                dangling_keys.append(rk)
                continue
            if ck not in order_keys:
                order_keys.append(ck)
            nums.append(order_keys.index(ck) + 1)
        if not nums:
            return m.group(0)
        return "[" + ", ".join(str(n) for n in sorted(set(nums))) + "]"

    synced_text = CITE_CMD_RE.sub(repl_cite, manuscript_text)

    formatted_refs = []
    for idx, ck in enumerate(order_keys, 1):
        ent = can_map[ck]
        formatted_refs.append({
            "number": idx,
            "key": ck,
            "doi": ent.get("doi") or "unreported",
            "formatted": format_reference(ent, idx, style=style),
        })

    uncited_keys = [k for k in can_map if k not in order_keys]
    return {
        "style": style,
        "synced_manuscript": synced_text,
        "references": formatted_refs,
        "dangling_keys": sorted(set(dangling_keys)),
        "uncited_keys": uncited_keys,
        "dedup": dedup,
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


def _parse_bracket_nums(inner: str, max_ref_num: int) -> List[int]:
    """Filter out math intervals like [0, 1] or bracketed years [2024] when extracting citation numbers."""
    parts = [p.strip() for p in re.split(r"\s*,\s*", inner) if p.strip()]
    nums: List[int] = []
    for part in parts:
        if "-" in part or "–" in part:
            a, b = [int(x.strip()) for x in re.split(r"[-–]", part)]
            if a <= 0 or b - a > 50 or b > max(500, max_ref_num + 50):
                return []
            nums.extend(range(a, b + 1))
        else:
            v = int(part)
            if v <= 0 or (1900 <= v <= 2100 and max_ref_num < 1900):
                return []
            nums.append(v)
    return nums


def audit_result(result_path: Path, case_path: Optional[Path] = None, strict: bool = False) -> Dict[str, Any]:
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

    status = res.get("status")
    if status not in VALID_STATUSES:
        errors.append(f"Invalid status: {status!r}")
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations")):
        if not req_keys or any(k in req_keys for k in ("uncertainty", "uncertainties", "limitations")):
            errors.append("Missing honesty/uncertainty field.")
        else:
            warnings.append("Recommended adding an explicit 'uncertainty' field.")

    default_struct_keys = {"synced_manuscript", "references"}
    enforce_default_schema = strict or (not req_keys) or bool(set(req_keys) & default_struct_keys)

    manuscript = str(res.get("synced_manuscript", "")).strip()
    refs = res.get("references") or []
    if status == "success" and (not manuscript or not refs):
        if enforce_default_schema:
            errors.append("status='success' requires non-empty synced_manuscript and references.")
        else:
            warnings.append("No default 'synced_manuscript'/'references' keys provided (ok under custom output_contract).")

    style_val = str(res.get("style") or "").lower()
    is_author_year = style_val in ("apa", "chicago", "harvard")
    ref_nums = [int(r["number"]) for r in refs if isinstance(r, dict) and isinstance(r.get("number"), int)]
    max_ref = max(ref_nums) if ref_nums else 0

    if not is_author_year and refs:
        expected = list(range(1, len(refs) + 1))
        if ref_nums != expected:
            errors.append(f"Reference numbering is not continuous 1..{len(refs)}: got {ref_nums}")

    cited_order: List[int] = []
    for m in BRACKET_CITE_RE.finditer(manuscript):
        for num in _parse_bracket_nums(m.group(1), max_ref):
            if ref_nums and num not in ref_nums:
                errors.append(f"Dangling in-text citation [{num}] missing from references.")
            if num not in cited_order:
                if not is_author_year and cited_order and num < max(cited_order):
                    errors.append(f"Out-of-order first citation [{num}] after [{max(cited_order)}].")
                cited_order.append(num)

    orphan_refs = [n for n in ref_nums if n not in cited_order]
    if orphan_refs:
        warnings.append(f"Uncited reference list entries: {orphan_refs}")

    if CITE_CMD_RE.search(manuscript):
        errors.append("Unresolved \\cite{...} marker remains in synced_manuscript.")

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "cited_count": len(cited_order),
        "reference_count": len(refs),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Citation deduplication, sequential renumbering sync, and verification.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_s = sub.add_parser("sync")
    p_s.add_argument("--manuscript", type=Path, required=True)
    p_s.add_argument("--bib", type=Path, required=True)
    p_s.add_argument("--style", type=str, default="gbt7714")
    p_s.add_argument("--out", type=Path, required=True)

    p_a = sub.add_parser("audit")
    p_a.add_argument("--result", type=Path, required=True)
    p_a.add_argument("--case", type=Path, default=None)
    p_a.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")

    args = parser.parse_args()
    if args.cmd == "sync":
        entries = load_bibliography(args.bib)
        mtxt = _read_manuscript_text(args.manuscript)
        res = sync_manuscript_and_bib(mtxt, entries, style=args.style)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({"status": "ok", "references": len(res["references"]), "merged": len(res["dedup"]["merge_decisions"]), "dangling": res["dangling_keys"]})
    else:
        rep = audit_result(args.result, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
