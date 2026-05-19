#!/usr/bin/env python3
"""Capture Google Scholar-style search screenshots (Scholar or Google fallback)."""
import json
import re
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright


def safe_name(key: str) -> str:
    return re.sub(r"[^\w.-]", "_", key)


def first_author(author: str) -> str:
    if not author:
        return ""
    part = author.split(" and ")[0]
    if "," in part:
        return part.split(",")[0].strip()
    return part.split()[-1] if part.split() else part


def build_queries(entry: dict) -> list[tuple[str, str]]:
    title = re.sub(r"\$[^$]+\$", "", entry.get("title", ""))
    title = re.sub(r"[{}\\]", "", title).strip()
    author = first_author(entry.get("author", ""))
    q = f"{title} {author}".strip()
    return [
        ("scholar", "https://scholar.google.com/scholar?" + urllib.parse.urlencode({"q": q, "hl": "en"})),
        (
            "google_scholar_panel",
            "https://www.google.com/search?"
            + urllib.parse.urlencode({"q": q, "hl": "en"}),
        ),
        (
            "semantic_scholar",
            "https://www.semanticscholar.org/search?"
            + urllib.parse.urlencode({"q": title, "sort": "relevance"}),
        ),
    ]


def looks_blocked(page) -> bool:
    title = (page.title() or "").lower()
    content = page.content().lower()
    if "captcha" in content or "unusual traffic" in content:
        return True
    if "scholar" in title and ("sign in" in content and "results" not in content):
        return True
    # Scholar results usually contain gs_ri or gs_rt
    if "scholar.google" in page.url and "gs_rt" not in content and "gs_ri" not in content:
        if len(content) < 8000:
            return True
    return False


def capture_search(page, entry: dict, out: Path) -> tuple[bool, str, str]:
    for label, url in build_queries(entry):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(4000)
            if looks_blocked(page):
                print(f"  blocked on {label} for {entry['key']}")
                continue
            page.screenshot(path=str(out), full_page=False)
            if out.stat().st_size > 8000:
                return True, url, label
        except Exception as exc:
            print(f"  {label} error: {exc}")
    return False, "", "failed"


def main():
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    # entries needing scholar-style capture
    keys_needing_scholar = {
        "Hinton06",
        "adams2022artificial",
        "biswas2023chatgpt",
        "rasley2020deepspeed",
        "tang2024enabling",
        "zzrcodestudy",
        "chen2021evaluating",
        "wu2019hyperparameter",
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 2000},
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            locale="en-US",
        )
        page = context.new_page()

        for e in data:
            if e["key"] not in keys_needing_scholar:
                continue
            out = Path(f"audit/screenshots/{safe_name(e['key'])}.png")
            print(f"Search capture: {e['key']}")
            ok, url, label = capture_search(page, e, out)
            if ok:
                e["scholar_search_url"] = url
                e["screenshot_note"] = f"Literature search screenshot ({label})"
                e["screenshot_path"] = str(out)
                e["screenshot_status"] = "ok"
            else:
                e["screenshot_status"] = "failed"
            time.sleep(3)

        browser.close()

    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
