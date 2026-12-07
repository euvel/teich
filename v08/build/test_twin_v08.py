"""E8b twin tooling tests (Kaggle). Exits 1 on any failed check.
    python3 test_twin_v08.py chain SEED DAYS VARIANT BEACONS OUT.json PIECE_SECONDS   (a life in pieces, each piece
            resumed from a JSON round-tripped checkpoint, as separate Kaggle sessions would)
    python3 test_twin_v08.py check FULL.json SPLIT.json NOSLOT.json OUT.json
 T1 pieces = whole: the split life's final blob sha256 equals the uninterrupted life's (and it took >= 2 pieces)
 T2 noslot: every twist is 0 at the end, no slot record in the sealed archive, dials of main and noslot identical
    every day (mentions alone set dials; twists never move a dial)
 T3 main life: L-SELF clean (incl. re-living provenance), re-livings > 0, witness replay complete, public replay
    stops at the first sealed input, Seal v2 verifies, no public leak
"""
import hashlib
import json
import sys
import time

import creature_v08 as C8
import genome_v04 as GN
import law_self_v08 as LS
import replay_v08 as RP
import seal_v07 as S1
import seal_v08 as S8
import twin_v08 as T8

if sys.argv[1] == "chain":
    seed, days, variant, bpath, out, piece = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6], float(sys.argv[7])
    beacons = json.load(open(bpath)); ck = None; pieces = 0; t0 = time.time()
    while True:
        r = T8.run(seed, days, variant, beacons, resume=ck, deadline=piece); pieces += 1
        print(json.dumps({"piece": pieces, "done": r["done"], "next": r.get("next"), "t": round(time.time() - t0)}), flush=True)
        if r["done"]:
            break
        ck = json.loads(json.dumps(r))                       # exactly what a checkpoint file carries
    r["pieces"] = pieces; json.dump(r, open(out, "w")); raise SystemExit

full, split, nos = (json.load(open(p)) for p in sys.argv[2:5]); out = sys.argv[5]
fails = []; res = {}
res["T1"] = {"full": full["blob_sha256"], "split": split["blob_sha256"], "pieces": split["pieces"],
             "seconds_full": full["seconds"]}
if full["blob_sha256"] != split["blob_sha256"] or split["pieces"] < 2:
    fails.append(f"T1 {res['T1']}")
cn = C8.load_state(nos["blob"]); cm = C8.load_state(full["blob"])
res["T2"] = {"twists": int(sum(1 for q in cn.body.q if q)), "slot_records": sum(1 for r in cn.sealed if r["kind"] == "slot"),
             "dials_same": nos["dials"] == full["dials"], "main_twisted": int(sum(1 for q in cm.body.q if q))}
if res["T2"]["twists"] or res["T2"]["slot_records"] or not res["T2"]["dials_same"]:
    fails.append(f"T2 {res['T2']}")
frozen = {"prior": lambda m: [0] * m, "law_act": C8.LAWS["law_act"], "law_glimpse": C8.LAWS["law_glimpse"],
          "members": {j: len(C8.ORDER[j]) for j in range(GN.G)}, "slot_of": C8.MV.slot_of_word_curve, "policy": C8.CURIOSITY}
v = LS.check_log(cm.outbox, cm.sealed, frozen)
w = RP.replay(full["start"], cm.outbox, cm.sealed); p = RP.replay(full["start"], cm.outbox, None)
key = S1.new_key(); sg = S8.seal(cm, full["start"], "lab", key, full["days"], cm.sealed)
leaks = [r["seq"] for r in cm.outbox if any(t in json.dumps(r) for t in ('"slot"', '"twist"', '"tau"', '"near_counts"', '"near_slots"'))]
res["T3"] = {"lself": v, "witness": w, "public": p, "seal": [S8.sig_ok(sg), S8.sealed_ok(sg, full["start"], cm.sealed)],
             "leaks": leaks[:5], "word_acts": sum(1 for r in cm.outbox if r.get("act_type") == "word")}
if (any(x for k, x in v.items() if k not in ("self_reasons", "relivings")) or not v["relivings"] or not w.get("complete")
        or p.get("complete") is not False or not all(res["T3"]["seal"]) or leaks):
    fails.append("T3 " + json.dumps(res["T3"], default=str)[:600])
res["fails"] = fails; res["ALL_OK"] = not fails
json.dump(res, open(out, "w"), indent=1, default=str); print(json.dumps(res, indent=1, default=str)[:4000])
sys.exit(0 if not fails else 1)
