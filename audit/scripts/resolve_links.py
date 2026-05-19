#!/usr/bin/env python3
"""Resolve canonical links for bib entries without using model knowledge."""
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def clean_title(title: str) -> str:
    t = re.sub(r"\$[^$]+\$", "", title)
    t = re.sub(r"[{}\\]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def arxiv_search_by_title(title: str) -> dict | None:
    q = f'ti:"{clean_title(title)[:200]}"'
    url = (
        "http://export.arxiv.org/api/query?"
        + urllib.parse.urlencode({"search_query": q, "max_results": 3, "sortBy": "relevance"})
    )
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = resp.read()
    except Exception:
        return None
    root = ET.fromstring(data)
    entries = root.findall("atom:entry", ATOM_NS)
    if not entries:
        return None
    best = entries[0]
    arxiv_id = best.find("atom:id", ATOM_NS)
    if arxiv_id is None or not arxiv_id.text:
        return None
    m = re.search(r"arxiv\.org/abs/(.+)$", arxiv_id.text)
    if not m:
        return None
    aid = m.group(1)
    authors = [
        a.find("atom:name", ATOM_NS).text
        for a in best.findall("atom:author", ATOM_NS)
        if a.find("atom:name", ATOM_NS) is not None
    ]
    atitle = best.find("atom:title", ATOM_NS)
    return {
        "arxiv_id": aid,
        "url": f"https://arxiv.org/abs/{aid}",
        "resolved_title": (atitle.text.strip() if atitle is not None and atitle.text else ""),
        "resolved_authors": authors,
        "source": "arxiv_api_title_search",
    }


def crossref_search(title: str) -> dict | None:
    params = urllib.parse.urlencode({"query.title": clean_title(title)[:200], "rows": 1})
    url = f"https://api.crossref.org/works?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "ref-bib-audit/1.0 (mailto:audit@example.com)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
    except Exception:
        return None
    items = data.get("message", {}).get("items", [])
    if not items:
        return None
    item = items[0]
    doi = item.get("DOI")
    urls = []
    if doi:
        urls.append(f"https://doi.org/{doi}")
    for link in item.get("link", []):
        u = link.get("URL")
        if u:
            urls.append(u)
    authors = []
    for a in item.get("author", []):
        given = a.get("given", "")
        family = a.get("family", "")
        if family:
            authors.append(f"{given} {family}".strip())
    return {
        "doi": doi,
        "url": urls[0] if urls else None,
        "resolved_title": " ".join(item.get("title", [""])).strip(),
        "resolved_authors": authors,
        "source": "crossref_title_search",
    }


def resolve_entry(entry: dict) -> dict:
    out = dict(entry)
    if entry.get("primary_link"):
        out["resolved_link"] = entry["primary_link"]
        out["resolved_link_source"] = entry["link_source"]
        return out

    arxiv = arxiv_search_by_title(entry["title"])
    time.sleep(0.35)
    if arxiv:
        out["resolved_link"] = arxiv["url"]
        out["resolved_link_source"] = arxiv["source"]
        out["resolved_arxiv_id"] = arxiv["arxiv_id"]
        out["api_resolved_title"] = arxiv["resolved_title"]
        out["api_resolved_authors"] = arxiv["resolved_authors"]
        out["link_verified"] = "arxiv_api"
        return out

    cr = crossref_search(entry["title"])
    time.sleep(0.35)
    if cr and cr.get("url"):
        out["resolved_link"] = cr["url"]
        out["resolved_link_source"] = cr["source"]
        out["api_resolved_title"] = cr["resolved_title"]
        out["api_resolved_authors"] = cr["resolved_authors"]
        if cr.get("doi"):
            out["resolved_doi"] = cr["doi"]
        out["link_verified"] = "crossref"
        return out

    out["resolved_link"] = None
    out["resolved_link_source"] = "unresolved"
    out["link_verified"] = "none"
    return out


def main():
    inp = Path("audit/data/entries.json")
    out = Path("audit/data/entries_resolved.json")
    entries = json.loads(inp.read_text(encoding="utf-8"))
    resolved = []
    for i, e in enumerate(entries):
        r = resolve_entry(e)
        resolved.append(r)
        if (i + 1) % 25 == 0:
            print(f"Resolved {i+1}/{len(entries)}", flush=True)
    out.write_text(json.dumps(resolved, ensure_ascii=False, indent=2), encoding="utf-8")
    unresolved = [e for e in resolved if not e.get("resolved_link") and not e.get("primary_link")]
    print(f"Done. Unresolved: {len(unresolved)}")


if __name__ == "__main__":
    main()
