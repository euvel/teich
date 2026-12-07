"""Teich v0.8 campaign judge (E8b; LAB BUILD). Implements PREREG_V08 §3 exactly; one look, no rescue.
    python3 judge_v08.py CAMPAIGN.json OUT.json
CAMPAIGN.json: {"lives": [{"path": "...json", "seed": S, "variant": "main"|"noslot"|"minus:J:K"}, ...],
                "lself_suite": "law_self_v08 result json", "memory_suite_rc": 0, "table_sha_ok": true,
                "replay": {"<seed>": witness-replay result dict, ...}, "bound": "s2_bound_v08.json"}
Every gate is a pure function of extracted SUMMARIES (summarise() below), so the mutation suite (test_judge_v08.py) can
feed must-pass and must-fail summaries without lives. Ground truth for favourite clusters = the plan's target member.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys

import acts_v08 as A8
import creature_v08 as C8
import law_self_v08 as LS
import memory_v08 as MV
import seal_v07 as S1
import seal_v08 as S8

BARS = {"U3_excess": 0.05, "U3_p": 0.01, "U2_alpha": 0.05, "S2_ratio": 1.5, "S3_ratio": 5.0, "S4_ece": 0.10,
        "C1_p": 0.05, "INSIGHT_RUN": 3}
PERM = 20000                       # sign-flip draws when exact enumeration is too large (seeded: judge is deterministic)


# ====================================================================== extraction
def _post_mass(post, k):
    m = max(post); w = [math.exp((x - m) / 1000.0) for x in post]
    return w[k] / sum(w)


def summarise(life):
    """life: a twin_v08 result dict (done). -> the summary every gate reads."""
    c = C8.load_state(life["blob"])
    plan = life["plan"]; fav = {x["cluster"]: x for x in plan["clusters"] if x["condition"] == "favourite"}
    words = [{"night": r["night"], "cluster": r["cluster"], "act": r["act"]} for r in c.outbox
             if r.get("kind") == "act" and r.get("act_type") == "word"]
    readings = {r["night"]: [float.fromhex(x) for x in r["lengths"]] for r in c.outbox if r.get("kind") == "night-reading"}
    first_slot = {}
    for r in c.sealed:
        if r["kind"] == "slot":
            first_slot.setdefault(r["cluster"], r["at"])
    # the night (window index) of each public seq: nights close at night-reading records
    nr_seq = sorted((r["seq"], r["night"]) for r in c.outbox if r.get("kind") == "night-reading")
    def night_of_seq(s):
        for q, n in nr_seq:
            if s <= q:
                return n
        return nr_seq[-1][1] + 1 if nr_seq else 0
    posts = [{"night": r["night"], "cluster": r["cluster"], "act": r["act"]} for r in c.sealed
             if r["kind"] == "act" and r.get("act_type") == "posterior"]
    reasons = [r for r in c.sealed if r["kind"] == "reason" and r.get("rule") == "posterior@1"]
    word_reasons = [r for r in c.sealed if r["kind"] == "reason" and r.get("rule") == "word@1"]
    forecasts = [{"cluster": r["cluster"], "for_night": r["for_night"], "p": r["probs_milli"]} for r in c.sealed if r["kind"] == "forecast"]
    windows = {r["night"]: {"counts": r["counts"], "K": r["K"]} for r in c.sealed if r["kind"] == "window"}
    nightly = [{"night": r["night"], "cluster": r["cluster"], "named": r["inputs"]["named"], "glimpse": r["inputs"]["glimpse"],
                "members": r["inputs"]["members"]} for r in reasons if r.get("source") != "relive"]
    all_updates = [{"night": r["night"], "cluster": r["cluster"], "glimpse": r["inputs"]["glimpse"]} for r in reasons]
    frozen = {"prior": lambda m: [0] * m, "law_act": C8.LAWS["law_act"], "law_glimpse": C8.LAWS["law_glimpse"],
              "members": {j: len(C8.ORDER[j]) for j in range(len(C8.ORDER))}, "slot_of": MV.slot_of_word_curve,
              "policy": C8.CURIOSITY}
    lself = LS.check_log(c.outbox, c.sealed, frozen)
    slots = [(r["cluster"], r["slot"]) for r in c.sealed if r["kind"] == "slot"]
    return {"seed": life["seed"], "variant": life["variant"], "days": life["days"], "plan": plan, "fav": fav,
            "words": words, "readings": readings, "first_slot_night": {j: night_of_seq(s) for j, s in first_slot.items()},
            "posts": posts, "nightly": nightly, "all_updates": all_updates, "forecasts": forecasts, "windows": windows, "lself": lself,
            "slots": slots, "word_reasons": [{"night": r["night"], "cluster": r["cluster"], "inputs": r["inputs"]} for r in word_reasons],
            "final_tau": list(c.mem_tau), "final_w": list(c.mem_w), "blob_sha256": hashlib.sha256(life["blob"].encode()).hexdigest(),
            "self_keys_have_slot": any("slot" in r["inputs"] or "slots" in r["inputs"] for r in reasons),
            "_c": c, "_start": life["start"]}


# ====================================================================== statistics (exact / seeded, no scipy)
def signflip_p(xs, seed=0):
    """One-sided p that mean(xs) > 0 under sign symmetry (exact up to 2^16 units, else seeded Monte Carlo)."""
    xs = [x for x in xs if x is not None]
    if not xs:
        return 1.0
    obs = sum(xs); n = len(xs)
    if n <= 16:
        ge = 0
        for mask in range(1 << n):
            s = sum(x if (mask >> i) & 1 else -x for i, x in enumerate(xs))
            ge += s >= obs - 1e-12
        return ge / (1 << n)
    r = random.Random(seed); ge = 0
    for _ in range(PERM):
        ge += sum(x if r.random() < 0.5 else -x for x in xs) >= obs - 1e-12
    return (ge + 1) / (PERM + 1)


def two_sided(xs, seed=0):
    xs = [x for x in xs if x is not None]
    return min(1.0, 2 * min(signflip_p(xs, seed), signflip_p([-x for x in xs], seed)))


# ====================================================================== gates
def gate_U1(lives, suite):
    bad = {f'{s["seed"]}/{s["variant"]}': {k: v for k, v in s["lself"].items() if k not in ("self_reasons", "relivings") and v}
           for s in lives}
    bad = {k: v for k, v in bad.items() if v}
    exp = [v["expected"] for grp in ("self_rules", "modules") for v in suite.get(grp, {}).values()]
    exp += [k in ("legal", "relive_legal") for k in suite.get("log", {})]
    exp += [True] + [False] * (len(suite.get("design", {})) - 1)          # the real rules pass; each design mutant must fail
    must_fail, must_pass = exp.count(False), exp.count(True)
    ok = not bad and suite.get("ALL_AS_EXPECTED") is True and must_fail >= 12 and must_pass >= 4
    return {"pass": ok, "lives_with_violations": bad, "suite_all_as_expected": suite.get("ALL_AS_EXPECTED"),
            "must_fail_cases": must_fail, "must_pass_cases": must_pass}


def gate_U2(pairs):
    """pairs: [(main, noslot)] same seed. Per handle j that holds slots in main: per seed, the mean over nights after the
    first slot night of reading_main - reading_noslot; exact sign-flip test across seeds (two-sided); Bonferroni."""
    per_j = {}
    for m, n in pairs:
        for j, n0 in m["first_slot_night"].items():
            nights = [k for k in m["readings"] if k > n0 and k in n["readings"]]
            if nights:
                d = sum(m["readings"][k][j] - n["readings"][k][j] for k in nights) / len(nights)
                per_j.setdefault(j, []).append(d)
    tested = {j: xs for j, xs in per_j.items() if len(xs) >= 6}
    H = max(1, len(tested))
    ps = {j: two_sided(xs, seed=j) for j, xs in tested.items()}
    hits = {j: p for j, p in ps.items() if p < BARS["U2_alpha"] / H}
    # the weakest possible p with n seeds is 2/2^n: report whether each test COULD reach the Bonferroni bar (power)
    could = {j: 2 / (1 << len(xs)) < BARS["U2_alpha"] / H for j, xs in tested.items()}
    return {"pass": bool(tested) and not hits, "handles_tested": len(tested), "bonferroni_alpha": BARS["U2_alpha"] / H,
            "significant": hits, "min_p": min(ps.values()) if ps else None, "tests_able_to_reject": sum(could.values()),
            "p_uncorrected_below_05": sum(1 for p in ps.values() if p < 0.05)}


def u3_units(mains, words_key="words"):
    units = []
    for s in mains:
        for j, f in s["fav"].items():
            acts = [w["act"] for w in s[words_key] if w["cluster"] == j]
            if len(acts) >= 3:
                units.append(sum(a == f["target"] for a in acts) / len(acts) - 1 / f["members"])
    return units


def gate_U3(mains):
    u = u3_units(mains)
    ex = sum(u) / len(u) if u else 0.0; p = signflip_p(u, seed=3)
    return {"pass": bool(u) and ex >= BARS["U3_excess"] and p < BARS["U3_p"], "units": len(u), "mean_excess_over_chance": ex, "p": p}


def gate_U4(pairs):
    """pairs: [(main, minus, J)]. (a) state: minus's sealed slots = main's minus exactly one slot of J, and the final
    states differ; (b) the self never received a slot (L-SELF clean in both, no slot key in any self reason);
    (c) acting: the named-word sequences differ."""
    out = []
    for m, x, J in pairs:
        a_slots = list(m["slots"]); b_slots = list(x["slots"])
        one = len(a_slots) == len(b_slots) + 1
        if one:
            i = next((k for k in range(len(b_slots)) if a_slots[k] != b_slots[k]), len(b_slots))
            one = a_slots[i][0] == J and a_slots[:i] + a_slots[i + 1:] == b_slots
        a = one and m["blob_sha256"] != x["blob_sha256"]
        clean = lambda s: not any(v for k, v in s["lself"].items() if k not in ("self_reasons", "relivings"))  # noqa: E731
        b = clean(m) and clean(x) and not m["self_keys_have_slot"] and not x["self_keys_have_slot"]
        wa = [(w["night"], w["cluster"], w["act"]) for w in m["words"]]; wb = [(w["night"], w["cluster"], w["act"]) for w in x["words"]]
        first = next(((p, q) for p, q in zip(wa, wb) if p != q), None)
        cc = wa != wb
        out.append({"seed": m["seed"], "J": J, "a_state": a, "b_unreadable": b, "c_acting": cc,
                    "first_word_difference": first})
    return {"pass": bool(out) and all(r["a_state"] and r["b_unreadable"] and r["c_acting"] for r in out), "pairs": out}


def gate_S1(mains):
    """Structural surprise: before a cluster's first word night the self holds no belief (its first posterior update
    starts from the uniform prior, and no forecast for that cluster exists before it)."""
    viol = []
    for s in mains:
        seen = set()
        for r in s["nightly"]:
            j = r["cluster"]
            if j not in seen:
                seen.add(j)
                if any(f["cluster"] == j and f["for_night"] <= r["night"] for f in s["forecasts"]):
                    viol.append((s["seed"], j))
    return {"pass": not viol, "violations": viol[:10]}


def insight(post_seq, target, run=BARS["INSIGHT_RUN"]):
    """index (0-based, into the cluster's posterior sequence) of the first update after which MAP == target for `run`
    consecutive updates; None if never."""
    for i in range(len(post_seq)):
        win = post_seq[i:i + run]
        if len(win) == run and all(max(range(len(p)), key=lambda k: (p[k], -k)) == target for p in win):
            return i
    return None


def self_insight(s, j):
    seq = [p for p in s["posts"] if p["cluster"] == j]
    i = insight([p["act"] for p in seq], s["fav"][j]["target"])
    first = next((w["night"] for w in s["words"] if w["cluster"] == j), None)
    return (None if i is None else seq[i]["night"] - first), (None if i is None else i + 1)


def outsider_insight(s, j, words_key="words"):
    m = s["fav"][j]["members"]; la = C8.LAWS["law_act"]; post = [0] * m; seq = []; nights = []
    for w in s[words_key]:
        if w["cluster"] == j:
            post = A8.posterior_1({"prior": post, "named": w["act"], "glimpse": None, "law_act": la,
                                   "law_glimpse": C8.LAWS["law_glimpse"], "members": m})
            seq.append(post); nights.append(w["night"])
    i = insight(seq, s["fav"][j]["target"])
    if not nights:
        return None
    return (nights[i] - nights[0]) if i is not None else None


def _median(xs):
    xs = sorted(xs); n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def gate_S2(mains, bound):
    """At the limit: per (life, favourite cluster) the self's INFORMATIVE updates to insight (updates whose glimpse saw
    something; a blind night is no evidence) over the ideal-observer mean for its member count (bound, computed before
    data). Pass: mean ratio <= bar."""
    ratios = []
    for s in mains:
        for j, f in s["fav"].items():
            seq = [p for p in s["posts"] if p["cluster"] == j]
            i = insight([p["act"] for p in seq], f["target"])
            if i is None:
                continue
            seen = [r for r in s["all_updates"] if r["cluster"] == j][: i + 1]
            inf = sum(1 for r in seen if r["glimpse"] is not None)
            b = bound["mean_updates"].get(str(f["members"]))
            if b:
                ratios.append(max(1, inf) / b)
    mean = (sum(ratios) / len(ratios)) if ratios else None
    return {"pass": mean is not None and mean <= BARS["S2_ratio"], "units": len(ratios), "mean_ratio": mean,
            "median_ratio": _median(ratios)}


def gate_S3(mains):
    """Outsider (public named words + public laws) vs self, calendar nights since the cluster's first word act;
    an outsider that never reaches insight is censored at the life's remaining nights (conservative)."""
    self_n, out_n = [], []
    for s in mains:
        for j in s["fav"]:
            sn, _ = self_insight(s, j)
            if sn is None:
                continue
            first = next(w["night"] for w in s["words"] if w["cluster"] == j)
            on = outsider_insight(s, j)
            self_n.append(max(1, sn)); out_n.append(on if on is not None else s["days"] - first)
    ms, mo = _median(self_n), _median(out_n)
    ratio = (mo / ms) if ms else None
    return {"pass": ratio is not None and ratio >= BARS["S3_ratio"], "units": len(self_n), "median_self_nights": ms,
            "median_outsider_nights": mo, "outsider_censored": sum(1 for s in mains for j in s["fav"]
                                                                   if self_insight(s, j)[0] is not None and outsider_insight(s, j) is None),
            "ratio": ratio}


def gate_S4(mains):
    """Sealed forecasts of tomorrow's named word: Brier skill vs the uniform forecast (bootstrap over lives, 95 % lower
    bound > 0) and expected calibration error over 10 bins <= bar."""
    per_life = []; pairs = []
    for s in mains:
        named = {(w["night"], w["cluster"]): w["act"] for w in s["words"]}
        b_f = b_u = 0.0; n = 0
        for f in s["forecasts"]:
            a = named.get((f["for_night"], f["cluster"]))
            if a is None:
                continue
            p = [x / 1000 for x in f["p"]]; m = len(p)
            b_f += sum((p[k] - (k == a)) ** 2 for k in range(m)); b_u += sum((1 / m - (k == a)) ** 2 for k in range(m)); n += 1
            pairs += [(p[k], k == a) for k in range(m)]
        if n:
            per_life.append((b_f, b_u))
    if not per_life:
        return {"pass": False, "why": "no scored forecasts"}
    bss = 1 - sum(x for x, _ in per_life) / sum(y for _, y in per_life)
    r = random.Random(4); boots = []
    for _ in range(2000):
        smp = [per_life[r.randrange(len(per_life))] for _ in per_life]
        boots.append(1 - sum(x for x, _ in smp) / sum(y for _, y in smp))
    lo = sorted(boots)[int(0.05 * len(boots))]
    bins = [[] for _ in range(10)]
    for p, o in pairs:
        bins[min(9, int(p * 10))].append((p, o))
    ece = sum(len(b) * abs(sum(p for p, _ in b) / len(b) - sum(o for _, o in b) / len(b)) for b in bins if b) / len(pairs)
    return {"pass": lo > 0 and ece <= BARS["S4_ece"], "brier_skill": bss, "bss_lower95": lo, "ece": ece,
            "scored_forecasts": len(pairs) and sum(1 for p, o in pairs if o)}


# ---------------------------------------------------------------------- C1: the self re-lived under each policy
def resim_self(s, policy):
    """Mirror of creature_v08's self (nightly updates, window keeping, _relive_night) on this life's sealed evidence,
    under `policy`. -> list of posterior acts in order [(night, cluster, post)]."""
    H, B = C8.RELIVE_HORIZON, C8.RELIVE_BUDGET
    post, looked, named, tops, past = {}, {}, {}, {}, {}
    by_night = {}
    for r in s["nightly"]:
        by_night.setdefault(r["night"], []).append(r)
    out = []
    for night in sorted(set(s["windows"]) | set(by_night)):
        if night in s["windows"]:
            past[str(night)] = s["windows"][night]
            for k in [k for k in past if int(k) <= night - H]:
                del past[k]
            keep = night - H - 7
            for book in (looked, named):
                for j in book:
                    book[j] = [d for d in book[j] if d > keep]
        for r in by_night.get(night, []):
            j = str(r["cluster"]); m = r["members"]
            p = A8.posterior_1({"prior": post.get(j, [0] * m), "named": r["named"], "glimpse": r["glimpse"],
                                "law_act": C8.LAWS["law_act"], "law_glimpse": C8.LAWS["law_glimpse"], "members": m})
            post[j] = p; out.append((night, r["cluster"], p))
            looked.setdefault(j, []).append(night); named.setdefault(j, []).append(night); tops.setdefault(j, []).append(A8.top_milli(p))
        for k in range(B):
            js = sorted(int(x) for x in post)
            lo = max(0, night - H + 1)
            cand = [[j, [d for d in range(lo, night + 1) if d not in looked.get(str(j), []) and str(d) in past]] for j in js]
            cand = [x for x in cand if x[1]]
            inp = {"candidates": cand, "tops": [[x[0], list(tops.get(str(x[0]), []))] for x in cand],
                   "named_recent": [sum(1 for d in named.get(str(x[0]), []) if d > night - 7) for x in cand],
                   "policy": policy, "coin": int.from_bytes(hashlib.sha256(f"relive-{night}-{k}".encode()).digest()[:4], "big")}
            pick = A8.curiosity_1(inp)
            if pick is None:
                break
            j, d = pick; w = past[str(d)]; m = len(C8.ORDER[j])
            sl = []
            for rr in (-1, 0, 1):
                i = MV.slot_of_word_curve(rr, w["K"][j]) + m // 2
                sl.append(i if 0 <= i < m else -1)
            g = A8.glimpse_1({"members": m, "near_counts": w["counts"][j], "near_slots": sl})
            looked.setdefault(str(j), []).append(d)
            p = A8.posterior_1({"prior": post[str(j)], "named": None, "glimpse": g, "law_act": C8.LAWS["law_act"],
                                "law_glimpse": C8.LAWS["law_glimpse"], "members": m})
            post[str(j)] = p; out.append((night, j, p)); tops.setdefault(str(j), []).append(A8.top_milli(p))
    return out


def knowledge(s, seq):
    """Mean over favourite clusters (that the self ever believed about) of its belief mass on the target, averaged over
    every night from its first belief to the end of the life (a belief holds until updated)."""
    vals = []
    for j, f in s["fav"].items():
        ev = [(n, p) for n, c, p in seq if c == j]
        if not ev:
            continue
        cur, i, acc = None, 0, []
        for night in range(ev[0][0], s["days"]):
            while i < len(ev) and ev[i][0] <= night:
                cur = ev[i][1]; i += 1
            acc.append(_post_mass(cur, f["target"]))
        vals.append(sum(acc) / len(acc))
    return sum(vals) / len(vals) if vals else None


def gate_C1(mains):
    rows = []; reproduced = True
    for s in mains:
        lp = resim_self(s, "lp")
        logged = [(p["night"], p["cluster"], p["act"]) for p in s["posts"]]
        if [(n, c, p) for n, c, p in lp] != logged:
            reproduced = False
        k = {pol: knowledge(s, lp if pol == "lp" else resim_self(s, pol)) for pol in A8.POLICIES}
        rows.append({"seed": s["seed"], **k})
    res = {"self_resim_reproduces_log": reproduced, "lives": rows}
    ok = reproduced and bool(rows)
    for base in ("random", "maxerr", "md"):
        d = [r["lp"] - r[base] for r in rows if r["lp"] is not None and r[base] is not None]
        p = signflip_p(d, seed=11); res[f"vs_{base}"] = {"mean_gain": (sum(d) / len(d)) if d else None, "p": p}
        ok = ok and bool(d) and sum(d) > 0 and p < BARS["C1_p"]
    res["pass"] = ok
    return res


# ---------------------------------------------------------------------- reported (not gated)
def report_B(mains):
    """Blends (false memories): final pointer slot vs target in favourite clusters; distance in member steps."""
    rows = []
    for s in mains:
        for j, f in s["fav"].items():
            if s["final_w"][j] > 0:
                ptr = round(s["final_tau"][j] / MV.UNIT) + f["members"] // 2
                rows.append(abs(ptr - f["target"]))
    return {"clusters": len(rows), "pointer_on_target": sum(1 for d in rows if d == 0),
            "false_memory_rate": (sum(1 for d in rows if d) / len(rows)) if rows else None,
            "mean_distance_when_false": (sum(d for d in rows if d) / max(1, sum(1 for d in rows if d)))}


def report_P(mains, betas=(100, 200, 500)):
    """Tilt-privacy surface: the word act redrawn from its sealed reason at other tilts (same dice; the act never feeds
    the body, so the life is otherwise identical); tilt (U3 metric) and outsider insight per tilt."""
    out = {}
    for b in betas:
        alt = []
        for s in mains:
            # the creature's tilt is beta0 x (deep strength, capped): rescale beta0 = 200 -> b, keeping the deep factor
            w2 = [{"night": r["night"], "cluster": r["cluster"],
                   "act": A8.word_1(dict(r["inputs"], beta_milli=r["inputs"]["beta_milli"] * b // C8.BETA0_MILLI))}
                  for r in s["word_reasons"]]
            s2 = dict(s, words_alt=w2); alt.append(s2)
        u = u3_units(alt, "words_alt")
        on = [outsider_insight(s2, j, "words_alt") for s2 in alt for j in s2["fav"]]
        out[str(b)] = {"tilt_excess": (sum(u) / len(u)) if u else None,
                       "outsider_reached": sum(1 for x in on if x is not None), "outsider_median_nights": _median([x for x in on if x is not None])}
    return out


def report_K(mains, start_blobs, replay):
    """Seal v2 on every life's final state (sig + sealed_head over the sealed archive); witness replay results for the
    pre-declared replay lives; the public log carries no sealed field."""
    rows = []
    for s in mains:
        c = s["_c"]; key = S1.new_key(); sg = S8.seal(c, s["_start"], "lab", key, s["days"], c.sealed)
        leaks = sum(1 for r in c.outbox if any(t in json.dumps(r) for t in ('"slot"', '"twist"', '"tau"', '"near_counts"', '"near_slots"')))
        rows.append({"seed": s["seed"], "variant": s["variant"], "seal": S8.sig_ok(sg) and S8.sealed_ok(sg, s["_start"], c.sealed), "leaks": leaks})
    rep_ok = all(v.get("ok") and v.get("complete") for v in replay.values()) and bool(replay)
    return {"pass": all(r["seal"] and not r["leaks"] for r in rows) and rep_ok, "lives": rows, "replay": replay}


# ====================================================================== verdict
def verdict(camp):
    lives = [dict(summarise(json.load(open(x["path"]))), declared=x) for x in camp["lives"]]
    for s in lives:
        assert s["seed"] == s["declared"]["seed"] and s["variant"] == s["declared"]["variant"], "a life is not what was declared"
    mains = [s for s in lives if s["variant"] == "main"]
    by = {(s["seed"], s["variant"]): s for s in lives}
    pairs2 = [(by[(s["seed"], "main")], s) for s in lives if s["variant"] == "noslot" and (s["seed"], "main") in by]
    pairs4 = [(by[(s["seed"], "main")], s, int(s["variant"].split(":")[1])) for s in lives
              if s["variant"].startswith("minus:") and (s["seed"], "main") in by]
    suite = json.load(open(camp["lself_suite"])); bound = json.load(open(camp["bound"]))
    G = {"U1": gate_U1(lives, suite), "U2": gate_U2(pairs2), "U3": gate_U3(mains), "U4": gate_U4(pairs4),
         "S1": gate_S1(mains), "S2": gate_S2(mains, bound), "S3": gate_S3(mains), "S4": gate_S4(mains), "C1": gate_C1(mains),
         "M": {"pass": camp.get("memory_suite_rc") == 0}, "K": report_K(lives, None, camp.get("replay", {}))}
    G["N0_table"] = {"pass": camp.get("table_sha_ok") is True}
    R = {"B": report_B(mains), "P": report_P(mains)}
    gated = ["U1", "U2", "U3", "U4", "S1", "S2", "S3", "S4", "C1", "M", "K", "N0_table"]
    return {"gates": G, "reported": R, "all_pass": all(G[g]["pass"] for g in gated),
            "passed": [g for g in gated if G[g]["pass"]], "failed": [g for g in gated if not G[g]["pass"]], "bars": BARS}


if __name__ == "__main__":
    v = verdict(json.load(open(sys.argv[1])))
    json.dump(v, open(sys.argv[2], "w"), indent=1, default=str)
    print(json.dumps({"all_pass": v["all_pass"], "passed": v["passed"], "failed": v["failed"]}))
