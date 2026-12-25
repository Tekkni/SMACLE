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
finish()
