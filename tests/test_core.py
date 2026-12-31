"""Settings, model list, Civitai look-ups, remote commands, downloads, logging and tunnels.
The instance is simulated: its "remote" commands run in a local bash, in a temporary folder."""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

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
# 1.1.4: an installation SMACLE runs on the instance counts too. The real prepare script, held up in its `git fetch`
slow = WORK / "slow-git"
slow.mkdir()
(slow / "git").write_text("#!/bin/sh\n[ \"$1\" = init ] || sleep 60\n")
(slow / "git").chmod(0o755)
(WORK / "template.conf").write_text("")
sm.set_settings(res4lyf=True)
script = (sm.vast_prepare_script().replace("/etc/supervisor/conf.d/comfyui.conf", str(WORK / "template.conf"))
          .replace(sm.COMFY_DIR, str(WORK / "prepare")).replace("/workspace/", str(WORK) + "/"))
sm.set_settings(res4lyf=False)
p = subprocess.Popen(["bash", "-c", script], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     env=dict(os.environ, PATH=str(slow) + os.pathsep + os.environ["PATH"]))
time.sleep(0.5)
act = sm.instance_activity("1")
check(sm.vast_prepare_script().find(getattr(sm, "PREPARE_MARK", "?")) in range(1, 300),
      "the word the look goes by stands at the start of the script")
check(p.poll() is None and act == (True, False), "a node pack being installed counts as activity: %r" % (act,))
os.killpg(p.pid, 9)
p.wait()
act = sm.instance_activity("1")
check(act == (False, False), "idle once it is over (the look does not find itself): %r" % (act,))
sm._dl["jobs"]["q"] = {"id": "q", "instance": "1", "status": "queued", "done": 0}
check(sm.instance_activity("1") == (True, False), "a queued download in SMACLE counts as activity")
sm._dl["jobs"].clear()

# --- 1.1.2: the automatic stop is patient with an instance on which ComfyUI has never answered ---
# The real loop and the real instance_activity run; the clock, Vast.ai and the instance's answers are simulated.
IDLE, BUSY, NOTHING, NO_SSH = ('{"queue_running": [], "queue_pending": []}', '{"queue_running": [1], "queue_pending": []}',
                               "NOCOMFY", None)


class FakeTime:
    """`time` for smacle.py: sleep() moves the clock on and ends the loop after `minutes` rounds."""
    def __init__(self, minutes, on_minute):
        self.start = self.now = 1000000.0
        self.left, self.on_minute = minutes, on_minute

    def __getattr__(self, name):
        return getattr(time, name)

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        self.left -= 1
        if self.left <= 0:
            raise StopIteration
        self.on_minute(self.minute())

    def minute(self):
        return round((self.now - self.start) / 60)


def auto_stop_run(setting, answer, length=100, events=None, down=()):
    """Play the loop for `length` minutes. answer(minute) = what ComfyUI says; events = {minute: function};
    down = minutes in which Vast.ai says the instance is not running. Returns (minutes of a stop, log, states)."""
    sm._idle.clear()
    getattr(sm, "_comfy_answered", set()).clear()
    sm.set_settings(auto_stop_enabled=True, auto_stop_minutes=setting)
    stops, states = [], {}

    def on_minute(m):
        states[m] = sm.ui_auto_stop_state()["instances"].get("7")
        (events or {}).get(m, lambda: None)()

    def remote(iid, cmd, *a, **k):
        said = answer(clock.minute())
        return (255, "") if said is NO_SSH else (0, said + "\n")

    clock = FakeTime(length, on_minute)
    fakes = {"time": clock, "run_remote": remote, "_kobold": None,
             "get_instances": lambda: [{"id": 7, "actual_status": "exited" if clock.minute() in down else "running",
                                        "ssh_host": "ssh.example.com", "ssh_port": 1}],
             "set_state": lambda iid, state: stops.append(clock.minute()) if state == "stopped" else None,
             "_close_tunnels_of": lambda iid: None, "call": lambda *a, **k: {"success": True}}
    kept = {name: getattr(sm, name) for name in fakes}
    log = io.StringIO()
    try:
        for name, fake in fakes.items():
            setattr(sm, name, fake)
        with contextlib.redirect_stdout(log):
            try:
                sm.auto_stop_loop()
            except StopIteration:
                pass
    finally:
        for name, real in kept.items():
            setattr(sm, name, real)
    return stops, log.getvalue(), states


stops, log, states = auto_stop_run(15, lambda m: NOTHING if m < 20 else IDLE, 60)
check(stops[:1] == [35], "15 min set, ComfyUI answers after 20: the idle time starts afresh, stop at 35 (%r)" % stops)
check(re.search(r"^\[\d\d:\d\d:\d\d\] Auto-stop: instance 7 stopped after 15 minutes without activity\.$", log, re.M),
      "the ordinary stop's log line, with the time: %r" % log[:200])
check((states[18] or {}).get("limit") == 30 and (states[18] or {}).get("answered") is False
      and (states[25] or {}).get("limit") == 15 and (states[25] or {}).get("answered") is True,
      "the screen gets the limit that really applies: %r, later %r" % (states[18], states[25]))

stops, log, states = auto_stop_run(15, lambda m: NOTHING, 40)
check(stops == [30], "15 min set, ComfyUI never answers: still stopped, at 30 (%r)" % stops)
check(re.search(r"^\[\d\d:\d\d:\d\d\] Auto-stop: instance 7 stopped after 30 minutes.*ComfyUI never answered"
                r".*very slow or broken", log, re.M), "its log line says that ComfyUI never answered: %r" % log[:200])

stops, log, states = auto_stop_run(45, lambda m: NOTHING, 60)
check(stops == [45], "45 min set, ComfyUI never answers: the user's own 45 (%r)" % stops)
stops, log, states = auto_stop_run(45, lambda m: IDLE, 60)
check(stops == [45], "45 min set, ComfyUI idle from the start: 45 (%r)" % stops)
stops, log, states = auto_stop_run(15, lambda m: IDLE if m < 5 else NOTHING, 28)
check(stops == [15] and "never answered" not in log,
      "ComfyUI answered once and then went silent: the user's 15 min, as before (%r)" % stops)
stops, log, states = auto_stop_run(5, lambda m: BUSY, 60)
check(stops == [], "a generation running all the time: never stopped (%r)" % stops)
stops, log, states = auto_stop_run(5, lambda m: NO_SSH, 60)
check(stops == [], "nothing could be checked over SSH: never stopped (%r)" % stops)

# 1.1.4: an installation with an empty queue is not idle; one that hangs does not keep the instance alive for ever
stops, log, states = auto_stop_run(5, lambda m: IDLE + ("\nSMACLE_PREP 4711 " if 3 <= m <= 20 else ""), 30)
check(stops[:1] == [26], "an installation from minute 3 to 20: the 5 idle minutes start after it (%r)" % stops)
stops, log, states = auto_stop_run(5, lambda m: IDLE + ("\nSMACLE_PREP 4711 " if m >= 3 else ""), 39)
check(stops == [38] and log.count("may be stuck") == 1,
      "one that never ends counts for 30 minutes, then this is logged once and the idle time starts (%r, %r)" % (stops, log[:300]))
stops, log, states = auto_stop_run(5, lambda m: IDLE + "\nSMACLE_PREP 4711" + (" 4800" if m >= 30 else ""), 50)
check(stops == [], "a new installation next to a stuck one counts by itself (%r)" % stops)

# a restart gets the patience again, however it was restarted
ONCE = lambda m: IDLE if m < 3 else NOTHING    # noqa: E731  answered before the restart, never after it
stops, log, states = auto_stop_run(15, ONCE, 50, down=(5, 6))
check(stops == [37], "seen as not running in between (minutes 5 and 6), up at 7: stop at 37 (%r)" % stops)
stops, log, states = auto_stop_run(15, ONCE, 50, {4: lambda: (sm.ui_set_state("7", "stopped"), sm.ui_set_state("7", "running"))})
check(stops == [4, 34], "Stop and Start in SMACLE within one minute, never seen as down: 30 min again (%r)" % stops)
# after Stop the instance is still on its way down and ComfyUI may answer once more: Start must forget that too
stops, log, states = auto_stop_run(15, lambda m: IDLE if m < 5 else NOTHING, 50,
                                   {3: lambda: sm.ui_set_state("7", "stopped"), 5: lambda: sm.ui_set_state("7", "running")})
check(stops == [3, 35], "an answer while stopping does not count for the next start (%r)" % stops)
stops, log, states = auto_stop_run(15, lambda m: IDLE if m <= 15 else NOTHING, 60)
check(stops[:2] == [15, 46], "after an automatic stop: the patience again (%r)" % stops)
stops, log, states = auto_stop_run(15, ONCE, 60, {4: lambda: sm.ui_destroy("7", "7")})
check(stops == [34], "Delete forgets the instance too (%r)" % stops)

# saving the setting
said = []
stops, log, states = auto_stop_run(45, ONCE, 40, {10: lambda: said.append(sm.ui_save_auto_stop({"enabled": True, "minutes": 15}))})
check(stops[:1] == [25], "saving other minutes keeps 'has answered': 15 min from the save (%r)" % stops)
check("at least 30 minutes" in said[0] and "after 15 minutes" in said[0], "the message after Save says it: %r" % said)
check("at least" not in sm.ui_save_auto_stop({"enabled": True, "minutes": 60}), "not at 60 minutes, where it changes nothing")
stops, log, states = auto_stop_run(15, ONCE, 60, {
    5: lambda: sm.ui_save_auto_stop({"enabled": False, "minutes": 15}),
    8: lambda: sm.ui_save_auto_stop({"enabled": True, "minutes": 15})})
check(stops == [38], "switched off and on again: nothing old is remembered (%r)" % stops)
stops, log, states = auto_stop_run(15, ONCE, 60, {5: lambda: [sm.ui_save_auto_stop({"enabled": on, "minutes": 15})
                                                                for on in (False, True)]})
check(stops == [35], "off and on again within one minute, between two checks: the same (%r)" % stops)
sm.set_settings(auto_stop_enabled=False)
sm._idle.clear()

page = (Path(sm.__file__).parent / "smacle_pages.py").read_text(encoding="utf-8")
check("has not answered yet gets at least 30 minutes" in " ".join(page.split()), "the screen says it at the setting")
check('e.idle_min + " of " + e.limit' in page, "the strip in Generate counts towards the limit that applies")
if shutil.which("node"):
    js = page[page.index("function idleText("):page.index("function waitText(")]
    js += """
const inst = {a: {idle_min: 20, comfy: false, answered: false, limit: 30}, b: {idle_min: 4, comfy: false, answered: true, limit: 15},
              c: {idle_min: 4, comfy: true, answered: true, limit: 15}};
var state = {auto_stop: {minutes: 15, instances: inst}};
console.log(JSON.stringify(["a", "b", "c"].map(idleText)));"""
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and json.loads(r.stdout) == [
        "Auto-stop: idle for 20 min (ComfyUI has not answered yet), stops at 30 min.",
        "Auto-stop: idle for 4 min (ComfyUI not running), stops at 15 min.",
        "Auto-stop: idle for 4 min, stops at 15 min."], "the line per instance (run in node): %s" % (r.stdout or r.stderr)[-300:])
else:
    print("     (skipped: node is not installed here, so the line per instance was not run)")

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

# --- 1.1.4: token files left on the instance are removed on connecting, before Stop and when SMACLE closes ---
there = WORK / "root-smacle"
there.mkdir()
hdrs = [there / "civitai.hdr", there / "hf.hdr"]
kept = {n: getattr(sm, n) for n in ("run_remote", "remote_cmd", "call", "_token", "start_comfy", "_download_one",
                                    "_watch_comfy_start", "_settle_attention_for_tunnel", "_close_tunnels_of")}
order, ssh_works = [], [True]


def moved(cmd):
    return cmd.replace("/root/.smacle", str(there))


def there_run(iid, cmd, timeout=None):
    order.append("rm" if cmd.startswith("rm -f /root/.smacle") else "other")
    return local(iid, moved(cmd)) if ssh_works[0] else (255, "ssh: connect to host h port 2: Connection refused")


def leave_files():
    for f in hdrs:
        f.write_text("placeholder\n")


def files_there():
    return [f.name for f in hdrs if f.exists()]


sm.run_remote, sm.remote_cmd = there_run, lambda iid, script: ["bash", "-c", moved(script)]
sm._token = lambda kind: "test-not-a-token"
sm.call = lambda method, *a, **k: (order.append(a[-1] if isinstance(a[-1], dict) else method), {"success": True})[1]
sm.start_comfy = lambda iid: "already"
sm._watch_comfy_start = sm._settle_attention_for_tunnel = lambda iid: None
sm._close_tunnels_of = lambda iid: None
new_api = hasattr(sm, "_clear_token_files")

leave_files()                                    # an earlier SMACLE was closed in the middle of a download
sm._start_comfy_for_tunnel("1")
check(files_there() == [], "opening the tunnel removes token files an earlier SMACLE left: %r" % files_there())
leave_files()
order.clear()
sm.ui_set_state("1", "stopped")
check(files_there() == [] and order[-2:] == ["rm", {"state": "stopped"}], "Stop: removed first, then stopped: %r" % order)
sm.ui_set_state("1", "running")

# a download of this SMACLE that still needs them is left alone on connecting; Stop and closing do not wait for it
release = threading.Event()


def one_waiting(job, m):
    with sm._hdr["lock"]:
        if job["instance"] not in sm._hdr["on"]:
            sm._upload_token_headers(job["instance"])
    release.wait(20)
    job["status"] = "done"


sm._download_one = one_waiting
sm._dl["jobs"].clear()
sm.ui_models_download({"ids": ["a"]})
time.sleep(0.5)
sm._start_comfy_for_tunnel("1")
check(files_there() == ["civitai.hdr", "hf.hdr"], "connecting during a download of this SMACLE leaves its files: %r" % files_there())
sm.ui_set_state("1", "stopped")
check(files_there() == [], "Stop in the middle of a download removes them: %r" % files_there())
try:
    with sm._hdr["lock"]:
        sm._upload_token_headers("1")
    put = True
except sm.NoAnswer:
    put = False
check(not put and files_there() == [], "and the download queue does not put them back while the instance stops: %r" % files_there())
sm.ui_set_state("1", "running")
with sm._hdr["lock"]:
    sm._upload_token_headers("1")
check(len(files_there()) == 2, "after Start they can be placed again")


class Server:
    """The screen's server, closed at once with Ctrl+C."""
    def __init__(self, *a):
        pass

    def serve_forever(self):
        raise KeyboardInterrupt

    def server_close(self):
        pass


screen = {"_ExclusiveServer": Server, "auto_stop_loop": lambda: None, "auto_fetch_loop": lambda: None,
          "_drop_twins": lambda: None, "autostart_page": lambda url: url}
kept.update({n: getattr(sm, n) for n in screen})
for n, fake in screen.items():
    setattr(sm, n, fake)
real_open = sm.webbrowser.open
sm.webbrowser.open = lambda *a, **k: True
sm.cmd_ui()
time.sleep(0.7)                                   # its timer opens the "browser"
sm.webbrowser.open = real_open
check(files_there() == [], "closing SMACLE in the middle of a download removes them: %r" % files_there())
if new_api:
    sm._hdr["closing"] = False
release.set()
while sm._dl["thread"] is not None:
    time.sleep(0.05)
time.sleep(0.3)

# a clean-up that got no answer is tried again, and said
leave_files()
sm._hdr["placed"].add("1")
ssh_works[0] = False
sm._remove_token_headers()
log = io.StringIO()
with contextlib.redirect_stdout(log):
    sm.ui_set_state("1", "stopped")
check(len(files_there()) == 2 and "1" in sm._hdr["placed"] and "token files" in log.getvalue() and order[-1] == {"state": "stopped"},
      "no answer: remembered and logged, and the instance is stopped all the same: %r" % log.getvalue())
ssh_works[0] = True
sm._remove_token_headers()
check(files_there() == [] and not sm._hdr["placed"], "the next clean-up takes them after all")
sm.ui_set_state("1", "running")

# another SMACLE window (package mode) connected and removed them: the next download puts them back before it starts
sm.set_settings(models=[])
sm._hdr["on"].add("1")
started = sm._start_download({"id": "tok", "instance": "1"},
                             {"id": "tok", "source": "civitai", "url": "http://127.0.0.1:9/x", "filename": "tok.safetensors",
                              "category": "Lora", "sha256": None})
check(started[0] == "STARTED" and len(files_there()) == 2, "token files gone meanwhile: placed again for the next download (%r, %r)"
      % (started, files_there()))
sm._remove_token_headers()
for n, real in kept.items():
    setattr(sm, n, real)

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
    issued, expired, storage_auth, site_auth, site_before = [0], set(), [], [], [0]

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
        if hdr.exists():                # 1.1.4: the token file is taken away while the download runs
            Signed.site_before[0] = len(Signed.site_auth)
            hdr.unlink(missing_ok=True)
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
check(not hdr.exists() and len(Signed.site_auth) > Signed.site_before[0],
      "the token file was removed during the download, and later requests to the site still carried the token (%d before, "
      "%d in all)" % (Signed.site_before[0], len(Signed.site_auth)))
signed.shutdown()

shutil.rmtree(HOME, ignore_errors=True)

# --- 1.1.3: bringing images home logs a failure once, not every half minute, and keeps trying ---
def fetch_rounds(rounds):
    """The real watcher, one entry of `rounds` per look: (tunnel's instance, what goes wrong or None)."""
    looks, tried = iter(rounds), []

    class Clock:
        def __getattr__(self, name):
            return getattr(time, name)

        def sleep(self, seconds):
            try:
                sm._tunnel["instance"], self.wrong = next(looks)
            except StopIteration:
                raise KeyboardInterrupt             # the watcher itself never ends

    clock_, saved = Clock(), (sm.time, sm.ui_fetch_outputs, dict(sm._tunnel))

    def fetch(iid, quiet=False):
        tried.append(iid)
        if clock_.wrong:
            raise sm.UiError(clock_.wrong)

    sm.time, sm.ui_fetch_outputs, sm._tunnel["ready"] = clock_, fetch, True
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            sm.auto_fetch_loop()
    except KeyboardInterrupt:
        pass
    finally:
        sm.time, sm.ui_fetch_outputs = saved[:2]
        sm._tunnel.update(saved[2])
    return [ln for ln in log.getvalue().splitlines() if "Bringing images home failed" in ln], len(tried)


lines, tried = fetch_rounds([("7", "Instance 7 not found.")] * 40)
check(len(lines) == 1 and "Instance 7 not found." in lines[0] and tried == 40,
      "an instance deleted on the website: one line in the log for 40 failed looks, and SMACLE keeps trying (%d lines, "
      "%d tries)" % (len(lines), tried))
G, B = "Instance 7 not found.", "The instance did not answer in time."
lines, tried = fetch_rounds([("7", G), ("7", G), ("7", B), ("7", B), ("7", None), ("7", B), ("8", B), ("8", B), (None, None),
                             ("8", B)])
check([G in ln for ln in lines] == [True, False, False, False, False] and tried == 9,
      "it is said again when the reason changes, after it worked in between, for another instance, and after the tunnel "
      "was closed: %d lines, %d tries" % (len(lines), tried))

# --- 1.7.1: every request to ComfyUI goes to its /api routes (ComfyUI 0.50.0 calls the ones without it deprecated) ---
# A small web server plays a ComfyUI from which the old routes are gone: anything outside /api is "404: Not Found". SMACLE's
# real shell commands run in a local bash with the real curl, and comfy_request / comfy_answers use the real connection.
COMFY_ROUTES = "system_stats|queue|prompt|history|interrupt|object_info|embeddings|view|free|upload"
comfy_asked, comfy_queue = [], {"queue_running": [[0, "job-1"]], "queue_pending": []}


class OnlyApi(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        comfy_asked.append((self.command, self.path, json.loads(body) if body else None))
        known = {"/api/system_stats": {"system": {"comfyui_version": "0.50.0", "argv": ["main.py"]}, "devices": [{"name": "cuda:0 Test GPU"}]},
                 "/api/queue": comfy_queue, "/api/embeddings": [], "/api/prompt": {"prompt_id": "p"}}
        path = self.path.split("?")[0]
        found = path in known or re.match(r"/api/(object_info/|history(/|$)|interrupt$|view$)", path)
        out = json.dumps(known.get(path, {})).encode() if found else b"404: Not Found"
        self.send_response(200 if found else 404)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = answer


comfy = http.server.ThreadingHTTPServer(("127.0.0.1", 0), OnlyApi)
threading.Thread(target=comfy.serve_forever, daemon=True).start()
comfy_port = comfy.server_port
side = HOME / "api-side"
(side / "temp").mkdir(parents=True)
(side / "supervisorctl").write_text("#!/bin/sh\nexit 0\n")
(side / "supervisorctl").chmod(0o755)


def on_instance(iid, cmd, *a, **k):
    cmd = (cmd.replace("127.0.0.1:18188", "127.0.0.1:%d" % comfy_port).replace("/venv/main/bin/python", sys.executable)
           .replace("/.provisioning", str(side / "provisioning")))
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60,
                       env=dict(os.environ, PATH=str(side) + os.pathsep + os.environ["PATH"], NO_PROXY="127.0.0.1", no_proxy="127.0.0.1"))
    return r.returncode, r.stdout + r.stderr


kept = sm.run_remote, sm.TUNNEL_PORT, sm.OUTPUT_DIRS, dict(sm._gen), dict(sm._gpu)
sent_there = []
sm.run_remote = lambda iid, cmd, *a, **k: (sent_there.append(cmd), on_instance(iid, cmd))[1]
sm.TUNNEL_PORT = comfy_port
comfy_asked.clear()
active = sm.instance_activity("77")
check(active == (True, True), "the automatic stop sees a running job of ComfyUI: %r, asked %r" % (active, [p for _m, p, _b in comfy_asked]))
queue_look = sent_there[0]
sm.run_remote = kept[0]
stops, log, states = auto_stop_run(15, lambda m: on_instance("77", queue_look)[1].strip(), 40)
check(stops == [], "a busy instance is not stopped in 40 minutes with the limit at 15 (stopped at %r)" % stops)
comfy_queue["queue_running"] = []
stops, log, states = auto_stop_run(15, lambda m: on_instance("77", queue_look)[1].strip(), 20)
check(stops[:1] == [15], "the same instance with an empty queue is stopped at 15 (%r)" % stops)
comfy_queue["queue_running"] = [[0, "job-1"]]

old = side / "temp" / "old.png"
old.write_bytes(b"x")
os.utime(old, (time.time() - 600, time.time() - 600))
sm.OUTPUT_DIRS = [str(side / "temp")]
said = {"start": on_instance("77", sm.VAST_COMFY_STATE)[1].split(),
        "restart after a node pack": on_instance("77", "R4L_NEW=1; P=%s\n" % sys.executable + sm.VAST_R4L_RESTART)[1].split(),
        "attention and preview": on_instance("77", sm.vast_attention_settle_script("auto"))[1].split()[-1:],
        "is up": on_instance("77", sm.VAST_UP_REPORT)[1][:3],
        "preview check": on_instance("77", sm.VAST_PREVIEW_CHECK)[1].split(),
        "clean-up": (on_instance("77", sm.package_clean_script())[1].split(), old.is_file())}
want = {"start": ["ALREADY"], "restart after a node pack": ["R4LBUSY"], "attention and preview": ["QUEUE=1"], "is up": "UP=",
        "preview check": ["METHOD=none", "QUEUE=1"], "clean-up": (["0"], True)}
for name in want:
    check(said[name] == want[name], "on the instance, %s: ComfyUI answers and its job is seen: %r" % (name, said[name]))

sm._gpu["at"] = 0.0
tried = {}
for name, ask in (("the tunnel is ready", lambda: sm.comfy_answers(comfy_port)), ("GPU", lambda: sm._gpu_info()["name"]),
                  ("Generate's choices", lambda: bool(sm.ui_gen_options())), ("Stop", lambda: sm._stop_jobs(["job-1"])),
                  ("a job", lambda: sm.comfy_request("/prompt", {})["prompt_id"]), ("history", lambda: sm.comfy_request("/history/p")),
                  ("an image", lambda: sm.comfy_request("/view?filename=a.png", raw=True))):
    try:
        tried[name] = ask()
    except Exception as err:
        tried[name] = "FAILED: %s" % err
check(tried["the tunnel is ready"] is True and not any(str(v).startswith("FAILED") for v in tried.values()),
      "through the tunnel every request of Generate gets an answer: %r" % tried)
check(("POST", "/api/interrupt", {"prompt_id": "job-1"}) in comfy_asked, "Stop reaches the running job under /api")
asked_outside = sorted({p for _m, p, _b in comfy_asked if not p.startswith("/api/")})
check(comfy_asked and not asked_outside, "nothing was asked outside /api: %r" % asked_outside)
sm.TUNNEL_PORT, sm.OUTPUT_DIRS = kept[1:3]
for now, before in ((sm._gen, kept[3]), (sm._gpu, kept[4])):
    now.clear()
    now.update(before)
comfy.shutdown()

# and in the source, so that a later change cannot bring an old route back in a place not played above: every address on this
# machine or the instance with a path has it under /api, and a bare route is only ever given to comfy_request, which adds it
wrong, addresses = [], 0
for name in ("smacle.py", "smacle_pages.py", "smacle_kobold.py"):
    code = (Path(sm.__file__).parent / name).read_text(encoding="utf-8")
    for m in re.finditer(r"(?:127\.0\.0\.1|localhost):(?:%%?[ds]|\d+|\{[^}]*\})(/[^\s\"'|)]*|%s)", code):
        addresses += 1
        if not re.match(r"/api(/|%s)", m.group(1)):
            wrong.append("%s:%d %s" % (name, code[:m.start()].count("\n") + 1, m.group(0)))
    for m in re.finditer(r"[\"']/(?:%s)(?=[\"'/?])" % COMFY_ROUTES, code):
        if not code[:m.start()].endswith("comfy_request("):
            wrong.append("%s:%d %s" % (name, code[:m.start()].count("\n") + 1, m.group(0)))
check(addresses >= 12 and not wrong, "no request in the source to a ComfyUI route without /api (%d addresses read): %r" % (addresses, wrong))
finish()
