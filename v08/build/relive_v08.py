"""Teich v0.8 re-living (E3; LAB BUILD, spec v1 §2.8). Generic over a creature version (load_state, seat apply).

Snapshots: after every operation that emitted a night-reading for night d, the seat keeps the state blob as the
snapshot "after night d" (sealed: it holds twists, offsets and slots; only its sha256 is committed in the seal).
Re-living night d+1: load the snapshot after night d, apply the logged operations that follow it, in order, until the
night-reading of night d+1 is emitted. The self receives ONLY that reading's cluster-level fields (law L-SELF input
"relived"): {"night", "lengths", "moved"} — that a cluster moved, never which word. A receipt (the sha256 of the re-lived
record) lets a witness confirm it equals the logged one.
"""
from __future__ import annotations

import hashlib
import json

RELIVED_FIELDS = ("night", "lengths", "moved")


def canon(rec):
    return json.dumps(rec, sort_keys=True, separators=(",", ":"))


def relive(load_state, apply_op, snapshot_blob, ops_after, night):
    """ops_after: [(op, owed, inputs, sky), ...] logged after the snapshot. -> (relived, receipt_sha256, ops_used)."""
    c = load_state(snapshot_blob)
    for i, (op, owed, inputs, sky) in enumerate(ops_after):
        before = len(c.outbox)
        apply_op(c, op, owed, inputs, sky)
        for r in c.outbox[before:]:
            if r.get("kind") == "night-reading" and r.get("night") == night:
                rec = {k: r[k] for k in ("kind", "night", "tonight", "lengths", "moved", "seq") if k in r}
                out = {k: r[k] for k in RELIVED_FIELDS}
                return out, hashlib.sha256(canon(rec).encode()).hexdigest(), i + 1
    raise RuntimeError(f"night {night} was not reached by the operations after the snapshot")
