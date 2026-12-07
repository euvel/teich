"""v0.8 build E8b: twin_v08 tooling test (pieces = whole, noslot twin, main life checks) + a profiled life. Pushes NOTHING.
    python3 make_kernel_e8b.py OUTDIR"""
import base64, hashlib, io, json, os, shutil, sys, tarfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase0"))
import make_kernels_p08 as K0  # noqa: E402
SKIP = {"twist_v08.bin", "twist_v08.json", "beacons_campaign_v07.json"}
FILES = sorted(f for f in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, f)) and f.endswith((".py", ".json", ".bin"))
               and f not in SKIP and not f.startswith("MANIFEST"))
MAN = "MANIFEST_e8b.sha256"


def main(outdir):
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
              "cmd": "python3 genesis_twist_v08.py merge twist_v08 " + " ".join(f"shard_{a}_{b}.npz" for a, b in SH) + " && sha256sum twist_v08.bin > ../res/twist_sha.txt"})
    B8 = "beacons_campaign_v08.json"; E = "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "
    J += [{"id": "tw_full", "slots": 1, "deps": ["merge"], "cmd": E + f"python3 twin_v08.py 14000 4 main {B8} ../res/tw_full.json"},
          {"id": "tw_split", "slots": 1, "deps": ["merge"], "cmd": E + f"python3 test_twin_v08.py chain 14000 4 main {B8} ../res/tw_split.json 1500"},
          {"id": "tw_noslot", "slots": 1, "deps": ["merge"], "cmd": E + f"python3 twin_v08.py 14000 4 noslot {B8} ../res/tw_noslot.json"},
          {"id": "tw_prof", "slots": 1, "deps": ["merge"], "cmd": E + f"python3 twin_v08.py 14001 2 main {B8} ../res/tw_prof.json --profile"},
          {"id": "check", "slots": 1, "deps": ["tw_full", "tw_split", "tw_noslot"],
           "cmd": "python3 test_twin_v08.py check ../res/tw_full.json ../res/tw_split.json ../res/tw_noslot.json ../res/check.json"}]
    runner = K0.RUNNER.replace("MANIFEST_p08_phase0.sha256", MAN).replace('cwd="phase0"', 'cwd="build"').replace("/kaggle/working/p08", "/kaggle/working/e8b")
    slug = "teich-v08-e8b-twins"
    d = os.path.join(outdir, slug); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    open(os.path.join(d, slug + ".py"), "w").write(f'B = "{b64}"\nGROUP = "e8b"\nJOBS = {json.dumps(J)}\n' + runner)
    json.dump({"id": f"{K0.USER}/{slug}", "title": slug, "code_file": slug + ".py", "language": "python", "kernel_type": "script",
               "is_private": True, "enable_gpu": False, "enable_tpu": False, "enable_internet": False,
               "dataset_sources": [], "kernel_sources": [], "competition_sources": []}, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    s = {"bundle_sha256": hashlib.sha256(raw).hexdigest(), "manifest": K0.sha(os.path.join(HERE, MAN)), "files": len(FILES), "bundle_bytes": len(raw)}
    json.dump(s, open(os.path.join(outdir, "e8b_summary.json"), "w"), indent=1); print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
