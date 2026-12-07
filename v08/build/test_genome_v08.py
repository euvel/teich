"""Tests for genome_v08.Body8 (E6). Exits 1 on any failed check.
    python3 test_genome_v08.py TICKS_N0 TICKS_WORDS OUT.json
 T6a N0: v0.4 Body and Body8 with every twist 0 (dials 0, 10, 25, 40 on four handles), same start, TICKS_N0 ticks:
     final state, dial counts, occupancy and unsettled ticks identical bit for bit.
 T6b determinism: Body8 with twists set, run twice: identical results and identical word counts.
 T6c word curves: debug body (every particle counts every handle's words), handles twisted at (n, q) incl. the worst
     seam-residual rows; Crofton estimate of each of the 3 nearest word curves A^r B (r = -1, 0, 1) vs its exact length:
     median relative error <= 2 %, max <= 6 % (one day ~ 86,400 ticks of 2,048 particles), and the pointer word
     (shortest exact) is the least-crossed word in every handle.
 T6d unsettled ticks = 0 in every run.
"""
import json
import math
import sys
import time

import mpmath as mp
import numpy as np

import genome_v04 as GN
import genome_v08 as G8
import handle_mp as H

mp.mp.dps = 80
fails = []; res = {}
TN0, TW_, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]

# T6a
t = time.time()
b4 = GN.Body(); b8 = G8.Body8()
for j, n in ((5, 10), (17, 25), (60, 40), (97, 0)):
    b4.set_dial(j, n); b8.set_dial(j, n)
pc, P, V = b4.start(GN.NP, 4242)
r4 = b4.run(pc, P, V, TN0); r8 = b8.run(pc, P, V, TN0)
same = all(np.array_equal(a, b) for a, b in zip(r4[0], r8[0])) and np.array_equal(r4[1], r8[1]) and np.array_equal(r4[2], r8[2]) and r4[3] == r8[3]
res["T6a_N0_identical"] = bool(same); res["T6a_seconds"] = round(time.time() - t)
if not same:
    fails.append("T6a: Body8 with twists 0 differs from v0.4's Body")
print("T6a", res["T6a_N0_identical"], res["T6a_seconds"], "s", flush=True)

# T6b
SETS = [(0, 0, 0), (1, 0, 8), (2, 0, 16), (3, 0, 24), (4, 20, 5), (5, 20, 20), (6, 40, 6), (7, 40, 26), (8, 33, 29), (9, 40, 17)]


def twisted(debug=False):
    b = G8.Body8(debug_all_words=debug)
    for j, n, q in SETS:
        b.set_dial(j, n); b.set_twist(j, q)
    return b


ba, bb = twisted(), twisted()
ra = ba.run(pc, P, V, min(TN0, 2000)); rb = bb.run(pc, P, V, min(TN0, 2000))
same = all(np.array_equal(a, b) for a, b in zip(ra[0], rb[0])) and np.array_equal(ra[1], rb[1]) and \
    np.array_equal(ba.last_words["act_words"], bb.last_words["act_words"]) and np.array_equal(ba.last_words["win_words"], bb.last_words["win_words"])
res["T6b_deterministic"] = bool(same)
if not same:
    fails.append("T6b: two runs differ")
print("T6b", same, flush=True)

# T6c
t = time.time()
bd = twisted(debug=True)
rd = bd.run(pc, P, V, TW_)
W = bd.last_words["words_all"]; occ = rd[2]
rows = []; errs = []
for j, n, q in SETS:
    A0, B0 = H.birth(3.2, 3.2, 3.2)
    A_n = H.move_A(A0, B0, stretch=G8.GN.DELTA * n)[0] if n else A0
    ell = float(H.length(A_n))
    A, B = (H.move_A(A0, B0, stretch=G8.GN.DELTA * n, twist=q / G8.Q * ell) if q else
            (H.move_A(A0, B0, stretch=G8.GN.DELTA * n) if n else (A0, B0)))
    exact = []
    for r in G8.KW:
        X = B; Ar = A if r >= 0 else H.inv(A)
        for _ in range(abs(r)):
            X = H.mul(Ar, X)
        exact.append(float(H.length(X)))
    area = float(G8.TW["H_area"][n, q])
    est = [float(W[j, i] / max(occ[j] * GN.DT, 1e-12) * math.pi * area / 2) for i in range(len(G8.KW))]
    rel = [abs(e - x) / x for e, x in zip(est, exact)]; errs += rel
    ptr_ok = int(np.argmin(exact)) == int(np.argmin(W[j]))
    rows.append({"j": j, "n": n, "q": q, "exact": exact, "est": est, "max_rel": max(rel), "pointer_least_crossed": ptr_ok})
    if not ptr_ok:
        fails.append(f"T6c: handle {j} (n={n}, q={q}) pointer word is not the least crossed")
res["T6c_rows"] = rows; res["T6c_median_rel"] = float(np.median(errs)); res["T6c_max_rel"] = float(max(errs))
res["T6c_seconds"] = round(time.time() - t)
if res["T6c_median_rel"] > 0.02 or res["T6c_max_rel"] > 0.06:
    fails.append(f"T6c: word-curve rates off (median {res['T6c_median_rel']:.3f}, max {res['T6c_max_rel']:.3f})")
print("T6c median", round(res["T6c_median_rel"], 4), "max", round(res["T6c_max_rel"], 4), res["T6c_seconds"], "s", flush=True)

# T6d
res["T6d_unsettled"] = [int(r4[3]), int(r8[3]), int(ra[3]), int(rd[3])]
if any(res["T6d_unsettled"]):
    fails.append(f"T6d: unsettled ticks {res['T6d_unsettled']}")
res["fails"] = fails; res["ALL_OK"] = not fails
json.dump(res, open(OUT, "w"), indent=1)
print("ALL OK" if not fails else "FAIL:\n" + "\n".join(fails))
sys.exit(0 if not fails else 1)
