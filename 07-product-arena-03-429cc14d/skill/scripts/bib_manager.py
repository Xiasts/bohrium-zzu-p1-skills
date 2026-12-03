#!/usr/bin/env python3
"""Bibliography parser (.bib/.ris/.enw/RefWorks/CSV/JSON), formal-first dedup,
safe sync (no blind directory cands[0] or .bib-order [N] guessing), and non-blocking audit.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


CITE_CMD_RE = re.compile(r"\\cite(author|year|alp|t|p)?\*?(?:\[[^\]]*\])?\{([^}]+)\}")
BRACKET_CITE_RE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")
PARA_END_DUMP_RE = re.compile(r"((?:\[\d+\]\s*){3,}|\[(?:\d+\s*,\s*){2,}\d+\]|\[\d+\s*[-–]\s*\d+\])\s*[.。!?]?\s*(?:\n|$)")
VALID_STATUSES = {"success", "partial", "failed", "unable_to_determine", "refused"}
PREPRINT_HINT_RE = re.compile(r"\b(arxiv|biorxiv|medrxiv|ssrn|preprint|chemrxiv|techrxiv|osf\s+preprints)\b", re.I)

BLACKLIST_FILES = {"case.json", "task.md", "resources.yaml", "prompt.md", "instructions.md", "instruction.md", "readme.md", "readme.txt", "readme"}
NON_MS_HINTS = ("bib", "ref", "lit", "library", "citation", "source", "excerpt", "evidence", "ground", "notes", "config", "refs_text", "abstracts", "readme")
PROMPT_FP_RE = re.compile(r"(?:output_contract|required_fields|/app/output/result\.json|/input/case\.json|##\s*Output\s*Requirements|##\s*Deliverables|##\s*Task\s*Instructions)", re.I)
IN_BODY_CMP_RE = re.compile(r"(?im)^(?:#{1,4}\s*|\*\*)?(?:before\s*(?:vs\.?|and|&)\s*after|original\s*(?:vs\.?|and)\s*(?:revised|synced)|key\s*improvements|meta\s*gain|润色前后对比|修改前后对比|增益总结)\b")


def safe_print_json(obj: Any) -> None:
    for s in (sys.stdout, sys.stderr):
        if callable(getattr(s, "reconfigure", None)):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    try:
        sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    except UnicodeEncodeError:
        sys.stdout.write(json.dumps(obj, ensure_ascii=True, indent=2) + "\n")


def _is_boilerplate(text: str) -> bool:
    return len(PROMPT_FP_RE.findall(text[:4000])) >= 2


def _strip_boilerplate(text: str) -> str:
    return "\n\n".join(p for p in re.split(r"\r?\n\s*\r?\n", text.strip()) if not PROMPT_FP_RE.search(p))


def _parse_bib_fields(body: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    i, n = 0, len(body)
    while i < n:
        while i < n and body[i] in " \t\r\n,":
            i += 1
        m = re.match(r"([A-Za-z0-9_-]+)\s*=\s*", body[i:]) if i < n else None
        if not m:
            i += 1
            continue
        fk, i = m.group(1).lower(), i + m.end()
        if i >= n:
            break
        if body[i] == "{":
            depth, i, start = 1, i + 1, i + 1
            while i < n and depth > 0:
                depth += 1 if body[i] == "{" else (-1 if body[i] == "}" else 0)
                i += 1
            val = body[start : i - 1]
        elif body[i] == '"':
            i, start = i + 1, i + 1
            while i < n and body[i] != '"':
                i += 2 if (body[i] == "\\" and i + 1 < n) else 1
            val, i = body[start:i], i + 1
        else:
            start = i
            while i < n and body[i] not in ",\r\n":
                i += 1
            val = body[start:i]
        fields[fk] = re.sub(r"\s+", " ", val.replace("{", "").replace("}", "")).strip()
    return fields


def parse_bibtex(text: str) -> List[Dict[str, Any]]:
    entries, idx, n = [], 0, len(text)
    while idx < n and (at := text.find("@", idx)) >= 0:
        m = re.match(r"@(\w+)\s*\{\s*", text[at:])
        if not m:
            idx = at + 1
            continue
        etype, pos, depth = m.group(1).lower(), at + m.end(), 1
        start = pos
        while pos < n and depth > 0:
            depth += 1 if text[pos] == "{" else (-1 if text[pos] == "}" else 0)
            pos += 1
        idx = pos
        if etype in ("comment", "preamble", "string"):
            continue
        block = text[start : pos - 1]
        c = block.find(",")
        if c < 0:
            continue
        f = _parse_bib_fields(block[c + 1 :])
        entries.append({
            "key": block[:c].strip(), "entry_type": etype, "title": f.get("title", ""),
            "author": f.get("author", ""), "year": f.get("year", ""),
            "venue": f.get("journal") or f.get("booktitle") or f.get("publisher") or "",
            "volume": f.get("volume", ""), "issue": f.get("number", ""),
            "pages": f.get("pages", ""), "doi": f.get("doi", "").lower().strip(),
        })
    return entries


def _parse_tagged(text: str, line_re: str, mode: str) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    cur: Dict[str, Any] = {}
    auths: List[str] = []
    sp, ep = "", ""

    def flush() -> None:
        nonlocal cur, auths, sp, ep
        if not cur and not auths:
            return
        if auths:
            cur["author"] = " and ".join(auths)
        if not cur.get("pages") and (sp or ep):
            cur["pages"] = f"{sp}-{ep}" if sp and ep else (sp or ep)
        cur.setdefault("entry_type", "article")
        cur.setdefault("key", cur.get("id") or cur.get("doi") or f"{mode}_{len(entries)+1}")
        entries.append(cur)
        cur, auths, sp, ep = {}, [], "", ""

    rx = re.compile(line_re)
    for raw in text.splitlines():
        line = raw if mode == "ris" else raw.strip()
        if not line and mode != "ris":
            flush()
            continue
        m = rx.match(line)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if (mode == "ris" and tag == "TY") or (mode == "enw" and tag == "0") or (mode == "refw" and tag == "RT"):
            flush()
            low = val.lower()
            cur["entry_type"] = "inproceedings" if ("conf" in low or "proceeding" in low) else ("book" if "book" in low else (low if mode == "ris" else "article"))
        elif mode == "ris" and tag == "ER":
            flush()
        elif tag in ("AU", "A1", "A", "E"):
            auths.append(val)
        elif tag in ("TI", "T1", "T"):
            cur["title"] = val
        elif tag in ("JO", "JF", "T2", "J", "B") and not cur.get("venue"):
            cur["venue"] = val
        elif tag in ("PY", "Y1", "D", "YR"):
            ym = re.search(r"\d{4}", val)
            cur["year"] = ym.group(0) if ym else val
        elif tag in ("VL", "V", "VO"):
            cur["volume"] = val
        elif tag in ("IS", "N"):
            cur["issue"] = val
        elif tag == "SP":
            sp = val
        elif tag in ("EP", "OP"):
            ep = val
        elif tag in ("P", "PP"):
            cur["pages"] = val
        elif tag in ("DO", "R"):
            cur["doi"] = re.sub(r"^https?://doi\.org/", "", val, flags=re.I).lower().strip()
        elif tag in ("ID", "F"):
            cur["key" if tag == "F" else "id"] = val
    flush()
    return [e for e in entries if e.get("title") or e.get("author") or e.get("doi")]


def parse_ris(text: str) -> List[Dict[str, Any]]:
    return _parse_tagged(text, r"^([A-Z0-9]{2})\s+-\s*(.*)$", "ris")


def parse_enw(text: str) -> List[Dict[str, Any]]:
    return _parse_tagged(text, r"^%([A-Za-z0-9])\s+(.*)$", "enw")


def parse_refworks_txt(text: str) -> List[Dict[str, Any]]:
    return _parse_tagged(text, r"^([A-Z0-9]{2})\s+(.*)$", "refw")


def parse_csv_bib(text: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for idx, row in enumerate(csv.DictReader(io.StringIO(text.strip())), 1):
        r = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
        title, author = r.get("title") or r.get("document title") or "", r.get("author") or r.get("authors") or ""
        if title or author:
            out.append({
                "key": r.get("key") or r.get("id") or r.get("cite_key") or f"csv_{idx}",
                "entry_type": (r.get("entry_type") or r.get("type") or "article").lower(),
                "title": title, "author": author, "year": r.get("year") or "",
                "venue": r.get("venue") or r.get("journal") or r.get("booktitle") or "",
                "volume": r.get("volume") or "", "issue": r.get("issue") or r.get("number") or "",
                "pages": r.get("pages") or "", "doi": r.get("doi", "").lower().strip(),
            })
    return out


def _extract_bib_json(data: Any) -> List[Dict[str, Any]]:
    is_rec = lambda x: isinstance(x, dict) and any(str(x.get(k) or "").strip() for k in ("title", "author", "doi", "venue", "journal", "booktitle"))
    if isinstance(data, list):
        return [x for x in data if is_rec(x)]
    if isinstance(data, dict):
        for k in ("entries", "references", "bibliography", "literature"):
            if isinstance(data.get(k), list):
                return [x for x in data[k] if is_rec(x)]
    return []


def _looks_like_bib_text(fp: Path) -> bool:
    try:
        head = fp.read_text(encoding="utf-8", errors="replace")[:1500]
        return bool(re.search(r"^(?:RT|A1|T1|TY|%0|%A)\s+", head, re.M) or re.search(r"^@\w+\s*\{", head.lstrip(), re.M))
    except Exception:
        return False


def _read_single_ms(fp: Path) -> str:
    suf = fp.suffix.lower()
    if suf == ".docx":
        with zipfile.ZipFile(fp) as zf:
            if "word/document.xml" not in zf.namelist():
                return ""
            root = ET.fromstring(zf.read("word/document.xml"))
            return "\n\n".join("".join(t.text or "" for t in p.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip() for p in root.iter() if p.tag.rsplit("}", 1)[-1] == "p")
    if suf == ".pdf":
        if importlib.util.find_spec("pymupdf") is not None or importlib.util.find_spec("fitz") is not None:
            try:
                try:
                    import pymupdf as fitz  # type: ignore
                except ImportError:
                    import fitz  # type: ignore
                doc = fitz.open(str(fp))
                txt = "\n\n".join(doc[i].get_text("text") for i in range(len(doc)))
                doc.close()
                return txt
            except Exception:
                pass
        if shutil.which("pdftotext"):
            proc = subprocess.run(["pdftotext", "-enc", "UTF-8", str(fp), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            if proc.returncode == 0:
                return proc.stdout
        return ""
    return fp.read_text(encoding="utf-8", errors="replace")


def _resolve_manuscript_source(ms_path: Path) -> Tuple[str, Dict[str, Any]]:
    """Read an explicit file or deterministically select primary manuscript in a directory (never raising ValueError)."""
    if not ms_path.exists():
        return "", {"selected_manuscript": None, "status": "missing_file"}
    if not ms_path.is_dir():
        return _read_single_ms(ms_path), {"selected_manuscript": ms_path.name, "other_manuscript_candidates": []}

    cands: List[Path] = []
    for p in sorted(ms_path.rglob("*")):
        if not p.is_file() or p.name.lower() in BLACKLIST_FILES or p.suffix.lower() not in (".md", ".tex", ".txt", ".docx", ".pdf"):
            continue
        if any(h in p.name.lower() for h in NON_MS_HINTS):
            continue
        if p.suffix.lower() in (".md", ".txt"):
            head = p.read_text(encoding="utf-8", errors="replace")[:3000]
            if _looks_like_bib_text(p) or _is_boilerplate(head):
                continue
        cands.append(p)

    if cands:
        def _ms_rank(p: Path) -> Tuple[int, int, int, str]:
            rel = str(p.relative_to(ms_path)).replace("\\", "/").lower()
            is_ms = 0 if any(k in rel for k in ("manuscript", "draft", "paper", "article", "section")) else 1
            ext_prio = {".docx": 0, ".tex": 1, ".md": 2, ".txt": 3, ".pdf": 4}.get(p.suffix.lower(), 5)
            return (is_ms, ext_prio, len(p.parts), rel)

        cands.sort(key=_ms_rank)
        chosen = cands[0]
        others = [str(p.relative_to(ms_path)).replace("\\", "/") for p in cands[1:]]
        meta: Dict[str, Any] = {
            "selected_manuscript": str(chosen.relative_to(ms_path)).replace("\\", "/"),
            "other_manuscript_candidates": others,
        }
        return _read_single_ms(chosen), meta

    if (ms_path / "case.json").is_file():
        try:
            cd = json.loads((ms_path / "case.json").read_text(encoding="utf-8", errors="replace"))
            for k in ("manuscript", "draft", "text", "manuscript_text", "body"):
                if isinstance(cd.get(k), str) and cd[k].strip():
                    return cd[k], {"selected_manuscript": f"case.json:{k}", "other_manuscript_candidates": []}
        except Exception:
            pass
    if (ms_path / "task.md").is_file():
        t = (ms_path / "task.md").read_text(encoding="utf-8", errors="replace")
        cleaned = _strip_boilerplate(t) if _is_boilerplate(t) else t
        return cleaned, {"selected_manuscript": "task.md(embedded_fallback)", "other_manuscript_candidates": []}
    return "", {"selected_manuscript": None, "other_manuscript_candidates": []}


def _read_manuscript_text(ms_path: Path) -> str:
    txt, _ = _resolve_manuscript_source(ms_path)
    return txt


def load_bibliography(bib_path: Path) -> List[Dict[str, Any]]:
    if not bib_path.exists():
        return []
    if bib_path.is_dir():
        ents: List[Dict[str, Any]] = []
        for f in sorted(bib_path.rglob("*")):
            if not f.is_file() or f.name.lower() in BLACKLIST_FILES or any(h in f.name.lower() for h in ("source", "excerpt", "evidence", "notes", "config")):
                continue
            suf = f.suffix.lower()
            if suf in (".bib", ".ris", ".enw", ".csv"):
                ents.extend(load_bibliography(f))
            elif suf == ".json":
                try:
                    ents.extend(_extract_bib_json(json.loads(f.read_text(encoding="utf-8", errors="replace"))))
                except Exception:
                    pass
            elif suf == ".txt" and _looks_like_bib_text(f):
                ents.extend(load_bibliography(f))
        if not ents and (bib_path / "case.json").is_file():
            try:
                cd = json.loads((bib_path / "case.json").read_text(encoding="utf-8", errors="replace"))
                for k in ("references", "bibliography", "entries", "literature"):
                    if isinstance(cd.get(k), list):
                        ents.extend(cd[k])
                for k in ("bib", "bibtex", "refs_text"):
                    if isinstance(cd.get(k), str):
                        ents.extend(parse_bibtex(cd[k]) or parse_ris(cd[k]) or parse_enw(cd[k]))
            except Exception:
                pass
        if not ents and (bib_path / "task.md").is_file():
            t = (bib_path / "task.md").read_text(encoding="utf-8", errors="replace")
            ents.extend(parse_bibtex(t) or parse_ris(t) or parse_enw(t) or parse_refworks_txt(t))
        return ents
    raw, suf = bib_path.read_text(encoding="utf-8", errors="replace"), bib_path.suffix.lower()
    if suf == ".json":
        return _extract_bib_json(json.loads(raw))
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


def _split_authors(author: str) -> List[str]:
    return [a.strip() for a in re.split(r"\s+and\s+|;|；", author.strip()) if a.strip()] if author else []


def _surname(author: str) -> str:
    auths = _split_authors(author)
    if not auths:
        return ""
    f = auths[0]
    return f.split(",", 1)[0].strip().lower() if "," in f else (f.split()[-1].lower() if f.split() else "")


def _in_text_author(author: str) -> str:
    auths = _split_authors(author)
    if not auths:
        return "Unknown"
    s1 = _surname(auths[0]).capitalize() if all(ord(c) < 128 for c in auths[0]) else auths[0]
    if len(auths) == 1:
        return s1
    if len(auths) == 2:
        s2 = _surname(auths[1]).capitalize() if all(ord(c) < 128 for c in auths[1]) else auths[1]
        return f"{s1} & {s2}"
    return f"{s1} et al."


def _pub_priority(ent: Dict[str, Any]) -> Tuple[int, int]:
    et, venue = str(ent.get("entry_type") or "").lower(), str(ent.get("venue") or "").lower()
    is_pre = (et in ("misc", "unpublished", "preprint")) or bool(PREPRINT_HINT_RE.search(venue)) or ("preprint" in str(ent.get("key") or "").lower())
    tier = 1 if is_pre else (3 if (et in ("article", "inproceedings", "conference", "cpaper") and (ent.get("volume") or ent.get("pages"))) else 2)
    return (tier, sum(int(bool(ent.get(k))) for k in ("doi", "venue", "volume", "issue", "pages", "year", "author", "title")) + int(bool(ent.get("doi"))))


def deduplicate_entries(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    canonical, alias_map, merges, conflicts = [], {}, [], []
    for ent in entries:
        ekey, doi = str(ent.get("key") or ""), str(ent.get("doi") or "").strip().lower()
        nt, sur, yr = _norm_title(str(ent.get("title") or "")), _surname(str(ent.get("author") or "")), str(ent.get("year") or "").strip()
        m_idx, reason = None, ""
        for idx, can in enumerate(canonical):
            c_doi, c_nt, c_sur, c_yr = str(can.get("doi") or "").strip().lower(), _norm_title(str(can.get("title") or "")), _surname(str(can.get("author") or "")), str(can.get("year") or "").strip()
            if doi and c_doi and doi == c_doi:
                m_idx, reason = idx, f"exact_doi_match ({doi})"
                break
            if nt and c_nt:
                sim = difflib.SequenceMatcher(None, nt, c_nt).ratio()
                if sim >= 0.88 and (not sur or not c_sur or sur == c_sur):
                    m_idx, reason = idx, f"title_similarity_{sim:.2f}_same_author"
                    break
                if sur and sur == c_sur and yr and yr == c_yr and sim < 0.70:
                    conflicts.append({"keys": [can["key"], ekey], "reason": f"Same author ({sur}) and year ({yr}) but distinct titles (sim={sim:.2f}); kept separate."})
        if m_idx is not None:
            can = canonical[m_idx]
            if _pub_priority(ent) > _pub_priority(can):
                prom, old_k = dict(ent), can["key"]
                for fld in ("doi", "venue", "volume", "issue", "pages", "year", "author", "title"):
                    if not prom.get(fld) and can.get(fld):
                        prom[fld] = can[fld]
                canonical[m_idx] = prom
                for ak, av in list(alias_map.items()):
                    if av == old_k:
                        alias_map[ak] = prom["key"]
                for md in merges:
                    if md.get("kept_key") == old_k:
                        md["kept_key"] = prom["key"]
                alias_map[old_k] = alias_map[ekey] = prom["key"]
                merges.append({"kept_key": prom["key"], "merged_key": old_k, "reason": f"{reason}; formal_version_promoted"})
            else:
                for fld in ("doi", "venue", "volume", "issue", "pages", "year", "author", "title"):
                    if not can.get(fld) and ent.get(fld):
                        can[fld] = ent[fld]
                alias_map[ekey] = can["key"]
                merges.append({"kept_key": can["key"], "merged_key": ekey, "reason": reason})
        else:
            canonical.append(dict(ent))
            alias_map[ekey] = ekey

    by_ay: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for ent in canonical:
        ay = (_surname(str(ent.get("author") or "")), str(ent.get("year") or "").strip())
        if ay[0] and ay[1]:
            by_ay.setdefault(ay, []).append(ent)
    for ay, grp in by_ay.items():
        if len(grp) > 1:
            for i, ent in enumerate(grp):
                ent["year_label"] = f"{ay[1]}{chr(ord('a') + i)}"
    return {"canonical_entries": canonical, "alias_map": alias_map, "merge_decisions": merges, "non_merge_conflicts": conflicts}


def _compress_numbers(nums: List[int], style: str) -> str:
    s = sorted(set(nums))
    if not s:
        return ""
    if style.lower() == "ieee":
        return ", ".join(f"[{n}]" for n in s)
    groups: List[Tuple[int, int]] = []
    a = b = s[0]
    for n in s[1:]:
        if n == b + 1:
            b = n
        else:
            groups.append((a, b))
            a = b = n
    groups.append((a, b))
    return "[" + ", ".join(f"{x}-{y}" if y - x >= 2 else (f"{x}, {y}" if y == x + 1 else str(x)) for x, y in groups) + "]"


def format_reference(entry: Dict[str, Any], num: int, style: str = "gbt7714") -> str:
    authors, title = entry.get("author") or "Unknown", entry.get("title") or "Untitled"
    venue, year = entry.get("venue") or "Unreported Venue", entry.get("year_label") or entry.get("year") or "n.d."
    vol, issue, pages, doi = entry.get("volume", ""), entry.get("issue") or "", entry.get("pages", ""), entry.get("doi", "")
    st = style.lower()
    if st in ("apa", "chicago", "harvard"):
        vp = f", {vol}" + (f"({issue})" if issue else "") if vol else ""
        return f"{authors} ({year}). {title}. {venue}{vp}{f', {pages}' if pages else ''}.{f' https://doi.org/{doi}' if doi else ''}"
    if st in ("ieee", "vancouver"):
        return f"[{num}] {authors}, \"{title},\" {venue}{f', vol. {vol}' if vol else ''}{f', no. {issue}' if issue else ''}{f', pp. {pages}' if pages else ''}, {year}{f', doi: {doi}' if doi else ''}."
    if st == "bibtex":
        et, k = entry.get("entry_type") or "article", entry.get("key") or f"ref{num}"
        parts = [f"  author = {{{authors}}}", f"  title = {{{title}}}", f"  year = {{{entry.get('year') or ''}}}"]
        if venue != "Unreported Venue":
            parts.append(f"  {'booktitle' if et in ('inproceedings', 'conference') else 'journal'} = {{{venue}}}")
        for fld, val in (("volume", vol), ("pages", pages), ("doi", doi)):
            if val:
                parts.append(f"  {fld} = {{{val}}}")
        return f"@{et}{{{k},\n" + ",\n".join(parts) + "\n}"
    et = str(entry.get("entry_type", "")).lower()
    tcode = "C" if et in ("inproceedings", "conference", "cpaper") else ("M" if et in ("book", "inbook") else ("D" if "thesis" in et else ("EB/OL" if "arxiv" in venue.lower() else "J")))
    auths = _split_authors(authors)
    gbt_auth = (", ".join(auths[:3]) + (", 等" if any("\u4e00" <= c <= "\u9fff" for c in authors) else ", et al")) if len(auths) > 3 else (", ".join(auths) or "Unknown")
    loc = f"{year}" + (f", {vol}" + (f"({issue})" if issue else "") if vol else "") + (f": {pages}" if pages else "")
    return f"[{num}] {gbt_auth}. {title}[{tcode}]. {venue}, {loc}." + (f" DOI: {doi}." if doi else "")


def _parse_bracket_nums(inner: str, max_ref: int) -> List[int]:
    nums: List[int] = []
    for part in (p.strip() for p in re.split(r"\s*,\s*", inner) if p.strip()):
        if "-" in part or "–" in part:
            b = [x.strip() for x in re.split(r"[-–]", part)]
            if len(b) != 2 or not b[0].isdigit() or not b[1].isdigit() or int(b[0]) <= 0 or int(b[1]) < int(b[0]) or int(b[1]) - int(b[0]) > 50 or int(b[1]) > max(500, max_ref + 50):
                return []
            nums.extend(range(int(b[0]), int(b[1]) + 1))
        elif part.isdigit():
            v = int(part)
            if v <= 0 or (1900 <= v <= 2100 and max_ref < 1900):
                return []
            nums.append(v)
        else:
            return []
    return nums


def _build_explicit_num_map(refs_tail: str, bib: List[Dict[str, Any]], alias_map: Dict[str, str], exp_map: Optional[Dict[int, str]]) -> Tuple[Dict[int, str], Dict[int, str]]:
    ref_lines: Dict[int, str] = {}
    for line in refs_tail.splitlines():
        if m := re.match(r"^\s*\[(\d+)\]\s*(.+)$", line.strip()):
            ref_lines[int(m.group(1))] = m.group(2).strip()
    if exp_map:
        return {int(k): alias_map.get(str(v), str(v)) for k, v in exp_map.items()}, ref_lines
    if bib and all(str(e.get("ref_number") or e.get("cite_number") or "").isdigit() for e in bib):
        return {int(e.get("ref_number") or e.get("cite_number")): alias_map.get(str(e.get("key") or ""), str(e.get("key") or "")) for e in bib if e.get("key")}, ref_lines
    if ref_lines and bib:
        mapped: Dict[int, str] = {}
        for num, rtxt in ref_lines.items():
            rlow, rnorm, best_k, best_s = rtxt.lower(), _norm_title(rtxt), "", 0.0
            for e in bib:
                ek, doi, nt = str(e.get("key") or ""), str(e.get("doi") or "").lower().strip(), _norm_title(str(e.get("title") or ""))
                if doi and doi in rlow:
                    best_k, best_s = alias_map.get(ek, ek), 1.0
                    break
                if nt and len(nt) >= 6 and nt in rnorm:
                    best_k, best_s = alias_map.get(ek, ek), 0.95
                    break
                if nt and (sim := difflib.SequenceMatcher(None, nt, rnorm[: max(len(nt), 80)]).ratio()) > best_s:
                    best_s, best_k = sim, alias_map.get(ek, ek)
            if best_k and best_s >= 0.72:
                mapped[num] = best_k
        return mapped, ref_lines
    return {}, ref_lines


def sync_manuscript_and_bib(manuscript_text: str, bib_entries: List[Dict[str, Any]], style: str = "gbt7714", explicit_num_map: Optional[Dict[int, str]] = None) -> Dict[str, Any]:
    dedup = deduplicate_entries(bib_entries)
    can_map, alias_map = {e["key"]: e for e in dedup["canonical_entries"]}, dedup["alias_map"]
    m_split = re.search(r"(?im)^(?:#{1,3}\s*|\*\*|\\section\*?\{)?(?:References|Bibliography|参考文献)\b.*$", manuscript_text)
    body, refs_tail = (manuscript_text[: m_split.start()], manuscript_text[m_split.start() :]) if m_split else (manuscript_text, "")
    num_map, ref_lines = _build_explicit_num_map(refs_tail, bib_entries, alias_map, explicit_num_map)

    order_keys: List[str] = []
    dangling: List[str] = []
    skip_reason, num_diag = "", {}
    is_ay = style.lower() in ("apa", "chicago", "harvard")

    def reg(rk: str) -> Optional[str]:
        ck = alias_map.get(rk, rk)
        if ck not in can_map:
            dangling.append(rk)
            return None
        if ck not in order_keys:
            order_keys.append(ck)
        return ck

    mode = "cite_key_sync"
    if CITE_CMD_RE.search(body):
        def repl_cite(m: re.Match[str]) -> str:
            cmd = (m.group(1) or "").lower()
            res = [ck for rk in (k.strip() for k in m.group(2).split(",") if k.strip()) if (ck := reg(rk))]
            if not res:
                return m.group(0)
            if is_ay:
                if cmd == "author":
                    return "; ".join(_in_text_author(can_map[ck].get("author", "")) for ck in res)
                return "(" + "; ".join(f"{_in_text_author(can_map[ck].get('author', ''))}, {can_map[ck].get('year_label') or can_map[ck].get('year') or 'n.d.'}" for ck in res) + ")"
            return _compress_numbers([order_keys.index(ck) + 1 for ck in res], style)
        synced_body = CITE_CMD_RE.sub(repl_cite, body)
    elif BRACKET_CITE_RE.search(body):
        max_hint = max(list(num_map.keys()) + list(ref_lines.keys()) + [len(bib_entries)], default=0)
        cited_nums = [n for bm in BRACKET_CITE_RE.finditer(body) for n in _parse_bracket_nums(bm.group(1), max_hint)]
        if num_map and cited_nums and all(n in num_map and num_map[n] in can_map for n in cited_nums):
            mode = "explicit_numbered_sync"
            def repl_br(m: re.Match[str]) -> str:
                old = _parse_bracket_nums(m.group(1), max_hint)
                res = []
                for on in old:
                    if (ck := num_map.get(on)) and ck in can_map:
                        if ck not in order_keys:
                            order_keys.append(ck)
                        res.append(ck)
                if not res:
                    return m.group(0)
                if is_ay:
                    return "(" + "; ".join(f"{_in_text_author(can_map[ck].get('author', ''))}, {can_map[ck].get('year_label') or can_map[ck].get('year') or 'n.d.'}" for ck in res) + ")"
                return _compress_numbers([order_keys.index(ck) + 1 for ck in res], style)
            synced_body = BRACKET_CITE_RE.sub(repl_br, body)
        else:
            mode, synced_body = "read_only_diagnostics", body
            seen, ooo = [], []
            for n in cited_nums:
                if n not in seen:
                    if seen and n < max(seen):
                        ooo.append(f"[{n}] after [{max(seen)}]")
                    seen.append(n)
            num_diag = {"first_appearance_order": seen, "out_of_order": ooo, "has_numbered_refs_section": bool(ref_lines), "dangling_against_refs_section": [n for n in seen if ref_lines and n not in ref_lines]}
            skip_reason = "No explicit numbered reference list mapping covering all cited [N]; body preserved untouched (never guess [N] from .bib order)."
    else:
        synced_body = body

    final_keys = sorted(order_keys, key=lambda ck: (_surname(str(can_map[ck].get("author") or "")), str(can_map[ck].get("year_label") or can_map[ck].get("year") or ""), str(can_map[ck].get("title") or "").lower())) if is_ay else order_keys
    refs_out = [{"number": i, "key": ck, "doi": can_map[ck].get("doi") or "unreported", "formatted": format_reference(can_map[ck], i, style=style)} for i, ck in enumerate(final_keys, 1)]
    p_warn = [f"Paragraph {i}: multiple citations clustered at paragraph end ({m.group(1)})." for i, p in enumerate(re.split(r"\r?\n\s*\r?\n", synced_body.strip()), 1) if (m := PARA_END_DUMP_RE.search(p)) and p.count(".") + p.count("。") >= 2]
    out: Dict[str, Any] = {"mode": mode, "style": style, "synced_manuscript": synced_body + refs_tail, "references": refs_out, "dangling_keys": sorted(set(dangling)), "uncited_keys": [k for k in can_map if k not in order_keys], "dedup": dedup, "placement_warnings": p_warn}
    if skip_reason:
        out["bracket_remap_skipped_reason"] = skip_reason
        out["numeric_diagnostics"] = num_diag
    return out


def _extract_contract_keys(cd: Dict[str, Any]) -> List[str]:
    oc = cd.get("output_contract")
    if isinstance(oc, dict):
        for k in ("required", "required_fields", "fields"):
            if isinstance(oc.get(k), list):
                return [str(x) for x in oc[k]]
        if isinstance(oc.get("properties"), dict):
            return [str(x) for x in oc["properties"].keys()]
        return [str(x) for x in oc.keys() if str(x) not in {"type", "format", "description", "title"}]
    return [str(x) for x in oc] if isinstance(oc, list) else []


def audit_result(result_path: Path, case_path: Optional[Path] = None, strict: bool = False) -> Dict[str, Any]:
    errors, warnings = [], []
    if not result_path.is_file():
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Missing result file: {result_path}"], "warnings": []}
    try:
        res = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": [f"Invalid UTF-8 JSON: {exc}"], "warnings": []}
    if not isinstance(res, dict):
        return {"valid": False, "error_count": 1, "warning_count": 0, "errors": ["Root JSON must be an object."], "warnings": []}

    req_keys: List[str] = []
    if case_path and case_path.is_file():
        try:
            cd = json.loads(case_path.read_text(encoding="utf-8"))
        except Exception:
            cd = {}
        if cd.get("case_id") and res.get("case_id") != cd["case_id"]:
            errors.append(f"case_id mismatch: expected {cd['case_id']!r}, got {res.get('case_id')!r}")
        req_keys = _extract_contract_keys(cd)
        for k in req_keys:
            if k not in res:
                errors.append(f"Missing output_contract field: {k!r}")

    if res.get("status") not in VALID_STATUSES:
        errors.append(f"Invalid status: {res.get('status')!r}")

    diag = errors if strict else warnings
    if not any(k in res for k in ("uncertainty", "uncertainties", "limitations", "author_confirmation_needed")):
        diag.append("Recommended adding an explicit 'uncertainty' field.")

    manuscript = next((str(res[k]).strip() for k in ("synced_manuscript", "manuscript", "edited_manuscript", "revised_text", "output_text", "text") if isinstance(res.get(k), str) and str(res[k]).strip()), "")
    refs = res.get("references") or res.get("bibliography") or []
    refs = refs if isinstance(refs, list) else []
    if res.get("status") == "success" and (not manuscript or not refs) and (not req_keys or bool(set(req_keys) & {"synced_manuscript", "references"})):
        diag.append("status='success' has empty synced_manuscript or references.")

    is_ay = str(res.get("style") or "").lower() in ("apa", "chicago", "harvard")
    ref_nums = [int(r["number"]) for r in refs if isinstance(r, dict) and isinstance(r.get("number"), int)]
    max_ref = max(ref_nums) if ref_nums else 0
    if not is_ay and ref_nums and ref_nums != list(range(1, len(ref_nums) + 1)):
        diag.append(f"Reference numbering not continuous 1..{len(ref_nums)}: {ref_nums}")

    cited_order: List[int] = []
    if manuscript:
        for m in BRACKET_CITE_RE.finditer(manuscript):
            for num in _parse_bracket_nums(m.group(1), max_ref):
                if ref_nums and num not in ref_nums:
                    diag.append(f"Dangling in-text citation [{num}] missing from references.")
                if num not in cited_order:
                    if not is_ay and cited_order and num < max(cited_order):
                        diag.append(f"Out-of-order first citation [{num}] after [{max(cited_order)}].")
                    cited_order.append(num)
        if CITE_CMD_RE.search(manuscript):
            diag.append("Unresolved \\cite{...} marker remains in synced_manuscript.")
        if IN_BODY_CMP_RE.search(manuscript):
            diag.append("In-body comparison/meta gain heading detected; deliverable must be clean.")
        if (dumps := PARA_END_DUMP_RE.findall(manuscript)):
            warnings.append(f"Potential paragraph-end citation cluster ({dumps[:3]}).")
    if (orphans := [n for n in ref_nums if n not in cited_order]):
        warnings.append(f"Uncited reference list entries: {orphans}")

    return {"valid": len(errors) == 0, "error_count": len(errors), "warning_count": len(warnings), "cited_count": len(cited_order), "reference_count": len(refs), "errors": errors, "warnings": warnings}


def main() -> None:
    parser = argparse.ArgumentParser(description="Citation deduplication, safe sync, and non-blocking audit.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_s = sub.add_parser("sync")
    p_s.add_argument("--manuscript", type=Path, required=True)
    p_s.add_argument("--bib", type=Path, required=True)
    p_s.add_argument("--style", type=str, default="gbt7714")
    p_s.add_argument("--ref-map", type=Path, default=None)
    p_s.add_argument("--out", type=Path, required=True)
    p_a = sub.add_parser("audit")
    p_a.add_argument("--result", type=Path, required=True)
    p_a.add_argument("--case", type=Path, default=None)
    p_a.add_argument("--strict", action="store_true")

    args = parser.parse_args()
    if args.cmd == "sync":
        mtxt, ms_meta = _resolve_manuscript_source(args.manuscript)
        exp_map = {int(k): str(v) for k, v in json.loads(args.ref_map.read_text(encoding="utf-8")).items() if str(k).isdigit()} if args.ref_map and args.ref_map.is_file() else None
        res = sync_manuscript_and_bib(mtxt, load_bibliography(args.bib), style=args.style, explicit_num_map=exp_map)
        res["manuscript_selection"] = ms_meta
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        summary = {"status": "ok", "mode": res["mode"], "selected_manuscript": ms_meta.get("selected_manuscript"), "other_manuscript_candidates": ms_meta.get("other_manuscript_candidates", []), "references": len(res["references"]), "merged": len(res["dedup"]["merge_decisions"]), "non_merge_conflicts": len(res["dedup"]["non_merge_conflicts"]), "dangling": res["dangling_keys"], "placement_warnings": res["placement_warnings"]}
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
