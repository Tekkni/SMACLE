"""SSH calls that never answer must not block SMACLE (0.49.1). A fake `ssh` that sleeps stands in for a hanging
connection to the instance."""
import inspect
import re
import os
import stat
import time

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
fake_bin = HOME / "bin"
fake_bin.mkdir()
ssh = fake_bin / "ssh"
ssh.write_text("#!/bin/sh\nexec sleep 30\n")
ssh.chmod(ssh.stat().st_mode | stat.S_IEXEC)
os.environ["PATH"] = str(fake_bin) + os.pathsep + os.environ["PATH"]
sm = load()
sm.ssh_target = lambda iid: ([], "root@instance")

check(inspect.signature(sm.run_remote).parameters["timeout"].default == sm.REMOTE_TIMEOUT,
      "run_remote has a time limit by default (%s s)" % sm.REMOTE_TIMEOUT)
start = time.time()
code, out = sm.run_remote("1", "true", timeout=1)
check(code == 124 and time.time() - start < 10, "a hanging SSH call gives up: code %s after %.1f s" % (code, time.time() - start))

# Cancel while the instance does not answer: the button returns, the job stays marked to stop
sm.REMOTE_TIMEOUT = 1
real = sm.run_remote
sm.run_remote = lambda iid, cmd, timeout=1: real(iid, cmd, min(timeout or 1, 1))
sm.set_settings(models=[{"id": "w", "source": "web", "url": "https://e.example/w.safetensors", "category": "StableDiffusion",
                         "filename": "w.safetensors", "size": 1}])
sm._dl["jobs"]["w"] = {"id": "w", "instance": "1", "status": "downloading", "done": 0}
start = time.time()
msg = sm.ui_models_cancel({"id": "w"})
check(time.time() - start < 10 and sm._dl["jobs"]["w"].get("cancel") and "did not answer" in msg,
      "Cancel returns when the instance does not answer, and the job stays marked to stop")
check(sm.DL_POLL_SECONDS >= 10, "download progress is looked at every %s s, not every 3" % sm.DL_POLL_SECONDS)

# 0.63.0: starting a download retries once when the SSH connection itself timed out (seen on 20 November 2026)
calls = []
job = {}
def flaky(iid, cmd, timeout=1):
    calls.append(cmd)
    if len(calls) == 1:
        return 255, "ssh: connect to host 1.2.3.4 port 22: Connection timed out"
    if len(calls) == 2:
        return 1, ""                        # not running
    job["cancel"] = True                    # started: end the test at the first progress look
    return 0, "STARTED"
sm.run_remote = flaky
sm.time.sleep = lambda s: None
sm.DL_POLL_SECONDS = 0
job.update({"id": "w", "instance": "1", "status": "queued", "done": 0})
try:
    sm._download_one(job, sm._models()[0])
except Exception:
    pass
check(len(calls) >= 3 and ".pid" in calls[1] and calls[2] == calls[0] and job["status"] != "failed",
      "a download whose start timed out is looked for first, and only started once more when it is not running")
calls.clear()
def ran_anyway(iid, cmd, timeout=1):
    calls.append(cmd)
    if len(calls) == 1:
        return 255, "Timeout, server not responding"
    job["cancel"] = True
    return 0, "STARTED"
sm.run_remote = ran_anyway
job.clear()
job.update({"id": "w", "instance": "1", "status": "queued", "done": 0})
try:
    sm._download_one(job, sm._models()[0])
except Exception:
    pass
check(".pid" in calls[1] and "kill -0" in calls[1] and calls[0] not in calls[1:] and job["status"] == "cancelled",
      "a download that did start despite the time-out is followed, not started a second time")
# 0.64.0: a moment without an answer never makes a download "failed" (seen on 21 November 2026: "Could not look at
# instance ... over SSH: timed out" next to a download that had not even been started yet)
sm.DL_RETRY_WAITS = (2,)
sm.set_settings(models=[{"id": "w", "source": "web", "url": "https://e.example/w.safetensors", "category": "StableDiffusion",
                         "filename": "w.safetensors", "size": 1},
                        {"id": "k", "source": "web", "url": "https://e.example/k.safetensors", "category": "ESRGAN",
                         "filename": "k.safetensors", "size": 5}])
k_model = [m for m in sm._models() if m["id"] == "k"][0]
job = {"id": "k", "instance": "2", "status": "queued", "done": 0}
notes, calls = [], []
sm.time.sleep = lambda s: notes.append((job.get("note"), job.get("quiet_since")))
# the start: no answer; the look whether it runs: no answer either; then: not running, so started once more
start_answers = iter([(124, "timed out"), (255, "ssh: connect to host 1.2.3.4 port 22: Connection timed out"),
                      (0, ""), (0, "STARTED")])
poll_answers = iter([(124, "timed out"), (0, "PROG3 5\n"), (0, "PROG5 5\nEXIT0\n")])
def hiccups(iid, cmd, timeout=1):
    calls.append(cmd)
    if "SMACLE_FETCH_EOF" in cmd or "kill -0" in cmd:
        return next(start_answers)
    if ".prog" in cmd and "EXIT" in cmd:
        return next(poll_answers)
    return 0, "KIND=unknown"
sm.run_remote = hiccups
try:
    sm._download_one(job, k_model)
except BaseException as err:
    job.update(status="failed", error=str(err))
check(job["status"] == "done" and sum("SMACLE_FETCH_EOF" in c for c in calls) == 2
      and any(n and "does not answer" in n for n, _q in notes),
      "no answer while starting: the download waits, says so, looks whether it runs, and starts it once more")
check(any(q for _n, q in notes) and not job.get("quiet_since") and job["done"] == 5,
      "no answer to a progress look: the download goes on, the list says so, and the note goes once it answers")

calls.clear()
job = {"id": "w", "instance": "1", "status": "queued", "done": 0}
sm.run_remote = lambda iid, cmd, timeout=1: (calls.append(cmd), (255, "root@1.2.3.4: Permission denied (publickey)."))[1]
sm._download_one(job, sm._models()[0])
check(job["status"] == "failed" and len(calls) == 1 and "Permission denied" in job.get("error", ""),
      "a refused key is not a moment without an answer: failed at once, with the reason")

calls.clear()
sm.DL_RETRY_LIMIT = 0
job = {"id": "w", "instance": "1", "status": "queued", "done": 0}
sm.run_remote = lambda iid, cmd, timeout=1: (calls.append(cmd), (124, "timed out"))[1]
sm._download_one(job, sm._models()[0])
check(job["status"] == "failed" and "did not answer for" in job.get("error", "") and "may have started" in job["error"],
      "after the time limit without any answer: failed, with a plain message that it may have started anyway")
sm.DL_RETRY_LIMIT = 600

calls.clear()
job = {"id": "w", "instance": "1", "status": "queued", "done": 0}
sm.time.sleep = lambda s: job.__setitem__("cancel", True)
sm.run_remote = lambda iid, cmd, timeout=1: (calls.append(cmd), (124, "timed out"))[1]
sm._download_one(job, sm._models()[0])
check(job["status"] == "cancelled" and any("kill --" in c for c in calls[1:]),
      "Cancel while the instance does not answer: cancelled, and a start that may have got through is stopped")

calls.clear()
job = {"id": "w", "instance": "1", "status": "queued", "done": 0}
sm.time.sleep = lambda s: None
polls = iter([sm.NoAnswer("Could not connect to Vast.ai: offline"), (0, "PROG1 1\nEXIT0\n")])
def vast_gone(iid, cmd, timeout=1):
    calls.append(cmd)
    if "SMACLE_FETCH_EOF" in cmd:
        return 0, "STARTED"
    answer = next(polls, (0, "KIND=unknown"))
    if isinstance(answer, BaseException):
        raise answer
    return answer
sm.run_remote = vast_gone
sm._download_one(job, sm._models()[0])
check(job["status"] == "done", "Vast.ai out of reach for a moment (the instance's address): the download goes on")

import urllib.error
real_open, real_opener = sm.urllib.request.urlopen, sm.urllib.request.build_opener
sm._key_cache = "test-not-a-key"
def offline(*a, **k):
    raise urllib.error.URLError("offline")
# call() opens through its own opener since 0.68.1 (no token after a redirect to another host): both are replaced,
# so the check never reaches the real Vast.ai (on GitHub it did, and got a real answer)
sm.urllib.request.urlopen = offline
sm.urllib.request.build_opener = lambda *handlers: type("Offline", (), {"open": staticmethod(offline)})()
try:
    sm.call("GET", "/v1/instances/")
    got = None
except BaseException as err:
    got = err
sm.urllib.request.urlopen, sm.urllib.request.build_opener = real_open, real_opener
check(isinstance(got, sm.NoAnswer) and isinstance(got, SystemExit),
      "Vast.ai out of reach is a NoAnswer, still a SystemExit for every other place")

sm.remote_cmd = lambda iid, script: ["bash", "-c", "cat > /dev/null; echo 'ssh: connect to host h port 2: Connection timed out' >&2; exit 255"]
try:
    sm._upload_token_headers("1"); got = None
except BaseException as err:
    got = err
sm.remote_cmd = lambda iid, script: ["bash", "-c", "cat > /dev/null; echo 'mkdir: cannot create directory' >&2; exit 1"]
try:
    sm._upload_token_headers("1"); got2 = None
except BaseException as err:
    got2 = err
check(isinstance(got, sm.NoAnswer) and isinstance(got2, sm.UiError) and "1" not in sm._hdr["on"],
      "putting the tokens on the instance is checked: no answer waits and tries again, any other error is shown")

uploads = []
real_upload, real_one = sm._upload_token_headers, sm._download_one
sm._upload_token_headers = lambda iid: uploads.append(iid)
sm._download_one = lambda job, m: job.update(status="done")
sm._model_target = lambda: "1"
sm.ui_models_check = lambda: None
sm.ui_models_download({"ids": ["w"]})
check(uploads == [], "pressing Download makes no SSH call itself (the first download that needs the tokens puts them up)")
sm._upload_token_headers, sm._download_one = real_upload, real_one

sm.get_instances = lambda: []
sm._dl["jobs"]["w"] = {"id": "w", "instance": "1", "status": "queued", "done": 0, "note": "The instance does not answer over SSH (attempt 2).",
                       "retry_at": sm.time.time() + 20}
row = [r for r in sm.ui_models_state()["models"] if r["id"] == "w"][0]
check(row["retry_in"] is not None and "Trying again in" in row["note"] and "attempt 2" in row["note"],
      "the model list shows why a download waits and when SMACLE tries again")

# 0.67.0: after SSH did not answer, one `ssh -v` look says at which step it hangs (and when); only step names are
# logged, never ssh's own lines (they hold paths and addresses)
import contextlib, io
diag = HOME / "diag-bin"
diag.mkdir()
(diag / "ssh").write_text("#!/bin/sh\necho 'debug1: Connecting to h [1.2.3.4] port 22.' >&2\n"
                          "echo 'debug1: Connection established.' >&2\n"
                          "echo 'debug1: Remote protocol version 2.0, remote software version OpenSSH_9.6' >&2\n"
                          "echo 'debug1: SSH2_MSG_KEXINIT sent' >&2\nexec sleep 30\n")
(diag / "ssh").chmod(0o755)
os.environ["PATH"] = str(diag) + os.pathsep + os.environ["PATH"]
sm.ssh_target = lambda iid: ([], "root@instance")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    steps = sm.ssh_diagnose("31", limit=2)
again = sm.ssh_diagnose("31", limit=2)
said = buf.getvalue()
check([n for n, _a in steps] == ["connected", "greeting from the server", "key exchange started"]
      and "no further step within 2 s" in said and "1.2.3.4" not in said and "debug1" not in said and again is None,
      "the SSH look names the last step reached, without ssh's own lines, and runs at most once in 5 minutes: %r" % said.strip())
check(re.fullmatch(r"\d\d:\d\d:\d\d", sm.clock()) and "[%s] Tunnel:" in inspect.getsource(sm.ui_open_tunnel),
      "SSH lines in the log carry the time of day")
finish()
