"""PREREG_V08 §4.2: full-length judge mutation tests on the UNSCORED rehearsal lives (seed 14240). Written and frozen
before the rehearsal is pulled. Exits 1 unless every case is as declared.
    python3 test_judge_full_v08.py MAIN.json NOSLOT.json MINUS.json BOUND.json OUT.json
Twelve relabelled copies of the rehearsal main life stand in for the 12 seeds where a gate needs units (the copies are
identical, so a must-fail case can only fail because of its mutation if the unmutated copies compute; the must-pass
cases here are the ones that do not depend on the creature passing: the self re-simulation reproduces its 150-day log,
every gate computes without error, Seal + no leak hold on the real lives)."""
import copy
import json
import random
import sys

import judge_v08 as J

main_p, nos_p, minus_p, bound_p, out = sys.argv[1:6]
M = J.summarise(json.load(open(main_p))); N = J.summarise(json.load(open(nos_p))); X = J.summarise(json.load(open(minus_p)))
bound = json.load(open(bound_p)); Jc = int(X["variant"].split(":")[1])
cases = []


def expect(name, fn, want):
    try:
        got = fn(); err = None
    except Exception as e:                                     # noqa: BLE001
        got, err = None, repr(e)[:200]
    ok = (got == want) if want is not None else err is None
    cases.append({"case": name, "expected": want, "got": got, "error": err, "as_expected": ok})


def copies(s, n=12):
    out = []
    for i in range(n):
        c = dict(s); c["seed"] = s["seed"] * 100 + i; out.append(c)
    return out


mains = copies(M)
# every gate computes on the real full-length lives (no value asserted: this is plumbing, not a verdict)
for g, fn in (("U2", lambda: J.gate_U2([(M, N)])), ("U3", lambda: J.gate_U3([M])), ("U4", lambda: J.gate_U4([(M, X, Jc)])),
              ("S1", lambda: J.gate_S1([M])), ("S2", lambda: J.gate_S2([M], bound)), ("S3", lambda: J.gate_S3([M])),
              ("S4", lambda: J.gate_S4([M])), ("C1", lambda: J.gate_C1([M])), ("B", lambda: J.report_B([M])),
              ("P", lambda: J.report_P([M]))):
    expect(f"{g} computes on 150-day lives", lambda fn=fn: (fn(), None)[1], None)
# must-pass on real data
expect("C1 the re-simulated self reproduces the 150-day logged beliefs exactly",
       lambda: [(n, c, p) for n, c, p in J.resim_self(M, "lp")] == [(p["night"], p["cluster"], p["act"]) for p in M["posts"]], True)
expect("K Seal v2 + no public leak on the rehearsal triple",
       lambda: J.report_K([M, N, X], None, {"r": {"ok": True, "complete": True}})["pass"], True)
expect("U4 (a) the minus twin differs from main by exactly one slot of J",
       lambda: J.gate_U4([(M, X, Jc)])["pairs"][0]["a_state"], True)
# must-fail mutations of the real lives
def shuffled(s, seed):
    t = copy.deepcopy({k: v for k, v in s.items() if k not in ("_c",)}); r = random.Random(seed)
    for w in t["words"]:
        w["act"] = r.randrange(len(J.C8.ORDER[w["cluster"]]))
    return t
expect("U3 FAIL: word acts replaced by uniform draws", lambda: J.gate_U3([shuffled(M, i) for i in range(12)])["pass"], False)
def leaked(s):
    t = copy.deepcopy({k: v for k, v in s.items() if k not in ("_c",)})
    for j, f in t["fav"].items():
        for w in t["words"]:
            if w["cluster"] == j:
                w["act"] = f["target"]
    return t
expect("S3 FAIL: the public words carry the target (outsider as informed as the self)",
       lambda: J.gate_S3([leaked(M)])["pass"], False)
def shifted(s):
    t = copy.deepcopy({k: v for k, v in s.items() if k not in ("_c",)})
    j = next(iter(t["first_slot_night"]))
    t["readings"] = {n: [x + (0.05 if (h == j and n > t["first_slot_night"][j]) else 0.0) for h, x in enumerate(r)]
                     for n, r in t["readings"].items()}
    return t
nos_same = dict(copy.deepcopy({k: v for k, v in M.items() if k != "_c"}), variant="noslot")
expect("U2 FAIL: a twisted handle's reading shifted by 0.05 in every seed",
       lambda: J.gate_U2([(shifted(dict(nos_same, seed=i)), dict(nos_same, seed=i)) for i in range(12)])["pass"], False)
expect("U4 FAIL: the minus twin replaced by the main life", lambda: J.gate_U4([(M, M, Jc)])["pass"], False)
def tampered(s):
    t = dict(s); t["posts"] = copy.deepcopy(s["posts"]); t["posts"][len(t["posts"]) // 2]["act"][0] -= 1
    return t
expect("C1 FAIL: one logged belief tampered", lambda: J.gate_C1([tampered(M)])["self_resim_reproduces_log"], False)
def anti(s):
    t = copy.deepcopy({k: v for k, v in s.items() if k != "_c"})
    named = {(w["night"], w["cluster"]): w["act"] for w in t["words"]}
    for f in t["forecasts"]:
        a = named.get((f["for_night"], f["cluster"]))
        if a is not None:
            m = len(f["p"]); f["p"] = [0 if k == a else 1000 // (m - 1) for k in range(m)]
    return t
expect("S4 FAIL: every scored forecast puts zero on what happened", lambda: J.gate_S4([anti(M)])["pass"], False)
def with_leak():
    s = J.summarise(json.load(open(main_p))); s["_c"].outbox.append({"seq": 10 ** 9, "kind": "leak", "slot": 3})
    return J.report_K([s], None, {"r": {"ok": True, "complete": True}})["pass"]
expect("K FAIL: a slot appended to the public log", with_leak, False)
fails = [c for c in cases if not c["as_expected"]]
json.dump({"cases": cases, "fails": fails, "ALL_AS_EXPECTED": not fails}, open(out, "w"), indent=1, default=str)
print(f"full-length judge tests: {len(cases) - len(fails)}/{len(cases)} as expected")
for c in fails:
    print("  NOT AS EXPECTED:", json.dumps(c, default=str)[:300])
sys.exit(0 if not fails else 1)
