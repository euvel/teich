"""PREREG_V08 §2 replay lives: witness-replay the first DAYS days of a finished 150-day campaign life.
Uses build/replay_v08.replay unchanged; this file only cuts the logs. The cut is the public seq just before the
(DAYS+1)-th wake op; the public log is kept up to it, and the sealed archive keeps every record made at or before it
("at" = the public seq when the record was made, creature_v08 §5). Every kept record must be reproduced exactly.
    python3 replay_prefix_v08.py LIFE.json DAYS OUT.json [--tamper]      (--tamper: must-fail self-test, edits one sealed record)
Exits 1 unless the replay is ok and complete (or, with --tamper, unless it is refused)."""
import copy
import json
import os
import sys

sys.path.insert(0, os.getcwd())          # run from build/ (or the kernel's build dir)

import creature_v08 as C8
import replay_v08 as RP

life_p, days, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; tamper = "--tamper" in sys.argv
d = json.load(open(life_p))
c = C8.load_state(d["blob"])
wakes = [r["seq"] for r in c.outbox if r["kind"] == "op" and r["op"] == "wake"]
assert len(wakes) > days, f"life has only {len(wakes)} wakes"
cut = wakes[days] - 1
public = [r for r in c.outbox if r["seq"] <= cut]
sealed = [r for r in c.sealed if r["at"] <= cut]
if tamper:
    sealed = copy.deepcopy(sealed)
    k = next(i for i, r in enumerate(sealed) if r["kind"] != "op-inputs")
    sealed[k]["_tampered"] = True
res = RP.replay(d["start"], public, sealed)
res.update({"life": d["seed"], "variant": d["variant"], "days": days, "cut_seq": cut, "public_kept": len(public),
            "sealed_kept": len(sealed), "life_blob_sha256": d["blob_sha256"], "tampered": tamper})
json.dump(res, open(out, "w"), indent=1, default=str)
print(json.dumps(res, default=str))
good = bool(res.get("ok") and res.get("complete"))
sys.exit(0 if good != tamper else 1)
