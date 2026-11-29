"""The logs page (0.77.0): every log on one page, each in its own box, opened from the main screen's Advanced card.
SMACLE's own log comes from terminal.txt (here a temporary one); the instance's logs from one command, run here in a
local bash against a temporary log folder. Nothing goes to the internet."""
import subprocess

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
sm.LOG_FILE = HOME / "terminal.txt"
(HOME / ".smacle" / "civitai_token.txt").write_text("CIVITAI0123456789TOKEN")
sm._prompt_texts["a red fox in the snow"] = "<prompt>"

# SMACLE's own log
check(sm.ui_logs_local().get("note"), "without terminal.txt the box says why it is empty")
sm.LOG_FILE.write_text("old line\n" * 1000 + "Downloads: using CIVITAI0123456789TOKEN and hf_abcdefghijklmnopqrstuvwx\n"
                       "Generate: a red fox in the snow\n\x1b[31mred\x1b[0m done\n", encoding="utf-8")
text = sm.ui_logs_local()["text"]
check(len(text.splitlines()) == sm.LOGS_LOCAL_LINES, "the last %d lines of SMACLE's log" % sm.LOGS_LOCAL_LINES)
check("CIVITAI0123456789TOKEN" not in text and "hf_abcdef" not in text and text.count("[hidden]") == 2,
      "your own token and anything that looks like a Hugging Face token are hidden")
check("red fox" not in text and "<prompt>" in text and "\x1b" not in text and "red done" in text,
      "a prompt of this session is hidden, and colour codes are gone")

# the instance's logs, in one command
logs = HOME / "portal"
logs.mkdir()
(logs / "comfyui.log").write_text("Starting server\n\x1b[32mgot prompt\x1b[0m\nvalue for a red fox in the snow\n"
                                  "To see the GUI go to: http://127.0.0.1:18188/?token=abcdef1234567890\n"
                                  + "x" * 3000 + "\nloading 10%\r loading 100%\n", encoding="utf-8")
(logs / "provisioning.log").write_text("Provisioning done\n")
(logs / "portal.log").write_text("OPEN_BUTTON_TOKEN=secretvalue99 started\n")
(logs / "caddy.log").write_text("caddy ok\n")
ran = []


def local(iid, cmd, timeout=None):
    ran.append(cmd)
    r = subprocess.run(["bash", "-c", cmd], capture_output=True)   # binary, like the lasting connection: "\r" stays
    return r.returncode, r.stdout.decode("utf-8", "replace")


sm.run_remote = local
sm.LOG_DIR = str(logs)
target = {"id": None}
sm._model_target = lambda: target["id"]
r = sm.ui_logs_instance()
check(r["instance"] is None and r["note"] and not ran, "no instance: a note, and nothing is asked of any instance")
target["id"] = "7"
r = sm.ui_logs_instance()
keys = [x["key"] for x in r["sections"]]
check(len(ran) == 1 and keys == ["comfyui", "services", "provisioning", "other:caddy", "other:portal"],
      "one command brings every log, each in its own box, in a fixed order: %r" % keys)
by = {x["key"]: x for x in r["sections"]}
comfy = by["comfyui"]["text"]
check("abcdef1234567890" not in comfy and "token=[hidden]" in comfy and "secretvalue99" not in by["other:portal"]["text"],
      "tokens in the instance's logs are hidden (a link with ?token=, OPEN_BUTTON_TOKEN=)")
check("red fox" not in comfy and "\x1b" not in comfy and "loading 100%" in comfy and "loading 10%" not in comfy
      and any(len(line) <= sm.LOGS_LINE_MAX + 2 and line.endswith(" …") for line in comfy.splitlines()),
      "prompts hidden, colour codes gone, a progress bar shows its last state, a very long line is cut")
check(by["services"]["title"] and by["comfyui"]["about"] and "caddy" in by["other:caddy"]["title"],
      "every box has a title and a line saying what it is")
(logs / "comfyui.log").unlink()
check("there is no comfyui.log" in sm.ui_logs_instance()["sections"][0]["text"], "a missing log is said so")

# the screens
check('href="/logs"' in sm.UI_PAGE and 'id="advanced"' in sm.UI_PAGE and "Open the logs" in sm.UI_PAGE,
      "the main screen has an Advanced card with the way to the logs page")
check("__DISCLAIMER__" in sm.LOGS_PAGE and "__TOKEN__" in sm.LOGS_PAGE and "document.hidden" in sm.LOGS_PAGE
      and '"logs-instance"' in sm.LOGS_PAGE and "logs-local" in sm.UI_ACTIONS and "logs-instance" in sm.UI_ACTIONS,
      "the logs page carries the disclaimer, asks with the button token, and only while it is in view")
finish()
