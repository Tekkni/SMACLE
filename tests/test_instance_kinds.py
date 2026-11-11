"""Instance kinds (since 0.45.0): a Stability Matrix image, or Vast.ai's own ComfyUI image.
The instance is simulated by answering SMACLE's remote commands."""
import threading

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()
calls = []
state = {"kind": "vast", "comfy": ["PROVISIONING", "PROVISIONING", "ALREADY"]}


def rr(iid, cmd, timeout=None):
    calls.append(cmd)
    if "KIND=vast" in cmd:
        return 0, "KIND=%s\n" % state["kind"]
    if "18188/system_stats" in cmd and "supervisorctl start" in cmd:
        return 0, state["comfy"].pop(0) + "\n"
    if "Packages/*/" in cmd:
        return 0, "STARTED /x/ComfyUI\n"
    if "/queue" in cmd:
        return 0, '{"queue_running": [], "queue_pending": []}'
    return 0, ""


sm.run_remote = rr
check(sm.instance_kind("1") == "vast" and sm.instance_kind("1") == "vast"
      and sum("KIND=vast" in c for c in calls) == 1, "vast detected once, then remembered")
check(sm.remote_comfy_port("1") == 18188 and sm.comfy_log_path("1") == "/var/log/portal/comfyui.log",
      "vast: port 18188, its own ComfyUI log")
state["kind"] = "unknown"
check(sm.instance_kind("2") == "sm" and "2" not in sm._kinds, "unknown: treated as sm for now, asked again later")
state["kind"] = "sm"
check(sm.instance_kind("3") == "sm" and sm.remote_comfy_port("3") == 8188, "SM image: port 8188 as before")

sm.time.sleep = lambda s: None
sm._tunnel.update(instance="1", comfy="starting")
sm._start_comfy_for_tunnel("1")
check(sm._tunnel["comfy"] == "already", "first-boot provisioning waited out, then ComfyUI running: %s" % sm._tunnel["comfy"])
check(sm.start_comfy("3") == "started" and any("Packages/*/" in c for c in calls),
      "SM image still started by SMACLE's own script")

seen = {}


class FakePopen:
    def __init__(self, cmd, **kw):
        seen["cmd"] = cmd

    def poll(self):
        return None

    def terminate(self):
        pass


sm.subprocess.Popen = FakePopen
sm.ssh_target = lambda i: (["-p", "22"], "root@h")
threading.Thread.start = lambda self: None
sm.ui_open_tunnel("1")
check("8189:localhost:18188" in seen["cmd"], "tunnel to 18188 on a Vast.ai image")
sm.ui_close_tunnel()
sm.ui_open_tunnel("3")
check("8189:localhost:8188" in seen["cmd"], "tunnel to 8188 on an SM image")
print("     ", sm.ui_comfy_restart("1"))
check(any("supervisorctl restart comfyui" in c for c in calls), "restart via supervisor on Vast.ai's image")
sm.instance_activity("1")
check(any("127.0.0.1:18188/queue" in c for c in calls), "automatic stop looks at the queue on 18188")
finish()
