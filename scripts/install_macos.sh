#!/bin/bash
# Optional installer for MiLi-FanTuanFonts ONLY. Never touches any other font family.
set -euo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$HOME/Library/Fonts"
mkdir -p "$DEST"
cp "$DIR/dist/MiLi-FanTuanFonts-Regular.ttf" "$DEST/MiLi-FanTuanFonts-Regular.ttf"
echo "Installed MiLi-FanTuanFonts-Regular.ttf to $DEST (restart apps to see 'MiLi-FanTuanFonts')."
