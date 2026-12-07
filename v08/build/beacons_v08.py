"""Fetch + BLS-verify exactly the drand rounds that v0.8 lab lives need (E8b). Every lab seed's day d uses
round_of(lab_t0(seed), d); seeds differ by 3-day steps (twin_v07.lab_t0), so all 40 seed classes x DAYS+2 days need
only a few hundred rounds. Only seed classes whose every day is already published are fetched
(campaign seeds must come from them: seed = 14000 + 40 i + class).
    python3 beacons_v08.py OUT.json DAYS [--proxy HOST:PORT]"""
import json
import sys
import time

import sky_v07 as SKY
import twin_v07 as TW

out, days = sys.argv[1], int(sys.argv[2])
proxy = sys.argv[sys.argv.index("--proxy") + 1] if "--proxy" in sys.argv else None
now = SKY.round_at(time.time())
CLASSES = [k for k in range(40) if max(TW.rounds_needed(14000 + k, days)) < now - 100]   # all days already published
need = sorted({r for k in CLASSES for r in TW.rounds_needed(14000 + k, days)})
print("seed classes (seed % 40) with every day published:", CLASSES, flush=True)
try:
    store = json.load(open(out))
except FileNotFoundError:
    store = {}
for i, r in enumerate(need):
    if str(r) not in store:
        for attempt in range(6):
            try:
                bc = SKY.fetch(r, proxy=proxy); break
            except Exception:                                    # noqa: BLE001  (a dropped request: try again)
                time.sleep(2 + 3 * attempt)
        else:
            raise SystemExit(f"round {r}: no answer after 6 tries")
        assert int(bc["round"]) == r and SKY.verify(bc), f"round {r} failed verification"
        store[str(r)] = bc
        if i % 25 == 0:
            json.dump(store, open(out, "w"), sort_keys=True); print(i, "/", len(need), flush=True)
json.dump(store, open(out, "w"), sort_keys=True)
print(len(need), "rounds needed;", sum(str(r) in store for r in need), "verified and stored")
