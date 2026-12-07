"""Replay Teich v0.8's life (E8b; LAB BUILD).
  witness:  replay(start, public, sealed)  — the full life, bit for bit: every public record AND every sealed record
            must be reproduced exactly (the sealed archive supplies the sealed inputs; seat_v08.join checks each against
            its public commitment).
  public:   replay(start, public, None)    — anyone, now: replays bit for bit up to the first operation with sealed
            inputs, then stops with "sealed until reveal" (F-6). Before that point it is as strict as the witness.
Beacon BLS verification is replay_v07's (verify=True) and is left to the gate scripts here (twin lives use a verified
store).
"""
from __future__ import annotations

import creature_v08 as C8
import seat_v08 as S


def replay(start_blob: str, public: list, sealed: list | None) -> dict:
    c = C8.load_state(start_blob)
    start, sstart = c.seq, c.sseq
    log = sorted((r for r in public if r["seq"] > start), key=lambda r: r["seq"])
    if [r["seq"] for r in log] != list(range(start + 1, start + 1 + len(log))):
        return {"ok": False, "why": "the public log is not contiguous after the starting state"}
    sealed_by_op = {r["op_seq"]: r for r in (sealed or []) if r.get("kind") == "op-inputs"}
    ops = [r for r in log if r["kind"] == "op"]
    for o in ops:
        if o["seq"] != c.seq + 1 or o["n"] != c.n:
            return {"ok": False, "why": f"op at seq {o['seq']} does not follow the replay (seq {c.seq}, n {c.n})"}
        inputs = o["inputs"]
        if "sealed_commit" in inputs:
            if sealed is None:
                return {"ok": True, "complete": False, "why": f"sealed until reveal from op seq {o['seq']}",
                        "replayed_through_seq": c.seq, "ops_replayed": ops.index(o)}
            try:
                inputs = S.join(inputs, {k: v for k, v in sealed_by_op[o["seq"]].items() if k in ("op", "slots")})
            except (KeyError, ValueError) as e:
                return {"ok": False, "why": f"op at seq {o['seq']}: sealed inputs missing or not matching ({e})"}
        try:
            S.apply(c, o["op"], o["owed"], inputs, o.get("sky"))
        except Exception as e:                                          # noqa: BLE001
            return {"ok": False, "why": f"op at seq {o['seq']} refused on replay: {e}"}
    mine = {r["seq"]: r for r in c.outbox if r["seq"] > start}
    for r in log:
        if mine.get(r["seq"]) != r:
            return {"ok": False, "why": f"public record {r['seq']} ({r['kind']}) differs"}
    if sealed is not None:
        smine = {r["seq"]: r for r in c.sealed if r["seq"] > sstart}
        for r in sealed:
            if r["seq"] > sstart and smine.get(r["seq"]) != r:
                return {"ok": False, "why": f"sealed record {r['seq']} ({r['kind']}) differs"}
    return {"ok": True, "complete": True, "ops": len(ops), "public_records": len(log),
            "sealed_records": len(sealed or []), "end_seq": c.seq, "n": c.n}
