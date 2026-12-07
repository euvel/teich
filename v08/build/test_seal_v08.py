"""E4 tests (seconds, no creature life needed: a stub creature carries t0, seq, n and an outbox). Exits 1 on failure.
 S8a a seal v2 verifies (signature) and its sealed_head matches the true sealed archive
 S8b tampering is caught: change a forecast / a posterior / a glimpse / a slot -> sealed_ok False
 S8c backdating is caught: a sealed record inserted with an earlier seq, or reordered, -> False
 S8d a record appended AFTER the seal (seq > sealed_seq) does not change the sealed check (later records are free)
 S8e the public part is v0.7's: the same head, seq, n, day, t0 as seal_v07.seal on the same state
 S8f a forged signature / a seal re-signed with another key fails sig_ok under the seat's key
"""
import copy
import json
import sys

import seal_v07 as S1
import seal_v08 as S8


class Stub:
    def __init__(self):
        self.t0 = 1_792_765_970.0; self.seq = 0; self.n = 0; self.outbox = []


start = "{\"stub\": \"start blob\"}"
import creature_v07 as C7  # noqa: E402
_orig_load = C7.load_state
C7.load_state = lambda b: type("S", (), {"seq": 0})()          # head() only needs the start seq
c = Stub()
for i in range(1, 11):
    c.outbox.append({"seq": i, "kind": "act", "act_type": "word", "cluster": 60, "act": i % 3}); c.seq = i; c.n = i * 100
sealed = [
    {"seq": 2, "kind": "reason", "rule": "word@1", "inputs": {"near_counts": [3, 1, 4], "near_slots": [4, 5, 6], "dice": 7}},
    {"seq": 3, "kind": "act", "act_type": "glimpse", "cluster": 60, "act": 5},
    {"seq": 5, "kind": "slot", "cluster": 60, "slot": 5},
    {"seq": 7, "kind": "act", "act_type": "posterior", "cluster": 60, "act": [-900, -300, 0, -300, -900]},
    {"seq": 9, "kind": "forecast", "for_day": 15, "cluster": 60, "probs_milli": [100, 200, 400, 200, 100]},
]
key = S1.new_key(); other = S1.new_key()
stub = lambda b: type("S", (), {"seq": 0})()
signed = S8.seal(c, start, "teich-05", key, 14, sealed, loader=stub)
fails = []
if not (S8.sig_ok(signed) and S8.sealed_ok(signed, start, sealed)):
    fails.append("S8a: a true seal does not verify")
for name, mut in (("forecast", lambda a: a[4]["probs_milli"].__setitem__(2, 500)), ("posterior", lambda a: a[3]["act"].__setitem__(2, -1)),
                  ("glimpse", lambda a: a[1].__setitem__("act", 6)), ("slot", lambda a: a[2].__setitem__("slot", 4))):
    t = copy.deepcopy(sealed); mut(t)
    if S8.sealed_ok(signed, start, t):
        fails.append(f"S8b: tampered {name} not caught")
t = copy.deepcopy(sealed) + [{"seq": 4, "kind": "forecast", "for_day": 15, "cluster": 60, "probs_milli": [0, 0, 1000, 0, 0]}]
if S8.sealed_ok(signed, start, t):
    fails.append("S8c: a backdated forecast not caught")
t = copy.deepcopy(sealed); t[1]["seq"], t[2]["seq"] = t[2]["seq"], t[1]["seq"]
if S8.sealed_ok(signed, start, t):
    fails.append("S8c: reordering not caught")
t = copy.deepcopy(sealed) + [{"seq": 11, "kind": "forecast", "for_day": 16, "cluster": 60, "probs_milli": [1, 2, 3, 2, 1]}]
if not S8.sealed_ok(signed, start, t):
    fails.append("S8d: a later record wrongly breaks the sealed check")
s1 = S1.seal(c, start, "teich-05", key, 14)["seal"]
if any(signed["seal"][k] != s1[k] for k in ("head", "seq", "n", "day", "t0", "seat")):
    fails.append("S8e: the public part differs from v0.7's seal")
forged = copy.deepcopy(signed); forged["seal"]["sealed_head"] = "00" * 32
if S8.sig_ok(forged, S1.pub_hex(key)):
    fails.append("S8f: a changed sealed_head still verifies")
resigned = S8.seal(c, start, "teich-05", other, 14, sealed, loader=stub)
if S8.sig_ok(resigned, S1.pub_hex(key)):
    fails.append("S8f: a seal signed by another key verifies under the seat key")
C7.load_state = _orig_load
print(json.dumps({"fails": fails, "ALL_OK": not fails}))
sys.exit(0 if not fails else 1)
