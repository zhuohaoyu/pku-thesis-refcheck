#!/usr/bin/env python3
"""Recapture one screenshot per invocation (avoids navigation interruption)."""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CAPTURES = {
    "zzrcodestudy": "https://doi.org/10.1145/3533767.3534390",
    "chen2021evaluating": "https://doi.org/10.1145/3442381.3449964",
    "wu2019hyperparameter": "https://www.sciengine.com/JEST/doi/10.11989/JEST.1674-862X.80904120",
    "pang2024attacking": "https://openreview.net/forum?id=P2FFPRxr3Q",
    "zheng2023arena": "https://arxiv.org/abs/2403.04132",
    "codealpaca": "https://github.com/sahil280114/codealpaca",
}


def safe_name(key: str) -> str:
    return re.sub(r"[^\w.-]", "_", key)


def main():
    key = sys.argv[1]
    url = CAPTURES[key]
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    e = next(x for x in data if x["key"] == key)
    out = Path(f"audit/screenshots/{safe_name(key)}.png")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 2000})
        page.goto(url, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(3500)
        page.screenshot(path=str(out), full_page=False)
        browser.close()

    ok = out.stat().st_size > 8000
    e["screenshot_status"] = "ok" if ok else "failed"
    e["screenshot_path"] = str(out)
    if key == "wu2019hyperparameter":
        e["resolved_link"] = "https://doi.org/10.11989/JEST.1674-862X.80904120"
        e["resolved_link_source"] = "sciengine_jest_verified"
        e["screenshot_note"] = "SciEngine JEST article page (DOI 10.11989/JEST.1674-862X.80904120)"
    if key == "zzrcodestudy":
        e["resolved_link"] = "https://doi.org/10.1145/3533767.3534390"
        e["resolved_link_source"] = "bib_doi"
        e["screenshot_note"] = "DOI landing page (ISSTA 2022; bib URL)"
    if key == "chen2021evaluating":
        e["resolved_link"] = "https://doi.org/10.1145/3442381.3449964"
        e["resolved_link_source"] = "crossref_verified_www2021"
        e["screenshot_note"] = "DOI landing page (WWW 2021)"
    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(key, "ok" if ok else "fail", out.stat().st_size)


if __name__ == "__main__":
    main()
