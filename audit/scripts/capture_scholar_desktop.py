#!/usr/bin/env python3
"""Capture Google Scholar search screenshots using headed Chrome on desktop DISPLAY."""
import json
import os
import re
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

ENTRIES = {
    "tang2024enabling": "Enabling Adaptive Sampling Intra-Window Join Tang Xilin 2024",
    "biswas2023chatgpt": "ChatGPT future medical writing Biswas 2023 Radiology",
    "rasley2020deepspeed": "DeepSpeed System optimizations Rasley KDD 2020",
    "chen2021evaluating": "Evaluating rationales amateur investors Chen Chung-Chi WWW 2021",
    "wu2019hyperparameter": "Hyperparameter optimization Bayesian optimization Wu Jia JEST 2019",
    "evans2003two": "In two minds dual-process accounts reasoning Evans 2003",
    "Robinson2022LeveragingLL": "Leveraging Large Language Models Multiple Choice Question Answering Robinson 2022",
    "atallah2002natural": "Natural language watermarking tamperproofing Atallah 2002",
    "Bengio+chapter2007": "Scaling Learning Algorithms Towards AI Bengio LeCun 2007",
    "de2019commitmentbank": "commitmentbank projection discourse De Marneffe 2019",
    "peng1997validity": "Validity problems comparing values across cultures Peng Nisbett 1997",
}

SPECIAL = {
    "chiang2023vicuna": {
        "url": "https://huggingface.co/lmsys/vicuna-7b-v1.5",
        "note": "Hugging Face model card (lmsys/vicuna-7b-v1.5)",
        "resolved_link": "https://huggingface.co/lmsys/vicuna-7b-v1.5",
        "resolved_link_source": "huggingface_model_card",
    },
}


def safe_name(key: str) -> str:
    return re.sub(r"[^\w.-]", "_", key)


def scholar_url(query: str) -> str:
    return "https://scholar.google.com/scholar?" + urllib.parse.urlencode(
        {"q": query, "hl": "en"}
    )


def has_results(page) -> bool:
    content = page.content()
    if "gs_rt" in content or "gs_ri" in content:
        return True
    if "did not match" in content.lower():
        return False
    # fallback: reasonable page size with scholar in title
    return "scholar" in (page.title() or "").lower() and len(content) > 15000


def capture(page, url: str, out: Path, wait_ms: int = 5000) -> bool:
    page.goto(url, wait_until="domcontentloaded", timeout=120000)
    page.wait_for_timeout(wait_ms)
    page.screenshot(path=str(out), full_page=False)
    return out.exists() and out.stat().st_size > 12000


def main():
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    by = {e["key"]: e for e in data}
    display = os.environ.get("DISPLAY", ":1")
    os.environ["DISPLAY"] = display

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            channel="chrome",
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(
            viewport={"width": 1400, "height": 2200},
            locale="en-US",
        )
        page = context.new_page()

        # Warm up scholar
        page.goto("https://scholar.google.com", wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(2000)

        for key, query in ENTRIES.items():
            if key not in by:
                continue
            e = by[key]
            url = scholar_url(query)
            out = Path(f"audit/screenshots/{safe_name(key)}.png")
            print(f"Scholar: {key}")
            ok = capture(page, url, out, wait_ms=6000)
            if ok and has_results(page):
                e["scholar_search_url"] = url
                e["screenshot_note"] = "Google Scholar search results (desktop capture)"
                e["screenshot_path"] = str(out)
                e["screenshot_status"] = "ok"
                print(f"  OK {out.stat().st_size}")
            else:
                print(f"  FAIL or no results (size={out.stat().st_size if out.exists() else 0})")
                e["screenshot_status"] = "failed"
            time.sleep(4)

        for key, meta in SPECIAL.items():
            if key not in by:
                continue
            e = by[key]
            out = Path(f"audit/screenshots/{safe_name(key)}.png")
            print(f"Special: {key} -> {meta['url']}")
            ok = capture(page, meta["url"], out, wait_ms=5000)
            if ok:
                e.update(meta)
                e["screenshot_path"] = str(out)
                e["screenshot_status"] = "ok"
                print(f"  OK {out.stat().st_size}")

        browser.close()

    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
