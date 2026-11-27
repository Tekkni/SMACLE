"""Fingerprints before a download (0.72.0): Civitai's own SHA256 of a model is compared with what is already on the
instance, instead of only the file name. The instance is a temporary folder whose commands run in a local bash;
Civitai is a fake (nothing here goes to the internet)."""
import hashlib
import subprocess

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
root = HOME / "instance" / "models"
(root / "checkpoints").mkdir(parents=True)
sm.MODELS_ROOT = str(root)
ran = []


def local(iid, cmd, timeout=None):
    ran.append(cmd)
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True)
    return r.returncode, r.stdout


sm.run_remote = local
sm._upload_token_headers = lambda iid: None
web = []
version_files = {}


def fake_web(url, method="GET", token="", follow=True):
    web.append((url, token))
    version = url.rsplit("/", 1)[-1]
    if "/model-versions/" in url and version in version_files:
        files = [{"name": n, "hashes": {"SHA256": h.upper()}} for n, h in version_files[version]]
        return 200, {}, sm.json.dumps({"files": files}).encode()
    return 404, {}, b""


sm._web = fake_web
sha = lambda data: hashlib.sha256(data).hexdigest()
A, B = b"model A " * 1000, b"model B " * 1000


def model(name, data=None, sha256=None, version=None, source="civitai"):
    return {"id": name, "source": source, "category": "StableDiffusion", "filename": name, "size": len(data or b""),
            "url": "https://civitai.red/api/download/models/%s" % (version or 1), "version_id": version,
            "sha256": sha256, "link": "x", "name": name}


def start(m):
    sm.set_settings(models=[m])
    job = {"id": "j" + m["id"].replace(".", ""), "instance": "7"}
    return sm._start_download(job, m), job


def hashed():
    return sum("sha256sum" in c for c in ran)


# 1. the same file already there under this name: checked once by fingerprint, not downloaded again
(root / "checkpoints" / "same.safetensors").write_bytes(A)
ran.clear()
outcome, job = start(model("same.safetensors", A, sha(A)))
check(outcome[0] == "ALREADY" and hashed() == 1 and not any("SMACLE_FETCH_EOF" in c for c in ran),
      "the same file under the same name: read once, then not downloaded again (%s)" % outcome[0])
ran.clear()
outcome, job = start(model("same.safetensors", A, sha(A)))
check(outcome[0] == "ALREADY" and hashed() == 0, "the second time its fingerprint is remembered: not read again")

# 2. another file under the same name (a newer version): left alone, nothing downloaded, a clear message
(root / "checkpoints" / "clash.safetensors").write_bytes(B)
ran.clear()
outcome, job = start(model("clash.safetensors", A, sha(A)))
check(outcome[0] == "DIFFERENT" and (root / "checkpoints" / "clash.safetensors").read_bytes() == B
      and not any("SMACLE_FETCH_EOF" in c for c in ran),
      "another file under the same name is left alone and nothing is downloaded (%s)" % outcome[0])
job = {"id": "jx", "instance": "7"}
real_start = sm._start_download
sm._start_download = lambda j, m: ("DIFFERENT", "t")
sm._download_one(job, model("clash.safetensors", A, sha(A)))
sm._start_download = real_start
check(job["status"] == "failed" and "Delete on instance" in job["error"],
      "the list says what to do about it: %r" % job.get("error"))

# 3. the same file already there under another name (known fingerprint): a link instead of a download
sm._remember_fingerprint("7", str(root / "checkpoints" / "same.safetensors"), sha(A), len(A))
ran.clear()
outcome, job = start(model("renamed.safetensors", A, sha(A)))
link = root / "checkpoints" / "renamed.safetensors"
check(outcome[0] == "ALREADY" and link.is_symlink() and link.read_bytes() == A and hashed() == 0,
      "the same file under another name: linked under the new name, not downloaded or read again")

# 4. an older list entry without a SHA256: asked once from Civitai's version data, without the token, then kept
version_files["555"] = [("old.safetensors", sha(A))]
(root / "checkpoints" / "old.safetensors").write_bytes(A)
(HOME / ".smacle" / "civitai_token.txt").write_text("CIVITAI-TOKEN")
web.clear()
outcome, job = start(model("old.safetensors", A, None, version=555))
kept = sm._models()[0].get("sha256")
check(outcome[0] == "ALREADY" and kept == sha(A) and web and all(not t for _u, t in web),
      "an older entry gets Civitai's SHA256 once (no token sent) and keeps it: %s %r" % (outcome[0], web))
(HOME / ".smacle" / "civitai_token.txt").unlink()

# 5. no SHA256 to compare with (Hugging Face, other links): the name decides, as before, and the log says so
(root / "checkpoints" / "hf.safetensors").write_bytes(B)
ran.clear()
job = {"id": "jhf", "instance": "7", "status": "queued", "done": 0}
said = []
import builtins  # noqa: E402
orig = builtins.print
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
sm._download_one(job, model("hf.safetensors", B, None, source="hf"))
builtins.print = orig
check(job["status"] == "done" and hashed() == 0 and any("same name" in s and "not compared" in s for s in said),
      "without a SHA256 the name decides, and the log says the file was not compared: %r" % said[-1:])

# 6. auto-identify keeps the fingerprints it reads, so a later download does not read the file again
check(sm._fingerprints("7").get(str(root / "checkpoints" / "same.safetensors"), [None])[0] == sha(A),
      "fingerprints are remembered per instance and path")

# 7. a model added from a Civitai link keeps Civitai's SHA256 of its file
version_files["777"] = [("added.safetensors", sha(B))]
real_web = sm._web


def version_web(url, method="GET", token="", follow=True):
    if url.endswith("/model-versions/777"):
        return 200, {}, sm.json.dumps({"modelId": 9, "baseModel": "Anima", "name": "v", "model": {"name": "m", "type": "Checkpoint"},
                                       "files": [{"name": "added.safetensors", "primary": True, "sizeKB": 1,
                                                  "hashes": {"SHA256": sha(B).upper()}}]}).encode()
    return 404, {}, b""


sm._web = version_web
entry = sm.resolve_model("https://civitai.red/models/9?modelVersionId=777")
sm._web = real_web
check(entry.get("sha256") == sha(B), "a model added from a Civitai link keeps Civitai's SHA256 of its file")

# 0.74.0: the template's sample models are removed only when the tick box is on, never one from your own list
ck = root / "checkpoints"
store = HOME / "image-store"
store.mkdir()
(store / "v1-5-pruned-emaonly-fp16.safetensors").write_bytes(b"sd15")
(ck / "v1-5-pruned-emaonly-fp16.safetensors").symlink_to(store / "v1-5-pruned-emaonly-fp16.safetensors")
(ck / "sd_xl_turbo_1.0_fp16.safetensors").write_bytes(b"T" * 5000)
sm.set_settings(models=[], remove_samples=False)
check("SAMPLE" not in sm.vast_prepare_script() and (ck / "sd_xl_turbo_1.0_fp16.safetensors").exists(),
      "the tick box is off by default: nothing is removed")
sm.set_settings(models=[model("sd_xl_turbo_1.0_fp16.safetensors", b"T")], remove_samples=True)
code, out = local("7", sm.samples_script())
kept = (ck / "sd_xl_turbo_1.0_fp16.safetensors").exists()
check(kept and not (ck / "v1-5-pruned-emaonly-fp16.safetensors").exists()
      and (store / "v1-5-pruned-emaonly-fp16.safetensors").exists() and "SAMPLELINK" in out,
      "a sample that is in your own list stays; the SD 1.5 link goes, the file it points at is not touched")
sm.set_settings(models=[])
code, out = local("7", sm.samples_script())
said = []
orig = builtins.print
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
sm._vast_prepare_report("7", out)
builtins.print = orig
check(not (ck / "sd_xl_turbo_1.0_fp16.safetensors").exists() and any("sd_xl_turbo" in x and "freed" in x for x in said),
      "with the tick box on, SDXL Turbo is removed and the log says how much was freed: %r" % said)
finish()
