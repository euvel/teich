"""v0.8 build E6: the Body8 tests on Kaggle (full day). Writes the kernel dir; pushes NOTHING.
    python3 make_kernel_e6.py OUTDIR
Jobs: test_genome_v08.py 3000 86400 (T6a N0, T6b determinism, T6c word rates vs exact lengths over a full day of all
particles, T6d settling) and time_body8.py (creature mode: one full day, seconds and settling). Exit codes are strict.
"""
import base64
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase0"))
import make_kernels_p08 as K0  # noqa: E402

FILES = ["genome_v08.py", "test_genome_v08.py", "time_body8.py", "make_kernel_e6.py", "genome_v04.py", "geometry_v04.bin",
         "geometry_v04.json", "handle_mp.py", "vocab_v04.json", "genesis_twist_v08.py", "recenter_mp_v08.py", "body_pants.py",
         "surface.py", "mind4.py"]
SHARDS = [(0, 11), (11, 21), (21, 31), (31, 41)]
MAN = "MANIFEST_e6.sha256"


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
    # the table is REGENERATED here; genome_v08 refuses to build a body unless its sha256 equals the pinned one
    J = [{"id": f"shard_{a}_{b}", "slots": 1, "deps": [], "cmd": f"python3 genesis_twist_v08.py shard {a} {b} shard_{a}_{b}.npz"}
         for a, b in SHARDS]
    J.append({"id": "merge", "slots": 1, "deps": [j["id"] for j in J],
              "cmd": "python3 genesis_twist_v08.py merge twist_v08 " + " ".join(f"shard_{a}_{b}.npz" for a, b in SHARDS)
                     + " && sha256sum twist_v08.bin > ../res/twist_sha.txt"})
    J.append({"id": "t6", "slots": 2, "deps": ["merge"], "cmd": "python3 test_genome_v08.py 3000 86400 ../res/t6.json"})
    J.append({"id": "timing", "slots": 1, "deps": ["merge"], "cmd": "python3 time_body8.py ../res/timing.json"})
    runner = K0.RUNNER.replace("MANIFEST_p08_phase0.sha256", MAN).replace('cwd="phase0"', 'cwd="build"').replace("/kaggle/working/p08", "/kaggle/working/e6")
    slug = "teich-v08-e6-body"
    d = os.path.join(outdir, slug); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    open(os.path.join(d, slug + ".py"), "w").write(f'B = "{b64}"\nGROUP = "e6"\nJOBS = {json.dumps(J)}\n' + runner)
    json.dump({"id": f"{K0.USER}/{slug}", "title": slug, "code_file": slug + ".py", "language": "python", "kernel_type": "script",
               "is_private": True, "enable_gpu": False, "enable_tpu": False, "enable_internet": False,
               "dataset_sources": [], "kernel_sources": [], "competition_sources": []}, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    s = {"bundle_sha256": hashlib.sha256(raw).hexdigest(), "manifest": K0.sha(os.path.join(HERE, MAN)), "jobs": [j["id"] for j in J]}
    json.dump(s, open(os.path.join(outdir, "e6_summary.json"), "w"), indent=1); print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
