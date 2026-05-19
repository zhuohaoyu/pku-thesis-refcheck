#!/usr/bin/env python3
"""Re-extract links from ref.bib fields (note, howpublished, url) for audit accuracy."""
import json
import re
from pathlib import Path

import bibtexparser
from bibtexparser.bparser import BibTexParser

URL_RE = re.compile(r"https?://[^\s\}>\"]+|www\.[^\s\}>\"]+", re.I)


def urls_from_entry(e: dict) -> list[str]:
    found = []
    for field in ("url", "note", "howpublished", "journal", "doi"):
        val = e.get(field, "") or ""
        for m in URL_RE.findall(val):
            u = m.rstrip(".,)")
            if not u.startswith("http"):
                u = "https://" + u
            found.append(u)
    if e.get("doi") and not str(e["doi"]).startswith("http"):
        found.append(f"https://doi.org/{e['doi'].strip()}")
    # dedupe preserve order
    seen = set()
    out = []
    for u in found:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def main():
    parser = BibTexParser()
    parser.customization = bibtexparser.customization.convert_to_unicode
    with Path("ref.bib").open(encoding="utf-8") as f:
        db = bibtexparser.load(f, parser=parser)
    bib_by_key = {e["ID"]: e for e in db.entries}

    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    fixed = 0
    for row in data:
        be = bib_by_key.get(row["key"])
        if not be:
            continue
        urls = urls_from_entry(be)
        if urls:
            preferred = urls[0]
            if row.get("resolved_link") != preferred:
                row["resolved_link"] = preferred
                row["resolved_link_source"] = "bib_field_url"
                row["screenshot_status"] = "pending"
                fixed += 1
    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Updated {fixed} links from bib URL fields")


if __name__ == "__main__":
    main()
