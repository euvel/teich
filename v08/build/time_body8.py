"""E6 timing and settling in creature mode (designated particles only): one full day, ten twisted handles.
    python3 time_body8.py OUT.json        -> seconds per day, unsettled ticks, act/window word counts summary."""
import json, sys, time
import numpy as np
import genome_v04 as GN, genome_v08 as G8
b = G8.Body8()
for j, n, q in [(0, 0, 0), (1, 0, 8), (2, 0, 16), (3, 0, 24), (4, 20, 5), (5, 20, 20), (6, 40, 6), (7, 40, 26), (8, 33, 29), (9, 40, 17)]:
    b.set_dial(j, n); b.set_twist(j, q)
pc, P, V = GN.Body().start(GN.NP, 77)
t = time.time(); r = b.run(pc, P, V, GN.DAY); dt = time.time() - t
aw, ww = b.last_words["act_words"], b.last_words["win_words"]
out = {"seconds_per_day": round(dt), "unsettled": int(r[3]), "act_words_total": int(aw.sum()), "win_words_total": int(ww.sum()),
       "act_words_first10": aw[:10].tolist(), "win_words_first10": ww[:10].tolist()}
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out)); sys.exit(1 if r[3] else 0)
