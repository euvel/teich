"""Teich v0.8 seat operations (E8b; LAB BUILD). seat_v07.apply with one declared change: SEALED INPUTS.
A member slot (the Ears' word) must not be public: anyone who could replay the life from public data could compute the
unconscious. So the "op" record publishes the inputs WITHOUT slots plus "sealed_commit" = sha256(canonical slot list),
and the slots go to the sealed archive as an "op-inputs" record carrying the op's public seq. The creature receives
the full inputs. Everything else is seat_v07.apply exactly (check, journal-first, Sky, live owed, perform).
Consequence (disclosed): full bit-for-bit replay after the first sealed input needs the sealed archive — witnesses
now, everyone after the reveal (F-6).
"""
from __future__ import annotations

import hashlib
import json

import seat_v07 as S7


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def split(op, inputs):
    """-> (public inputs, sealed part or None)."""
    if op == "present" and any("slot" in p for p in inputs.get("proposals", [])):
        slots = [p.get("slot") for p in inputs["proposals"]]
        pub = dict(inputs, proposals=[{k: v for k, v in p.items() if k != "slot"} for p in inputs["proposals"]])
        pub["sealed_commit"] = hashlib.sha256(canon(slots).encode()).hexdigest()
        return pub, {"op": op, "slots": slots}
    return inputs, None


def join(pub, sealed):
    """The witness side: public inputs + their sealed part -> the full inputs the creature received."""
    if sealed is None:
        return pub
    if hashlib.sha256(canon(sealed["slots"]).encode()).hexdigest() != pub.get("sealed_commit"):
        raise ValueError("the sealed inputs do not match their public commitment")
    full = {k: v for k, v in pub.items() if k != "sealed_commit"}
    full["proposals"] = [dict(p, slot=s) if s is not None else dict(p) for p, s in zip(pub["proposals"], sealed["slots"])]
    return full


def apply(c, op, owed, inputs, sky=None):
    S7.check(c, op, owed, sky)
    pub, sealed = split(op, inputs)
    c._emit("op", {"op": op, "n": c.n, "owed": owed, "inputs": pub, "sky": sky})
    if sealed is not None:
        c._seal_rec("op-inputs", {"op_seq": int(c.seq), **sealed})
    c.sky_beacons = None if sky is None else sky["beacons"]
    try:
        entries = c.advance(owed)
    finally:
        c.sky_beacons = None
    if op == "wake":
        return entries
    return S7._perform(c, op, inputs)
