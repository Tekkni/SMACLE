"""Settings, model list, Civitai look-ups, remote commands, downloads, logging and tunnels.
The instance is simulated: its "remote" commands run in a local bash, in a temporary folder."""
import hashlib
import io
import json
import os
import shutil
import subprocess
import threading
import time

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
WORK = HOME / "remote-side"
WORK.mkdir()
sm = load()

# --- settings: concurrent read-change-write keeps every change ---
sm.set_settings(models=[], counter=0)


def bump(n):
    for _ in range(n):
        with sm.changing_settings() as s:
            s["counter"] = s.get("counter", 0) + 1


def add_models(tag, n):
    for i in range(n):
        sm._change_models(lambda ms, i=i: ms.append({"id": "%s%d" % (tag, i), "url": "u%s%d" % (tag, i)}))


threads = [threading.Thread(target=bump, args=(50,)) for _ in range(4)] + \
          [threading.Thread(target=add_models, args=(t, 25)) for t in "abcd"]
[t.start() for t in threads]
[t.join() for t in threads]
s = sm.load_settings()
check(s["counter"] == 200 and len(s["models"]) == 100,
      "concurrent changes kept: counter=%s models=%d" % (s["counter"], len(s["models"])))
check(not sm.SETTINGS_FILE.with_name("settings.json.tmp").exists(), "no temp file left behind")

# --- unreadable settings.json: a copy is kept, then an empty start ---
sm.SETTINGS_FILE.write_text('{"models": [1, 2')
r = sm.load_settings()
bk = sm.SETTINGS_FILE.with_name("settings.unreadable.json")
check(r == {} and bk.exists() and bk.read_text() == '{"models": [1, 2', "unreadable settings: copy kept")
bk.unlink()
sm.save_settings({})

# --- Civitai ids: each entry asked once per session ---
calls = []


def fake_web(url, token=None, **k):
    calls.append(url)
    if url.endswith("/111"):
        return 200, {}, json.dumps({"modelId": 9, "baseModel": "Illustrious", "trainedWords": [" a ", "b"]}).encode()
    return 404, {}, b"{}"


sm._web = fake_web
sm.set_settings(models=[{"id": "x", "source": "civitai", "url": "https://civitai.com/api/download/models/111"},
                        {"id": "y", "source": "civitai", "url": "https://civitai.com/api/download/models/222"},
                        {"id": "z", "source": "civitai", "url": "https://civitai.com/weird"}])
sm._fill_model_ids()
sm._fill_model_ids()
m = {x["id"]: x for x in sm._models()}
check(len(calls) == 2, "look-ups: %d (expected 2: one per entry with a version, not repeated)" % len(calls))
check(m["x"].get("model_id") == 9 and m["x"]["triggers"] == ["a", "b"] and "model_id" not in m["y"],
      "found entry filled, missing one untouched")
check(not any(sm._needs_ids(x) for x in sm._models()), "state poll will not start new look-ups")

# --- Civitai search: on civitai.red, models Civitai marks as NSFW are asked for too (0.89.5) ---
import urllib.parse as _up
asked = []


def web_search(url, token=None, **k):
    """Like Civitai on 5 Dec 2026: a model marked nsfw comes back only when the search says nsfw=true."""
    asked.append(url)
    q = dict(_up.parse_qsl(url.split("?", 1)[1]))
    v = lambda i, n: {"id": i, "name": "v", "baseModel": "Anima", "files": [{"primary": True, "sizeKB": 1}], "images": []}
    items = [{"id": 1, "name": "Safe one", "type": "Checkpoint", "nsfw": False, "modelVersions": [v(10, "a")]}]
    if q.get("nsfw") == "true":
        items.insert(0, {"id": 2, "name": "Marked one", "type": "Checkpoint", "nsfw": True, "modelVersions": [v(20, "b")]})
    return 200, {}, json.dumps({"items": items, "metadata": {}}).encode()


sm._web = web_search
sm.set_settings(civitai_site="civitai.red")
names = [i["name"] for i in sm.ui_civitai_browse({"query": "Diving", "types": "Checkpoint", "base": "Anima"})["items"]]
check(names == ["Marked one", "Safe one"], "civitai.red: a model marked NSFW is found too (%r)" % names)
check(sm.ui_civitai_browse({"query": "x"})["items"][0]["nsfw"], "and its picture is still blurred (nsfw flag kept)")
sm.set_settings(civitai_site="civitai.com")
asked.clear()
sm.ui_civitai_browse({"query": "Diving"})
check("nsfw=" not in asked[0], "civitai.com: search unchanged (%s)" % asked[0])

# --- updates: network outside the lock, a change made meanwhile is kept ---
calls.clear()


def web_updates(url, token=None, **k):
    calls.append(url)
    if "/models/9" in url:     # while Civitai is being asked, the list changes (another click)
        sm._change_models(lambda ms: ms.append({"id": "new", "source": "web", "url": "https://x/y.safetensors"}))
        return 200, {}, json.dumps({"modelVersions": [{"id": 112, "name": "v2"}, {"id": 111}]}).encode()
    return 404, {}, b"{}"


sm._web = web_updates
msg = sm.ui_models_updates()
m = {x["id"]: x for x in sm._models()}
check("new" in m and m["x"].get("update", {}).get("version_id") == 112,
      "update found and the list change made meanwhile kept (%s)" % msg)

# --- identify: odd file names are quoted, nothing in a name is run ---
root = WORK / "ComfyUI"
(root / "models" / "checkpoints").mkdir(parents=True)
name = 'we"ird $(touch PWNED) `x` name.safetensors'
(root / "models" / "checkpoints" / name).write_bytes(b"hello")
sm.MODELS_ROOT = str(root / "models")


def local(iid, cmd, timeout=None):
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, cwd=str(WORK), timeout=timeout)
    return r.returncode, r.stdout + r.stderr


sm.run_remote = local
sm._tunnel["instance"] = "1"
seen = {}


def web_hash(url, token=None, **k):
    seen["url"] = url
    return 404, {}, b"{}"


sm._web = web_hash
sm.ui_identify_model({"model": name})
check(seen["url"].endswith(hashlib.sha256(b"hello").hexdigest()) and not (WORK / "PWNED").exists(),
      "identify: right hash, nothing in the name was run")

# --- pkill / pgrep patterns do not hit their own shell ---
sm.DL_DIR = str(WORK / "workspace" / ".smacle-downloads")
os.makedirs(sm.DL_DIR)
(WORK / "workspace" / ".smacle-downloads" / "fetch.py").write_text(sm.FETCH_PY)
fetch = sm.DL_DIR + "/fetch.py"


def fake_download():
    # the same shape as on the instance: a bash wrapper with the fetch.py path, running python
    return subprocess.Popen(["setsid", "bash", "-c", "python3 -c 'import time; time.sleep(60)' %s x; true" % fetch])


old = subprocess.run(["bash", "-c", "pkill -f '%s'; echo SURVIVED" % fetch], capture_output=True, text=True)
check("SURVIVED" not in old.stdout, "old pattern kills its own shell (the bug being guarded against)")
d = fake_download()
time.sleep(0.5)
act = sm.instance_activity("1")
check(act == (True, False), "activity while downloading, no ComfyUI: %r" % (act,))
new = subprocess.run(["bash", "-c", "pkill -f %s; echo SURVIVED" % sm._not_self(fetch)], capture_output=True, text=True)
time.sleep(0.5)
check("SURVIVED" in new.stdout and d.poll() is not None, "new pattern: shell survives, download stopped")
act = sm.instance_activity("1")
check(act == (False, False), "idle after the download stopped: %r" % (act,))
sm._dl["jobs"]["q"] = {"id": "q", "instance": "1", "status": "queued", "done": 0}
check(sm.instance_activity("1") == (True, False), "a queued download in SMACLE counts as activity")
sm._dl["jobs"].clear()

# --- Stop all downloads, against the simulated instance ---
sm._model_target = lambda: "1"
d = fake_download()
time.sleep(0.5)
print("     ", sm.ui_models_stop_all({}))
time.sleep(0.5)
check(d.poll() is not None, "Stop all downloads really stops them")

# --- 0.65.0: an instance without Vast.ai's ComfyUI template is named as such, and nothing else is run there ---
cmd = []
sm.run_remote = lambda iid, c, timeout=None: (cmd.append(c), local(iid, c))[1]
try:
    sm.ui_comfy_restart("1"); said = ""
except sm.UiError as err:
    said = str(err)
check("ComfyUI template" in said and cmd[0].startswith(sm.TEMPLATE_CHECK) and sm.start_comfy("1") == "notemplate",
      "no template: restart and start say so, and the check comes first in the script")
sm.run_remote = local

# --- token files: removed when the queue is empty, not while new work arrives ---
remote_log = []
sm.remote_cmd = lambda iid, script: ["bash", "-c", "cat > /dev/null; echo"]
sm.run_remote = lambda iid, c, timeout=None: (remote_log.append((iid, c)), (0, ""))[1]
sm.set_settings(models=[{"id": "a", "source": "civitai", "url": "u1", "filename": "a", "category": "Lora", "size": 1},
                        {"id": "b", "source": "civitai", "url": "u2", "filename": "b", "category": "Lora", "size": 1}])


def one(job, m):
    # as the real one (0.64.0): the first download that needs the tokens puts them on the instance
    with sm._hdr["lock"]:
        if job["instance"] not in sm._hdr["on"]:
            sm._upload_token_headers(job["instance"])
    time.sleep(0.3)
    job["status"] = "done"


sm._download_one = one
sm.ui_models_check = lambda: None
sm.ui_models_download({"ids": ["a"]})
time.sleep(0.1)
sm.ui_models_download({"ids": ["b"]})       # arrives while 'a' is busy
while sm._dl["thread"] is not None:
    time.sleep(0.05)
time.sleep(0.2)
rms = [c for _i, c in remote_log if "civitai.hdr" in c and c.startswith("rm")]
check(len(rms) == 1 and sm._hdr["on"] == set(), "token files removed once, after the last download (%d)" % len(rms))
# 1.0.3 (A1 of the read-through of 20 Dec): a second click with only downloads that need no token, while the first
# (with a token) still runs, took the instance out of the set; the clean-up then skipped it and the token files stayed
remote_log.clear()


def one_by_source(job, m):
    # as the real one: only a Civitai or Hugging Face download needs (and puts up) the token files
    if m["source"] in ("civitai", "hf"):
        with sm._hdr["lock"]:
            if job["instance"] not in sm._hdr["on"]:
                sm._upload_token_headers(job["instance"])
    time.sleep(0.3)
    job["status"] = "done"


sm._download_one = one_by_source
sm.set_settings(models=[{"id": "a", "source": "civitai", "url": "u1", "filename": "a", "category": "Lora", "size": 1},
                        {"id": "c", "source": "url", "url": "https://example.org/c.safetensors", "filename": "c",
                         "category": "Lora", "size": 1}])
sm._dl["jobs"].clear()
sm.ui_models_download({"ids": ["a"]})
time.sleep(0.1)
sm.ui_models_download({"ids": ["c"]})       # a tokenless download, while 'a' (which placed the tokens) is busy
while sm._dl["thread"] is not None:
    time.sleep(0.05)
time.sleep(0.2)
rms2 = [(i, c) for i, c in remote_log if "civitai.hdr" in c and c.startswith("rm")]
check(rms2 == [("1", "rm -f /root/.smacle/civitai.hdr /root/.smacle/hf.hdr")],
      "after a second click with only tokenless downloads, the token files are still removed at the end: %r" % rms2)
# a token upload that fails half way may have left a file: the clean-up still takes the instance in
remote_log.clear()
real_rc = sm.remote_cmd
sm.remote_cmd = lambda iid, script: ["bash", "-c", "cat > /dev/null; echo broken >&2; exit 3"]
try:
    sm._upload_token_headers("1")
except (sm.UiError, sm.NoAnswer):
    pass
sm.remote_cmd = real_rc
sm._remove_token_headers()
rms3 = [i for i, c in remote_log if "civitai.hdr" in c and c.startswith("rm")]
check(rms3 == ["1"] and not sm._hdr["on"], "after a token upload that failed, the clean-up still removes the files: %r" % rms3)

# --- terminal.txt: the home folder is shown as ~ ---
buf, scr = io.StringIO(), io.StringIO()
tee = sm._Tee(scr, buf)
tee.write("Brought 2 image(s) home to %s/Pictures/SMACLE\n" % HOME)
check(str(HOME) not in buf.getvalue() and "~/Pictures/SMACLE" in buf.getvalue() and str(HOME) in scr.getvalue(),
      "log uses ~, screen keeps the full path")

# --- deleting an instance closes its tunnel ---
closed = []
sm.ui_close_tunnel = lambda: closed.append("comfy")
sm._tunnel["instance"] = "7"
sm.call = lambda *a, **k: {}
sm.ui_destroy("7", "7")
check(closed == ["comfy"], "delete closes the tunnel: %r" % closed)

# --- 0.82.2 (an outside review, 2 December 2026, A5 (e)): a download in parts, from a server that sends the whole file
# instead of a part. Until then every part fetched the whole file and the download failed at the end ("size
# mismatch"); now SMACLE notices at the first part and downloads the file in one go.
import http.server
import re
import sys
BODY = os.urandom(3 << 20)


class Files(http.server.BaseHTTPRequestHandler):
    parts = True

    def log_message(self, *a):
        pass

    def do_GET(self):
        m = re.match(r"bytes=(\d+)-(\d+)", self.headers.get("Range", ""))
        if m and (Files.parts or m.group(1, 2) == ("0", "0")):    # the size question is always answered
            a, b = int(m.group(1)), min(int(m.group(2)), len(BODY) - 1)
            data = BODY[a:b + 1]
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (a, b, len(BODY)))
        else:
            data = BODY
            self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Files)
threading.Thread(target=server.serve_forever, daemon=True).start()


def fetch(parts):
    Files.parts = parts
    out, prog = WORK / ("dl_%s" % parts), WORK / ("prog_%s" % parts)
    url = "http://127.0.0.1:%d/model.safetensors" % server.server_port
    r = subprocess.run([sys.executable, "-c", sm.FETCH_PY, url, str(out), "", "4", str(prog)],
                       capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout + r.stderr).strip(), out.read_bytes() if out.exists() else b"", prog.read_text()


code, said, data, prog = fetch(True)
check(code == 0 and data == BODY and prog == "%d %d" % (len(BODY), len(BODY)),
      "a download in 4 parts from a server that sends parts: the file is whole (%r, %r)" % (code, said))
code, said, data, prog = fetch(False)
check(code == 0 and data == BODY and prog == "%d %d" % (len(BODY), len(BODY)),
      "from a server that sends the whole file instead of a part: one download instead, the file whole, the "
      "progress counted once (%r, %r, %r)" % (code, said, prog))
server.shutdown()

# 0.98.1 (outside review): the late fall-back to one download (a server that stops sending parts after the start) asks
# the site for a fresh storage link, as the parts do: a signed link from the start may have expired by then. The token
# still goes only to the site, never to the storage host it redirects to.
class Signed(http.server.BaseHTTPRequestHandler):
    issued, expired, storage_auth, site_auth = [0], set(), [], []

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/api/"):
            Signed.site_auth.append(self.headers.get("Authorization"))
            Signed.issued[0] += 1
            self.send_response(302)
            self.send_header("Location", "http://localhost:%d/store?sig=%d" % (self.server.server_port, Signed.issued[0]))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        Signed.storage_auth.append(self.headers.get("Authorization"))
        sig = int(self.path.rsplit("=", 1)[1])
        if sig in Signed.expired:
            self.send_response(403)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        m = re.match(r"bytes=(\d+)-(\d+)", self.headers.get("Range", ""))
        if m and m.group(1, 2) == ("0", "0"):
            data = BODY[:1]
            self.send_response(206)
            self.send_header("Content-Range", "bytes 0-0/%d" % len(BODY))
        else:
            if m:                       # late: parts are no longer served, and the links handed out so far expire
                Signed.expired.update(range(1, Signed.issued[0] + 1))
            data = BODY
            self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass


signed = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Signed)
threading.Thread(target=signed.serve_forever, daemon=True).start()
hdr = WORK / "hdr_signed"
hdr.write_text("Authorization: Bearer SECRET-T")
out, prog = WORK / "dl_signed", WORK / "prog_signed"
r = subprocess.run([sys.executable, "-c", sm.FETCH_PY, "http://127.0.0.1:%d/api/download/models/1" % signed.server_port,
                    str(out), str(hdr), "4", str(prog)], capture_output=True, text=True, timeout=120)
data = out.read_bytes() if out.exists() else b""
check(r.returncode == 0 and data == BODY,
      "a server that stops sending parts late: the one download uses a fresh storage link, the file is whole "
      "(code %s, %r)" % (r.returncode, (r.stdout + r.stderr).strip()[-200:]))
check(Signed.site_auth and all(a == "Bearer SECRET-T" for a in Signed.site_auth)
      and not any(Signed.storage_auth),
      "the token goes to the site each time, never to the storage host (site %d, storage %d requests)"
      % (len(Signed.site_auth), len(Signed.storage_auth)))
signed.shutdown()

shutil.rmtree(HOME, ignore_errors=True)
finish()
