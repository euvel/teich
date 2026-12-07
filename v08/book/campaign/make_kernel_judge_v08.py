"""PREREG_V08 §7 judge wave: one Kaggle kernel -> verdict.json. Pushes NOTHING.
    python3 make_kernel_judge_v08.py OUTDIR SLUG
The bundle is the anchored build (make_kernel_camp, manifest asserted = anchored); only the job list and the kernel
sources are replaced here. Jobs:
  shards/merge   twist table regenerated, sha must equal the pinned one (N0)
  replay_SEED    witness replay of the first 10 days of main 14120 and main 14160 (campaign/replay_prefix_v08.py)
  replay_tamper  must-fail self-test of the replay cut (one sealed record edited -> refused)
  suites         L-SELF suite (U1) + memory suite (M); exit codes recorded, never block the verdict
  judge          every declared life located in its final session output, done + seed/variant checked, sha256 listed;
                 camp.json written; judge_v08.py camp.json -> verdict.json
A failed gate is a verdict, not a job failure: the judge job fails only if a life is missing or unfinished."""
import base64, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); BUILD = os.path.join(HERE, "..", "build")
ANCHORED = "b1bf5b486d3ac75a94ec0c8472acbad9ad64063d52f37f12d1c265dada798499"
USER = "mhmdrzaqjvnd"
E = "export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; "
# final session output of every declared life (runs/CAMPAIGN_PLAN_v08.json log)
FINAL = {
    "teich-v08-c1-s3": ["14120:main", "14120:noslot", "14121:main", "14121:noslot"],
    "teich-v08-c2-s4": ["14122:main", "14122:noslot", "14123:main", "14123:noslot"],
    "teich-v08-c3-s4": ["14124:main", "14124:noslot", "14160:main", "14160:noslot"],
    "teich-v08-c4-s4": ["14161:main", "14161:noslot", "14162:main", "14162:noslot"],
    "teich-v08-c5-s3": ["14163:main", "14163:noslot", "14164:main", "14164:noslot"],
    "teich-v08-c6-s2a": ["14200:main", "14200:noslot"],
    "teich-v08-c6-s2b": ["14201:main", "14201:noslot"],
    "teich-v08-c7-s3a": ["14120:minus:30:0", "14121:minus:8:0"],
    "teich-v08-c7-s3b": ["14122:minus:4:0", "14123:minus:67:0"],
    "teich-v08-c8-s2": ["14124:minus:53:0", "14160:minus:39:0"],
}
REPLAY = [14120, 14160]
REPLAY_DAYS = 10
PINNED_TABLE = "037869deaa1677a9172ec01445c708b92d3729c1f1ee7af69a3d394240ddf6bc"

# the prereg's declared set: 12 main + 12 noslot + 6 minus
MAINS = [14120, 14121, 14122, 14123, 14124, 14160, 14161, 14162, 14163, 14164, 14200, 14201]
MINUS = ["14120:minus:30:0", "14121:minus:8:0", "14122:minus:4:0", "14123:minus:67:0", "14124:minus:53:0", "14160:minus:39:0"]
declared = sorted([f"{s}:main" for s in MAINS] + [f"{s}:noslot" for s in MAINS] + MINUS)
listed = sorted(x for v in FINAL.values() for x in v)
assert listed == declared and len(listed) == 30, "FINAL does not list exactly the 30 declared lives"


def name(spec):
    s, v = spec.split(":", 1)
    return f"life_{s}_{v.replace(':', '-')}"


BUILD_CAMP = r'''
import hashlib, json, os, sys
FINAL = json.loads(sys.argv[1]); pinned = sys.argv[2]; out = sys.argv[3]; REPLAY = json.loads(sys.argv[4]); USER = sys.argv[5]
lives, missing = [], []
for slug, specs in FINAL.items():
    for spec in specs:
        s, v = spec.split(":", 1); nm = f"life_{s}_{v.replace(':', '-')}.json"
        root = f"/kaggle/input/notebooks/{USER}/{slug}"
        hits = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(root) for f in fs if f == nm)
        if len(hits) != 1:
            missing.append([slug, spec, len(hits)]); continue
        d = json.load(open(hits[0]))
        if not d.get("done") or d["seed"] != int(s) or d["variant"] != v or d["days"] != 150:
            missing.append([slug, spec, "not done / not as declared"]); continue
        lives.append({"seed": int(s), "variant": v, "path": hits[0], "sha256": hashlib.sha256(open(hits[0], "rb").read()).hexdigest(),
                      "blob_sha256": d["blob_sha256"], "sessions": d.get("sessions")})
if missing:
    print("MISSING OR UNFINISHED:", missing); sys.exit(1)
tw = open("../res/twist_sha.txt").read().split()[0]
mem_rc = int(open("../res/memory_rc.txt").read().strip())
camp = {"lives": lives, "lself_suite": "../res/lself_suite.json", "bound": "s2_bound_v08.json",
        "memory_suite_rc": mem_rc, "table_sha_ok": tw == pinned, "table_sha": tw,
        "replay": {str(k): json.load(open(f"../res/replay_{k}.json")) for k in REPLAY}}
json.dump(camp, open(out, "w"), indent=1)
print("camp.json:", len(lives), "lives; table_sha_ok", tw == pinned, "; memory rc", mem_rc)
'''


def b64py(src, args):
    return f'python3 -c "$(echo {base64.b64encode(src.encode()).decode()} | base64 -d)" {args}'


def main(outdir, slug, FINAL=FINAL, REPLAY=REPLAY, REPLAY_DAYS=REPLAY_DAYS):
    first = next(iter(FINAL))
    cmd = [sys.executable, os.path.join(BUILD, "make_kernel_camp.py"), outdir, slug, FINAL[first][0], "--prev", first]
    summ = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True, cwd=BUILD).stdout)
    assert summ["manifest"] == ANCHORED, f"bundle manifest {summ['manifest']} != anchored"
    d = os.path.join(outdir, slug); p = os.path.join(d, slug + ".py"); src = open(p).read()
    line = next(l for l in src.splitlines() if l.startswith("JOBS = ")); jobs = json.loads(line[7:])
    J = [j for j in jobs if j["id"].startswith("shard_") or j["id"] == "merge"]
    assert len(J) == 5
    rp = open(os.path.join(HERE, "replay_prefix_v08.py")).read()
    where = {spec.split(":")[0]: slug_ for slug_, specs in FINAL.items() for spec in specs if spec.endswith(":main")}
    for k in REPLAY:
        life = f'"$(find /kaggle/input/notebooks/{USER}/{where[str(k)]} -name life_{k}_main.json)"'
        J.append({"id": f"replay_{k}", "slots": 1, "deps": ["merge"],
                  "cmd": E + b64py(rp, f"{life} {REPLAY_DAYS} ../res/replay_{k}.json") + f" > ../res/replay_{k}.txt 2>&1; echo rc=$? >> ../res/replay_{k}.txt"})
    life = f'"$(find /kaggle/input/notebooks/{USER}/{where[str(REPLAY[0])]} -name life_{REPLAY[0]}_main.json)"'
    J.append({"id": "replay_tamper", "slots": 1, "deps": ["merge"],
              "cmd": E + b64py(rp, f"{life} 1 ../res/replay_tamper.json --tamper")})
    J.append({"id": "suites", "slots": 1, "deps": ["merge"],
              "cmd": E + "python3 law_self_v08.py ../res/lself_suite.json > ../res/lself_suite.txt 2>&1; echo rc=$? >> ../res/lself_suite.txt; "
                         "python3 test_memory_v08.py > ../res/memory_suite.txt 2>&1; echo $? > ../res/memory_rc.txt"})
    J.append({"id": "judge", "slots": 1, "deps": [f"replay_{k}" for k in REPLAY] + ["suites", "merge"],
              "cmd": E + b64py(BUILD_CAMP, f"'{json.dumps(FINAL)}' {PINNED_TABLE} ../res/camp.json '{json.dumps(REPLAY)}' {USER}")
                     + " || exit 1; python3 judge_v08.py ../res/camp.json ../res/verdict.json > ../res/verdict_line.txt 2>&1; echo rc=$? >> ../res/verdict_line.txt"})
    src = src.replace(line, "JOBS = " + json.dumps(J)); open(p, "w").write(src)
    mp = os.path.join(d, "kernel-metadata.json"); m = json.load(open(mp))
    m["kernel_sources"] = [f"{USER}/{k}" for k in FINAL]; json.dump(m, open(mp, "w"), indent=1)
    summ.update({"jobs": [j["id"] for j in J], "prev": None, "kernel_sources": m["kernel_sources"],
                 "replay_prefix_sha256": __import__("hashlib").sha256(rp.encode()).hexdigest()})
    json.dump(summ, open(os.path.join(outdir, slug + "_summary.json"), "w"), indent=1); print(json.dumps(summ))


if __name__ == "__main__":
    if "--dry-rehearsal" in sys.argv:       # plumbing dry run on the UNSCORED rehearsal triple (wave 0 output); 1-day replay
        main(sys.argv[1], sys.argv[2], FINAL={"teich-v08-w0-s3": ["14240:main", "14240:noslot", "14240:minus:22:0"]},
             REPLAY=[14240], REPLAY_DAYS=1)
    else:
        main(sys.argv[1], sys.argv[2])
