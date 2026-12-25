#!/bin/bash
# Moves ONLY MiLi-FanTuanFonts TTF into macOS Trash (never deletes other fonts, never rm -rf).
set -euo pipefail
DEST="$HOME/Library/Fonts"
F="$DEST/MiLi-FanTuanFonts-Regular.ttf"
if [ -f "$F" ]; then
  mkdir -p "$HOME/.Trash"
  BASE="MiLi-FanTuanFonts-Regular.ttf"
  STAMP=$(date +%H%M%S)
  TARGET="$HOME/.Trash/$BASE"
  if [ -e "$TARGET" ]; then TARGET="$HOME/.Trash/MiLi-FanTuanFonts-Regular-$STAMP.ttf"; fi
  mv "$F" "$TARGET"
  echo "Moved $F to Trash: $TARGET"
else
  echo "MiLi-FanTuanFonts-Regular.ttf is not installed; nothing to do."
fi
