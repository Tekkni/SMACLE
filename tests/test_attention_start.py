"""The attention choice on a new instance (0.96.2). Seen on a real instance on 9 Dec 2026: SageAttention chosen, but the
first ComfyUI start on a new instance logged "Using pytorch attention"; after "Restart ComfyUI" it used sage.
Read in Vast.ai's base-image 99db19e (derivatives/pytorch/derivatives/comfyui/ROOT/opt/supervisor-scripts/comfyui.sh,
SOURCE_REFERENCES 84; not run): the service script reads ${WORKSPACE}/.env once (line 6), then waits while
/.provisioning exists (25-28), then starts ComfyUI with COMFYUI_ARGS (30-36). SMACLE writes its attention line into
.env while that script already waits, so the first start does not see it.

A local bash plays the instance: a stand-in service script with the same order (read .env, wait, start), a fake
supervisorctl that counts restarts, and a fake curl that answers like ComfyUI with the arguments it was started with
(and a busy queue on request). SMACLE's real code runs against it: the tunnel's route and package mode."""
import json
import os
import shlex
import subprocess
import sys
import threading
import time as real_time
import types
from pathlib import Path

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
sm.set_settings(attention="sage")
FLAG = sm.ATTENTIONS["sage"][1]
# SMACLE's waits are shortened here (the tunnel looks every 15 s while provisioning, the watcher every 10 s)
sm.time = types.SimpleNamespace(time=real_time.time, sleep=lambda s: real_time.sleep(min(s, 0.2)),
                                strftime=real_time.strftime, localtime=real_time.localtime, monotonic=real_time.monotonic)
said = []
sm.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))


def make_instance(name):
    """A fresh simulated instance: its workspace, the provisioning marker and the tools, all under HOME."""
    root = HOME / name
    ws, tools = root / "workspace", root / "bin"
    (ws / "ComfyUI" / "custom_nodes").mkdir(parents=True)
    tools.mkdir()
    conf = root / "comfyui.conf"
    conf.write_text("[program:comfyui]\n")
    paths = {"WS": ws, "PROV": root / ".provisioning", "ARGV": root / "argv.json", "PID": root / "service.pid",
             "SERVICE": tools / "comfyui.sh", "RESTARTS": root / "restarts.log", "BUSY": root / "busy"}
    q = {k: shlex.quote(str(v)) for k, v in paths.items()}
    # The same order as Vast.ai's comfyui.sh (99db19e): read .env (line 6), wait for provisioning (25-28), default
    # arguments (30), start (34-36). "Starting" here means writing ComfyUI's argv where the fake curl can read it.
    paths["SERVICE"].write_text(
        "#!/bin/bash\n"
        "set -a; [[ -f %(WS)s/.env ]] && . %(WS)s/.env 2>/dev/null; set +a\n"
        "while [ -f %(PROV)s ]; do sleep 0.1; done\n"
        "COMFYUI_ARGS=${COMFYUI_ARGS:---disable-auto-launch --port 18188 --enable-cors-header}\n"
        "sleep 0.5\n"                                          # ComfyUI takes a moment before it answers
        "python3 -c 'import json,sys; print(json.dumps([\"main.py\"] + sys.argv[1:]))' ${COMFYUI_ARGS} > %(ARGV)s.tmp\n"
        "mv %(ARGV)s.tmp %(ARGV)s\n"                         # whole, as ComfyUI's own answer is
        "exec sleep 600\n" % q)
    # supervisorctl: start does nothing when the service runs; restart stops it and starts it again (and is counted)
    (tools / "supervisorctl").write_text(
        "#!/bin/bash\n"
        "running() { [ -f %(PID)s ] && kill -0 \"$(cat %(PID)s)\" 2>/dev/null; }\n"
        "launch() { rm -f %(ARGV)s; setsid %(SERVICE)s >/dev/null 2>&1 < /dev/null & echo $! > %(PID)s; }\n"
        "case \"$1\" in\n"
        "  start) running || launch;;\n"
        "  restart) echo restart >> %(RESTARTS)s; running && kill \"$(cat %(PID)s)\"; sleep 0.2; launch;;\n"
        "esac\n" % q)
    # curl: ComfyUI answers only once it has started; system_stats carries its argv; the queue is busy on request
    (tools / "curl").write_text(
        "#!/bin/bash\n"
        "case \"$*\" in\n"
        "  */api/system_stats*) [ -f %(ARGV)s ] || exit 7; printf '{\"system\": {\"comfyui_version\": \"0.4.1\", \"argv\": %%s}, \"devices\": [{\"name\": \"cuda:0 NVIDIA Test GPU : cudaMallocAsync\"}]}' \"$(cat %(ARGV)s)\";;\n"
        "  */api/queue*) [ -f %(ARGV)s ] || exit 7; if [ -f %(BUSY)s ]; then printf '{\"queue_running\": [[1]], \"queue_pending\": []}';"
        " else printf '{\"queue_running\": [], \"queue_pending\": []}'; fi;;\n"
        "  *) exit 7;;\n"
        "esac\n" % q)
    # the image's Python: every attention package imports; anything else is the real Python
    (tools / "py").write_text('#!/bin/bash\ncase "$2" in *\\;*) ;; import\\ *) exit 0;; esac\nexec %s "$@"\n' % shlex.quote(sys.executable))
    (tools / "uv").write_text("#!/bin/sh\nexit 0\n")
    for f in ("comfyui.sh", "supervisorctl", "curl", "py", "uv"):
        (tools / f).chmod(0o755)
    paths.update(tools=tools, conf=conf)
    return paths


def remote_for(inst):
    """run_remote for one simulated instance: SMACLE's real script, with the instance's fixed paths moved here."""
    def run(iid, cmd, timeout=None):
        script = (cmd.replace(sm.COMFY_DIR, str(inst["WS"] / "ComfyUI"))
                  .replace("/workspace/.env", str(inst["WS"] / ".env"))
                  .replace("/etc/supervisor/conf.d/comfyui.conf", str(inst["conf"]))
                  .replace(sm.COMFY_PYTHON, str(inst["tools"] / "py"))
                  .replace("/venv/main/bin/python", str(inst["tools"] / "py"))
                  .replace("/usr/local/bin/uv", str(inst["tools"] / "uv"))
                  .replace(sm.COMFY_LOG, str(inst["WS"] / "comfyui.log"))
                  .replace("/.provisioning", str(inst["PROV"])))
        r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60,
                           env=dict(os.environ, PATH=str(inst["tools"]) + os.pathsep + os.environ["PATH"]))
        return r.returncode, r.stdout + r.stderr
    return run


def argv_of(inst):
    t = inst["ARGV"].read_text().strip() if inst["ARGV"].is_file() else ""
    return json.loads(t) if t else None


def wait_for(cond, seconds=15):
    end = real_time.time() + seconds
    while real_time.time() < end:
        if cond():
            return True
        real_time.sleep(0.1)
    return False


def restarts(inst):
    return len(inst["RESTARTS"].read_text().splitlines()) if inst["RESTARTS"].is_file() else 0


def service(inst, action):
    subprocess.run(["bash", "-c", "PATH=%s:$PATH supervisorctl %s comfyui" % (shlex.quote(str(inst["tools"])), action)])


def stop(inst):
    if inst["PID"].is_file():
        subprocess.run(["bash", "-c", "kill $(cat %s) 2>/dev/null; true" % shlex.quote(str(inst["PID"]))])


def new_instance(name):
    """A new instance as on 9 Dec: the service already waits for provisioning (and read .env without SMACLE's line)."""
    inst = make_instance(name)
    inst["PROV"].write_text("")
    service(inst, "start")
    real_time.sleep(0.3)
    return inst


# 1. Control: .env ready before the service script reads it (an instance that is not new): the flag arrives, and
#    no restart is needed. Without this the test could not tell anything apart.
ok = make_instance("ready")
sm.run_remote = remote_for(ok)
try:
    state = sm.start_comfy("1")
    check(state == "started" and wait_for(lambda: argv_of(ok)) and FLAG in argv_of(ok) and restarts(ok) == 0,
          "control: with .env written before the start, ComfyUI starts with %s (state %s, argv %s)" % (FLAG, state, argv_of(ok)))
finally:
    stop(ok)

# 2. A new instance, the tunnel's route: start_comfy while provisioning, then again once provisioning is done (before
#    ComfyUI answers), then the watcher. ComfyUI must end up with the flag, after exactly one restart.
tun = new_instance("tunnel")
sm.run_remote = remote_for(tun)
sm._tunnel.update(instance="2", ready=False, comfy=None, opened=real_time.time(), problem=None)
threading.Timer(1.0, lambda: tun["PROV"].unlink()).start()          # provisioning ends a little later
try:
    said.clear()
    sm._start_comfy_for_tunnel("2")
    env_has_flag = FLAG in (tun["WS"] / ".env").read_text()
    got = wait_for(lambda: argv_of(tun) and FLAG in argv_of(tun), 20)
    real_time.sleep(1.5)                                              # time for a second, unwanted restart
    check(env_has_flag and got and restarts(tun) == 1,
          "a new instance, tunnel: ComfyUI ends up with %s after one restart (.env has it: %s; argv %s; restarts %d)"
          % (FLAG, env_has_flag, argv_of(tun), restarts(tun)))
    check(any("restarted once" in s and "attention" in s for s in said),
          "the console says once, in plain words, that ComfyUI was restarted for the attention choice: %r"
          % [s for s in said if "attention" in s.lower()][-3:])
    # 0.96.2 + (10 Dec): one line once ComfyUI is up after the restart, with what it says about itself
    up = [s for s in said if "is up:" in s]
    check(len(up) == 1 and "0.4.1" in up[0] and FLAG in up[0] and "live preview" in up[0] and "Test GPU" in up[0],
          "tunnel: one line once ComfyUI is up, with its version, attention flag, preview and GPU: %r" % up)
    # a manual Restart ComfyUI: again one such line, and no extra restart
    said.clear()
    before = restarts(tun)
    sm.ui_comfy_restart("2")
    wait_for(lambda: any("is up:" in s for s in said), 20)
    real_time.sleep(1.0)
    up = [s for s in said if "is up:" in s]
    check(len(up) == 1 and FLAG in up[0] and restarts(tun) == before + 1,
          "after Restart ComfyUI: one line once it is up, and only the one restart asked for: %r" % up)
finally:
    sm._tunnel.update(instance=None)
    stop(tun)

# 3. A new instance, package mode: before the ready line ComfyUI must run with the flag.
pkg = new_instance("package")
sm.run_remote = remote_for(pkg)
sm.get_instances = lambda: [{"id": 3}]
sm.is_running = lambda i: True
sm.ssh_address = lambda i: ("127.0.0.1", 22)
REAL_PACKAGE_PREVIEW = sm.vast_package_preview
sm.vast_package_preview = lambda iid, method, restart_anyway=False: "next-start"
sm.package_tunnel_command = lambda iid, port: ["sleep", "30"]
sm.comfy_answers = lambda port: argv_of(pkg) is not None
seen_at_ready = []
REAL_UP = sm.comfy_up_report


def stopping_at_ready(record):
    """0.98.5 (no hook in package mode any more): the "is up" look runs right before the ready line; after it, `record`
    notes what is there at that moment and package mode is stopped (enough for these checks)."""
    def up(iid):
        result = REAL_UP(iid)
        record()
        raise KeyboardInterrupt
    return up


def note_at_ready():
    seen_at_ready.append(argv_of(pkg))
    seen_at_ready.append([s for s in said if "is up:" in s])


threading.Timer(1.0, lambda: pkg["PROV"].unlink()).start()
said.clear()
try:
    try:
        sm.comfy_up_report = stopping_at_ready(note_at_ready)
        sm._run_package(["--port", "8199"])
    except KeyboardInterrupt:
        pass
    finally:
        sm.comfy_up_report = REAL_UP
    up = seen_at_ready[1] if len(seen_at_ready) > 1 else []
    check(len(up) == 1 and FLAG in up[0] and "0.4.1" in up[0],
          "package mode: one line before the ready line once ComfyUI is up, after the restart: %r" % up)
    check(seen_at_ready and seen_at_ready[0] and FLAG in seen_at_ready[0] and restarts(pkg) == 1,
          "a new instance, package mode: before the ready line ComfyUI runs with %s, after one restart (argv %s; restarts %d)"
          % (FLAG, seen_at_ready, restarts(pkg)))
finally:
    subprocess.run(["pkill", "-f", "^sleep 30$"])
    stop(pkg)

# 4-6. When not to restart: the flag is already there; ComfyUI is busy; no flag chosen ("auto")
settle = getattr(sm, "settle_attention", None)
for case, want in (("already", "ok"), ("busy", "busy"), ("auto", "none")):
    inst = make_instance("no-restart-" + case)
    sm.run_remote = remote_for(inst)
    try:
        if case == "already":
            sm.start_comfy("4")                                         # .env first, so it starts with the flag
        else:
            (inst["WS"] / ".env").write_text("")                        # started without the flag
            service(inst, "start")
        wait_for(lambda: argv_of(inst))
        if case == "busy":
            inst["BUSY"].write_text("")
        if case == "auto":
            sm.set_settings(attention="auto")
        said.clear()
        got = settle("4") if settle else None
        check(got == want and restarts(inst) == 0, "no restart when %s: %s (restarts %d)" % (case, got, restarts(inst)))
        if case == "busy":
            check(any("busy" in s and "Restart ComfyUI" in s for s in said),
                  "when busy, the log says the choice takes effect with the next Restart ComfyUI: %r" % said)
    finally:
        sm.set_settings(attention="sage")
        stop(inst)

# The line once ComfyUI is up takes no options at all (only the instance), so no prompt can reach it
import inspect
check(list(inspect.signature(sm.comfy_up_report).parameters) == ["instance_id"]
      and not any(w in inspect.getsource(sm.comfy_up_report) + sm.VAST_UP_REPORT for w in ("positive", "negative", "_gen")),
      "the line once ComfyUI is up is built from ComfyUI's own answer only, never from Generate's settings or prompt")

# 0.96.3: the line once ComfyUI is up also names SMACLE's version and the first 8 hex digits of the SHA256 of the
# smacle.py that runs, so a log shows which file was tested (the bridge mix-up of 17 Nov 2026)
import hashlib
import importlib.util
import shutil
import tempfile


def up_line(mod):
    lines = []
    old = mod.__dict__.get("print"), mod.run_remote
    mod.run_remote = lambda iid, cmd, timeout=None: (0, 'UP={"version": "0.4.1", "argv": ["main.py"], "gpu": "x"}\n')
    mod.print = lambda *a, **k: lines.append(" ".join(str(x) for x in a))
    try:
        mod.comfy_up_report("9")
    finally:
        mod.run_remote = old[1]
        if old[0] is None:
            del mod.print
        else:
            mod.print = old[0]
    return next((l for l in lines if "is up:" in l), "")


ROOT_FILE = sm.__file__
PAGES_FILE = Path(ROOT_FILE).with_name("smacle_pages.py")
own = hashlib.sha256(open(ROOT_FILE, "rb").read()).hexdigest()[:8]
own_pages = hashlib.sha256(PAGES_FILE.read_bytes()).hexdigest()[:8] if PAGES_FILE.is_file() else None
line = up_line(sm)
check(("SMACLE %s (file %s" % (sm.VERSION, own)) in line,
      "the line once ComfyUI is up names SMACLE's version and its file's fingerprint %s: %r" % (own, line))
# 0.98.3: the pages live in smacle_pages.py, so the line names that file's fingerprint too
check(own_pages and ("SMACLE %s (file %s, pages %s, " % (sm.VERSION, own, own_pages)) in line,
      "the line also names the fingerprint of smacle_pages.py (%s): %r" % (own_pages, line))
# 1.0.0: and of smacle_kobold.py, the third file that belongs with them
own_kobold = hashlib.sha256(Path(ROOT_FILE).with_name("smacle_kobold.py").read_bytes()).hexdigest()[:8]
check(("SMACLE %s (file %s, pages %s, kobold %s)." % (sm.VERSION, own, own_pages, own_kobold)) in line,
      "the line also names the fingerprint of smacle_kobold.py (%s): %r" % (own_kobold, line))
# a copy of smacle.py (and its pages) loaded as a module from another folder (as a launcher may run it): changed files
# give other fingerprints
side = Path(tempfile.mkdtemp(prefix="smacle-side-"))
shutil.copy(ROOT_FILE, side / "smacle.py")
with open(side / "smacle.py", "a") as f:
    f.write("\n# a changed copy (test)\n")
if PAGES_FILE.is_file():
    shutil.copy(PAGES_FILE, side / "smacle_pages.py")
    with open(side / "smacle_pages.py", "a") as f:
        f.write("\n# a changed copy (test)\n")
_cached_pages = sys.modules.pop("smacle_pages", None)      # so the copy imports the pages next to it
try:
    spec = importlib.util.spec_from_file_location("smacle_side", side / "smacle.py")
    changed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(changed)
finally:
    if _cached_pages is not None:
        sys.modules["smacle_pages"] = _cached_pages
other = hashlib.sha256((side / "smacle.py").read_bytes()).hexdigest()[:8]
other_pages = hashlib.sha256((side / "smacle_pages.py").read_bytes()).hexdigest()[:8] \
    if (side / "smacle_pages.py").is_file() else None
line2 = up_line(changed)
check(other != own and ("(file %s" % other) in line2,
      "loaded from another folder, a changed smacle.py shows its own fingerprint %s: %r" % (other, line2))
check(other_pages and other_pages != own_pages and ("(file %s, pages %s, " % (other, other_pages)) in line2,
      "loaded from another folder, the pages next to that copy are used and named (%s): %r" % (other_pages, line2))
# no file to read: "file unknown", never an error
changed.__dict__["__file__"] = str(side / "gone.py")
check(getattr(changed, "_own_file_hash", lambda: None)() == "unknown",
      "without a readable file the fingerprint is 'unknown', and nothing fails")
changed.__dict__["_PAGES_MODULE"] = types.SimpleNamespace(__file__=str(side / "gone_pages.py"))
check(getattr(changed, "_pages_file_hash", lambda: None)() == "unknown",
      "without a readable pages file its fingerprint is 'unknown', and nothing fails")
# 0.98.1 (outside review): with --preview-method twice in ComfyUI's arguments, the last one counts (as for ComfyUI
# itself and VAST_PREVIEW_CHECK), so the line names that one
_lines = []
_old = sm.run_remote, sm.__dict__.get("print")
sm.run_remote = lambda iid, cmd, timeout=None: (0, 'UP={"version": "0.4.1", "argv": ["main.py", "--preview-method", '
                                                  '"none", "--preview-method", "auto"], "gpu": "x"}\n')
sm.print = lambda *a, **k: _lines.append(" ".join(str(x) for x in a))
sm.comfy_up_report("6")
sm.run_remote, sm.print = _old[0], _old[1]
check(any("live preview auto" in l for l in _lines), "the line once ComfyUI is up names the last --preview-method: %r" % _lines)

# 8. 0.98.1 (outside review; read in the source, not seen): the launcher's --preview-method has the same problem as the
#    attention flag on a new instance (the service read .env before SMACLE's line was there). Once ComfyUI answers,
#    everything SMACLE wants on its command line is compared with its arguments, and it restarts at most once for all.
sm.vast_package_preview = REAL_PACKAGE_PREVIEW


def package_run(name, args):
    inst = new_instance(name)
    sm.run_remote = remote_for(inst)
    sm.comfy_answers = lambda port: argv_of(inst) is not None
    at_ready = []

    def stop_at_ready():
        at_ready.append(argv_of(inst))

    threading.Timer(1.0, lambda: inst["PROV"].unlink()).start()
    said.clear()
    try:
        try:
            sm.comfy_up_report = stopping_at_ready(stop_at_ready)
            sm._run_package(["--port", "8199"] + args)
        except KeyboardInterrupt:
            pass
        finally:
            sm.comfy_up_report = REAL_UP
    finally:
        subprocess.run(["pkill", "-f", "^sleep 30$"])
        real_time.sleep(1.0)                                          # time for a second, unwanted restart
        n = restarts(inst)
        stop(inst)
    return (at_ready[0] if at_ready else None), n, list(said)


def last_preview(argv):
    m = [argv[i + 1] for i in range(len(argv or []) - 1) if argv[i] == "--preview-method"]
    return m[-1] if m else None


sm.set_settings(attention="auto")
argv8, n8, said8 = package_run("preview-auto", ["--preview-method", "auto"])
check(last_preview(argv8) == "auto" and n8 == 1,
      "a new instance, attention auto: before the ready line ComfyUI runs with the launcher's --preview-method auto, "
      "after one restart (argv %s; restarts %d)" % (argv8, n8))
check(any("restarted once" in l and "live preview (auto)" in l for l in said8),
      "the console names the live preview as the reason for the restart: %r" % [l for l in said8 if "restart" in l])
sm.set_settings(attention="sage")
argv9, n9, said9 = package_run("preview-and-sage", ["--preview-method", "auto"])
check(argv9 and FLAG in argv9 and last_preview(argv9) == "auto" and n9 == 1
      and any("restarted once" in l and "attention" in l and "live preview (auto)" in l for l in said9),
      "attention and preview both missing on a new instance: one restart for both, both named (argv %s; restarts %d; %r)"
      % (argv9, n9, [l for l in said9 if "restart" in l]))
# the launcher asked for "none" while ComfyUI runs with another method: that counts as missing too; and arguments
# that cannot be read change nothing
sm.set_settings(attention="auto")
for case in ("none", "unreadable", "matches"):
    inst = make_instance("settle-" + case)
    sm.run_remote = remote_for(inst)
    try:
        (inst["WS"] / ".env").write_text('COMFYUI_ARGS="--port 18188 --preview-method latent2rgb --preview-method %s"\n'
                                         % ("auto" if case == "none" else "none"))
        service(inst, "start")
        wait_for(lambda: argv_of(inst))
        if case == "unreadable":
            inst["ARGV"].write_text("not json")
        said.clear()
        got = sm.settle_attention("10", **({"preview": "none"}))
        want = {"none": "restarted", "unreadable": "unknown", "matches": "ok"}[case]
        check(got == want and restarts(inst) == (1 if want == "restarted" else 0),
              "launcher asked for no preview, ComfyUI %s: %s (restarts %d)" % (
                  {"none": "runs with auto (the last of two)", "unreadable": "arguments cannot be read",
                   "matches": "runs with none (the last of two)"}[case], got, restarts(inst)))
    finally:
        stop(inst)
sm.set_settings(attention="sage")

# 7. The attention line could not be written (no ENV_OK): the log says so, nothing is guessed
said.clear()
sm._vast_prepare_report("5", "R4LFAILED\n")
check(any("attention" in s.lower() and "could not" in s.lower() for s in said),
      "without ENV_OK from the instance, the log says the attention choice could not be written: %r" % said)
said.clear()
sm._vast_prepare_report("5", "ENV_OK\n")
check(not any("could not" in s.lower() for s in said), "with ENV_OK nothing is said about it")

finish()
