"""PREREG_V08 S2 bound (computed and anchored BEFORE any campaign data). The ideal observer: it knows the frozen laws
exactly and the evidence really is drawn from them. Each update = one named word (law_act around the target) and one
glimpse (law_glimpse around the target), offsets clipped to the law's range and restricted to valid members. For each
member count m (3..16) and every target position, the number of updates until its MAP equals the target for 3
consecutive updates (judge_v08.insight). Mean (and median) over ~400 seeded trials per m, all targets equally.
The judge compares the self's INFORMATIVE updates (a glimpse was seen) to insight with this mean.
    python3 s2_bound_v08.py OUT.json"""
import json
import math
import random
import sys

import acts_v08 as A8
import creature_v08 as C8
import judge_v08 as J

LA, LG = C8.LAWS["law_act"], C8.LAWS["law_glimpse"]
R = (len(LA) - 1) // 2


def draw(law, target, m, rng):
    w = [math.exp(law[max(-R, min(R, k - target)) + R] / 1000.0) for k in range(m)]
    t = rng.random() * sum(w); a = 0.0
    for k, x in enumerate(w):
        a += x
        if t < a:
            return k
    return m - 1


def trial(m, target, rng, cap=400):
    post = [0] * m; seq = []
    for _ in range(cap):
        post = A8.posterior_1({"prior": post, "named": draw(LA, target, m, rng), "glimpse": draw(LG, target, m, rng),
                               "law_act": LA, "law_glimpse": LG, "members": m})
        seq.append(post)
        i = J.insight(seq, target)
        if i is not None:
            return i + 1
    return cap


out = {"median_updates": {}, "mean_updates": {}, "trials": 400, "run": J.BARS["INSIGHT_RUN"], "laws_sha": C8.LAWS.get("sha256")}
for m in range(3, 17):
    rng = random.Random(f"s2-bound-{m}"); xs = []
    for t in range(m):
        xs += [trial(m, t, rng) for _ in range(400 // m + 1)]
    out["median_updates"][str(m)] = J._median(xs); out["mean_updates"][str(m)] = round(sum(xs) / len(xs), 4)
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out["mean_updates"]))
