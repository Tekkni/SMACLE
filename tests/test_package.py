"""Package mode (0.54.0): `python smacle.py --port <port>`, how a launcher such as Stability Matrix starts SMACLE
without swapping ComfyUI's main.py. The instance is simulated: a small local web server stands in for ComfyUI
behind the tunnel, a fake `ssh` stands in for the connection that follows ComfyUI's log."""
import io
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

# 2. Model names in ComfyUI's log, on both instance kinds (comfy/storage.py logs os.path.realpath)
lines = {"sm": "Model storage policy: fast_disk=False paths=['/data/Models/StableDiffusion/a/x.safetensors']",
         "sm-unet": "Model storage policy: fast_disk=False paths=['/data/Models/DiffusionModels/anima.safetensors']",
         "vast": "Model storage policy: fast_disk=False paths=['/workspace/ComfyUI/models/checkpoints/y.safetensors']",
         "vast-unet": "Model storage policy: fast_disk=False paths=['/workspace/ComfyUI/models/diffusion_models/z.safetensors']"}
found = {k: (sm.MODEL_LOADED.search(v) or [None, None])[1] for k, v in lines.items()}
check(found == {"sm": "a/x.safetensors", "sm-unet": "anima.safetensors", "vast": "y.safetensors",
                "vast-unet": "z.safetensors"}, "loaded models are recognised on both kinds: %s" % found)
check(sm.MODEL_LOADED.search("paths=['/workspace/ComfyUI/models/loras/l.safetensors']") is None,
      "a LoRA is not taken for a model")
check(sm.package_log_line("To see the GUI go to: http://127.0.0.1:18188") ==
      "[instance] ComfyUI on the instance is ready at: http://127.0.0.1:18188",
      "ComfyUI's own ready line is reworded, so the launcher only sees SMACLE's")

# 3. Clean-up: only the temp folder, on both kinds; run the script in a local bash
for kind, dirs in (("vast", ["/workspace/ComfyUI/output", "/workspace/ComfyUI/temp"]), ("sm", sm.OUTPUT_DIRS)):
    sm._kinds["k"] = kind
    script = sm.package_clean_script("k")
    check(all((d in script) == d.rstrip("/").endswith("/temp") for d in dirs),
          "%s: the clean-up looks only in the temp folder" % kind)
root = HOME / "inst"
for name in ("output", "temp"):
    (root / name).mkdir(parents=True)
    for f in ("old.png", "new.png"):
        (root / name / f).write_bytes(b"x")
    old = time.time() - 10 * 60
    os.utime(root / name / "old.png", (old, old))
sm.output_dirs = lambda iid=None: [str(root / "output"), str(root / "temp")]
out = subprocess.run(["bash", "-c", sm.package_clean_script("k")], capture_output=True, text=True).stdout.strip()
left = sorted(str(p.relative_to(root)) for p in root.rglob("*.png"))
check(out == "1" and left == ["output/new.png", "output/old.png", "temp/new.png"],
      "the clean-up removes only old files in temp: %s, left %s" % (out, left))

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
sm._kinds["7"] = "vast"
sm.package_clean = lambda iid: None
sm.cost_ticker = lambda iid: None                            # checked on its own below (13)
real_preview = sm.vast_package_preview
sm.vast_package_preview = lambda iid, method, **kw: "already"     # checked on its own below (9)
real_remote = sm.run_remote
sm.run_remote = lambda iid, cmd, timeout=None: (0, "ENV_OK\n")      # RES4LYF / attention step: checked below (11)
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


def launch():
    seen["code"] = sm.run_package(["--port", str(port)], before_ready=lambda iid, p: before.append((iid, p)))


worker = threading.Thread(target=launch, daemon=True)
worker.start()
ready = "To see the GUI go to: http://127.0.0.1:%d" % port
deadline = time.time() + 30
while time.time() < deadline and "PRIVATE-WORKFLOW-TEXT" not in console.getvalue():
    time.sleep(0.2)
text = console.getvalue()
check(ready in text.splitlines(), "the ready line is printed once ComfyUI answers through the tunnel")
check(text.count("To see the GUI go to") == 1, "ComfyUI's own ready line does not reach the launcher")
check(before == [("7", port)] and text.index("Private tunnel") < text.index(ready),
      "the stand-in's hook runs after ComfyUI answers, before the ready line")
check("[instance] got prompt PRIVATE-WORKFLOW-TEXT" in text and "PRIVATE-WORKFLOW-TEXT" not in log.getvalue()
      and ready in log.getvalue(), "ComfyUI's log lines are shown, but not kept in terminal.txt")
subprocess.run(["pkill", "-f", "serve_forever"], check=False)
worker.join(10)
sys.stdout = real_stdout
check(not worker.is_alive() and "ComfyUI keeps running on the instance" in console.getvalue(),
      "when the tunnel ends, package mode ends and says ComfyUI keeps running")

# 5. No running instance: exit code 1 and a sentence
sm.get_instances = lambda: []
try:
    sm.run_package(["--port", "8189"])
    check(False, "no instance: package mode should stop")
except SystemExit as err:
    check("No running Vast.ai instance" in str(err.code), "no running instance: a clear sentence, exit code 1")

# 7. smacle_sm 0.11.1: the Anima link (for Stability Matrix's UNETLoader) on both instance kinds, run in a local bash
import importlib.util
spec = importlib.util.spec_from_file_location("smacle_sm_t", str(ROOT / "smacle_sm.py"))
stand_in_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stand_in_mod)
for kind, src, dst in (("vast", "checkpoints", "diffusion_models"), ("sm", "StableDiffusion", "DiffusionModels")):
    sm._kinds["a"] = kind
    base = HOME / ("anima-" + kind)
    (base / src).mkdir(parents=True)
    (base / src / "WAI ANIMA $(x).safetensors").write_bytes(b"m")
    sm.models_root = lambda iid=None, base=base: str(base)
    out = subprocess.run(["bash", "-c", stand_in_mod.anima_link_script(sm, "a", ["WAI ANIMA $(x).safetensors"])],
                         capture_output=True, text=True).stdout
    link = base / dst / "WAI ANIMA $(x).safetensors"
    check(link.is_symlink() and link.resolve() == (base / src / "WAI ANIMA $(x).safetensors").resolve() and "LINKED" in out,
          "%s: an Anima checkpoint gets a link in the diffusion-model folder (odd name kept intact)" % kind)

# 8. 0.54.3: old log lines and new ones are told apart (old errors looked like new ones)
script = sm.follow_log_command("/var/log/my log.txt")
check(script.index("tail -n 15") < script.index(sm.LOG_NOW) < script.index("tail -n 0 -F") and "'/var/log/my log.txt'" in script,
      "the log starts with the old lines, then a marker, then only new lines")
check("tail -n 0 " in sm.follow_log_command("/x", 0) and sm.LOG_NOW not in sm.follow_log_command("/x", 0),
      "after a dropped connection no old lines are repeated, and no new-launch banner either")
rows = sm.NEW_LAUNCH_BANNER.split("\n")
check(len(rows) == 6 and len(set(map(len, rows))) == 1 and sm.NEW_LAUNCH_BANNER.isascii(),
      "the new-launch banner is 6 even rows of plain ASCII")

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
(fake / "curl").write_text("#!/bin/sh\ncase \"$*\" in\n*system_stats*) printf '%s' '{\"system\": {\"argv\": "
                           "[\"main.py\", \"--port\", \"18188\", \"--preview-method\", \"auto\"]}}';;\n"
                           "*queue*) printf '%s' '{\"queue_running\": [[1]], \"queue_pending\": []}';;\nesac\n")
(fake / "curl").chmod(0o755)
out = subprocess.run(["bash", "-c", sm.VAST_PREVIEW_CHECK.replace("/venv/main/bin/python", sys.executable)],
                     capture_output=True, text=True, env=dict(os.environ, PATH=str(fake) + os.pathsep + os.environ["PATH"])).stdout
check(out.split() == ["METHOD=auto", "QUEUE=1"], "the check reads ComfyUI's start arguments and queue: %r" % out)

# 10. 0.55.1: options SMACLE uses are not listed as unused
opts = ["--lowvram", "--reserve-vram", "0.9", "--preview-method", "auto", "--port", "8188", "--directml"]
check(sm.unused_launch_options(opts, ("--port", "--preview-method")) == ["--lowvram", "--reserve-vram", "0.9", "--directml"]
      and sm.unused_launch_options(["--port=8188", "--preview-method=auto"], ("--port", "--preview-method")) == []
      and "--preview-method" in sm.unused_launch_options(opts, ("--port",)),
      "the console lists only the launch options SMACLE does not use, per instance kind")

# 11. 0.56.0: RES4LYF off by default and pinned; RES4LYF and the attention choice on Vast.ai's image
check(sm.res4lyf_wanted() is False, "RES4LYF is off unless switched on")
check(sm.RES4LYF_COMMIT in sm.COMFY_START and "git clone" not in sm.COMFY_START and "R4LFAILED" in sm.COMFY_START,
      "the Stability Matrix image fetches RES4LYF at the fixed commit, and cleans up when that fails")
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
    script = (sm.vast_prepare_script().replace(sm.VAST_COMFY_DIR, str(work / "ComfyUI"))
              .replace(sm.KINDS["vast"]["python"], str(tools / "py")).replace("/usr/local/bin/uv", str(tools / "uv"))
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
sm._kinds["8"] = "vast"
sm._tunnel["instance"] = "8"
seen_cmd = []
sm.run_remote = lambda iid, cmd, timeout=None: (seen_cmd.append(cmd), (0, "HAVE sageattention\n"))[1]
got = sm.ui_attention_check()
check(got["sage"] and sm.KINDS["vast"]["python"] in seen_cmd[-1] and "Packages" not in seen_cmd[-1],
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
sm._console_write("[instance] a log line\n")
ticker.ticker("[SMACLE] costs C")
sys.stdout = real_out
check(screen.getvalue() == "\r[SMACLE] costs A long\r[SMACLE] costs B     \n[SMACLE] a note\n[instance] a log line\n\r[SMACLE] costs C",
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

# 6. The stand-in is a thin layer over package mode now
stand_in = (ROOT / "smacle_sm.py").read_text(encoding="utf-8")
check("run_package(" in stand_in and "def follow_log" not in stand_in and "def tunnel_command" not in stand_in,
      "smacle_sm uses SMACLE's package mode instead of its own copy")
finish()
