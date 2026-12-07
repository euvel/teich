"""Campaign launcher (outside build/, so the anchored build manifest never changes). Builds a kernel with
build/make_kernel_camp.py, then (optionally) gives QUEUED lives a shorter deadline: they start only when a slot frees
(the runner starts jobs in listed order), so they must stop earlier to finish inside Kaggle's 12-h session.
    python3 launch_v08.py OUTDIR SLUG "SEED:VARIANT,..." [--prev SLUG] [--queued "SEED:VARIANT,...=DEADLINE"]
Asserts the bundle's manifest equals the anchored v08-build-manifest.
2026-11-30 fix: Kaggle mounts a source kernel's output at /kaggle/input/notebooks/<user>/<slug>/ (not /kaggle/input/<slug>,
which make_kernel_camp assumed: session 2 found no checkpoint and silently restarted every life from birth). The path
is rewritten here, and every life listed in LIVES (not queued) must find its checkpoint or the job fails loudly."""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); BUILD = os.path.join(HERE, "..", "build")
ANCHORED = "b1bf5b486d3ac75a94ec0c8472acbad9ad64063d52f37f12d1c265dada798499"
a = sys.argv[1:]; opt = lambda k: a[a.index(k) + 1] if k in a else None   # noqa: E731
outdir, slug, lives = a[0], a[1], a[2]; prev = opt("--prev"); queued = opt("--queued")
qlives, qdl = (queued.split("=") if queued else ("", None))
alll = lives + ("," + qlives if qlives else "")
cmd = [sys.executable, os.path.join(BUILD, "make_kernel_camp.py"), outdir, slug, alll] + (["--prev", prev] if prev else [])
summ = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True, cwd=BUILD).stdout)
assert summ["manifest"] == ANCHORED, f"bundle manifest {summ['manifest']} != anchored"
p = os.path.join(outdir, slug, slug + ".py"); src = open(p).read()
line = next(l for l in src.splitlines() if l.startswith("JOBS = ")); jobs = json.loads(line[7:])
if prev:
    right = f"/kaggle/input/notebooks/mhmdrzaqjvnd/{prev}"
    resume = {f"life_{x.split(':', 1)[0]}_{x.split(':', 1)[1].replace(':', '-')}" for x in lives.split(",")}
    for j in jobs:
        if j["id"].startswith("life_"):
            assert f" /kaggle/input/{prev}" in j["cmd"]; j["cmd"] = j["cmd"].replace(f" /kaggle/input/{prev}", f" {right}")
            if j["id"] in resume:      # must resume: no checkpoint found = fail, never a silent fresh start
                j["cmd"] = f'test -n "$(find {right} -name {j["id"]}.json)" || {{ echo "NO CHECKPOINT for {j["id"]} under {right}"; exit 1; }}; ' + j["cmd"]
    summ["resume_from"] = right
if qlives:
    names = {f"life_{s.split(':', 1)[0]}_{s.split(':', 1)[1].replace(':', '-')}" for s in qlives.split(",")}
    for j in jobs:
        if j["id"] in names:
            j["cmd"] = re.sub(r" 38000( |$)", f" {qdl}\\1", j["cmd"]); assert f" {qdl}" in j["cmd"]
    summ["queued"] = sorted(names); summ["queued_deadline"] = int(qdl)
src = src.replace(line, "JOBS = " + json.dumps(jobs)); open(p, "w").write(src)
print(json.dumps(summ))
