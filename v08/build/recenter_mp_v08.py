"""80-digit recentring of a twisted handle's frame (E1 fix, 2026-11-10). LAB BUILD.

Why: for long twisted handles (e.g. dial 40, twist 26/32: tr AB ~ 104) the v0.4 normal form puts the handle's
canonical seam point far from the frame's origin o, and float64 errors grow like e^distance: seam pinning misses by up to
~2e-7 (cosh - 1) and particles near that seam fail to settle. Fix: before any float geometry, conjugate the handle's
generators IN 80 DIGITS so that o sits at the midpoint of the common perpendicular between the dial axis (A) and the
boundary axis ([A, B]); then round once to float64. Every later step (domain, lifts, canonical point, seam) runs near o.
Used ONLY for twisted rows (q > 0); q = 0 keeps v0.4's exact path (N0).
"""
from __future__ import annotations

import mpmath as mp
import numpy as np

mp.mp.dps = 80


def handle_mp(x, y, z):
    """surface.handle in 80 digits (same normal form, same float traces as input)."""
    x, y, z = mp.mpf(x), mp.mpf(y), mp.mpf(z)
    lam = (x + mp.sqrt(x * x - 4)) / 2
    p = (z - y / lam) / (lam - 1 / lam); s = y - p
    return mp.matrix([[lam, 0], [0, 1 / lam]]), mp.matrix([[p, 1], [p * s - 1, s]])


def fixed_points(M):
    a, b, c, d = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    disc = mp.sqrt((a + d) ** 2 - 4)
    if abs(c) < mp.mpf(10) ** -60:                       # one fixed point at infinity
        return mp.inf, b / (d - a)
    return ((a - d) + disc) / (2 * c), ((a - d) - disc) / (2 * c)


def mobius(M, z):
    if z == mp.inf:
        return M[0, 0] / M[1, 0] if M[1, 0] != 0 else mp.inf
    return (M[0, 0] * z + M[0, 1]) / (M[1, 0] * z + M[1, 1])


def foot_on(geo_from, geo_on):
    """Foot, on geodesic geo_on = (u, v), of the common perpendicular with geo_from (both given by real endpoints)."""
    u2, v2 = geo_on
    if u2 == mp.inf:
        Mm = mp.matrix([[0, -1], [1, -v2]])               # z -> -1/(z - v2): u2 = inf -> 0, v2 -> inf
    elif v2 == mp.inf:
        Mm = mp.matrix([[1, -u2], [0, 1]])                # z -> z - u2
    else:
        Mm = mp.matrix([[1, -u2], [1, -v2]])              # z -> (z - u2)/(z - v2)
    p, q = (mobius(Mm, w) for w in geo_from)
    w = mp.mpc(0, mp.sqrt(p * q))                        # foot on the imaginary axis
    if p * q <= 0:
        raise ValueError("the geodesics intersect: no common perpendicular")
    Mi = mp.inverse(Mm)
    f = (Mi[0, 0] * w + Mi[0, 1]) / (Mi[1, 0] * w + Mi[1, 1])
    return mp.conj(f) if mp.im(f) < 0 else f            # a negative-determinant map swaps half-planes; geodesics are symmetric


def to_hyp(z):
    x, y = mp.re(z), mp.im(z)
    return [(x * x + y * y + 1) / (2 * y), -x / y, (x * x + y * y - 1) / (2 * y)]


def from_hyp(p):
    y = 1 / (p[0] - p[2]); return mp.mpc(-p[1] * y, y)


def recentered_generators(x, y, z):
    """-> (A, B, C) as float64 2x2 arrays, C = [A, B], conjugated in 80 digits so that o is the midpoint of the common
    perpendicular between the axes of A and C."""
    A, B = handle_mp(x, y, z)
    C = A * B * mp.inverse(A) * mp.inverse(B)
    gA, gC = fixed_points(A), fixed_points(C)
    f1 = foot_on(gC, gA); f2 = foot_on(gA, gC)           # feet on A's axis and on the boundary axis
    P1, P2 = to_hyp(f1), to_hyp(f2)
    q = [P1[i] + P2[i] for i in range(3)]
    nq = mp.sqrt(q[0] ** 2 - q[1] ** 2 - q[2] ** 2); mid = [qi / nq for qi in q]
    zc = from_hyp(mid); a = mp.sqrt(mp.im(zc))
    g = mp.matrix([[a, mp.re(zc) / a], [0, 1 / a]]); gi = mp.inverse(g)
    out = []
    for X in (A, B, C):
        Y = gi * X * g
        out.append(np.array([[float(Y[i, j]) for j in range(2)] for i in range(2)]))
    return tuple(out)
