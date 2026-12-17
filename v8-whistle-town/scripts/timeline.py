"""Build the edit timeline from voice files.
usage: python3 timeline.py VOICE_DIR EXT OUT.json
Reads N1..N15, M1, G1 (.wav or .mp3), lays them out with gaps, adds the two whistles,
computes per-line loudness envelopes (100 Hz) for lip sync, and the shot start times."""
import sys, json, subprocess
import numpy as np

ORDER = ['N1', 'N2', 'N3', 'N4', 'N5', 'N6', 'M1', 'N7', 'N8', 'N9', 'N10', 'N11', 'G1', 'N12', 'N13', 'N14', 'N15']
GAP = {'N1': 0.25, 'N2': 0.2, 'N3': 0.25, 'N4': 0.3, 'N5': 0.25, 'N6': 0.35, 'M1': 0.15, 'N7': 0.4, 'N8': 0.25,
       'N9': 0.3, 'N10': 0.35, 'N11': 0.3, 'G1': 0.25, 'N12': 0.4, 'N13': 0.2, 'N14': 0.35, 'N15': 0.45}
WHISTLE1 = 1.25   # Milo's whistle after N8
WHISTLE2 = 2.0    # giant's whistle after N15
TAIL = 1.3        # lights out + black after giant whistle
SR = 44100

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    # trim silence at both ends (threshold relative to peak)
    th = 0.02 * np.abs(a).max()
    idx = np.where(np.abs(a) > th)[0]
    if len(idx): a = a[max(0, idx[0] - int(0.03 * SR)): idx[-1] + int(0.06 * SR)]
    return a

# shot anchors: (shot name, line, fraction of that line's duration)
SHOTS = [
    ('hook', None, 0.0),
    ('sign', 'N1', 0.52),
    ('shh', 'N2', 0.0),
    ('cage', 'N2', 0.48),
    ('aerial', 'N3', 0.0),
    ('thumbmove', 'N3', 0.62),
    ('tiltup', 'N4', 0.0),
    ('painting', 'N4', 0.38),
    ('church', 'N5', 0.0),
    ('arrive', 'N6', 0.0),
    ('eyeroll', 'N6', 0.55),
    ('justrock', 'M1', -0.12),
    ('nighttower', 'N7', 0.0),
    ('ladder', 'N7', 0.33),
    ('breath', 'N7', 0.68),
    ('whistle', 'N8', 0.0),
    ('wave', 'W1', 0.35),
    ('nothing', 'N9', 0.0),
    ('clockstop', 'N10', 0.0),
    ('tilt', 'N11', 0.0),
    ('greta', 'G1', 0.0),
    ('thumbbend', 'G1', 0.62),
    ('rise', 'N12', 0.0),
    ('reveal', 'N13', -0.1),
    ('awake', 'N14', 0.0),
    ('gpucker', 'N15', 0.0),
    ('lightsout', 'W2', 0.45),
    ('black', 'W2', 1.0),
]

def main(vdir, ext, out):
    t = 0.0; lines = {}; env = {}; durs = {}
    for k in ORDER:
        t += GAP[k]
        a = load(f'{vdir}/{k}.{ext}')
        d = len(a) / SR
        lines[k] = [round(t, 4), round(t + d, 4)]
        hop = SR // 100
        n = len(a) // hop
        r = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, 1)) if n else np.zeros(1)
        env[k] = [round(float(x), 4) for x in (r / (r.max() + 1e-9))]
        t += d
        if k == 'N8':
            t += 0.15; lines['W1'] = [round(t, 4), round(t + WHISTLE1, 4)]; t += WHISTLE1
        if k == 'N15':
            t += 0.25; lines['W2'] = [round(t, 4), round(t + WHISTLE2, 4)]; t += WHISTLE2
    total = t + TAIL
    shots = []
    for name, ln, fr in SHOTS:
        if ln is None: st = 0.0
        else:
            a, b = lines[ln]; st = a + fr * (b - a)
        shots.append([name, round(st, 4)])
    json.dump(dict(lines=lines, env=env, shots=shots, total=round(total, 4), order=ORDER), open(out, 'w'), indent=1)
    print('total', round(total, 2), 's;', len(shots), 'shots')
    for i, (n, s) in enumerate(shots):
        e = shots[i + 1][1] if i + 1 < len(shots) else total
        print(f'  {n:11s} {s:6.2f} {e - s:5.2f}')

if __name__ == '__main__':
    main(*sys.argv[1:4])
