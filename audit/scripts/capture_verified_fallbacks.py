#!/usr/bin/env python3
"""Capture screenshots from verified non-ACM landing pages when Scholar is blocked."""
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

# URLs verified via Crossref / PubMed / OpenReview / arXiv API or publisher pages
CAPTURE = {
    "Hinton06": {
        "resolved_link": "https://doi.org/10.1162/neco.2006.18.7.1527",
        "screenshot_url": "https://direct.mit.edu/neco/article/18/7/1527/7309/A-Fast-Learning-Algorithm-for-Deep-Belief-Nets",
        "source": "mit_press_direct",
        "note": "MIT Press article page (DOI: 10.1162/neco.2006.18.7.1527)",
    },
    "adams2022artificial": {
        "resolved_link": "https://doi.org/10.1201/9781003184157-9",
        "screenshot_url": "https://www.taylorfrancis.com/chapters/edit/10.1201/9781003184157-9/artificial-intelligence-based-tools-research-writing-donnie-adams-kee-man-chuah",
        "source": "crossref_taylor_francis_chapter",
        "note": "Taylor & Francis chapter page from Crossref DOI",
    },
    "biswas2023chatgpt": {
        "resolved_link": "https://doi.org/10.1148/radiol.223312",
        "screenshot_url": "https://pubs.rsna.org/doi/10.1148/radiol.223312",
        "source": "rsna_publisher",
        "note": "Radiology (RSNA) publisher page",
    },
    "rasley2020deepspeed": {
        "resolved_link": "https://doi.org/10.1145/3394486.3406703",
        "screenshot_url": "https://www.microsoft.com/en-us/research/publication/deepspeed-system-optimizations-enable-training-deep-learning-models-with-over-100-billion-parameters/",
        "source": "microsoft_research_publication",
        "note": "Microsoft Research publication page (KDD 2020; DOI 10.1145/3394486.3406703)",
    },
    "tang2024enabling": {
        "resolved_link": "https://doi.org/10.1145/3677134",
        "screenshot_url": "https://dl.acm.org/doi/10.1145/3677134",
        "source": "acm_dl",
        "note": "ACM Digital Library record (SIGMOD/PACMMOD 2024)",
    },
    "zzrcodestudy": {
        "resolved_link": "https://doi.org/10.1145/3533767.3534390",
        "screenshot_url": "https://dblp.org/rec/conf/issta/ZengTZLZZ22.html",
        "source": "dblp_record",
        "note": "DBLP record (bib DOI 10.1145/3533767.3534390)",
    },
    "chen2021evaluating": {
        "resolved_link": "https://doi.org/10.1145/3442381.3449964",
        "screenshot_url": "https://dblp.org/rec/conf/www/ChenHC21.html",
        "source": "dblp_record",
        "note": "DBLP record (WWW 2021; DOI 10.1145/3442381.3449964)",
    },
    "wu2019hyperparameter": {
        "resolved_link": "https://doi.org/10.1145/3107411.3107434",
        "screenshot_url": "https://dblp.org/search?q=Hyperparameter+Optimization+Machine+Learning+Bayesian+Wu",
        "source": "dblp_search",
        "note": "DBLP search results (ACM DOI paywall)",
    },
    "pang2024attacking": {
        "resolved_link": "https://openreview.net/forum?id=P2FFPRxr3Q",
        "screenshot_url": "https://openreview.net/forum?id=P2FFPRxr3Q",
        "source": "openreview",
        "note": "OpenReview (ICLR 2024 workshop)",
    },
    "zheng2023arena": {
        "resolved_link": "https://arxiv.org/abs/2403.04132",
        "screenshot_url": "https://arxiv.org/abs/2403.04132",
        "source": "arxiv",
        "note": "arXiv:2403.04132 (Chatbot Arena technical report)",
    },
    "codealpaca": {
        "resolved_link": "https://github.com/sahil280114/codealpaca",
        "screenshot_url": "https://github.com/sahil280114/codealpaca",
        "source": "bib_github",
        "note": "GitHub repository (bib howpublished URL)",
    },
}


def safe_name(key: str) -> str:
    return re.sub(r"[^\w.-]", "_", key)


def main():
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    by = {e["key"]: e for e in data}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 2000})
        for key, meta in CAPTURE.items():
            if key not in by:
                continue
            e = by[key]
            e["resolved_link"] = meta["resolved_link"]
            e["resolved_link_source"] = meta["source"]
            e["screenshot_note"] = meta["note"]
            url = meta["screenshot_url"]
            out = Path(f"audit/screenshots/{safe_name(key)}.png")
            print(f"{key} -> {url}")
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=90000)
                page.wait_for_timeout(3000)
                page.screenshot(path=str(out), full_page=False)
                ok = out.stat().st_size > 8000
            except Exception as exc:
                print(f"  FAIL: {exc}")
                ok = False
            e["screenshot_path"] = str(out)
            e["screenshot_status"] = "ok" if ok else "failed"
        browser.close()

    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
