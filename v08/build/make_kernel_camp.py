"""Kaggle kernels for the v0.8 campaign and its unscored rehearsal (PREREG_V08 §5). Pushes NOTHING.
    python3 make_kernel_camp.py OUTDIR SLUG "SEED:VARIANT,..." [--prev SLUG] [--days 150] [--deadline S] [--extras wave0]
Each kernel regenerates the twist table (its sha must equal the pinned one), then lives up to 4 lives in parallel until
the deadline; each life resumes from --prev's output when given. --extras wave0 adds the pre-campaign checks:
speed-trim reconfirmation (4-day life must reproduce E8b's blob ad9df07f...), L-SELF suite, memory suite, S2 bound
(must equal the anchored file), judge mutation suite."""
import base64, hashlib, io, json, os, shutil, sys, tarfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase0"))
import make_kernels_p08 as K0  # noqa: E402
SKIP = {"twist_v08.bin", "twist_v08.json", "beacons_campaign_v07.json"}
FILES = sorted(f for f in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, f)) and f.endswith((".py", ".json", ".bin"))
               and f not in SKIP and not f.startswith("MANIFEST"))
MAN = "MANIFEST_camp_v08.sha256"
E = "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "
B8 = "beacons_campaign_v08.json"
E8B_SHA = "ad9df07f96960bb422504b6ee780a7f2fe8ed6ee8a455e6df286bfa560afdf7c"


def main(outdir, slug, lives, prev=None, days=150, deadline=38000, extras=None):
    with open(os.path.join(HERE, MAN), "w") as f:
        for p in FILES:
            f.write(f"{K0.sha(os.path.join(HERE, p))}  build/{p}\n")
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        def add(p, arc):
            def norm(ti):
                ti.uid = ti.gid = 0; ti.uname = ti.gname = ""; ti.mtime = 0
                return ti
            tar.add(p, arcname=arc, filter=norm)
        for p in FILES:
            add(os.path.join(HERE, p), "build/" + p)
        add(os.path.join(HERE, MAN), MAN)
    raw = buf.getvalue(); b64 = base64.b64encode(raw).decode()
    SH = [(0, 11), (11, 21), (21, 31), (31, 41)]
    J = [{"id": f"shard_{a}_{b}", "slots": 1, "deps": [], "cmd": f"python3 genesis_twist_v08.py shard {a} {b} shard_{a}_{b}.npz"} for a, b in SH]
    J.append({"id": "merge", "slots": 1, "deps": [j["id"] for j in J],
              "cmd": "python3 genesis_twist_v08.py merge twist_v08 " + " ".join(f"shard_{a}_{b}.npz" for a, b in SH)
                     + " && sha256sum twist_v08.bin | tee ../res/twist_sha.txt && python3 -c \"import genome_v08\""})
    prevdir = f" /kaggle/input/{prev}" if prev else ""
    for spec in lives.split(","):
        seed, variant = spec.split(":", 1)
        name = f"life_{seed}_{variant.replace(':', '-')}"
        J.append({"id": name, "slots": 1, "deps": ["merge"],
                  "cmd": E + f"python3 camp_life_v08.py {seed} {days} {variant} {B8} ../res/{name}.json {deadline}{prevdir}"})
    if extras == "wave0":
        J += [{"id": "trim_reconfirm", "slots": 1, "deps": ["merge"],
               "cmd": E + f"python3 twin_v08.py 14000 4 main {B8} ../res/trim_reconfirm.json && python3 -c \"import json,sys; "
                          f"r=json.load(open('../res/trim_reconfirm.json')); print(r['blob_sha256']); sys.exit(r['blob_sha256']!='{E8B_SHA}')\""},
              {"id": "suites", "slots": 1, "deps": ["trim_reconfirm"],
               "cmd": "python3 law_self_v08.py ../res/lself_suite.json && python3 test_memory_v08.py > ../res/memory_suite.txt"
                      " && python3 s2_bound_v08.py ../res/s2_bound_recomputed.json && cmp <(python3 -c \"import json; print(json.load(open('../res/s2_bound_recomputed.json'))['mean_updates'])\")"
                      " <(python3 -c \"import json; print(json.load(open('s2_bound_v08.json'))['mean_updates'])\")"
                      " && python3 test_judge_v08.py s2_bound_v08.json ../res/trim_reconfirm.json ../res/judge_suite.json"}]
    runner = K0.RUNNER.replace("MANIFEST_p08_phase0.sha256", MAN).replace('cwd="phase0"', 'cwd="build"').replace("/kaggle/working/p08", "/kaggle/working/camp")
    runner = runner.replace('subprocess.run(j["cmd"], shell=True,', 'subprocess.run(j["cmd"], shell=True, executable="/bin/bash",')
    d = os.path.join(outdir, slug); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    open(os.path.join(d, slug + ".py"), "w").write(f'B = "{b64}"\nGROUP = "{slug}"\nJOBS = {json.dumps(J)}\n' + runner)
    json.dump({"id": f"{K0.USER}/{slug}", "title": slug, "code_file": slug + ".py", "language": "python", "kernel_type": "script",
               "is_private": True, "enable_gpu": False, "enable_tpu": False, "enable_internet": False,
               "dataset_sources": [], "kernel_sources": [f"{K0.USER}/{prev}"] if prev else [], "competition_sources": []},
              open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    s = {"slug": slug, "bundle_sha256": hashlib.sha256(raw).hexdigest(), "manifest": K0.sha(os.path.join(HERE, MAN)),
         "files": len(FILES), "jobs": [j["id"] for j in J], "prev": prev}
    json.dump(s, open(os.path.join(outdir, slug + "_summary.json"), "w"), indent=1); print(json.dumps(s, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d     # noqa: E731
    main(a[0], a[1], a[2], prev=opt("--prev"), days=int(opt("--days", 150)), deadline=int(opt("--deadline", 38000)), extras=opt("--extras"))
