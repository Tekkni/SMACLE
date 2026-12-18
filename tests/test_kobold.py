"""KoboldCpp next to ComfyUI (1.0.0, smacle_kobold.py). The instance is simulated with a local bash in a temporary
folder and a fake curl that serves files from a folder of its own; nothing here goes to the internet. Checked: the
command lines (127.0.0.1 only, --quiet, never --remotetunnel or --savedatafile, quoted names, pgrep/pkill that do not
match their own shell), the pinned KoboldCpp release and its fingerprint check on the instance, the model links, the
remembered links, the disk-space check, stopping, the automatic-stop answer, and that no link reaches the log."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from _helpers import ROOT, check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
kb = getattr(sm, "_kobold", None)
check(kb is not None and {"kobold-start", "kobold-stop", "kobold-state", "kobold-forget"} <= set(sm.UI_ACTIONS),
      "smacle.py loads smacle_kobold.py next to it and offers its actions")
if kb is None:
    finish()
check("__KOBOLD__" in sm.UI_PAGE and "__KOBOLD_GEN__" in sm.GEN_PAGE
      and '.replace("__KOBOLD__", _kobold.PAGE_HTML if _kobold else "")' in open(sm.__file__, encoding="utf-8").read(),
      "the main screen and Generate get the KoboldCpp section where their pages have its place holder")

# 1. Without smacle_kobold.py SMACLE still starts (the file belongs with it, but a missing one must not stop SMACLE)
side = Path(tempfile.mkdtemp(prefix="smacle-nokobold-"))
for f in ("smacle.py", "smacle_pages.py"):
    shutil.copy(ROOT / f, side / f)
probe_bare = subprocess.run(
    [sys.executable, "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import smacle; "
     "print(smacle._kobold is None, 'kobold-start' in smacle.UI_ACTIONS)",
     str(side)], capture_output=True, text=True, timeout=60, env=dict(os.environ, HOME=str(HOME), USERPROFILE=str(HOME)))
ok_bare = probe_bare.stdout.strip() == "True False" or (probe_bare.stdout + probe_bare.stderr)[-300:]
check(ok_bare is True, "without smacle_kobold.py next to it SMACLE starts without the KoboldCpp section (%s)" % ok_bare)

# 2. The command lines
args = kb.kobold_args("m.gguf", 8192)
check(args[args.index("--host") + 1] == "127.0.0.1" and "--quiet" in args and "--skiplauncher" in args
      and not any(a in args for a in ("--remotetunnel", "--savedatafile", "--preloadstory"))
      and args[args.index("--port") + 1] == str(kb.KOBOLD_PORT),
      "KoboldCpp starts on 127.0.0.1 only, with --quiet, never --remotetunnel or --savedatafile: %r" % args)
src = open(kb.__file__, encoding="utf-8").read()
check('"127.0.0.1:%d:127.0.0.1:%d" % (KOBOLD_PORT, KOBOLD_PORT)' in src and "localhost" not in src.split("PAGE_HTML")[0],
      "the tunnel to KoboldCpp is 127.0.0.1 on both sides")
start = kb.start_cmd("odd name.gguf", 4096)
check(shlex.quote(kb.KOBOLD_LOG) in start and shlex.quote(kb.KOBOLD_PID) in start and "setsid nohup" in start,
      "the start is detached, and its file names are quoted")
stop = kb.stop_cmd()
check(stop.count(sm._not_self(kb.RUN_MARK)) == 2 and "pkill -f %s" % sm._not_self(kb.RUN_MARK) in stop,
      "Stop finds KoboldCpp with a pattern that does not match its own shell")
# the pattern finds a KoboldCpp, and not the shell that runs it (the shell's command line holds the pattern itself);
# the fake KoboldCpp's name comes in through the environment, so no shell here has it on its command line
fake_run = kb.KOBOLD_BIN + " --model x.gguf"
probe = ('bash -c \'exec -a "$FAKE" sleep 30\' & P=$!; sleep 0.3; pgrep -f %s > {out}; kill $P 2>/dev/null; '
         'wait 2>/dev/null; true' % sm._not_self(kb.RUN_MARK))
pids_file = HOME / "pgrep.out"
subprocess.run(["bash", "-c", probe.replace("{out}", shlex.quote(str(pids_file)))], timeout=30,
               env=dict(os.environ, FAKE=fake_run))
found = pids_file.read_text().split() if pids_file.is_file() else []
check(len(found) == 1, "the pattern finds the one KoboldCpp process and not the shell asking: %r" % found)
check(0 < kb._remote.__defaults__[0] <= 60,
      "every command to the instance has a time limit (60 s by default)")

# 3. KoboldCpp is pinned: one release, one fingerprint, checked on the instance after the download
check(getattr(kb, "KOBOLD_VERSION", None) == "1.126.2"
      and kb.KOBOLD_BIN_URL == "https://github.com/LostRuins/koboldcpp/releases/download/v1.126.2/koboldcpp-linux-x64"
      and getattr(kb, "KOBOLD_BIN_SHA256", "") == "13c5fc9bb3b389a1b6faf390a08c8c6eb7447e161b02b00161919dbfebdd654d"
      and getattr(kb, "KOBOLD_BIN_SIZE", None) == 668218528 and "latest" not in kb.KOBOLD_BIN_URL,
      "KoboldCpp is the release v1.126.2, with its size and SHA256 (not 'latest'): %s" % kb.KOBOLD_BIN_URL)

# a simulated instance: /workspace is a temporary folder, curl serves files from "server"
inst = HOME / "inst"
ws = inst / "workspace"
server, tools = inst / "server", inst / "bin"
for d in (ws, server, tools):
    d.mkdir(parents=True)
(tools / "curl").write_text(
    "#!/bin/bash\n"
    "out=; url=\n"
    "while [ $# -gt 0 ]; do case \"$1\" in -o) out=$2; shift 2;; -m|-w|-C|--retry|--retry-delay) shift 2;; -*) shift;; *) url=$1; shift;; esac; done\n"
    "case \"$url\" in http://127.0.0.1*) exit 7;; esac\n"
    "f=%s/$(basename \"$url\"); [ -f \"$f\" ] || { echo \"curl: (22) The requested URL returned error: 404\" >&2; exit 22; }\n"
    "cat \"$f\" > \"$out\"\n" % shlex.quote(str(server)))
(tools / "curl").chmod(0o755)


def on_instance(cmd, timeout=60):
    script = cmd.replace("/workspace/", str(ws) + "/").replace("df -PB1 /workspace", "df -PB1 " + shlex.quote(str(ws)))
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, PATH=str(tools) + os.pathsep + os.environ["PATH"]))
    return r.returncode, r.stdout + r.stderr


def wait_download():
    exit_file = Path(kb.DL_EXIT.replace("/workspace/", str(ws) + "/"))
    for _ in range(200):
        if exit_file.is_file() and exit_file.read_text().strip():
            return exit_file.read_text().strip()
        time.sleep(0.1)
    return None


kdir = Path(kb.KOBOLD_DIR.replace("/workspace/", str(ws) + "/"))
binfile = Path(kb.KOBOLD_BIN.replace("/workspace/", str(ws) + "/"))
model = {"key": "t", "label": "test", "url": "https://huggingface.co/a/b/resolve/main/tiny.gguf", "file": "tiny.gguf", "size": 0}
(server / "tiny.gguf").write_bytes(b"GGUF" + b"\0" * 100)
(server / "koboldcpp-linux-x64").write_bytes(b"not the real program")
real_sha = getattr(kb, "KOBOLD_BIN_SHA256", None)

# 3a. a download whose fingerprint does not match: nothing is installed, the model is not fetched, the log says why
on_instance(kb.download_cmd(model))
code_bad = wait_download()
dl_log = (kdir / "dl.log").read_text() if (kdir / "dl.log").is_file() else ""
check(code_bad not in (None, "0") and not binfile.exists() and not (kdir / "models" / "tiny.gguf").exists()
      and "fingerprint" in dl_log,
      "a KoboldCpp download with another SHA256 is deleted, nothing else is fetched, and the log says so (exit %s; %r)"
      % (code_bad, dl_log[-200:]))

# 3b. with the right fingerprint (the fake program's own, for this test): installed, marked, model fetched
kb.KOBOLD_BIN_SHA256 = hashlib.sha256((server / "koboldcpp-linux-x64").read_bytes()).hexdigest()
try:
    on_instance(kb.download_cmd(model))
    code_good = wait_download()
    st = kb.parse_status(on_instance(kb.status_cmd("tiny.gguf"))[1])
    check(code_good == "0" and binfile.is_file() and os.access(binfile, os.X_OK) and st["bin"] is not None
          and st["mod"] == 104 and (kdir / "models" / "tiny.gguf").is_file(),
          "with the right SHA256 the program is installed (executable) and the model fetched: exit %s, %r" % (code_good, st))
    # 3c. a program already there without the fingerprint mark (an older, unpinned KoboldCpp) does not count
    mark = [p for p in kdir.iterdir() if p.name.endswith(".sha256")]
    for p in mark:
        p.unlink()
    st2 = kb.parse_status(on_instance(kb.status_cmd("tiny.gguf"))[1])
    check(mark and st2["bin"] is None and st2["mod"] == 104,
          "a KoboldCpp program without its fingerprint mark counts as missing, so the pinned one is fetched: %r" % st2)
finally:
    kb.KOBOLD_BIN_SHA256 = real_sha

# 3d. a link that gives an HTML page instead of a .gguf: deleted, with a clear line
(server / "page.gguf").write_text("<html>sign in</html>")
for p in kdir.glob("dl.*"):
    p.unlink()
kb.KOBOLD_BIN_SHA256 = hashlib.sha256((server / "koboldcpp-linux-x64").read_bytes()).hexdigest()
try:
    on_instance(kb.download_cmd(dict(model, url="https://huggingface.co/a/b/resolve/main/page.gguf", file="page.gguf")))
    code_html = wait_download()
finally:
    kb.KOBOLD_BIN_SHA256 = real_sha
check(code_html not in (None, "0") and not (kdir / "models" / "page.gguf").exists()
      and "did not lead to a real .gguf" in (kdir / "dl.log").read_text(),
      "a link that gives an HTML page instead of a .gguf: the file is deleted and the log says so")

# 4. Model links: only a direct https link to a .gguf file
good = {"https://huggingface.co/o/r/resolve/main/m.Q4_K_M.gguf": "m.Q4_K_M.gguf",
        "https://huggingface.co/o/r/blob/main/m.gguf": "m.gguf",
        "https://example.org/files/model-1.gguf": "model-1.gguf"}
bad = ["", "http://huggingface.co/o/r/resolve/main/m.gguf", "https://huggingface.co/o/r/tree/main",
       "https://huggingface.co/o/r", "https://example.org/m.gguf?download=1", "https://1.2.3.4/m.gguf",
       "https://user:pw@example.org/m.gguf", "https://example.org/a%2f..%2fm.gguf", "https://example.org/a/../m.gguf",
       "https://example.org/m.safetensors", "https://example.org/$(id).gguf", "https://example.org/-rf.gguf",
       "https://example.org/" + "a" * 700 + ".gguf", "https://example.org/m.gguf#x", "https://example.org/a b.gguf"]
got_good = {}
for url, name in good.items():
    try:
        got_good[url] = kb.own_model(url)[1]
    except sm.UiError as err:
        got_good[url] = "refused: %s" % err
let_through = []
for url in bad:
    try:
        kb.own_model(url)
        let_through.append(url)
    except sm.UiError:
        pass
check(got_good == good, "direct https links to a .gguf are taken (a Hugging Face file page becomes its download link): %r"
      % got_good)
check(not let_through, "plain http, folders, ?query, IP addresses, user names, encoded slashes, '..', other files and odd "
      "names are refused: %r" % let_through)
check(kb.own_model("https://huggingface.co/o/r/blob/main/m.gguf")[0] == "https://huggingface.co/o/r/resolve/main/m.gguf"
      and kb._URL_OK.fullmatch("https://example.org/x.gguf") and not kb._NAME_OK.fullmatch("-x.gguf")
      and not kb._NAME_OK.fullmatch("x y.gguf"), "the patterns for links and file names hold")

# 5. Remembered links: on this PC only, newest first, no doubles, at most 20, a bad entry is left out
kb.remember_link("https://example.org/a.gguf", "a.gguf")
kb.remember_link("https://example.org/b.gguf", "b.gguf")
kb.remember_link("https://example.org/a.gguf", "a.gguf")
first = kb.saved_links()
with sm.changing_settings() as s:
    s[kb.SAVED_KEY] = s[kb.SAVED_KEY] + [{"url": "http://evil.example/x.gguf"}, "nonsense", {"url": "https://example.org/a.gguf"}]
cleaned = kb.saved_links()
for i in range(30):
    kb.remember_link("https://example.org/m%d.gguf" % i, "m%d.gguf" % i)
many = kb.saved_links()
gone, not_there = kb.forget_link("https://example.org/m29.gguf"), kb.forget_link("https://example.org/zzz.gguf")
check([e["file"] for e in first] == ["a.gguf", "b.gguf"] and [e["file"] for e in cleaned] == ["a.gguf", "b.gguf"]
      and len(many) == kb.SAVED_MAX and many[0]["file"] == "m29.gguf" and gone and not not_there
      and all(e["url"] != "https://example.org/m29.gguf" for e in kb.saved_links()),
      "remembered links: newest first, no doubles, at most %d, bad entries left out, Forget removes one" % kb.SAVED_MAX)
with sm.changing_settings() as s:
    s.pop(kb.SAVED_KEY, None)
check(kb.saved_links() == [] and "saved" in kb.ui_state(), "without remembered links there are none, and the screen gets the list")

# 6. Disk space: nothing is downloaded when it does not fit, or when the size or the free space cannot be read
asked = []
real_remote, real_head = kb._remote, sm._head_size
kb._remote = lambda iid, cmd, timeout=60: (asked.append(cmd), (0, ""))[1]
run = kb._st["run"]
reasons = []
for st_, mod_ in (({"bin": None, "binpart": 0, "mod": None, "modpart": 0, "free": 10 * 10**9}, dict(model, size=20 * 10**9)),
                  ({"bin": 1, "binpart": 0, "mod": None, "modpart": 0, "free": None}, dict(model, size=10)),
                  ({"bin": 1, "binpart": 0, "mod": None, "modpart": 0, "free": 10**12}, dict(model, size=0))):
    sm._head_size = lambda url, token="": (0, None)
    try:
        kb._download(run, "5", mod_, st_)
        reasons.append("downloaded")
    except RuntimeError as err:
        reasons.append(str(err))
    except kb._Cancelled:
        reasons.append("cancelled")
kb._remote, sm._head_size = real_remote, real_head
check("Not enough free disk space" in reasons[0] and "free disk space" in reasons[1] and "size of the model" in reasons[2]
      and not asked, "nothing is downloaded when the model does not fit, or the free space or its size cannot be read: %r"
      % reasons)

# 7. Stopping: a Stop ends a start that is still going on, the tunnel closes, the instance is asked to stop
with kb._lock:
    kb._st.update(phase="downloading", instance="5")
old_run = kb._st["run"]
kb.close_tunnel()
try:
    kb._set(old_run, text="late")
    late = "not stopped"
except kb._Cancelled:
    late = "cancelled"
sent = []
kb._remote = lambda iid, cmd, timeout=60: (sent.append(cmd), (0, "KB_STOPPED"))[1]
said = io.StringIO()
with contextlib.redirect_stdout(said):
    msg = kb.ui_stop({"id": "5"})
kb._remote = real_remote
check(late == "cancelled" and kb._st["phase"] == "idle" and sent == [kb.stop_cmd()] and "stopped" in msg,
      "Stop ends a start that is still going on (it can no longer change anything) and stops KoboldCpp there")

# 8. A user's own link never reaches the log; it is remembered on this PC
real_worker = kb._worker
kb._worker = lambda *a: None
said = io.StringIO()
with contextlib.redirect_stdout(said):
    kb.ui_start({"id": "5", "model": "own", "url": "https://example.org/secret-name-x.gguf", "ctx": 8192})
kb._worker = real_worker
check("secret-name-x" not in said.getvalue() and "own link" in said.getvalue()
      and kb.saved_links()[0]["file"] == "secret-name-x.gguf",
      "a link the user typed is not printed (the log says 'your own link'), and it is remembered on this PC: %r"
      % said.getvalue())
kb.close_tunnel()

# 9. The automatic stop: an idle KoboldCpp does not keep the instance alive; an unknown state never stops it
def act(out, code=0):
    kb._remote = lambda iid, cmd, timeout=60: (code, out)
    try:
        return kb.activity("6")
    finally:
        kb._remote = real_remote


base_out = "KB_FREE=1\nKB_DL=0\n"
answers = [act(base_out + "KB_RUN=0\n"), act(base_out + "KB_DL=1\n".replace("KB_DL=0\n", "") + "KB_RUN=0\n"),
           act(base_out + 'KB_RUN=1\nKB_PERF={"idle": 0, "idletime": 999}\n'),
           act(base_out + 'KB_RUN=1\nKB_PERF={"idle": 1, "queue": 0, "idletime": 10}\n'),
           act(base_out + 'KB_RUN=1\nKB_PERF={"idle": 1, "queue": 0, "idletime": 9999}\n'),
           act(base_out + "KB_RUN=1\nKB_PERF=\n"), act("timed out", 124)]
check(answers == [False, False, True, True, False, None, None],
      "automatic stop: no KoboldCpp or idle long -> may stop; generating or recently used -> active; unknown -> never "
      "stop on a guess: %r" % answers)

# 10. A running KoboldCpp is only used again when its program carries the fingerprint mark
calls = []
state = {"phase": "running-old"}
want = " ".join(kb.kobold_args("tiny.gguf", 8192)[1:])


def fake_remote(iid, cmd, timeout=60):
    if "KB_FREE" in cmd:
        if state["phase"] == "running-old":
            return 0, "KB_FREE=999999999999\nKB_BIN=-\nKB_BINPART=-\nKB_MOD=104\nKB_MODPART=-\nKB_DL=0\nKB_RUN=1\nKB_ARGS=1 x %s\nKB_UP=200\n" % want
        if state["phase"] == "stopped":
            return 0, "KB_FREE=999999999999\nKB_BIN=-\nKB_BINPART=-\nKB_MOD=104\nKB_MODPART=-\nKB_DL=0\nKB_RUN=0\nKB_UP=000\n"
        return 0, "KB_FREE=999999999999\nKB_BIN=5\nKB_BINPART=-\nKB_MOD=104\nKB_MODPART=-\nKB_DL=0\nKB_RUN=1\nKB_UP=200\n"
    if "KB_STOPPED" in cmd:
        calls.append("stop")
        state["phase"] = "stopped"
        return 0, "KB_STOPPED"
    if "KB_STARTED" in cmd and "--model" in cmd:
        calls.append("start")
        state["phase"] = "up"
        return 0, "KB_STARTED"
    return 0, ""


saved_fns = (kb._remote, kb._download, kb._open_tunnel, sm.check_template, kb.POLL)
kb._remote, kb.POLL = fake_remote, 0
kb._download = lambda run, iid, model, st: calls.append("download")
kb._open_tunnel = lambda run, iid: calls.append("tunnel")
kb.attach(dict(sm.__dict__, check_template=lambda iid: None))
try:
    with kb._lock:
        kb._st["run"] += 1
        r = kb._st["run"]
    with contextlib.redirect_stdout(io.StringIO()):
        kb._start(r, "7", dict(model), 8192)
except Exception as err:
    calls.append("error: %s" % err)
finally:
    kb._remote, kb._download, kb._open_tunnel, _ct, kb.POLL = saved_fns
    kb.attach(sm.__dict__)
check(calls == ["stop", "download", "start", "tunnel"],
      "a KoboldCpp that runs with a program without the fingerprint mark is stopped, the pinned one fetched and "
      "started: %r" % calls)
finish()
