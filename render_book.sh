#!/usr/bin/env bash
set -euo pipefail
source /home/fan/anaconda3/etc/profile.d/conda.sh
conda activate wk_pyfan

SRC="/mnt/c/Users/fan/Documents/UH-ECON Dropbox/Fan Wang/repos/Micro4Econ"
DEST="/home/fan/micro4econ_build"

rm -rf "$DEST"
mkdir -p "$DEST"
rsync -a \
  --exclude '.git' \
  --exclude '_book' \
  --exclude '_book_old' \
  --exclude '_book_old2' \
  --exclude '.quarto' \
  --exclude '.quarto_old' \
  --exclude '.quarto_old2' \
  --exclude 'site_libs' \
  --exclude 'site_libs_old' \
  "$SRC/" "$DEST/"

cd "$DEST"
quarto render
MICRO4ECON_SOURCE_ROOT="$SRC" python scripts/generate_site.py
python scripts/check_book.py

rm -rf "$SRC/_book/book"
rm -rf "$SRC/_book"
cp -a "$DEST/_book" "$SRC/_book"
echo "BOOK_COPIED"
