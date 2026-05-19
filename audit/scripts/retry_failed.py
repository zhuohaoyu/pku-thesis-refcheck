#!/usr/bin/env python3
"""Retry failed screenshots with relaxed load strategy."""
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright


def normalize_url(url: str) -> str:
    if url and not url.startswith("http"):
        return "https://" + url.lstrip("/")
    return url


def screenshot_url(url: str, out_path: Path) -> bool:
    url = normalize_url(url)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 2000})
            page.goto(url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(3000)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()
        return out_path.exists() and out_path.stat().st_size > 1000
    except Exception as exc:
        print(f"FAIL {out_path.name}: {exc}")
        return False


def main():
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    ok = fail = 0
    for e in data:
        if e.get("screenshot_status") not in ("failed", "pending"):
            p = Path(e.get("screenshot_path", ""))
            if p.exists() and p.stat().st_size > 1000:
                continue
        key = e["key"]
        url = e.get("resolved_link") or e.get("primary_link")
        out = Path(f"audit/screenshots/{re.sub(r'[^\\w.-]', '_', key)}.png")
        print(f"Retry {key} -> {url}")
        if screenshot_url(url, out):
            e["screenshot_path"] = str(out)
            e["screenshot_status"] = "ok"
            ok += 1
        else:
            fail += 1
    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"retry ok={ok} fail={fail}")


if __name__ == "__main__":
    main()
