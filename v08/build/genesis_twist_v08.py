"""v0.8 genesis TWIST table (E1; LAB BUILD, spec v1 draft 2026-11-10). Lab only — nothing here is frozen or anchored.

Extends v0.4's genesis table along a second axis, the Fenchel–Nielsen twist of the handle along its own dial curve:
for every dial level n = 0..40 and twist index q = 0..Q-1 (twist = q/Q of the dial length ell_n, the window in which the
word pointer stays on one slot; B1/B2 of Phase 0), the handle's faces, the pinned seams composed into its exit faces
(both sides, every pants cuff), its dial lifts, and the lifts of its 7 nearest word curves A^k B, k = -3..3.
All products are taken here: a wake only COPIES rows (the genome_v04 principle). Long twists are never built: a twist of
K full windows is the same shape with word labels shifted by K (B2), and K is an integer in the creature's state.

N0 by construction AND by check: q = 0 is computed by exactly v0.4's call, and every q = 0 row must equal v0.4's table
bit for bit (verify()).

    python3 genesis_twist_v08.py shard N_LO N_HI OUT.npz     (Kaggle: shards of dial levels)
    python3 genesis_twist_v08.py merge OUT_STEM shard1.npz ...  -> twist_v08.bin + twist_v08.json (index + sha256)
    python3 genesis_twist_v08.py verify OUT_STEM                -> N0 check against geometry_v04 + sizes
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_pants as BP  # noqa: E402
import handle_mp as H  # noqa: E402
import mind4 as M  # noqa: E402
import recenter_mp_v08 as RC  # noqa: E402

DELTA, N_MAX, Q = 0.025, 40, 32
KW = (-3, -2, -1, 0, 1, 2, 3)
inv = np.linalg.inv


def handle(n, q, ell_n):
    """Exactly v0.4's HandleCache.get for q = 0; with an extra twist q/Q*ell_n otherwise."""
    A0, B0 = H.birth(*M.BIRTH)
    if q == 0:
        A, B = H.move_A(A0, B0, stretch=DELTA * n) if n else (A0, B0)
    else:
        A, B = H.move_A(A0, B0, stretch=DELTA * n, twist=q / Q * ell_n)
    x, y, z = float(H.tr(A)), float(H.tr(B)), float(H.tr(H.mul(A, B)))
    if q == 0:
        G, Bd = BP.handle_group(x, y, z)                  # v0.4's exact path (N0)
    else:
        Ar, Br, Cr = RC.recentered_generators(x, y, z)    # 80-digit recentring (see recenter_mp_v08)
        G, Bd = [Ar, Br], [Cr]
    dom = BP.piece_domain(G, Bd, L=8 if q == 0 else 10)      # twisted rows: words to length 10 (E6 finding 2)
    lifts = BP.lifts(G[0], G, dom["radius"], L=7)
    words = []
    for k in KW:
        Mk = np.linalg.matrix_power(G[0], k) if k >= 0 else np.linalg.matrix_power(inv(G[0]), -k)
        words.append(BP.lifts(Mk @ G[1], G, dom["radius"], L=7))
    return {"G": G, "bnd": Bd[0], "dom": dom, "canon": M.perp_foot(G[0], Bd[0]), "dial_len": BP.S.length(G[0]),
            "dial_lifts": lifts, "word_lifts": words, "traces": (x, y, z)}


def pants():
    M.DELTA = DELTA
    h0 = M.HandleCache().get(0)
    kappa = np.trace(h0["bnd"]); delta = 2 * math.acosh(-kappa / 2)
    PG, PB = BP.pants_group(delta)
    PG, gc = BP.recenter(PG, BP.midpoint_between_axes(PG[0], PG[1])); PB = [inv(gc) @ h @ gc for h in PB]
    pdom = BP.piece_domain(PG, PB, L=8)
    pcanon = [M.perp_foot(PB[(i + 1) % 3], PB[i]) for i in range(3)]
    return PB, pdom, pcanon



def pin_residual(h_from, x_from, h_to, x_to, T):
    """cosh(distance) - 1 between the pinned image of the canonical point and its target (recorded, 0 ideally)."""
    return float(-BP.S.mink(T @ x_from, x_to)) - 1.0

def shard(n_lo, n_hi, out):
    """Padding is automatic: this shard pads to its own maxima; merge() pads every shard to the global maxima."""
    PB, pdom, pcanon = pants()
    LV = n_hi - n_lo
    hs = {}
    for a, n in enumerate(range(n_lo, n_hi)):
        A_n = H.move_A(*H.birth(*M.BIRTH), stretch=DELTA * n)[0] if n else H.birth(*M.BIRTH)[0]
        ell_n = float(H.length(A_n))
        for q in range(Q):
            hs[a, q] = handle(n, q, ell_n)
        print(f"level {n} built", flush=True)
    Fm = max(max(len(h["dom"]["faces"]) for h in hs.values()), len(pdom["faces"]))
    Km = max(len(h["dial_lifts"]) for h in hs.values())
    Lm = max(max(len(w) for w in h["word_lifts"]) for h in hs.values())
    T = {"H_fn": np.zeros((LV, Q, Fm, 3)), "H_kind": np.zeros((LV, Q, Fm), np.int64),
         "H_G": np.tile(np.eye(3), (LV, Q, 3, Fm, 1, 1)), "H_ln": np.zeros((LV, Q, Km, 3)),
         "H_nl": np.zeros((LV, Q), np.int64), "H_len": np.zeros((LV, Q)), "H_area": np.zeros((LV, Q)),
         "H_rad": np.zeros((LV, Q)), "PH_G": np.tile(np.eye(3), (LV, Q, 3, Fm, 1, 1)),
         "W_ln": np.zeros((LV, Q, len(KW), Lm, 3)), "W_nl": np.zeros((LV, Q, len(KW)), np.int64),
         "traces": np.zeros((LV, Q, 3)), "pin_resid": np.zeros((LV, Q, 3))}
    T["H_fn"][..., 0] = -1.0; T["H_ln"][..., 0] = 1.0; T["W_ln"][..., 0] = 1.0       # padding never violated / crossed
    for a, n in enumerate(range(n_lo, n_hi)):
        for q in range(Q):
            h = hs[a, q]
            faces = h["dom"]["faces"]
            T["H_len"][a, q] = h["dial_len"]; T["H_area"][a, q] = h["dom"]["area"]; T["H_rad"][a, q] = h["dom"]["radius"]
            T["traces"][a, q] = h["traces"]
            T["H_nl"][a, q] = len(h["dial_lifts"])
            for i, nrm in enumerate(h["dial_lifts"]):
                T["H_ln"][a, q, i] = nrm
            for w, lw in enumerate(h["word_lifts"]):
                T["W_nl"][a, q, w] = len(lw)
                for i, nrm in enumerate(lw):
                    T["W_ln"][a, q, w, i] = nrm
            for c in range(3):
                T_hp = M.pinned_seam(h["bnd"], h["canon"], PB[c], pcanon[c])      # v0.4's strict pinning, every row
                T["pin_resid"][a, q, c] = pin_residual(h["bnd"], h["canon"], PB[c], pcanon[c], T_hp)
                T_ph = inv(T_hp)
                for f, (nrm, (kind, Ginv, bi)) in enumerate(faces):
                    T["H_fn"][a, q, f] = nrm
                    T["H_kind"][a, q, f] = 1 if kind == "pair" else 2
                    T["H_G"][a, q, c, f] = Ginv if kind == "pair" else T_hp @ Ginv
                for f, (nrm, (kind, Ginv, bi)) in enumerate(pdom["faces"]):
                    if kind == "exit" and bi == c:
                        T["PH_G"][a, q, c, f] = T_ph @ Ginv
        print(f"level {n} done", flush=True)
    np.savez(out, n_lo=n_lo, n_hi=n_hi, **T)


def merge(stem, parts):
    zs = sorted((np.load(p) for p in parts), key=lambda z: int(z["n_lo"]))
    if [int(z["n_lo"]) for z in zs][0] != 0 or int(zs[-1]["n_hi"]) != N_MAX + 1 or any(
            int(zs[i]["n_hi"]) != int(zs[i + 1]["n_lo"]) for i in range(len(zs) - 1)):
        raise SystemExit("shards do not tile levels 0..40 exactly")
    names = [k for k in zs[0].files if k not in ("n_lo", "n_hi")]
    # pad every shard to the global maxima: (array, axis padded, fill row)
    PAD = {"H_fn": (2, np.array([-1.0, 0, 0])), "H_kind": (2, 0), "H_G": (3, np.eye(3)), "PH_G": (3, np.eye(3)),
           "H_ln": (2, np.array([1.0, 0, 0])), "W_ln": (3, np.array([1.0, 0, 0]))}
    T = {}
    for k in names:
        arrs = [z[k] for z in zs]
        if k in PAD:
            ax, fill = PAD[k]; m = max(a.shape[ax] for a in arrs); out = []
            for a in arrs:
                extra = m - a.shape[ax]
                if extra:
                    shp = list(a.shape); shp[ax] = extra
                    pad = np.empty(shp, a.dtype); pad[...] = fill
                    a = np.concatenate([a, pad], ax)
                out.append(a)
            arrs = out
        T[k] = np.concatenate(arrs, 0)
    sizes = {"F": int(T["H_fn"].shape[2]), "K": int(T["H_ln"].shape[2]), "LW": int(T["W_ln"].shape[3]),
             "pin_resid_max": float(np.abs(T["pin_resid"]).max()), "pin_tol": 1e-10, "twisted_frames": "80-digit recentred"}
    blob = bytearray(); index = []
    for name in sorted(T):
        a = np.ascontiguousarray(T[name]); dt = "<f8" if a.dtype.kind == "f" else "<i8"; b = a.astype(dt).tobytes()
        index.append({"name": name, "dtype": dt, "shape": list(a.shape), "offset": len(blob), "nbytes": len(b)}); blob += b
    sha = hashlib.sha256(bytes(blob)).hexdigest()
    meta = {"DELTA": DELTA, "N_MAX": N_MAX, "Q": Q, "KW": list(KW), "sizes": sizes,
            "birth_traces": list(M.BIRTH), "extends": "geometry_v04 (q = 0 rows identical)"}
    Path(f"{stem}.bin").write_bytes(bytes(blob))
    Path(f"{stem}.json").write_text(json.dumps({"sha256": sha, "meta": meta, "arrays": index}, indent=1))
    print("twist table", len(blob), "bytes, sha256", sha)


def load(stem):
    idx = json.loads(Path(f"{stem}.json").read_text()); raw = Path(f"{stem}.bin").read_bytes()
    if hashlib.sha256(raw).hexdigest() != idx["sha256"]:
        raise RuntimeError("twist table does not match its recorded sha256")
    return {a["name"]: np.frombuffer(raw, dtype=a["dtype"], count=int(np.prod(a["shape"])), offset=a["offset"]).reshape(a["shape"])
            for a in idx["arrays"]}, idx


def verify(stem):
    import genome_v04 as GN
    T, idx = load(stem); V = GN.TABLE; F4, K4 = GN.META["F"], GN.META["K"]
    res = {}
    res["H_fn_q0"] = bool(np.array_equal(T["H_fn"][:, 0, :F4], V["H_fn"]) and np.all(T["H_fn"][:, 0, F4:, 0] == -1.0))
    res["H_kind_q0"] = bool(np.array_equal(T["H_kind"][:, 0, :F4], V["H_kind"]))
    res["H_G_q0"] = bool(np.array_equal(T["H_G"][:, 0, :, :F4], V["H_G"]))
    res["PH_G_q0"] = bool(np.array_equal(T["PH_G"][:, 0, :, :F4], V["PH_G"]))
    res["H_ln_q0"] = bool(np.array_equal(T["H_ln"][:, 0, :K4], V["H_ln"]))
    res["H_nl_q0"] = bool(np.array_equal(T["H_nl"][:, 0], V["H_nl"]))
    res["H_len_q0"] = bool(np.array_equal(T["H_len"][:, 0], V["H_len"]))
    res["dial_len_independent_of_twist_max_rel"] = float(np.max(np.abs(T["H_len"] / T["H_len"][:, :1] - 1)))
    res["F_used"] = int((T["H_kind"] > 0).sum(-1).max()); res["K_used"] = int(T["H_nl"].max()); res["LW_used"] = int(T["W_nl"].max())
    res["N0_rows_identical"] = all(v for k, v in res.items() if k.endswith("_q0"))
    print(json.dumps(res, indent=1)); return res


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "shard":
        shard(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif cmd == "merge":
        merge(sys.argv[2], sys.argv[3:])
    elif cmd == "verify":
        verify(sys.argv[2])
