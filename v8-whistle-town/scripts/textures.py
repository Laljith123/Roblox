# Makes the painted textures for Whistle Town: sign, painting, clock face.
import sys, os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/user/work/tex'
FONT = sys.argv[2] if len(sys.argv) > 2 else '/usr/share/fonts/opentype/inter/Inter-Black.otf'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(3)

def wood(w, h, base=(120, 78, 44)):
    y = np.arange(h)[:, None]; x = np.arange(w)[None, :]
    g = np.sin(x / w * 40 + np.sin(y / 23.0) * 2 + rng.normal(0, 0.3, (h, 1))) * 0.5 + 0.5
    n = rng.normal(0, 1, (h // 8 + 1, w // 8 + 1)); n = np.kron(n, np.ones((8, 8)))[:h, :w]
    v = 0.75 + 0.18 * g + 0.05 * n
    arr = np.clip(np.array(base)[None, None, :] * v[..., None], 0, 255).astype(np.uint8)
    im = Image.fromarray(arr)
    d = ImageDraw.Draw(im)
    for k in range(1, 3):  # plank seams
        yy = h * k // 3; d.line([(0, yy), (w, yy)], fill=(50, 30, 16), width=4)
    return im

# ---- sign
W, H = 1024, 512
im = wood(W, H)
d = ImageDraw.Draw(im)
f = ImageFont.truetype(FONT, 150); f2 = ImageFont.truetype(FONT, 64)
for txt, yy, ff in (("NO", 40, f), ("WHISTLING", 190, f), ("BY ORDER OF PINEHOLLOW", 390, f2)):
    tw = d.textlength(txt, font=ff); x = (W - tw) / 2
    d.text((x + 5, yy + 5), txt, font=ff, fill=(40, 22, 10))
    d.text((x, yy), txt, font=ff, fill=(235, 225, 205) if ff is f2 else (240, 230, 210))
# red slash circle on the left? red paint drips under NO
d.ellipse([60, 50, 230, 220], outline=(200, 30, 20), width=18)
d.line([(85, 195), (205, 75)], fill=(200, 30, 20), width=18)
d.text((110, 85), "♪", font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 110), fill=(240, 230, 210))
im = im.filter(ImageFilter.GaussianBlur(0.6))
im.save(f'{OUT}/sign.png')

# ---- painting (sepia oil look): valley, town, far tiny hunched rock
W, H = 768, 1024
y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
sky = np.stack([200 - 60 * y, 170 - 60 * y, 120 - 50 * y], -1) * np.ones((1, W, 1))
im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
# far ridge
pts = [(0, 430)] + [(i, 430 - 40 * math.sin(i / 90) - 25 * math.sin(i / 37)) for i in range(0, W + 1, 16)] + [(W, 1024), (0, 1024)]
d.polygon(pts, fill=(118, 92, 60))
# the tiny Sleeper on the far ridge (hunched rock)
cx, cy = 560, 395
d.ellipse([cx - 22, cy - 30, cx + 22, cy + 18], fill=(80, 64, 44))
d.ellipse([cx - 12, cy - 44, cx + 10, cy - 22], fill=(80, 64, 44))
# near hills
pts = [(0, 600)] + [(i, 600 - 50 * math.sin(i / 140 + 1)) for i in range(0, W + 1, 16)] + [(W, 1024), (0, 1024)]
d.polygon(pts, fill=(140, 110, 66))
# town: little houses + tower
for i in range(14):
    hx = 120 + i * 38 + (i % 3) * 5; hy = 640 + (i % 2) * 18
    d.rectangle([hx, hy, hx + 30, hy + 28], fill=(190, 160, 110), outline=(70, 50, 30))
    d.polygon([(hx - 4, hy), (hx + 15, hy - 18), (hx + 34, hy)], fill=(110, 60, 40))
d.rectangle([330, 560, 360, 650], fill=(170, 140, 100), outline=(70, 50, 30)); d.polygon([(326, 560), (345, 520), (364, 560)], fill=(100, 60, 40))
d.ellipse([337, 575, 353, 591], fill=(230, 220, 190), outline=(60, 40, 20))
# pines
for i in range(40):
    px = random.Random(i).randint(0, W); py = random.Random(i + 99).randint(700, 980)
    d.polygon([(px, py - 50), (px - 16, py), (px + 16, py)], fill=(70, 72, 40))
a = np.asarray(im).astype(float)
# canvas texture + brush noise + vignette + crackle
n = rng.normal(0, 1, (H // 4 + 1, W // 4 + 1)); n = np.kron(n, np.ones((4, 4)))[:H, :W]
a *= (1 + 0.05 * n)[..., None]
yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)
a *= (1 - 0.9 * r ** 2)[..., None]
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
d = ImageDraw.Draw(im)
for i in range(60):
    rr = random.Random(i + 7); x0, y0 = rr.randint(0, W), rr.randint(0, H)
    d.line([(x0, y0), (x0 + rr.randint(-40, 40), y0 + rr.randint(-40, 40))], fill=(60, 45, 30), width=1)
# plaque text
f3 = ImageFont.truetype(FONT, 44)
d.rectangle([194, 930, 574, 995], fill=(150, 120, 50), outline=(80, 60, 20), width=3)
t = "PINEHOLLOW 1726"; tw = d.textlength(t, font=f3); d.text(((W - tw) / 2, 937), t, font=f3, fill=(50, 35, 15))
im.save(f'{OUT}/painting.png')

# ---- clock face
S = 1024
im = Image.new('RGB', (S, S), (236, 226, 196)); d = ImageDraw.Draw(im)
d.ellipse([10, 10, S - 10, S - 10], outline=(40, 30, 20), width=22)
d.ellipse([60, 60, S - 60, S - 60], outline=(40, 30, 20), width=6)
fr = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 92)
rom = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
for i, rn in enumerate(rom):
    ang = i / 12 * 2 * math.pi
    cx = S / 2 + math.sin(ang) * 370; cy = S / 2 - math.cos(ang) * 370
    tw = d.textlength(rn, font=fr); d.text((cx - tw / 2, cy - 55), rn, font=fr, fill=(30, 22, 15))
for i in range(60):
    ang = i / 60 * 2 * math.pi; r0 = 445 if i % 5 else 425
    d.line([(S / 2 + math.sin(ang) * r0, S / 2 - math.cos(ang) * r0), (S / 2 + math.sin(ang) * 470, S / 2 - math.cos(ang) * 470)], fill=(30, 22, 15), width=6 if i % 5 == 0 else 3)
im.save(f'{OUT}/clock.png')
print('textures ok')
