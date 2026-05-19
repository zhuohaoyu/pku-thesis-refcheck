#!/usr/bin/env python3
"""Generate 10 markdown audit chunks and merged document."""
import json
from pathlib import Path


def format_authors(author: str) -> str:
    if not author:
        return "_（bib 中未提供作者）_"
    parts = [a.strip() for a in author.replace("\n", " and ").split(" and ")]
    return "; ".join(parts)


def entry_md(e: dict, num: int, img_prefix: str = "screenshots/") -> str:
    link = e.get("resolved_link") or e.get("primary_link")
    link_src = e.get("resolved_link_source") or e.get("link_source", "")
    ss = e.get("screenshot_path", "")
    ss_status = e.get("screenshot_status", "pending")
    lines = [
        f"### {num}. `{e['key']}`",
        "",
        f"**标题（ref.bib）**: {e.get('title', '')}",
        "",
        f"**作者（ref.bib）**: {format_authors(e.get('author', ''))}",
        "",
        f"**年份**: {e.get('year', '—')}",
        "",
        f"**条目类型**: `{e.get('type', '')}`",
        "",
    ]
    if e.get("journal"):
        lines += [f"**期刊/会议（bib）**: {e['journal']}", ""]
    if link:
        lines += [f"**链接**: [{link}]({link})", "", f"**链接来源**: {link_src}", ""]
    else:
        lines += ["**链接**: _未解析到可访问链接_", ""]
    if e.get("arxiv_id") or e.get("resolved_arxiv_id"):
        aid = e.get("resolved_arxiv_id") or e.get("arxiv_id")
        lines += [f"**arXiv ID**: `{aid}`", ""]
    if e.get("api_resolved_title"):
        lines += [
            f"**API 核对标题**: {e['api_resolved_title']}",
            "",
        ]
    if e.get("link_verified"):
        lines += [f"**核对状态**: {e.get('link_verified', link_src)}", ""]
    if e.get("scholar_search_url"):
        lines += [
            f"**Google Scholar 检索**: [{e['scholar_search_url']}]({e['scholar_search_url']})",
            "",
        ]
    if e.get("literature_search_query"):
        lines += [
            f"**文献检索查询**: ``{e['literature_search_query']}''",
            "",
        ]
        if e.get("literature_search_url"):
            lines += [
                f"**检索平台**: [Crossref Metadata Search]({e['literature_search_url']})",
                "",
            ]
    if e.get("screenshot_note"):
        lines += [f"**截图说明**: {e['screenshot_note']}", ""]
    if ss and Path(ss).exists():
        rel = img_prefix + Path(ss).name
        lines += [f"**页面截图**:", "", f"![{e['key']}]({rel})", ""]
    else:
        lines += [f"**页面截图**: _（{ss_status}）_", ""]
    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def main():
    data = json.loads(Path("audit/data/entries_resolved.json").read_text(encoding="utf-8"))
    n = len(data)
    chunk_size = (n + 9) // 10
    chunks_dir = Path("audit/chunks")
    chunks_dir.mkdir(parents=True, exist_ok=True)
    all_parts = []
    for c in range(10):
        start = c * chunk_size
        end = min(start + chunk_size, n)
        if start >= n:
            break
        slice_ = data[start:end]
        header = f"""# ref.bib 文献审计 — 第 {c+1} 部分 / 10

本文件覆盖 `ref.bib` 第 {start+1}–{end} 条（共 {n} 条），条目键按文件出现顺序排列。

> 说明：标题与作者以 `ref.bib` 为准；链接优先取自 bib 字段，否则经 arXiv API 或 Crossref 按标题检索解析。截图目标为 arXiv 摘要页或 DOI/官方落地页首屏。

"""
        body = "".join(
            entry_md(e, start + i + 1, img_prefix="../screenshots/") for i, e in enumerate(slice_)
        )
        path = chunks_dir / f"chunk-{c+1:02d}.md"
        path.write_text(header + body, encoding="utf-8")
        all_parts.append((path, header, body))
        print(f"Wrote {path} ({len(slice_)} entries)")

    merged = Path("audit/ref-bib-audit.md")
    merged_header = f"""# ref.bib 完整文献审计报告

- **源文件**: `ref.bib`
- **条目总数**: {n}
- **生成方式**: 10 部分分块审计后合并
- **字段来源**: 标题/作者/年份来自 bib；链接经 bib 解析或 arXiv/Crossref API 核对；截图为对应链接首屏 PNG

## 目录

"""
    for c in range(len(all_parts)):
        start = c * chunk_size
        end = min(start + chunk_size, n)
        merged_header += f"- [第 {c+1} 部分（条目 {start+1}–{end}）](chunks/chunk-{c+1:02d}.md)\n"

    merged_header += "\n---\n\n"
    merged_sections = []
    for c in range(len(all_parts)):
        start = c * chunk_size
        end = min(start + chunk_size, n)
        section_header = f"## 第 {c+1} 部分（条目 {start+1}–{end}）\n\n"
        section_body = "".join(entry_md(e, start + i + 1) for i, e in enumerate(data[start:end]))
        merged_sections.append(section_header + section_body)
    merged.write_text(merged_header + "".join(merged_sections), encoding="utf-8")
    print(f"Wrote {merged}")


if __name__ == "__main__":
    main()
