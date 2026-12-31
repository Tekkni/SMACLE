"""Package mode (0.54.0): `python smacle.py --port <port>`, how a launcher such as Stability Matrix starts SMACLE
without swapping ComfyUI's main.py. The instance is simulated: a small local web server stands in for ComfyUI
behind the tunnel, a fake `ssh` stands in for the connection that follows ComfyUI's log."""
import io
import types
import json
import os
import socket
import stat
import subprocess
import sys
import threading
import time

from _helpers import ROOT, check, finish, fresh_home, load

HOME = fresh_home()
sm = load()

# 1. Which command lines start package mode
cases = {("smacle", "--port", "8189"): True, ("smacle", "--port=8189"): True, ("smacle", "package"): True,
         ("smacle", "package", "--port", "8189"): True, ("smacle", "--port", "8189", "--preview-method", "auto"): True,
         ("smacle",): False, ("smacle", "ui"): False, ("smacle", "--port", "8189", "tunnel"): False,
         ("smacle", "tunnel", "--port", "8189"): False, ("smacle", "--help"): False, ("smacle", "--version"): False}
wrong = [c for c, want in cases.items() if sm._is_package_launch(list(c)) != want]
check(not wrong, "package mode starts only for `--port ...` or `package ...` (wrong: %s)" % wrong)
check(sm.launch_port(["--port", "8191"]) == 8191 and sm.launch_port(["--port=8192"]) == 8192
      and sm.launch_port([]) == 8188, "the port comes from --port, else ComfyUI's default 8188")

# 2. Model names in ComfyUI's log (comfy/storage.py logs os.path.realpath)
lines = {"vast": "Model storage policy: fast_disk=False paths=['/workspace/ComfyUI/models/checkpoints/a/y.safetensors']",
         "vast-unet": "Model storage policy: fast_disk=False paths=['/workspace/ComfyUI/models/diffusion_models/z.safetensors']"}
found = {k: (sm.MODEL_LOADED.search(v) or [None, None])[1] for k, v in lines.items()}
check(found == {"vast": "a/y.safetensors", "vast-unet": "z.safetensors"}, "loaded models are recognised: %s" % found)
check(sm.MODEL_LOADED.search("paths=['/workspace/ComfyUI/models/loras/l.safetensors']") is None,
      "a LoRA is not taken for a model")
check(sm.package_log_line("To see the GUI go to: http://127.0.0.1:18188") ==
      "<< [instance] ComfyUI on the instance is ready at: http://127.0.0.1:18188",
      "ComfyUI's own ready line is reworded, so the launcher only sees SMACLE's")

# 3. Clean-up: only the temp folder; run the script in a local bash
script = sm.package_clean_script()
check(all((d in script) == d.rstrip("/").endswith("/temp") for d in sm.OUTPUT_DIRS),
      "the clean-up looks only in the temp folder")
root = HOME / "inst"
for name in ("output", "temp"):
    (root / name).mkdir(parents=True)
    for f in ("old.png", "new.png"):
        (root / name / f).write_bytes(b"x")
    old = time.time() - 10 * 60
    os.utime(root / name / "old.png", (old, old))
real_output_dirs = sm.OUTPUT_DIRS
sm.OUTPUT_DIRS = [str(root / "output"), str(root / "temp")]
out = subprocess.run(["bash", "-c", sm.package_clean_script()], capture_output=True, text=True).stdout.strip()
sm.OUTPUT_DIRS = real_output_dirs
left = sorted(str(p.relative_to(root)) for p in root.rglob("*.png"))
check(out == "1" and left == ["output/new.png", "output/old.png", "temp/new.png"],
      "the clean-up removes only old files in temp: %s, left %s" % (out, left))
# 0.68.1: after one minute instead of three, and never while ComfyUI is still working on a job
for f, age in (("minute_and_a_half.png", 90), ("half_minute.png", 30)):
    (root / "temp" / f).write_bytes(b"x")
    os.utime(root / "temp" / f, (time.time() - age, time.time() - age))
fake = HOME / "fakecurl"
fake.mkdir()
(fake / "curl").write_text('#!/bin/bash\ncase "$*" in */api/queue*) echo \'{"queue_running": [[1, "x"]], "queue_pending": []}\';; *) echo "404: Not Found";; esac\n')
(fake / "curl").chmod(0o755)
sm.OUTPUT_DIRS = [str(root / "output"), str(root / "temp")]
env = dict(os.environ, PATH=str(fake) + os.pathsep + os.environ["PATH"])
busy_out = subprocess.run(["bash", "-c", sm.package_clean_script()], capture_output=True, text=True, env=env).stdout.strip()
busy_left = sorted(p.name for p in (root / "temp").iterdir())
(fake / "curl").write_text('#!/bin/bash\ncase "$*" in */api/queue*) echo \'{"queue_running": [], "queue_pending": []}\';; *) echo "404: Not Found";; esac\n')
idle_out = subprocess.run(["bash", "-c", sm.package_clean_script()], capture_output=True, text=True, env=env).stdout.strip()
sm.OUTPUT_DIRS = real_output_dirs
idle_left = sorted(p.name for p in (root / "temp").iterdir())
check(sm.PACKAGE_CLEAN_MINUTES == 1 and busy_out == "0" and "minute_and_a_half.png" in busy_left
      and idle_out == "1" and idle_left == ["half_minute.png", "new.png"],
      "clean-up: older than a minute goes, younger stays, and nothing goes while ComfyUI has a job (%s %s / %s %s)"
      % (busy_out, busy_left, idle_out, idle_left))

# 4. The whole launch, with a simulated instance
def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


port = free_port()
fake_bin = HOME / "bin"
fake_bin.mkdir()
ssh = fake_bin / "ssh"
# follow_log's connection: a few lines of ComfyUI's log, among them text from a workflow
ssh.write_text("#!/bin/sh\nprintf 'Starting server\\nTo see the GUI go to: http://127.0.0.1:18188\\n"
               "got prompt PRIVATE-WORKFLOW-TEXT\\n'\nexec sleep 30\n")
ssh.chmod(ssh.stat().st_mode | stat.S_IEXEC)
os.environ["PATH"] = str(fake_bin) + os.pathsep + os.environ["PATH"]
sm.get_instances = lambda: [{"id": 7, "actual_status": "running", "ssh_host": "h", "ssh_port": 2}]
sm.ssh_target = lambda iid: ([], "root@instance")
sm.start_comfy = lambda iid: "already"
sm.package_clean = lambda iid: None
sm.cost_ticker = lambda iid: None                            # checked on its own below (13)
real_preview = sm.vast_package_preview
sm.vast_package_preview = lambda iid, method, **kw: "already"     # checked on its own below (9)
real_remote = sm.run_remote
asked_there = []
sm.run_remote = lambda iid, cmd, timeout=None: (asked_there.append(cmd), (0, "ENV_OK\n"))[1]      # RES4LYF / attention step: checked below (11)
# the "tunnel": ComfyUI's answer on the launcher's port
server = ("import http.server\nclass H(http.server.BaseHTTPRequestHandler):\n"
          "    def do_GET(self):\n        self.send_response(200); self.end_headers(); self.wfile.write(b'{}')\n"
          "    def log_message(self, *a): pass\nhttp.server.HTTPServer(('127.0.0.1', %d), H).serve_forever()\n" % port)
sm.package_tunnel_command = lambda iid, p: [sys.executable, "-c", server]
console, log = io.StringIO(), io.StringIO()
real_stdout = sys.stdout
sys.stdout = sm._Tee(console, log)
seen = {}
before = []
# 0.98.5: no hook in package mode any more; the test watches the "is up" look instead, which runs once ComfyUI answers
# through the tunnel and right before the ready line, and notes whether the ready line was printed by then
_real_up = sm.comfy_up_report


def _watch_up(iid):
    before.append((iid, "To see the GUI go to" in console.getvalue()))
    return _real_up(iid)


sm.comfy_up_report = _watch_up


def launch():
    seen["code"] = sm.run_package(["--port", str(port)])


worker = threading.Thread(target=launch, daemon=True)
worker.start()
ready = "To see the GUI go to: http://127.0.0.1:%d" % port
deadline = time.time() + 30
while time.time() < deadline and "PRIVATE-WORKFLOW-TEXT" not in console.getvalue():
    time.sleep(0.2)
text = console.getvalue()
check(ready in text.splitlines(), "the ready line is printed once ComfyUI answers through the tunnel")
check(asked_there.count("rm -f /root/.smacle/civitai.hdr /root/.smacle/hf.hdr") == 1,
      "package mode removes token files an earlier SMACLE left on the instance (1.1.4)")
check(text.count("To see the GUI go to") == 1, "ComfyUI's own ready line does not reach the launcher")
# 0.77.1 (seen by the author on a real launch, 29 November 2026: only the first line had its mark): the console is
# marked from SMACLE's first line on, not only once ComfyUI's log follows
_before_ready = [l for l in text[:text.index(ready)].split("\n") if l.strip()]
check(_before_ready and all(l.startswith(sm.MARK_SMACLE) for l in _before_ready)
      and any("Private tunnel" in l for l in _before_ready),
      "every line SMACLE prints before the ready line carries its mark: %r" % [l for l in _before_ready
                                                                             if not l.startswith(sm.MARK_SMACLE)][:3])
check(before == [("7", False)] and text.index("Private tunnel") < text.index(ready),
      "once ComfyUI answers through the tunnel, SMACLE looks at it once, before the ready line (%r)" % before)
check("<< [instance] got prompt PRIVATE-WORKFLOW-TEXT" in text and "PRIVATE-WORKFLOW-TEXT" not in log.getvalue()
      and ready in log.getvalue(), "ComfyUI's log lines are shown, but not kept in terminal.txt")
subprocess.run(["pkill", "-f", "serve_forever"], check=False)
worker.join(10)
sm.comfy_up_report = _real_up
sys.stdout = real_stdout
check(not worker.is_alive() and "ComfyUI keeps running on the instance" in console.getvalue(),
      "when the tunnel ends, package mode ends and says ComfyUI keeps running")
# 1.0.0 (the author, 13 December 2026, on Windows: "Tunnel closed (ssh exit code 4294967295)"): a plain sentence on
# the console; the exit code only in terminal.txt
_closed = [l for l in console.getvalue().splitlines() if "Tunnel closed" in l]
check(_closed == [sm.MARK_SMACLE + "Tunnel closed. ComfyUI keeps running on the instance."]
      and "exit code" not in console.getvalue() and "(the tunnel's ssh ended with exit code " in log.getvalue(),
      "the console says 'Tunnel closed.' without a number; the exit code is only in the log: %r" % _closed)

# 5. No running instance: exit code 1 and a sentence
sm.get_instances = lambda: []
try:
    sm.run_package(["--port", "8189"])
    check(False, "no instance: package mode should stop")
except SystemExit as err:
    check("No running Vast.ai instance" in str(err.code), "no running instance: a clear sentence, exit code 1")
    check(str(err.code).startswith(sm.MARK_SMACLE), "that sentence carries SMACLE's mark too (0.77.1): %r" % err.code)

# 8. 0.54.3: old log lines and new ones are told apart (old errors looked like new ones)
script = sm.follow_log_command("/var/log/my log.txt")
check(script.index("tail -n 15") < script.index(sm.LOG_NOW) < script.index("tail -n 0 -F") and "'/var/log/my log.txt'" in script,
      "the log starts with the old lines, then a marker, then only new lines")
check("tail -n 0 " in sm.follow_log_command("/x", 0) and sm.LOG_NOW not in sm.follow_log_command("/x", 0),
      "after a dropped connection no old lines are repeated, and no new-launch banner either")
rows = sm.NEW_LAUNCH_BANNER.split("\n")
check(len(rows) == 11 and len(set(map(len, rows))) == 1 and sm.NEW_LAUNCH_BANNER.isascii(),
      "the new-launch banner is 11 even rows of plain ASCII (since 0.77.1 with the marks explained)")

# 9. 0.55.0: the launcher's --preview-method on Vast.ai's image, through the image's .env file (run in a local bash)
sm.vast_package_preview = real_preview
sm.run_remote = real_remote
check(sm.launch_option(["--lowvram", "--preview-method", "auto"], "--preview-method") == "auto"
      and sm.launch_option(["--preview-method=taesd"], "--preview-method") == "taesd"
      and sm.launch_option(["--port", "8188"], "--preview-method") is None, "the launcher's preview option is read")
env = HOME / "ws" / ".env"
env.parent.mkdir()
env.write_text("HF_HOME=/x\n")
def sh(script):
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True).stdout
for _ in range(2):                                   # twice: still one line
    ok = sh(sm.vast_preview_env_script("auto", str(env)))
lines = env.read_text().splitlines()
check("ENV_OK" in ok and lines[0] == "HF_HOME=/x" and sum(sm.PREVIEW_MARK in l for l in lines) == 1,
      "one marked line is added to .env, other lines are kept, also when run twice")
plain = sh("set -a; . %s; echo \"$COMFYUI_ARGS\"" % env).strip()
own = sh("COMFYUI_ARGS='--port 18188 --mine'; set -a; . %s; echo \"$COMFYUI_ARGS\"" % env).strip()
check(plain == sm.VAST_DEFAULT_ARGS + " --preview-method auto" and own == "--port 18188 --mine --preview-method auto",
      "ComfyUI's arguments get the preview added, the image's own or a custom set kept: %r / %r" % (plain, own))
sh(sm.vast_preview_env_script(None, str(env)))
check(env.read_text().splitlines() == ["HF_HOME=/x"], "without the option SMACLE's line is removed again")
answers = []
def fake_remote(iid, cmd, timeout=None):
    answers.append(cmd)
    if "ENV_OK" in cmd:
        return 0, "ENV_OK\n"
    if "system_stats" in cmd:
        return 0, state_answer
    return 0, ""
sm.run_remote = fake_remote
for state_answer, want in (("METHOD=none\nQUEUE=0\n", "restarted"), ("METHOD=none\nQUEUE=2\n", "busy"),
                           ("METHOD=auto\nQUEUE=0\n", "already"), ("NOTRUNNING\n", "next-start")):
    answers.clear()
    got = sm.vast_package_preview("7", "auto")
    restarted = any("supervisorctl restart comfyui" in c for c in answers)
    check(got == want and restarted == (want == "restarted"), "preview %s: %s (restart: %s)" % (want, got, restarted))
check(sm.vast_package_preview("7", "bogus") == "unknown", "an unknown preview method changes nothing")
# the check script itself, against a fake curl that answers like ComfyUI (system_stats and queue)
fake = HOME / "bin2"
fake.mkdir()
(fake / "curl").write_text("#!/bin/sh\ncase \"$*\" in\n*/api/system_stats*) printf '%s' '{\"system\": {\"argv\": "
                           "[\"main.py\", \"--port\", \"18188\", \"--preview-method\", \"auto\"]}}';;\n"
                           "*/api/queue*) printf '%s' '{\"queue_running\": [[1]], \"queue_pending\": []}';;\nesac\n")
(fake / "curl").chmod(0o755)
out = subprocess.run(["bash", "-c", sm.VAST_PREVIEW_CHECK.replace("/venv/main/bin/python", sys.executable)],
                     capture_output=True, text=True, env=dict(os.environ, PATH=str(fake) + os.pathsep + os.environ["PATH"])).stdout
check(out.split() == ["METHOD=auto", "QUEUE=1"], "the check reads ComfyUI's start arguments and queue: %r" % out)

# 10. 0.55.1: options SMACLE uses are not listed as unused
opts = ["--lowvram", "--reserve-vram", "0.9", "--preview-method", "auto", "--port", "8188", "--directml"]
check(sm.unused_launch_options(opts, ("--port", "--preview-method")) == ["--lowvram", "--reserve-vram", "0.9", "--directml"]
      and sm.unused_launch_options(["--port=8188", "--preview-method=auto"], ("--port", "--preview-method")) == []
      and "--preview-method" in sm.unused_launch_options(opts, ("--port",)),
      "the console lists only the launch options SMACLE does not use")

# 11. 0.56.0: RES4LYF off by default and pinned; RES4LYF and the attention choice on Vast.ai's image
check(sm.res4lyf_wanted() is False, "RES4LYF is off unless switched on")
work = HOME / "prep"
(work / "ComfyUI" / "custom_nodes").mkdir(parents=True)
tools = HOME / "tools"
tools.mkdir()
(tools / "git").write_text('#!/bin/sh\n[ "$1" = init ] && mkdir -p "$3"; echo "$*" >> %s/git.log; exit 0\n' % tools)
(tools / "uv").write_text('#!/bin/sh\nexit ${UV_FAIL:-0}\n')
(tools / "py").write_text('#!/bin/sh\nexit ${IMPORT_FAIL:-0}\n')
for f in ("git", "uv", "py"):
    (tools / f).chmod(0o755)
def prepare(**env):
    script = (sm.vast_prepare_script().replace(sm.COMFY_DIR, str(work / "ComfyUI"))
              .replace("/etc/supervisor/conf.d/comfyui.conf", str(tools / "py"))      # any file that exists
              .replace(sm.COMFY_PYTHON, str(tools / "py")).replace("/usr/local/bin/uv", str(tools / "uv"))
              .replace("/workspace/.env", str(work / ".env")).replace(sm.RES4LYF_LOG, str(work / "r4l.log")))
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                          env=dict(os.environ, PATH=str(tools) + os.pathsep + os.environ["PATH"], **env)).stdout
sm.set_settings(res4lyf=True, attention="sage")
out = prepare()
r4l_dir = work / "ComfyUI" / "custom_nodes" / "RES4LYF"
check("R4LINSTALLED" in out and r4l_dir.is_dir() and sm.RES4LYF_COMMIT in (tools / "git.log").read_text(),
      "Vast.ai's image: RES4LYF is fetched at the fixed commit when switched on")
sh(sm.vast_preview_env_script("auto", str(work / ".env")))
both = sh("set -a; . %s; echo \"$COMFYUI_ARGS\"" % (work / ".env")).strip()
check("--use-sage-attention" in both and "--preview-method auto" in both and both.startswith(sm.VAST_DEFAULT_ARGS),
      "the attention choice and the preview each have their own line, and both reach ComfyUI: %r" % both)
out = prepare()
check("R4LINSTALLED" not in out, "RES4LYF that is already there is left alone")
import shutil
shutil.rmtree(r4l_dir)
out = prepare(UV_FAIL="1", IMPORT_FAIL="1")
check("R4LFAILED" in out and not r4l_dir.exists() and "NOATTN" in out and "--use-sage-attention" not in (work / ".env").read_text(),
      "a failed install leaves nothing behind, and an attention package that is missing is left out")
sm.set_settings(res4lyf=False, attention="auto")
answers.clear()
state_answer = "METHOD=auto\nQUEUE=0\n"
sm.run_remote = fake_remote
check(sm.vast_package_preview("7", "auto", restart_anyway=True) == "restarted",
      "package mode restarts once when RES4LYF was just installed, also when the preview was already on")
# 0.98.1 (outside review): the prepare script says with one word, NODESCHANGED, that a node pack ComfyUI loads only
# at start changed (installed or moved to another commit, RES4LYF or ComfyUI-GGUF, and any later pack), and package
# mode restarts for that, not only for a freshly installed RES4LYF
import contextlib as _ctx1
_real_gguf_log = sm.GGUF_LOG
sm.GGUF_LOG = str(work / "gguf.log")
gg_dir = work / "ComfyUI" / "custom_nodes" / "ComfyUI-GGUF"
sm.set_settings(res4lyf=False, gguf=True, attention="auto")
out_new = prepare()
out_same = prepare()
(tools / "git").write_text('#!/bin/sh\n[ "$1" = init ] && mkdir -p "$3"; [ "$3" = rev-parse ] && echo old; '
                           'echo "$*" >> %s/git.log; exit 0\n' % tools)
(gg_dir / ".git").mkdir(parents=True, exist_ok=True)
out_moved = prepare()
sm.set_settings(res4lyf=True)
out_both = prepare()
sm.set_settings(res4lyf=False, gguf=False)
sm.GGUF_LOG = _real_gguf_log
check("GGUFINSTALLED" in out_new and out_new.count("NODESCHANGED") == 1 and "NODESCHANGED" not in out_same
      and "GGUFSWITCHED" in out_moved and out_moved.count("NODESCHANGED") == 1 and out_both.count("NODESCHANGED") == 1,
      "the prepare script says NODESCHANGED once when a node pack was installed or moved, not when nothing changed: "
      "%r / %r / %r / %r" % (out_new, out_same, out_moved, out_both))
_asked = []
_saved1 = (sm.get_instances, sm.is_running, sm.ssh_address, sm.run_remote, sm.vast_package_preview, sm.start_comfy)
sm.get_instances = lambda: [{"id": 9}]
sm.is_running = lambda i: True
sm.ssh_address = lambda i: ("h", 2)
sm.run_remote = lambda iid, cmd, timeout=None: (0, "GGUFSWITCHED\nNODESCHANGED\nENV_OK\n")
sm.vast_package_preview = lambda iid, method, restart_anyway=False: (_asked.append(restart_anyway), "already")[1]
sm.start_comfy = lambda iid: "notemplate"
try:
    with _ctx1.redirect_stdout(io.StringIO()):
        sm._run_package(["--port", "8197"])
except SystemExit:
    pass
(sm.get_instances, sm.is_running, sm.ssh_address, sm.run_remote, sm.vast_package_preview, sm.start_comfy) = _saved1
check(_asked and _asked[0] and "ComfyUI-GGUF" in str(_asked[0]),
      "package mode asks for the one restart when ComfyUI-GGUF moved, and names it: %r" % _asked)
sm.run_remote = fake_remote
_said1 = io.StringIO()
with _ctx1.redirect_stdout(_said1):
    _r1 = sm.vast_package_preview("7", "auto", restart_anyway=["ComfyUI-GGUF"])
    _r2 = sm.vast_package_preview("7", "auto", restart_anyway=True)
_lines1 = [l for l in _said1.getvalue().splitlines() if "restarted once" in l]
check(_r1 == _r2 == "restarted" and len(_lines1) == 2 and "ComfyUI-GGUF" in _lines1[0] and "RES4LYF" not in _lines1[0]
      and "a node pack" in _lines1[1] and "RES4LYF" not in _lines1[1],
      "the restart line names what changed (the pack, or 'a node pack'), not always RES4LYF: %r" % _lines1)
sm._tunnel["instance"] = "8"
seen_cmd = []
sm.run_remote = lambda iid, cmd, timeout=None: (seen_cmd.append(cmd), (0, "HAVE sageattention\n"))[1]
got = sm.ui_attention_check()
check(got["sage"] and sm.COMFY_PYTHON in seen_cmd[-1] and "Packages" not in seen_cmd[-1],
      "the attention check looks in Vast.ai's image's own Python")
sm.run_remote = real_remote

# 12. 0.57.0: showing which attention ComfyUI really uses (its own log), and when it falls back
log = HOME / "comfy.log"
log.write_text("\x1b[32m[INFO]\x1b[0m Using Flash Attention\nError running sage attention: old\n"     # an earlier start
               "\x1b[32m[INFO]\x1b[0m Using sage attention\nUsing pytorch attention in VAE\nPrompt executed in 15 s\n")
out = subprocess.run(["bash", "-c", sm.attention_lookup_script(str(log))], capture_output=True, text=True).stdout
check(sm.parse_attention(out) == ("sage", False), "after the last start: sage, no fall-back (an older start and the VAE line ignored): %r" % out)
with open(log, "a") as fh:
    fh.write("\x1b[31m[ERROR]\x1b[0m Error running sage attention: boom, using pytorch attention instead.\n")
out = subprocess.run(["bash", "-c", sm.attention_lookup_script(str(log))], capture_output=True, text=True).stdout
check(sm.parse_attention(out) == ("sage", True) and "failed for some steps" in sm.attention_text("sage", True),
      "a fall-back after the last start is reported")
check(sm.parse_attention("ATTN=\n") == (None, False) and sm.attention_text(None, False) is None, "no start line: not known")
first = sm.attention_fallback_notice("[ERROR] Error running sage attention: x, using pytorch attention instead.")
again = sm.attention_fallback_notice("[ERROR] Error running sage attention: y, using pytorch attention instead.")
check(first and "SageAttention failed" in first and again is None and sm.attention_fallback_notice("got prompt") is None,
      "the console says a fall-back once per launch, not for every step")
check(sm.used_launch_options(opts, ("--port", "--preview-method")) == ["--preview-method", "auto", "--port", "8188"],
      "the console also lists the launch options SMACLE does use")

# 13. 0.58.0: the cost line, rewritten in place, never written over, not in terminal.txt
screen, kept = io.StringIO(), io.StringIO()
ticker = sm._TickerConsole(sm._Tee(screen, kept))
real_out = sys.stdout
sys.stdout = ticker
ticker.ticker("[SMACLE] costs A long")
ticker.ticker("[SMACLE] costs B")
print("[SMACLE] a note")
sm._console_write("<< [instance] a log line\n")
ticker.ticker("[SMACLE] costs C")
sys.stdout = real_out
check(screen.getvalue() == "\r>> [SMACLE]   costs A long\r>> [SMACLE]   costs B     \n>> [SMACLE]   a note\n"
      "<< [instance] a log line\n\r>> [SMACLE]   costs C",
      "the cost line is rewritten in place and ended before anything else is printed: %r" % screen.getvalue())
check("costs" not in kept.getvalue() and "a note" in kept.getvalue(), "the cost line is not kept in terminal.txt")
sm.get_instances = lambda: [{"id": 7, "num_gpus": 1, "gpu_name": "RTX 5080", "dph_total": 0.3123}]
sm.ui_costs = lambda: {"spent": 0.0541, "balance": 12.345, "hours_left": 39.5, "auto_topup": False}
sm.set_settings(auto_stop_enabled=True, auto_stop_minutes=30)
line = sm.cost_ticker_text("7")
check(line.startswith("[SMACLE] 1x RTX 5080 $0.312/h | this launch $0.054 | balance $12.35 (about 39.5 h) | auto top-up OFF | auto-stop on, 30 min")
      and line.isascii(), "the cost line has the same facts as Generate's strip: %r" % line)
def no_answer():
    raise sm.UiError("down")
sm.ui_costs = no_answer
check("could not be asked" in sm.cost_ticker_text("7"), "when Vast.ai does not answer, the line says so")

# 14. 0.58.1: stopping an instance asks first
stop_fn = sm.UI_PAGE[sm.UI_PAGE.index("async function stopInstance("):]
check(">Stop instance</button>" in sm.UI_PAGE and "act(\\'stop\\'" not in sm.UI_PAGE
      and stop_fn.index("confirm(") < stop_fn.index('act("stop"'), "Stop instance asks before it stops anything")

# 15. 0.58.3: the disclaimer says SMACLE is not an official Stability Matrix product, everywhere it is shown
check("not an official Stability Matrix product" in sm.DISCLAIMER_HTML
      and "not an official Stability Matrix product" in sm.UI_PAGE
      and "not an official Stability Matrix product" in (ROOT / "DISCLAIMER.md").read_text(encoding="utf-8"),
      "the disclaimer says SMACLE is not an official Stability Matrix product (screen, first start, DISCLAIMER.md)")
# 0.98.2 (the author, 13 December 2026): no Stability Matrix package exists yet, so the disclaimer no longer says
# SMACLE is made to work with Inference; the same sentence in both places
NEW_DISCLAIMER = ("SMACLE is not an official Stability Matrix product; it is its own program, to be used by itself as a "
                  "simple text-to-image tool (SMACLE Generate), and built so that Stability Matrix's Inference can use it "
                  "through a package of its own, which does not exist yet.")
_flat = lambda t: " ".join(t.split())
check(NEW_DISCLAIMER in _flat(sm.DISCLAIMER_HTML) and NEW_DISCLAIMER in _flat(sm.UI_PAGE)
      and "made to work with" not in sm.DISCLAIMER_HTML and "made to work with" not in sm.UI_PAGE,
      "the disclaimer says Inference can use SMACLE only through a package that does not exist yet (first start and screen)")

# 16. 0.59.0: the image folder: chosen at first start; on Linux it follows the desktop's own pictures folder
xdg = HOME / "bin3"
xdg.mkdir()
(xdg / "xdg-user-dir").write_text("#!/bin/sh\necho %s/Afbeeldingen\n" % HOME)
(xdg / "xdg-user-dir").chmod(0o755)
saved_path = os.environ["PATH"]
os.environ["PATH"] = str(xdg) + os.pathsep + saved_path
check(sm.default_pictures_folder() == HOME / "Afbeeldingen" / "SMACLE", "Linux: the desktop's pictures folder (e.g. Afbeeldingen)")
os.environ["PATH"] = "/nonexistent"
check(sm.default_pictures_folder() == HOME / "Pictures" / "SMACLE", "without xdg-user-dir: Pictures, as before")
os.environ["PATH"] = saved_path
first = sm.UI_PAGE[sm.UI_PAGE.index("function showDisclaimer"):]
first = first[:first.index("// ---- Attention choice ----")]
check('id="first-folder"' in first and first.index('act("outputs-folder"') < first.index('act("accept-disclaimer")'),
      "the first-start window asks for the image folder and saves it before accepting")

# 17. 0.60.0: attaching SMACLE's key to an instance that existed before it, from the screen
check('id="keybox"' in sm.UI_PAGE and ">Attach SMACLE's key</button>" in sm.UI_PAGE and 'act("attach-key"' in sm.UI_PAGE
      and '\\"' not in sm.UI_PAGE[sm.UI_PAGE.index('id="keybox"'):sm.UI_PAGE.index('</details>', sm.UI_PAGE.index('id="keybox"'))],
      "the main screen has its own section, with an explanation, to attach SMACLE's key to an instance")
check("kb.open = true" in sm.UI_PAGE, "the key section opens by itself when SMACLE shows the key hint")
check("Attach SMACLE's key" in sm.ssh_key_hint("root@1.2.3.4: Permission denied (publickey).")
      and sm.ssh_key_hint("Connection timed out") == "", "a refused key points to that button, other errors do not")
sm.run_remote = lambda iid, cmd, timeout=None: (255, "root@1.2.3.4: Permission denied (publickey).")
try:
    sm.check_template("21")
    check(False, "a refused key should stop")
except SystemExit as err:
    check("Attach SMACLE's key" in str(err.code), "looking at an instance that refuses the key says what to do")
sm.run_remote = real_remote

# 18. 0.60.0: one-time notices in SMACLE Generate (an unwanted image; the first batch), remembered per installation
sm.save_settings({})
sm.notice_seen("unwanted"); sm.notice_seen("unwanted"); sm.notice_seen("batch")
check(sm.load_settings().get("notices_seen") == ["unwanted", "batch"], "a seen notice is remembered once, per installation")
try:
    sm.notice_seen("../anything"); bad = False
except sm.UiError:
    bad = True
check(bad and sm.load_settings().get("notices_seen") == ["unwanted", "batch"], "an unknown notice name is refused")
check('id="notice-unwanted"' in sm.GEN_PAGE and 'id="notice-batch"' in sm.GEN_PAGE and "Only for images made in SMACLE Generate"
      in sm.GEN_PAGE and 'oninput="batchNotice()"' in sm.GEN_PAGE, "Generate has both notices, the first saying what it covers")

# 19. 0.60.0: model list - select / deselect all, and one step of undo for the remove button
sm.save_settings({"models": [{"id": "a", "name": "A", "selected": False}, {"id": "b", "name": "B", "selected": True},
                             {"id": "c", "name": "C", "selected": False}]})
sm.ui_models_select_all({"selected": True, "ids": ["a", "c"]})
check([m["selected"] for m in sm.load_settings()["models"]] == [True, True, True],
      "Select all ticks the models the screen names and leaves the others (on the instance) as they were "
      "(since 0.76.1; until then it unticked them, against 0.66.0's hidden tick)")
sm.ui_models_select_all({"selected": False})
check(not any(m["selected"] for m in sm.load_settings()["models"]), "Deselect all unticks every model")
sm.ui_models_remove({"id": "b"})
check([m["id"] for m in sm.load_settings()["models"]] == ["a", "c"], "remove takes the model out of the list")
check("B is back" in sm.ui_models_undo_remove() and [m["id"] for m in sm.load_settings()["models"]] == ["a", "b", "c"],
      "undo puts it back in its old place")
try:
    sm.ui_models_undo_remove(); twice = False
except sm.UiError:
    twice = True
check(twice and len(sm.load_settings()["models"]) == 3, "undo works once; a second undo adds nothing")
check('id="m-sort"' in sm.UI_PAGE and 'typesize: (a, b) => typ(a) - typ(b) || big(a, b)' in sm.UI_PAGE,
      "the model list can be sorted by size, type, and type then size")

# 20. 0.60.0: ticked models download smallest first (unknown sizes last)
sm.save_settings({"models": [{"id": "big", "size": 7e9, "filename": "big.safetensors"},
                             {"id": "nos", "filename": "nos.safetensors"},
                             {"id": "small", "size": 2e8, "filename": "small.safetensors"}]})
sm._model_target = lambda: "1"
sm._upload_token_headers = lambda iid: None
sm._dl["queue"].clear(); sm._dl["jobs"].clear()
real_thread = sm.threading.Thread
sm.threading.Thread = lambda *a, **k: type("T", (), {"start": lambda self: None, "is_alive": lambda self: True})()
try:
    sm.ui_models_download({"ids": ["big", "nos", "small"]})
finally:
    sm.threading.Thread = real_thread
check(sm._dl["queue"] == ["small", "big", "nos"], "ticked models download smallest first, unknown sizes last")

# 21. 0.60.0: maker's notes for a LoRA: only the page's numbers are used, the request goes to SMACLE's own Civitai site
asked = []
real_web = sm._web
sm._web = lambda url, token=None, **k: (asked.append(url) or (200, {}, json.dumps({"name": "L", "description": "<p>Recommended weight 0.8</p><p>Nice dog</p>",
                                        "modelVersions": [{"id": 22, "name": "v1", "images": []}]}).encode()))
sm.save_settings({})
try:
    notes = sm.ui_maker_notes({"page": "https://evil.example/models/11?modelVersionId=22"})
finally:
    sm._web = real_web
check(asked == ["https://civitai.com/api/v1/models/11"] and notes["page"].startswith("https://civitai.com/models/11?")
      and notes["lines"] == ["Recommended weight 0.8"], "a LoRA's maker's notes are read from Civitai itself, with the settings lines")
try:
    sm.ui_maker_notes({"page": "https://huggingface.co/x/y/blob/main/l.safetensors"}); refused = False
except sm.UiError as e:
    refused = "LoRA" in str(e)
check(refused, "a LoRA page that is not on Civitai gives a plain message")
check("showNotes(' +" in sm.GEN_PAGE and 'id="lora-notes"' in sm.GEN_PAGE, "each LoRA with a known page has a notes link")
check("full text</summary>" not in sm.GEN_PAGE and "Checkpoint maker's notes" in sm.GEN_PAGE
      and sm.GEN_PAGE.count("hideLoraNotes()") >= 3, "notes show only settings lines (else: see the model page), the "
      "checkpoint button says what it is for, and changing the LoRAs closes their notes")
check("function loraRange(name)" in sm.GEN_PAGE and "smacle-lora-range" in sm.GEN_PAGE and 'loraRangeSet(sel.value, "user"' in sm.GEN_PAGE,
      "a slider LoRA's range follows the maker's notes or the user's own bigger value, remembered per LoRA")

# 23. 0.60.0: "Use these settings" (A7): only the example images' values, in ComfyUI's own names
check(sm.comfy_sampler("DPM++ 2M Karras") == ("dpmpp_2m", "karras") and sm.comfy_sampler("Euler a") == ("euler_ancestral", None)
      and sm.comfy_sampler("Some Unknown Sampler") == (None, None), "Civitai's sampler names become ComfyUI's; unknown ones fill nothing")
use = sm._example_use([{"sampler": "DPM++ 2M Karras", "steps": 30, "cfgScale": "5.5", "Size": "832x1216", "Clip skip": "2",
                        "prompt": "never taken"}])
check(use == {"sampler": "dpmpp_2m", "scheduler": "karras", "steps": 30, "cfg": 5.5, "clip_skip": 2, "width": 832, "height": 1216},
      "the most common example values are offered as Generate's fields, and never a prompt")
check("useExampleSettings(ex.use)" in sm.GEN_PAGE and "!loraPage && ex.use" in sm.GEN_PAGE,
      "the button is only in the checkpoint's notes and acts only on a click")

# 24. 0.60.0: opt-in auto-start with SMACLE Generate
opened = []
real_open = sm.ui_open_tunnel
sm.ui_open_tunnel = lambda iid: opened.append(iid)
sm.save_settings({})
check(sm.autostart_page("U") == "U" and not opened, "auto-start is off by default: the main screen opens")
sm.set_autostart("5")
sm.get_instances = lambda: [{"id": 5}]
sm.is_running = lambda i: True
sm.ssh_address = lambda i: ("h", 1)
check(sm.autostart_page("U") == "U/generate" and opened == ["5"], "with a running chosen instance: tunnel and Generate")
sm.is_running = lambda i: False
opened.clear()
check(sm.autostart_page("U") == "U" and not opened and sm.load_settings().get("autostart") == "5",
      "a stopped instance is never started: the main screen opens, the choice stays")
sm.get_instances = lambda: []
check(sm.autostart_page("U") == "U" and sm.load_settings().get("autostart") is None,
      "a deleted instance switches auto-start off")
sm.ui_open_tunnel = real_open
check('id="working-on"' in sm.GEN_PAGE and "https://cloud.vast.ai/instances/" in sm.GEN_PAGE,
      "SMACLE Generate says which instance it works on, with a link to Vast.ai's instance overview")
check("left after the download: <b>" in sm.UI_PAGE and "Free on the instance afterwards" in sm.UI_PAGE,
      "the model list shows what is left on the instance after the ticked downloads")

# 25. 0.60.0: a settings line that stops before its value takes the value from the next line(s)
check(sm._settings_lines(sm._html_text("<p>The recommended number of sampling steps is</p><ul><li>30-50</li></ul>"))
      == ["The recommended number of sampling steps is 30-50"], "a sentence that ends before its number gets the number")
check(sm._settings_lines(sm._html_text("<table><tr><td>Steps</td></tr><tr><td>35</td></tr></table>")) == ["Steps 35"],
      "a table cell with only the setting's name gets the next cell's value")
check(sm._settings_lines(sm._html_text("<p>Sampler: er_sde</p><p>Nice art</p>")) == ["Sampler: er_sde"],
      "a complete line is not glued to the next one")

# 26. 0.60.0: a small Ko-fi link (A8) at the bottom of both pages and in the first-start window
check(sm.UI_PAGE.count("__KOFI__") == 1 and sm.GEN_PAGE.count("__KOFI__") == 1 and "ko-fi.com/thetekknician" in sm.KOFI_HTML
      and "ko-fi.com/thetekknician" in sm.UI_PAGE, "both pages and the first-start window have the Ko-fi link")
# 1.0.1 (the author, 20 December 2026; rule 8's one exception for this link): next to Ko-fi the author's Vast.ai
# referral link, with the 3% said plainly; only a link the user may click, no claim that it costs the user nothing
_REF = "https://cloud.vast.ai/?ref_id=668527"
_first = sm.UI_PAGE[sm.UI_PAGE.index("You see this window once"):]
_first = _first[:_first.index("</p>")]
check(getattr(sm, "VAST_REF_URL", None) == _REF and sm.KOFI_HTML.count('href="%s" target="_blank" rel="noopener"' % _REF) == 1
      and "3%" in sm.KOFI_HTML and "ko-fi.com/thetekknician" in sm.KOFI_HTML
      and _first.count('href="%s" target="_blank" rel="noopener"' % _REF) == 1 and "3%" in _first
      and not any(w in (sm.KOFI_HTML + _first).lower() for w in ("free for you", "costs you nothing", "no extra cost")),
      "the bottom of both pages and the first-start window also have the Vast.ai referral link, with the 3% explained")
_src = open(sm.__file__, encoding="utf-8").read() + open(os.path.join(os.path.dirname(sm.__file__), "smacle_pages.py"), encoding="utf-8").read()
check(_src.count("ref_id=668527") == 2 and "window.open(" not in _src.split("ref_id")[0][-400:],
      "the referral link is written in two places only (the constant and the first-start window), as a plain link")

# 27. 0.61.0: ComfyUI's progress bars are rewritten in place in the launcher's console
raw = io.StringIO()
con = sm._TickerConsole(raw)
real_out, sys.stdout = sys.stdout, con
try:
    pieces, rest = sm.log_pieces(b"got prompt\n\r 33%|###3      | 1/3 [00:01<00:02]\r100%|##########| 3/3 [00:03<00:00]\n"
                                 b"Prompt executed in 3.1 seconds\nhalf")
    for piece, end in pieces:
        if piece.strip():
            sm.show_log_piece(piece.decode().rstrip(), end)
finally:
    sys.stdout = real_out
shown = raw.getvalue()
check(rest == b"half" and shown.count("\n") == 3 and "\r<< [instance] 100%" in shown
      and shown.endswith("<< [instance] Prompt executed in 3.1 seconds\n"),
      "progress bar updates share one console line; the finished bar stays, normal lines get their own")

# 28. 0.61.0: very long log lines are cut short in the console; colour codes leave the log viewer
long = "\x1b[33m[WARNING]\x1b[0m unet unexpected: [" + "'anima.weight', " * 800 + "]"
short = sm.package_log_line(long)
check(len(short) < 450 and "more characters; the full line is in ComfyUI's log" in short and "\x1b" not in short,
      "a line of thousands of characters is cut short in the console, with how much was left out")
check(sm.package_log_line("\x1b[32m[INFO]\x1b[0m got prompt") == "<< [instance] \x1b[32m[INFO]\x1b[0m got prompt",
      "normal lines keep their colours for the launcher's console")
check(sm.ANSI_CODES.sub("", "\x1b[32m[INFO]\x1b[0m got prompt") == "[INFO] got prompt", "colour codes can be taken out")

# 29. 0.61.0: Linux for advanced users
real_platform = sm.sys.platform
try:
    sm.sys.platform = "linux"
    linux = sm.ssh_tools_hint()
    sm.sys.platform = "win32"
    windows = sm.ssh_tools_hint()
finally:
    sm.sys.platform = real_platform
check("openssh" in linux.lower() and "Windows" not in linux and "Optional features" in windows,
      "the missing-ssh message fits the system: Windows' optional feature, or the distribution's OpenSSH package")
check((ROOT / "smacle.sh").is_file() and "python3 smacle.py" in (ROOT / "smacle.sh").read_text()
      and "Terminal=true" in (ROOT / "smacle.sh").read_text() and not (ROOT / "SMACLE.desktop").exists(),
      "Linux has a starter script that also puts SMACLE in the applications menu (no loose .desktop file)")
check('<span>Install <b>RES4LYF</b>' in sm.UI_PAGE, "the RES4LYF label is one piece of text next to its tick box")

# 30. 0.61.1: the set-up card links to Vast.ai's Keys page
check(sm.UI_PAGE.count("VAST_KEYS_URL") >= 3 and "https://cloud.vast.ai/manage-keys/" in sm.UI_PAGE,
      "the set-up card links to Vast.ai's Keys page for the API key and the SSH key")

# 31. 0.62.0: a crash of ComfyUI on start is recognised at once (seen on 19 November 2026: the GPU had gone away)
gpu_log = ("** ComfyUI startup time: 2026-11-19 16:30:52\nUserWarning: CUDA initialization: CUDA unknown error\n"
           "Traceback (most recent call last):\n  File \"/workspace/ComfyUI/main.py\", line 268, in <module>\n"
           "RuntimeError: CUDA unknown error - this may be due to an incorrectly set up environment\n")
check("cannot find the instance's GPU" in (sm.comfy_start_problem(gpu_log) or ""), "a GPU that is gone is named as such")
node_log = ("** ComfyUI startup time: x\nTraceback (most recent call last):\n  File \"/w/nodes.py\", line 2\n"
            "ModuleNotFoundError: No module named 'foo'\nCannot import /w/custom_nodes/foo\n")
check(sm.comfy_start_problem(node_log) is None, "a custom node that fails to load is not taken for a crash")
check(sm.comfy_start_problem(gpu_log + "** ComfyUI startup time: later\nloading\n") is None
      and sm.comfy_start_problem(gpu_log.replace("Traceback", "To see the GUI go to: x\nTraceback")) is not None,
      "only the latest start counts")
check("ModuleNotFoundError: No module named 'foo'" in sm.comfy_start_problem(node_log.replace("nodes.py", "main.py")),
      "another crash shows its own error line")
check('id="key-wait"' in sm.UI_PAGE and "Ready: open the tunnel now." in sm.UI_PAGE,
      "attaching the key shows a half-minute countdown")
wait_text = sm.UI_PAGE[sm.UI_PAGE.index("function waitText"):sm.UI_PAGE.index("async function comfyLog")]
check("Show ComfyUI log" not in wait_text, "the waiting messages do not add a second Show ComfyUI log button")

# 32. 0.62.0: RES4LYF - say when a newer version exists, use it only on purpose, and go back
sm.save_settings({})
check(sm.res4lyf_commit() == sm.RES4LYF_COMMIT, "the checked RES4LYF version is used unless the user chose otherwise")
try:
    sm.ui_res4lyf_use({"newest": True}); refused = False
except sm.UiError:
    refused = True
check(refused and sm.res4lyf_commit() == sm.RES4LYF_COMMIT, "the newest can only be chosen after GitHub named it")
sm._r4l_latest["sha"] = "a" * 40
sm.ui_res4lyf_use({"newest": True})
check(sm.res4lyf_commit() == "a" * 40 and "R4L_SHA=" + "a" * 40 in sm.vast_prepare_script(),
      "after choosing, the newest commit goes into the script for the instance")
sm.ui_res4lyf_use({"newest": False})
check(sm.res4lyf_commit() == sm.RES4LYF_COMMIT, "going back to the checked version works")
sm.save_settings({"res4lyf_commit": "x; rm -rf /"})
check(sm.res4lyf_commit() == sm.RES4LYF_COMMIT, "anything but a plain commit id in the settings is ignored")
script = sm.vast_prepare_script()
check('"$R4L_SHA"' in sm.res4lyf_fetch('"$D"') and "R4LSWITCHED" in script and "rev-parse HEAD" in script,
      "an existing RES4LYF is moved to the chosen commit when it differs")
check("Close tunnel" in sm.ssh_busy_hint("Could not look at instance 1 over SSH: timed out")
      and sm.ssh_busy_hint("Permission denied (publickey)") == "", "a launcher's SSH time-out points to SMACLE's own open tunnel")

# 33. 0.62.0 (A3): after a download, a file that is plainly something else is moved to its own folder
import struct as _struct
import tempfile as _tempfile
from pathlib import Path
_root = Path(_tempfile.mkdtemp())
def _st(path, keys):
    path.parent.mkdir(parents=True, exist_ok=True)
    head = json.dumps({k: {"dtype": "F16", "shape": [1], "data_offsets": [0, 2]} for k in keys}).encode()
    path.write_bytes(_struct.pack("<Q", len(head)) + head + b"\0\0")
_st(_root / "StableDiffusion" / "qwen_te.safetensors", ["model.embed_tokens.weight", "model.layers.0.mlp.up_proj.weight"])
_st(_root / "StableDiffusion" / "real_ckpt.safetensors", ["model.diffusion_model.x", "first_stage_model.y"])
real_rp, real_rr, real_mf = sm._remote_path, sm.run_remote, sm.model_folder
sm._remote_path = lambda m: str(_root / m["category"] / m["filename"])
sm.run_remote = lambda iid, cmd, timeout=None: (lambda r: (r.returncode, r.stdout))(
    subprocess.run(["bash", "-c", cmd], capture_output=True, text=True))
sm.model_folder = lambda category: category
sm.save_settings({"models": [{"id": "te", "filename": "qwen_te.safetensors", "category": "StableDiffusion"},
                             {"id": "ck", "filename": "real_ckpt.safetensors", "category": "StableDiffusion"}]})
try:
    moved = sm.place_model(sm._models()[0], "1")
    kept = sm.place_model(sm._models()[1], "1")
finally:
    sm._remote_path, sm.run_remote, sm.model_folder = real_rp, real_rr, real_mf
check(moved == "TextEncoders" and (_root / "TextEncoders" / "qwen_te.safetensors").is_file()
      and not (_root / "StableDiffusion" / "qwen_te.safetensors").exists()
      and sm._models()[0]["category"] == "TextEncoders", "a text encoder listed as a checkpoint is moved and the list corrected")
check(kept is None and (_root / "StableDiffusion" / "real_ckpt.safetensors").is_file()
      and sm._models()[1]["category"] == "StableDiffusion", "a real checkpoint stays where it is")
_st(_root / "Lora" / "2x-AnimeSharpV4_RCAN.safetensors", ["head.0.weight", "body.0.body.0.weight", "tail.0.weight"])
_st(_root / "Lora" / "upscale_detail_lora.safetensors", ["lora_unet_x.lora_down.weight"])
sm._remote_path = lambda m: str(_root / m["category"] / m["filename"])
sm.run_remote = lambda iid, cmd, timeout=None: (lambda r: (r.returncode, r.stdout))(
    subprocess.run(["bash", "-c", cmd], capture_output=True, text=True))
sm.model_folder = lambda category: category
sm.save_settings({"models": [{"id": "up", "filename": "2x-AnimeSharpV4_RCAN.safetensors", "category": "Lora"},
                             {"id": "lo", "filename": "upscale_detail_lora.safetensors", "category": "Lora"}]})
try:
    up = sm.place_model(sm._models()[0], "1")
    lo = sm.place_model(sm._models()[1], "1")
finally:
    sm._remote_path, sm.run_remote, sm.model_folder = real_rp, real_rr, real_mf
check(up == "ESRGAN" and (_root / "ESRGAN" / "2x-AnimeSharpV4_RCAN.safetensors").is_file() and lo is None,
      "an upscaler listed as a LoRA is moved by its name; a real LoRA with 'upscale' in its name stays a LoRA")

# 34. 0.62.0: changing a type in the list also moves the file on the instance (the author's find, 19 November 2026)
_st(_root / "Lora" / "4x_test.safetensors", ["head.0.weight"])
sm._remote_path = lambda m: str(_root / m["category"] / m["filename"])
sm.run_remote = lambda iid, cmd, timeout=None: (lambda r: (r.returncode, r.stdout))(
    subprocess.run(["bash", "-c", cmd], capture_output=True, text=True))
sm.model_folder = lambda category: category
real_target = sm._model_target
sm._model_target = lambda: "1"
sm.save_settings({"models": [{"id": "t", "filename": "4x_test.safetensors", "category": "Lora"}]})
try:
    said = sm.ui_models_update({"id": "t", "category": "ESRGAN"})
    again = sm.ui_models_update({"id": "t", "selected": True})
finally:
    sm._remote_path, sm.run_remote, sm.model_folder, sm._model_target = real_rp, real_rr, real_mf, real_target
check(said and "Moved" in said and (_root / "ESRGAN" / "4x_test.safetensors").is_file()
      and not (_root / "Lora" / "4x_test.safetensors").exists() and again is None,
      "a type changed in the list moves the file on the instance too; ticking it moves nothing")

# 35. 0.62.0: SMACLE Generate can enlarge the finished image with an upscale model
_o = dict(sm.GEN_DEFAULTS, model="m.safetensors", ws_save=True)
plain = sm.build_graph(dict(_o), 1, "x")
big = sm.build_graph(dict(_o, upscaler="2x-AnimeSharpV4_RCAN.safetensors"), 1, "x")
check(plain["8"]["inputs"]["images"] == ["7", 0] and "9" not in plain
      and big["9"] == {"class_type": "UpscaleModelLoader", "inputs": {"model_name": "2x-AnimeSharpV4_RCAN.safetensors"}}
      and big["10"]["inputs"] == {"upscale_model": ["9", 0], "image": ["7", 0]} and big["8"]["inputs"]["images"] == ["10", 0],
      "without an upscaler the image goes straight to saving; with one it is enlarged first")
check('id="upscaler"' in sm.GEN_PAGE and 'upscaler: v("upscaler")' in sm.GEN_PAGE and 'fillUpscalers("");' in sm.GEN_PAGE,
      "the choice is on the screen, sent with each job, and starts at none when SMACLE Generate opens")

# 35b. 0.80.0 (the author, 1 December 2026: "more pixel room to generate in"): a scale on the size, the ratio kept
def _latent(o):
    return sm.build_graph(dict(_o, **o), 1, "x")["5"]["inputs"]
check(_latent({"width": 1216, "height": 832, "scale": 1.25})["width"] == 1520
      and _latent({"width": 1216, "height": 832, "scale": 1.25})["height"] == 1040
      and _latent({"width": 1216, "height": 832, "scale": 2.0})["width"] == 2432
      and _latent({"width": 1216, "height": 832, "scale": 2.0})["height"] == 1664,
      "a scale makes the image bigger in the same ratio: 1216 x 832 at 1.25 is 1520 x 1040, at 2 it is 2432 x 1664")
check(_latent({"width": 1000, "height": 776, "scale": 1.0})["width"] == 1000 and sm.GEN_DEFAULTS.get("scale") == 1.0
      and _latent({"width": 1000, "height": 776})["height"] == 776,
      "scale 1 (the default, also when it is missing) leaves the size exactly as typed")
check(_latent({"width": 112, "height": 112, "scale": 1.5})["width"] == 176,
      "a scaled side is rounded to a multiple of 16, a half upwards (as the screen shows it)")
def _refused(o):
    try:
        sm._check_gen_settings(dict(_o, **o))
    except sm.UiError as err:
        return str(err)
    return None
check(_refused({"scale": 2.5}) and _refused({"scale": 0.5}) and _refused({"width": 2560, "height": 1440, "scale": 2.0})
      and _refused({"width": 1216, "height": 832, "scale": 2.0}) is None,
      "a scale outside 1 to 2, or one that makes a side bigger than 4096, is refused before anything is sent")
check('id="scale" type="range" min="1" max="2" step="0.05"' in sm.GEN_PAGE and "scale: +v(\"scale\")" in sm.GEN_PAGE
      and "function scaleText(" in sm.GEN_PAGE and "Math.round(" in sm.GEN_PAGE,
      "Generate has the scale slider under Size, shows the size it gives, and sends it with each job")
check('if (filled.includes("width") || filled.includes("height")) { document.getElementById("scale").value = 1;' in sm.GEN_PAGE,
      "Use these settings with the examples' size sets the scale back to 1")

# 35c. 0.82.0 (the author, 2 December 2026): hires fix, off, one or two passes, as Stability Matrix's Inference builds it
_two = [{"upscaler": "2x-AnimeSharpV4_RCAN.pth", "factor": 1.25, "denoise": 0.28, "steps": "", "cfg": "4.5"},
        {"upscaler": "", "factor": 1.2, "denoise": 0.24, "steps": "20", "cfg": ""}]
_g0 = sm.build_graph(dict(_o, steps=30, cfg=5), 9, "x")
check(sm.GEN_DEFAULTS["hires_passes"] == 0 and not [k for k in _g0 if int(k) >= 100]
      and _g0["7"]["inputs"]["samples"] == ["6", 0],
      "hires fix is off by default, and then the workflow is exactly as before")
_g1 = sm.build_graph(dict(_o, steps=30, cfg=5, hires_passes=1, hires=_two), 9, "x")
check([_g1[k]["class_type"] for k in ("101", "102", "103", "104", "105", "106")]
      == ["VAEDecode", "UpscaleModelLoader", "ImageUpscaleWithModel", "ImageScale", "VAEEncode", "KSampler"]
      and _g1["101"]["inputs"]["samples"] == ["6", 0] and _g1["7"]["inputs"]["samples"] == ["106", 0]
      and _g1["104"]["inputs"] == {"image": ["103", 0], "upscale_method": "bilinear", "width": 1040, "height": 1520,
                                   "crop": "disabled"},
      "one pass: decode, the upscale model, scaled to 832 x 1216 times 1.25 = 1040 x 1520, encode, sample again; the "
      "final decode takes that")
_k = _g1["106"]["inputs"]
check(_k["seed"] == 9 and _k["steps"] == 30 and _k["cfg"] == 4.5 and _k["denoise"] == 0.28
      and _k["sampler_name"] == _o["sampler"] and _k["scheduler"] == _o["scheduler"]
      and _k["positive"] == ["3", 0] and _k["latent_image"] == ["105", 0],
      "the pass samples with the same seed, prompts, sampler and scheduler; steps the same as above (field empty), "
      "its own CFG (filled in), its denoise")
_g2 = sm.build_graph(dict(_o, steps=30, cfg=5, hires_passes=2, hires=_two, scale=1.25, upscaler="4x.pth"), 9, "x")
check("112" not in _g2 and "113" not in _g2 and _g2["111"]["inputs"]["samples"] == ["106", 0]
      and (_g2["104"]["inputs"]["width"], _g2["104"]["inputs"]["height"]) == (1296, 1904)
      and (_g2["114"]["inputs"]["width"], _g2["114"]["inputs"]["height"]) == (1552, 2288)
      and _g2["116"]["inputs"]["steps"] == 20 and _g2["116"]["inputs"]["cfg"] == 5.0
      and _g2["7"]["inputs"]["samples"] == ["116", 0] and _g2["10"]["inputs"]["image"] == ["7", 0],
      "two passes on a scaled size: 1040 x 1520 (scale 1.25), x1.25 = 1296 x 1904, x1.2 = 1552 x 2288 (each side "
      "rounded to a multiple of 16); the second pass plainly (no model) with its own steps; the final upscale model "
      "comes after it all")


def _hires_refused(**o):
    try:
        sm._check_gen_settings(dict(_o, **o))
    except sm.UiError as err:
        return str(err)
    return None
check(_hires_refused(hires_passes=3) and _hires_refused(hires_passes=1, hires=[dict(_two[0], factor=2.5)])
      and _hires_refused(hires_passes=1, hires=[dict(_two[0], denoise=0)])
      and "must be numbers" in _hires_refused(hires_passes=1, hires=[dict(_two[0], steps="twenty")])
      and "8192 x 8192" in _hires_refused(width=2048, height=2048, hires_passes=2,
                                         hires=[dict(_two[0], factor=2), dict(_two[1], factor=2)])
      and _hires_refused(width=2048, height=2048, hires_passes=1, hires=[dict(_two[0], factor=2)]) is None,
      "passes other than 0-2, upscale by outside 1-2, denoise outside 0.05-1, a word for steps and a size over 4096 "
      "are refused before anything is sent; 2048 x 2 = 4096 is allowed")
check('<select id="hires_passes"' in sm.GEN_PAGE and '<option value="2">2 passes</option>' in sm.GEN_PAGE
      and 'id="hr2_factor" type="range" min="1" max="2" step="0.05"' in sm.GEN_PAGE
      and 'id="hr1_denoise" type="range" min="0.05" max="1" step="0.01"' in sm.GEN_PAGE
      and "hires_passes: +v(\"hires_passes\")" in sm.GEN_PAGE and "setHires(0, hires.map(" in sm.GEN_PAGE
      and '"same (" + (v("steps")' in sm.GEN_PAGE and "Math.round(w * f / 16) * 16" in sm.GEN_PAGE,
      "Generate has a Hires fix card (off, 1 or 2 passes; upscale by 1-2, denoise 0.05-1; empty steps and CFG show "
      "\"same\"), sends it with each job, starts it off every time and shows the size after each pass")

# 35d. 0.82.1 (the author, 2 December 2026: "the newest image cannot be opened and the row no longer refreshes; max
# 60?"): the screen got the last 60 images and redrew the row only when their number changed, which stays 60 from
# the 61st image of a session on. Now it also gets how many there are in all.
_real = (sm.comfy_answers, sm._gpu_info, sm._attention, list(sm._gen["results"]))
sm.comfy_answers, sm._gpu_info, sm._attention = (lambda port: True), (lambda: None), (lambda: None)
sm._gen["results"][:] = [{"path": "Text2Img/a%03d.png" % i, "seed": i} for i in range(1, 61)]
_s60 = sm.ui_gen_status()
sm._gen["results"].append({"path": "Text2Img/a061.png", "seed": 61})
_s61 = sm.ui_gen_status()
sm.comfy_answers, sm._gpu_info, sm._attention = _real[:3]
sm._gen["results"][:] = _real[3]
check(_s60.get("result_count") == 60 and _s61.get("result_count") == 61 and len(_s61["results"]) == 60
      and _s61["results"][-1]["path"] == "Text2Img/a061.png",
      "the status says how many images there are in all (60, then 61), next to the last 60 for the row")
check("st.result_count" in sm.GEN_PAGE and "st.results.length !== seenResults" not in sm.GEN_PAGE,
      "the screen redraws the row and shows the newest image when that number grows, not when the length of the "
      "last 60 changes")

# 36. 0.62.0: images can be saved without settings, prompt and workflow inside (for sharing)
import zlib as _zlib
def _chunk(kind, body):
    return len(body).to_bytes(4, "big") + kind + body + _zlib.crc32(kind + body).to_bytes(4, "big")
_png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", (1).to_bytes(4, "big") * 2 + b"\x08\x02\x00\x00\x00")
        + _chunk(b"IDAT", _zlib.compress(b"\x00\xff\x00\x00")) + _chunk(b"IEND", b""))
_with = sm._png_text(_png, [("prompt", '{"6": {"text": "a secret prompt"}}'), ("workflow", "w\u00e9")])
_without = sm.png_without_text(_with)
check(b"secret prompt" in _with and _without == _png and sm.png_without_text(b"not a png") == b"not a png",
      "the text chunks (prompt, workflow) are taken out and the picture stays exactly as it was")
check('id="keep_meta"' in sm.GEN_PAGE and "keep_meta: document.getElementById" in sm.GEN_PAGE
      and sm.GEN_DEFAULTS["keep_meta"] is True, "the choice is on the screen, on by default, and sent with each job")
_home_out = Path(_tempfile.mkdtemp())
real_out = sm.outputs_folder
sm.outputs_folder = lambda: _home_out
try:
    sm._save_ws_image("p1", {"prefix": "SMACLE_test", "graph": {"6": {"text": "x"}}, "n": 0, "meta": False}, _png)
    sm._save_ws_image("p2", {"prefix": "SMACLE_test", "graph": {"6": {"text": "x"}}, "n": 0, "meta": True}, _png)
finally:
    sm.outputs_folder = real_out
_saved = sorted((_home_out / "Text2Img").glob("*.png"))
check(len(_saved) == 2 and any(f.read_bytes() == _png for f in _saved) and any(b"prompt" in f.read_bytes() for f in _saved),
      "Straight to this PC: with the box unticked the image carries no text; ticked it carries the workflow")
sm.set_settings(generate=dict(sm.GEN_DEFAULTS, steps="31"))
sm.ui_gen_saveway({"ws_save": False, "keep_meta": False})
_g = sm.load_settings()["generate"]
check(_g["ws_save"] is False and _g["keep_meta"] is False and _g["steps"] == "31" and "gen-saveway" in sm.GEN_PAGE,
      "Via the instance is remembered the moment it is clicked, and other settings stay as they were")
# 0.66.0: a model on the instance shows no tick (nothing to download; its place in your set is kept), and the list
# can show only the models on the instance, or only the others (the author's wish, 21 November 2026)
check('id="m-filter"' in sm.UI_PAGE and "smacle-model-filter" in sm.UI_PAGE
      and "mHere(m) && mFilter !== \"all\" ? '<input type=\"checkbox\" disabled" in sm.UI_PAGE,
      "the model list: a greyed-out box on models already there (since 0.76.4 not with Show: all), "
      "and a Show filter that is remembered")
import inspect as _inspect
check("progress and speed are updated every" in sm.UI_PAGE and '"poll": DL_POLL_SECONDS' in _inspect.getsource(sm),
      "while downloading, the list says how often the progress is looked at")

# 0.69.0: unknown checkpoints are identified by themselves (fingerprint on the instance, look-up at Civitai, once)
import hashlib as _hashlib
idroot = HOME / "ident" / "models"
for rel, size in (("checkpoints/known.safetensors", 200 << 20), ("checkpoints/sub/new one.safetensors", 150 << 20),
                  ("checkpoints/tiny.safetensors", 10), ("diffusion_models/unet.gguf", 120 << 20),
                  ("checkpoints/changed.safetensors", 130 << 20), ("checkpoints/old.safetensors", 140 << 20),
                  ("checkpoints/flaky.safetensors", 110 << 20)):
    (idroot / rel).parent.mkdir(parents=True, exist_ok=True)
    with open(idroot / rel, "wb") as f:
        f.write(rel.encode())
        f.truncate(size)
(idroot / "diffusion_models" / "linked.safetensors").symlink_to(idroot / "checkpoints" / "known.safetensors")
store = HOME / "ident" / "opt_store"                 # Vast.ai's template links SD 1.5 from /opt/model_store
store.mkdir()
with open(store / "v1-5.safetensors", "wb") as f:
    f.write(b"sd15")
    f.truncate(160 << 20)
(idroot / "checkpoints" / "v1-5 link.safetensors").symlink_to(store / "v1-5.safetensors")
real_root, real_remote, real_web = sm.MODELS_ROOT, sm.run_remote, sm._web
sm.MODELS_ROOT = str(idroot)
sm.run_remote = lambda iid, cmd, timeout=None: (lambda r: (r.returncode, r.stdout))(
    subprocess.run(["bash", "-c", cmd], capture_output=True, text=True))
digest = lambda rel: _hashlib.sha256(open(idroot / rel, "rb").read()).hexdigest()
answers = {digest("checkpoints/sub/new one.safetensors"): (200, b'{"baseModel": "Anima", "modelId": 1, "id": 2, '
                                                               b'"name": "v1", "model": {"name": "New"}}'),
           digest("diffusion_models/unet.gguf"): (404, b""), digest("checkpoints/changed.safetensors"): (200,
           b'{"baseModel": "SDXL 1.0", "modelId": 3, "id": 4, "name": "v2", "model": {"name": "Changed"}}'),
           digest("checkpoints/flaky.safetensors"): (503, b"")}
asked = []
sm._web = lambda url, method="GET", token="", follow=True: (asked.append(url.rsplit("/", 1)[-1]),
                                                            answers.get(url.rsplit("/", 1)[-1], (404, b"")))[1][:1] + \
    ({},) + answers.get(url.rsplit("/", 1)[-1], (404, b""))[1:]
sm.set_settings(models=[], model_info={"known.safetensors": {"base": "Pony", "name": "K", "page": None, "size": 200 << 20},
                                       "changed.safetensors": {"base": "SD 1.5", "name": "C", "page": None, "size": 1},
                                       "old.safetensors": {"base": "SD 1.5", "name": "O", "page": None}})
listing = sm.run_remote("x", sm.auto_identify_list_script())[1]
todo = sorted(n for _f, n, _s in sm._auto_identify_unknown(listing))
check(todo == ["changed.safetensors", "flaky.safetensors", "sub/new one.safetensors", "unet.gguf", "v1-5 link.safetensors"],
      "unknown: new files, a link to outside the models folder, and a known name with another size; small files, "
      "links to files inside it and files known before sizes were kept are left alone: %s" % todo)
sm.auto_identify("x", delay=0)
info = sm.load_settings().get("model_info", {})
check(info.get("sub/new one.safetensors", {}).get("base") == "Anima" and info["unet.gguf"]["name"] == "not found on Civitai"
      and info["changed.safetensors"]["base"] == "SDXL 1.0" and info["changed.safetensors"]["size"] == 130 << 20
      and "flaky.safetensors" not in info and info["v1-5 link.safetensors"]["size"] == 160 << 20 and len(asked) == 5,
      "found ones are remembered with base model and size, 'not on Civitai' too, a passing problem is not (%d asked)"
      % len(asked))
asked.clear()
sm.auto_identify("x", delay=0)
check(asked == [digest("checkpoints/flaky.safetensors")], "the next time only the one with the passing problem is asked again")
check(sm.run_remote("x", sm.auto_identify_hash_script("checkpoints", "sub/new one.safetensors"))[1].strip()
      == digest("checkpoints/sub/new one.safetensors"), "the fingerprint is read at the lowest priority and is right")
sm.MODELS_ROOT, sm.run_remote, sm._web = real_root, real_remote, real_web
sm.set_settings(model_info={})

# 0.75.1: a new instance shows only the models that are not on it yet (the author, 28 November 2026): the first time
# the model list is shown for an instance SMACLE has not worked with before; instances from before stay as they were
sm.get_instances = lambda: []
with sm.changing_settings() as _s:
    _s.pop("instances_seen", None)
(HOME / ".smacle" / "known_hosts_301").write_text("")       # SMACLE has had an SSH connection to 301 before
_target = {"id": None}
sm._model_target = lambda: _target["id"]
_looks = []
for _iid, _main in ((None, 1), ("300", 1), ("300", 1), ("301", 1), ("302", 0), ("302", 1), ("302", 1)):
    _target["id"] = _iid
    _st = sm.ui_models_state()
    _looks.append(_st.get("first_look"))
    if _main and _st.get("first_look"):
        sm.ui_models_seen({"instance": _st["instance"]})    # what the main screen does after switching the filter
check(_looks == [False, False, False, False, True, True, False],
      "a new instance gets the filter once, also when Generate asked for the list first; the first instance after "
      "updating and ones SMACLE had an SSH connection to do not: %r" % _looks)
sm.ui_models_seen({"instance": "999"})
check("999" not in sm.load_settings()["instances_seen"], "only the instance the list is about can be marked as seen")
check("s.first_look" in sm.UI_PAGE and 'mFilterSet("off")' in sm.UI_PAGE and '"models-seen"' in sm.UI_PAGE
      and "s.first_look" not in sm.GEN_PAGE,
      "the main screen (not Generate) switches the Show filter to \"not on the instance\" and says so")
# 0.77.1 (the author, 29 November 2026): in the launcher's console every line of SMACLE itself starts with
# ">> [SMACLE]" and every line from the instance with "<< [instance]", so the two can be told apart at a glance
# (Stability Matrix's console shows no colours: SOURCE_REFERENCES 48). The ready line stays exactly as it is (the
# launch contract), and so do the banner's lines; the banner explains the marks.
screen, kept = io.StringIO(), io.StringIO()
ticker = sm._TickerConsole(sm._Tee(screen, kept))
_saved_out = sys.stdout
sys.stdout = ticker
try:
    print("Starting ComfyUI on instance 7 if needed ...")
    print("[SMACLE] Maker's notes for x:")
    print("[SMACLE]   indented note")
    print("part one", "part two")
    print("To see the GUI go to: http://127.0.0.1:8188")
    print(sm.NEW_LAUNCH_BANNER)
    print("")
    print(">> [SMACLE]   already marked")
finally:
    sys.stdout = _saved_out
got = screen.getvalue().split("\n")
check(got[:5] == [">> [SMACLE]   Starting ComfyUI on instance 7 if needed ...", ">> [SMACLE]   Maker's notes for x:",
                  ">> [SMACLE]     indented note", ">> [SMACLE]   part one part two",
                  "To see the GUI go to: http://127.0.0.1:8188"],
      "SMACLE's own lines get one mark (also lines that said [SMACLE] already); the ready line stays as it is: %r" % got[:5])
banner = sm.NEW_LAUNCH_BANNER.split("\n")
check(got[5:5 + len(banner)] == banner and got[5 + len(banner)] == "" and got[6 + len(banner)] == ">> [SMACLE]   already marked",
      "the banner and empty lines are not marked, and nothing is marked twice")
check(any(">> [SMACLE]" in line and "this PC" in line for line in banner)
      and any("<< [instance]" in line and "instance" in line.split("<< [instance]", 1)[1] for line in banner)
      and all(len(line) == 72 and line.isascii() for line in banner),
      "the banner explains the two marks, in plain ASCII, 72 characters wide")
check(">> [SMACLE]   Starting" in kept.getvalue(), "terminal.txt (and the logs page) carry the same marks")
# 34. 0.98.0 (the author, 12 December 2026): smacle.py in package mode is the only program; the temporary stand-in
# (smacle_sm.py, smacle_sm_main.py) is no longer shipped, and nothing that is shipped refers to it
_gone = [f for f in ("smacle_sm.py", "smacle_sm_main.py") if (ROOT / f).exists()]
_naming = [f for f in ("smacle.py", "smacle_pages.py", "smacle_kobold.py", "smacle.bat", "smacle.sh", ".github/workflows/tests.yml")
           if (ROOT / f).is_file() and any(w in (ROOT / f).read_text(encoding="utf-8") for w in ("smacle_sm", "stand-in"))]
check(not _gone and not _naming, "only smacle.py ships: no stand-in files (%s) and nothing names them (%s)" % (_gone, _naming))
# 35. 0.98.3 (the author, 13 December 2026): the five pages live in smacle_pages.py, next to smacle.py; that file holds
# only the pages (no logic), and smacle.py uses them under the same names, so nothing else changes
import ast as _ast
_pages = sys.modules.get("smacle_pages")
_names = ("LOGS_PAGE", "COMPARE_PAGE", "TEKK_PAGE", "GEN_PAGE", "UI_PAGE")
check(_pages is not None and all(getattr(sm, n) is getattr(_pages, n) for n in _names)
      and getattr(_pages, "__file__", "") and os.path.samefile(_pages.__file__, ROOT / "smacle_pages.py"),
      "smacle.py's five pages are those of smacle_pages.py next to it (%s)" % getattr(_pages, "__file__", None))
_main_src = (ROOT / "smacle.py").read_text(encoding="utf-8")
_pages_src = (ROOT / "smacle_pages.py").read_text(encoding="utf-8") if (ROOT / "smacle_pages.py").is_file() else ""
_body = _ast.parse(_pages_src).body if _pages_src else []
_only = bool(_body) and isinstance(_body[0], _ast.Expr) and isinstance(_body[0].value, _ast.Constant) and all(
    isinstance(n, _ast.Assign) and len(n.targets) == 1 and isinstance(n.value, _ast.Constant)
    and isinstance(n.value.value, str) for n in _body[1:])
check("<!doctype html>" not in _main_src.lower() and _only
      and [n.targets[0].id for n in _body[1:]] == list(_names) and "TheTekknician" in _pages_src,
      "smacle.py holds no page any more, and smacle_pages.py holds only a docstring and the five pages, in their order")
# package mode started from another folder, in Python's isolated mode (no script folder on the path by itself): the
# pages are still found; without a key it stops with its usual sentence
_other = HOME / "elsewhere"
_other.mkdir(exist_ok=True)
_run = subprocess.run([sys.executable, "-I", str(ROOT / "smacle.py"), "--port", "8196"], cwd=str(_other),
                      capture_output=True, text=True, timeout=60, env=dict(os.environ, HOME=str(HOME / "nokey")))
check(_run.returncode == 1 and "no Vast.ai API key" in _run.stderr and "Traceback" not in _run.stderr,
      "package mode from another folder with python -I finds the pages and stops on the missing key (code %s, %r)"
      % (_run.returncode, _run.stderr.strip()[-200:]))
# 36. 0.98.5: the before_ready hook is gone (only the removed stand-in used it; the launch contract is the command line)
import inspect as _insp36
check(list(_insp36.signature(sm.run_package).parameters) == ["argv"]
      and list(_insp36.signature(sm._run_package).parameters) == ["argv"] and "before_ready" not in _insp36.getsource(sm),
      "package mode takes only its command line; no hook is left in smacle.py")
finish()
