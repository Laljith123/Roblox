import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("/home/user/voices/kokoro-v1.0.onnx", "/home/user/voices/voices-v1.0.bin")
V = {"N": ("am_michael", 1.30), "M": ("am_puck", 1.40), "Z": ("af_heart", 1.38), "G": ("am_onyx", 1.20)}
LINES = [("N1", "N", "Thirty seconds. One exit."), ("N2", "N", "And the lava never stops."),
         ("M1", "M", "Go, go, go!"), ("Z1", "Z", "Up the tower, move!"), ("M2", "M", "Jump!"),
         ("Z2", "Z", "Jump pad!"), ("M3", "M", "Hey! No fair!"), ("Z3", "Z", "Come on, Max! Faster!"),
         ("M4", "M", "What is that thing?!"), ("Z4", "Z", "Jump it!"), ("M5", "M", "Too close!"),
         ("M6", "M", "The lava's right behind us!"), ("M7", "M", "One player only?!"),
         ("Z5", "Z", "Then we jump together!"), ("G1", "G", "Wait... how did you get out?"),
         ("M8", "M", "Uh... G G?"), ("G2", "G", "Fine. Level two. No exits."), ("N4", "N", "Escaping was only level one.")]
out = {}
for id_, sp, txt in LINES:
    v, s = V[sp]
    a, sr = k.create(txt, voice=v, speed=s, lang="en-us")
    a = np.asarray(a, dtype=np.float64)
    idx = np.where(np.abs(a) > 0.01 * np.abs(a).max())[0]
    a = a[max(idx[0] - 300, 0): idx[-1] + 700]
    if sp == "G":   # giant: pitch and tempo down
        f = 0.74; n = int(len(a) / f); a = np.interp(np.arange(n) * f, np.arange(len(a)), a)
    sf.write(f"/home/user/audio7/{id_}.wav", a, sr)
    out[id_] = {"spk": sp, "text": txt.replace("G G", "GG"), "dur": round(len(a) / sr, 3)}
    print(id_, round(len(a) / sr, 2), txt)
json.dump(out, open("/home/user/audio7/lines.json", "w"), indent=1)
