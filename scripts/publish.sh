#!/usr/bin/env bash
# Copy a car's built HTML into the deploy repo and push to GitHub Pages.
# Usage: scripts/publish.sh [car_name]       (defaults to doppler)
# Override deploy dir: PUBLISH_REPO=/some/path scripts/publish.sh doppler
set -euo pipefail

CAR="${1:-doppler}"
DEPLOY_DIR="${PUBLISH_REPO:-$HOME/Projects/doppler-paints}"

HERE="$(cd "$(dirname "$0")/.." && pwd)"
src="$HERE/cars/$CAR/output/$CAR.html"

[ -f "$src" ] || { echo "no $src — build it first (scripts/rebuild_html_only.sh $CAR)" >&2; exit 1; }
[ -d "$DEPLOY_DIR/.git" ] || { echo "deploy repo not initialised at $DEPLOY_DIR" >&2; exit 1; }

cp "$src" "$DEPLOY_DIR/index.html"
cd "$DEPLOY_DIR"
git add index.html
if git diff --cached --quiet; then
  echo "no changes to publish"
  exit 0
fi
git commit -m "update $CAR $(date +%F)"
git push
echo "published → check https://<user>.github.io/$(basename "$DEPLOY_DIR")/ in ~1 min"
