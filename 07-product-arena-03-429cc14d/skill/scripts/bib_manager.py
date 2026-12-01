#!/usr/bin/env python3
"""Deterministic Bibliography Parser (BibTeX nested-brace safe, RIS, EndNote .enw,
RefWorks .txt, CSV, JSON), Formal-First Explainable Deduplicator, Bidirectional
Sequential & Author-Year Sync Engine, Multi-Style Formatter (GB/T 7714-2015 / IEEE /
APA / Chicago / Harvard / Vancouver / BibTeX), and Integrity Auditor for Challenge 07.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


CITE_CMD_RE = re.compile(r"\\cite(author|year|alp|t|p)?\*?(?:\[[^\]]*\])?\{([^}]+)\}")
BRACKET_CITE_RE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")
PARA_END_DUMP_RE = re.compile(r"((?:\[\d+\]\s*){3,}|\[(?:\d+\s*,\s*){2,}\d+\]|\[\d+\s*[-–]\s*\d+\])\s*[.。!?]?\s*$")
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
PREPRINT_HINT_RE = re.compile(r"\b(arxiv|biorxiv|medrxiv|ssrn|preprint|chemrxiv|techrxiv|osf\s+preprints)\b", re.I)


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


def parse_enw(text: str) -> List[Dict[str, Any]]:
    """Parse EndNote Tagged / CNKI .enw bibliographic records."""
    entries: List[Dict[str, Any]] = []
    cur: Dict[str, Any] = {}
    authors: List[str] = []

    def flush() -> None:
        nonlocal cur, authors
        if not cur and not authors:
            return
        if authors:
            cur["author"] = " and ".join(authors)
        cur.setdefault("entry_type", "article")
        cur.setdefault("key", cur.get("doi") or f"enw_{len(entries)+1}")
        entries.append(cur)
        cur = {}
        authors = []

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        m = re.match(r"^%([A-Za-z0-9])\s+(.*)$", line)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "0":
            if cur or authors:
                flush()
            low = val.lower()
            et = "inproceedings" if "conference" in low or "proceeding" in low else ("book" if "book" in low else "article")
            cur["entry_type"] = et
        elif tag in ("A", "E"):
            authors.append(val)
        elif tag == "T":
            cur["title"] = val
        elif tag in ("J", "B"):
            if not cur.get("venue"):
                cur["venue"] = val
        elif tag == "D":
            ym = re.search(r"\d{4}", val)
            cur["year"] = ym.group(0) if ym else val
        elif tag == "V":
            cur["volume"] = val
        elif tag == "N":
            cur["number"] = val
        elif tag == "P":
            cur["pages"] = val
        elif tag == "R":
            cur["doi"] = re.sub(r"^https?://doi\.org/", "", val, flags=re.I).lower().strip()
        elif tag == "F":
            cur["key"] = val
    flush()
    return [e for e in entries if e.get("title") or e.get("author") or e.get("doi")]


def parse_refworks_txt(text: str) -> List[Dict[str, Any]]:
    """Parse NoteExpress / RefWorks tagged text records (RT/A1/T1/JF/YR/VO/IS/OP/DO)."""
    entries: List[Dict[str, Any]] = []
    cur: Dict[str, Any] = {}
    authors: List[str] = []
    sp, ep = "", ""

    def flush() -> None:
        nonlocal cur, authors, sp, ep
        if not cur and not authors:
            return
        if authors:
            cur["author"] = " and ".join(authors)
        if not cur.get("pages") and (sp or ep):
            cur["pages"] = f"{sp}-{ep}" if sp and ep else (sp or ep)
        cur.setdefault("entry_type", "article")
        cur.setdefault("key", cur.get("id") or cur.get("doi") or f"refw_{len(entries)+1}")
        entries.append(cur)
        cur = {}
        authors = []
        sp, ep = "", ""

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        m = re.match(r"^([A-Z0-9]{2})\s+(.*)$", line)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "RT":
            if cur or authors:
                flush()
            low = val.lower()
            cur["entry_type"] = "inproceedings" if "conf" in low else ("book" if "book" in low else "article")
        elif tag in ("A1", "AU"):
            authors.append(val)
        elif tag in ("T1", "TI"):
            cur["title"] = val
        elif tag in ("JF", "JO"):
            cur["venue"] = val
        elif tag == "YR":
            ym = re.search(r"\d{4}", val)
            cur["year"] = ym.group(0) if ym else val
        elif tag == "VO":
            cur["volume"] = val
        elif tag == "IS":
            cur["number"] = val
        elif tag == "SP":
            sp = val
        elif tag == "OP":
            ep = val
        elif tag == "PP":
            cur["pages"] = val
        elif tag == "DO":
            cur["doi"] = val.lower().strip()
        elif tag == "ID":
            cur["id"] = val
    flush()
    return [e for e in entries if e.get("title") or e.get("author") or e.get("doi")]


def parse_csv_bib(text: str) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    reader = csv.DictReader(io.StringIO(text.strip()))
    for idx, row in enumerate(reader, 1):
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
        title = norm.get("title") or norm.get("document title") or ""
        author = norm.get("author") or norm.get("authors") or ""
        if not (title or author):
            continue
        entries.append({
            "key": norm.get("key") or norm.get("id") or norm.get("cite_key") or f"csv_{idx}",
            "entry_type": (norm.get("entry_type") or norm.get("type") or "article").lower(),
            "title": title,
            "author": author,
            "year": norm.get("year") or "",
            "venue": norm.get("venue") or norm.get("journal") or norm.get("booktitle") or "",
            "volume": norm.get("volume") or "",
            "number": norm.get("number") or norm.get("issue") or "",
            "pages": norm.get("pages") or "",
            "doi": norm.get("doi", "").lower().strip(),
        })
    return entries


def _is_bib_json_record(item: Any) -> bool:
    return isinstance(item, dict) and any(
        k in item and str(item.get(k) or "").strip()
        for k in ("title", "author", "doi", "venue", "journal", "booktitle")
    )


def _extract_bib_json_entries(data: Any) -> List[Dict[str, Any]]:
    if isinstance(data, list):
        return [x for x in data if _is_bib_json_record(x)]
    if isinstance(data, dict):
        for k in ("entries", "references", "bibliography", "literature"):
            val = data.get(k)
            if isinstance(val, list):
                return [x for x in val if _is_bib_json_record(x)]
    return []


def _looks_like_bib_text_file(fp: Path) -> bool:
    try:
        head = fp.read_text(encoding="utf-8", errors="replace")[:1500]
    except Exception:
        return False
    return bool(
        re.search(r"^(?:RT|A1|T1|TY|%0|%A)\s+", head, re.M)
        or re.search(r"^@\w+\s*\{", head.lstrip(), re.M)
    )


def _read_manuscript_text(ms_path: Path) -> str:
    if not ms_path.exists():
        return ""
    if ms_path.is_dir():
        all_candidates = [
            p for p in ms_path.rglob("*")
            if p.is_file()
            and p.name not in ("case.json", "task.md", "resources.yaml")
            and p.suffix.lower() in (".md", ".tex", ".txt", ".docx", ".pdf")
        ]
        non_bib_candidates = [
            p for p in all_candidates
            if not any(h in p.name.lower() for h in ("bib", "ref", "lit", "library", "citation", "source", "excerpt", "evidence", "refs_text"))
            and not (p.suffix.lower() == ".txt" and _looks_like_bib_text_file(p))
        ]
        cands = non_bib_candidates or all_candidates
        if cands:
            def _ms_rank(p: Path) -> Tuple[int, int, str]:
                rel = str(p.relative_to(ms_path)).replace("\\", "/").lower()
                is_ms = 0 if any(k in rel for k in ("manuscript", "draft", "paper", "article", "section")) else 1
                ext_prio = {".docx": 0, ".tex": 1, ".md": 2, ".txt": 3, ".pdf": 4}.get(p.suffix.lower(), 5)
                return (is_ms, ext_prio, rel)

            cands.sort(key=_ms_rank)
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
                return "\n\n".join(
                    "".join(t.text or "" for t in p.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
                    for p in root.iter()
                    if p.tag.rsplit("}", 1)[-1] == "p"
                )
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
            if not f.is_file() or f.name in ("case.json", "task.md", "resources.yaml"):
                continue
            suf = f.suffix.lower()
            if suf in (".bib", ".ris", ".enw", ".csv"):
                all_ents.extend(load_bibliography(f))
            elif suf == ".json":
                name_low = f.name.lower()
                if any(h in name_low for h in ("source", "excerpt", "evidence", "notes", "config")):
                    continue
                try:
                    jdata = json.loads(f.read_text(encoding="utf-8", errors="replace"))
                except Exception:
                    continue
                ents = _extract_bib_json_entries(jdata)
                if ents:
                    all_ents.extend(ents)
            elif suf == ".txt":
                head = f.read_text(encoding="utf-8", errors="replace")[:1500]
                if re.search(r"^(?:RT|A1|T1|TY|%0|%A)\s+", head, re.M):
                    all_ents.extend(load_bibliography(f))
        if not all_ents and (bib_path / "case.json").is_file():
            try:
                cd = json.loads((bib_path / "case.json").read_text(encoding="utf-8", errors="replace"))
                for k in ("references", "bibliography", "entries", "literature"):
                    if isinstance(cd.get(k), list):
                        all_ents.extend(cd[k])
                for k in ("bib", "bibtex", "refs_text"):
                    if isinstance(cd.get(k), str):
                        all_ents.extend(parse_bibtex(cd[k]) or parse_ris(cd[k]) or parse_enw(cd[k]))
            except Exception:
                pass
        if not all_ents and (bib_path / "task.md").is_file():
            t = (bib_path / "task.md").read_text(encoding="utf-8", errors="replace")
            all_ents.extend(parse_bibtex(t) or parse_ris(t) or parse_enw(t) or parse_refworks_txt(t))
        return all_ents
    raw = bib_path.read_text(encoding="utf-8", errors="replace")
    suf = bib_path.suffix.lower()
    if suf == ".json":
        data = json.loads(raw)
        return _extract_bib_json_entries(data)
    if suf == ".ris":
        return parse_ris(raw)
    if suf == ".enw":
        return parse_enw(raw)
    if suf == ".csv":
        return parse_csv_bib(raw)
    if suf == ".txt" and re.search(r"^(?:RT|A1|T1)\s+", raw[:1500], re.M):
        return parse_refworks_txt(raw)
    return parse_bibtex(raw)


def _norm_title(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\u4e00-\u9fff]+", " ", t)).strip().lower()


def _first_author_surname(author: str) -> str:
    if not author:
        return ""
    first = re.split(r"\s+and\s+|;|；", author.strip())[0].strip()
    if "," in first:
        return first.split(",", 1)[0].strip().lower()
    parts = first.split()
    return parts[-1].lower() if parts else ""


def _split_authors(author: str) -> List[str]:
    if not author:
        return []
    return [a.strip() for a in re.split(r"\s+and\s+|;|；", author.strip()) if a.strip()]


def _in_text_author_label(author: str) -> str:
    auths = _split_authors(author)
    if not auths:
        return "Unknown"
    s1 = _first_author_surname(auths[0]).capitalize() if all(ord(c) < 128 for c in auths[0]) else auths[0]
    if len(auths) == 1:
        return s1
    if len(auths) == 2:
        s2 = _first_author_surname(auths[1]).capitalize() if all(ord(c) < 128 for c in auths[1]) else auths[1]
        return f"{s1} & {s2}"
    return f"{s1} et al."


def _pub_priority(ent: Dict[str, Any]) -> Tuple[int, int]:
    """Rank publication completeness so formal journal/conference records outrank preprints."""
    et = str(ent.get("entry_type") or "").lower()
    venue = str(ent.get("venue") or "").lower()
    is_preprint = (et in ("misc", "unpublished", "preprint")) or bool(PREPRINT_HINT_RE.search(venue)) or ("preprint" in str(ent.get("key") or "").lower())
    has_vol_or_pages = int(bool(ent.get("volume")) or bool(ent.get("pages")))
    has_doi = int(bool(ent.get("doi")))
    if is_preprint:
        tier = 1
    elif et in ("article", "inproceedings", "conference", "cpaper") and has_vol_or_pages:
        tier = 3
    else:
        tier = 2
    completeness = sum(int(bool(ent.get(k))) for k in ("doi", "venue", "volume", "number", "pages", "year", "author", "title"))
    return (tier, completeness + has_doi)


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
                # Promote formal / more complete record over earlier preprint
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

    # Disambiguate same first-author + same year with 2024a / 2024b labels
    by_auth_year: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for ent in canonical:
        ay = (_first_author_surname(str(ent.get("author") or "")), str(ent.get("year") or "").strip())
        if ay[0] and ay[1]:
            by_auth_year.setdefault(ay, []).append(ent)
    for ay, group in by_auth_year.items():
        if len(group) > 1:
            for idx_g, ent in enumerate(group):
                ent["year_label"] = f"{ay[1]}{chr(ord('a') + idx_g)}"

    return {
        "canonical_entries": canonical,
        "alias_map": alias_to_canonical,
        "merge_decisions": merge_decisions,
        "non_merge_conflicts": non_merge_conflicts,
    }


def _compress_numbers(nums: List[int], style: str) -> str:
    s = sorted(set(nums))
    if not s:
        return ""
    if style.lower() == "ieee":
        return ", ".join(f"[{n}]" for n in s)
    # GB/T 7714 & Vancouver: [2, 3] for pair, [2-4] for 3+ consecutive numbers
    groups: List[Tuple[int, int]] = []
    start = end = s[0]
    for n in s[1:]:
        if n == end + 1:
            end = n
        else:
            groups.append((start, end))
            start = end = n
    groups.append((start, end))
    parts: List[str] = []
    for a, b in groups:
        if b - a >= 2:
            parts.append(f"{a}-{b}")
        elif b == a + 1:
            parts.append(f"{a}, {b}")
        else:
            parts.append(str(a))
    return "[" + ", ".join(parts) + "]"


def _format_gbt_authors(author_raw: str) -> str:
    auths = _split_authors(author_raw)
    if not auths:
        return "Unknown"
    if len(auths) > 3:
        is_cjk = any("\u4e00" <= c <= "\u9fff" for c in author_raw)
        return ", ".join(auths[:3]) + (", 等" if is_cjk else ", et al")
    return ", ".join(auths)


def format_reference(entry: Dict[str, Any], num: int, style: str = "gbt7714", year_label: Optional[str] = None) -> str:
    authors = entry.get("author") or "Unknown"
    title = entry.get("title") or "Untitled"
    venue = entry.get("venue") or "Unreported Venue"
    year = year_label or entry.get("year_label") or entry.get("year") or "n.d."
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
    if st == "bibtex":
        et = entry.get("entry_type") or "article"
        k = entry.get("key") or f"ref{num}"
        parts = [f"  author = {{{authors}}}", f"  title = {{{title}}}", f"  year = {{{entry.get('year') or ''}}}"]
        if venue and venue != "Unreported Venue":
            fld = "booktitle" if et in ("inproceedings", "conference") else "journal"
            parts.append(f"  {fld} = {{{venue}}}")
        if vol:
            parts.append(f"  volume = {{{vol}}}")
        if pages:
            parts.append(f"  pages = {{{pages}}}")
        if doi:
            parts.append(f"  doi = {{{doi}}}")
        return f"@{et}{{{k},\n" + ",\n".join(parts) + "\n}"

    et = str(entry.get("entry_type", "")).lower()
    type_code = "C" if et in ("inproceedings", "conference", "cpaper") else ("M" if et in ("book", "inbook") else ("D" if "thesis" in et else ("EB/OL" if "arxiv" in venue.lower() else "J")))
    loc = f"{year}"
    if vol:
        loc += f", {vol}" + (f"({issue})" if issue else "")
    if pages:
        loc += f": {pages}"
    doi_part = f" DOI: {doi}." if doi else ""
    return f"[{num}] {_format_gbt_authors(authors)}. {title}[{type_code}]. {venue}, {loc}.{doi_part}"


def _split_body_and_refs_section(text: str) -> Tuple[str, str]:
    """Separate trailing References/Bibliography section so inline citation renumbering never mutates it."""
    m = re.search(
        r"(?im)^(?:#{1,3}\s*|\*\*|\\section\*?\{)?(?:References|Bibliography|参考文献)\b.*$",
        text,
    )
    if not m:
        return text, ""
    return text[: m.start()], text[m.start() :]


def sync_manuscript_and_bib(
    manuscript_text: str,
    bib_entries: List[Dict[str, Any]],
    style: str = "gbt7714",
    allow_bracket_remap: bool = False,
) -> Dict[str, Any]:
    dedup = deduplicate_entries(bib_entries)
    can_map = {e["key"]: e for e in dedup["canonical_entries"]}
    alias_map = dedup["alias_map"]

    body_text, refs_tail = _split_body_and_refs_section(manuscript_text)

    # Only build 1-based [N] -> key mapping when explicit numbers exist or caller opted in with --remap-numbered
    has_explicit_nums = bool(bib_entries) and all(
        isinstance(e.get("number"), int) or (isinstance(e.get("number"), str) and str(e.get("number")).isdigit())
        for e in bib_entries
    )
    can_remap_brackets = allow_bracket_remap or has_explicit_nums
    orig_num_to_key: Dict[int, str] = {}
    if can_remap_brackets:
        for idx_e, ent in enumerate(bib_entries, 1):
            num_val = ent.get("number")
            n = int(num_val) if isinstance(num_val, int) or (isinstance(num_val, str) and num_val.isdigit()) else idx_e
            k = str(ent.get("key") or "")
            if k:
                orig_num_to_key[n] = alias_map.get(k, k)

    order_keys: List[str] = []
    dangling_keys: List[str] = []
    bracket_remap_skipped_reason = ""
    st_low = style.lower()
    is_author_year = st_low in ("apa", "chicago", "harvard")

    def resolve_and_register(rk: str) -> Optional[str]:
        ck = alias_map.get(rk, rk)
        if ck not in can_map:
            dangling_keys.append(rk)
            return None
        if ck not in order_keys:
            order_keys.append(ck)
        return ck

    if CITE_CMD_RE.search(body_text):
        def repl_cite(m: re.Match[str]) -> str:
            cmd = (m.group(1) or "").lower()
            raw_keys = [k.strip() for k in m.group(2).split(",") if k.strip()]
            resolved: List[str] = []
            for rk in raw_keys:
                ck = resolve_and_register(rk)
                if ck:
                    resolved.append(ck)
            if not resolved:
                return m.group(0)
            if is_author_year:
                if cmd == "author":
                    return "; ".join(_in_text_author_label(can_map[ck].get("author", "")) for ck in resolved)
                chunks = [f"{_in_text_author_label(can_map[ck].get('author', ''))}, {can_map[ck].get('year_label') or can_map[ck].get('year') or 'n.d.'}" for ck in resolved]
                return f"({'; '.join(chunks)})"
            nums = [order_keys.index(ck) + 1 for ck in resolved]
            return _compress_numbers(nums, style=style)

        synced_body = CITE_CMD_RE.sub(repl_cite, body_text)
    elif BRACKET_CITE_RE.search(body_text):
        if can_remap_brackets and orig_num_to_key:
            def repl_bracket(m: re.Match[str]) -> str:
                inner = m.group(1)
                raw_parts = [p.strip() for p in re.split(r"\s*,\s*", inner) if p.strip()]
                old_nums: List[int] = []
                for p in raw_parts:
                    if "-" in p or "–" in p:
                        bounds = [x.strip() for x in re.split(r"[-–]", p)]
                        if len(bounds) != 2 or not bounds[0].isdigit() or not bounds[1].isdigit():
                            return m.group(0)
                        a, b = int(bounds[0]), int(bounds[1])
                        if a <= 0 or b < a or b - a > 50:
                            return m.group(0)
                        old_nums.extend(range(a, b + 1))
                    elif p.isdigit():
                        v = int(p)
                        if v <= 0 or (1900 <= v <= 2100 and len(orig_num_to_key) < 1900):
                            return m.group(0)
                        old_nums.append(v)
                    else:
                        return m.group(0)
                resolved: List[str] = []
                for onum in old_nums:
                    ck = orig_num_to_key.get(onum)
                    if ck is None or ck not in can_map:
                        dangling_keys.append(f"[{onum}]")
                        continue
                    if ck not in order_keys:
                        order_keys.append(ck)
                    resolved.append(ck)
                if not resolved:
                    return m.group(0)
                if is_author_year:
                    chunks = [f"{_in_text_author_label(can_map[ck].get('author', ''))}, {can_map[ck].get('year_label') or can_map[ck].get('year') or 'n.d.'}" for ck in resolved]
                    return f"({'; '.join(chunks)})"
                nums = [order_keys.index(ck) + 1 for ck in resolved]
                return _compress_numbers(nums, style=style)

            synced_body = BRACKET_CITE_RE.sub(repl_bracket, body_text)
        else:
            synced_body = body_text
            bracket_remap_skipped_reason = (
                "Existing [N] citations detected without explicit entry numbers; "
                "body preserved untouched. Pass --remap-numbered only after verifying [N]->entry mapping."
            )
    else:
        synced_body = body_text

    synced_text = synced_body + refs_tail

    # Order bibliography entries alphabetically for author-year styles, or first-appearance for numeric styles
    final_keys = (
        sorted(order_keys, key=lambda ck: (_first_author_surname(str(can_map[ck].get("author") or "")), str(can_map[ck].get("year_label") or can_map[ck].get("year") or ""), str(can_map[ck].get("title") or "").lower()))
        if is_author_year
        else order_keys
    )

    formatted_refs = []
    for idx, ck in enumerate(final_keys, 1):
        ent = can_map[ck]
        formatted_refs.append({
            "number": idx,
            "key": ck,
            "doi": ent.get("doi") or "unreported",
            "formatted": format_reference(ent, idx, style=style),
        })

    placement_warnings: List[str] = []
    for p_idx, para in enumerate(re.split(r"\r?\n\s*\r?\n", synced_body.strip()), 1):
        m_dump = PARA_END_DUMP_RE.search(para)
        if m_dump and para.count(".") + para.count("。") >= 2:
            placement_warnings.append(f"Paragraph {p_idx}: multiple citations clustered at paragraph end ({m_dump.group(1)}).")

    uncited_keys = [k for k in can_map if k not in order_keys]
    out_dict: Dict[str, Any] = {
        "style": style,
        "synced_manuscript": synced_text,
        "references": formatted_refs,
        "dangling_keys": sorted(set(dangling_keys)),
        "uncited_keys": uncited_keys,
        "dedup": dedup,
        "placement_warnings": placement_warnings,
    }
    if bracket_remap_skipped_reason:
        out_dict["bracket_remap_skipped_reason"] = bracket_remap_skipped_reason
    return out_dict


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
            bounds = [x.strip() for x in re.split(r"[-–]", part)]
            if len(bounds) != 2 or not bounds[0].isdigit() or not bounds[1].isdigit():
                return []
            a, b = int(bounds[0]), int(bounds[1])
            if a <= 0 or b - a > 50 or b > max(500, max_ref_num + 50):
                return []
            nums.extend(range(a, b + 1))
        elif part.isdigit():
            v = int(part)
            if v <= 0 or (1900 <= v <= 2100 and max_ref_num < 1900):
                return []
            nums.append(v)
        else:
            return []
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
    p_s.add_argument("--remap-numbered", action="store_true", help="Allow renumbering existing [N] citations using bibliography entry order when explicit entry numbers are absent.")
    p_s.add_argument("--out", type=Path, required=True)

    p_a = sub.add_parser("audit")
    p_a.add_argument("--result", type=Path, required=True)
    p_a.add_argument("--case", type=Path, default=None)
    p_a.add_argument("--strict", action="store_true", help="Enforce strict default schema checks even under custom contracts.")

    args = parser.parse_args()
    if args.cmd == "sync":
        entries = load_bibliography(args.bib)
        mtxt = _read_manuscript_text(args.manuscript)
        res = sync_manuscript_and_bib(mtxt, entries, style=args.style, allow_bracket_remap=args.remap_numbered)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        summary = {
            "status": "ok",
            "references": len(res["references"]),
            "merged": len(res["dedup"]["merge_decisions"]),
            "non_merge_conflicts": len(res["dedup"]["non_merge_conflicts"]),
            "dangling": res["dangling_keys"],
            "placement_warnings": res["placement_warnings"],
        }
        if res.get("bracket_remap_skipped_reason"):
            summary["bracket_remap_skipped_reason"] = res["bracket_remap_skipped_reason"]
        safe_print_json(summary)
    else:
        rep = audit_result(args.result, case_path=args.case, strict=args.strict)
        safe_print_json(rep)
        if not rep["valid"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
