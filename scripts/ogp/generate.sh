#!/usr/bin/env bash
# Generate one OGP image per post into static/ogp/; run from the Hugo site root.
#   FONTS=fonts/ogp AVATAR=assets/icons/avatar.png generate.sh content/posts
# Requires python3 with Pillow (and budoux for phrase-aware line breaks).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
config=()
for c in hugo.toml config.toml; do
  if [ -f "$c" ]; then config=(--site-config "$c"); break; fi
done
python3 -I "$here/render.py" \
  --fonts "${FONTS:-fonts/ogp}" \
  --avatar "${AVATAR:-$here/../../assets/icons/avatar.png}" \
  "${config[@]}" \
  --out static/ogp "$@"
