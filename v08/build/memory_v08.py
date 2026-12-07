"""v0.8 memory (E2) and the word pointer -> twist map (part of E6). LAB BUILD, spec v1 draft 2026-11-10.

Memory per cluster j (spec v1 §2.4, Phase 0 choice N3k0): readable u1, deep u2, u3, in INTEGER units of 1/UNIT.
All rates are exact rationals; each update is computed exactly (Fraction) and rounded ONCE, half to even, to integer
units — pure Python integers, identical on every machine.
  night:   du_k = [g_{k-1}(u_{k-1} - u_k) + g_k(u_{k+1} - u_k)] / C_k,  C = (1, 2, 4), g = (1/10, 1/20);
           u1 also loses E*u1 (E = 1/50); u3 also loses D*u3 (D = 1/1000)
  mention: u1 += S*(1 - u1/U)   (S = 3/2, U = 10)
  dial:    n = clip(round_half_even(4*u1), 0, 40)
Pointer (spec v1 §2.4): tau (slot units, integer units of 1/UNIT) = deep-weighted centre of mass of the slots of the
words heard; w = deep weight. Each night, with dU = max(0, (u2+u3)_after - (u2+u3)_before) and the day's heard slots:
  w += dU;  tau += dU/w * (mean slot - tau);  then w <- w - W_DECAY*w (W_DECAY = 1/1000).
A cluster whose w is 0 has no pointer and its handle stays at birth (twist index q = 0): N0 for every unheard cluster.
Pointer -> twist (Phase 0 B1-B3): member slot p <-> word curve A^p B; the pointer rests on p while the twist is in
(-p*ell, (-p+1)*ell). The twist for pointer tau at dial level n is (c_n - tau)*ell_n, c_n the level's window centre (c_0 = 1/2; fix of
2026-11-11: the window moves with n); it is stored reduced (B2): K = floor(c_n - tau),
q = round_half_even(frac*Q) (q = Q -> K+1, q = 0). Table word curve r in -3..3 (reduced frame) = member slot p = r - K.
"""
from __future__ import annotations

from fractions import Fraction as Fr

UNIT = 10_000
C = (1, 2, 4)
G = (Fr(1, 10), Fr(1, 20))
E, D, S, U = Fr(1, 50), Fr(1, 1000), Fr(3, 2), 10
W_DECAY = Fr(1, 1000)
Q = 32
N_MAX = 40


def rnd(x: Fr) -> int:
    """Round a rational to the nearest integer, half to even (Python's round on Fraction is exact)."""
    return round(x)


def to_units(x: Fr) -> int:
    return rnd(x * UNIT)


def night(u):
    """u = [u1, u2, u3] in integer units -> next night's u (integer units)."""
    v = [Fr(x, UNIT) for x in u]
    d = [Fr(0)] * 3
    for k in range(2):
        flow = G[k] * (v[k] - v[k + 1]); d[k] -= flow; d[k + 1] += flow
    d = [d[k] / C[k] for k in range(3)]
    d[0] -= E * v[0]; d[2] -= D * v[2]
    return [to_units(v[k] + d[k]) for k in range(3)]


def mention(u):
    v1 = Fr(u[0], UNIT)
    return [to_units(v1 + S * (1 - v1 / U)), u[1], u[2]]


def dial(u):
    return min(N_MAX, max(0, rnd(Fr(4 * u[0], UNIT))))


def pointer_night(tau, w, du_units, slots):
    """tau, w, du in integer units; slots = the member slots heard today in this cluster (may be empty)."""
    if du_units > 0 and slots:
        w = w + du_units
        target = Fr(sum(slots), len(slots))
        tau = to_units(Fr(tau, UNIT) + Fr(du_units, w) * (target - Fr(tau, UNIT)))
    w = to_units(Fr(w, UNIT) * (1 - W_DECAY))
    return tau, w


import json as _json
from pathlib import Path as _Path
# per-dial-level window centres c_n (E6 finding 3; window_centres_v08.py), exact rationals of their 30-digit decimals
CENTRES = [Fr(x) for x in _json.loads((_Path(__file__).resolve().parent / "window_centres_v08.json").read_text())["c"]]


def twist_of(tau_units, w_units, n):
    """-> (K, q): the reduced twist putting the pointer word on slot tau at dial level n. No deep weight -> birth (0, 0).
    The twist (in windows) is c_n - tau: c_n centres the nearest word's window at level n (c_0 = 1/2)."""
    if w_units <= 0:
        return 0, 0
    x = CENTRES[n] - Fr(tau_units, UNIT)
    K = x.numerator // x.denominator
    q = rnd((x - K) * Q)
    if q == Q:
        K, q = K + 1, 0
    return K, q


def slot_of_word_curve(r, K):
    return r - K


def word_curve_of_slot(p, K):
    return p + K
