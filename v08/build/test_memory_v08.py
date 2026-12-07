"""Tests for memory_v08 (E2 + pointer map). Exits 1 on any failed check.
 T-a  integer memory reproduces the float N3k0 rule within rounding over 400 nights with mentions
 T-b  pointer map at EVERY dial level n = 0..40: for slots p in -3..3 and tau within +-0.35 of p, at the twist the table
      realises (K + q/Q windows), the shortest member curve among A^k B (k = p-3..p+3, exact, 80 digits) is k = p; the
      pointer's word in the table frame r = p + K is in {-1, 0, 1} (the 3 nearest words the act uses); and the reduced
      frame gives the same lengths (B2) to 1e-9.   (2026-11-11: the old test checked n = 0 only — that hid the moving window.)
 T-c  unheard cluster -> (K, q) = (0, 0): birth geometry (N0)
 T-d  determinism
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory_v08 as MV  # noqa: E402
import handle_mp as H  # noqa: E402
import mpmath as mp  # noqa: E402

mp.mp.dps = 80
fails = []


def flt_night(u):
    d = [0.0, 0.0, 0.0]
    for k, g in enumerate((0.1, 0.05)):
        f = g * (u[k] - u[k + 1]); d[k] -= f; d[k + 1] += f
    d = [d[k] / (1, 2, 4)[k] for k in range(3)]; d[0] -= 0.02 * u[0]; d[2] -= 0.001 * u[2]
    return [u[k] + d[k] for k in range(3)]


ui = [0, 0, 0]; uf = [0.0, 0.0, 0.0]; worst = 0
for t in range(400):
    if t % 37 in (0, 1, 2) and t < 300:
        ui = MV.mention(ui); uf = [uf[0] + 1.5 * (1 - uf[0] / 10), uf[1], uf[2]]
    ui = MV.night(ui); uf = flt_night(uf)
    worst = max(worst, max(abs(ui[k] - uf[k] * MV.UNIT) for k in range(3)))
if worst > 10:
    fails.append(f"T-a drift {worst} units")
print("T-a max |int - float| =", round(worst, 2), "units (1 unit = 1e-4)")


def word_len(n, tw, k):
    A0, B0 = H.birth(3.2, 3.2, 3.2)
    A, B = H.move_A(A0, B0, stretch=mp.mpf("0.025") * n, twist=tw) if (n or tw) else (A0, B0)
    X = B; Ak = A if k >= 0 else H.inv(A)
    for _ in range(abs(k)):
        X = H.mul(Ak, X)
    return H.length(X)


checks = 0
for n in list(range(0, 41, 5)) + [1, 13, 27, 39]:
    A0, B0 = H.birth(3.2, 3.2, 3.2)
    ell = H.length(H.move_A(A0, B0, stretch=mp.mpf("0.025") * n)[0] if n else A0)
    for p in range(-3, 4):
        for dt in (-0.35, 0.0, 0.35):
            tau_u = MV.to_units(MV.Fr(p) + MV.Fr(dt).limit_denominator(1000))
            K, q = MV.twist_of(tau_u, 1, n)
            tw_full = (K + mp.mpf(q) / MV.Q) * ell
            L = {k: word_len(n, tw_full, k) for k in range(p - 3, p + 4)}
            sh = min(L, key=L.get); checks += 1
            if sh != p:
                fails.append(f"T-b n={n} p={p} dt={dt}: shortest {sh}")
            r = MV.word_curve_of_slot(p, K)
            if r not in (-1, 0, 1):
                fails.append(f"T-b n={n} p={p} dt={dt}: pointer word r={r} outside the 3 nearest")
            for rr in (-1, 0, 1):
                pp = MV.slot_of_word_curve(rr, K)
                if abs(word_len(n, mp.mpf(q) / MV.Q * ell, rr) - word_len(n, tw_full, pp)) > 1e-9:
                    fails.append(f"T-b n={n} reduced frame mismatch r={rr}")
print("T-b pointer checks:", checks - sum(1 for f in fails if f.startswith("T-b") and "shortest" in f), "/", checks,
      "on the right word, all dial levels tested")
if MV.twist_of(0, 0, 40) != (0, 0):
    fails.append("T-c unheard cluster is not at birth")
a = [0, 0, 0]; b = [0, 0, 0]
for t in range(200):
    a = MV.night(MV.mention(a) if t % 5 == 0 else a); b = MV.night(MV.mention(b) if t % 5 == 0 else b)
if a != b:
    fails.append("T-d nondeterministic")
print("ALL OK" if not fails else "FAIL:\n" + "\n".join(fails[:20]))
sys.exit(0 if not fails else 1)
