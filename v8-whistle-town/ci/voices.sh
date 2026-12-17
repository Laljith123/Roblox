#!/bin/bash
# usage: voices.sh MODE OUTDIR   (MODE = cartesia | kokoro)
# cartesia: use the MP3s committed by the "v8 Whistle Town voices" workflow if all are there,
#           otherwise make them now with the CARTESIA_API_KEY secret (not committed).
# kokoro:   use the free Kokoro voices committed in the repo.
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd); MODE=$1; OUT=$2; mkdir -p "$OUT"
IDS=$(python3 -c "import json;print(' '.join(l['id'] for l in json.load(open('$HERE/voices/lines.json'))['lines']))")
have_all() { for i in $IDS; do [ -s "$1/$i.mp3" ] || return 1; done; }
if [ "$MODE" = kokoro ]; then
  cp "$HERE"/voices/kokoro/*.mp3 "$OUT"/; echo "using the free Kokoro voices"; exit 0
fi
if have_all "$HERE/voices/cartesia"; then
  cp "$HERE"/voices/cartesia/*.mp3 "$OUT"/; echo "using the committed Cartesia voices"; exit 0
fi
python3 - "$HERE/voices/lines.json" "$OUT" <<'PY'
import json, sys
r = json.load(open(sys.argv[1])); r['out_dir'] = sys.argv[2]; r.pop('list_voices', None)
json.dump(r, open('/tmp/v8_voice_req.json', 'w'))
PY
python3 "$HERE/../tools/cartesia_voices.py" /tmp/v8_voice_req.json
python3 - "$OUT" <<'PY'
import json, sys
s = json.load(open(sys.argv[1] + '/status.json'))
if not s['key_present']: sys.exit('The CARTESIA_API_KEY secret is missing in this repo. Run again with voices = kokoro to use the free voices.')
bad = {k: v for k, v in s['results'].items() if v != 'ok'}
if bad: sys.exit('Cartesia failed for: ' + json.dumps(bad) + '. Run again with voices = kokoro to use the free voices.')
print('made', len(s['results']), 'Cartesia voice lines')
PY
have_all "$OUT"
