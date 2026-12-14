import json, re, numpy as np, os
from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1920
TL = json.load(open('/home/user/audio7/timeline_cart.json'))
F = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
font = ImageFont.truetype(F, 74); font_big = ImageFont.truetype(F, 82)
COLS = {'N': (255, 255, 255), 'M': (90, 200, 255), 'Z': (255, 120, 210), 'G': (255, 80, 60)}
out = '/home/user/render/caps7'; os.makedirs(out, exist_ok=True)
states = []   # (t0, t1, file)
blank = f'{out}/blank.png'; Image.new('RGBA', (W, H), (0, 0, 0, 0)).save(blank)
n = 0
for k, L in sorted(TL.items(), key=lambda kv: kv[1]['start']):
    words = L['text'].split()
    # word timing: voiced region from the envelope, split by word length (+ pause at punctuation)
    env = np.array(L['env96']); voiced = np.where(env > 0.08)[0]
    v0, v1 = voiced[0] / 96, voiced[-1] / 96 + 0.05
    wts = [len(re.sub(r'[^A-Za-z0-9]', '', w)) + 2 + (3 if w[-1] in '.,!?' else 0) for w in words]
    cum = np.cumsum([0] + wts) / sum(wts)
    wt = [L['start'] + v0 + c * (v1 - v0) for c in cum]
    # group into chunks of up to 3 words, break after punctuation
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if len(cur) == 3 or w[-1] in '.!?,' or i == len(words) - 1:
            groups.append(cur); cur = []
    for g in groups:
        for j, wi in enumerate(g):
            t0 = wt[wi]; t1 = wt[wi + 1] if j < len(g) - 1 else (wt[g[-1] + 1] + 0.25)
            img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
            toks = [words[x] for x in g]
            fonts = [font_big if x == wi else font for x in g]
            widths = [d.textlength(tk, font=f) for tk, f in zip(toks, fonts)]
            space = 22; total = sum(widths) + space * (len(toks) - 1)
            x = (W - total) / 2; y = int(H * 0.70)
            for tk, f, wd, x_i in zip(toks, fonts, widths, g):
                col = COLS[L['spk']] if x_i == wi else (255, 255, 255)
                d.text((x, y), tk, font=f, fill=col + (255,), stroke_width=9, stroke_fill=(0, 0, 0, 255), anchor='ls')
                x += wd + space
            fn = f'{out}/c{n:03d}.png'; img.save(fn); n += 1
            states.append((t0, t1, fn))
# concat list covering 0..60 with blanks
lines = []; t = 0.0
for t0, t1, fn in states:
    if t0 > t + 1e-3: lines.append((blank, t0 - t)); t = t0
    t1 = max(t1, t + 0.04)
    lines.append((fn, t1 - t)); t = t1
import sys; sys.path.insert(0, "/home/user/scripts"); from timemap import DUR_OUT
lines.append((blank, DUR_OUT - t))
with open(f'{out}/list.txt', 'w') as f:
    for fn, d_ in lines:
        f.write(f"file '{fn}'\nduration {d_:.4f}\n")
    f.write(f"file '{blank}'\n")
print(n, 'caption states')
