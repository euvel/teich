"""The self's frozen laws (E8; LAB BUILD). Computed ONCE from Phase 0 wave b data (EVEN seeds only = calibration; odd
seeds stay for tests), with the exact v0.8 rules (acts_v08.word_1 at beta 0.2, glimpse_1), and frozen as integers:
  law_act[o]     = log P(word named at offset o from the pointer), milli-nats, o in -R..R
  law_glimpse[o] = log P(glimpse at offset o)
for an 11-word cluster (pointer in the middle; offsets beyond +-R pooled into the edge). The self uses them for every
cluster (declared simplification: cluster size and the deep strength are not known to it).
    python3 self_laws_v08.py PHASE0B_RES_DIR... -> self_laws_v08.json
"""
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np

import acts_v08 as A8

R = 5
M = 11


def main(dirs):
    files = [f for d in dirs for f in glob.glob(d + "/*.npz")]
    rng = np.random.default_rng(2026)
    act = np.ones(2 * R + 1); gl = np.ones(2 * R + 1)               # add-one smoothing
    for f in files:
        z = np.load(f, allow_pickle=False); m = json.loads(str(z["meta"]))
        if m["seed"] % 2:
            continue                                                # odd seeds are kept for tests
        cols = m["cols"]
        for j, fr in zip(m["J"], m["fracs"]):
            if fr == 0:
                continue
            idx = [cols.index(f"{j}:k{k}") for k in (-1, 0, 1)]
            C = z["cnt_86400"][:, idx].astype(int)
            centre = M // 2; slots = [centre - 1, centre, centre + 1]
            for p in range(C.shape[0] // 2):
                a = A8.word_1({"members": M, "near_counts": C[2 * p].tolist(), "near_slots": slots, "beta_milli": 200,
                               "dice": int(rng.integers(0, A8.DICE))})
                g = A8.glimpse_1({"members": M, "near_counts": C[2 * p + 1].tolist(), "near_slots": slots})
                act[max(-R, min(R, a - centre)) + R] += 1
                if g is not None:                                   # nights with nothing seen carry no glimpse
                    gl[max(-R, min(R, g - centre)) + R] += 1
    la = [int(round(1000 * math.log(x / act.sum()))) for x in act]
    lg = [int(round(1000 * math.log(x / gl.sum()))) for x in gl]
    out = {"R": R, "members_assumed": M, "beta_milli": 200, "law_act": la, "law_glimpse": lg,
           "n_act": int(act.sum()), "n_glimpse": int(gl.sum()), "source": "phase0b dials, even seeds"}
    Path(__file__).with_name("self_laws_v08.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("law_act", "law_glimpse", "n_act", "n_glimpse")}))


if __name__ == "__main__":
    main(sys.argv[1:])
