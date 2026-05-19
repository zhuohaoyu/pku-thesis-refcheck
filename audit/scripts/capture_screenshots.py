#!/usr/bin/env python3
"""Capture PNG screenshots of paper/abstract pages via Playwright."""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def screenshot_url(url: str, out_path: Path, timeout_ms: int = 45000) -> bool:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 1800})
            page.goto(url, wait_until="networkidle", timeout=timeout_ms)
            page.wait_for_timeout(1500)
            if "arxiv.org" in url:
                page.screenshot(path=str(out_path), full_page=False)
            else:
                page.screenshot(path=str(out_path), full_page=False)
            browser.close()
        return out_path.exists() and out_path.stat().st_size > 1000
    except Exception as exc:
        print(f"  FAIL {out_path.name}: {exc}", file=sys.stderr)
        return False


def pick_url(entry: dict) -> str | None:
    return entry.get("resolved_link") or entry.get("primary_link")


def main():
    inp = Path(sys.argv[1] if len(sys.argv) > 1 else "audit/data/entries_resolved.json")
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    end = int(sys.argv[3]) if len(sys.argv) > 3 else 99999
    entries = json.loads(inp.read_text(encoding="utf-8"))
    entries = entries[start:end]
    ok = fail = skip = 0
    for e in entries:
        key = re.sub(r"[^\w.-]", "_", e["key"])
        out = Path(f"audit/screenshots/{key}.png")
        e["screenshot_path"] = str(out)
        url = pick_url(e)
        if not url:
            e["screenshot_status"] = "no_url"
            skip += 1
            continue
        if out.exists() and out.stat().st_size > 1000:
            e["screenshot_status"] = "cached"
            ok += 1
            continue
        print(f"Capturing {e['key']} -> {url}")
        if screenshot_url(url, out):
            e["screenshot_status"] = "ok"
            ok += 1
        else:
            e["screenshot_status"] = "failed"
            fail += 1
    # write slice back
    all_entries = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    for i, e in enumerate(all_entries[start : start + len(entries)]):
        if i < len(entries):
            all_entries[start + i].update(
                {
                    k: entries[i].get(k)
                    for k in ("screenshot_path", "screenshot_status")
                    if k in entries[i]
                }
            )
    Path("audit/data/entries_resolved.json").write_text(
        json.dumps(all_entries, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"ok={ok} fail={fail} skip={skip}")


if __name__ == "__main__":
    main()
