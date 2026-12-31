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

# 11. A story file (--preloadstory): checked on this PC, only its path kept, put on the instance for the start only
SECRET = "Moonlit-heron-7731"                     # stands for the text inside a card; must never reach a log or message
cards = HOME / "my cards"
cards.mkdir()
good_card = cards / "Card one.json"
good_card.write_text(json.dumps({"gamestarted": True, "memory": SECRET, "actions": []}), encoding="utf-8")
bom_card = cards / "bom.json"
bom_card.write_bytes(b"\xef\xbb\xbf" + json.dumps({"memory": SECRET}).encode())
bad = {"missing": cards / "nope.json", "empty": cards / "empty.json", "large": cards / "large.json",
       "text": cards / "notes.json", "list": cards / "list.json", "binary": cards / "pic.json"}
bad["empty"].write_bytes(b"")
bad["large"].write_text(json.dumps({"memory": SECRET + "x" * (kb.STORY_MAX)}))
bad["text"].write_text("memory: " + SECRET)
bad["list"].write_text(json.dumps([SECRET]))
bad["binary"].write_bytes(b"\x89PNG\r\n" + SECRET.encode() + b"\xff\xfe")
said_bad = {}
for k, path in bad.items():
    try:
        kb.story_read(str(path))
        said_bad[k] = "accepted"
    except sm.UiError as err:
        said_bad[k] = str(err)
check(all(v != "accepted" and SECRET not in v and Path(bad[k]).name in v for k, v in said_bad.items())
      and "too large" in said_bad["large"] and "not a JSON save" in said_bad["list"],
      "a missing, empty, too large, non-JSON or non-object story file is refused, naming only the file: %r" % said_bad)
data, name, size = kb.story_read('"%s"' % good_card)
bdata = kb.story_read(str(bom_card))[0]
check(name == "Card one.json" and data == good_card.read_bytes() and size == len(data) and not bdata.startswith(b"\xef")
      and json.loads(bdata)["memory"] == SECRET,
      "a JSON save is taken as it is (quotes from 'Copy as path' and a byte-order mark are left off)")
out = io.StringIO()
with contextlib.redirect_stdout(out):
    msg = kb.ui_story({"path": str(good_card)})
stored = sm.load_settings().get(kb.STORY_KEY)
raw_settings = "".join(p.read_text(errors="ignore") for p in (HOME / ".smacle").glob("*.json"))
check(stored == str(good_card) and SECRET not in raw_settings and SECRET not in out.getvalue() + msg
      and "Card one.json" in msg and kb.ui_state()["story_path"] == str(good_card),
      "Use keeps only the path on this PC (not the text), and says the file name and size: %r" % msg)
args_story = kb.kobold_args("m.gguf", 8192, True)
check(args_story[-2:] == ["--preloadstory", kb.STORY_FILE] and "--preloadstory" not in kb.kobold_args("m.gguf", 8192)
      and kb.story_clear_cmd() in kb.stop_cmd() and kb.story_clear_cmd() in kb.start_cmd("m.gguf", 8192)
      and kb.story_clear_cmd() not in kb.start_cmd("m.gguf", 8192, True),
      "with a story KoboldCpp gets --preloadstory; Stop and a start without one remove a story and its mark")
# the story goes through run_remote with a time limit the lasting connection takes (so never on a command line)
seen_limits = []
real_rr = sm.run_remote
kb._S["run_remote"] = lambda iid, cmd, timeout=None: (seen_limits.append(timeout), (0, ""))[1]
kb._remote("5", kb.story_put_cmd(data))
kb._S["run_remote"] = real_rr
check(seen_limits and 0 < seen_limits[0] <= sm.LASTING_LIMIT and "_run_once" not in src,
      "the story goes over the lasting SSH connection (its time limit %r is within LASTING_LIMIT %d)"
      % (seen_limits, sm.LASTING_LIMIT))
check(SECRET not in kb.story_put_cmd(data) and "printf %s" in kb.story_put_cmd(data),
      "the story's text travels base64-encoded through printf (a shell builtin), not as plain text")

# a whole start with a story, on the simulated instance: the file is there for the start only, for its owner only
story_dir = Path(kb.STORY_DIR.replace("/workspace/", str(ws) + "/"))
story_file = Path(kb.STORY_FILE.replace("/workspace/", str(ws) + "/"))
mark_file = Path(kb.STORY_MARK.replace("/workspace/", str(ws) + "/"))
sim = {"phase": "stopped", "args": "", "seen_at_start": None, "cmds": []}


def story_remote(iid, cmd, timeout=60):
    sim["cmds"].append(cmd)
    if "KB_FREE" in cmd:
        story = mark_file.read_text()[:64] if mark_file.is_file() else ""
        run_ = "KB_RUN=1\nKB_ARGS=1 %s\nKB_UP=200\n" % sim["args"] if sim["phase"] == "up" else "KB_RUN=0\nKB_UP=000\n"
        return 0, "KB_FREE=999999999999\nKB_BIN=5\nKB_BINPART=-\nKB_MOD=104\nKB_MODPART=-\nKB_DL=0\nKB_STORY=%s\n%s" % (
            story, run_)
    if "KB_STARTED" in cmd and "--model" in cmd:
        if kb.story_clear_cmd() in cmd:
            on_instance(kb.story_clear_cmd())
        sim["seen_at_start"] = (story_file.is_file() and story_file.read_bytes() == data,
                                oct(story_file.stat().st_mode & 0o777) if story_file.is_file() else None,
                                oct(story_dir.stat().st_mode & 0o777) if story_dir.is_dir() else None)
        sim["args"] = " ".join(kb.kobold_args("tiny.gguf", 8192, "--preloadstory" in cmd)[1:])
        sim["phase"] = "up"
        return 0, "KB_STARTED"
    if "KB_STOPPED" in cmd:
        sim["phase"] = "stopped"
        return on_instance(cmd.replace("sleep 2", "true").split("for f in")[0] + kb.story_clear_cmd() + "; echo KB_STOPPED")
    return on_instance(cmd)


def start_with(story_arg):
    saved_ = (kb._remote, kb._download, kb._open_tunnel, kb.POLL)
    kb._remote, kb.POLL = story_remote, 0
    kb._download = lambda *a: None
    kb._open_tunnel = lambda run, iid: None
    kb.attach(dict(sm.__dict__, check_template=lambda iid: None))
    log = io.StringIO()
    try:
        with kb._lock:
            kb._st["run"] += 1
            r_ = kb._st["run"]
        with contextlib.redirect_stdout(log):
            kb._start(r_, "7", dict(model), 8192, story_arg)
        result = "ok"
    except Exception as err:
        result = "error: %s" % err
    finally:
        kb._remote, kb._download, kb._open_tunnel, kb.POLL = saved_
        kb.attach(sm.__dict__)
    return result, log.getvalue()


story_t = kb.story_read(str(good_card))
res1, log1 = start_with(story_t)
check(res1 == "ok" and sim["seen_at_start"] == (True, "0o600", "0o700") and "--preloadstory" in sim["args"],
      "with a story: the file is on the instance at the start, readable for its owner only, and KoboldCpp gets "
      "--preloadstory: %s %r" % (res1, sim["seen_at_start"]))
check(not story_file.exists() and not story_dir.exists()
      and mark_file.read_text().strip() == hashlib.sha256(data).hexdigest(),
      "once KoboldCpp answers, the story file is removed there; only a mark with its SHA256 stays")
check(SECRET not in log1 and "Card one.json" in log1, "the log names the story file, never its text: %r" % log1)
sim["cmds"].clear()
res2, _ = start_with(story_t)
check(res2 == "ok" and not any("KB_STARTED" in c or "KB_STOPPED" in c or "KB_STORY_OK" in c for c in sim["cmds"]),
      "a KoboldCpp that runs with the same story is used again (nothing put there again, nothing restarted)")
other_card = cards / "Card two.json"
other_card.write_text(json.dumps({"memory": "another"}))
sim["cmds"].clear()
res3, _ = start_with(kb.story_read(str(other_card)))
check(res3 == "ok" and any("KB_STOPPED" in c for c in sim["cmds"]) and any("KB_STORY_OK" in c for c in sim["cmds"])
      and mark_file.read_text().strip() == hashlib.sha256(other_card.read_bytes()).hexdigest(),
      "another story: the running KoboldCpp is stopped and started again with it")
sim["cmds"].clear()
res4, _ = start_with(None)
check(res4 == "ok" and any("KB_STOPPED" in c for c in sim["cmds"]) and "--preloadstory" not in sim["args"]
      and not mark_file.exists() and not story_dir.exists(),
      "no story any more: KoboldCpp is started again without one, and no story or mark is left there")
# a Stop removes a story and its mark
story_dir.mkdir(parents=True)
story_file.write_text("x")
mark_file.write_text("0" * 64)
on_instance(kb.story_clear_cmd())
check(not story_dir.exists() and not mark_file.exists(), "Stop's clean-up removes the story folder and the mark")
# a story that does not arrive: nothing is started, and the message names only the file
def failing_remote(iid, cmd, timeout=60):
    if "KB_STORY_OK" in cmd:
        return 1, "base64: invalid input " + SECRET
    return plain_remote(iid, cmd, timeout)


sim.update(phase="stopped", args="")
sim["cmds"].clear()
plain_remote, story_remote = story_remote, failing_remote
res5, log5 = start_with(story_t)
story_remote = plain_remote
check(res5.startswith("error:") and "Card one.json" in res5 and SECRET not in res5 + log5
      and not any("--model" in c and "KB_STARTED" in c for c in sim["cmds"]),
      "a story that could not be put there: KoboldCpp is not started, and the message names only the file: %r" % res5)
# 1.1.3: a start that fails leaves no story file on the instance, whichever way it ends, and still says why
def ending_remote(mode):
    """The simulated instance, on which the start ends in one of the bad ways."""
    done = {"started": False, "looks": 0}

    def remote(iid, cmd, timeout=60):
        if "KB_STORY_OK" in cmd and mode == "put unconfirmed":
            plain_remote(iid, cmd, timeout)
            return 124, "timed out"
        if "KB_STARTED" in cmd and "--model" in cmd:
            done["started"] = True
            done["there"] = story_file.is_file()
            if mode == "not started":
                return 124, "timed out"
            return 0, "KB_STARTED"
        if done["started"] and "KB_FREE" in cmd:
            done["looks"] += 1
            if mode in ("no answer", "ssh down"):
                return 255, "connection refused"
            if mode == "cancelled":
                with kb._lock:
                    kb._st["run"] += 1
            still = mode in ("cancelled", "too long")
            return 0, "KB_FREE=9\nKB_BIN=5\nKB_MOD=104\nKB_DL=0\nKB_RUN=%d\nKB_UP=000\n" % still
        if done["started"] and mode == "ssh down":
            return 255, "connection refused"
        if "KB_STOPPED" in cmd and mode == "too long":
            return 255, "connection refused"        # the stop did not get through
        return plain_remote(iid, cmd, timeout)
    return remote, done


def failed_start(mode):
    global story_remote
    on_instance(kb.story_clear_cmd())
    sim.update(phase="stopped", args="")
    story_remote, done = ending_remote(mode)
    limit = kb.LOAD_LIMIT
    if mode == "too long":
        kb.LOAD_LIMIT = -1
    try:
        said_, log_ = start_with(story_t)
    finally:
        story_remote, kb.LOAD_LIMIT = plain_remote, limit
    return said_, log_, done


for mode, words in (("put unconfirmed", "could not be put on the instance"), ("not started", "did not start KoboldCpp"),
                    ("no answer", "did not answer over SSH"), ("stopped while loading", "stopped while loading"),
                    ("too long", "did not finish loading"), ("cancelled", "error: ")):
    said_, log_, done = failed_start(mode)
    check(said_.startswith("error:") and words in said_ and "could not be removed" not in said_
          and (done.get("there") or mode == "put unconfirmed") and not story_dir.exists() and not mark_file.exists(),
          "a start that ends with '%s': the story file and its mark are gone, the message still says why: %r (left: %s)"
          % (mode, said_[:90], story_dir.exists()))
said_, log_, done = failed_start("ssh down")
check("did not answer over SSH" in said_ and "may still be there" in said_ and story_file.exists() and SECRET not in said_ + log_,
      "SSH is down, so the story file cannot be removed: the reason stays first, and the message says the file may still "
      "be there: %r" % said_)
# the same KoboldCpp turned out to run with that story after all: the next start removes the file that was left
sim.update(phase="up", args=" ".join(kb.kobold_args("tiny.gguf", 8192, True)[1:]))
mark_file.write_text(hashlib.sha256(data).hexdigest())
sim["cmds"].clear()
again, _ = start_with(story_t)
check(again == "ok" and not story_dir.exists() and mark_file.is_file() and not any("KB_STARTED" in c for c in sim["cmds"]),
      "a story file left there is also removed when the next start finds KoboldCpp running with it (not loaded again)")

# an older start that is still ending never removes the story file of a newer one
import threading
on_instance(kb.story_clear_cmd())
sim.update(phase="stopped", args="")
newer_loading, let_newer_go, newer = threading.Event(), threading.Event(), {}


def next_run():
    with kb._lock:
        kb._st["run"] += 1
        return kb._st["run"]


def run_newer():
    try:
        kb._start(next_run(), "7", dict(model), 8192, story_t)
        newer["result"] = "ok"
    except BaseException as err:
        newer["result"] = "error: %r" % err


def two_runs(iid, cmd, timeout=60):
    first_ = threading.current_thread().name != "newer"
    if "KB_STARTED" in cmd and "--model" in cmd:
        newer["old started" if first_ else "started"] = True
        return 0, "KB_STARTED"
    if "KB_FREE" in cmd and first_ and newer.get("old started"):
        # while the old start looks, the user presses Stop and then Start: the new one puts its story there
        t = threading.Thread(target=run_newer, name="newer", daemon=True)
        newer["thread"] = t
        t.start()
        newer_loading.wait(20)
        return 0, "KB_FREE=9\nKB_BIN=5\nKB_MOD=104\nKB_DL=0\nKB_RUN=1\nKB_UP=200\n"
    if "KB_FREE" in cmd and not first_ and newer.get("started"):
        newer_loading.set()
        let_newer_go.wait(20)
        return 0, "KB_FREE=9\nKB_BIN=5\nKB_MOD=104\nKB_DL=0\nKB_RUN=1\nKB_UP=200\n"
    return plain_remote(iid, cmd, timeout)


saved_ = (kb._remote, kb._download, kb._open_tunnel, kb.POLL)
kb._remote, kb._download, kb._open_tunnel, kb.POLL = two_runs, lambda *a: None, lambda run, iid: kb._set(run), 0
kb.attach(dict(sm.__dict__, check_template=lambda iid: None))
try:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            kb._start(next_run(), "7", dict(model), 8192, story_t)
            older = "ok"
        except kb._Cancelled:
            older = "cancelled"
        still_there = story_file.is_file() and mark_file.is_file()
        let_newer_go.set()
        newer["thread"].join(20)
finally:
    kb._remote, kb._download, kb._open_tunnel, kb.POLL = saved_
    kb.attach(sm.__dict__)
check(older == "cancelled" and still_there and newer.get("result") == "ok" and not story_dir.exists(),
      "an older start that ends while a newer one is loading leaves the newer one's story file alone; the newer one "
      "removes it itself: older %s, still there %s, newer %s" % (older, still_there, newer.get("result")))

# Start refuses a story file that went bad meanwhile, before anything happens on the instance
bad_now = cards / "later.json"
bad_now.write_text(json.dumps({"memory": "ok"}))
with sm.changing_settings() as s_:
    s_[kb.STORY_KEY] = str(bad_now)
bad_now.write_text("no longer JSON " + SECRET)
started = []
real_worker = kb._worker
kb._worker = lambda *a: started.append(a)
try:
    kb.ui_start({"id": "5", "model": kb.PRESETS[0]["key"], "ctx": 8192})
    refused = "started"
except sm.UiError as err:
    refused = str(err)
kb._worker = real_worker
check(refused != "started" and SECRET not in refused and not started,
      "Start refuses a story file that is no longer a JSON save, before anything happens: %r" % refused)
with contextlib.redirect_stdout(io.StringIO()):
    cleared = kb.ui_story({"path": ""})
check(kb.STORY_KEY not in sm.load_settings() and kb.ui_state()["story_path"] == "" and "without" in cleared,
      "Clear: no story file any more")

# 12. "Visit this link": the model's page on Hugging Face, never the download link. The section's own script runs in
# node with a small stand-in for the page (no browser, nothing is opened).
from html.parser import HTMLParser


class _Visit(HTMLParser):
    """The attributes of the element with id kb-visit, and the text inside it."""
    def __init__(self):
        super().__init__()
        self.tag, self.attrs, self.text, self.inside = "", {}, "", False

    def handle_starttag(self, tag, attrs):
        if dict(attrs).get("id") == "kb-visit":
            self.tag, self.attrs, self.inside = tag, dict(attrs), True

    def handle_endtag(self, tag):
        if tag == self.tag:
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.text += data


vis = _Visit()
vis.feed(kb.PAGE_HTML.split("<script>")[0])
check(vis.tag == "a" and vis.text.strip() == "Visit this link" and vis.attrs.get("target") == "_blank"
      and set((vis.attrs.get("rel") or "").split()) == {"noopener", "noreferrer"} and vis.attrs.get("title")
      and "display:none" in vis.attrs.get("style", "") and "href" not in vis.attrs,
      "'Visit this link' is a link to a new tab (noopener, noreferrer), hidden and without an address at first: %r"
      % vis.attrs)

node = shutil.which("node")
if not node:
    print("     (skipped: node is not installed here, so the section's script was not run)")
else:
    script = kb.PAGE_HTML.split("<script>")[1].split("</script>")[0]
    js_file = HOME / "kobold_section.js"
    js_file.write_text(script, encoding="utf-8")
    syntax = subprocess.run([node, "--check", str(js_file)], capture_output=True, text=True, timeout=60)
    check(syntax.returncode == 0, "node --check accepts the section's script: %s" % syntax.stderr[-300:])
    HF = "https://huggingface.co/"
    page = HF + "hvgfgh/PromptGacha"
    from_blob = kb.own_model(page + "/blob/main/PromptGacha-4B-v0.1-Q8_0.gguf")[0]     # as SMACLE stores it
    cases = [      # (the menu's value, the page to open; "" = no button)
        ("saved:" + from_blob, page),
        ("saved:" + HF + "o-1/re.po_2/resolve/refs%2Fpr%2F1/sub/dir/m.gguf", HF + "o-1/re.po_2"),
        ("saved:https://example.org/owner/repo/resolve/main/m.gguf", ""),
        ("saved:https://huggingface.co.example.org/owner/repo/resolve/main/m.gguf", ""),
        ("saved:https://cdn.huggingface.co/owner/repo/resolve/main/m.gguf", ""),
        ("saved:https://huggingface.co:8443/owner/repo/resolve/main/m.gguf", ""),
        ("saved:https://huggingface.co@example.org/owner/repo/resolve/main/m.gguf", ""),
        ("saved:http://huggingface.co/owner/repo/resolve/main/m.gguf", ""),
        ("saved:" + HF + "../repo/resolve/main/m.gguf", ""),
        ("saved:" + HF + "owner/./resolve/main/m.gguf", ""),
        ("saved:" + HF + "%2e%2e/repo/resolve/main/m.gguf", ""),
        ("saved:" + HF + "/repo/resolve/main/m.gguf", ""),
        ("saved:" + HF + "owner/resolve/main/m.gguf", ""),
        ("own", ""),
        (kb.PRESETS[0]["key"], ""),
    ]
    harness = r"""
const SRC = %s, VALUES = %s;
const els = {}, sent = [], opened = [];
function el(id) {
  return els[id] || (els[id] = { id, value: "", style: { display: "none" }, attrs: {}, options: [],
    set href(v) { this.attrs.href = String(v); }, get href() { return this.attrs.href || ""; },
    setAttribute(n, v) { this.attrs[n] = String(v); }, getAttribute(n) { return n in this.attrs ? this.attrs[n] : null; },
    removeAttribute(n) { delete this.attrs[n]; } });
}
const document = { getElementById: id => (id === "kobold" || id === "models") ? null : el(id) };
const window = { open: (...a) => { opened.push(a); return null; } };
const page = new Function("document", "window", "open", "TOKEN", "fetch", "act", "esc", "say", "confirm", "setTimeout",
  "clearTimeout", "renderInstances", SRC + "\nreturn { kbOwnRow, kbStart };")(document, window, window.open, "t",
  () => Promise.reject(new Error("no server here")), async (n, b) => { sent.push([n, b]); }, String, () => {}, () => true,
  () => 0, () => {}, () => {});
(async () => {
  const rows = [];
  for (const v of VALUES) {
    el("kb-model").value = v; page.kbOwnRow();
    const a = el("kb-visit"), f = el("kb-forget");
    rows.push({ shown: a.style.display !== "none", href: a.getAttribute("href"), forget: f.style.display !== "none" });
  }
  el("kb-model").value = VALUES[0]; page.kbOwnRow(); await page.kbStart();
  console.log(JSON.stringify({ rows, sent, opened, kept: el("kb-model").value }));
})();
""" % (json.dumps(script), json.dumps([c[0] for c in cases]))
    ran = subprocess.run([node, "-e", harness], capture_output=True, text=True, timeout=60)
    try:
        got = json.loads(ran.stdout)
    except ValueError:
        got = {"rows": [], "sent": [], "opened": None, "kept": None}
        print("     node: " + ran.stderr[-600:])
    rows = got["rows"]
    seen = [(r["shown"], r["href"]) for r in rows]
    check(seen[:2] == [(True, c[1]) for c in cases[:2]],
          "a saved Hugging Face link: the button is there and opens the model's page, not the download: %r" % seen[:2])
    wrong = [(c[0], s) for c, s in zip(cases[2:], seen[2:]) if s != (False, None)]
    check(len(rows) == len(cases) and not wrong,
          "another site, a look-alike host, odd segments, a preset or the empty own link: no button, no address: %r" % wrong)
    check([r["forget"] for r in rows] == [c[0].startswith("saved:") for c in cases],
          "'Forget this link' still shows for every saved link, and only for those")
    check(len(got["sent"]) == 1 and got["sent"][0][0] == "kobold-start" and got["sent"][0][1]["model"] == "own"
          and got["sent"][0][1]["url"] == from_blob and got["kept"] == "saved:" + from_blob and got["opened"] == [],
          "Start still sends the full download link, and nothing opens by itself: %r" % got["sent"])

# 13. 1.1.3: a tunnel through which KoboldCpp does not answer is ended, so port 5001 on this PC is free again
real_popen, real_here, real_wait, made = subprocess.Popen, kb._answers_here, kb.TUNNEL_WAIT, []
kb.attach(dict(sm.__dict__, ssh_target=lambda iid: ([], "root@203.0.113.9")))
with kb._lock:
    kb._st["run"] += 1
    r_ = kb._st["run"]


def sleeping_ssh(cmd, **kw):
    made.append(real_popen(["sleep", "60"], stdin=subprocess.DEVNULL))
    return made[-1]


subprocess.Popen, kb._answers_here, kb.TUNNEL_WAIT = sleeping_ssh, lambda: False, 1
try:
    kb._open_tunnel(r_, "7")
    tun = "opened"
except RuntimeError as err:
    tun = str(err)
finally:
    subprocess.Popen, kb._answers_here, kb.TUNNEL_WAIT = real_popen, real_here, real_wait
    kb.attach(sm.__dict__)
ended = len(made) == 1 and made[0].poll() is not None
check(ended and kb._st["proc"] is None and "did not answer through" in tun,
      "KoboldCpp does not answer through the tunnel: its ssh is ended (%s) and the message says so: %r" % (ended, tun))
for p_ in made:
    if p_.poll() is None:
        p_.kill()
    p_.wait()

# 14. 1.1.3: Stop is for the instance it names: a tunnel (or a start) to another instance stays as it is
sent = []
kb._remote = lambda iid, cmd, timeout=60: (sent.append((iid, "KB_STOPPED" in cmd)), (0, "KB_STOPPED"))[1]
other_tunnel = real_popen(["sleep", "60"])
with kb._lock:
    kb._st.update(phase="ready", instance="5", proc=other_tunnel, text="KoboldCpp is ready.")
with contextlib.redirect_stdout(io.StringIO()):
    kb.ui_stop({"id": "6"})
kept = (other_tunnel.poll() is None, kb._st["phase"], kb._st["instance"])
with contextlib.redirect_stdout(io.StringIO()):
    kb.ui_stop({"id": "5"})
kb._remote = real_remote
closed = other_tunnel.poll() is not None
if not closed:
    other_tunnel.kill()
other_tunnel.wait()
check(sent == [("6", True), ("5", True)] and kept == (True, "ready", "5") and closed and kb._st["phase"] == "idle",
      "Stop for instance 6 leaves the chat with instance 5 open; Stop for 5 closes it: %r, closed %s" % (kept, closed))
if node:
    harness = r"""
const SRC = %s, els = {}, sent = [], asked = [];
function el(id) {
  return els[id] || (els[id] = { id, value: "", style: {}, options: [], textContent: "", attrs: {}, _h: "",
    set innerHTML(v) { this._h = v; this.options = [...v.matchAll(/<option value="([^"]*)"/g)].map(m => ({ value: m[1] }));
      if (this.options.length) this.value = this.options[0].value; },
    get innerHTML() { return this._h; }, setAttribute() {}, removeAttribute() {}, getAttribute() { return null; } });
}
const document = { getElementById: id => (id === "kobold" || id === "models") ? null : el(id) };
const page = new Function("document", "window", "TOKEN", "fetch", "act", "esc", "say", "confirm", "setTimeout", "clearTimeout",
  "renderInstances", SRC + "\nreturn { kbStop, kbShow, kbInstances };")(document, {}, "t",
  () => Promise.reject(new Error("no server here")), async (n, b) => { sent.push([n, b.id]); }, String, () => {},
  t => { asked.push(t); return true; }, () => 0, () => {}, () => {});
const rows = ["5", "6"].map(id => ({ id, running: true, ssh: true, gpu: "GPU" }));
const state = { phase: "idle", instance: "6", text: "", presets: [], contexts: [], saved: [], default_ctx: 1, url: "", busy: false };
(async () => {
  page.kbInstances(rows);                       // the list comes first, then what SMACLE used last (6)
  page.kbShow(state);
  await page.kbStop();                          // nothing chosen by hand: the one in use
  els["kb-inst"].value = "5";                   // the user chooses another one
  page.pick();
  page.kbShow(state); page.kbInstances(rows);   // the next looks do not change the choice back
  await page.kbStop();
  console.log(JSON.stringify({ sent, asked }));
})();
""" % json.dumps(script)
    pick_js = 'kbPicked = true;' if 'id="kb-inst" class="grow" onchange="kbPicked = true"' in kb.PAGE_HTML else ""
    harness = harness.replace("kbShow, kbInstances };", "kbShow, kbInstances, pick: () => { %s } };" % pick_js)
    ran = subprocess.run([node, "-e", harness], capture_output=True, text=True, timeout=60)
    try:
        got = json.loads(ran.stdout)
    except ValueError:
        got = {"sent": ran.stderr[-300:], "asked": []}
    check(got["sent"] == [["kobold-stop", "6"], ["kobold-stop", "5"]] and "instance 5?" in got["asked"][-1],
          "Stop KoboldCpp asks about, and stops, the instance chosen in the list; without a choice the one in use: %r"
          % got["sent"])

# 15. 1.1.3: the ?download=true of Hugging Face's own download button is dropped; everything else stays refused
def link(url):
    try:
        return kb.own_model(url)[0]
    except sm.UiError:
        return None


HFM = "https://huggingface.co/o/r/resolve/main/m.gguf"
check(link(HFM + "?download=true") == HFM and link(HFM.replace("resolve", "blob") + "?download=true") == HFM,
      "a Hugging Face link that ends in ?download=true is taken without it: %r" % link(HFM + "?download=true"))
let = [u for u in (HFM + "?download=false", HFM + "?download=true&x=1", HFM + "?x=1&download=true", HFM + "?download=true#a",
                   HFM + "?download=true?download=true", HFM + "?", HFM + "#x?download=true",
                   "https://example.org/m.gguf?download=true", "http://huggingface.co/o/r/resolve/main/m.gguf?download=true",
                   "https://huggingface.co.example.org/o/r/resolve/main/m.gguf?download=true",
                   "https://huggingface.co@example.org/o/r/resolve/main/m.gguf?download=true",
                   "https://huggingface.co/o/r/resolve/main/m.safetensors?download=true",
                   "https://huggingface.co/o/r/tree/main/m.gguf?download=true",
                   "https://huggingface.co/o/r/resolve/main/../m.gguf?download=true") if link(u)]
check(not let, "another query, site or kind of file with it is still refused: %r" % let)

# 16. 1.7.0: the models on the instance: the list with sizes, and deleting one on the user's click
has_del = {"kobold-models", "kobold-delete"} <= set(sm.UI_ACTIONS)
check(has_del, "the card has an action that lists the models on the instance and one that deletes one")
if not has_del:
    finish()
mods = kdir / "models"
shutil.rmtree(mods, ignore_errors=True)
for p in kdir.glob("dl.*"):
    p.unlink()
outside = kdir / "precious.gguf"
outside.write_bytes(b"GGUF outside")
RUN_PATH = kb.KOBOLD_BIN + " --model " + kb.KOBOLD_DIR + "/models/"


def mfile(name, size):
    mods.mkdir(parents=True, exist_ok=True)
    (mods / name).write_bytes(b"GGUF" + b"\0" * (size - 4))


def with_instance(fn, body, remote=None):
    """An action with the simulated instance: (its result or "error: ...", the commands sent, what was logged)."""
    cmds, log = [], io.StringIO()

    def rem(iid, cmd, timeout=60):
        cmds.append((iid, cmd, timeout))
        return (remote or (lambda i, c, t: on_instance(c)))(iid, cmd, timeout)
    kb._remote = rem
    try:
        with contextlib.redirect_stdout(log):
            try:
                res = fn(body)
            except sm.UiError as err:
                res = "error: %s" % err
    finally:
        kb._remote = real_remote
    return res, cmds, log.getvalue()


def delete(name, remote=None, iid="5"):
    return with_instance(kb.ui_delete, {"id": iid, "name": name}, remote)


def names(result):
    return [f["name"] for f in result["list"]["files"]] if isinstance(result, dict) and result.get("list") else None


with kb._lock:
    kb._st.update(phase="idle", instance=None, text="", proc=None)
empty, _, _ = with_instance(kb.ui_models, {"id": "5"})
check(isinstance(empty, dict) and empty["files"] == [] and empty["other"] == 0 and empty["free"] > 0,
      "no models folder yet: an empty list, with the free disk space: %r" % (empty,))

hostile = ["two\nlines.gguf", "KB_F=1 - fake.gguf", "<img src=x onerror=alert(1)>.gguf", "$(touch pwned).gguf", "a b.gguf",
           "-rf.gguf", ".hidden.gguf", "..gguf", "evil\u202efgug.gguf", "quote'.gguf", "x\nKB_END\nKB_DEL=gone", "notes.txt"]
preset_file = kb.PRESETS[0]["file"]
mfile("one.gguf", 1000)
mfile("two.gguf.part", 500)
mfile(preset_file, 2000)
for h in hostile:
    mfile(h, 10)
(mods / "folder.gguf").mkdir()
(mods / "link.gguf").symlink_to(outside)
got, cmds, _ = with_instance(kb.ui_models, {"id": "5"})
check(isinstance(got, dict) and [(f["name"], f["size"], f["part"], f["in_use"]) for f in got["files"]]
      == [(preset_file, 2000, False, False), ("one.gguf", 1000, False, False), ("two.gguf.part", 500, True, False)],
      "the list has the models with their sizes, an unfinished download marked as such: %r" % (got,))
check(isinstance(got, dict) and got["other"] == len(hostile) + 2 and "pwned" not in json.dumps(got)
      and not list(ws.rglob("pwned*")) and not (ROOT / "pwned").exists(),
      "files with odd names, a folder and a link are only counted; nothing in a name is run: %r" % got["other"])
check([f["link"] for f in got["files"]] == [True, False, False] and len(cmds) == 1 and 0 < cmds[0][2] <= sm.LASTING_LIMIT,
      "the list says for which files this PC still has a link; one command, with a time limit")

# names SMACLE never deletes: refused on this PC, no command is sent
refused_names = hostile + ["../precious.gguf", "/etc/passwd", "a/../../precious.gguf", "one.gguf/", "..", ".", "", None, 7,
                           ["one.gguf"], "one.gguf\n", "one.gguf.part.part", "koboldcpp-linux-x64", "sub/one.gguf", "*.gguf"]
let, sent_any = [], []
for n in refused_names:
    r_, c_, _ = delete(n)
    if not str(r_).startswith("error:"):
        let.append(n)
    sent_any += c_
    try:
        kb.delete_cmd(n)
        let.append(("command", n))
    except sm.UiError:
        pass
check(not let and not sent_any and outside.is_file() and len(list(mods.iterdir())) == len(hostile) + 5,
      "paths, '..', wildcards and odd names are refused before anything is sent: %r" % let)
bad_ids = [with_instance(f, {"id": i, "name": "one.gguf"})[:2] for f in (kb.ui_models, kb.ui_delete)
           for i in ("", None, "5; rm -rf /", "-1", "five")]
check(all(str(r_).startswith("error:") and not c_ for r_, c_ in bad_ids), "without a real instance number nothing is sent")

# a delete that works: said only for a file that is gone; the list comes along; the log has the name and the size
with kb._lock:
    kb._st.update(phase="idle", instance="5", text="KoboldCpp stopped on instance 5. Its files stay there for a next start.")
r_, cmds, log_ = delete("one.gguf")
check(isinstance(r_, dict) and r_["ok"] and not (mods / "one.gguf").exists() and names(r_) == [preset_file, "two.gguf.part"]
      and "Deleted one.gguf" in r_["said"] and "instance 5" in r_["said"] and outside.is_file()
      and len(list(mods.iterdir())) == len(hostile) + 4,
      "Delete removes that one file, says so and gives the new list: %r" % (r_,))
check("deleted one.gguf" in log_ and len(cmds) == 1 and 0 < cmds[0][2] <= sm.LASTING_LIMIT and kb._st["text"] == "",
      "looking, deleting and looking again are one command with a time limit; the log has name and size; the card no longer "
      "says that the files are still there: %r" % log_)
r_, _, log_ = delete("one.gguf")
check(isinstance(r_, dict) and not r_["ok"] and "not on instance 5" in r_["said"] and "Deleted" not in r_["said"] + log_
      and names(r_) == [preset_file, "two.gguf.part"], "a second click, or an old list in another tab: nothing to delete")
r_, _, _ = delete("two.gguf.part")
check(isinstance(r_, dict) and r_["ok"] and not (mods / "two.gguf.part").exists(), "an unfinished download can be deleted")
r_ = [delete(n)[0] for n in ("link.gguf", "folder.gguf")]
check(all(isinstance(x, dict) and not x["ok"] and "not deleted" in x["said"] for x in r_) and (mods / "link.gguf").is_symlink()
      and (mods / "folder.gguf").is_dir() and outside.is_file(), "a link and a folder are left alone, whatever their name")


# in use on the instance, also when this PC does not know it (another SMACLE window, SMACLE started again)
def kobold_runs(fname):
    return subprocess.Popen(["bash", "-c", 'exec -a "$FAKE" sleep 60'],
                            env=dict(os.environ, FAKE=RUN_PATH + fname + " --usecuda --host 127.0.0.1"))


for n in ("run.gguf", "un.gguf", "run.gguf.part"):
    mfile(n, 100)
proc = kobold_runs("run.gguf")
try:
    time.sleep(0.4)
    r_, _, log_ = delete("run.gguf")
    flags = {f["name"]: f["in_use"] for f in with_instance(kb.ui_models, {"id": "5"})[0]["files"]}
    check(isinstance(r_, dict) and not r_["ok"] and (mods / "run.gguf").is_file() and "Stop KoboldCpp" in r_["said"]
          and "Deleted" not in r_["said"] and flags["run.gguf"] and not flags["un.gguf"] and not flags["run.gguf.part"],
          "the model the running KoboldCpp uses is not deleted, and the list marks it (and no look-alike): %r %r" % (r_, flags))
    check(delete("un.gguf")[0]["ok"] and delete("run.gguf.part")[0]["ok"] and (mods / "run.gguf").is_file(),
          "another model can be deleted while KoboldCpp runs")
finally:
    proc.kill()
    proc.wait()
check(delete("run.gguf")[0]["ok"] and not (mods / "run.gguf").exists(), "once KoboldCpp has stopped, its model can be deleted")

mfile("busy.gguf.part", 100)
mfile("done.gguf", 100)
dl = subprocess.Popen(["sleep", "60"])
(kdir / "dl.pid").write_text("%d\n" % dl.pid)
r_ = [delete(n)[0] for n in ("busy.gguf.part", "done.gguf")]
listed = with_instance(kb.ui_models, {"id": "5"})[0]
dl.kill()
dl.wait()
check(all(isinstance(x, dict) and not x["ok"] and "download" in x["said"] and "Stop KoboldCpp" in x["said"] for x in r_)
      and (mods / "busy.gguf.part").is_file() and (mods / "done.gguf").is_file() and listed["downloading"],
      "nothing is deleted while a download runs there: %r" % r_[0])
check(delete("busy.gguf.part")[0]["ok"], "a pid file left by a download that has ended does not block a delete")
(kdir / "dl.pid").unlink()

# pgrep that cannot answer: not known whether it is in use, so not deleted
(tools / "pgrep").write_text("#!/bin/bash\nexit 3\n")
(tools / "pgrep").chmod(0o755)
r_, _, _ = delete("done.gguf")
(tools / "pgrep").unlink()
check(isinstance(r_, dict) and not r_["ok"] and (mods / "done.gguf").is_file() and "could not check" in r_["said"],
      "when the instance cannot say whether KoboldCpp runs, nothing is deleted: %r" % (r_,))
# rm that fails, and rm that says it worked while the file is still there
for code_ in (1, 0):
    (tools / "rm").write_text("#!/bin/bash\necho 'KB_DEL=gone'\nexit %d\n" % code_)
    (tools / "rm").chmod(0o755)
    r_, _, log_ = delete("done.gguf")
    (tools / "rm").unlink()
    check(isinstance(r_, dict) and not r_["ok"] and "could not be deleted" in r_["said"] and "Deleted" not in log_ + r_["said"]
          and names(r_) and "done.gguf" in names(r_), "rm with exit code %d that leaves the file: not called deleted: %r"
          % (code_, r_ if not isinstance(r_, dict) else r_["said"]))

# no answer, or one that cannot be read: never "deleted"
for what, answer in (("no answer", (124, "timed out")), ("SSH refused", (255, "Permission denied <b>x</b>")), ("empty", (0, "")),
                     ("nonsense", (0, "KB_DEL=\nKB_DEL gone\nxKB_DEL=gone\nKB_DEL=whatever\n")),
                     ("two answers", (0, "KB_DEL=failed\nKB_DEL=gone\nKB_OTHER=0\nKB_END\n"))):
    r_, _, log_ = delete("done.gguf", lambda i, c, t, a=answer: a)
    check(str(r_).startswith("error:") and "did not confirm" in r_ and "may be gone or still be there" in r_ and "<b>" not in r_
          and "not confirmed" in log_, "a delete with this answer (%s) is called not confirmed: %r" % (what, r_))
r_, _, _ = delete("done.gguf", lambda i, c, t: (255, "KB_DELSIZE=100\nKB_DEL=gone\nKB_F=1 - a.gg"))
check(isinstance(r_, dict) and r_["ok"] and r_["list"] is None, "confirmed gone, but the list after it was cut off: deleted, no list")
bad_lists = [with_instance(kb.ui_models, {"id": "5"}, lambda i, c, t, a=a: a)[0] for a in (
    (124, "timed out"), (0, ""), (0, "KB_F=5 - a.gguf\nKB_OTHER=0\n"), (0, "KB_F=5 - a.gguf\nKB_END\n"),
    (0, "KB_DIR=unreadable\nKB_OTHER=0\nKB_END\n"))]
check(all(str(x).startswith("error:") and "could not be read" in x for x in bad_lists),
      "a list that is cut off or cannot be read is not shown as an empty one: %r" % (bad_lists,))
lied = with_instance(kb.ui_models, {"id": "5"}, lambda i, c, t: (0, "KB_F=5 - <img src=x>.gguf\nKB_F=5 - ../up.gguf\nKB_F=big - b.gguf\n"
                                                              "KB_FREE=\nKB_OTHER=1\nKB_END\n"))[0]
check([(f["name"], f["size"]) for f in lied["files"]] == [("b.gguf", None)] and lied["other"] == 3 and lied["free"] is None,
      "names in the instance's answer are checked again on this PC: %r" % (lied,))

# on this PC: a start under way, two clicks at once, and a start during a delete
none_sent = []
for phase in kb.BUSY:
    with kb._lock:
        kb._st.update(phase=phase, instance="5")
    r_, cmds, _ = delete("done.gguf")
    none_sent.append(isinstance(r_, dict) and not r_["ok"] and r_["same"] and "Stop KoboldCpp" in r_["said"] and not cmds)
other_ok = delete("done.gguf", lambda i, c, t: (0, "KB_DELSIZE=1\nKB_DEL=gone\n"), iid="6")[0]
with kb._lock:
    kb._st.update(phase="idle", instance=None)
check(all(none_sent) and (mods / "done.gguf").is_file() and other_ok["ok"],
      "while KoboldCpp is being started on that instance nothing is deleted there (on another one it can be): %r" % none_sent)
during = {}


def while_deleting(iid, cmd, timeout):
    during["second"] = kb.ui_delete({"id": "5", "name": "done.gguf"})
    try:
        during["start"] = kb.ui_start({"id": "5", "model": kb.PRESETS[0]["key"], "ctx": 8192})
    except sm.UiError as err:
        during["start"] = "error: %s" % err
    return on_instance(cmd)


kb._worker = lambda *a: during.setdefault("worker", a)
r_, cmds, _ = delete("done.gguf", while_deleting)
kb._worker = real_worker
check(r_["ok"] and len(cmds) == 1 and not during["second"]["ok"] and during["second"]["same"] and "already" in during["second"]["said"]
      and during["start"].startswith("error:") and "deleting" in during["start"] and "worker" not in during
      and kb._st["phase"] == "idle" and not kb._deleting,
      "a second click during a delete sends nothing, and a Start waits until the delete is done: %r" % during)


def breaks(iid, cmd, timeout):
    raise OSError("broken")


try:
    delete("done.gguf", breaks)
except OSError:
    pass
check(not kb._deleting, "a delete that breaks off does not block the next one")

# the card's script: names as text, a confirm first, the list belongs to one instance
if node:
    harness = r"""
const SRC = %s, els = {}, sent = [], asked = [], said = [];
let yes = false, answer = null;
function mk(tag) {
  return { tag, value: "", style: {}, options: [], kids: [], attrs: {}, _t: "", html: [], className: "", disabled: false,
    set innerHTML(v) { this.html.push(v); this.options = [...v.matchAll(/<option value="([^"]*)"/g)].map(m => ({ value: m[1] }));
      if (this.options.length) this.value = this.options[0].value; }, get innerHTML() { return this.html.join(""); },
    set textContent(v) { this._t = v; this.kids = []; }, get textContent() { return this._t + this.kids.map(k => k.textContent).join(""); },
    appendChild(k) { this.kids.push(k); return k; }, setAttribute() {}, removeAttribute() {}, getAttribute() { return null; } };
}
const el = id => els[id] || (els[id] = mk(id));
const document = { getElementById: id => (id === "kobold" || id === "models") ? null : el(id), createElement: mk };
const page = new Function("document", "window", "TOKEN", "fetch", "act", "esc", "say", "confirm", "setTimeout", "clearTimeout",
  "renderInstances", SRC + "\nreturn { kbInstances, kbLook, kbFilesCheck };")(document, {}, "t",
  () => Promise.reject(new Error("no server here")),
  async (n, b) => { sent.push([n, b]); const a = answer(n, b); if (a instanceof Error) throw a; return a; }, String,
  (t, k) => { said.push([t, k]); }, t => { asked.push(t); return yes; }, () => 0, () => {}, () => {});
const buttons = () => { const out = []; (function go(e) { if (e.tag === "button") out.push(e); e.kids.forEach(go); })(el("kb-files")); return out; };
const f = (name, more) => Object.assign({ name, size: 7381381760, part: false, in_use: false, link: true }, more);
const list = files => ({ instance: "5", files, other: 2, free: 40e9, downloading: false });
(async () => {
  const out = {};
  page.kbInstances(["5", "6"].map(id => ({ id, running: true, ssh: true, gpu: "GPU" })));
  out.before = sent.length;                                       // nothing is asked by itself
  answer = () => list([f("<img src=x>.gguf"), f("b.gguf.part", { part: true, size: 5e6, link: false }), f("c.gguf", { in_use: true })]);
  await page.kbLook();
  out.text = el("kb-files").textContent; out.html = el("kb-files").html.length; out.off = buttons().map(b => b.disabled);
  await buttons()[0].onclick(); out.no = sent.length;             // "Cancel" in the confirm: nothing sent
  yes = true;
  answer = () => ({ ok: true, said: "Deleted.", list: list([f("c.gguf")]), same: false });
  await buttons()[1].onclick(); out.asked = asked.slice(); out.sent = sent[sent.length - 1]; out.said = said[said.length - 1];
  out.after = el("kb-files").textContent;
  answer = () => ({ ok: false, said: "Not now.", list: null, same: true });
  await buttons()[0].onclick(); out.same = [buttons().length, el("kb-files").textContent.includes("Not now.")];
  let finish; answer = () => new Promise(r => { finish = r; });
  const n = sent.length, going = buttons()[0].onclick(); await buttons()[0].onclick(); out.twice = sent.length - n;
  out.offWhile = [buttons()[0].disabled, el("kb-look").disabled];
  finish({ ok: false, said: "Not now.", list: null, same: true }); await going;
  answer = () => new Error("did not confirm");
  await buttons()[0].onclick(); out.unsure = [buttons().length, el("kb-files").textContent, el("kb-look").disabled];
  answer = () => list([f("c.gguf")]); await page.kbLook(); out.again = buttons().length;
  el("kb-inst").value = "6"; page.kbFilesCheck(); out.other = el("kb-files").textContent;
  el("kb-inst").value = "5"; answer = () => { el("kb-inst").value = "6"; return list([f("c.gguf")]); };
  await page.kbLook(); out.late = buttons().length;
  console.log(JSON.stringify(out));
})();
""" % json.dumps(script)
    ran = subprocess.run([node, "-e", harness], capture_output=True, text=True, timeout=60)
    try:
        got = json.loads(ran.stdout)
    except ValueError:
        got = None
        print("     node: " + ran.stderr[-600:])
    check(got and got["before"] == 0 and got["html"] == 0 and "<img src=x>.gguf" in got["text"] and "7.38 GB" in got["text"]
          and "5.0 MB, unfinished download" in got["text"] and "40.0 GB" in got["text"] and "2 other items" in got["text"]
          and got["off"] == [False, False, True],
          "the card asks nothing by itself; after a click it shows names as text, sizes and free space, and no active button "
          "for a model in use: %r" % (got and got["text"]))
    check(got and got["no"] == 1 and "b.gguf.part" in got["asked"][1] and "5.0 MB" in got["asked"][1]
          and "instance 5" in got["asked"][1] and "download again from zero" in got["asked"][1] and "need its link" in got["asked"][1]
          and "downloads it again" in got["asked"][0] and got["sent"] == ["kobold-delete", {"id": "5", "name": "b.gguf.part"}]
          and got["said"] == ["Deleted.", "ok"] and "b.gguf.part" not in got["after"],
          "a confirm names the file, its size and the instance; only a yes sends the delete: %r" % (got and got["asked"]))
    check(got and got["same"] == [1, True] and got["twice"] == 1 and got["offWhile"] == [True, True]
          and got["unsure"][0] == 0 and "did not confirm" in got["unsure"][1] and got["unsure"][2] is False and got["again"] == 1,
          "one delete at a time; a refusal keeps the list; an unconfirmed delete takes the old list away and says why: %r"
          % (got and [got["same"], got["twice"], got["unsure"]]))
    check(got and got["other"] == "" and got["late"] == 0, "a list never stands under another instance than its own")
finish()
