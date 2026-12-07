"""Teich v0.8 — law L-SELF (E5; LAB BUILD). The self may know itself only through its own inputs.
    python3 law_self_v08.py OUT.json        -> runs the mutation suite; exits 1 unless every case is judged as expected

STATIC  (a) every self rule (acts_v08.SELF_RULES) is pure: it reads only its argument `inp` and allowed builtins, no
            attribute access, no imports, no globals, no reads of keys outside SELF_INPUT_KEYS;
        (b) the self's modules import only from the L-SELF whitelist (never the body, the memory, the seat, records).
LOG     (c) every self reason's input keys are a subset of SELF_INPUT_KEYS;
        (d) PROVENANCE: `named` equals the outcome of the latest word act for that cluster, `glimpse` equals the self's
            latest glimpse outcome for that cluster, `prior` equals the previous posterior act (or the frozen prior),
            `law_*` equal the frozen laws — so nothing forbidden can arrive under an allowed name;
        (d') RE-LIVING (E8b): a curiosity reason's `tops` equal the top masses of the cluster's logged posteriors, its
            `candidates` are nights the self has not looked at for that cluster and that the window kept; the relive act
            that follows equals curiosity@1(inputs); the relived glimpse is of the picked cluster and night and equals
            glimpse@1 on that night's sealed window record; a posterior fed by re-living carries named = None;
        (e) the public log never carries a sealed rule's inputs (only its hash) nor any field naming a twist, offset or slot.
DESIGN  (f) support: for any counts and any pointer position, every member word has positive probability under word@1;
        (g) tie independence: with all counts equal, word@1's distribution and glimpse@1's choice do not depend on where
            the pointer's 3 measured words sit.
"""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import acts_v08 as A8  # noqa: E402

SELF_MODULES_ALLOWED_IMPORTS = {"__future__", "fractions", "math", "acts_v08", "json", "pathlib"}
BUILTINS_OK = {"len", "range", "max", "min", "sum", "list", "enumerate", "zip", "abs", "None", "sorted", "int"}
FORBIDDEN_WORDS = {"twist", "tau", "K", "offset", "slot", "slots", "near_slots", "near_counts", "dice", "heard",
                   "concept", "records", "log_read", "state_blob", "pc", "P", "V", "deep", "u2", "u3", "w_deep"}


# ---------------------------------------------------------------- static
def rule_is_pure(fn_src, allowed_keys):
    tree = ast.parse(fn_src); fn = tree.body[0]
    args = {a.arg for a in fn.args.args}
    if args != {"inp"}:
        return False, f"a self rule takes exactly one argument `inp`, not {sorted(args)}"
    stores = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    stores |= {a.arg for n in ast.walk(fn) if isinstance(n, ast.Lambda) for a in n.args.args}
    for node in ast.walk(fn):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal)):
            return False, "imports / global / nonlocal"
        if isinstance(node, ast.Attribute) and not (isinstance(node.value, ast.Name) and node.value.id == "inp" and node.attr == "get"):
            return False, f"attribute access .{node.attr}"
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in args | stores | BUILTINS_OK:
            return False, f"reads a name it was not given: {node.id}"
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "inp":
            key = node.slice.value if isinstance(node.slice, ast.Constant) else None
            if key not in allowed_keys:
                return False, f"reads inp[{key!r}] outside L-SELF"
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in FORBIDDEN_WORDS:
            return False, f"names a forbidden field {node.value!r}"
    return True, "ok"


def module_imports_ok(src):
    tree = ast.parse(src); bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad += [a.name for a in node.names if a.name.split(".")[0] not in SELF_MODULES_ALLOWED_IMPORTS]
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in SELF_MODULES_ALLOWED_IMPORTS:
                bad.append(node.module)
    return (not bad), bad


# ---------------------------------------------------------------- log
def check_log(public, sealed, frozen):
    """public: the public record log; sealed: the sealed archive (witness tier); frozen: {'prior', 'law_act', 'law_glimpse'}.
    -> dict of violation counts (all must be 0)."""
    v = {"self_input_keys": 0, "provenance": 0, "relive_provenance": 0, "public_carries_sealed": 0,
         "public_names_forbidden": 0, "self_reasons": 0, "relivings": 0}
    last_word, last_glimpse, last_post = {}, {}, {}
    tops, looked, windows, pending_pick, want = {}, {}, {}, None, None
    pub_ids = {id(r) for r in public}
    # sealed records carry their own seq and "at" (the public seq when made): order = public seq, then sealed
    seq = sorted(public + sealed, key=lambda r: (r["at"], 1, r["seq"]) if id(r) not in pub_ids else (r["seq"], 0, 0))
    for r in seq:
        k = r.get("kind")
        if id(r) in pub_ids:
            if k == "reason" and r.get("rule") in A8.SEALED_RULES and "inputs" in r:
                v["public_carries_sealed"] += 1
            if any(w in json.dumps(r) for w in ('"twist"', '"tau"', '"slot"', '"offset"', '"near_counts"')):
                v["public_names_forbidden"] += 1
        if k == "act" and r.get("act_type") == "word":
            last_word[r["cluster"]] = r["act"]
        if k == "window":
            windows[r["night"]] = r
        if k == "act" and r.get("act_type") == "relive":
            if pending_pick is None or r["act"] != A8.curiosity_1(pending_pick):
                v["relive_provenance"] += 1
            want = r["act"]; pending_pick = None
            if want is not None:
                v["relivings"] += 1
        if k == "act" and r.get("act_type") == "glimpse":
            c = r["cluster"]
            if "relived_on" in r:
                w = windows.get(r["night"]); m = frozen.get("members", {}).get(c)
                ok = w is not None and m is not None and want == [c, r["night"]]
                if ok:
                    sl = [i if 0 <= i < m else -1 for i in (frozen["slot_of"](rr, w["K"][c]) + m // 2 for rr in (-1, 0, 1))]
                    ok = r["act"] == A8.glimpse_1({"members": m, "near_counts": w["counts"][c], "near_slots": sl})
                v["relive_provenance"] += not ok
            last_glimpse[c] = r["act"]; looked.setdefault(c, set()).add(r.get("night"))
        if k == "reason" and r.get("rule") in A8.SELF_RULES:
            v["self_reasons"] += 1; inp = r["inputs"]
            if not set(inp) <= A8.SELF_INPUT_KEYS:
                v["self_input_keys"] += 1; continue
            if r["rule"] == "curiosity@1":
                ok = all(t == [cj, tops.get(cj, [])] for t, (cj, _) in zip(inp["tops"], inp["candidates"]))
                ok = ok and len(inp["tops"]) == len(inp["candidates"]) and inp["policy"] == frozen.get("policy", inp["policy"])
                ok = ok and all(d not in looked.get(cj, set()) and d in windows for cj, ds in inp["candidates"] for d in ds)
                v["relive_provenance"] += not ok; pending_pick = inp
                continue
            c = r["cluster"]
            named_ok = inp["named"] is None if r.get("source") == "relive" else inp["named"] == last_word.get(c)
            ok = (named_ok and inp["glimpse"] == last_glimpse.get(c)
                  and inp["prior"] == last_post.get(c, frozen["prior"](inp["members"]))
                  and inp["law_act"] == frozen["law_act"] and inp["law_glimpse"] == frozen["law_glimpse"])
            v["provenance"] += not ok
        if k == "act" and r.get("act_type") == "posterior":
            last_post[r["cluster"]] = r["act"]; tops.setdefault(r["cluster"], []).append(A8.top_milli(r["act"]))
    return v


# ---------------------------------------------------------------- design
def design_checks(word_rule=A8.word_1, glimpse_rule=A8.glimpse_1):
    out = {"support_violations": 0, "tie_dependence": 0}
    for m in (3, 5, 11, 16):
        for centre in range(m):
            slots = [centre - 1 if centre - 1 >= 0 else -1, centre, centre + 1 if centre + 1 < m else -1]
            for counts in ([0, 0, 0], [5, 1, 9], [40, 2, 60], [3, 3, 3], [0, 900, 5000]):
                inp = {"members": m, "near_counts": counts, "near_slots": slots, "beta_milli": 200, "dice": 0}
                # exact support: the draw is monotone in the dice, so for each word bisect for the first dice value
                # whose output is >= that word; the word is reachable iff the output there equals it
                f = lambda d: word_rule(dict(inp, dice=d))          # noqa: E731
                for target in range(m):
                    lo_, hi_ = 0, A8.DICE - 1
                    if f(hi_) < target:
                        out["support_violations"] += 1; continue
                    while lo_ < hi_:
                        mid = (lo_ + hi_) // 2
                        if f(mid) >= target:
                            hi_ = mid
                        else:
                            lo_ = mid + 1
                    if f(lo_) != target:
                        out["support_violations"] += 1
        # tie independence: equal counts -> the same distribution / choice wherever the measured words sit
        dist = None; gl = None
        for centre in range(m):
            slots = [centre - 1 if centre - 1 >= 0 else -1, centre, centre + 1 if centre + 1 < m else -1]
            inp = {"members": m, "near_counts": [7, 7, 7], "near_slots": slots, "beta_milli": 200, "dice": 0}
            h = [word_rule(dict(inp, dice=d)) for d in range(0, A8.DICE, A8.DICE // 1024)]
            g = glimpse_rule(inp)
            if dist is None:
                dist, gl = h, g
            elif h != dist or g != gl:
                out["tie_dependence"] += 1
    return out


# ---------------------------------------------------------------- mutation suite
def _bad_word_3(inp):          # v3's flaw: support only the 3 measured words
    c, s = inp["near_counts"], inp["near_slots"]
    return [x for x in s if x >= 0][min(range(len([x for x in s if x >= 0])), key=lambda i: c[i])]


def _bad_glimpse_middle(inp):  # v4's flaw: ties go to the middle measured word (the pointer)
    m, c, s = inp["members"], inp["near_counts"], inp["near_slots"]
    if len(set(c)) == 1:
        return s[1]
    return A8.glimpse_1(inp)


SELF_SRC_CASES = {
    "pass_posterior_1": (True, inspect.getsource(A8.posterior_1)),
    "pass_minimal": (True, "def r(inp):\n    return [x + 0 for x in inp['prior']]"),
    "fail_reads_log": (False, "def r(inp, seat):\n    return seat.log_read()"),
    "fail_attr_twist": (False, "def r(inp):\n    return inp.twist"),
    "fail_key_slot": (False, "def r(inp):\n    return inp['slot']"),
    "fail_key_near_counts": (False, "def r(inp):\n    return inp['near_counts']"),
    "fail_key_heard": (False, "def r(inp):\n    return inp['heard']"),
    "fail_global": (False, "def r(inp):\n    return STATE"),
    "fail_import": (False, "def r(inp):\n    import genome_v08\n    return inp['prior']"),
    "fail_get_forbidden": (False, "def r(inp):\n    return inp.get('tau')"),
    "fail_dunder_escape": (False, "def r(inp):\n    return inp.__class__"),
    "fail_string_smuggle": (False, "def r(inp):\n    k = 'offset'\n    return inp['prior']"),
    "pass_curiosity_1": (True, inspect.getsource(A8.curiosity_1)),
    "fail_curiosity_reads_window": (False, "def r(inp):\n    return inp['window']"),
}
MODULE_CASES = {
    "pass_acts_v08": (True, (HERE / "acts_v08.py").read_text()),
    "fail_imports_genome": (False, "import genome_v08\n"),
    "fail_imports_memory": (False, "from memory_v08 import twist_of\n"),
    "fail_imports_seat": (False, "import seat_v07\n"),
}


def main(out):
    res = {"self_rules": {}, "modules": {}, "design": {}, "log": {}}
    fails = []
    for name, (exp, src) in SELF_SRC_CASES.items():
        ok, why = rule_is_pure(src, A8.SELF_INPUT_KEYS); res["self_rules"][name] = {"expected": exp, "got": ok, "why": why}
        if ok != exp:
            fails.append(f"self rule case {name}: expected {exp}, got {ok} ({why})")
    for name, (exp, src) in MODULE_CASES.items():
        ok, bad = module_imports_ok(src); res["modules"][name] = {"expected": exp, "got": ok, "bad": bad}
        if ok != exp:
            fails.append(f"module case {name}: expected {exp}, got {ok} {bad}")
    d_ok = design_checks(); res["design"]["word_1_glimpse_1"] = d_ok
    if any(d_ok.values()):
        fails.append(f"design: the real rules violate a design rule {d_ok}")
    d_bad3 = design_checks(word_rule=_bad_word_3); res["design"]["mutant_3_word_support"] = d_bad3
    if not d_bad3["support_violations"]:
        fails.append("design: the 3-word-support mutant was NOT caught")
    d_badmid = design_checks(glimpse_rule=_bad_glimpse_middle); res["design"]["mutant_middle_tie"] = d_badmid
    if not d_badmid["tie_dependence"]:
        fails.append("design: the middle-tie mutant was NOT caught")
    # log checks on a small synthetic life: legal, then three mutated logs
    frozen = {"prior": lambda m: [0] * m, "law_act": [-2000, -1500, -900, -1500, -2000], "law_glimpse": [-3000, -1800, -500, -1800, -3000],
              "members": {60: 11}, "slot_of": lambda r, K: r + K, "policy": "lp"}

    def life(mut=None):
        pub, sea, s = [], [], 0
        post = None
        for night in range(5):
            s += 1; sea.append({"seq": s, "at": s, "kind": "reason", "rule": "word@1", "inputs": {"near_counts": [3, 1, 4]}})
            pub.append({"seq": s, "kind": "reason-commit", "rule": "word@1", "sha256": hashlib.sha256(b"x").hexdigest()})
            s += 1; pub.append({"seq": s, "kind": "act", "act_type": "word", "cluster": 60, "act": 4 + night % 2})
            s += 1; sea.append({"seq": s, "at": s, "kind": "act", "act_type": "glimpse", "cluster": 60, "act": 4})
            inp = {"prior": post if post else frozen["prior"](11), "named": 4 + night % 2, "glimpse": 4, "law_act": frozen["law_act"],
                   "law_glimpse": frozen["law_glimpse"], "members": 11}
            if mut == "smuggle_key" and night == 3:
                inp["tau"] = 12345
            if mut == "wrong_provenance" and night == 2:
                inp["named"] = 9
            s += 1; r = {"seq": s, "at": s, "kind": "reason", "rule": "posterior@1", "cluster": 60, "inputs": inp}; sea.append(r)
            post = A8.posterior_1(inp)
            s += 1; sea.append({"seq": s, "at": s, "kind": "act", "act_type": "posterior", "cluster": 60, "act": post})
        # one night of re-living (E8b): window of night 1 kept, curiosity picks it, glimpse received, posterior updated
        if mut is not None and mut.startswith("rl") or mut == "relive_legal":
            s += 1; sea.append({"seq": s, "at": s, "kind": "window", "night": 5, "counts": {60: [2, 0, 7]}, "K": {60: 0}})
            tp = [A8.top_milli(x["act"]) for x in sea if x.get("act_type") == "posterior"]
            cin = {"candidates": [[60, [5]]], "tops": [[60, tp]], "named_recent": [5], "policy": "lp", "coin": 1}
            if mut == "rl_forged_tops":
                cin["tops"] = [[60, tp[:-1] + [tp[-1] - 300]]]
            s += 1; sea.append({"seq": s, "at": s, "kind": "reason", "rule": "curiosity@1", "night": 5, "pick": 0, "inputs": cin})
            pick = [60, 5] if mut != "rl_wrong_pick" else [60, 4]
            s += 1; sea.append({"seq": s, "at": s, "kind": "act", "act_type": "relive", "night": 5, "pick": 0, "act": pick})
            gl = A8.glimpse_1({"members": 11, "near_counts": [2, 0, 7], "near_slots": [4, 5, 6]})
            if mut == "rl_wrong_glimpse":
                gl = 9
            s += 1; sea.append({"seq": s, "at": s, "kind": "act", "act_type": "glimpse", "cluster": 60, "night": 5, "relived_on": 5, "act": gl})
            inp = {"prior": post, "named": None if mut != "rl_named" else 4, "glimpse": gl, "law_act": frozen["law_act"],
                   "law_glimpse": frozen["law_glimpse"], "members": 11}
            s += 1; sea.append({"seq": s, "at": s, "kind": "reason", "rule": "posterior@1", "cluster": 60, "source": "relive", "inputs": inp})
            s += 1; sea.append({"seq": s, "at": s, "kind": "act", "act_type": "posterior", "cluster": 60, "act": A8.posterior_1(inp)})
        if mut == "public_sealed":
            pub.append({"seq": s + 1, "kind": "reason", "rule": "word@1", "inputs": {"near_counts": [3, 1, 4]}})
        return pub, sea

    for name, mut, must_be_clean in (("legal", None, True), ("smuggle_key", "smuggle_key", False),
                                     ("wrong_provenance", "wrong_provenance", False), ("public_sealed", "public_sealed", False),
                                     ("relive_legal", "relive_legal", True), ("rl_forged_tops", "rl_forged_tops", False),
                                     ("rl_wrong_pick", "rl_wrong_pick", False), ("rl_wrong_glimpse", "rl_wrong_glimpse", False),
                                     ("rl_named", "rl_named", False)):
        p, s = life(mut); v = check_log(p, s, frozen); res["log"][name] = v
        clean = not any(x for k, x in v.items() if k not in ("self_reasons", "relivings"))
        if clean != must_be_clean:
            fails.append(f"log case {name}: clean={clean}, expected {must_be_clean} {v}")
    res["fails"] = fails; res["ALL_AS_EXPECTED"] = not fails
    json.dump(res, open(out, "w"), indent=1)
    n = len(SELF_SRC_CASES) + len(MODULE_CASES) + 3 + 9
    print(f"L-SELF suite: {n - len(fails)}/{n} judged as expected" + ("" if not fails else "\n" + "\n".join(fails)))
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "law_self_v08.json")
