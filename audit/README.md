# ref.bib 文献审计

本目录包含对仓库根目录 `ref.bib` 的完整审计产物。

## 产物

| 路径 | 说明 |
|------|------|
| `ref-bib-audit.md` | 合并后的完整审计报告（301 条） |
| `chunks/chunk-01.md` … `chunk-10.md` | 分 10 部分的审计文档 |
| `screenshots/*.png` | 每条文献对应链接的首屏截图 |
| `data/entries_resolved.json` | 机器可读元数据（标题、作者、链接、截图状态） |

## 方法

1. 从 `ref.bib` 解析标题、作者、年份及 bib 内嵌 URL / arXiv 字段。
2. 无直接链接的条目通过 [arXiv API](http://export.arxiv.org/api/query) 或 [Crossref](https://api.crossref.org/) 按标题检索（不使用模型先验知识补全）。
3. 对 `note` / `howpublished` / `url` 等 bib 字段中的官方链接优先覆盖错误 Crossref 匹配。
4. 使用 Playwright 对解析链接截取首屏 PNG。
5. **GitHub 条目**：对 bib 中 `github.com` 链接截取仓库页面。
6. **ACM / 付费墙 DOI**：优先使用 Crossref 核对后的正确 DOI；截图使用 `doi.org` 元数据页、DBLP、出版社页或 Microsoft Research 等可访问落地页（云环境无法稳定访问 Google Scholar，故未使用 Scholar 截图）。

## 发布到独立仓库

审计产物同步至 [zhuohaoyu/pku-thesis-refcheck](https://github.com/zhuohaoyu/pku-thesis-refcheck)（仓库根目录即本 `audit/` 目录内容，不含外层 `audit/` 文件夹名）。

在 pkuthesis 根目录执行（需对 `pku-thesis-refcheck` 有 push 权限）：

```bash
./audit/push-to-refcheck.sh
```

## 重新生成

```bash
python3 audit/scripts/parse_ref_bib.py ref.bib audit/data/entries.json
python3 audit/scripts/resolve_links.py
python3 audit/scripts/capture_screenshots.py audit/data/entries_resolved.json 0 301
python3 audit/scripts/generate_chunks.py
```

## 说明

- `ref.bib` 中 `@software{openaievals}` 条目未被 bibtexparser 标准解析，故审计条目数为 **301**（与 `grep -c '^@' ref.bib` 的 302 相差 1）。
- 部分 Crossref 按标题检索的 DOI 可能与原文不完全对应；以 bib 内显式 URL 为准的条目已在 `fix_links_from_bib.py` 中校正。
