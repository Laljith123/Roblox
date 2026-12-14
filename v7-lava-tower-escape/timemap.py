# v7: identity time map (story time == output time)
import numpy as np
FPS = 24
SEND = 45.0
def O(s): return np.asarray(s, dtype=float)
def S(o): return np.asarray(o, dtype=float)
DUR_OUT = SEND; NF = int(round(DUR_OUT * FPS)); TS = np.arange(NF) / FPS
def frame_of(s): return int(np.clip(round(float(s) * FPS), 0, NF - 1))
