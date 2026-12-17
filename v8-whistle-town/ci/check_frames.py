"""Glitch check on every finished frame: all frames present, no white or empty frames,
no black frames outside the planned black ending, no sudden full-frame flashes.
usage: python3 check_frames.py POST_DIR TIMELINE.json FPS"""
import sys, os, json, math
import numpy as np
from PIL import Image
d, tlp, fps = sys.argv[1], sys.argv[2], float(sys.argv[3])
n = int(math.ceil(json.load(open(tlp))['total'] * fps))
missing = [f for f in range(n) if not os.path.exists(f'{d}/{f:05d}.jpg')]
if missing: sys.exit(f'{len(missing)} frames are missing, first: {missing[:10]}')
bad = []; prev = None
for f in range(n):
    meta = json.load(open(f'{d}/{f:05d}.json'))
    a = np.asarray(Image.open(f'{d}/{f:05d}.jpg').convert('L').resize((90, 160)), np.float32)
    m, sd = a.mean(), a.std()
    if meta.get('black'):
        if m > 3: bad.append((f, 'planned black frame is not black'))
    else:
        if m > 235: bad.append((f, f'white frame (mean {m:.0f})'))
        if m < 0.6: bad.append((f, f'black frame (mean {m:.1f})'))
        if sd < 0.5: bad.append((f, f'flat frame (std {sd:.1f})'))
    if prev is not None and not meta.get('black') and abs(m - prev) > 90: bad.append((f, f'flash: brightness jump {prev:.0f} -> {m:.0f}'))
    prev = m
if True:
    first = np.asarray(Image.open(f'{d}/00000.jpg').convert('L'), np.float32).mean()
    if first > 200: bad.append((0, 'first frame is white'))
for b in bad: print('PROBLEM frame', b[0], b[1])
if bad: sys.exit(f'{len(bad)} frames failed the glitch check')
print('all', n, 'frames passed the glitch check')
