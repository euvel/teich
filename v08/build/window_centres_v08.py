"""Per-dial-level pointer window centres (fix of 2026-11-11). LAB BUILD.
The nearest word r = 0 owns a twist window of width ell_n (Phase 0 B1), but the window's POSITION moves with the dial
level n (E6 finding 3: all 32 twist steps at n = 0, only 22 at n = 40). For each n this computes, in 80 digits, the twist
b_n at which words r = 0 and r = -1 have equal length (the window's upper edge) and stores the centre as a fraction of
ell_n: c_n = b_n / ell_n - 1/2. Frozen as data (window_centres_v08.json, 30 significant digits); memory_v08 reads it.
    python3 window_centres_v08.py        -> window_centres_v08.json
"""
import json
from pathlib import Path

import mpmath as mp

import handle_mp as H
import mind4 as M

mp.mp.dps = 80
HERE = Path(__file__).resolve().parent


def lens(n, t):
    A0, B0 = H.birth(*M.BIRTH)
    A, B = H.move_A(A0, B0, stretch=mp.mpf("0.025") * n, twist=t) if (n or t) else (A0, B0)
    return H.length(B), H.length(H.mul(H.inv(A), B))


def centre(n):
    A0, B0 = H.birth(*M.BIRTH)
    ell = H.length(H.move_A(A0, B0, stretch=mp.mpf("0.025") * n)[0] if n else A0)
    lo, hi = ell / 4, ell * mp.mpf("1.000001")           # r = 0 shorter at lo; r = -1 shorter (or tied) at hi
    f = lambda t: lens(n, t)[0] - lens(n, t)[1]          # noqa: E731
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2 / ell - mp.mpf(1) / 2


if __name__ == "__main__":
    out = {"what": "pointer window centre c_n (fraction of ell_n) per dial level n = 0..40", "digits": 30,
           "c": [mp.nstr(centre(n), 30) for n in range(41)]}
    (HERE / "window_centres_v08.json").write_text(json.dumps(out, indent=1))
    print([round(float(x), 4) for x in out["c"]])
