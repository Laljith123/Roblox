"""Build the edit timeline from voice files.
usage: python3 timeline.py VOICE_DIR EXT OUT.json
Lays the lines out with short gaps, computes per-line loudness envelopes (100 Hz) for lip sync, and the shot start times."""
import sys, json, subprocess
import numpy as np

ORDER = ['N1', 'N2', 'N3', 'N4', 'N5', 'N6', 'N7', 'M1', 'N8', 'N9', 'N10', 'G1', 'N11', 'G2', 'N12', 'G3', 'N13', 'N14', 'T1', 'N15', 'G4']
GAP = {'N1': 0.1, 'N2': 0.15, 'N3': 0.12, 'N4': 0.15, 'N5': 0.25, 'N6': 0.1, 'N7': 0.3, 'M1': 0.15, 'N8': 0.15, 'N9': 0.3,
       'N10': 0.2, 'G1': 0.5, 'N11': 0.2, 'G2': 0.15, 'N12': 0.25, 'G3': 0.3, 'N13': 0.25, 'N14': 0.35, 'T1': 0.2, 'N15': 0.3, 'G4': 0.3}
TAIL = 1.4          # black after the last line
SR = 44100

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    th = 0.02 * np.abs(a).max()
    idx = np.where(np.abs(a) > th)[0]
    if len(idx): a = a[max(0, idx[0] - int(0.03 * SR)): idx[-1] + int(0.06 * SR)]
    return a

# shot anchors: (shot name, line, fraction of that line's duration)
SHOTS = [
    ('blink1', None, 0.0),      # night: a snowman's face, close... it blinks
    ('hook', 'N2', 0.0),        # the giant leans over the roofs and taps a snowman
    ('tap', 'N2', 0.6),         # fingertip taps snowman heads one after another
    ('rowday', 'N3', 0.0),      # day: kids beside their snowmen, camera slides along the row
    ('toomany', 'N3', 0.55),    # a snowman's eyes dart
    ('eyepeek', 'N4', 0.0),     # giant eye, close, narrowing
    ('build', 'N5', 0.0),       # midnight: Theo sneaks out and pats a snowman together
    ('take', 'N6', -0.15),      # Theo looks up, the finger comes down, he is lifted away
    ('morning', 'N7', 0.0),     # day: the row of snowmen
    ('hat', 'N7', 0.52),        # push in: one snowman wears Theo's green hat, Mia beside it
    ('theoq', 'M1', -0.2),      # Mia close: "Theo?"
    ('blink2', 'N8', -0.1),     # the hat snowman blinks
    ('hug', 'N9', 0.0),         # night: Mia hugs him
    ('hugclose', 'N9', 0.5),    # close: the snow on him begins to melt
    ('lightsout', 'N10', 0.0),  # the lights go out in a wave, the giant rises
    ('count', 'G1', -0.12),     # giant face whispering the count
    ('taps', 'G1', 0.38),       # finger taps the snowmen along the street, coming closer
    ('between', 'N11', 0.0),    # the finger hovers between Mia and Theo
    ('hiding', 'G2', -0.1),     # giant eye, close: "One short."
    ('melt', 'N12', 0.0),       # Theo half melted, scared
    ('roll', 'N12', 0.4),       # Mia rolls in the snow
    ('freeze', 'N12', 0.78),    # she stands stiff in his place
    ('hundred', 'G3', -0.15),   # the finger taps her snowy head
    ('smile', 'N13', 0.0),      # the giant smiles
    ('runhome', 'N13', 0.5),    # Theo runs home
    ('newsm', 'N14', 0.0),      # morning: Theo in front of a new snowman
    ('theoq2', 'T1', -0.2),     # Theo close: "Mia?"
    ('blink3', 'N15', 0.0),     # the new snowman's face... it blinks
    ('found', 'G4', -0.15),     # giant grin push in: "See you next winter."
    ('black', 'G4', 1.25),
]

def main(vdir, ext, out):
    t = 0.0; lines = {}; env = {}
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
