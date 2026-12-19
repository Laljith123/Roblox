#!/bin/bash
# usage: crypt.sh enc|dec IN OUT
# Locks or unlocks a music file with the MUSIC_KEY repo secret (AES-256, same settings both ways).
# The reference music is kept in the repo only in locked form, so nobody can download the song from it.
set -e
MODE=$1; IN=$2; OUT=$3
if [ -z "$MUSIC_KEY" ]; then
  echo "The MUSIC_KEY secret is missing. Add it in Settings > Secrets and variables > Actions, or run with music = dark-pulse."
  exit 1
fi
case "$MODE" in
  enc) openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:MUSIC_KEY -in "$IN" -out "$OUT.tmp" ;;
  dec) openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:MUSIC_KEY -in "$IN" -out "$OUT.tmp" 2>/dev/null || {
         rm -f "$OUT.tmp"; echo "Could not unlock $(basename "$IN"): the MUSIC_KEY secret doesn't match. Check its value, or run with music = dark-pulse."; exit 1; } ;;
  *) echo "usage: crypt.sh enc|dec IN OUT"; exit 2 ;;
esac
mv "$OUT.tmp" "$OUT"
