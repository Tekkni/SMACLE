"""Newer versions of listed models (1.1.0, the author, 25 December 2026): "Replace" next to "Add newer version", the old
file deleted only after the new one is completely there, a file name of its own when the maker kept the old one, the
newer version's base model, "Skip this version", and the Type filter. The instance is a temporary folder whose commands run in a local bash,
downloads are real ones from a local web server, Civitai is a fake (nothing here goes to the internet)."""
import builtins
import hashlib
import http.server
import json
import os
import re
import shutil
import subprocess
import threading
import time

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
root = HOME / "instance" / "models"
ck = root / "checkpoints"
sm.MODELS_ROOT, sm.DL_DIR, sm.DL_POLL_SECONDS = str(root), str(HOME / "instance" / "downloads"), 0.2
sm._upload_token_headers = lambda iid: None
sm._model_target = lambda: "7"
sm.get_instances = lambda: []
sm.DL_RETRY_WAITS = (1,)
ran, silent = [], {"rm": False}
BODIES = {}                                  # version id -> what the site sends
sha = lambda data: hashlib.sha256(data).hexdigest()


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = BODIES.get(self.path.split("?")[0].rsplit("/", 1)[-1])
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
threading.Thread(target=server.serve_forever, daemon=True).start()


def local(iid, cmd, timeout=None):
    ran.append(cmd)
    if silent["rm"] and "samefile" in cmd:
        return 255, "ssh: connect to host 1.2.3.4 port 22: Connection timed out"
    cmd = cmd.replace("https://civitai.com/api/download/", "http://127.0.0.1:%d/api/download/" % server.server_port)
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


sm.run_remote = local
VERSIONS = {}                                # version id -> Civitai's version data
MODEL_VERSIONS = {}                          # model id -> its versions, newest first


def fake_web(url, method="GET", token="", follow=True):
    path = url.split("?")[0]
    n = path.rsplit("/", 1)[-1]
    if "/model-versions/" in path and n in VERSIONS:
        return 200, {}, json.dumps(VERSIONS[n]).encode()
    if "/api/v1/models/" in path and n in MODEL_VERSIONS:
        return 200, {}, json.dumps({"modelVersions": MODEL_VERSIONS[n]}).encode()
    return 404, {}, b""


sm._web = fake_web


def file(name, data, ftype="Model", primary=True, fid=1, hashes=True):
    return {"id": fid, "name": name, "type": ftype, "primary": primary, "sizeKB": len(data) / 1024,
            "hashes": {"SHA256": sha(data).upper()} if hashes else {}}


def version(vid, files, base="Illustrious", mtype="Checkpoint", name=None, **more):
    VERSIONS[str(vid)] = dict({"id": vid, "modelId": 9, "baseModel": base, "name": name or "v%d" % vid,
                               "model": {"name": "Demo", "type": mtype}, "files": files}, **more)


def entry(i, vid, name, data, category="StableDiffusion", query="", **more):
    return dict({"id": i, "source": "civitai", "category": category, "filename": name, "size": len(data), "version_id": vid,
                 "model_id": 9, "url": "https://civitai.com/api/download/models/%d%s" % (vid, query), "sha256": sha(data),
                 "base": "Illustrious", "triggers": [], "link": "x", "name": "Demo - v%d" % vid, "selected": True}, **more)


UPDATE = {"version_id": 200, "name": "v200", "base": "Illustrious", "link": "https://civitai.com/models/9?modelVersionId=200"}


def setup(models, sets=None, standard="", **more):
    """A fresh list and an empty instance; the old entry "o" gets the found update."""
    shutil.rmtree(root, ignore_errors=True)
    ck.mkdir(parents=True)
    for m in models:
        if m["id"] == "o":
            m["update"] = dict(UPDATE)
    sm._dl["jobs"].clear()
    sm._dl["present"] = {}
    for name in ("_replace_told", "_replace_offers"):
        getattr(sm, name, set()).clear()
    ran.clear()
    sm.set_settings(models=models, model_sets=sets or [], standard_set=standard, fingerprints={}, check_downloads=False, **more)


def logged(fn, *args):
    """fn(*args) with SMACLE's log kept: (answer or the UiError's text, the lines)."""
    said, orig = [], builtins.print
    builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
    try:
        return fn(*args), said
    except sm.UiError as err:
        return "REFUSED: %s" % err, said
    finally:
        builtins.print = orig


def get(i):
    return next((m for m in sm._models() if m["id"] == i), None)


def download(i, m=None):
    """One download as the queue does it, then the look at the instance that follows it."""
    job = sm._dl["jobs"][i] = {"id": i, "instance": "7", "status": "queued", "done": 0}

    def go():
        sm._download_one(job, m or get(i))
        look()
    return job, logged(go)[1]


def look():
    sm.ui_models_check()
    end = time.time() + 20
    while getattr(sm, "_late_replaces", {}).get("busy") and time.time() < end:
        time.sleep(0.05)


def replace(delete_old, i="o"):
    shown = sm.ui_models_replace_look({"id": i})
    return shown, sm.ui_models_replace({"id": i, "version": shown["version"], "delete_old": delete_old})["id"]


OLD, NEW, VAE = b"old version " * 500, b"new version! " * 500, b"vae" * 300
BODIES["200"] = NEW

# 1. The maker kept the file name: until 1.1.0 the new entry got the same name in the same folder ----------------------
version(100, [file("demo.safetensors", OLD)])
version(200, [file("demo.safetensors", NEW)])
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
msg, _ = logged(sm.ui_models_take_update, {"id": "o"})
added = sm._models()[1]
sm.ui_models_check()
present = added["id"] in sm._dl["present"]["7"]
job, said = download(added["id"])
check(not present, "Add newer version, same file name: the list does not call the new version 'on instance' before it is there")
check(job["status"] == "done" and (ck / added["filename"]).read_bytes() == NEW and (ck / "demo.safetensors").read_bytes() == OLD,
      "and it downloads next to the old file, which is not touched: %s %r" % (job["status"], (job.get("error") or "")[:60]))
check(added["filename"] == "demo_200.safetensors" and "demo_200.safetensors" in msg and "demo.safetensors," in msg,
      "it gets Civitai's version number before the extension, and the message says so: %r" % msg)
version(200, [file("demo_v2.safetensors", NEW)])
setup([entry("o", 100, "demo.safetensors", OLD)])
msg, _ = logged(sm.ui_models_take_update, {"id": "o"})
check([m["filename"] for m in sm._models()] == ["demo.safetensors", "demo_v2.safetensors"] and not get("o")["selected"]
      and "version number" not in msg, "another file name is kept as it is; the old entry stays, unticked")
sm._change_models(lambda ms: ms[0].update(update=dict(UPDATE)))
msg, _ = logged(sm.ui_models_take_update, {"id": "o"})
check(len(sm._models()) == 2 and "already in your list" in msg, "the same newer version is not added twice: %r" % msg)

# 2. "Check for updates" keeps the newer version's base model ---------------------------------------------------------
MODEL_VERSIONS["9"] = [{"id": 200, "name": "v200", "baseModel": "Pony"}, {"id": 100, "baseModel": "Illustrious"}]
setup([entry("o", 100, "demo.safetensors", OLD)])
logged(sm.ui_models_updates)
check(get("o")["update"].get("base") == "Pony", "the found update carries its base model: %r" % get("o")["update"])
check("m.update.base.toLowerCase() !== m.base.toLowerCase()" in sm.UI_PAGE and "another base model" in sm.UI_PAGE,
      "and the yellow line marks another base model")

if not hasattr(sm, "ui_models_replace"):
    check(False, "Replace is not in this version")
    finish()

# 3. The look changes nothing and says what the user gets --------------------------------------------------------------
version(200, [file("demo.safetensors", NEW)], base="Pony")
sets = [{"name": "A", "ids": ["x", "o"]}, {"name": "B", "ids": ["x"]}]
setup([entry("x", 5, "x.safetensors", b"x"), entry("o", 100, "demo.safetensors", OLD), entry("y", 6, "y.safetensors", b"y")], sets, "A")
before = json.dumps(sm.load_settings(), sort_keys=True)
shown = sm.ui_models_replace_look({"id": "o"})
check(json.dumps(sm.load_settings(), sort_keys=True) == before and not ran, "the look changes nothing and does not touch the instance")
check(shown["old"]["file"] == "demo.safetensors" and shown["old"]["size"] == len(OLD) and shown["old"]["base"] == "Illustrious"
      and shown["new"]["file"] == "demo_200.safetensors" and abs(shown["new"]["size"] - len(NEW)) < 2 and shown["new"]["base"] == "Pony"
      and shown["other_base"] and shown["civitai_file"] == "demo.safetensors" and shown["sets"] == ["A"],
      "it shows both names, sizes and base models, the changed file name, and the sets")
msg, _ = logged(sm.ui_models_replace, {"id": "o", "version": 999})
check(msg.startswith("REFUSED") and get("o"), "only the version that was shown can be confirmed: %r" % msg)

# 4. Replace without the tick: same place, ticked, same folder, in every set; nothing downloaded or deleted, ever ------
(ck / "demo.safetensors").write_bytes(OLD)
ran.clear()
answer = sm.ui_models_replace({"id": "o", "version": 200})
new = answer["id"]
check([m["id"] for m in sm._models()] == ["x", new, "y"] and get(new)["selected"] and get(new)["category"] == "StableDiffusion"
      and "replaces" not in get(new), "the new version takes the old one's place, ticked, without anything to delete")
check([s["ids"] for s in sm.load_settings()["model_sets"]] == [["x", new], ["x"]] and sm.load_settings()["standard_set"] == "A",
      "in every set, also the default one, the old entry is replaced by the new one")
check(not ran and not sm._dl["queue"] and "Nothing is downloaded yet" in answer["text"], "nothing is downloaded: %r" % answer["text"])
job, said = download(new)
check(job["status"] == "done" and (ck / "demo.safetensors").read_bytes() == OLD and (ck / "demo_200.safetensors").read_bytes() == NEW,
      "without the tick the old file stays, also after the download")

# 5. With the tick: deleted only after the new file is there, once, one line in the log ---------------------------------
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
_, new = replace(True)
look()
check((ck / "demo.safetensors").exists() and json.loads(sm.SETTINGS_FILE.read_text())["models"][0]["replaces"]
      == [{"category": "StableDiffusion", "filename": "demo.safetensors"}],
      "before the download the old file stays, and what is to be deleted is in settings.json")
job, said = download(new)
lines = [s for s in said if "deleted the old file" in s]
check(job["status"] == "done" and not (ck / "demo.safetensors").exists() and (ck / "demo_200.safetensors").read_bytes() == NEW,
      "after the new file has arrived the old one is deleted")
check(len(lines) == 1 and "demo.safetensors from instance 7" in lines[0] and "replaces" not in get(new), "one line in the log: %r" % lines)
(ck / "demo.safetensors").write_bytes(OLD)
look()
check((ck / "demo.safetensors").exists(), "once: a file with that name put there later is left alone")

# 6. A download that fails, is stopped, or does not pass the check: the old file stays, also at a later look --------------
for what in ("fails", "is stopped", "does not match"):
    setup([entry("o", 100, "demo.safetensors", OLD)])
    (ck / "demo.safetensors").write_bytes(OLD)
    _, new = replace(True)
    if what == "fails":
        BODIES.pop("200")
    if what == "does not match":
        sm.set_settings(check_downloads=True)
        BODIES["200"] = b"damaged"
    if what == "is stopped":
        real_running, stop = sm._start_download, threading.Event()

        def start_then_stop(j, m):
            j["cancel"] = True
            return "STARTED", sm._remote_path(m)
        sm._start_download = start_then_stop
    job, said = download(new)
    if what == "is stopped":
        sm._start_download = real_running
    BODIES["200"] = NEW
    check(job["status"] in ("failed", "cancelled") and (ck / "demo.safetensors").read_bytes() == OLD and get(new).get("replaces")
          and not any("samefile" in c for c in ran), "a download that %s: the old file stays (%s)" % (what, job["status"]))
job, said = download(new)
check(job["status"] == "done" and not (ck / "demo.safetensors").exists() and any("matches Civitai's fingerprint" in s for s in said),
      "with the check on, a good download after that passes it and the old file goes")

# 7. After a restart: the wish comes from settings.json; the new file is compared by its fingerprint first -------------
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
_, new = replace(True)
sm = load()                                                          # SMACLE started again: a new module, the same settings
sm.MODELS_ROOT, sm.DL_DIR, sm.run_remote, sm._web = str(root), str(HOME / "instance" / "downloads"), local, fake_web
sm._upload_token_headers, sm.DL_POLL_SECONDS, sm.DL_RETRY_WAITS = lambda iid: None, 0.2, (1,)
sm._model_target, sm.get_instances = lambda: "7", lambda: []
(ck / "demo_200.safetensors.part").write_bytes(NEW[:100])
logged(look)
check((ck / "demo.safetensors").exists(), "a restart in the middle of the download: the old file stays while the new one is a part")
(ck / "demo_200.safetensors").write_bytes(NEW)                       # the instance finished it by itself
_, said = logged(look)
check(not (ck / "demo.safetensors").exists() and any("deleted the old file" in s for s in said)
      and any("sha256sum" in c for c in ran), "finished without SMACLE: compared with Civitai's fingerprint, then the old one goes")
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
(ck / "demo_200.safetensors").write_bytes(b"something else entirely")
_, new = replace(True)
logged(look)
_, said = logged(look)
check((ck / "demo.safetensors").exists() and (ck / "demo_200.safetensors").exists() and get(new).get("replaces") and not said,
      "another file under the new one's name: nothing is deleted, and the log does not repeat it")
version(200, [file("demo.safetensors", NEW, hashes=False)])
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
(ck / "demo_200.safetensors").write_bytes(b"x" * 9000)
_, new = replace(True)
logged(look)
check((ck / "demo.safetensors").exists() and get(new).get("replaces"), "without a fingerprint the size has to fit, else the old file stays")
job, said = download(new)
check((ck / "demo.safetensors").exists(), "the same when a download finds a file with that name already there")
(ck / "demo_200.safetensors").write_bytes(NEW)
sm.set_settings(check_downloads=True)
job, said = download(new)
check((ck / "demo.safetensors").exists() and any("could not be checked" in s for s in said),
      "with the check on and no fingerprint from Civitai the old file stays, and the log says why")
version(200, [file("demo.safetensors", NEW)])

# 8. The instance does not answer at the delete: tried again at the next look --------------------------------------------
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
_, new = replace(True)
silent["rm"] = True
job, said = download(new)
silent["rm"] = False
check(job["status"] == "done" and (ck / "demo.safetensors").exists() and get(new).get("replaces") and any("tries again" in s for s in said),
      "no answer: the download is still done, the old file stays for now")
logged(look)
check(not (ck / "demo.safetensors").exists() and not get(new).get("replaces"), "the next look deletes it")

# 9. Never a file that is still used -----------------------------------------------------------------------------------
setup([entry("o", 100, "demo.safetensors", OLD), entry("twin", 77, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
_, new = replace(True)
job, said = download(new)
check((ck / "demo.safetensors").exists() and any("another model in your list uses it" in s for s in said) and not get(new).get("replaces"),
      "another list entry uses that path: the old file stays")
setup([entry("o", 100, "demo.safetensors", OLD)])
_, new = replace(True)
sm._change_models(lambda ms: ms[0].update(filename="demo.safetensors"))
(ck / "demo.safetensors").write_bytes(NEW)
job, said = download(new)
check((ck / "demo.safetensors").read_bytes() == NEW, "old and new are the same path: nothing is deleted")
version(200, [file("demo_v2.safetensors", OLD)])                      # the "newer" version holds the very same file
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
sm._remember_fingerprint("7", str(ck / "demo.safetensors"), sha(OLD), len(OLD))
_, new = replace(True)
job, said = download(new)
check((ck / "demo_v2.safetensors").is_symlink() and (ck / "demo_v2.safetensors").read_bytes() == OLD
      and any("a link to it" in s for s in said), "the new file is a link to the old one (the same file): the old one stays")
version(200, [file("demo.safetensors", NEW)])
setup([entry("o", 100, "de mo's $(touch PWNED).safetensors", OLD)])
(ck / "de mo's $(touch PWNED).safetensors").write_bytes(OLD)
_, new = replace(True)
job, said = download(new)
check(job["status"] == "done" and not list(ck.glob("de mo*")) and not os.path.exists("PWNED"), "odd file names are quoted, nothing in one is run")

# 10. An extra file of a version (a VAE next to a checkpoint) never becomes the checkpoint ---------------------------------
version(100, [file("demo.safetensors", OLD), file("nice.safetensors", VAE, "VAE", False, 2)])
for label, m in (("by its file number", entry("o", 100, "nice.safetensors", VAE, "VAE", "?fileId=2")),
                 ("by its fingerprint (added from the instance)", entry("o", 100, "renamed.safetensors", VAE, "VAE")),
                 ("while the list still calls it a checkpoint", entry("o", 100, "nice.safetensors", VAE, "StableDiffusion", "?fileId=2")),
                 ("when Civitai cannot say which file it is", entry("o", 555, "nice.safetensors", VAE, "VAE"))):
    setup([m])
    msg, _ = logged(sm.ui_models_replace_look, {"id": "o"})
    again, _ = logged(sm.ui_models_replace, {"id": "o", "version": 200, "delete_old": True})
    check("extra file" in str(msg) and str(again).startswith("REFUSED") and get("o"), "a VAE of a checkpoint version, %s: refused" % label)
version(100, [file("demo.safetensors", OLD), file("flux-vae.safetensors", VAE, "Model", False, 2)])
setup([entry("o", 100, "flux-vae.safetensors", VAE, "StableDiffusion", "?fileId=2")])
check("extra file" in str(logged(sm.ui_models_replace_look, {"id": "o"})[0]), "also when its maker filed it as an ordinary model file")
version(100, [file("demo.safetensors", OLD), file("demo_fp16.safetensors", b"f" * 5000, "Pruned Model", False, 2)])
setup([entry("o", 100, "demo_fp16.safetensors", b"f" * 5000, "StableDiffusion", "?fileId=2")])
shown = sm.ui_models_replace_look({"id": "o"})
check(shown["kind_warning"] is None and not shown["other_base"], "a smaller edition of the same model can be replaced, without a warning")
version(100, [file("demo.safetensors", OLD)])
setup([entry("o", 100, "demo.safetensors", OLD, "TextEncoders")])      # Civitai calls a text encoder "Checkpoint"
check("StableDiffusion" in (sm.ui_models_replace_look({"id": "o"})["kind_warning"] or ""), "a text encoder that is the version's main file: a warning")
setup([entry("o", 100, "demo.safetensors", OLD, size=len(NEW) * 5)])
check("smaller" in (sm.ui_models_replace_look({"id": "o"})["kind_warning"] or ""), "a very different size: a warning")
setup([entry("o", 100, "demo.gguf", OLD)])
check(".gguf" in (sm.ui_models_replace_look({"id": "o"})["kind_warning"] or ""), "another file format: a warning")
version(200, [file("demo.safetensors", NEW)], mtype="LORA")
version(100, [file("demo.safetensors", OLD)], mtype="LORA")
setup([entry("o", 100, "demo.safetensors", OLD, "LyCORIS")])
check(sm.ui_models_replace_look({"id": "o"})["kind_warning"] is None, "LyCORIS and LoRA are the same kind")
_, new = replace(True)
(root / "loras").mkdir()
(root / "loras" / "demo.safetensors").write_bytes(OLD)
real_place = sm.place_model
sm.place_model = lambda m, iid: sm._change_models(lambda ms: ms[0].update(category="VAE"))
job, said = download(new)
sm.place_model = real_place
check((root / "loras" / "demo.safetensors").exists() and any("another kind of file" in s for s in said),
      "the new file turns out to be another kind after the download: the old one stays")
version(200, [file("demo.safetensors", NEW)])
version(100, [file("demo.safetensors", OLD)])

# 11. While the old entry is downloading or waiting: blocked; twice in a row; changing one's mind ---------------------------
for status in ("queued", "downloading"):
    setup([entry("o", 100, "demo.safetensors", OLD)])
    sm.ui_models_replace_look({"id": "o"})
    sm._dl["jobs"]["o"] = {"id": "o", "instance": "8", "status": status, "done": 0}
    a, _ = logged(sm.ui_models_replace_look, {"id": "o"})
    b, _ = logged(sm.ui_models_replace, {"id": "o", "version": 200})
    check(str(a).startswith("REFUSED") and str(b).startswith("REFUSED") and get("o"), "Replace is blocked while the old one is %s" % status)
sm._dl["jobs"].clear()
version(300, [file("demo.safetensors", b"third" * 900)])
BODIES["300"] = b"third" * 900
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
_, new = replace(True)
sm._change_models(lambda ms: ms[0].update(update=dict(UPDATE, version_id=300, link="https://civitai.com/models/9?modelVersionId=300")))
shown, third = replace(False, new)
check(shown["new"]["file"] == "demo_300.safetensors" and shown["waiting"] == ["demo.safetensors"] and get(third)["replaces"]
      == [{"category": "StableDiffusion", "filename": "demo.safetensors"}],
      "replaced again before its download: the first old file still goes, the name is again one of its own")
job, said = download(third)
check(job["status"] == "done" and not (ck / "demo.safetensors").exists(), "and it goes when that version arrives")
setup([entry("o", 100, "demo_100.safetensors", OLD)])
check(sm.ui_models_replace_look({"id": "o"})["new"]["file"] == "demo_200.safetensors",
      "an old entry with a number: the plain name is not used again (an older file may still have it)")
setup([entry("o", 100, "demo.safetensors", OLD)])
(ck / "demo.safetensors").write_bytes(OLD)
_, new = replace(True)
sm.ui_models_replace_keep({"id": new})
job, said = download(new)
check((ck / "demo.safetensors").exists() and "replaces" not in get(new), "'Keep the old file' takes the wish back")
setup([entry("o", 100, "demo.safetensors", OLD), entry("n", 200, "demo_b.safetensors", NEW)])
check("already in your list" in str(logged(sm.ui_models_replace_look, {"id": "o"})[0]), "a newer version that is in the list already: Replace says so")
server.shutdown()

# 12. "Skip this version": a newer version for another purpose (a Turbo, another format) is dismissed for one entry -------------
V = lambda n, name, base="Illustrious": {"id": n, "name": name, "baseModel": base}
TURBO, V2, OWN, OLDER = V(300, "v3 Turbo", "Turbo"), V(200, "v2"), V(100, "v1"), V(50, "v0")


def civitai(*versions):
    MODEL_VERSIONS["9"] = list(versions)


def update_of(i="o"):
    return (get(i).get("update") or {}).get("version_id")


def checked():
    return logged(sm.ui_models_updates)[0]


def skip(i="o"):
    return logged(sm.ui_models_skip_update, {"id": i, "version": update_of(i)})[0]


def listed(*more, **keys):
    setup([entry("o", 100, "demo.safetensors", OLD, **keys)] + list(more))
    sm._change_models(lambda ms: ms[0].pop("update"))


civitai(TURBO, V2, OWN, OLDER)
listed()
checked()
check(update_of() == 300, "nothing skipped: the first version in Civitai's list decides, as before")
if not hasattr(sm, "ui_models_skip_update"):
    check(False, "Skip is not in this version")
    finish()
msg = skip()
check(get("o")["skipped"] == [{"version_id": 300, "name": "v3 Turbo"}] and update_of() == 200 and "v2" in msg and "v3 Turbo" in msg,
      "the Turbo is skipped, and the ordinary newer version below it shows at once: %r" % msg)
checked()
check(update_of() == 200, "a check for updates does not bring the skipped one back")
msg = skip()
check(update_of() is None and [x["version_id"] for x in get("o")["skipped"]] == [300, 200] and "will still" in msg,
      "that one skipped too: no notice, and never the version below the entry's own: %r" % msg)
msg = checked()
check(update_of() is None and "all are the newest" not in msg and "skipped" in msg, "the check says it leaves out what you skipped: %r" % msg)
civitai(V(400, "v4"), TURBO, V2, OWN, OLDER)
checked()
check(update_of() == 400, "a later new version still shows")
msg, _ = logged(sm.ui_models_skip_update, {"id": "o", "version": 300})
check(msg.startswith("REFUSED") and update_of() == 400 and len(get("o")["skipped"]) == 2, "only the version that is shown can be skipped: %r" % msg)

# the version below a skipped one decides
civitai(TURBO, OWN, V2, OLDER)
listed()
checked()
skip()
check(update_of() is None, "below the skipped one comes the entry's own version: no notice")
civitai(TURBO, V2, V(150, "v1.5"), OWN)
listed(entry("n", 200, "demo_v2.safetensors", NEW))
checked()
skip()
check(update_of() is None and "skipped" not in get("n"), "below it comes a version that is in the list already: no notice; the skip is for one entry only")
civitai(TURBO, V2, OLDER)
listed()
checked()
first = update_of()
skip()
checked()
check(first == 300 and update_of() is None, "the entry's own version is not in Civitai's list: the first one shows as before, skipped it is only hidden")

# Civitai silent, or answering with nonsense
civitai(TURBO, V2, OWN)
real_web = sm._web


def unreachable(*a, **k):
    raise sm.UiError("Could not reach civitai.com")


for what, web_now in (("cannot be reached", unreachable), ("answers with an error", lambda *a, **k: (503, {}, b"")),
                      ("answers with nonsense", lambda *a, **k: (200, {}, b"<html>")), ("answers with a list", lambda *a, **k: (200, {}, b"[1]"))):
    listed()
    checked()
    sm._web = web_now
    msg = skip()
    kept = update_of() is None and [x["version_id"] for x in get("o")["skipped"]] == [300]
    back, _ = logged(sm.ui_models_unskip, {"id": "o"})
    sm._web = real_web
    check(kept and "Check for updates" in msg and "skipped" not in get("o") and "Check for updates" in back,
          "Civitai %s: the skip counts and the notice is gone; taking it back works too: %r" % (what, msg))

# a click on Skip while a check for updates is running
listed()
checked()
again = []


def skip_meanwhile(url, *a, **k):
    if not again and "/api/v1/models/" in url:
        again.append(1)
        sm.ui_models_skip_update({"id": "o", "version": 300})
    return fake_web(url, *a, **k)


sm._web = skip_meanwhile
checked()
sm._web = real_web
check(again and update_of() == 200, "skipped while a check was running: the check does not bring it back (%s)" % update_of())

# the way back
msg, _ = logged(sm.ui_models_unskip, {"id": "o"})
check("skipped" not in get("o") and update_of() == 300, "Show again forgets the skips and brings the notice back: %r" % msg)
msg, _ = logged(sm.ui_models_unskip, {"id": "o"})
check(msg.startswith("REFUSED"), "nothing skipped: Show again says so")

# the skips go along to the newer version
for how in ("Replace", "Add newer version"):
    version(200, [file("demo_v2.safetensors", NEW)])
    listed()
    checked()
    skip()
    if how == "Replace":
        _, new = replace(False)
    else:
        logged(sm.ui_models_take_update, {"id": "o"})
        new = sm._models()[1]["id"]
        get_old = get("o").get("skipped")
    checked()
    check([x["version_id"] for x in get(new).get("skipped") or []] == [300] and update_of(new) is None
          and (how == "Replace" or get_old == [{"version_id": 300, "name": "v3 Turbo"}] and update_of("o") is None),
          "%s: the skipped Turbo does not come back on the newer version" % how)
sm._change_models(lambda ms: ms[1]["skipped"].append({"version_id": 1, "name": "x"}))
check(len(get("o")["skipped"]) == 1, "the two entries keep their own skips from then on")
check("300" not in sm.models_export_text() and "Turbo" not in sm.models_export_text(), "the exported list has no skips (its format is as before)")
listed(skipped=[{"version_id": 300, "name": "v3 Turbo"}])
version(100, [file("demo.safetensors", OLD)])
logged(sm.ui_models_import, {"text": sm.models_export_text()})
check(len(sm._models()) == 1 and get("o").get("skipped"), "importing that list on the same PC leaves the skips as they are")
check(all(x in sm.UI_ACTIONS for x in ("models-skip-update", "models-unskip")) and "Skip this version" in sm.UI_PAGE
      and "esc(v.name)" in sm.UI_PAGE, "the screen has the button and the way back, names escaped")

# 12b. "Skip all": the whole row of newer versions in one click (the author, with real Civitai: six skips in a row for one model) --
VERSIONS["100"]["files"] = [file("demo.safetensors", OLD)]
SIX = [V(600 - n, "x%d" % n) for n in range(6)]
civitai(*SIX, OWN, OLDER)
listed()
checked()
check((get("o")["update"] or {}).get("pending") == 6, "the notice carries how many versions Skip would show one by one: %r" % get("o")["update"])
check("models-skip-all" in sm.UI_ACTIONS and "mSkipAll(" in sm.UI_PAGE, "the screen has a Skip all button with its action")
if hasattr(sm, "ui_models_skip_all"):
    def skip_all(i="o"):
        return logged(sm.ui_models_skip_all, {"id": i, "version": update_of(i)})[0]

    def skipped(i="o"):
        return [x["version_id"] for x in get(i).get("skipped") or []]

    def one_by_one():
        while update_of():
            skip()
        return skipped()

    looks = []
    sm._web = lambda url, *a, **k: looks.append(url) or fake_web(url, *a, **k)
    msg = skip_all()
    sm._web = real_web
    check(skipped() == [600, 599, 598, 597, 596, 595] and update_of() is None and "6 versions" in msg and get("o")["skipped"][0] == {"version_id": 600, "name": "x0"},
          "one click skips all six, not the entry's own or older: %r" % msg)
    check(len(looks) == 1, "with one look at Civitai: %r" % looks)
    checked()
    check(update_of() is None, "a check for updates does not bring them back")
    civitai(V(700, "new"), *SIX, OWN, OLDER)
    checked()
    check(update_of() == 700 and get("o")["update"]["pending"] == 1, "a new version above them shows, as the only one")
    logged(sm.ui_models_unskip, {"id": "o"})
    check(not skipped() and update_of() == 700 and get("o")["update"]["pending"] == 7, "Show again takes all of them back")

    for what, order, more in (("own version", [TURBO, V2, V(150, "v1.5"), OWN, OLDER], []),
                              ("a version in the list already", [TURBO, V2, V(150, "v1.5"), OWN], [entry("n", 150, "n.safetensors", NEW)]),
                              ("own version not in Civitai's list", [TURBO, V2, OLDER], [])):
        civitai(*order)
        listed(*[dict(m) for m in more])
        checked()
        count, slow = get("o")["update"]["pending"], one_by_one()
        listed(*[dict(m) for m in more])
        checked()
        skip_all()
        check(skipped() == slow and count == len(slow) and update_of() is None and all("skipped" not in m for m in sm._models()[1:]),
              "%s: Skip all does what Skip does one by one: %r" % (what, slow))
    civitai(TURBO, V2, V(150, "v1.5"), OWN)
    listed()
    checked()
    skip()
    check(get("o")["update"]["pending"] == 2, "after one Skip the number is what is left")
    skip_all()
    check(skipped() == [300, 200, 150], "Skip all after a Skip adds the rest, none twice: %r" % skipped())

    for what, web_now in (("cannot be reached", unreachable), ("answers with nonsense", lambda *a, **k: (200, {}, b"[1]"))):
        listed()
        checked()
        sm._web = web_now
        msg = skip_all()
        sm._web = real_web
        check(skipped() == [300] and update_of() is None and "Check for updates" in msg, "Civitai %s: only the version shown is skipped, and it says so: %r" % (what, msg))
    listed()
    checked()
    msg = logged(sm.ui_models_skip_all, {"id": "o", "version": 999})[0]
    check(msg.startswith("REFUSED") and not skipped() and update_of() == 300, "a page that shows an older notice: nothing is skipped")
    sm._change_models(lambda ms: ms[0]["update"].pop("pending"))
    skip_all()
    check(skipped() == [300, 200, 150], "a notice kept from before the number was there works too")
    civitai(OWN)
    listed()
    sm._change_models(lambda ms: ms[0].update(update=dict(UPDATE)))
    msg = skip_all()
    check(not skipped() and update_of() is None and "no newer version" in msg, "Civitai took the newer version away: the notice goes, nothing to skip: %r" % msg)

# 13. The screen: the page's own functions in node ------------------------------------------------------------------------
check(all(x in sm.UI_ACTIONS for x in ("models-replace-look", "models-replace", "models-replace-keep")), "the buttons have their actions")
page = sm.UI_PAGE
check('id="m-type"' in page and '<input type="checkbox" id="m-rep-del">' in page and "autofocus onclick=\"mReplaceClose()\"" in page,
      "the page has the Type filter, and the tick to delete is off each time the dialog opens")
node = shutil.which("node")
if not node:
    print("     (skipped: node is not installed here, so the page's script was not run)")
else:
    script = page.split("<script>")[1].split("</script>")[0]
    js = HOME / "page.js"
    js.write_text(script, encoding="utf-8")
    r = subprocess.run([node, "--check", str(js)], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, "node --check accepts the main screen's script: %s" % r.stderr[-300:])
    part = script[script.index("function mSelectAll(on) {"):script.index("function mSetSave()")]
    harness = r"""
const sel = { value: "", innerHTML: "" }, sent = [];
const document = { getElementById: () => sel };
const esc = s => String(s).replace(/</g, "&lt;");
let mEdit = null, mFilter = "all";
const act = (n, b) => { sent.push([n, b]); return Promise.resolve(); }, loadModels = () => {}, mSource = () => "";
const M = (id, category, source, status) => ({ id, category, source, status, name: id });
let mState = { categories: ["StableDiffusion", "Lora", "VAE", "ESRGAN"],
  models: [M("a", "Lora", "civitai", "-"), M("b", "StableDiffusion", "civitai", "-"), M("c", "Lora", "hf", "-"), M("d", "Odd", "hf", "-")] };
""" + part + r"""
const ids = () => mState.models.filter(m => mFound(m, mWords())).map(m => m.id).join("");
const out = [];
mTypeList(mState); out.push((sel.innerHTML.match(/value="[^"]*"/g) || []).join(" "));
mTypeSet("Lora"); mTypeList(mState); out.push(ids(), sel.value);
mFromSet("hf"); out.push(ids()); mSearch = "zzz"; out.push(ids()); mSearch = ""; mFromSet("all");
mSelectAll(true); mSelectAll(false); out.push(JSON.stringify(sent));
mEdit = { ids: new Set(["b"]) }; mSelectAll(true); out.push([...mEdit.ids].join("")); mSelectAll(false); out.push([...mEdit.ids].join("")); mEdit = null;
mState.models = mState.models.filter(m => m.category !== "Lora"); mTypeList(mState); out.push(mType + ids());
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, "-e", harness], capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout) if r.returncode == 0 else [r.stderr[-400:]] + [""] * 8
    check(out[0] == 'value="all" value="StableDiffusion" value="Lora" value="Odd"', "Type offers all types and only those in the list: %s" % out[0])
    check(out[1:5] == ["ac", "Lora", "c", ""], "it shows that type, together with From and the search: %r" % out[1:5])
    check(out[5] == '[["models-select-all",{"selected":true,"ids":["a","c"]}],["models-select-all",{"selected":false,"ids":["a","c"]}]]',
          "Select all and Deselect all work on what is shown: %s" % out[5])
    check(out[6:8] == ["bac", "b"], "also while a set is being changed: %r" % out[6:8])
    check(out[8] == "allbd", "when no model of that type is left, the whole list is shown again: %r" % out[8])
if node and "function mSkippedText(" in script:
    lines = script[script.index("function mSkippedText("):script.index("// Skip this version (1.1.0)")]
    harness = r"""
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
""" + lines + r"""
const names = l => l.map(name => ({ name })), M = u => ({ id: "a1", update: u });
console.log(JSON.stringify([mSkippedText(names(["a", "<b>", "c", "d"])), mSkippedText(names(["a", "<b>", "c", "d", '" onx="1'])),
  mSkipAllButton(M({ pending: 6 })), mSkipAllButton(M({ pending: 1 })), mSkipAllButton(M({}))]));
"""
    r = subprocess.run([node, "-e", harness], capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout) if r.returncode == 0 else [r.stderr[-400:]] + [""] * 4
    check(out[0] == "a, &lt;b&gt;, c, d", "four skipped names are all shown, escaped: %s" % out[0])
    check(out[1] == '<span title="a, &lt;b&gt;, c, d, &quot; onx=&quot;1">a, &lt;b&gt;, c and 2 more</span>',
          "more than four: the first three and how many more, the whole list on hover, escaped: %s" % out[1])
    check(">Skip all (6)</button>" in out[2] and out[3] == "" and ">Skip all</button>" in out[4],
          "Skip all shows the number, is not there for one version, and is plain on an older notice: %r" % out[2:])
elif node:
    check(False, "the short Skipped line is not in this version")
check("mType" in page and "smacle-model-type" not in page and not re.search(r"localStorage[^;]*mType", page), "the choice is not remembered")
finish()
