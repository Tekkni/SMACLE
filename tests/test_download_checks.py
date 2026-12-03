"""What a download did on the way, and an optional check afterwards (0.83.0, the author, 3 December 2026: "a short
pause, then it went on" could not be traced afterwards). Whole downloads, end to end: the instance is a temporary
folder whose commands run in a local bash, the website is a local web server (nothing here goes to the internet),
and the real downloader (FETCH_PY) runs as it does on the instance."""
import builtins
import hashlib
import http.server
import os
import re
import subprocess
import threading

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
root = HOME / "instance" / "models"
sm.MODELS_ROOT = str(root)
sm.DL_DIR = str(HOME / "instance" / "downloads")
sm.DL_POLL_SECONDS = 0.3
sm._upload_token_headers = lambda iid: None
sm.place_model = lambda m, iid: None
sm._web = lambda *a, **k: (404, {}, b"")
ran = []


def local(iid, cmd, timeout=None):
    ran.append(cmd)
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


sm.run_remote = local
BODY = os.urandom(3 << 20)
OTHER = os.urandom(1000)
sha = lambda data: hashlib.sha256(data).hexdigest()


class Site(http.server.BaseHTTPRequestHandler):
    parts = True        # False: a part is answered with the whole file (0.82.2's case)
    ranges = True       # False: no parts at all, not even for the size question
    cut = False         # True: the first part after the size question stops halfway, once

    def log_message(self, *a):
        pass

    def do_GET(self):
        m = re.match(r"bytes=(\d+)-(\d+)", self.headers.get("Range", ""))
        probe = m and m.group(1, 2) == ("0", "0")
        if m and Site.ranges and (Site.parts or probe):
            a, b = int(m.group(1)), min(int(m.group(2)), len(BODY) - 1)
            data = BODY[a:b + 1]
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (a, b, len(BODY)))
        else:
            data = BODY
            self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if Site.cut and m and not probe:
            Site.cut = False
            data = data[:len(data) // 2]        # the server stops sending halfway; the connection closes
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d/api/download/models/1" % server.server_port


def download(name, sha256=None, source="civitai", parts=True, ranges=True, cut=False):
    """One whole download; returns (job, the lines SMACLE printed, the file on the instance or None)."""
    Site.parts, Site.ranges, Site.cut = parts, ranges, cut
    m = {"id": name, "source": source, "category": "StableDiffusion", "filename": name + ".safetensors",
         "size": len(BODY), "url": URL, "sha256": sha256, "version_id": None, "link": "x", "name": name}
    sm.set_settings(models=[m])
    job = {"id": "j" + name, "instance": "7", "status": "queued", "done": 0}
    said, orig = [], builtins.print
    builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
    ran.clear()
    try:
        sm._download_one(job, m)
    finally:
        builtins.print = orig
    target = root / "checkpoints" / (name + ".safetensors")
    return job, said, target.read_bytes() if target.exists() else None


notes = lambda said: [s for s in said if "Models: " in s and ("part" in s or "server" in s)]

# 1. A part that stops halfway is picked up again where it stopped, and the log says so (with the time), twice:
#    when it stopped, and when that part was complete. No link in those lines (storage links are signed).
job, said, data = download("cut", cut=True)
told = notes(said)
check(job["status"] == "done" and data == BODY, "a part that stopped halfway was picked up again: the file is whole")
check(any(re.search(r"^\[\d\d:\d\d:\d\d\] Models: cut\.safetensors: part \d of 4 stopped \(.+; the download stood at \d+%\); "
                    r"picking it up again where it stopped\.$", s) for s in told),
      "the log says which part stopped, why, and how far the download was: %r" % told)
check(any(re.search(r"part \d of 4 is complete, after picking it up again 1 time\(s\)", s) for s in told),
      "and that the part was complete after picking it up again")
check(told and not any("http" in s or "127.0.0.1" in s for s in told), "no link in these lines")
check(len([s for s in told if "stopped" in s]) == 1, "each note is in the log once, not at every look: %r" % told)

# 1b. The same job started again (Civitai refused a version and another one is tried): its notes are not skipped
job = {"id": "jagain", "instance": "7", "status": "queued", "done": 0, "notes_seen": 5}
Site.parts, Site.ranges, Site.cut = True, True, True
again = {"id": "again", "source": "civitai", "category": "StableDiffusion", "filename": "again.safetensors", "size": len(BODY),
         "url": URL, "sha256": None, "version_id": None, "link": "x", "name": "again"}
sm.set_settings(models=[again])
said, orig = [], builtins.print
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    sm._download_one(job, again)
finally:
    builtins.print = orig
check(any("again.safetensors: part" in s and "stopped" in s for s in said),
      "a job that starts again prints the notes of its new download too")

# 2. An ordinary download in parts notes nothing; nothing is checked afterwards while the switch is off (the default)
job, said, data = download("plain", sha256=sha(BODY))
check(job["status"] == "done" and data == BODY and notes(said) == [], "an ordinary download: no notes in the log")
check(sm.check_downloads_wanted() is False and not any("sha256sum" in c for c in ran),
      "the check afterwards is off by default: the file is not read again")

# 3. 0.82.2's fall-back to one go, and a server without parts at all, each named in the log
job, said, data = download("whole", parts=False)
check(job["status"] == "done" and data == BODY and any("sent the whole file instead of a part" in s and "from the start" in s
                                                       for s in notes(said)),
      "a server that sends the whole file instead of a part: the log says it went on in one go, from the start")
job, said, data = download("noparts", ranges=False)
check(job["status"] == "done" and data == BODY and any("does not offer the file in parts" in s for s in notes(said)),
      "a server without parts: the log says the file came in one go")

# 4. The check afterwards, switched on: a whole file matches and its fingerprint is remembered with its real size
sm.ui_save_check_downloads({"enabled": True})
job, said, data = download("good", sha256=sha(BODY))
path = str(root / "checkpoints" / "good.safetensors")
check(job["status"] == "done" and data == BODY and any("good.safetensors matches Civitai's fingerprint" in s for s in said),
      "switched on: a whole file matches Civitai's fingerprint, and the log says so")
check(sm._fingerprints("7").get(path) == [sha(BODY), len(BODY)], "its fingerprint is remembered, with the file's size")
check(any("sha256sum" in c and "nice -n 19" in c for c in ran), "the file is read at the lowest priority")

# 5. A file that does not match is damaged: removed from the instance, the row says so in plain words
job, said, data = download("bad", sha256=sha(OTHER))
check(job["status"] == "failed" and "does not match Civitai's fingerprint" in job["error"] and data is None,
      "a file that does not match: removed, and the download is marked failed: %r" % job.get("error"))
check(any("bad.safetensors does NOT match" in s and "removed" in s for s in said), "the log says so too")

# 6. Nothing to compare with: Hugging Face (no SHA256 for SMACLE) is not read; a Civitai entry without one is named
job, said, data = download("hf", source="hf")
check(job["status"] == "done" and not any("sha256sum" in c for c in ran), "a Hugging Face download is not checked")
job, said, data = download("nosha")
check(job["status"] == "done" and any("gave no fingerprint" in s for s in said),
      "a Civitai download without Civitai's SHA256 stays, and the log says it was not checked")
sm.ui_save_check_downloads({"enabled": False})
check(sm.check_downloads_wanted() is False, "and it can be switched off again")
server.shutdown()

# 7. The screen: the tick box (off unless ticked), the row while it is checked, and the From filter
check('id="chk-dl"' in sm.UI_PAGE and "act('check-downloads'" in sm.UI_PAGE and "check-downloads" in sm.UI_ACTIONS
      and "c.checked = state.check_downloads" in sm.UI_PAGE and "Off by default" in sm.UI_PAGE,
      "the main screen has the tick box for the check afterwards, which says it is off by default")
sm._dl["jobs"]["nosha"] = {"id": "nosha", "instance": "7", "status": "downloading", "done": 0, "checking": True}
rows = {r["id"]: r for r in sm.ui_models_state()["models"]}
check(rows["nosha"]["checking"] is True and "m.checking ?" in sm.UI_PAGE and "checking the file" in sm.UI_PAGE
      and "&& !m.stopping && !m.checking" in sm.UI_PAGE,
      "while the file is checked the row says so, without a Cancel button")
check('id="m-from"' in sm.UI_PAGE and 'value="hf">Hugging Face' in sm.UI_PAGE and 'value="civitai">Civitai' in sm.UI_PAGE
      and 'value="web">other links' in sm.UI_PAGE and "if (!mFromOk(m)) return false;" in sm.UI_PAGE,
      "the model list has a From filter: Civitai, Hugging Face or other links")
check("mNarrowed() ? { selected: false, ids:" in sm.UI_PAGE and "if (!mNarrowed()) mEdit.ids" in sm.UI_PAGE,
      "Select all and Deselect all work on the models the From filter shows")
check('mFrom = "all"; document.getElementById("m-from").value = "all";' in sm.UI_PAGE,
      "adding a link sets From back to all sites, so the new model is in sight")
finish()
