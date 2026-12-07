"""v0.8 body (E6; LAB BUILD, spec v1 draft 2026-11-10). v0.4's Body with one declared change: a handle's rows are
copied from the genesis TWIST table at (dial level n, twist index q) instead of the v0.4 table at n. Every q = 0 row of
the twist table equals v0.4's row bit for bit (E1 verify), so a body whose twists are all 0 lives exactly as v0.4's.

Word curves (spec v1 §2.5–2.6, amended 2026-11-11): each handle j carries its 3 nearest word curves A^r B (r = -1, 0, 1,
reduced frame); the table keeps r = -3..3 but longer words are not used (E6 finding 1). Two
designated particles count crossings of handle j's word curves while they are inside handle j: the ACT particle 1 + j
and the WINDOW particle NP - 1 - j (particle 0 is the Sky's). Counting reads positions only; it never changes the
dynamics. run() returns exactly v0.4's tuple; the counts are left in self.last_words = {act_words[j, r], win_words[j, r]}. debug_all_words=True counts every
particle's crossings of every handle's word curves (tests only; never in the creature).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

import genome_v04 as GN

HERE = Path(__file__).resolve().parent
TW_STEM = HERE / "twist_v08"
TW_SHA = "037869deaa1677a9172ec01445c708b92d3729c1f1ee7af69a3d394240ddf6bc"


def _load_twist(stem=TW_STEM):
    idx = json.loads(Path(f"{stem}.json").read_text()); raw = Path(f"{stem}.bin").read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != idx["sha256"] or sha != TW_SHA:
        raise RuntimeError("twist table does not match its recorded sha256 — refusing to build a body")
    T = {a["name"]: np.frombuffer(raw, dtype=a["dtype"], count=int(np.prod(a["shape"])), offset=a["offset"])
         .reshape(a["shape"]).astype(np.float64 if a["dtype"] == "<f8" else np.int64) for a in idx["arrays"]}
    return T, idx["meta"]


TW, TW_META = _load_twist()
Q = TW_META["Q"]; KW_TABLE = TW_META["KW"]
KW = (-1, 0, 1)                     # spec v1 amendment 2026-11-11: only the 3 nearest words are measured
KW_COLS = [KW_TABLE.index(k) for k in KW]
FW, KWID, LW = TW_META["sizes"]["F"], TW_META["sizes"]["K"], TW_META["sizes"]["LW"]
# Speed (2026-11-28, bit-identical): the table pads every word curve to LW line slots with [1, 0, 0]; such a slot reads
# -q0 < 0 on the hyperboloid (q0 >= 1), so it never changes sign and never counts. Only the first LW_USE slots of the
# words in KW are real; the rest are dropped (asserted below: every dropped slot is padding, for every dial and twist).
_WSEL = TW["W_ln"][:, :, KW_COLS]
_REAL = ~((_WSEL[..., 0] == 1.0) & (_WSEL[..., 1] == 0.0) & (_WSEL[..., 2] == 0.0))
LW_USE = int(np.nonzero(_REAL.any(axis=(0, 1, 2)))[0].max()) + 1
assert not _REAL[..., LW_USE:].any(), "a dropped word-line slot is not padding"
del _WSEL, _REAL
mk = GN.mk; C_DT, S_DT = GN.C_DT, GN.S_DT


class Body8(GN.Body):
    def __init__(self, g=GN.G, np_=GN.NP, debug_all_words=False):
        if FW != GN.META["F"]:
            raise RuntimeError("twist table face width differs from v0.4's")
        self.q = np.zeros(g, dtype=np.int64)
        self.NPART = np_; self.debug = debug_all_words
        super().__init__(g)
        N = len(self.pieces)
        ln = np.zeros((N, KWID, 3)); ln[:, :, 0] = 1.0; ln[:, : self.ln.shape[1]] = self.ln
        lc = np.full((N, KWID), -1); lc[:, : self.lc.shape[1]] = self.lc
        self.ln, self.lc = ln, lc                       # wider dial-lift table: padding is never crossed
        self.wln = np.zeros((g, len(KW), LW_USE, 3)); self.wln[..., 0] = 1.0
        for j in range(g):
            self._write_handle(j)

    def _write_handle(self, j):
        if not hasattr(self, "wln"):                      # during v0.4's __init__: its own rows
            return super()._write_handle(j)
        n, q = int(self.n[j]), int(self.q[j]); pk, c = self.hang[j]
        self.fn[j] = TW["H_fn"][n, q]
        self.fG[j] = TW["H_G"][n, q, c]
        self.ft[j] = np.where(TW["H_kind"][n, q] == 2, pk, j)
        self.ln[j] = TW["H_ln"][n, q]
        self.lc[j] = np.where(np.arange(KWID) < TW["H_nl"][n, q], j, -1)
        into = (GN.TABLE["P_kind"] == 2) & (GN.TABLE["P_bi"] == c)
        self.fG[pk, into] = TW["PH_G"][n, q, c, into]; self.ft[pk, into] = j
        self.wln[j] = TW["W_ln"][n, q][KW_COLS][:, :LW_USE]

    def set_twist(self, j, q):
        if not 0 <= q < Q:
            raise ValueError("a twist index outside 0..Q-1 does not exist in this genome")
        self.q[j] = q; self._write_handle(j)

    def area(self, k):
        t, i = self.pieces[k]
        return float(TW["H_area"][int(self.n[i]), int(self.q[i])]) if t == "H" else GN.META["pants_area"]

    def run(self, pc, P, V, ticks):
        """v0.4's tick, unchanged, plus word counting for the designated particles (or all, in debug)."""
        g = self.g; NPART = len(pc)
        pc = pc.copy(); p0, p1, p2 = P.T.copy(); v0, v1, v2 = V.T.copy()
        counts = np.zeros(g, np.int64); occ = np.zeros(len(self.pieces), np.int64)
        ar = np.arange(NPART); unsettled = 0
        if self.debug:
            S = ar.copy(); owner = np.full(NPART, -2)        # -2: any handle
        else:
            S = np.concatenate([1 + np.arange(g), NPART - 1 - np.arange(g)]); owner = np.concatenate([np.arange(g), np.arange(g)])
        role = np.concatenate([np.zeros(g, int), np.ones(g, int)]) if not self.debug else None
        wcnt = np.zeros((len(S), len(KW)), np.int64) if not self.debug else np.zeros((g, len(KW)), np.int64)

        def signs(pc, q0, q1, q2):
            N = self.ln[pc]
            return (-N[:, :, 0] * q0[:, None] + N[:, :, 1] * q1[:, None] + N[:, :, 2] * q2[:, None]) >= 0

        def wsigns(pcs, q0, q1, q2):
            hj = np.where(pcs < g, pcs, 0)
            N = self.wln[hj]                                   # [m, 7, LW, 3]
            return (-N[..., 0] * q0[:, None, None] + N[..., 1] * q1[:, None, None] + N[..., 2] * q2[:, None, None]) >= 0

        sig_old = signs(pc, p0, p1, p2)
        wsig_old = wsigns(pc[S], p0[S], p1[S], p2[S])
        for _ in range(ticks):
            q0 = C_DT * p0 + S_DT * v0; q1 = C_DT * p1 + S_DT * v1; q2 = C_DT * p2 + S_DT * v2
            w0 = S_DT * p0 + C_DT * v0; w1 = S_DT * p1 + C_DT * v1; w2 = S_DT * p2 + C_DT * v2
            r = np.sqrt(-mk(q0, q1, q2, q0, q1, q2)); q0 = q0 / r; q1 = q1 / r; q2 = q2 / r
            c = mk(w0, w1, w2, q0, q1, q2); w0 = w0 + c * q0; w1 = w1 + c * q1; w2 = w2 + c * q2
            r = np.sqrt(mk(w0, w1, w2, w0, w1, w2)); w0 = w0 / r; w1 = w1 / r; w2 = w2 / r
            sig = signs(pc, q0, q1, q2)
            ch = (sig != sig_old) & (self.lc[pc] >= 0)
            if ch.any():
                np.add.at(counts, self.lc[pc][ch], 1)
            # word curves: same rule, in the piece the particle is in before any face transition
            pS = pc[S]; ws = wsigns(pS, q0[S], q1[S], q2[S])
            inh = (pS < g) if self.debug else (pS == owner)
            wch = (ws != wsig_old).any(-1) & inh[:, None]          # [m, 7] a crossing of word r this tick
            if wch.any():
                if self.debug:
                    ii, rr = np.nonzero(wch); np.add.at(wcnt, (pS[ii], rr), (ws != wsig_old)[ii, rr].sum(-1))
                else:
                    wcnt += (ws != wsig_old).sum(-1) * inh[:, None]
            for _it in range(12):
                N = self.fn[pc]
                val = -N[:, :, 0] * q0[:, None] + N[:, :, 1] * q1[:, None] + N[:, :, 2] * q2[:, None]
                j = np.argmin(val, 1); bad = val[ar, j] < 0
                if not bad.any():
                    break
                Gm = self.fG[pc[bad], j[bad]]
                a0, a1, a2 = q0[bad], q1[bad], q2[bad]
                q0[bad] = Gm[:, 0, 0] * a0 + Gm[:, 0, 1] * a1 + Gm[:, 0, 2] * a2
                q1[bad] = Gm[:, 1, 0] * a0 + Gm[:, 1, 1] * a1 + Gm[:, 1, 2] * a2
                q2[bad] = Gm[:, 2, 0] * a0 + Gm[:, 2, 1] * a1 + Gm[:, 2, 2] * a2
                a0, a1, a2 = w0[bad], w1[bad], w2[bad]
                w0[bad] = Gm[:, 0, 0] * a0 + Gm[:, 0, 1] * a1 + Gm[:, 0, 2] * a2
                w1[bad] = Gm[:, 1, 0] * a0 + Gm[:, 1, 1] * a1 + Gm[:, 1, 2] * a2
                w2[bad] = Gm[:, 2, 0] * a0 + Gm[:, 2, 1] * a1 + Gm[:, 2, 2] * a2
                pc[bad] = self.ft[pc[bad], j[bad]]
            else:
                unsettled += 1
            sig_old = signs(pc, q0, q1, q2)
            wsig_old = wsigns(pc[S], q0[S], q1[S], q2[S])
            p0, p1, p2, v0, v1, v2 = q0, q1, q2, w0, w1, w2
            np.add.at(occ, pc, 1)
        if self.debug:
            self.last_words = {"words_all": wcnt}
        else:
            self.last_words = {"act_words": wcnt[role == 0], "win_words": wcnt[role == 1]}
        return (pc, np.stack([p0, p1, p2], 1), np.stack([v0, v1, v2], 1)), counts, occ[:self.g], unsettled
