"""The one kind of instance SMACLE works with since 0.65.0: Vast.ai's ComfyUI template (image vastai/comfy).
Until 0.64.0 a Stability Matrix image with an SSH server was a second kind (this file was test_instance_kinds.py).
The instance is simulated by answering SMACLE's remote commands."""
import contextlib
import inspect
import io
import threading

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()
calls = []
state = {"comfy": ["PROVISIONING", "PROVISIONING", "ALREADY"]}


def rr(iid, cmd, timeout=None):
    calls.append(cmd)
    if cmd == sm.TEMPLATE_PROBE:
        return 0, "TEMPLATE_OK\nHave fun!\n"
    if "18188/api/system_stats" in cmd and "supervisorctl start" in cmd:
        return 0, state["comfy"].pop(0) + "\n"
    if "/api/queue" in cmd:
        return 0, '{"queue_running": [], "queue_pending": []}'
    return 0, ""


sm.run_remote = rr
sm.time.sleep = lambda s: None
sm._tunnel.update(instance="1", comfy="starting")
sm._start_comfy_for_tunnel("1")      # its crash watch keeps looking at the log meanwhile (sleep is off here)
check(sm._tunnel["comfy"] == "already", "first-boot provisioning waited out, then ComfyUI running: %s" % sm._tunnel["comfy"])
check(all(c.startswith(sm.TEMPLATE_CHECK) for c in calls if "supervisorctl" in c) and sum("supervisorctl" in c for c in calls) == 3,
      "every start script first checks that this is Vast.ai's template (no SSH call of its own for that)")

seen = {}


class FakePopen:
    def __init__(self, cmd, **kw):
        seen["cmd"] = cmd

    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):            # 0.81.1: an ended ssh process is waited for
        return 0


sm.subprocess.Popen = FakePopen
sm.ssh_target = lambda i: (["-p", "22"], "root@h")
REAL_START = threading.Thread.start
threading.Thread.start = lambda self: None
calls.clear()
# looks that run in the background after a start (0.96.2: the attention check and the line once ComfyUI is up)
BACKGROUND = {sm.vast_attention_settle_script(), sm.VAST_UP_REPORT}
sm.ui_open_tunnel("1")
sm.ui_close_tunnel()
sm.ui_open_tunnel("1")
check("127.0.0.1:8189:127.0.0.1:18188" in seen["cmd"] and [c for c in calls if "tail -n 80" not in c and c not in BACKGROUND] == [sm.TEMPLATE_PROBE],
      "the tunnel goes to 18188, after one look that this is the template (once per instance)")
print("     ", sm.ui_comfy_restart("1"))
check(any("supervisorctl restart comfyui" in c for c in calls), "restart via the template's supervisor")
sm.instance_activity("1")
check(any("127.0.0.1:18188/api/queue" in c for c in calls), "automatic stop looks at the queue on 18188, under /api")
check(sm.COMFY_LOG == "/var/log/portal/comfyui.log" and sm.MODELS_ROOT == "/workspace/ComfyUI/models"
      and sm.OUTPUT_DIRS == ["/workspace/ComfyUI/output", "/workspace/ComfyUI/temp"],
      "the template's own log and folders")

# 0.54.1: a failed start says what the instance answered (it said "see above" with nothing above)
sm.run_remote = lambda iid, cmd, timeout=None: (255, "ssh: connect to host h port 2: Connection refused")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    result = sm.start_comfy("1")
check(result == "failed" and "Connection refused" in buf.getvalue() and "code 255" in buf.getvalue(),
      "a failed start shows what came back")

# 0.54.2: Vast.ai's welcome text came after the answer and the start was taken for a failure
sm.run_remote = lambda iid, cmd, timeout=None: (0, "STARTED\nIf authentication fails, try again.\nHave fun!\n")
check(sm.start_comfy("1") == "started", "a welcome text after the answer does not hide it")
check(sm._last_line("abc\n12\nHave fun!", str.isdigit) == "12" and sm._last_line("Have fun!", str.isdigit) == "",
      "the last line that fits is used, else nothing")
source = inspect.getsource(sm)
run_remote_source = source[source.index("def run_remote("):source.index("def confirm(")]
check('"LogLevel=ERROR"' in run_remote_source, "commands to the instance ask ssh for no welcome text")

# 0.54.5: the idle check reads its answer line by line (a welcome text after it hid a running download)
sm.run_remote = lambda iid, cmd, timeout=None: (0, '{"queue_running": [], "queue_pending": []}\nSMACLE_DL_BUSY\nHave fun!\n')
check(sm.instance_activity("9") == (True, True), "a download counts as activity, also with text after the answer")
sm.run_remote = lambda iid, cmd, timeout=None: (0, '{"queue_running": [[1]], "queue_pending": []}\nHave fun!\n')
check(sm.instance_activity("9") == (True, True), "a running generation counts as activity, also with text after the answer")
sm.run_remote = lambda iid, cmd, timeout=None: (0, "NOCOMFY\nHave fun!\n")
check(sm.instance_activity("9") == (False, False), "no ComfyUI and no download: idle")

# 0.65.0: another image is named as such, at the start, at a restart, and in package mode
sm.run_remote = lambda iid, cmd, timeout=None: (0, "NOTEMPLATE\nHave fun!\n")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    word = sm.start_comfy("1")
try:
    sm.ui_comfy_restart("1"); said = ""
except sm.UiError as err:
    said = str(err)
check(word == "notemplate" and "ComfyUI template" in buf.getvalue() and "ComfyUI template" in said
      and 'c === "notemplate"' in sm.UI_PAGE, "not Vast.ai's template: said plainly, on the screen and in the log")
sm.get_instances = lambda: [{"id": 5, "actual_status": "running", "public_ipaddr": "1.2.3.4",
                             "ports": {"22/tcp": [{"HostPort": "2222"}]}}]
try:
    sm.run_package(["smacle.py", "--port", "8188"]); ended = ""
except SystemExit as err:
    ended = str(err)
check("ComfyUI template" in ended, "package mode stops with the same plain sentence")
try:
    sm.ui_open_tunnel("6"); said = ""
except sm.UiError as err:
    said = str(err)
check("ComfyUI template" in said and "6" not in sm._template_ok, "opening the tunnel says so at once, and is not remembered")
sm.run_remote = lambda iid, cmd, timeout=None: (255, "root@1.2.3.4: Permission denied (publickey).")
try:
    sm.run_package(["smacle.py", "--port", "8188"]); ended = ""
except SystemExit as err:
    ended = str(err)
check("Attach SMACLE's key" in ended, "package mode: a refused key points to the button that fixes it")
import threading as _t
probes = []
def slow_probe(iid, cmd, timeout=None):
    probes.append(cmd)
    _t.Event().wait(0.3)
    return 0, "TEMPLATE_OK\n"
sm.run_remote = slow_probe
_t.Thread.start = REAL_START       # switched off above for the tunnel; real threads here
threads = [_t.Thread(target=sm.check_template, args=("9",)) for _ in range(3)]
[t.start() for t in threads]
[t.join() for t in threads]
check(probes.count(sm.TEMPLATE_PROBE) == 1 and "9" in sm._template_ok,
      "three looks at the same moment make one SSH call, not three")

# 0.65.0: the Stability Matrix image route is gone: no desktop, no uv cache button, no look at the instance's kind
calls.clear()
sm.run_remote = rr
rows = sm.ui_instances()
check(calls == [] and "kind" not in rows[0], "the instance list makes no SSH call (the kind look is gone)")
check("openDesktop" not in sm.UI_PAGE and "Clean download cache" not in sm.UI_PAGE and "uv-notice" not in sm.UI_PAGE
      and not any(k in sm.UI_ACTIONS for k in ("desktop-open", "uv-info", "uv-clean", "hide-uv-notice")),
      "no desktop and no download-cache buttons, and their actions are gone")
sm.run_remote = lambda iid, cmd, timeout=None: (124, "timed out")
sm.ssh_diagnose = lambda *a, **k: None        # tested on its own in test_timeouts.py
sm._template_ok.discard("12")
try:
    sm.ui_open_tunnel("12"); said = ""
except sm.UiError as err:
    said = str(err)
check("did not answer over SSH within a minute" in said and "Try again" in said and "openTunnel(" in sm.UI_PAGE,
      "no answer before the tunnel: a plain sentence, and the button says it is opening meanwhile")
finish()
