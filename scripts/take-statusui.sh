#!/usr/bin/env bash
# Move a site's statusui pin to the newest statusui, and push it to the site's main.
# usage: take-statusui.sh CHECK, from the root of the site's checkout. CHECK is a bash
# script that tests and builds the site; the pin moves only if it passes.
set -euo pipefail

check="$1"
scratch="$(mktemp -d)"

read_pin() {
  sed -n 's|^source = { git = "\([^"?#]*/statusui\)[^"#]*#\([0-9a-f]*\)" }$|\1 \2|p' "$1/uv.lock"
}

# A queued build checks out the commit it was queued at, which can predate a pin
# an earlier build has already pushed.
git fetch -q origin main
git merge -q --ff-only FETCH_HEAD

read -r url old <<<"$(read_pin .)"
[ -n "${old:-}" ] || { echo "::error::no statusui pin found in uv.lock"; exit 1; }

git clone -q --bare --filter=blob:none "$url" "$scratch/statusui"
layer_at() { git -C "$scratch/statusui" rev-parse -q --verify "$1:src"; }
if [ "$(layer_at "$old" || true)" = "$(layer_at HEAD)" ]; then
  echo "statusui's src is unchanged since ${old:0:7}"
  exit 0
fi

# In a worktree, so a failure or a timeout leaves the build on the old pin.
git worktree add -q --detach "$scratch/site"
(cd "$scratch/site" && uv lock -q --upgrade-package statusui)
if git -C "$scratch/site" diff --quiet -- uv.lock; then
  echo "pyproject.toml holds statusui at ${old:0:7}"
  exit 0
fi
(cd "$scratch/site" && bash -euo pipefail -c "$check")

read -r _ new <<<"$(read_pin "$scratch/site")"
changes="$(git -C "$scratch/statusui" log --no-decorate --oneline "$old..$new" -- src || true)"
git -C "$scratch/site" \
  -c user.name="github-actions[bot]" \
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit -q -m "Bump statusui to ${new:0:7}" -m "$changes" -- uv.lock

pinned="$(git -C "$scratch/site" rev-parse HEAD)"
git push -q origin "$pinned:refs/heads/main"
git merge -q --ff-only "$pinned"
echo "statusui moved from ${old:0:7} to ${new:0:7}"
