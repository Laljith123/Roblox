import json, numpy as np, soundfile as sf
L = json.load(open('/home/user/audio7/lines.json'))
anch = [("N1",0.1),("N2",1.6),("M1",3.1),("Z1",4.2),("M2",8.6),("Z2",12.1),("M3",13.9),("Z3",17.2),("M4",19.5),
        ("Z4",20.8),("M5",22.7),("M6",26.0),("M7",30.9),("Z5",31.7),("G1",36.3),("M8",38.6),("G2",39.7),("N4",42.8)]
end = 0
for k, a in anch:
    v = L[k]; a_, sr = sf.read(f'/home/user/audio7/{k}.wav'); hop = sr // 96
    r = np.array([np.sqrt(np.mean(a_[i:i + hop] ** 2)) for i in range(0, len(a_), hop)])
    r = np.clip(r / (np.percentile(r, 90) + 1e-9), 0, 1)
    st = max(a, end + 0.08)
    v['start'] = round(st, 3); v['sr'] = sr; v['env96'] = [round(float(x), 3) for x in r]; end = st + v['dur']
    print(k, round(st, 2), round(end, 2), v['text'])
json.dump(L, open('/home/user/audio7/timeline.json', 'w'))
