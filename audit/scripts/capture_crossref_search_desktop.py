#!/usr/bin/env python3
"""Capture literature search screenshots via Crossref Metadata Search (desktop Chrome).

Google Scholar returns 'Sorry...' from this datacenter IP; Crossref search shows
title, authors, and DOI in a comparable search-results layout.
"""
import json
import os
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

QUERIES = {
    "tang2024enabling": "Enabling Adaptive Sampling Intra-Window Join Tang 2024",
    "biswas2023chatgpt": "ChatGPT future medical writing Biswas Radiology",
    "rasley2020deepspeed": "DeepSpeed Rasley Rajbhandari KDD 2020",
    "chen2021evaluating": "Evaluating rationales amateur investors Chen",
    "wu2019hyperparameter": "Hyperparameter optimization Bayesian Wu Jia",
    "evans2003two": "In two minds dual-process reasoning Evans",
    "Robinson2022LeveragingLL": "Leveraging Large Language Models Multiple Choice Robinson",
    "atallah2002natural": "Natural language watermarking tamperproofing Atallah",
    "Bengio+chapter2007": "Scaling Learning Algorithms Towards AI Bengio LeCun",
    "de2019commitmentbank": "commitmentbank projection De Marneffe",
    "peng1997validity": "Validity problems comparing values cultures Peng Nisbett",
}

SPECIAL = {
    "chiang2023vicuna": {
        "url": "https://huggingface.co/lmsys/vicuna-7b-v1.5",
        "note": "Hugging Face model card (lmsys/vicuna-7b-v1.5)",
        "resolved_link": "https://huggingface.co/lmsys/vicuna-7b-v1.5",
        "resolved_link_source": "huggingface_model_card",
    },
    "Robinson2022LeveragingLL": {
        "url": "https://arxiv.org/abs/2210.12353",
        "note": "arXiv abstract (bib volume abs/2210.12353); Crossref search also captured",
        "resolved_link": "https://arxiv.org/abs/2210.12353",
        "resolved_link_source": "bib_arxiv_id",
    },
}


def safe_name(key: str) -> str:
    return re.sub(r"[^\w.-]", "_", key)


def crossref_search(page, query: str, out: Path) -> bool:
    page.goto("https://search.crossref.org/", wait_until="domcontentloaded", timeout=120000)
    page.wait_for_timeout(1500)
    for label in ("OK", "Accept", "Accept all"):
        try:
            page.get_by_role("button", name=label).click(timeout=2000)
            page.wait_for_timeout(800)
            break
        except Exception:
            pass
    selectors = [
        'input[type="search"]',
        'input[placeholder*="Search"]',
        "#search-input",
        "input[name='q']",
    ]
    filled = False
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.is_visible(timeout=2000):
                loc.fill(query)
                filled = True
                break
        except Exception:
            continue
    if not filled:
        return False
    page.keyboard.press("Enter")
    page.wait_for_timeout(5000)
    body = page.inner_text("body")
    if "PAGE 1 OF" not in body and "RESULTS" not in body.upper():
        return False
    page.screenshot(path=str(out), full_page=False)
    return out.exists() and out.stat().st_size > 20000


def capture_url(page, url: str, out: Path) -> bool:
    page.goto(url, wait_until="domcontentloaded", timeout=120000)
    page.wait_for_timeout(4000)
    page.screenshot(path=str(out), full_page=False)
    return out.exists() and out.stat().st_size > 15000


def main():
    os.environ.setdefault("DISPLAY", ":1")
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    by = {e["key"]: e for e in data}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            channel="chrome",
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": 1400, "height": 2200})

        for key, query in QUERIES.items():
            if key not in by:
                continue
            e = by[key]
            out = Path(f"audit/screenshots/{safe_name(key)}.png")
            print(f"Crossref search: {key}")
            ok = crossref_search(page, query, out)
            if ok:
                e["literature_search_url"] = "https://search.crossref.org/"
                e["literature_search_query"] = query
                e["screenshot_note"] = (
                    "Crossref Metadata Search results (Google Scholar blocked from server; "
                    "query shown in search box)"
                )
                e["screenshot_path"] = str(out)
                e["screenshot_status"] = "ok"
                print(f"  OK {out.stat().st_size}")
            else:
                e["screenshot_status"] = "failed"
                print("  FAIL")
            time.sleep(2)

        # Robinson: also refresh arxiv if special
        meta = SPECIAL.get("Robinson2022LeveragingLL")
        if meta and "Robinson2022LeveragingLL" in by:
            e = by["Robinson2022LeveragingLL"]
            if e.get("screenshot_status") != "ok":
                out = Path(f"audit/screenshots/Robinson2022LeveragingLL.png")
                print("arXiv fallback: Robinson2022LeveragingLL")
                if capture_url(page, meta["url"], out):
                    e.update(
                        {
                            k: meta[k]
                            for k in ("resolved_link", "resolved_link_source", "note")
                            if k in meta
                        }
                    )
                    e["screenshot_note"] = meta["note"]
                    e["screenshot_path"] = str(out)
                    e["screenshot_status"] = "ok"

        meta = SPECIAL.get("chiang2023vicuna")
        if meta and "chiang2023vicuna" in by:
            e = by["chiang2023vicuna"]
            out = Path("audit/screenshots/chiang2023vicuna.png")
            print("HuggingFace: chiang2023vicuna")
            if capture_url(page, meta["url"], out):
                e["resolved_link"] = meta["resolved_link"]
                e["resolved_link_source"] = meta["resolved_link_source"]
                e["screenshot_note"] = meta["note"]
                e["screenshot_path"] = str(out)
                e["screenshot_status"] = "ok"
                print(f"  OK {out.stat().st_size}")

        browser.close()

    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
