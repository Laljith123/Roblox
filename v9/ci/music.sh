#!/bin/bash
# usage: music.sh MODE OUT.mp3   (MODE = reference | dark-pulse)
# reference:  the background music of the reference short. The repo only holds it locked (.enc files,
#             unlocked here with the MUSIC_KEY secret). If music/reference-bed.mp3.enc is there it is used.
#             Otherwise the music (everything but the narration) is taken out of
#             music/source/reference-audio.m4a.enc with Demucs, then locked and saved as
#             music/reference-bed.mp3.enc so later runs reuse it.
# dark-pulse: the original song music/dark-pulse.mp3.
set -e
HERE=$(cd "$(dirname "$0")/../.." && pwd); MODE=$1; OUT=$2; mkdir -p "$(dirname "$OUT")"
MUS="$HERE/music"; CRYPT="$HERE/v8-whistle-town/ci/crypt.sh"
if [ "$MODE" = dark-pulse ]; then cp "$MUS/dark-pulse.mp3" "$OUT"; echo "music: dark-pulse"; exit 0; fi
if [ -s "$MUS/reference-bed.mp3.enc" ]; then
  bash "$CRYPT" dec "$MUS/reference-bed.mp3.enc" "$OUT"; echo "music: reference (saved copy)"; exit 0
fi
SRC="$MUS/source/reference-audio.m4a.enc"
if [ ! -s "$SRC" ]; then
  echo "The reference short's sound (music/source/reference-audio.m4a.enc) is not in the repo. Run again with music = dark-pulse."
  exit 1
fi
T=$(mktemp -d)
bash "$CRYPT" dec "$SRC" "$T/ref.m4a"
bash "$HERE/v8-whistle-town/ci/pip.sh" torch --index-url https://download.pytorch.org/whl/cpu
bash "$HERE/v8-whistle-town/ci/pip.sh" demucs==4.1.0
ffmpeg -v error -y -i "$T/ref.m4a" -ac 2 -ar 44100 "$T/ref.wav"
ok=""
for model in htdemucs_ft htdemucs; do
  if python3 -m demucs --two-stems vocals -n "$model" -j 2 -o "$T/sep" "$T/ref.wav"; then
    BED="$T/sep/$model/ref/no_vocals.wav"; [ -s "$BED" ] && { ok=$model; break; }
  fi
  echo "Demucs model $model failed, trying the next one"
done
[ -n "$ok" ] || { echo "Could not take the music out of the reference sound. Run again with music = dark-pulse."; exit 1; }
ffmpeg -v error -y -i "$BED" -c:a libmp3lame -b:a 192k "$OUT"
echo "music: reference (made now with Demucs $ok)"
bash "$CRYPT" enc "$OUT" "$MUS/reference-bed.mp3.enc"
cd "$HERE"
git config user.name "github-actions[bot]"; git config user.email "41898+github-actions[bot]@users.noreply.github.com"
git add music/reference-bed.mp3.enc && git commit -q -m "music: locked background music for later runs" || true
for i in 1 2 3; do git pull --rebase --autostash -q && git push -q && break; sleep 5; done || echo "could not save the music to the repo (this run still uses it)"
