# After cart_fit7.py: rebuild the timeline with each Cartesia line's real length and mouth envelope,
# so the render's lip-sync and the captions follow the Cartesia voices.
import json, shutil, numpy as np, soundfile as sf
L = json.load(open('/home/user/audio7/timeline.json'))
for k, v in L.items():
    shutil.copy(f'/home/user/audio7/cart/{k}.wav', f'/home/user/audio7/{k}.wav')
    a, sr = sf.read(f'/home/user/audio7/{k}.wav')
    v['dur'] = len(a) / sr
    hop = sr // 96; n = len(a) // hop
    r = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    r = r / (r.max() + 1e-9); v['env96'] = [round(float(x), 3) for x in r]
json.dump(L, open('/home/user/audio7/timeline_cart.json', 'w'))
json.dump(L, open('/home/user/audio7/timeline.json', 'w'))
print('timeline rebuilt from', len(L), 'Cartesia lines')
