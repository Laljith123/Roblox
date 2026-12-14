# fit the Cartesia lines into the v7 timing (slots fixed by the rendered lip-sync)
import os, json, subprocess, numpy as np, soundfile as sf
L = json.load(open('/home/user/audio7/timeline.json'))
os.makedirs('/home/user/audio7/cart', exist_ok=True)
import os
SRC = os.environ.get('CART_SRC', '/home/claude/roblox/v7-lava-tower-escape/voices')
order = sorted(L, key=lambda k: L[k]['start'])
for i, k in enumerate(order):
    v = L[k]; sr = v['sr']
    raw = f'/home/user/audio7/cart/{k}_raw.wav'
    af = 'aresample=24000'
    if v['spk'] == 'G': af = 'asetrate=44100*0.86,aresample=24000'   # deeper giant
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{SRC}/{k}.mp3', '-af', af, '-ac', '1', raw], check=True)
    a, _ = sf.read(raw)
    env = np.convolve(np.abs(a), np.ones(240) / 240, 'same'); on = np.where(env > 0.01)[0]
    a = a[max(on[0] - 120, 0): on[-1] + 480]
    n = len(a) / sr
    nxt = L[order[i + 1]]['start'] if i + 1 < len(order) else 45.0
    slot = nxt - v['start'] - 0.06 + (0.22 if k == 'M7' else 0.0)
    target = max(v['dur'], min(n / 1.45, slot))
    target = min(target, slot, n)
    r = n / target
    sf.write(raw, a, sr)
    filt = []
    rr = r
    while rr > 2.0: filt.append('atempo=2.0'); rr /= 2.0
    filt.append(f'atempo={rr:.4f}')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', ','.join(filt), '-ar', str(sr), f'/home/user/audio7/cart/{k}.wav'], check=True)
    b, _ = sf.read(f'/home/user/audio7/cart/{k}.wav')
    print(k, v['spk'], 'kokoro', round(v['dur'], 2), 'cart', round(n, 2), 'slot', round(slot, 2), '->', round(len(b) / sr, 2), 'x', round(r, 2))
