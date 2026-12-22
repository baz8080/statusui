#!/usr/bin/env bash
# Move a site's statusui pin to this checkout's commit, push it to the site's main
# and start a site build.
# usage: take-statusui.sh CHECK, from the root of the site's checkout. CHECK is a bash
# script that tests and builds the site; the pin moves only if it passes.
set -euo pipefail

check="$1"
statusui="$(cd "$(dirname "$0")/.." && pwd)"

pinned_commit() {
  sed -n 's|^source = { git = "[^"#]*/statusui[^"#]*#\([0-9a-f]*\)" }$|\1|p' uv.lock
}
src_at() { git -C "$statusui" rev-parse -q --verify "$1:src"; }

old="$(pinned_commit)"
[ -n "$old" ] || { echo "::error::no statusui pin found in uv.lock"; exit 1; }
if [ "$(src_at "$old" || true)" = "$(src_at HEAD)" ]; then
  echo "statusui's src is unchanged since ${old:0:7}"
  exit 0
fi

uv lock -q --upgrade-package statusui
if git diff --quiet -- uv.lock; then
  echo "pyproject.toml holds statusui at ${old:0:7}, so the pin stays"
  exit 0
fi
bash -euo pipefail -c "$check"

new="$(pinned_commit)"
changes="$(git -C "$statusui" log --no-decorate --oneline "$old..$new" -- src || true)"
git -c user.name="github-actions[bot]" \
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit -q -m "Bump statusui to ${new:0:7}" -m "$changes" -- uv.lock
git push -q origin HEAD:refs/heads/main
# a push made with the workflow's own token starts no build
gh workflow run pages.yml --ref main
echo "statusui moved from ${old:0:7} to ${new:0:7}"
