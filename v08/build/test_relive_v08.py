"""E3 test on the v0.7 creature (the mechanism is version-generic). Exits 1 on any failed check.
    python3 test_relive_v08.py SEED DAYS BEACONS.json OUT.json
Lives a v0.7 twin life (twin_v07.life, its schedule and beacons), recording every operation and snapshotting after each
operation that emitted a night-reading. Then for every night d+1 with a snapshot after night d: relive() from that
snapshot must reproduce the logged night-reading BIT FOR BIT (receipt sha equal), and hand the self only the
cluster-level fields. Reports the seconds each re-living takes.
"""
import hashlib
import json
import sys
import time

import creature_v07 as C7
import relive_v08 as RL
import seat_v07 as S7
import twin_v07 as TW

seed, days, bpath, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
beacons = json.load(open(bpath))
c = C7.load_state(C7.dump_state(C7.birth(seed=seed, t0=TW.lab_t0(seed), identity="relive-test")))
ops, snaps, logged = [], {}, {}
orig = S7.apply


def recording_apply(cc, op, owed, inputs, sky):
    before = len(cc.outbox)
    r = orig(cc, op, owed, inputs, sky)
    ops.append((op, owed, inputs, sky))
    for rec in cc.outbox[before:]:
        if rec.get("kind") == "night-reading":
            n = rec["night"]
            logged[n] = rec
            snaps[n] = (C7.dump_state(cc), len(ops))          # the snapshot "after night n" + where the log resumes
    return r


S7.apply = recording_apply
t0 = time.time(); TW.life(c, seed, days, v7=True, beacons=beacons); life_s = time.time() - t0
S7.apply = orig
res = {"seed": seed, "days": days, "life_seconds": round(life_s), "nights_logged": sorted(logged), "relived": []}
fails = []
for n in sorted(snaps):
    if n + 1 not in logged:
        continue
    blob, k = snaps[n]
    t = time.time()
    got, receipt, used = RL.relive(C7.load_state, S7.apply, blob, ops[k:], n + 1)
    rec = logged[n + 1]
    want = hashlib.sha256(RL.canon({x: rec[x] for x in ("kind", "night", "tonight", "lengths", "moved", "seq") if x in rec}).encode()).hexdigest()
    ok = receipt == want and set(got) == set(RL.RELIVED_FIELDS)
    res["relived"].append({"night": n + 1, "bit_identical": receipt == want, "fields": sorted(got), "ops_used": used,
                           "seconds": round(time.time() - t, 1)})
    if not ok:
        fails.append(f"night {n + 1}: re-lived reading differs or carries extra fields")
if not res["relived"]:
    fails.append("no night could be re-lived (life too short?)")
res["fails"] = fails; res["ALL_OK"] = not fails
json.dump(res, open(out, "w"), indent=1)
print(json.dumps({k: res[k] for k in ("life_seconds", "nights_logged", "relived", "ALL_OK")}, indent=1))
sys.exit(0 if not fails else 1)
