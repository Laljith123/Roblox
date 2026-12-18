#!/bin/bash
# usage: music.sh MODE OUT.mp3   (MODE = reference | dark-pulse)
# reference:  music/reference-bed.mp3 if it is there. Otherwise takes the background music (everything but
#             the narration) out of music/source/reference-audio.m4a with Demucs, saves it as
#             music/reference-bed.mp3 and, while the repo is private, commits it so later runs reuse it.
# dark-pulse: the original song music/dark-pulse.mp3.
set -e
HERE=$(cd "$(dirname "$0")/../.." && pwd); MODE=$1; OUT=$2; mkdir -p "$(dirname "$OUT")"
MUS="$HERE/music"
if [ "$MODE" = dark-pulse ]; then cp "$MUS/dark-pulse.mp3" "$OUT"; echo "music: dark-pulse"; exit 0; fi
if [ -s "$MUS/reference-bed.mp3" ]; then cp "$MUS/reference-bed.mp3" "$OUT"; echo "music: reference (saved copy)"; exit 0; fi
SRC="$MUS/source/reference-audio.m4a"
if [ ! -s "$SRC" ]; then
  echo "The reference short's sound (music/source/reference-audio.m4a) is not in the repo yet. Run again with music = dark-pulse, or add it first."
  exit 1
fi
bash "$HERE/v8-whistle-town/ci/pip.sh" torch --index-url https://download.pytorch.org/whl/cpu
bash "$HERE/v8-whistle-town/ci/pip.sh" demucs==4.1.0
T=$(mktemp -d); ffmpeg -v error -y -i "$SRC" -ac 2 -ar 44100 "$T/ref.wav"
ok=""
for model in htdemucs_ft htdemucs; do
  if python3 -m demucs --two-stems vocals -n "$model" -j 2 -o "$T/sep" "$T/ref.wav"; then
    BED="$T/sep/$model/ref/no_vocals.wav"; [ -s "$BED" ] && { ok=$model; break; }
  fi
  echo "Demucs model $model failed, trying the next one"
done
[ -n "$ok" ] || { echo "Could not take the music out of the reference sound. Run again with music = dark-pulse."; exit 1; }
ffmpeg -v error -y -i "$BED" -c:a libmp3lame -b:a 192k "$MUS/reference-bed.mp3"
cp "$MUS/reference-bed.mp3" "$OUT"; echo "music: reference (made now with Demucs $ok)"
if [ "$REPO_PRIVATE" = true ]; then
  cd "$HERE"
  git config user.name "github-actions[bot]"; git config user.email "41898+github-actions[bot]@users.noreply.github.com"
  git add music/reference-bed.mp3 && git commit -q -m "music: background music taken from the reference sound" || true
  for i in 1 2 3; do git pull --rebase -q && git push -q && break; sleep 5; done || echo "could not save the music to the repo (this run still uses it)"
else
  echo "The repo is public, so the music is used in this run but not saved to the repo."
fi
