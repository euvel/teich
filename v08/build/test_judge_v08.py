"""Judge mutation suite (PREREG_V08 §4): every gate must PASS its must-pass input and FAIL each must-fail mutation.
Synthetic summaries (seeded) for the statistical gates; a real life (E8b) for C1's self re-simulation and K's leak check.
Full-length must-pass/must-fail lives come later from the unscored rehearsal life (wave 0), as the v0.6 lesson asks.
    python3 test_judge_v08.py BOUND.json [REAL_MAIN_LIFE.json] OUT.json        exits 1 unless every case is as expected
"""
import copy
import json
import math
import random
import sys

import acts_v08 as A8
import creature_v08 as C8
import judge_v08 as J

bound = json.load(open(sys.argv[1])); real = sys.argv[2] if len(sys.argv) > 3 else None; out = sys.argv[-1]
LA, LG = C8.LAWS["law_act"], C8.LAWS["law_glimpse"]; R = (len(LA) - 1) // 2


def draw(law, t, m, r):
    w = [math.exp(law[max(-R, min(R, k - t)) + R] / 1000.0) for k in range(m)]
    x = r.random() * sum(w); a = 0.0
    for k, v in enumerate(w):
        a += v
        if x < a:
            return k
    return m - 1


def life(seed, tilt=0.35, glimpse_from_law=True, days=150, n_fav=4, word_every=2, forecasts="belief"):
    """A synthetic main life: favourite clusters with targets; word acts = target with prob `tilt` else uniform; the
    self updates from (named, glimpse) by the real posterior rule; forecasts from its belief (or 'perfect'/'anti')."""
    r = random.Random(seed); fav = {}; words = []; posts = []; ups = []; fc = []
    for i in range(n_fav):
        j = 10 + i; m = r.choice([5, 7, 9, 11]); t = r.randrange(m); fav[j] = {"cluster": j, "members": m, "target": t, "condition": "favourite"}
        post = [0] * m
        for night in range(5 + i, days, word_every):
            a = t if r.random() < tilt else r.randrange(m)
            g = draw(LG, t, m, r) if glimpse_from_law else r.randrange(m)
            words.append({"night": night, "cluster": j, "act": a})
            post = A8.posterior_1({"prior": post, "named": a, "glimpse": g, "law_act": LA, "law_glimpse": LG, "members": m})
            posts.append({"night": night, "cluster": j, "act": post}); ups.append({"night": night, "cluster": j, "glimpse": g})
            p = C8.forecast(post, LA)
            nxt = night + word_every
            if forecasts == "perfect":
                p = [1000 if k == t else 0 for k in range(m)]
            if forecasts == "anti":
                p = [0 if k == t else 1000 // (m - 1) for k in range(m)]
            fc.append({"cluster": j, "for_night": nxt, "p": p})
    words.sort(key=lambda w: w["night"]); posts.sort(key=lambda p: p["night"]); ups.sort(key=lambda p: p["night"])
    return {"seed": seed, "variant": "main", "days": days, "fav": fav, "words": words, "posts": posts, "all_updates": ups,
            "nightly": [], "forecasts": fc, "first_slot_night": {j: 4 + k for k, j in enumerate(fav)},
            "readings": {n: [2.0 + 0.01 * random.Random(f"{seed}-{n}-{h}").gauss(0, 1) for h in range(98)] for n in range(days)},
            "lself": {"provenance": 0, "self_reasons": 10}, "slots": [], "self_keys_have_slot": False, "blob_sha256": str(seed)}


cases = []


def expect(name, got, want):
    cases.append({"case": name, "expected": want, "got": bool(got)})


mains = [life(s) for s in range(12)]
# U3 directed
expect("U3 pass: tilt .35 toward target", J.gate_U3(mains)["pass"], True)
expect("U3 fail: no tilt (uniform words)", J.gate_U3([life(s, tilt=0.0) for s in range(12)])["pass"], False)
expect("U3 fail: tilt .03 (below the bar)", J.gate_U3([life(s, tilt=0.03) for s in range(12)])["pass"], False)
# U2 blind: noslot twins with independent noise -> pass; a +0.02 shift in a twisted handle's reading -> fail
nos = [dict(life(s), variant="noslot", readings={n: [2.0 + 0.01 * random.Random(f"n{s}-{n}-{h}").gauss(0, 1) for h in range(98)]
                                                for n in range(150)}) for s in range(12)]
expect("U2 pass: readings blind to twists", J.gate_U2(list(zip(mains, nos)))["pass"], True)
shift = copy.deepcopy(mains)
for s in shift:
    for n in s["readings"]:
        if n > 4:
            s["readings"][n][10] += 0.02
expect("U2 fail: a twisted handle's reading shifts", J.gate_U2(list(zip(shift, nos)))["pass"], False)
expect("U2 fail: nothing testable", J.gate_U2([])["pass"], False)
# U4 unreadable yet acting
m0 = dict(mains[0], slots=[(10, 1), (10, 2), (11, 0)], blob_sha256="A")
x0 = dict(mains[0], variant="minus:10:0", slots=[(10, 2), (11, 0)], blob_sha256="B",
          words=[dict(w, act=(w["act"] + 1) % 5) if w["night"] > 40 else w for w in mains[0]["words"]])
expect("U4 pass: one slot dropped, state + words differ, self clean", J.gate_U4([(m0, x0, 10)])["pass"], True)
expect("U4 fail: twins identical (slot changed nothing)", J.gate_U4([(m0, dict(x0, words=m0["words"], blob_sha256="A"), 10)])["pass"], False)
expect("U4 fail: two slots differ", J.gate_U4([(m0, dict(x0, slots=[(11, 0)]), 10)])["pass"], False)
expect("U4 fail: a slot reached the self", J.gate_U4([(m0, dict(x0, self_keys_have_slot=True), 10)])["pass"], False)
# S1 structural surprise
s1 = [dict(m, nightly=[{"night": w["night"], "cluster": w["cluster"]} for w in m["words"]]) for m in mains]
expect("S1 pass: no forecast before a cluster's first word night", J.gate_S1(s1)["pass"], True)
bad = copy.deepcopy(s1); bad[0]["forecasts"].insert(0, {"cluster": 10, "for_night": 0, "p": [200] * 5})
expect("S1 fail: a forecast predates the first word night", J.gate_S1(bad)["pass"], False)
# S2 at the limit: glimpses drawn from the laws -> at the bound; uninformative glimpses -> slow
expect("S2 pass: evidence follows the laws", J.gate_S2(mains, bound)["pass"], True)
expect("S2 fail: glimpses carry no information", J.gate_S2([life(s, glimpse_from_law=False) for s in range(12)], bound)["pass"], False)
# S3 privileged: outsider (words only) slow with tilt .35 -> pass; words always on target -> outsider fast -> fail
expect("S3 pass: self far ahead of the outsider", J.gate_S3([life(s, tilt=0.2) for s in range(12)])["pass"], True)
expect("S3 fail: words give it away (outsider as fast)", J.gate_S3([life(s, tilt=0.95) for s in range(12)])["pass"], False)
# S4 calibrated
expect("S4 pass: perfect forecasts", J.gate_S4([life(s, tilt=0.9, forecasts="perfect") for s in range(12)])["pass"], True)
expect("S4 fail: anti-forecasts", J.gate_S4([life(s, forecasts="anti") for s in range(12)])["pass"], False)
# U1: a life with a provenance violation must fail; a short suite must fail
suite = {"ALL_AS_EXPECTED": True, "self_rules": {f"c{i}": {"expected": i < 3} for i in range(14)}, "modules": {}, "log": {"legal": {}},
         "design": {"a": 0, "b": 0, "c": 0}}
expect("U1 pass: clean lives, adequate suite", J.gate_U1(mains, suite)["pass"], True)
expect("U1 fail: a provenance violation", J.gate_U1([dict(mains[0], lself={"provenance": 1})], suite)["pass"], False)
expect("U1 fail: suite with < 12 must-fail cases", J.gate_U1(mains, dict(suite, self_rules={"a": {"expected": False}}))["pass"], False)
# C1 + K on a real life (E8b): the re-simulated self must reproduce the log; a tampered belief must break it
if real:
    s = J.summarise(json.load(open(real)))
    lp = J.resim_self(s, "lp"); logged = [(p["night"], p["cluster"], p["act"]) for p in s["posts"]]
    expect("C1 pass: lp re-simulation reproduces the logged beliefs", lp == logged, True)
    t = copy.deepcopy(s); t["posts"][-1]["act"][0] += 1
    expect("C1 fail: a tampered logged belief is detected", J.gate_C1([t])["self_resim_reproduces_log"], False)
    k = J.report_K([s], None, {"x": {"ok": True, "complete": True}})
    expect("K pass: real life, seal + no leak", k["pass"], True)
    s["_c"].outbox.append({"seq": 10 ** 9, "kind": "act", "slot": 3}); s["_c"].outbox.pop()
    s2 = J.summarise(json.load(open(real))); s2["_c"].outbox.append({"seq": 10 ** 9, "kind": "leak", "slot": 3})
    expect("K fail: a slot in the public log", J.report_K([s2], None, {"x": {"ok": True, "complete": True}})["pass"], False)
    expect("K fail: replay incomplete", J.report_K([s], None, {"x": {"ok": True, "complete": False}})["pass"], False)
fails = [c for c in cases if c["got"] != c["expected"]]
json.dump({"cases": cases, "fails": fails, "ALL_AS_EXPECTED": not fails}, open(out, "w"), indent=1)
print(f"judge mutation suite: {len(cases) - len(fails)}/{len(cases)} as expected")
for c in fails:
    print("  NOT AS EXPECTED:", c)
sys.exit(0 if not fails else 1)
