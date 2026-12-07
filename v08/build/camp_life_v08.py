"""One campaign life for one Kaggle session (PREREG_V08 §5). Resumes from the previous session's checkpoint if one
exists under PREV_DIR (found by file name), carries a finished life forward unchanged, else starts at birth.
    python3 camp_life_v08.py SEED DAYS VARIANT BEACONS.json OUT.json DEADLINE_SECONDS [PREV_DIR]
Exit 0 whether the life finished or checkpointed (OUT carries "done"); exit 1 on any error."""
import glob
import json
import os
import shutil
import sys

import twin_v08 as T8

seed, days, variant, bpath, out, dl = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5], float(sys.argv[6])
prev = sys.argv[7] if len(sys.argv) > 7 else None
name = os.path.basename(out); ck = None
if prev:
    hits = sorted(glob.glob(os.path.join(prev, "**", name), recursive=True))
    if len(hits) > 1:
        raise SystemExit(f"ambiguous checkpoints for {name}: {hits}")
    if hits:
        ck = json.load(open(hits[0]))
        assert (ck["seed"], ck["days"], ck["variant"]) == (seed, days, variant), "checkpoint is another life"
        if ck["done"]:
            shutil.copyfile(hits[0], out); print(json.dumps({"carried": True, "done": True})); raise SystemExit
r = T8.run(seed, days, variant, json.load(open(bpath)), resume=ck, deadline=dl)
r["sessions"] = (ck.get("sessions", 1) + 1) if ck else 1
json.dump(r, open(out, "w"))
print(json.dumps({"done": r["done"], "next": r.get("next"), "sessions": r["sessions"], "seconds": r["seconds"]}))
