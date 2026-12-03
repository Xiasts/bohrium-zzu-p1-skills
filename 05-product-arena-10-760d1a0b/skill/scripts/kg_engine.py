#!/usr/bin/env python3
"""Corpus loader (JSON, Markdown, TXT, JATS/XML), multi-paper provenance indexer,
query engine, and GraphML/JSON exporter for Challenge 05 (product-arena-10-760d1a0b).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional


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


def _infer_source_id(obj: Dict[str, Any], fallback: str, parent_hint: str = "") -> str:
    """Infer source_id honestly from item/parent markers without forcing 'primary' over secondary cues."""
    explicit = obj.get("source_id") or obj.get("paper_id") or obj.get("doc_id") or obj.get("source")
    if explicit:
        return str(explicit).strip()
    role = str(obj.get("role") or obj.get("paper") or obj.get("document") or "").strip().lower()
    if role:
        if "secondary" in role or role in {"paper2", "paper_2", "p2", "second"}:
            return "secondary"
        if "primary" in role or role in {"paper1", "paper_1", "p1", "first"}:
            return "primary"
        return role
    marker_blob = " ".join(
        str(obj.get(k) or "")
        for k in ("section", "title", "origin", "file", "filename", "publisher", "paragraph_id", "para_id", "id")
    ).lower()
    if re.search(r"\b(?:secondary|paper[\s_-]?2|jats-p2|p2[-_])\b", marker_blob):
        return "secondary"
    if re.search(r"\b(?:primary|paper[\s_-]?1|jats-p1|p1[-_])\b", marker_blob):
        return "primary"
    return parent_hint or fallback


def _extract_paragraphs_from_obj(obj: Any, default_source_id: str, parent_hint: str = "") -> List[Dict[str, Any]]:
    paras: List[Dict[str, Any]] = []
    if isinstance(obj, list):
        for idx, it in enumerate(obj, 1):
            if isinstance(it, dict):
                if str(it.get("text") or "").strip():
                    sid = _infer_source_id(it, default_source_id, parent_hint=parent_hint)
                    paras.append({
                        "source_id": sid,
                        "paragraph_id": str(it.get("paragraph_id") or it.get("para_id") or it.get("id") or f"p_{idx:03d}"),
                        "section": it.get("section") or "",
                        "text": str(it["text"]).strip(),
                    })
                else:
                    sub_hint = _infer_source_id(it, default_source_id, parent_hint=parent_hint)
                    paras.extend(_extract_paragraphs_from_obj(it, default_source_id, parent_hint=sub_hint))
    elif isinstance(obj, dict):
        sid = _infer_source_id(obj, default_source_id, parent_hint=parent_hint)
        docs = obj.get("documents") or obj.get("papers") or obj.get("sources") or obj.get("articles")
        if isinstance(docs, list):
            for doc_item in docs:
                if isinstance(doc_item, dict):
                    doc_sid = _infer_source_id(doc_item, sid, parent_hint=sid)
                    paras.extend(_extract_paragraphs_from_obj(doc_item, doc_sid, parent_hint=doc_sid))
        items = obj.get("paragraphs") or obj.get("sections") or obj.get("content") or obj.get("items")
        if isinstance(items, list):
            for idx, it in enumerate(items, 1):
                if isinstance(it, dict) and str(it.get("text") or "").strip():
                    item_sid = _infer_source_id(it, sid, parent_hint=sid)
                    paras.append({
                        "source_id": item_sid,
                        "paragraph_id": str(it.get("paragraph_id") or it.get("para_id") or it.get("id") or f"p_{idx:03d}"),
                        "section": it.get("section") or "",
                        "text": str(it["text"]).strip(),
                    })
                elif isinstance(it, str) and it.strip():
                    paras.append({"source_id": sid, "paragraph_id": f"p_{idx:03d}", "section": "", "text": it.strip()})
        elif not docs:
            # Handle source-keyed dict format e.g. {"primary": [...], "secondary": [...]}
            for k, v in obj.items():
                if isinstance(v, (list, dict)):
                    kl = str(k).lower()
                    key_hint = "secondary" if ("secondary" in kl or kl in {"paper2", "paper_2"}) else (
                        "primary" if ("primary" in kl or kl in {"paper1", "paper_1"}) else str(k)
                    )
                    paras.extend(_extract_paragraphs_from_obj(v, key_hint, parent_hint=key_hint))
    return paras


def _extract_jats_xml_paragraphs(xml_path: Path, source_id: str) -> List[Dict[str, Any]]:
    """Extract JATS XML paragraphs preserving native <p id="..."> paragraph IDs."""
    paras: List[Dict[str, Any]] = []
    try:
        root = ET.fromstring(xml_path.read_text(encoding="utf-8", errors="replace"))
    except ET.ParseError:
        return paras

    def strip_ns(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    idx = 0
    def walk(node: ET.Element, cur_sec: str) -> None:
        nonlocal idx
        t = strip_ns(node.tag)
        if t == "sec":
            title_el = next((ch for ch in node if strip_ns(ch.tag) == "title"), None)
            sec_name = "".join(title_el.itertext()).strip() if title_el is not None else cur_sec
            for ch in node:
                walk(ch, sec_name)
            return
        if t == "p":
            txt = re.sub(r"\s+", " ", "".join(node.itertext())).strip()
            if txt:
                idx += 1
                pid = node.attrib.get("id") or f"{source_id}_p{idx:03d}"
                paras.append({"source_id": source_id, "paragraph_id": pid, "section": cur_sec, "text": txt})
            return
        for ch in node:
            walk(ch, cur_sec)

    walk(root, "")
    return paras


def index_corpus(input_dir: Path) -> Dict[str, Any]:
    """Load and index multi-paper materials cleanly while preserving distinct paper metadata."""
    manifest_path = input_dir / "corpus-manifest.json"
    material_path = input_dir / "material.json"
    primary_path = input_dir / "primary-material.json"
    secondary_path = input_dir / "secondary-material.json"
    secondary_xml = input_dir / "secondary-publisher.xml"

    papers: List[Dict[str, Any]] = []
    paragraphs: List[Dict[str, Any]] = []
    seen_keys = set()

    def add_paras(plist: List[Dict[str, Any]]) -> None:
        for p in plist:
            key = (p["source_id"], p["paragraph_id"])
            if key not in seen_keys:
                seen_keys.add(key)
                paragraphs.append(p)

    if manifest_path.is_file():
        mdata = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = mdata if isinstance(mdata, list) else mdata.get("papers") or mdata.get("documents") or mdata.get("sources") or []
        for idx, e in enumerate(entries):
            if isinstance(e, dict):
                papers.append({
                    "source_id": e.get("source_id") or e.get("id") or e.get("role") or f"paper_{idx+1}",
                    "role": e.get("role") or ("primary" if idx == 0 else "secondary"),
                    "doi": e.get("doi"),
                    "title": e.get("title"),
                    "authors": e.get("authors"),
                    "license": e.get("license"),
                    "sha256": e.get("sha256") or e.get("hash"),
                })

    if material_path.is_file():
        add_paras(_extract_paragraphs_from_obj(json.loads(material_path.read_text(encoding="utf-8")), "primary"))
    if primary_path.is_file():
        add_paras(_extract_paragraphs_from_obj(json.loads(primary_path.read_text(encoding="utf-8")), "primary"))
    if secondary_path.is_file():
        add_paras(_extract_paragraphs_from_obj(json.loads(secondary_path.read_text(encoding="utf-8")), "secondary"))
    if secondary_xml.is_file():
        add_paras(_extract_jats_xml_paragraphs(secondary_xml, "secondary"))

    if not paragraphs:
        for f in sorted(input_dir.rglob("*")):
            if f.is_file() and f.name not in ("case.json", "task.md", "corpus-manifest.json"):
                suf = f.suffix.lower()
                if suf == ".json":
                    add_paras(_extract_paragraphs_from_obj(json.loads(f.read_text(encoding="utf-8")), f.stem))
                elif suf == ".xml":
                    add_paras(_extract_jats_xml_paragraphs(f, f.stem))
                elif suf == ".docx":
                    import zipfile
                    try:
                        with zipfile.ZipFile(f) as zf:
                            if "word/document.xml" in zf.namelist():
                                root = ET.fromstring(zf.read("word/document.xml"))
                                for idx, p_el in enumerate(root.iter(), 1):
                                    if p_el.tag.rsplit("}", 1)[-1] == "p":
                                        pt = "".join(t.text or "" for t in p_el.iter() if t.tag.rsplit("}", 1)[-1] == "t").strip()
                                        if pt:
                                            add_paras([{"source_id": f.stem, "paragraph_id": f"{f.stem}_p{idx:03d}", "section": "", "text": pt}])
                    except Exception:
                        pass
                elif suf in (".md", ".txt"):
                    chunks = re.split(r"\r?\n\s*\r?\n", f.read_text(encoding="utf-8", errors="replace").strip())
                    for idx, ch in enumerate(chunks, 1):
                        if ch.strip():
                            add_paras([{"source_id": f.stem, "paragraph_id": f"{f.stem}_p{idx:03d}", "section": "", "text": ch.strip()}])

    if not paragraphs:
        for fb in ("case.json", "task.md"):
            fp = input_dir / fb
            if not fp.is_file():
                continue
            if fb == "case.json":
                try:
                    cd = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
                    if isinstance(cd, dict):
                        cd = {k: v for k, v in cd.items() if k not in ("output_contract", "case_id", "schema_version")}
                    add_paras(_extract_paragraphs_from_obj(cd, "case"))
                except Exception:
                    pass
            else:
                chunks = re.split(r"\r?\n\s*\r?\n", fp.read_text(encoding="utf-8", errors="replace").strip())
                for idx, ch in enumerate(chunks, 1):
                    if ch.strip():
                        add_paras([{"source_id": "task", "paragraph_id": f"task_p{idx:03d}", "section": "", "text": ch.strip()}])

    by_source: Dict[str, int] = {}
    for p in paragraphs:
        by_source[p["source_id"]] = by_source.get(p["source_id"], 0) + 1

    return {
        "status": "ok" if paragraphs else "empty_corpus",
        "input_dir": str(input_dir),
        "papers": papers,
        "source_paragraph_counts": by_source,
        "total_paragraphs": len(paragraphs),
        "paragraphs": paragraphs,
    }


def execute_queries(kg: Dict[str, Any], queries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Run real deterministic graph queries against kg['nodes'] and kg['edges'] and return matched subgraphs + evidence."""
    nodes = {n["node_id"]: n for n in kg.get("nodes", []) if isinstance(n, dict) and n.get("node_id")}
    edges = [e for e in kg.get("edges", []) if isinstance(e, dict)]
    results: List[Dict[str, Any]] = []

    for idx, q in enumerate(queries, 1):
        qid = q.get("query_id") or f"Q{idx}"
        qtype = q.get("type", "entity_neighborhood")
        target = str(q.get("entity") or q.get("target") or "").strip().lower()
        target_b = str(q.get("target_b") or "").strip().lower()
        rel_filter = str(q.get("relation") or "").strip().lower()

        def match_node(nid: str, term: str) -> bool:
            if not term:
                return False
            nd = nodes.get(nid)
            if not nd:
                return False
            names = [str(nd.get("label", "")), str(nid)] + [str(a) for a in (nd.get("aliases") or [])]
            return any(term in nm.lower() for nm in names if nm)

        if qtype == "entity_pair_check":
            matched_edges = [
                e for e in edges
                if ((match_node(e.get("source", ""), target) and match_node(e.get("target", ""), target_b))
                    or (match_node(e.get("source", ""), target_b) and match_node(e.get("target", ""), target)))
                and (not rel_filter or str(e.get("relation", "")).lower() == rel_filter)
            ]
            status = "supported" if matched_edges else "not_established_in_graph"
            sub_node_ids = {e["source"] for e in matched_edges} | {e["target"] for e in matched_edges}
            results.append({
                "query_id": qid,
                "question": q.get("question", ""),
                "type": qtype,
                "answer_status": status,
                "matched_nodes": [nodes[nid] for nid in sorted(sub_node_ids) if nid in nodes],
                "matched_edges": matched_edges,
                "note": "No direct evidence-backed edge connects these objects in the corpus." if not matched_edges else f"Found {len(matched_edges)} evidence-backed edge(s).",
            })
        elif qtype == "cross_paper_contrast":
            matched_nodes = [nd for nid, nd in nodes.items() if match_node(nid, target)]
            nid_set = {nd["node_id"] for nd in matched_nodes}
            matched_edges = [
                e for e in edges
                if (e.get("source") in nid_set or e.get("target") in nid_set)
                and (not rel_filter or str(e.get("relation", "")).lower() == rel_filter)
            ]
            sources_seen = sorted({str(ev.get("source_id")) for nd in matched_nodes for ev in (nd.get("evidence") or []) if ev.get("source_id")}
                                  | {str(ev.get("source_id")) for e in matched_edges for ev in (e.get("evidence") or []) if ev.get("source_id")})
            results.append({
                "query_id": qid,
                "question": q.get("question", ""),
                "type": qtype,
                "answer_status": "cross_paper_evidence" if len(sources_seen) >= 2 else ("single_paper_only" if sources_seen else "not_found"),
                "sources_covered": sources_seen,
                "matched_nodes": matched_nodes,
                "matched_edges": matched_edges,
            })
        elif qtype in ("two_hop", "path"):
            cond_filter = str(q.get("condition") or "").strip().lower()
            src_ids = {nid for nid in nodes if match_node(nid, target)}
            dst_ids = {nid for nid in nodes if match_node(nid, target_b)}
            paths: List[List[str]] = []
            matched_edges: List[Dict[str, Any]] = []
            for e1 in edges:
                if cond_filter and cond_filter not in str(e1.get("conditions", "")).lower():
                    continue
                if e1.get("source") in src_ids:
                    mid = e1.get("target")
                    for e2 in edges:
                        if e2.get("source") == mid and e2.get("target") in dst_ids:
                            paths.append([e1["source"], mid, e2["target"]])
                            matched_edges.extend([e1, e2])
            sub_ids = {nid for p in paths for nid in p}
            results.append({
                "query_id": qid,
                "question": q.get("question", ""),
                "type": qtype,
                "answer_status": "path_found" if paths else "not_established_in_graph",
                "paths": paths,
                "matched_nodes": [nodes[nid] for nid in sorted(sub_ids) if nid in nodes],
                "matched_edges": matched_edges,
            })
        elif qtype == "condition_filter":
            cond_filter = str(q.get("condition") or target).strip().lower()
            matched_edges = [
                e for e in edges
                if cond_filter in str(e.get("conditions", "")).lower()
                and (not rel_filter or str(e.get("relation", "")).lower() == rel_filter)
            ]
            sub_ids = {e["source"] for e in matched_edges} | {e["target"] for e in matched_edges}
            results.append({
                "query_id": qid,
                "question": q.get("question", ""),
                "type": qtype,
                "answer_status": "found" if matched_edges else "not_found",
                "matched_nodes": [nodes[nid] for nid in sorted(sub_ids) if nid in nodes],
                "matched_edges": matched_edges,
            })
        else:
            matched_nodes = [nd for nid, nd in nodes.items() if match_node(nid, target)]
            nid_set = {nd["node_id"] for nd in matched_nodes}
            matched_edges = [
                e for e in edges
                if (e.get("source") in nid_set or e.get("target") in nid_set)
                and (not rel_filter or str(e.get("relation", "")).lower() == rel_filter)
            ]
            neighbor_ids = {e["source"] for e in matched_edges} | {e["target"] for e in matched_edges} | nid_set
            results.append({
                "query_id": qid,
                "question": q.get("question", ""),
                "type": qtype,
                "answer_status": "found" if matched_nodes else "not_found",
                "matched_nodes": [nodes[nid] for nid in sorted(neighbor_ids) if nid in nodes],
                "matched_edges": matched_edges,
            })
    return results


def export_graphml(kg: Dict[str, Any]) -> str:
    """Export knowledge graph to readable GraphML with source_ids and labels."""
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
        '  <key id="label" for="node" attr.name="label" attr.type="string"/>',
        '  <key id="ntype" for="node" attr.name="entity_type" attr.type="string"/>',
        '  <key id="sources" for="node" attr.name="source_ids" attr.type="string"/>',
        '  <key id="rel" for="edge" attr.name="relation" attr.type="string"/>',
        '  <key id="esrc" for="edge" attr.name="source_id" attr.type="string"/>',
        '  <graph id="LiteratureKG" edgedefault="directed">',
    ]
    for nd in kg.get("nodes", []):
        nid = html.escape(str(nd.get("node_id", "")))
        lbl = html.escape(str(nd.get("label", "")))
        et = html.escape(str(nd.get("entity_type", "")))
        srcs = html.escape(",".join(sorted({str(ev.get("source_id", "")) for ev in (nd.get("evidence") or []) if ev.get("source_id")})))
        lines.append(f'    <node id="{nid}"><data key="label">{lbl}</data><data key="ntype">{et}</data><data key="sources">{srcs}</data></node>')
    for idx, e in enumerate(kg.get("edges", []), 1):
        eid = html.escape(str(e.get("edge_id") or f"e{idx}"))
        s = html.escape(str(e.get("source", "")))
        t = html.escape(str(e.get("target", "")))
        r = html.escape(str(e.get("relation", "")))
        esrc = html.escape(",".join(sorted({str(ev.get("source_id", "")) for ev in (e.get("evidence") or []) if ev.get("source_id")})))
        lines.append(f'    <edge id="{eid}" source="{s}" target="{t}"><data key="rel">{r}</data><data key="esrc">{esrc}</data></edge>')
    lines.extend(["  </graph>", "</graphml>"])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Index multi-paper corpus or execute queries/GraphML export on KG.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Index corpus-manifest.json / material.json / primary+secondary JSON/XML")
    p_idx.add_argument("input_dir", type=Path)
    p_idx.add_argument("--out", type=Path, required=True)

    p_q = sub.add_parser("query", help="Execute queries on knowledge_graph inside result.json and optionally export GraphML")
    p_q.add_argument("--kg-json", type=Path, required=True)
    p_q.add_argument("--queries-json", type=Path, required=True)
    p_q.add_argument("--out", type=Path, required=True)
    p_q.add_argument("--export-graphml", type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == "index":
        res = index_corpus(args.input_dir)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        safe_print_json({"status": res["status"], "papers": len(res["papers"]), "total_paragraphs": res["total_paragraphs"], "source_counts": res["source_paragraph_counts"]})
    elif args.cmd == "query":
        kg_root = json.loads(args.kg_json.read_text(encoding="utf-8"))
        kg = kg_root.get("knowledge_graph") or kg_root
        queries = json.loads(args.queries_json.read_text(encoding="utf-8"))
        q_res = execute_queries(kg, queries if isinstance(queries, list) else queries.get("queries", []))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(q_res, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.export_graphml:
            args.export_graphml.parent.mkdir(parents=True, exist_ok=True)
            args.export_graphml.write_text(export_graphml(kg), encoding="utf-8")
        safe_print_json({"status": "ok", "executed_queries": len(q_res)})


if __name__ == "__main__":
    main()
