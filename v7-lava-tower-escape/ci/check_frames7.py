# Glitch check on the finished effects frames before the video is put together.
# Fails on: missing frames, unreadable frames, blank (white or black) frames.
# Warns on: sudden jumps between neighbouring frames (the film is one continuous take).
import sys, os, glob, numpy as np
from PIL import Image
NF = int(sys.argv[1]) if len(sys.argv) > 1 else 1080
D = '/home/user/render/frames_vfx7'
errors, warns, means, prev, diffs = [], [], [], None, []
for i in range(1, NF + 1):
    p = f'{D}/f{i:04d}.jpg'
    if not os.path.exists(p): errors.append(f'frame {i} missing'); prev = None; continue
    try:
        im = Image.open(p); im.load()
    except Exception as e:
        errors.append(f'frame {i} unreadable'); prev = None; continue
    if im.size != (1080, 1920): errors.append(f'frame {i} is {im.size}, not 1080x1920')
    g = np.asarray(im.convert('L').resize((135, 240)), np.float32)
    m = float(g.mean()); means.append(m)
    if m > 235: errors.append(f'frame {i} is nearly white (mean {m:.0f})')
    if m < 4: errors.append(f'frame {i} is nearly black (mean {m:.0f})')
    if prev is not None: diffs.append((i, float(np.abs(g - prev).mean())))
    prev = g
if diffs:
    d = np.array([x for _, x in diffs]); med = float(np.median(d))
    for i, x in diffs:
        if x > max(40.0, 6 * med): warns.append(f'frame {i}: big jump from the frame before ({x:.0f} vs usual {med:.1f})')
lines = [f'Checked {NF} frames: {len(errors)} errors, {len(warns)} warnings.'] + ['ERROR ' + e for e in errors] + ['WARN ' + w for w in warns]
print('\n'.join(lines))
s = os.environ.get('GITHUB_STEP_SUMMARY')
if s:
    open(s, 'a').write('### Frame glitch check\n\n' + '\n'.join('- ' + x for x in lines) + '\n')
sys.exit(1 if errors else 0)
