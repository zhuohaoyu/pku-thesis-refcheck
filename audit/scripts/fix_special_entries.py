#!/usr/bin/env python3
"""Fix incorrect links and recapture screenshots per user feedback."""
import json
import re
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

# Verified via Crossref / OpenReview / ACM (not model prior)
LINK_FIXES = {
    "rasley2020deepspeed": {
        "resolved_link": "https://doi.org/10.1145/3394486.3406703",
        "resolved_link_source": "crossref_verified_kdd2020",
        "capture": "scholar",
    },
    "pang2024attacking": {
        "resolved_link": "https://openreview.net/forum?id=P2FFPRxr3Q",
        "resolved_link_source": "openreview_verified",
        "capture": "page",
    },
    "zheng2023arena": {
        "resolved_link": "https://arxiv.org/abs/2403.04132",
        "resolved_link_source": "arxiv_from_chiang2024_citation",
        "capture": "page",
    },
    "biswas2023chatgpt": {
        "resolved_link": "https://doi.org/10.1148/radiol.223312",
        "resolved_link_source": "radiology_doi_from_pages_field",
        "capture": "scholar",
    },
    "codealpaca": {
        "resolved_link": "https://github.com/sahil280114/codealpaca",
        "resolved_link_source": "bib_github",
        "capture": "github",
    },
    "Hinton06": {
        "resolved_link": "https://doi.org/10.1162/neco.2006.18.7.1527",
        "resolved_link_source": "crossref_verified_neural_computation",
        "capture": "scholar",
    },
    "adams2022artificial": {
        "resolved_link": "",
        "resolved_link_source": "scholar_search_only",
        "capture": "scholar",
    },
    "tang2024enabling": {
        "resolved_link": "https://doi.org/10.1145/3677134",
        "resolved_link_source": "crossref_title_match_sigmod",
        "capture": "scholar",
    },
    # ACM DOI paywalls — scholar screenshot
    "zzrcodestudy": {"capture": "scholar"},
    "chen2021evaluating": {"capture": "scholar"},
    "wu2019hyperparameter": {"capture": "scholar"},
}

USER_FLAGGED = set(LINK_FIXES.keys())


def safe_name(key: str) -> str:
    return re.sub(r"[^\w.-]", "_", key)


def first_author(author: str) -> str:
    if not author:
        return ""
    part = author.split(" and ")[0]
    if "," in part:
        return part.split(",")[0].strip()
    return part.split()[-1] if part.split() else part


def scholar_query(entry: dict) -> str:
    title = re.sub(r"\$[^$]+\$", "", entry.get("title", ""))
    title = re.sub(r"[{}\\]", "", title).strip()
    return f"{title} {first_author(entry.get('author', ''))}"


def scholar_url(entry: dict) -> str:
    q = scholar_query(entry)
    return "https://scholar.google.com/scholar?" + urllib.parse.urlencode({"q": q})


def capture(page, url: str, out: Path, kind: str) -> bool:
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(3500 if kind == "scholar" else 2000)
        if kind == "github":
            page.set_viewport_size({"width": 1280, "height": 1400})
        page.screenshot(path=str(out), full_page=False)
        return out.exists() and out.stat().st_size > 5000
    except Exception as exc:
        print(f"  capture fail {out.name}: {exc}")
        return False


def main():
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    by_key = {e["key"]: e for e in data}

    # All bib github entries
    import bibtexparser
    from bibtexparser.bparser import BibTexParser

    parser = BibTexParser()
    with Path("ref.bib").open(encoding="utf-8") as f:
        db = bibtexparser.load(f, parser=parser)
    for be in db.entries:
        text = " ".join(str(be.get(k, "")) for k in be)
        m = re.search(r"https?://github\.com/[^\s\}>\"]+", text, re.I)
        if m:
            k = be["ID"]
            if k not in LINK_FIXES:
                LINK_FIXES[k] = {
                    "resolved_link": m.group(0).rstrip("."),
                    "resolved_link_source": "bib_github",
                    "capture": "github",
                }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 2000})

        for key, fix in LINK_FIXES.items():
            if key not in by_key:
                continue
            e = by_key[key]
            if "resolved_link" in fix:
                e["resolved_link"] = fix["resolved_link"] or None
            if fix.get("resolved_link_source"):
                e["resolved_link_source"] = fix["resolved_link_source"]
            kind = fix.get("capture", "page")
            out = Path(f"audit/screenshots/{safe_name(key)}.png")

            if kind == "scholar":
                url = scholar_url(e)
                e["scholar_search_url"] = url
                e["screenshot_note"] = "Google Scholar search results (ACM/paywalled DOI)"
                print(f"Scholar {key}")
                ok = capture(page, url, out, "scholar")
            elif kind == "github":
                url = e["resolved_link"]
                print(f"GitHub {key} -> {url}")
                ok = capture(page, url, out, "github")
            else:
                url = e.get("resolved_link") or e.get("primary_link")
                print(f"Page {key} -> {url}")
                ok = capture(page, url, out, "page")

            e["screenshot_path"] = str(out)
            e["screenshot_status"] = "ok" if ok else "failed"
            time.sleep(2.5)

        browser.close()

    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Done fixes for", len(LINK_FIXES), "entries")


if __name__ == "__main__":
    main()
