"""E8a: the v0.8 creature lives (Kaggle). Exits 1 on any failed check.
    python3 test_creature_v08.py SEED DAYS BEACONS.json OUT.json [--smoke]
A v0.8 lab creature lives twin_v07's schedule (its founder policy and real beacons) through seat_v07.apply. Each
proposal is given a SEALED member slot: with probability 0.6 the cluster's favourite word (member 2), else uniform
(deterministic per text hash). Checks:
 C8a determinism        the final blob's sha256 is printed (two kernel jobs with the same seed must match)
 C8b law L-SELF         law_self_v08.check_log(public log, sealed archive, frozen laws): every count 0 (incl. re-living
                        provenance); self reasons > 0; re-livings > 0
 C8c Seal v2            a seal of the final state verifies and its sealed_head matches the sealed archive
 C8d public log         no record names a slot / twist / offset / sealed input; every word act has a reason-commit
                        whose hash equals the sealed reason
 C8e memory             dials fall at night somewhere (forgetting); pointers form (w > 0); twists set (q > 0);
                        each word-cluster's pointer rounds to its most heard slot (deep-weighted)
 C8f state              dump -> load -> dump is identical (mid-life and at the end)
 C8h replay             witness replay (public log + sealed archive) reproduces BOTH streams bit for bit; public
                        replay (no sealed archive) stops cleanly at the first sealed input ("sealed until reveal")
 C8g migration          a v0.7 lab creature migrates: dials identical, every twist 0, handle rows identical to v0.7's
                        body, version 0.8.0, a typed identity link
--smoke: no living (C8f on a fresh birth, C8g, and one mention with a slot); runs in seconds.
"""
import hashlib
import json
import random
import sys

import numpy as np

import creature_v07 as C7
import creature_v08 as C8
import genome_v04 as GN
import law_self_v08 as LS
import seal_v07 as S1
import seal_v08 as S8
import replay_v08 as RP
import seat_v07 as S7
import seat_v08 as SE8
import twin_v07 as TW

seed, days, bpath, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
smoke = "--smoke" in sys.argv
fails = []; res = {"seed": seed, "days": days}


def slot_for(cluster, text_sha):
    m = len(C8.ORDER[cluster]); r = random.Random(f"{seed}-{text_sha}-{cluster}")
    return min(2, m - 1) if r.random() < 0.6 else r.randrange(m)


def roundtrip(c, label):
    b1 = C8.dump_state(c); b2 = C8.dump_state(C8.load_state(b1))
    if b1 != b2:
        fails.append(f"C8f: dump/load/dump differs ({label})")
    return b1


# C8g migration (no living needed)
c7 = C7.birth(seed=seed, t0=TW.lab_t0(seed), identity="mig-test")
for j, n in ((5, 3), (60, 12), (97, 7)):
    c7.body.set_dial(j, n)
b7 = C7.dump_state(c7)
c7.growth["version"] = "0.7.0"
b7 = C7.dump_state(c7)
b8 = C8.migrate(b7, {"spec_sha256": "test", "anchor": "test", "verdict_sha256": "test"})
c8 = C8.load_state(b8); c7b = C7.load_state(b7)
same_rows = all(np.array_equal(getattr(c8.body, a)[:GN.G, : getattr(c7b.body, a).shape[1]] if a in ("ln", "lc") else getattr(c8.body, a),
                               getattr(c7b.body, a)) for a in ("fn", "fG", "ft"))
mig = {"dials_same": [int(x) for x in c8.body.n] == [int(x) for x in c7b.body.n], "twists_zero": not any(c8.body.q),
       "rows_same": bool(same_rows), "version": c8.growth["version"],
       "typed_link": c8.growth["amendments"][-1]["version"] == "0.8.0"}
res["C8g"] = mig
if not (mig["dials_same"] and mig["twists_zero"] and mig["rows_same"] and mig["version"] == "0.8.0" and mig["typed_link"]):
    fails.append(f"C8g: migration {mig}")
roundtrip(c8, "after migration")

c = C8.birth(seed=seed, t0=TW.lab_t0(seed), identity="e8-test")
start = C8.dump_state(c)
roundtrip(c, "birth")
if smoke:
    c.present([{"cluster": 60, "sign": 1, "text_sha256": "a" * 64, "cn": 2, "cf": 5, "slot": 2}], "conv-1", "twin-organ")
    c.decide("conv-1", [], "founder")
    pub_ok = all("slot" not in json.dumps(r) for r in c.outbox)
    res["smoke"] = {"sealed": c.sealed, "public_has_no_slot": pub_ok, "u60": c.mem_u[60], "dial60": int(c.body.n[60])}
    if not pub_ok or not c.sealed:
        fails.append("smoke: slot leaked or not sealed")
    roundtrip(c, "after a mention")
else:
    beacons = json.load(open(bpath)); orig = S7.apply; dials_seen = []

    def apply_with_slots(cc, op, owed, inputs, sky):
        if op == "present":
            inputs = dict(inputs, proposals=[dict(p, slot=slot_for(int(p["cluster"]), p["text_sha256"])) for p in inputs["proposals"]])
        before = cc.n // GN.DAY
        r = SE8.apply(cc, op, owed, inputs, sky)               # v0.8 seat: slots go sealed
        if cc.n // GN.DAY != before:
            dials_seen.append([int(x) for x in cc.body.n])
        return r

    S7.apply = apply_with_slots
    TW.life(c, seed, days, v7=True, beacons=beacons)
    S7.apply = orig
    final = roundtrip(c, "end of life")
    res["C8a_blob_sha256"] = hashlib.sha256(final.encode()).hexdigest()
    frozen = {"prior": lambda m: [0] * m, "law_act": C8.LAWS["law_act"], "law_glimpse": C8.LAWS["law_glimpse"],
              "members": {j: len(C8.ORDER[j]) for j in range(GN.G)}, "slot_of": C8.MV.slot_of_word_curve, "policy": C8.CURIOSITY}
    v = LS.check_log(c.outbox, c.sealed, frozen); res["C8b"] = v
    if any(x for k, x in v.items() if k not in ("self_reasons", "relivings")) or not v["self_reasons"] or not v["relivings"]:
        fails.append(f"C8b: L-SELF {v}")
    key = S1.new_key(); signed = S8.seal(c, start, "lab", key, days, c.sealed)
    res["C8c"] = {"sig": S8.sig_ok(signed), "sealed_ok": S8.sealed_ok(signed, start, c.sealed)}
    if not all(res["C8c"].values()):
        fails.append(f"C8c: {res['C8c']}")
    sealed_reasons = {r["act_id"]: r for r in c.sealed if r.get("kind") == "reason" and r.get("rule") == "word@1"}
    commits = {r["act_id"]: r["sha256"] for r in c.outbox if r.get("kind") == "reason-commit"}
    words = [r for r in c.outbox if r.get("kind") == "act" and r.get("act_type") == "word"]
    bad_commit = [w["act_id"] for w in words if commits.get(w["act_id"]) != hashlib.sha256(C8.canon(sealed_reasons[w["act_id"]]).encode()).hexdigest()]
    leaks = [r["seq"] for r in c.outbox if any(t in json.dumps(r) for t in ('"slot"', '"twist"', '"tau"', '"near_counts"', '"near_slots"'))]
    res["C8d"] = {"word_acts": len(words), "bad_commits": bad_commit, "public_leaks": leaks[:10]}
    if bad_commit or leaks or not words:
        fails.append(f"C8d: {res['C8d']}")
    fell = any(any(b < a for a, b in zip(dials_seen[i], dials_seen[i + 1])) for i in range(len(dials_seen) - 1))
    heard = {}
    for r in c.sealed:
        if r.get("kind") == "slot":
            heard.setdefault(r["cluster"], []).append(r["slot"])
    ptr_ok = []
    for j in range(GN.G):
        if c.mem_w[j] > 0:
            m = len(C8.ORDER[j]); top = max(set(heard[j]), key=heard[j].count)
            ptr_ok.append(round(c.mem_tau[j] / C8.MV.UNIT) + m // 2 == top or heard[j].count(top) < 2)
    res["C8e"] = {"dials_fell_at_night": fell, "clusters_with_pointer": sum(1 for w in c.mem_w if w > 0),
                  "twisted_handles": int(sum(1 for q in c.body.q if q)), "pointer_on_most_heard": f"{sum(ptr_ok)}/{len(ptr_ok)}",
                  "word_clusters_last_night": sorted({w["cluster"] for w in words if w["night"] == days - 1})}
    if not (fell and res["C8e"]["clusters_with_pointer"] and res["C8e"]["twisted_handles"]) or (ptr_ok and sum(ptr_ok) < 0.8 * len(ptr_ok)):
        fails.append(f"C8e: {res['C8e']}")
    w_rep = RP.replay(start, c.outbox, c.sealed); p_rep = RP.replay(start, c.outbox, None)
    res["C8h"] = {"witness": w_rep, "public": p_rep}
    if not (w_rep.get("ok") and w_rep.get("complete") and p_rep.get("ok") and p_rep.get("complete") is False):
        fails.append(f"C8h: replay {res['C8h']}")
    res["example_words"] = [{"night": w["night"], "cluster": w["cluster"], "word": w["word"]} for w in words[-6:]]
res["fails"] = fails; res["ALL_OK"] = not fails
json.dump(res, open(out, "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k not in ("smoke",)}, indent=1, default=str)[:3000])
sys.exit(0 if not fails else 1)
