#!/usr/bin/env python3
"""Parse ref.bib and emit structured JSON for audit pipeline."""
import json
import re
import sys
from pathlib import Path

import bibtexparser
from bibtexparser.bparser import BibTexParser


def extract_arxiv_id(entry: dict) -> str | None:
    """Extract arXiv ID from bib fields only (no external knowledge)."""
    for key in ("eprint", "arxiv", "arxivid"):
        val = entry.get(key, "")
        if val:
            return val.strip().split("v")[0]
    journal = entry.get("journal", "") or entry.get("booktitle", "")
    m = re.search(r"arXiv[:\s]+(\d{4}\.\d{4,5})", journal, re.I)
    if m:
        return m.group(1)
    m = re.search(r"arXiv[:\s]+([a-z\-]+/\d{7,8})", journal, re.I)
    if m:
        return m.group(1)
    url = entry.get("url", "")
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([^\s?#]+)", url, re.I)
    if m:
        return m.group(1).rstrip("/")
    return None


def primary_link(entry: dict) -> tuple[str | None, str]:
    """Return (url, source) from bib fields only."""
    arxiv_id = extract_arxiv_id(entry)
    if arxiv_id:
        return f"https://arxiv.org/abs/{arxiv_id}", "bib_arxiv"
    if entry.get("url"):
        return entry["url"], "bib_url"
    if entry.get("doi"):
        doi = entry["doi"].strip()
        if not doi.startswith("http"):
            return f"https://doi.org/{doi}", "bib_doi"
        return doi, "bib_doi"
    return None, "none"


def main():
    bib_path = Path(sys.argv[1] if len(sys.argv) > 1 else "ref.bib")
    out_path = Path(sys.argv[2] if len(sys.argv) > 2 else "audit/data/entries.json")

    parser = BibTexParser()
    parser.customization = bibtexparser.customization.convert_to_unicode
    with bib_path.open(encoding="utf-8") as f:
        db = bibtexparser.load(f, parser=parser)

    entries = []
    for i, e in enumerate(db.entries):
        key = e.get("ID") or e.get("id", f"entry_{i}")
        link, link_src = primary_link(e)
        entries.append(
            {
                "index": i + 1,
                "key": key,
                "type": e.get("ENTRYTYPE", ""),
                "title": e.get("title", "").strip(),
                "author": e.get("author", "").strip(),
                "year": e.get("year", "").strip(),
                "journal": e.get("journal", e.get("booktitle", "")).strip(),
                "doi": e.get("doi", "").strip(),
                "url": e.get("url", "").strip(),
                "arxiv_id": extract_arxiv_id(e),
                "primary_link": link,
                "link_source": link_src,
            }
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(entries)} entries to {out_path}")


if __name__ == "__main__":
    main()
