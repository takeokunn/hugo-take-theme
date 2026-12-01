#!/usr/bin/env bash
# OGP 用フォント (M PLUS Rounded 1c, SIL Open Font License 1.1) を fonts/ogp/ に取得する。
# build_assets.py と render.py は MPLUSRounded1c-<style>.ttf という名前で読むので、ファイル名は変えないこと。
set -euo pipefail
dir="${1:-fonts/ogp}"
mkdir -p "$dir"
base="https://raw.githubusercontent.com/google/fonts/main/ofl/mplusrounded1c"
for style in Regular ExtraBold Bold Medium; do
  curl -fsSL -o "$dir/MPLUSRounded1c-$style.ttf" "$base/MPLUSRounded1c-$style.ttf"
done
echo "fonts saved to $dir (license: https://github.com/google/fonts/tree/main/ofl/mplusrounded1c)"
