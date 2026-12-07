"""Teich v0.8 the Seal, version 2 (E4; LAB BUILD, spec v1 §2.9 + amendments 2026-11-11).

v0.7's seal (teich-seal-1) commits the PUBLIC journal (head). v0.8 adds the SEALED archive — the records that must not be
public yet: word-act reasons (they hold the body's crossing counts and label offsets), glimpses, member slots, snapshot
hashes, the self's posteriors and its forecasts of tomorrow's named words (a forecast in the clear would leak its belief
about the pointer). The seal now carries a second hash chain over the sealed archive:
  G_0 = sha256("teich-sealed-1" ‖ sha256(start blob)),  G_i = sha256(G_{i-1} ‖ canonical(sealed record i))
  S_d = {"v": "teich-seal-2", seat, t0, day, seq, n, head, "sealed_seq", "sealed_head"}  signed (Ed25519)
Signed before day d's beacon exists, it fixes every sealed record through sealed_seq: no belief or forecast can be
backdated. A witness (holding the sealed archive) checks sealed_head at once; everyone can, once the archive is revealed
(founder decision F-6: after one year). The public fields and their meaning are exactly v0.7's.
"""
from __future__ import annotations

import hashlib

import seal_v07 as S1

V2 = "teich-seal-2"
canonical = S1.canonical


def sealed_head(start_blob: str, sealed: list, through_seq: int) -> str:
    h = hashlib.sha256(b"teich-sealed-1" + hashlib.sha256(start_blob.encode()).digest()).digest()
    for r in sorted((r for r in sealed if r["seq"] <= through_seq), key=lambda r: r["seq"]):
        h = hashlib.sha256(h + canonical(r)).digest()
    return h.hex()


def head(start_blob: str, records: list, through_seq: int, loader=None) -> str:
    """seal_v07.head with the creature version's own loader (v0.7's refuses a v8 blob)."""
    if loader is None:
        import creature_v08 as C8
        loader = C8.load_state
    start = loader(start_blob).seq
    h = hashlib.sha256(b"teich-journal-1" + hashlib.sha256(start_blob.encode()).digest()).digest()
    for r in sorted((r for r in records if start < r["seq"] <= through_seq), key=lambda r: r["seq"]):
        h = hashlib.sha256(h + canonical(r)).digest()
    return h.hex()


def seal(c, start_blob: str, seat: str, key, day: int, sealed: list, loader=None) -> dict:
    s1 = {"v": S1.V, "seat": seat, "t0": c.t0, "day": int(day), "seq": int(c.seq), "n": int(c.n),
          "head": head(start_blob, c.outbox, c.seq, loader)}
    sseq = max((r["seq"] for r in sealed), default=0)
    s = dict(s1, v=V2, sealed_seq=int(sseq), sealed_head=sealed_head(start_blob, sealed, sseq))
    return {"seal": s, "sig": key.sign(canonical(s)).hex(), "pub": S1.pub_hex(key)}


def sig_ok(signed: dict, pub: str | None = None) -> bool:
    return S1.sig_ok(signed, pub)


def sealed_ok(signed: dict, start_blob: str, sealed_archive: list) -> bool:
    """Witness (or, after the reveal, anyone): the revealed sealed archive through sealed_seq hashes to sealed_head."""
    s = signed["seal"]
    return sealed_head(start_blob, sealed_archive, s["sealed_seq"]) == s["sealed_head"]
