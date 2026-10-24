#!/usr/bin/env bash
# Fetch the whole filament catalog from every supported shop.
# This re-downloads product pages and photos (slow, hits each site).
# After this, run `scripts/rebuild.sh <car>` to re-measure.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PY:-$HERE/.venv/bin/python}"
[ -x "$PY" ] || PY="${PY_FALLBACK:-$HOME/.venvs/hudson/bin/python}"

for script in fetch_filaments.py fetch_more_filaments.py fetch_neutral.py fetch_aurapol.py fetch_fillamentum.py fetch_filament_pm.py fetch_na3d.py; do
  echo "→ $script"
  "$PY" "$HERE/src/$script" || echo "   (continued despite error)"
done
echo "✓ all shops done — now run scripts/rebuild.sh <car>"
