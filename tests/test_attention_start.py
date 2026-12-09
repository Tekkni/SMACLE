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
        "  *system_stats*) [ -f %(ARGV)s ] || exit 7; printf '{\"system\": {\"argv\": %%s}}' \"$(cat %(ARGV)s)\";;\n"
        "  *queue*) [ -f %(ARGV)s ] || exit 7; if [ -f %(BUSY)s ]; then printf '{\"queue_running\": [[1]], \"queue_pending\": []}';"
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
finally:
    sm._tunnel.update(instance=None)
    stop(tun)

# 3. A new instance, package mode: before the ready line ComfyUI must run with the flag.
pkg = new_instance("package")
sm.run_remote = remote_for(pkg)
sm.get_instances = lambda: [{"id": 3}]
sm.is_running = lambda i: True
sm.ssh_address = lambda i: ("127.0.0.1", 22)
sm.vast_package_preview = lambda iid, method, restart_anyway=False: "next-start"
sm.package_tunnel_command = lambda iid, port: ["sleep", "30"]
sm.comfy_answers = lambda port: argv_of(pkg) is not None
seen_at_ready = []


def before_ready(iid, port):
    seen_at_ready.append(argv_of(pkg))
    raise KeyboardInterrupt                                           # enough: stop package mode here


threading.Timer(1.0, lambda: pkg["PROV"].unlink()).start()
try:
    try:
        sm._run_package(["--port", "8199"], before_ready)
    except KeyboardInterrupt:
        pass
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

# 7. The attention line could not be written (no ENV_OK): the log says so, nothing is guessed
said.clear()
sm._vast_prepare_report("5", "R4LFAILED\n")
check(any("attention" in s.lower() and "could not" in s.lower() for s in said),
      "without ENV_OK from the instance, the log says the attention choice could not be written: %r" % said)
said.clear()
sm._vast_prepare_report("5", "ENV_OK\n")
check(not any("could not" in s.lower() for s in said), "with ENV_OK nothing is said about it")

finish()
