#!/usr/bin/env bash
# Push audit/ contents to https://github.com/zhuohaoyu/pku-thesis-refcheck
# Run from the pkuthesis repository root (needs push access to pku-thesis-refcheck).
set -euo pipefail

REPO_URL="${REFCHECK_REPO_URL:-https://github.com/zhuohaoyu/pku-thesis-refcheck.git}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AUDIT="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"

cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

if [[ ! -f "$AUDIT/ref-bib-audit.md" ]]; then
  echo "error: run from pkuthesis with audit/ present" >&2
  exit 1
fi

echo "Cloning $REPO_URL ..."
git clone "$REPO_URL" "$TMP"

echo "Syncing audit/ -> repo root ..."
find "$TMP" -mindepth 1 -maxdepth 1 ! -name '.git' -exec rm -rf {} +
cp -a "$AUDIT/." "$TMP/"
if [[ ! -f "$TMP/.gitignore" ]]; then
  echo -e 'logs/*.log\n' >> "$TMP/.gitignore"
fi

cd "$TMP"
git add -A
if git diff --cached --quiet; then
  echo "Nothing to commit."
else
  git commit -m "Update ref.bib audit from pkuthesis"
fi

echo "Pushing to origin main ..."
git push -u origin main

echo "Done: $REPO_URL"
