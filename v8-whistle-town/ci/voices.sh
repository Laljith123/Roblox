#!/bin/bash
# usage: voices.sh MODE OUTDIR   (MODE = fish | cartesia | kokoro)
# fish:     use the MP3s committed by the "v8 voices" workflow (voices/fish) if all are there,
#           otherwise make them now with Fish Audio and the FISH_AUDIO_API_KEY secret (not committed).
# cartesia: the same with voices/cartesia and the CARTESIA_API_KEY secret.
# kokoro:   use the free Kokoro voices committed in the repo.
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd); MODE=$1; OUT=$2; mkdir -p "$OUT"
IDS=$(python3 -c "import json;print(' '.join(l['id'] for l in json.load(open('$HERE/voices/lines.json'))['lines']))")
have_all() { for i in $IDS; do [ -s "$1/$i.mp3" ] || return 1; done; }
if [ "$MODE" = kokoro ]; then
  cp "$HERE"/voices/kokoro/*.mp3 "$OUT"/; echo "using the free Kokoro voices"; exit 0
fi
if have_all "$HERE/voices/$MODE"; then
  for i in $IDS; do cp "$HERE/voices/$MODE/$i.mp3" "$OUT"/; done; echo "using the committed $MODE voices"; exit 0
fi
if [ "$MODE" = fish ]; then
  python3 "$HERE/../tools/fish_voices.py" "$HERE/voices/lines.json" "$OUT"
  SECRET=FISH_AUDIO_API_KEY; NAME="Fish Audio"
else
  python3 - "$HERE/voices/lines.json" "$OUT" <<'PY'
import json, sys
r = json.load(open(sys.argv[1])); r['out_dir'] = sys.argv[2]; r.pop('list_voices', None)
json.dump(r, open('/tmp/v8_voice_req.json', 'w'))
PY
  python3 "$HERE/../tools/cartesia_voices.py" /tmp/v8_voice_req.json
  SECRET=CARTESIA_API_KEY; NAME=Cartesia
fi
python3 - "$OUT" "$SECRET" "$NAME" <<'PY'
import json, sys
out, secret, name = sys.argv[1:4]
s = json.load(open(out + '/status.json'))
if not s['key_present']: sys.exit(f'The {secret} secret is missing in this repo. Run again with voices = kokoro to use the free voices.')
bad = {k: v for k, v in s['results'].items() if v != 'ok'}
if bad: sys.exit(f'{name} failed for: ' + json.dumps(bad) + '. Run again with voices = kokoro to use the free voices.')
print('made', len(s['results']), name, 'voice lines')
PY
rm -f "$OUT/status.json"
have_all "$OUT"
