"""Teich v0.8 twin lives (E8b; LAB BUILD). The v0.8 creature lives gates_v04's schedule for SEED (twin_v07's founder
policy, beacons, quiet-shift, unchanged) through seat_v08.apply, with SEALED member slots from a word schedule:
  the ⟨8⟩ most-mentioned clusters of the seed's schedule are "scheduled"; by rank, even = "favourite" (slot = the
  cluster's target member with probability 0.6, else uniform), odd = "uniform" (no favourite: the pointer is a centre
  of mass; blends). The target member is drawn per cluster. Unscheduled clusters get no slot (no pointer).
Variants (twin pairs share seed, schedule and every draw):
  main               the word schedule above
  noslot             no slot at all (every twist stays 0)                         U2 pair
  minus:J:K          main, except the K-th slot to cluster J is not given           U4 pair
Long lives run in pieces: a run stops cleanly at a deadline and writes a checkpoint (state + logs + the next schedule
index); --resume continues it bit for bit (a checkpointed run equals an uninterrupted one: test_twin_v08).
    python3 twin_v08.py SEED DAYS VARIANT BEACONS.json OUT.json [--resume CKPT.json] [--deadline SECONDS] [--profile]
    python3 twin_v08.py plan SEED DAYS        the scheduled clusters, conditions and targets (ground truth)
"""
from __future__ import annotations

import collections
import hashlib
import json
import random
import sys
import time

import creature_v08 as C8
import gates_v04 as G1
import genome_v04 as GN
import seat_v08 as SE8
import self_sim as SS
import twin_v07 as TW
import sky_v07  # noqa: F401  (Sky law, via creature_v07)
import creature_v07 as C7

N_SCHED = 8
P_FAV = 0.6
CLASSES = (0, 1, 2, 3, 4)          # seed % 40 classes whose 150 days of beacons are published (beacons_v08)


def schedule(seed, days):
    G1.DAYS, G1.SMOKE, G1.T0 = days, days < 13, TW.lab_t0(seed)
    return G1.schedule(seed)


def plan(seed, days):
    """Ground truth of the word schedule (sealed in the lab; the judge reads it)."""
    Sch, _, _ = schedule(seed, days)
    cnt = collections.Counter(j for tm, kind, p in Sch if kind == "talk" for j, s, h in p[1])
    top = [j for j, _ in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:N_SCHED]]
    r = random.Random(f"plan-{seed}")
    return {"seed": seed, "days": days, "clusters": [
        {"cluster": j, "rank": i, "mentions": cnt[j], "condition": "favourite" if i % 2 == 0 else "uniform",
         "members": len(C8.ORDER[j]), "target": r.randrange(len(C8.ORDER[j]))} for i, j in enumerate(top)]}


def slot_fn(seed, pl, variant):
    by = {c["cluster"]: c for c in pl["clusters"]}
    given = collections.Counter()
    drop = None
    if variant.startswith("minus:"):
        _, J, K = variant.split(":"); drop = (int(J), int(K))

    def f(cluster, text_sha, conversation):
        c = by.get(cluster)
        if variant == "noslot" or c is None:
            return None
        k = given[cluster]; given[cluster] += 1
        if drop == (cluster, k):
            return None
        r = random.Random(f"{seed}-{conversation}-{text_sha}-{cluster}")
        m = c["members"]
        if c["condition"] == "favourite" and r.random() < P_FAV:
            return c["target"]
        return r.randrange(m)
    return f, given


def run(seed, days, variant, beacons, resume=None, deadline=None):
    t_start = time.time()
    Sch, _, END = schedule(seed, days)
    pl = plan(seed, days)
    slot, given = slot_fn(seed, pl, variant)
    if resume is None:
        start = C8.dump_state(C8.birth(seed=seed, t0=TW.lab_t0(seed), identity="twin-v08"))
        c = C8.load_state(start); i0 = 0; dials = []
    else:
        start = resume["start"]; c = C8.load_state(resume["blob"]); i0 = resume["next"]; dials = resume["dials"]
        given.update({int(k): v for k, v in resume["given"].items()})

    def ap(op, owed, inputs):
        ds = C7.touch_ticks(c.n, owed)
        sky = None if not ds else {"beacons": {str(d): beacons[str(C7.round_of(c.t0, d))] for d in ds}}
        before = c.n // GN.DAY
        r = SE8.apply(c, op, owed, inputs, sky)
        if c.n // GN.DAY != before:
            dials.append([int(x) for x in c.body.n])
        return r

    for i in range(i0, len(Sch)):
        if deadline is not None and time.time() - t_start > deadline:
            return {"done": False, "seed": seed, "days": days, "variant": variant, "next": i, "start": start,
                    "blob": C8.dump_state(c), "dials": dials, "given": dict(given), "seconds": round(time.time() - t_start, 1)}
        tm, kind, p = Sch[i]
        if kind == "commit":
            continue
        rng = random.Random(f"{seed}-{i}")
        if kind != "wake":
            tm = TW.quiet_shift(tm, c.t0)
        owed = max(0, int(tm - c.t0) - c.n)
        if kind == "wake":
            ap("wake", owed, {}); continue
        d = int((tm - G1.T0) // 86400)
        q = ap("ask", owed, {}); prop = c.growth["proposal"]
        props = [{"cluster": j, "sign": s, "text_sha256": h, "cn": 1 + SS._pick(rng, SS.CW_P), "cf": 5} for j, s, h in p[1]]
        for pr in props:
            s_ = slot(int(pr["cluster"]), pr["text_sha256"], p[0])
            if s_ is not None:
                pr["slot"] = s_
        if q and q["q"][0] == "region":
            for pr in props:
                if int(GN.REGION_OF[pr["cluster"]]) == q["q"][1]:
                    pr["asked"] = q["act_id"]
        strike = [rng.random() < 0.12 for _ in props]
        door = [TW.WORDS[d % 2]] if d < 20 else []
        items = ap("present", 0, {"proposals": props, "conversation": p[0], "organ": "twin-organ", "door": door})
        ans = None
        if q:
            landed = (60 if q["q"] == ["word", "duduk"] else 22) if q["q"][0] == "word" else None
            ans = {"act_id": q["act_id"], "answered": rng.random() < 0.7, "landed": landed}
        struck = sorted(it["pid"] for it, s in zip(items, strike) if it["shown"] and s)
        ap("decide", 0, {"conversation": p[0], "struck": struck, "speaker": "founder", "answer": ans})
        if prop:
            ap("growth", 0, {"act_id": prop["act_id"], "approved": True, "note": "twin gate"})
    ap("wake", int(END - c.t0) - c.n, {})
    final = C8.dump_state(c)
    return {"done": True, "seed": seed, "days": days, "variant": variant, "plan": pl, "start": start, "blob": final,
            "blob_sha256": hashlib.sha256(final.encode()).hexdigest(), "dials": dials, "given": dict(given),
            "seconds": round(time.time() - t_start, 1)}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "plan":
        print(json.dumps(plan(int(a[1]), int(a[2])), indent=1)); raise SystemExit
    opt = lambda k: a[a.index(k) + 1] if k in a else None                       # noqa: E731
    seed, days, variant, bpath, out = int(a[0]), int(a[1]), a[2], a[3], a[4]
    if seed % 40 not in CLASSES:
        raise SystemExit(f"seed {seed}: class {seed % 40} has unpublished beacons; use seed % 40 in {CLASSES}")
    resume = json.load(open(opt("--resume"))) if opt("--resume") else None
    dl = float(opt("--deadline")) if opt("--deadline") else None
    beacons = json.load(open(bpath))
    if "--profile" in a:
        import cProfile, pstats, io                                          # noqa: E401
        pr = cProfile.Profile(); pr.enable(); r = run(seed, days, variant, beacons, resume, dl); pr.disable()
        s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(35); r["profile"] = s.getvalue()
        print(r["profile"][:6000], flush=True)
    else:
        r = run(seed, days, variant, beacons, resume, dl)
    json.dump(r, open(out, "w"))
    print(json.dumps({k: r[k] for k in ("done", "seed", "days", "variant", "seconds") if k in r} | {"blob_sha256": r.get("blob_sha256")}), flush=True)
