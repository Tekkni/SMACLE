#!/usr/bin/env python3
"""
SMACLE - Surely Making Artificially Created Legends Exciting
Copyright (C) 2026 TheTekknician. Licensed under the GNU Affero General Public License v3 (see LICENSE).

Works with Stability Matrix's ComfyUI on a GPU you rent on Vast.ai, from your own PC:
start and stop instances, a private SSH tunnel to ComfyUI, starting ComfyUI there,
downloading models to the instance (Civitai, Hugging Face, direct links), a basic
text-to-image screen (SMACLE Generate) and bringing the generated images home.
Talks directly to the Vast.ai API with your API key. Uses only Python's standard
library: nothing extra needs to be installed.

Normal use: double-click smacle.bat. SMACLE's screen opens in your browser
(http://127.0.0.1:8190); keep the small black window open while you use it.

The commands below are for testing (in a terminal, in the folder of smacle.bat):
    smacle ui              open SMACLE's screen (same as double-clicking)
    smacle version         show the version number of this script
    smacle status          show your instances, their status and price
    smacle stop            stop your running instance (storage costs keep running)
    smacle start           start your stopped instance
    smacle stop-all        stop all running instances in one go
    smacle destroy         delete your instance (asks for confirmation)

  Look-up only, costs nothing:
    smacle volumes         show your volumes and which machine they are on
    smacle ssh-keys        show the SSH keys on your Vast.ai account
    smacle billing         show balance and auto top-up / low-balance settings only

  SSH set-up (asks before changing anything on your account):
    smacle ssh-setup       create SMACLE's own SSH key and add it to your account
    smacle ssh-attach      attach SMACLE's key to an instance that already existed

  Working with a running instance:
    smacle tunnel          open a private tunnel to ComfyUI on the instance
                           (add --port 8189 to use another port on this PC)
    smacle shell           open a terminal on the instance (no browser needed)
    smacle shell 123 ls    run one command on the instance and show the output
    smacle clean-outputs   delete generated images on the instance (asks first)

  Started by a launcher such as Stability Matrix (package mode):
    smacle --port 8189     find the running instance, start ComfyUI there if needed, open
                           the tunnel on that port, and print "To see the GUI go to: ..."
                           once ComfyUI answers (the same line ComfyUI prints itself).
                           Same as: smacle package --port 8189

Everything shown (except inside an interactive 'smacle shell') is also appended
to terminal.txt next to this script.

With one instance, no number is needed. With several, add the number,
for example: smacle stop 12345

Renting is done by hand on the Vast.ai website; SMACLE never rents.

API key: paste it on SMACLE's screen the first time. SMACLE keeps it in
C:\\Users\\<your name>\\.smacle\\vast_api_key.txt, deliberately NOT in the project
folder, as that folder may be shared. The environment variable VAST_API_KEY works too.
Never put it in this script itself, and never share it with anyone.

terminal.txt is a log for troubleshooting. It can contain instance numbers, addresses
and model names: read it before you share it with anyone.
"""

import base64
import json
import os
import queue
import shutil
import subprocess
import time
import builtins
import contextlib
import datetime
import http.server
import secrets
import re
import shlex
import threading
import webbrowser
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VERSION = "0.98.2"  # MAJOR.MINOR.PATCH, see CHANGELOG.md
API = "https://console.vast.ai/api"  # paths start with /v0/ or /v1/
KEY_FILE = Path.home() / ".smacle" / "vast_api_key.txt"
OLD_KEY_FILE = Path(__file__).resolve().parent / "vast_api_key.txt"
SSH_KEY = Path.home() / ".smacle" / "smacle_ed25519"   # private half; never share it
SSH_PUB = SSH_KEY.with_name(SSH_KEY.name + ".pub")    # public half; safe to share

_key_cache = None


def load_key():
    """Fetch the API key from the environment or from vast_api_key.txt."""
    global _key_cache
    if _key_cache:
        return _key_cache
    if OLD_KEY_FILE.exists():
        # Deliberately not read here, only reported.
        sys.exit(
            "Warning: there is a vast_api_key.txt in the project folder, which "
            "may be shared.\nPlease move it to: %s" % KEY_FILE
        )
    key = os.environ.get("VAST_API_KEY", "").strip()
    if not key and KEY_FILE.is_file():
        key = KEY_FILE.read_text(encoding="utf-8").strip()
    if not key:
        sys.exit(
            "No API key found.\n"
            "Create the file %s containing only your key." % KEY_FILE
        )
    _key_cache = key
    return key


class NoAnswer(SystemExit):
    """No answer right now (the instance over SSH, or Vast.ai): worth trying again in a moment. A SystemExit, like
    SMACLE's other messages, so every place that already handles those keeps working; only code that can wait
    and try again (the download queue) tells it apart."""


class _SameHostAuth(urllib.request.HTTPRedirectHandler):
    """Follows redirects like urllib's own handler, but an Authorization header (the Vast.ai key, a Civitai or Hugging
    Face token) goes only to the host it was meant for. urllib copies it to wherever a redirect points (checked with
    Python 3.13 on 22 November 2026, tests/test_security.py), and a token must never reach another host or a storage
    host (rule 2)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            old, nxt = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(new.full_url)
            if (old.scheme, old.hostname, old.port) != (nxt.scheme, nxt.hostname, nxt.port):
                new.remove_header("Authorization")
        return new


def call(method, path, payload=None):
    """Make a call to the Vast.ai API and return the response."""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + load_key())
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "smacle/" + VERSION)
    for attempt in range(4):
        try:
            with urllib.request.build_opener(_SameHostAuth()).open(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
            break
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")[:500]
            if err.code == 429 and attempt < 3:
                # Too many requests (Vast.ai allows about 10 in a short window): wait as asked, retry.
                try:
                    wait = float(json.loads(detail).get("retry_after", 2))
                except (ValueError, AttributeError):
                    wait = 2
                time.sleep(min(max(wait, 1), 5))
                continue
            if err.code == 429:
                raise NoAnswer("Vast.ai is busy with too many requests from SMACLE; it will work again in a moment.")
            sys.exit("Vast.ai returned error %s: %s" % (err.code, detail))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            raise NoAnswer("Could not connect to Vast.ai: %s" % getattr(err, "reason", err))
    return json.loads(raw) if raw.strip() else {}


_instances_cache = {"at": 0.0, "data": None}
_instances_lock = threading.Lock()
INSTANCES_CACHE_SECONDS = 5


def forget_instances():
    """After starting, stopping or deleting: the next look-up asks Vast.ai again."""
    _instances_cache["at"] = 0.0


def get_instances():
    """All instances; one answer is reused for a few seconds, because the screen, the
    SSH commands and the background checks all ask, and Vast.ai limits requests."""
    with _instances_lock:
        if _instances_cache["data"] is not None and time.time() - _instances_cache["at"] < INSTANCES_CACHE_SECONDS:
            return list(_instances_cache["data"])
        data = _fetch_instances()
        _instances_cache.update(at=time.time(), data=data)
        return list(data)


def _fetch_instances():
    """Fetch all instances (v1 returns them in pages of at most 25)."""
    found, token = [], None
    while True:
        params = {"limit": 25}
        if token:
            params["after_token"] = token
        data = call("GET", "/v1/instances/?" + urllib.parse.urlencode(params))
        page = data.get("instances", [])
        if isinstance(page, dict):
            page = [page]
        found.extend(page)
        token = data.get("next_token")
        if not token:
            return found


SSH_HOST_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}|[0-9A-Fa-f:]{2,39}")


def ssh_address(inst):
    """(host, port) for SSH, like vast-cli: a direct port 22 mapping first,
    otherwise Vast.ai's SSH proxy. None if the instance offers no SSH."""
    mapping = (inst.get("ports") or {}).get("22/tcp")
    found = None
    try:
        if mapping and inst.get("public_ipaddr"):
            found = inst["public_ipaddr"], int(mapping[0]["HostPort"])
        elif inst.get("ssh_host") and inst.get("ssh_port"):
            port = int(inst["ssh_port"])
            if "jupyter" in str(inst.get("image_runtype") or ""):
                port += 1
            found = inst["ssh_host"], port
    except (KeyError, IndexError, TypeError, ValueError):
        pass
    # The address goes to ssh's command line: only a plain host name or IP address and a real port (0.68.1)
    if found and SSH_HOST_OK.fullmatch(str(found[0]).strip()) and 0 < found[1] < 65536:
        return str(found[0]).strip(), found[1]
    return None


def describe(inst):
    """An instance as readable text (ASCII only, works in any terminal)."""
    status = inst.get("actual_status") or inst.get("cur_state") or "?"
    gpu = "%sx %s" % (inst.get("num_gpus", 1), inst.get("gpu_name", "?"))
    price = inst.get("dph_total")
    price = "$%.3f/hour" % price if isinstance(price, (int, float)) else "?"
    addr = ssh_address(inst)
    ssh = "ssh -p %s root@%s" % (addr[1], addr[0]) if addr else "-"
    label = inst.get("label") or ""
    lines = [
        "Instance %s  [%s]  %s" % (inst.get("id"), status, label),
        "    GPU: %s    Current price: %s (approx., incl. storage)" % (gpu, price),
        "    SSH: %s" % ssh,
    ]
    return "\n".join(lines)


def cmd_status():
    instances = get_instances()
    if not instances:
        print("You have no instances.")
        return
    for inst in instances:
        print(describe(inst))
        print()


def set_state(instance_id, state):
    forget_instances()
    result = call("PUT", "/v0/instances/%s/" % instance_id, {"state": state})
    if result.get("success") is False:
        if result.get("error") == "resources_unavailable":
            # Seen on 7 Nov 2026: someone else rented the GPU while the instance was stopped.
            # Calm first line on purpose: people panic first and read afterwards.
            sys.exit("Nothing is lost: your files are safe on instance %s. It just cannot start "
                     "right now, because someone else is renting its GPU. Vast.ai has queued the "
                     "start: it starts by itself as soon as the GPU is free (GPU costs run again "
                     "from then). In a hurry? Rent another instance on the Vast.ai website "
                     "(deleting this one also deletes its files)." % instance_id)
        sys.exit("Vast.ai refused: %s" % (result.get("msg") or result.get("error") or result))


def cmd_stop(instance_id):
    set_state(instance_id, "stopped")
    print("Instance %s is being stopped. Note: storage keeps costing money." % instance_id)


def cmd_start(instance_id):
    set_state(instance_id, "running")
    print("Instance %s is being started. This may take a while; check with 'status'." % instance_id)


def cmd_stop_all():
    running = [i for i in get_instances() if is_running(i)]
    if not running:
        print("Nothing is running.")
        return
    for inst in running:
        set_state(inst.get("id"), "stopped")
        print("Stopped: instance %s" % inst.get("id"))
    print("Note: storage keeps costing money until you delete it.")


def cmd_destroy(instance_id):
    forget_instances()
    print("This permanently deletes instance %s, including its own disk." % instance_id)
    answer = input("Type the instance number to confirm: ").strip()
    if answer != str(instance_id):
        print("Cancelled, nothing has been deleted.")
        return
    call("DELETE", "/v0/instances/%s/" % instance_id)
    print("Instance %s has been deleted." % instance_id)


def gb(value):
    return ("%.1f" % value).rstrip("0").rstrip(".") if isinstance(value, (int, float)) else "?"


def get_volumes():
    # Without owner/type the API returns an empty list; the official vast-cli
    # sends exactly these values ("all_volume" = local and network volumes).
    query = urllib.parse.urlencode({"owner": "me", "type": "all_volume"})
    data = call("GET", "/v0/volumes?" + query)
    found = data.get("volumes", [])
    if isinstance(found, dict):
        found = [found]
    return found


def cmd_volumes():
    volumes = get_volumes()
    if not volumes:
        print("No volumes found.")
        return
    for vol in volumes:
        users = vol.get("instances") or []
        print("Volume %s  [%s]" % (vol.get("id"), vol.get("status", "?")))
        print("    Machine: %s    Size: %s GB    Driver: %s    CUDA max: %s" % (
            vol.get("machine_id", "?"), gb(vol.get("disk_space")),
            vol.get("driver_version", "?"), vol.get("cuda_max_good", "?")))
        print("    Used by instances: %s" % (", ".join(str(u) for u in users) or "none"))
        print()



def get_account_keys():
    """SSH public keys on the Vast.ai account, as a list of dicts."""
    data = call("GET", "/v0/ssh/")
    if isinstance(data, list):
        return data
    for name in ("ssh_keys", "keys", "results"):
        if isinstance(data.get(name), list):
            return data[name]
    return []


def key_body(text):
    """'ssh-ed25519 AAAA... comment' -> 'ssh-ed25519 AAAA...' for comparing keys."""
    return " ".join(str(text).split()[:2])


def cmd_ssh_keys():
    keys = get_account_keys()
    if not keys:
        print("No SSH keys found on your Vast.ai account.")
        return
    mine = key_body(SSH_PUB.read_text(encoding="utf-8")) if SSH_PUB.is_file() else None
    for k in keys:
        text = k.get("public_key") or k.get("ssh_key") or k.get("key") or ""
        parts = str(text).split()
        short = "%s ...%s %s" % (parts[0], parts[1][-12:], " ".join(parts[2:])) if len(parts) >= 2 else "?"
        note = "   <- SMACLE's key" if mine and key_body(text) == mine else ""
        print("Key %s  %s%s" % (k.get("id", "?"), short, note))


def cmd_ssh_setup():
    # 1. Make SMACLE's own key pair, if it does not exist yet.
    if SSH_KEY.is_file() and SSH_PUB.is_file():
        print("SMACLE's SSH key already exists: %s" % SSH_PUB)
    else:
        if not shutil.which("ssh-keygen"):
            sys.exit("ssh-keygen was not found. " + ssh_tools_hint())
        private_folder()
        print("Creating SMACLE's own SSH key in %s ..." % SSH_KEY.parent)
        result = subprocess.run(
            ["ssh-keygen", "-q", "-t", "ed25519", "-f", str(SSH_KEY), "-N", "", "-C", "smacle"])
        if result.returncode != 0 or not SSH_PUB.is_file():
            sys.exit("Creating the SSH key failed.")
        print("Done.")
    public = SSH_PUB.read_text(encoding="utf-8").strip()

    # 2. Add the public half to the Vast.ai account, unless it is already there.
    if any(key_body(k.get("public_key") or k.get("ssh_key") or k.get("key") or "") == key_body(public)
           for k in get_account_keys()):
        print("This key is already on your Vast.ai account. Nothing to do.")
        return
    print()
    print("Next: add the PUBLIC half of this key to your Vast.ai account.")
    print("New instances will then accept SMACLE automatically.")
    print("(Instances that already exist need it attached separately.)")
    answer = input("Type 'yes' to continue: ").strip().lower()
    if answer != "yes":
        print("Cancelled, nothing has been changed on your account.")
        return
    call("POST", "/v0/ssh/", {"ssh_key": public})
    print("The key has been added to your Vast.ai account.")



def ssh_busy_hint(text):
    """A time-out while another SMACLE (its own window) has a tunnel open: seen on 19 November 2026, launching from
    Stability Matrix worked once SMACLE's own tunnel was closed. Suspicion only: the host limits SSH connections."""
    if "timed out" in (text or "").lower():
        return (" If SMACLE's own window has a tunnel open to this instance, close it there (\"Close tunnel\") "
                "and launch again.")
    return ""


def ssh_key_hint(text):
    """A sentence for people when SSH refused SMACLE's key: the instance existed before this key (Vast.ai puts the
    account's keys only on instances made after them), so the key has to be attached to it once."""
    if "Permission denied (publickey)" in (text or ""):
        return (" This instance does not know SMACLE's key yet (for example because it was made before this "
                "installation). Open \"Using SMACLE on another PC, or after reinstalling?\" under Your instances, pick this "
                "instance, press \"Attach SMACLE's key\", wait half a minute, and try again.")
    return ""


def cmd_ssh_attach(instance_id):
    if not SSH_PUB.is_file():
        sys.exit("SMACLE has no SSH key yet. Run 'smacle ssh-setup' first.")
    public = SSH_PUB.read_text(encoding="utf-8").strip()
    call("POST", "/v0/instances/%s/ssh/" % instance_id, {"ssh_key": public})
    print("SMACLE's key has been attached to instance %s." % instance_id)


COMFY_PORT = 8188  # the default local port for a tunnel to ComfyUI (on the instance it is COMFY_REMOTE_PORT)
READY_TIMEOUT = 180  # seconds to wait for ComfyUI to answer through the tunnel


def ssh_tools_hint():
    """Where to get ssh and ssh-keygen, for this computer's system."""
    if sys.platform.startswith("win"):
        return "On Windows 11 they come with the optional feature 'OpenSSH Client': Settings > System > Optional features."
    if sys.platform == "darwin":
        return "macOS normally has them; check that /usr/bin/ssh exists."
    return ("Install your Linux distribution's OpenSSH client (the package is usually called openssh-client or "
            "openssh), then start SMACLE again.")


def ssh_target(instance_id):
    """Check the prerequisites and return the ssh options and user@host for an instance."""
    if not shutil.which("ssh"):
        sys.exit("ssh was not found. " + ssh_tools_hint())
    if not SSH_KEY.is_file():
        sys.exit("SMACLE has no SSH key yet. Run 'smacle ssh-setup' first.")
    inst = next((i for i in get_instances() if str(i.get("id")) == str(instance_id)), None)
    if not inst:
        sys.exit("Instance %s not found. Check the number with 'smacle status'." % instance_id)
    addr = ssh_address(inst)
    if not addr:
        sys.exit("Instance %s has no SSH address (yet). Is it running, and does the image "
                 "accept SSH? Check 'smacle status'." % instance_id)
    host, port = addr
    # A separate known-hosts file per instance: every new instance has a new
    # host key, which would otherwise trigger a "host key changed" warning.
    known_hosts = SSH_KEY.parent / ("known_hosts_%s" % instance_id)
    options = [
        "-i", str(SSH_KEY), "-p", str(port),
        "-o", "StrictHostKeyChecking=accept-new",     # trust a new host on first use
        # 0.82.2: in quotes, or ssh splits a path with a space (a user name like "First Last") into two files
        # (an outside review, 2 December 2026; seen with OpenSSH 9.6)
        "-o", 'UserKnownHostsFile="%s"' % known_hosts,
        "-o", "ServerAliveInterval=30",               # keep the connection alive
    ]
    return options, "root@%s" % host


def comfy_answers(local_port):
    """True when ComfyUI answers on this PC's end of the tunnel."""
    try:
        url = "http://127.0.0.1:%d/system_stats" % local_port
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via a proxy
        with direct.open(url, timeout=3) as resp:
            return resp.status == 200
    except Exception:
        return False


def cmd_tunnel(instance_id, local_port=COMFY_PORT):
    check_template(instance_id)
    options, target = ssh_target(instance_id)
    print("Opening a private tunnel to ComfyUI on instance %s ..." % instance_id)
    print("ComfyUI must be running on the instance.")
    print("Press Ctrl+C to close the tunnel.")
    print()
    cmd = ["ssh"] + options + [
        "-N",                                         # tunnel only, no remote shell
        "-L", "127.0.0.1:%d:127.0.0.1:%d" % (local_port, COMFY_REMOTE_PORT),
        "-o", "ExitOnForwardFailure=yes",             # stop if the local port is taken
        target,
    ]
    proc = subprocess.Popen(cmd)
    try:
        # Wait until ComfyUI answers through the tunnel, then say so in the
        # same words ComfyUI uses, so Stability Matrix can recognise it later.
        waited, ready = 0, False
        while proc.poll() is None and waited < READY_TIMEOUT:
            if comfy_answers(local_port):
                ready = True
                break
            if waited and waited % 15 == 0:
                print("Still waiting for ComfyUI to answer (%d s) ..." % waited)
            time.sleep(1)
            waited += 1
        if ready:
            print("To see the GUI go to: http://127.0.0.1:%d" % local_port)
            sys.stdout.flush()
        elif proc.poll() is None:
            print("The tunnel is open, but ComfyUI did not answer within %d s." % READY_TIMEOUT)
            print("Is ComfyUI started on the instance? The tunnel stays open meanwhile.")
        proc.wait()
    except KeyboardInterrupt:
        end_process(proc)
        print("\nTunnel closed.")
        return
    if proc.returncode not in (0, 130):  # 130 = closed with Ctrl+C
        print("The tunnel stopped (ssh exit code %s)." % proc.returncode)


def cmd_shell(instance_id, command=None):
    options, target = ssh_target(instance_id)
    cmd = ["ssh"] + options
    if command:
        cmd += [target, command]
    else:
        print("Opening a terminal on instance %s. Type 'exit' to leave." % instance_id)
        cmd += ["-t", target]
    try:
        if command:
            # Captured, so the output also lands in terminal.txt.
            result = subprocess.run(cmd, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace")
            print((result.stdout or "") + (result.stderr or ""), end="")
        else:
            result = subprocess.run(cmd)   # interactive: not logged
    except KeyboardInterrupt:
        return
    if command and result.returncode not in (0,):
        print("(the command ended with exit code %s)" % result.returncode)


# Vast.ai's ComfyUI template, the one kind of instance SMACLE works with (image vastai/comfy; source:
# github.com/vast-ai/base-image, derivatives/pytorch/derivatives/comfyui): ComfyUI runs as a supervisor service on
# 127.0.0.1:18188 in /workspace/ComfyUI, with its own Python in /venv/main and its log in /var/log/portal/comfyui.log.
# ComfyUI's own folders under ${WORKSPACE}/ComfyUI (the image's README.template.md and etc/vast_agents/comfyui.md).
# Until 0.65.0 SMACLE also worked with a Stability Matrix image with an SSH server; that route is gone (the author,
# 21 Nov 2026: Vast.ai's template plus Stability Matrix on the user's own PC make it unnecessary).
COMFY_DIR = "/workspace/ComfyUI"
COMFY_REMOTE_PORT = 18188
COMFY_LOG = "/var/log/portal/comfyui.log"
COMFY_PYTHON = "/venv/main/bin/python"
MODELS_ROOT = COMFY_DIR + "/models"
OUTPUT_DIRS = [COMFY_DIR + "/output", COMFY_DIR + "/temp"]    # generated images and previews; 'input' is left alone
FETCH_DIRS = {"Text2Img": COMFY_DIR + "/output"}             # brought home, into this sub-folder on the PC
# Recognised by its service file (part of the image, so also there on a very fresh instance, before the first-boot
# copy of /workspace/ComfyUI: vast_boot.d/36-sync-workspace.sh). Checked inside the start and restart scripts, so it
# costs no SSH call of its own.
TEMPLATE_CHECK = "[ -f /etc/supervisor/conf.d/comfyui.conf ] || { echo NOTEMPLATE; exit 0; }"
TEMPLATE_PROBE = TEMPLATE_CHECK + "; echo TEMPLATE_OK"
NOT_TEMPLATE = ("This instance does not run Vast.ai's ComfyUI template (the template named \"ComfyUI\", image "
                "vastai/comfy). SMACLE works with that template only: rent an instance with it.")


def _not_self(pattern):
    """A pattern for pgrep/pkill -f that does not match the remote shell running it: that shell's
    command line holds the text '[/]workspace/...', which the pattern '[/]workspace/...' does not match."""
    return shlex.quote("[%s]%s" % (pattern[0], pattern[1:]))


REMOTE_TIMEOUT = 120          # seconds; longer jobs (installs, cache clean) pass their own limit
SLOW_REMOTE_TIMEOUT = 1800


def _last_line(out, accept):
    """The last line of an answer from the instance that `accept` takes, else "": text around it (a welcome
    text, a warning) does not get mistaken for the answer."""
    for line in reversed(out.strip().splitlines()):
        if accept(line.strip()):
            return line.strip()
    return ""


# ---- Lasting SSH connections (planned work A, 0.68.0) ----
# Until 0.67.0 every command to the instance was a new SSH connection with a full login: about 6 to 12 a minute in the
# background, several at once at start-up, and on some hosts a login hung for a minute or more (CLAUDE.md, open
# puzzles). Now short commands go through at most LASTING_MAX lasting connections per instance: one login, then each
# command is written to a shell on the instance and its answer read back. New logins happen one at a time. A command
# that may take long (time limit above LASTING_LIMIT) keeps its own connection, so it never holds up the short ones.
# Tunnels, the live log, bringing images home and the token hand-over keep their own connections as before.
LASTING_MAX = 2
LASTING_LIMIT = 120          # seconds; commands allowed longer than this get a connection of their own
LASTING_IDLE = 300           # a lasting connection unused this long is closed
LOGIN_LIMIT = 60             # seconds for a login before it counts as no answer
SLOW_LOGIN = 5               # a login slower than this is noted in the log


class _Lasting:
    """One lasting SSH connection: a shell on the instance that runs one command at a time."""

    def __init__(self, instance_id):
        self.instance = instance_id
        self.proc = None
        self.lines = queue.Queue()
        self.errors = []
        self.used = time.time()
        self.busy = False

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def close(self):
        if self.proc is not None:
            end_process(self.proc, kill=True)   # 0.81.1: and waited for
            try:
                self.proc.stdin.close()
            except (OSError, ValueError):
                pass                          # the other end is gone already
        self.proc = None

    def _read(self, stream, into):
        for raw in stream:
            line = raw.decode("utf-8", "replace")
            into.put(line) if hasattr(into, "put") else into.append(line)
        if hasattr(into, "put"):
            into.put(None)                    # the connection ended

    def open(self, limit):
        """Log in; returns (0, "") or (code, what ssh said). Called with _logins held: one login at a time."""
        options, target = ssh_target(self.instance)
        began = time.time()
        self.proc = subprocess.Popen(
            ["ssh"] + options + ["-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-o", "LogLevel=ERROR",
                                 "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=4", target,
                                 "exec bash --noprofile --norc"],
            # binary pipes: in text mode Windows would turn every "\n" written into "\r\n", which bash would see
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        threading.Thread(target=self._read, args=(self.proc.stdout, self.lines), daemon=True).start()
        self.err_reader = threading.Thread(target=self._read, args=(self.proc.stderr, self.errors), daemon=True)
        self.err_reader.start()
        token = "SMACLE_READY_" + secrets.token_hex(8)
        code, _out = self._exchange("echo %s" % token, token, limit, ready=True)
        took = time.time() - began
        if code != 0:
            if code != 124:
                # ssh ended: its words on stderr may still be on their way (seen in a test: "timed out" instead of
                # "Permission denied", which hid the key hint); wait for the end of stderr, briefly
                self.err_reader.join(timeout=2)
            self.close()
            said = "".join(self.errors).strip()
            if said:
                return 255, said
            return (124, "timed out") if code == 124 else (255, "the connection was closed")
        if took > SLOW_LOGIN:
            print("[%s] SSH: logging in to instance %s took %d s (lasting connection)." % (clock(), self.instance, took))
        return 0, ""

    def _exchange(self, line, token, limit, ready=False):
        """Write one line to the shell; read until the token line. Returns (code, output)."""
        try:
            self.proc.stdin.write((line + "\n").encode("utf-8"))
            self.proc.stdin.flush()
        except (OSError, ValueError):
            return 255, "".join(self.errors).strip() or "the connection was closed"
        out, deadline = [], time.time() + limit
        while True:
            try:
                got = self.lines.get(timeout=max(0.05, deadline - time.time()))
            except queue.Empty:
                return 124, "timed out"
            if got is None:
                return 255, "".join(self.errors).strip() or "the connection was closed"
            if got.startswith(token):
                if ready:
                    return 0, ""
                rest = got[len(token):].strip()
                text = "".join(out)
                return (int(rest) if rest.lstrip("-").isdigit() else 255), (text[:-1] if text.endswith("\n") else text)
            if not ready:
                out.append(got)
            if time.time() > deadline:
                return 124, "timed out"

    def run(self, command, limit):
        """Run one command in a subshell (so `exit` in it ends only the command), its input closed."""
        start, end = "SMACLE_BEGIN_" + secrets.token_hex(8), "SMACLE_END_" + secrets.token_hex(8)
        code, _ = self._exchange("echo %s" % start, start, min(limit, 30), ready=True)   # skips stray output first
        if code != 0:
            self.close()
            return code, "timed out" if code == 124 else _
        encoded = base64.b64encode(command.encode("utf-8")).decode("ascii")
        code, out = self._exchange("( eval \"$(printf %%s %s | base64 -d)\" ) < /dev/null 2>&1; c=$?; echo; echo %s $c"
                                   % (encoded, end), end, limit)
        self.used = time.time()
        if code == 124 or (code == 255 and not self.alive()):
            self.close()                    # still busy or gone: the next command logs in afresh
        return code, out


_lasting = {}                 # instance -> [_Lasting, ...]
_lasting_lock = threading.Lock()
_logins = threading.Lock()    # one login at a time (also across instances)


def close_lasting(instance_id=None):
    """Close the lasting connections of one instance (stopped, deleted) or of all (SMACLE stops)."""
    with _lasting_lock:
        for iid in [instance_id] if instance_id else list(_lasting):
            for c in _lasting.pop(str(iid), []):
                c.close()


def _take_lasting(iid, deadline):
    """A free, living connection of this instance, or a new slot for one; None when all stay busy until deadline."""
    while True:
        with _lasting_lock:
            conns = [c for c in _lasting.get(iid, []) if c.alive() or c.busy]
            for c in conns:
                if not c.busy and time.time() - c.used > LASTING_IDLE:
                    c.close()
            conns = [c for c in conns if c.alive() or c.busy]
            _lasting[iid] = conns
            free = next((c for c in conns if not c.busy), None)
            if free is None and len(conns) < LASTING_MAX:
                free = _Lasting(iid)
                conns.append(free)
            if free is not None:
                free.busy = True
                return free
        if time.time() > deadline:
            return None
        time.sleep(0.1)


def run_remote(instance_id, command, timeout=REMOTE_TIMEOUT):
    """Run a command on the instance and return (exit code, output). Gives up after `timeout` seconds and returns
    (124, "timed out"): an SSH call that never answers must not block SMACLE. Short commands go through a lasting
    connection (see above); one allowed to take long gets its own."""
    if timeout is None or timeout > LASTING_LIMIT:
        return _run_once(instance_id, command, timeout)
    iid, deadline = str(instance_id), time.time() + timeout
    conn = _take_lasting(iid, deadline)
    if conn is None:
        return 124, "timed out"
    try:
        if not conn.alive():
            with _logins:
                if time.time() > deadline:
                    return 124, "timed out"
                code, said = conn.open(min(LOGIN_LIMIT, max(1, deadline - time.time())))
            if code != 0:
                return code, said
        return conn.run(command, max(1, deadline - time.time()))
    finally:
        conn.busy = False


def _run_once(instance_id, command, timeout=REMOTE_TIMEOUT):
    """A command over its own SSH connection (the way every command went until 0.67.0)."""
    options, target = ssh_target(instance_id)
    try:
        # LogLevel=ERROR: no welcome text from the server (Vast.ai's sends one on stderr, which ended up after the
        # command's own answer); errors still come through. OpenSSH shows it only at INFO (sshconnect2.c).
        result = subprocess.run(["ssh"] + options + ["-o", "BatchMode=yes", "-o", "ConnectTimeout=20",
                                                     "-o", "LogLevel=ERROR", target, command],
                                capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def ssh_no_answer(code, out):
    """True when (code, out) from run_remote means SSH itself could not get through (a time-out, a dropped or refused
    connection): the command may not even have run, and trying again later can help. Not for a refused key or a
    changed host key: trying again does not help those."""
    if code == 124:
        return True
    if code != 255:                         # 255: ssh's own error, not the command's
        return False
    return not re.search(r"Permission denied|Host key verification failed|REMOTE HOST IDENTIFICATION", out or "")


def confirm(question):
    return input("%s Type 'yes' to continue: " % question).strip().lower() == "yes"


def cmd_clean_outputs(instance_id):
    code, out = run_remote(instance_id, _outputs_count_cmd())
    lines = out.split()
    if code != 0 or len(lines) < 2:
        sys.exit("Could not look at the instance:\n%s" % out.strip())
    count, megabytes = lines[0], lines[1]
    if count == "0":
        print("There are no generated images on instance %s. Nothing to do." % instance_id)
        return
    print("On instance %s: %s file(s), about %s MB, in:" % (instance_id, count, megabytes))
    for d in OUTPUT_DIRS:
        print("    " + d)
    print("This permanently deletes them on the instance; files on this PC are not touched.")
    if not confirm("Delete them?"):
        print("Cancelled, nothing has been deleted.")
        return
    code, out = run_remote(instance_id, _outputs_delete_cmd())
    print("Done: the generated images on instance %s have been deleted." % instance_id)


def is_running(inst):
    return (inst.get("actual_status") or inst.get("cur_state")) == "running"


def pick_instance(cmd):
    """No number given: use the only suitable instance, or ask for a number."""
    instances = get_instances()
    if cmd == "stop":
        candidates = [i for i in instances if is_running(i)]
        none_msg = "Nothing is running."
    elif cmd == "start":
        candidates = [i for i in instances if not is_running(i)]
        none_msg = "There is no stopped instance to start."
    else:
        candidates = instances
        none_msg = "You have no instances."
    if not candidates:
        sys.exit(none_msg)
    if len(candidates) > 1:
        print("More than one instance fits; please add the number:")
        for inst in candidates:
            print("    smacle %s %s" % (cmd, inst.get("id")))
        sys.exit(1)
    return str(candidates[0].get("id"))


# ---------------------------------------------------------------------------
# SMACLE's own small screen: a local web page, served only on this PC.
# Started by double-clicking smacle.bat (or `smacle ui`). End users never
# need to type commands; the commands above are for testing.
# ---------------------------------------------------------------------------


UI_PORT = 8190                        # the SMACLE screen itself
TUNNEL_PORT = 8189                    # ComfyUI through the tunnel, next to a local ComfyUI on 8188
SETTINGS_FILE = Path.home() / ".smacle" / "settings.json"
LOCK_FILE = Path.home() / ".smacle" / "ui_lock.json"   # version + secret of the running SMACLE


def private_folder():
    """SMACLE's own folder (~/.smacle), made when needed. On Linux and macOS only its owner may enter it: it holds the
    Vast.ai key, the tokens, the SSH key and the settings, which can hold a prompt (0.81.1, after an outside review of
    2 December 2026; until then the folder and files had the default 0755 / 0644). On Windows the folder sits in the
    user's own profile and keeps its rights."""
    folder = KEY_FILE.parent
    folder.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(folder, 0o700)
        except OSError:
            pass
    return folder


def write_private(path, text):
    """Write a text file in SMACLE's folder that, on Linux and macOS, only its owner may read (0o600, also when an
    older SMACLE made the file). On Windows as before."""
    private_folder()
    if os.name == "nt":
        path.write_text(text, encoding="utf-8")
        return
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)


def end_process(proc, kill=False, grace=2):
    """End a process SMACLE started (ssh) and wait for it, so it does not linger: a zombie on Linux and macOS, an open
    handle on Windows (0.81.1, after an outside review of 2 December 2026; until then ended without waiting). Asked to
    stop first, or killed at once with kill=True; killed anyway when it is still there after `grace` seconds."""
    if proc is None:
        return
    try:
        if proc.poll() is None:
            proc.kill() if kill else proc.terminate()
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
            proc.wait(timeout=grace)
        except (OSError, subprocess.TimeoutExpired):
            pass
    except OSError:
        pass
SESSION_ID = secrets.token_hex(6)       # changes with every start; old browser tabs notice and reload
UI_TOKEN = secrets.token_urlsafe(24)  # other websites cannot know this, so cannot press buttons

_tunnel = {"proc": None, "instance": None, "ready": False}


# The screen, downloads and background look-ups all change settings.json: one at a time,
# and every change is read, changed and written while holding this lock.
_settings_lock = threading.RLock()


def load_settings():
    with _settings_lock:
        for attempt in range(10):
            try:
                text = SETTINGS_FILE.read_text(encoding="utf-8")
                break
            except FileNotFoundError:
                return {}
            except OSError:            # Windows: another program (a virus scanner) has it open for a moment
                time.sleep(0.1)
        else:
            raise UiError("Could not read %s. Close programs that may have it open and try again." % SETTINGS_FILE.name)
        try:
            return json.loads(text)
        except ValueError:
            # Unreadable: keep a copy before any change overwrites it, so nothing is lost for good.
            broken = SETTINGS_FILE.with_name("settings.unreadable.json")
            try:
                if not broken.exists():
                    shutil.copyfile(SETTINGS_FILE, broken)
                    print("settings.json could not be read; a copy is kept as %s." % broken.name)
            except OSError:
                pass
            return {}


def save_settings(settings):
    """Write settings.json in one go: first a temporary file, then swap it in, so a crash
    or a second writer never leaves half a file behind."""
    text = json.dumps(settings, indent=2)
    with _settings_lock:
        tmp = SETTINGS_FILE.with_name(SETTINGS_FILE.name + ".tmp")
        write_private(tmp, text)             # 0.81.1: the owner's only on Linux and macOS (it can hold a prompt)
        for attempt in range(20):
            try:
                os.replace(tmp, SETTINGS_FILE)
                return
            except PermissionError:    # Windows: another program has the file open for a moment
                time.sleep(0.1)
        write_private(SETTINGS_FILE, text)   # last resort
        tmp.unlink(missing_ok=True)


@contextlib.contextmanager
def changing_settings():
    """with changing_settings() as settings: ...  Reads, lets you change and saves, with no other
    change in between. Keep slow work (network, SSH) outside the with-block."""
    with _settings_lock:
        settings = load_settings()
        yield settings
        save_settings(settings)


def set_settings(**values):
    with changing_settings() as settings:
        settings.update(values)


class UiError(Exception):
    """A problem to show on screen, in plain language."""


def guarded(fn, *args):
    """Run a SMACLE function; turn its sys.exit() messages into UiError."""
    try:
        return fn(*args)
    except SystemExit as exit_:
        raise UiError(str(exit_.code) if exit_.code not in (None, 0, 1) else "Something went wrong.")


def ui_setup_state():
    have_key = bool(os.environ.get("VAST_API_KEY", "").strip()) or KEY_FILE.is_file()
    return {
        "api_key": have_key,
        "key_in_project_folder": OLD_KEY_FILE.exists(),
        "ssh_key": SSH_KEY.is_file() and SSH_PUB.is_file(),
        "ssh_tools": bool(shutil.which("ssh") and shutil.which("ssh-keygen")),
        "ssh_hint": ssh_tools_hint(),
    }


def ui_save_api_key(key):
    key = (key or "").strip()
    if len(key) < 20 or any(c.isspace() for c in key):
        raise UiError("That does not look like a Vast.ai API key. Copy it again and paste only the key.")
    write_private(KEY_FILE, key)
    global _key_cache
    _key_cache = None
    try:
        guarded(get_instances)          # check that the key works
    except UiError as err:
        KEY_FILE.unlink(missing_ok=True)
        raise UiError("Vast.ai did not accept this key, so it was not saved. (%s)" % err)
    return "The API key works and has been saved on this PC."


def ui_ssh_setup():
    if not (SSH_KEY.is_file() and SSH_PUB.is_file()):
        if not shutil.which("ssh-keygen"):
            raise UiError("ssh-keygen was not found. " + ssh_tools_hint())
        private_folder()
        result = subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-f", str(SSH_KEY),
                                 "-N", "", "-C", "smacle"], capture_output=True)
        if result.returncode != 0 or not SSH_PUB.is_file():
            raise UiError("Creating the SSH key failed.")
    public = SSH_PUB.read_text(encoding="utf-8").strip()
    keys = guarded(get_account_keys)
    if any(key_body(k.get("public_key") or k.get("ssh_key") or k.get("key") or "") == key_body(public)
           for k in keys):
        return "SMACLE's SSH key is ready and already on your Vast.ai account."
    guarded(call, "POST", "/v0/ssh/", {"ssh_key": public})
    return "SMACLE's SSH key has been created and added to your Vast.ai account."


_template_ok = set()                # instances seen to run Vast.ai's template (this session)
_template_lock = threading.RLock()


def check_template(instance_id):
    """Before the tunnel opens: one look over SSH (once per instance per session) that this is Vast.ai's template.
    It also catches a refused key early, with the sentence that points to "Attach SMACLE's key" (the key section
    opens by itself), which the tunnel itself cannot report: it runs quietly in the background."""
    iid = str(instance_id)
    if iid in _template_ok:
        return
    with _template_lock:                    # one look at a time: callers at the same moment share its answer
        if iid in _template_ok:
            return
        code, out = run_remote(iid, TEMPLATE_PROBE, timeout=60)
        if "NOTEMPLATE" in out:
            raise SystemExit(NOT_TEMPLATE)
        if "TEMPLATE_OK" not in out:
            msg = "Could not look at instance %s over SSH: %s%s" % (iid, out.strip()[-200:] or "no answer", ssh_key_hint(out))
            raise NoAnswer(msg) if ssh_no_answer(code, out) else SystemExit(msg)
        _template_ok.add(iid)


def clock():
    """The time of day for log lines about SSH (the author, 21 Nov 2026: to line them up with what he saw)."""
    return time.strftime("%H:%M:%S")


# What `ssh -v` prints at each step of a connection (OpenSSH's own debug messages), in order. Only the name of the
# step and how long it took are logged, never the lines themselves.
SSH_STEPS = [("Connection established", "connected"),
             ("Remote protocol version", "greeting from the server"),
             ("SSH2_MSG_KEXINIT sent", "key exchange started"),
             ("SSH2_MSG_NEWKEYS received", "key exchange done"),
             ("Authentications that can continue", "login asked"),
             ("Authenticated to", "logged in"),
             ("Sending command", "command sent")]
_diagnosed = {}                     # instance -> when SMACLE last ran the look below (at most once every 5 minutes)


def ssh_steps(lines):
    """[(step, seconds)] from (seconds, line) pairs of `ssh -v`'s output: how far a connection got, and when."""
    steps, i = [], 0
    for at, line in lines:
        for k in range(i, len(SSH_STEPS)):
            if SSH_STEPS[k][0] in line:
                steps.append((SSH_STEPS[k][1], at))
                i = k + 1
                break
    return steps


def ssh_diagnose(instance_id, limit=60):
    """After SSH did not answer: one connection with `ssh -v`, to log at which step it hangs (the TCP connection,
    the server's greeting, the key exchange or the login). Runs in the background; nothing is retried."""
    iid = str(instance_id)
    if time.time() - _diagnosed.get(iid, 0) < 300:
        return None
    _diagnosed[iid] = time.time()
    try:
        options, target = ssh_target(iid)
    except (Exception, SystemExit):
        return None
    began, lines = time.monotonic(), []
    proc = subprocess.Popen(["ssh", "-v"] + options + ["-o", "BatchMode=yes", "-o", "ConnectTimeout=20", target, "true"],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            text=True, errors="replace")

    def read():
        for line in proc.stderr:
            lines.append((time.monotonic() - began, line))
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        proc.wait(timeout=limit)
        ended = "it ended (code %s)" % proc.returncode
    except subprocess.TimeoutExpired:
        end_process(proc, kill=True)
        ended = "no further step within %d s" % limit
    reader.join(2)
    steps = ssh_steps(lines)
    said = ", ".join("%s after %.1f s" % (name, at) for name, at in steps) or "not even connected"
    print("[%s] SSH look at instance %s: %s; %s." % (clock(), iid, said, ended))
    return steps


def instance_on_its_way(inst):
    """"starting" or "stopping" while Vast.ai is still on its way to what was asked, else None (0.74.1). After Start,
    `actual_status` stays "stopped" / "exited" for a while; Vast.ai's own CLI looks at `intended_status` too
    (vast-cli vast.py 8238 and 8727, commit 50c16ea). Without this the screen showed the Start button again, as if
    nothing had happened (seen by the author on 28 Nov 2026)."""
    wanted, actual = inst.get("intended_status"), inst.get("actual_status")
    if wanted == "running" and actual != "running":
        return "starting"
    if wanted in ("stopped", "exited") and actual == "running":
        return "stopping"
    return None


def ui_instances():
    rows = []
    for inst in guarded(get_instances):
        price = inst.get("dph_total")
        on_way = instance_on_its_way(inst)
        rows.append({
            "id": str(inst.get("id")),
            "status": ("%s (now: %s)" % (on_way, inst.get("actual_status") or "?") if on_way else
                       inst.get("actual_status") or inst.get("cur_state") or "unknown"),
            "on_way": on_way,
            "running": is_running(inst),
            "gpu": "%sx %s" % (inst.get("num_gpus", 1), inst.get("gpu_name", "?")),
            "price": (("$%.3f/hour" % price) if isinstance(price, (int, float)) else "?")
                     if is_running(inst) else "stopped: storage costs only",
            "ssh": bool(ssh_address(inst)),
            "label": inst.get("label") or "",
        })
    return rows


# ---- Starting ComfyUI on the instance ----
# RES4LYF (third-party custom nodes): off unless the user switches it on, and always this one commit, so an update
# on GitHub never reaches anyone's instance unasked. A newer commit is a deliberate change here (anyone may make it,
# after trying it on a real instance). 1.2.2: "Fix the crash on current ComfyUI after DirectML support was removed".
RES4LYF_URL = "https://github.com/ClownsharkBatwing/RES4LYF"
RES4LYF_COMMIT = "cb2c312d979b3ab4aaca97a3b70f892f4be554f4"     # 1.2.2, 12 Nov 2026 (no tag on GitHub yet)
RES4LYF_LOG = "/workspace/smacle-res4lyf.log"


def node_fetch(folder, url, sha_var):
    """Shell: fetch a node pack at the commit in $<sha_var> into `folder` (a shell word)."""
    return ('{ git init -q %(d)s && git -C %(d)s fetch -q --depth 1 %(url)s "$%(v)s" && git -C %(d)s checkout -q FETCH_HEAD; }'
            % {"d": folder, "url": url, "v": sha_var})


def node_switch(folder, url, sha_var):
    """Shell: a node pack that SMACLE fetched (a git folder) at another commit than $<sha_var> is moved to it."""
    return ('{ [ -d %(d)s/.git ] && [ "$(git -C %(d)s rev-parse HEAD 2>/dev/null)" != "$%(v)s" ] && '
            'git -C %(d)s fetch -q --depth 1 %(url)s "$%(v)s" && git -C %(d)s checkout -q FETCH_HEAD; }'
            % {"d": folder, "url": url, "v": sha_var})


def res4lyf_fetch(folder):
    """Shell: fetch RES4LYF at the commit in $R4L_SHA into `folder` (a shell word); on failure nothing is left behind."""
    return node_fetch(folder, RES4LYF_URL, "R4L_SHA")


def res4lyf_switch(folder):
    """Shell: an existing RES4LYF that SMACLE fetched (a git folder) at another commit than $R4L_SHA is moved to it."""
    return node_switch(folder, RES4LYF_URL, "R4L_SHA")


# ComfyUI-GGUF (0.85.0, the author, 3 December 2026: a text encoder he wants exists only as .gguf). ComfyUI itself
# reads no .gguf (its text_encoders folder takes .safetensors, .pt, .bin and the like: folder_paths.py 10, ComfyUI
# 8211077); this pack adds "CLIPLoader (GGUF)", which reads Qwen3 and other text encoders in that format. Opt-in like
# RES4LYF, always this one commit (12 January 2026, Apache-2.0); moving the pin is a deliberate change.
GGUF_URL = "https://github.com/city96/ComfyUI-GGUF"
GGUF_COMMIT = "6ea2651e7df66d7585f6ffee804b20e92fb38b8a"
GGUF_LOG = "/workspace/smacle-gguf.log"


GGUF_API = "https://api.github.com/repos/city96/ComfyUI-GGUF/commits/main"
_gguf_latest = {"sha": None}


def gguf_commit():
    """The ComfyUI-GGUF commit SMACLE installs: its own pin, unless the user chose a newer one on purpose (0.86.0)."""
    chosen = load_settings().get("gguf_commit")
    return chosen if isinstance(chosen, str) and re.fullmatch(r"[0-9a-f]{40}", chosen) else GGUF_COMMIT


def _github_newest(api, label):
    """GitHub's newest commit of a node pack (no token; GitHub's public API): sha, date and first line."""
    req = urllib.request.Request(api, headers={"Accept": "application/vnd.github+json", "User-Agent": "SMACLE"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as err:
        raise UiError("GitHub could not be asked about %s just now (%s)." % (label, err))
    sha = str(data.get("sha") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise UiError("GitHub gave an answer SMACLE does not understand.")
    commit = data.get("commit") or {}
    return sha, ((commit.get("committer") or {}).get("date") or "")[:10], \
        (commit.get("message") or "").splitlines()[0][:160] if commit.get("message") else ""


def ui_gguf_latest():
    """Ask GitHub for ComfyUI-GGUF's newest commit. Only shown; nothing is installed (0.86.0, the author)."""
    sha, date, message = _github_newest(GGUF_API, "ComfyUI-GGUF")
    _gguf_latest["sha"] = sha
    return {"pinned": GGUF_COMMIT, "using": gguf_commit(), "latest": sha, "date": date, "message": message,
            "page": GGUF_URL + "/commits/main"}


def ui_gguf_use(body):
    """Use the newest commit (only the one GitHub just named), or go back to SMACLE's own."""
    if body.get("newest"):
        if not _gguf_latest["sha"]:
            raise UiError("Look for a newer version first.")
        set_settings(gguf_commit=_gguf_latest["sha"])
        return ("SMACLE now uses ComfyUI-GGUF's newest version (not tried by SMACLE). It is put on the instance the "
                "next time ComfyUI starts; use \"Restart ComfyUI\".")
    set_settings(gguf_commit=None)
    return "SMACLE uses its own version of ComfyUI-GGUF (12 January 2026) again, from the next start of ComfyUI."


def gguf_wanted():
    """Install ComfyUI-GGUF on the instance when it is missing? Off unless the user switches it on."""
    return bool(load_settings().get("gguf", False))


def ui_save_gguf(body):
    enabled = bool(body.get("enabled"))
    set_settings(gguf=enabled)
    return ("ComfyUI-GGUF will be installed when missing, the next time ComfyUI starts (or press Restart ComfyUI)."
            if enabled else "SMACLE will not install ComfyUI-GGUF. If it is already on the instance, it stays there.")


def nodes_wanted():
    """Does a start of ComfyUI possibly install a node pack (and so need more time)?"""
    return res4lyf_wanted() or gguf_wanted()


def res4lyf_commit():
    """The RES4LYF commit SMACLE installs: the checked one, unless the user chose a newer one on purpose."""
    chosen = load_settings().get("res4lyf_commit")
    return chosen if isinstance(chosen, str) and re.fullmatch(r"[0-9a-f]{40}", chosen) else RES4LYF_COMMIT


RES4LYF_API = "https://api.github.com/repos/ClownsharkBatwing/RES4LYF/commits/main"
_r4l_latest = {"sha": None}


def ui_res4lyf_latest():
    """Ask GitHub for RES4LYF's newest commit (no token; GitHub's public API). Only shown; nothing is installed."""
    req = urllib.request.Request(RES4LYF_API, headers={"Accept": "application/vnd.github+json", "User-Agent": "SMACLE"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as err:
        raise UiError("GitHub could not be asked about RES4LYF just now (%s)." % err)
    sha = str(data.get("sha") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise UiError("GitHub gave an answer SMACLE does not understand.")
    _r4l_latest["sha"] = sha
    commit = data.get("commit") or {}
    return {"checked": RES4LYF_COMMIT, "using": res4lyf_commit(), "latest": sha,
            "date": ((commit.get("committer") or {}).get("date") or "")[:10],
            "message": (commit.get("message") or "").splitlines()[0][:160] if commit.get("message") else "",
            "page": RES4LYF_URL + "/commits/main"}


def ui_res4lyf_use(body):
    """Use the newest commit (only the one GitHub just named), or go back to the checked one."""
    if body.get("newest"):
        if not _r4l_latest["sha"]:
            raise UiError("Look for a newer version first.")
        set_settings(res4lyf_commit=_r4l_latest["sha"])
        return ("SMACLE now uses RES4LYF's newest version (not checked by SMACLE). It is put on the instance the next "
                "time ComfyUI starts; use \"Restart ComfyUI\".")
    set_settings(res4lyf_commit=None)
    return "SMACLE uses the checked version of RES4LYF (1.2.2) again, from the next start of ComfyUI."



# SMACLE keeps Stability Matrix's names for the categories in your list (they are also the names in its model
# browser), and translates them to ComfyUI's own folder names (folder_paths.py: checkpoints, loras, vae, ...).
COMFY_FOLDERS = {"StableDiffusion": "checkpoints", "Lora": "loras", "LyCORIS": "loras", "Embeddings": "embeddings",
                 "VAE": "vae", "ESRGAN": "upscale_models", "ControlNet": "controlnet",
                 "TextEncoders": "text_encoders", "DiffusionModels": "diffusion_models", "ClipVision": "clip_vision"}
COMFY_CATEGORIES = {folder: category for category, folder in COMFY_FOLDERS.items() if category != "LyCORIS"}


def model_folder(category):
    """The folder (under MODELS_ROOT) for a category from your list."""
    return COMFY_FOLDERS.get(category) or _safe_filename(category, "checkpoints")


def category_of_folder(folder):
    """The other way round, for files found on the instance."""
    return COMFY_CATEGORIES.get(folder, folder)


VAST_COMFY_STATE = r"""
if curl -s -m 3 http://127.0.0.1:18188/system_stats >/dev/null 2>&1; then echo ALREADY; exit 0; fi
if [ -f /.provisioning ]; then echo PROVISIONING; exit 0; fi
supervisorctl start comfyui >/dev/null 2>&1; echo STARTED
"""


ATTENTION_MARK = "# SMACLE: attention choice"


# The template's sample models (0.74.0; the author: needless space when they are not used). Vast.ai's ComfyUI
# template puts these two in ComfyUI's checkpoints folder (seen on a real instance on 24 Nov 2026): SDXL Turbo as a
# real file of about 6.9 GB in /workspace, SD 1.5 as a link into the image (/opt/model_store), which takes no space of
# its own. With the tick box on, SMACLE removes them before it starts ComfyUI; a model with the same name in your own
# list is never removed. Whether the template puts them back at a later start was not checked: the removal simply
# runs again then.
TEMPLATE_SAMPLES = ("sd_xl_turbo_1.0_fp16.safetensors", "v1-5-pruned-emaonly-fp16.safetensors")


def remove_samples_wanted():
    """Off unless the user switched it on."""
    return load_settings().get("remove_samples", False)


def ui_save_remove_samples(body):
    enabled = bool(body.get("enabled"))
    set_settings(remove_samples=enabled)
    return ("The template's sample models (SDXL Turbo, SD 1.5) are removed from an instance the next time SMACLE starts "
            "ComfyUI there." if enabled else "The template's sample models stay on the instance.")


def samples_script():
    """Shell: remove the template's sample checkpoints (those not in your own model list); one line per removal."""
    mine = {m.get("filename") for m in _models()}
    q = shlex.quote
    return "".join(
        'f=%s; if [ -L "$f" ]; then rm -f "$f" && echo "SAMPLELINK %s"; elif [ -f "$f" ]; then s=$(stat -c %%s "$f"); '
        'rm -f "$f" && echo "SAMPLEFILE %s $s"; fi; ' % (q("%s/checkpoints/%s" % (MODELS_ROOT, n)), n, n)
        for n in TEMPLATE_SAMPLES if n not in mine) + "true"


def vast_prepare_script():
    """Shell for Vast.ai's image, run before ComfyUI (re)starts: install RES4LYF when wanted and missing (pinned), and
    put the attention choice in the image's .env file (read by its start script at every start: comfyui.sh 6,
    utils/environment.sh, 99db19e). A flag whose package cannot be imported is left out (NOATTN)."""
    flag, module = ATTENTIONS.get(attention_choice(), ("", "", ""))[1:3]
    c, py = COMFY_DIR, COMFY_PYTHON
    lines = [TEMPLATE_CHECK, "R4L=%d" % (1 if res4lyf_wanted() else 0), "R4L_SHA=%s" % res4lyf_commit(), "ATTN=%s" % shlex.quote(flag),
             "ATTN_MOD=%s" % shlex.quote(module), "R4L_NEW=0", "C=%s; P=%s" % (shlex.quote(c), shlex.quote(py)),
             'if [ "$R4L" = 1 ] && [ ! -d "$C/custom_nodes/RES4LYF" ]; then',
             '  if %s >> %s 2>&1 && /usr/local/bin/uv pip install -q --python "$P" -r "$C/custom_nodes/RES4LYF/requirements.txt" >> %s 2>&1; then'
             % (res4lyf_fetch('"$C/custom_nodes/RES4LYF"'), RES4LYF_LOG, RES4LYF_LOG),
             '    R4L_NEW=1; echo R4LINSTALLED',
             '  else rm -rf "$C/custom_nodes/RES4LYF"; echo R4LFAILED; fi',
             'elif [ "$R4L" = 1 ] && %s >> %s 2>&1; then' % (res4lyf_switch('"$C/custom_nodes/RES4LYF"'), RES4LYF_LOG),
             '  /usr/local/bin/uv pip install -q --python "$P" -r "$C/custom_nodes/RES4LYF/requirements.txt" >> %s 2>&1' % RES4LYF_LOG,
             '  R4L_NEW=1; echo R4LSWITCHED',
             'fi',
             # 0.85.0: ComfyUI-GGUF the same way (R4L_NEW: a pack was just installed, so ComfyUI restarts once when idle)
             "GG=%d; GG_SHA=%s" % (1 if gguf_wanted() else 0, gguf_commit()),
             'if [ "$GG" = 1 ] && [ ! -d "$C/custom_nodes/ComfyUI-GGUF" ]; then',
             '  if %s >> %s 2>&1 && /usr/local/bin/uv pip install -q --python "$P" -r "$C/custom_nodes/ComfyUI-GGUF/requirements.txt" >> %s 2>&1; then'
             % (node_fetch('"$C/custom_nodes/ComfyUI-GGUF"', GGUF_URL, "GG_SHA"), GGUF_LOG, GGUF_LOG),
             '    R4L_NEW=1; echo GGUFINSTALLED',
             '  else rm -rf "$C/custom_nodes/ComfyUI-GGUF"; echo GGUFFAILED; fi',
             'elif [ "$GG" = 1 ] && %s >> %s 2>&1; then' % (node_switch('"$C/custom_nodes/ComfyUI-GGUF"', GGUF_URL, "GG_SHA"), GGUF_LOG),
             '  /usr/local/bin/uv pip install -q --python "$P" -r "$C/custom_nodes/ComfyUI-GGUF/requirements.txt" >> %s 2>&1' % GGUF_LOG,
             '  R4L_NEW=1; echo GGUFSWITCHED',
             'fi',
             # 0.98.1 (outside review): one word for "a node pack ComfyUI loads only at start changed", whichever pack
             # it was, so package mode restarts for every pack, also one added later (set R4L_NEW=1 above for it)
             '[ "$R4L_NEW" = 1 ] && echo NODESCHANGED',
             'ATTN_FLAG=""',
             'if [ -n "$ATTN" ]; then',
             '  if [ -z "$ATTN_MOD" ] || "$P" -c "import $ATTN_MOD" 2>/dev/null; then ATTN_FLAG="$ATTN"; else echo NOATTN; fi',
             'fi',
             vast_env_script(ATTENTION_MARK, '"$ATTN_FLAG"')]
    if remove_samples_wanted():
        lines.append(samples_script())
    return "\n".join(lines) + "\n"


def changed_packs(out):
    """0.98.1: what the prepare script changed among the node packs ComfyUI loads only at start, for the console:
    their names, or ["a node pack"] when NODESCHANGED came without a known pack word; [] when nothing changed."""
    if "NODESCHANGED" not in out:
        return []
    names = [name for name, words in (("RES4LYF", ("R4LINSTALLED", "R4LSWITCHED")),
                                      ("ComfyUI-GGUF", ("GGUFINSTALLED", "GGUFSWITCHED")))
             if any(w in out for w in words)]
    return names or ["a node pack"]


def _vast_prepare_report(instance_id, out):
    if "ENV_OK" not in out:                # 0.96.2: say so, guess nothing (the line was not written or not confirmed)
        print("The attention choice could not be written to ComfyUI's settings on instance %s; ComfyUI starts with "
              "what was there before." % instance_id)
    if "NOATTN" in out:
        print("Attention '%s' is not installed on instance %s; ComfyUI starts with its default." % (attention_choice(), instance_id))
    if "R4LINSTALLED" in out:
        print("RES4LYF installed on instance %s." % instance_id)
    if "R4LSWITCHED" in out:
        print("RES4LYF on instance %s moved to the chosen version (%s)." % (instance_id, res4lyf_commit()[:7]))
    if "R4LFAILED" in out:
        print("RES4LYF could not be installed on instance %s (see %s there); ComfyUI runs without it."
              % (instance_id, RES4LYF_LOG))
    if "GGUFINSTALLED" in out:
        print("ComfyUI-GGUF installed on instance %s." % instance_id)
    if "GGUFSWITCHED" in out:
        print("ComfyUI-GGUF on instance %s moved to the chosen version (%s)." % (instance_id, gguf_commit()[:7]))
    if "GGUFFAILED" in out:
        print("ComfyUI-GGUF could not be installed on instance %s (see %s there); ComfyUI runs without it."
              % (instance_id, GGUF_LOG))
    files = [line.split() for line in out.splitlines() if line.startswith("SAMPLEFILE ")]
    links = [line.split()[1] for line in out.splitlines() if line.startswith("SAMPLELINK ")]
    freed = sum(int(f[2]) for f in files if len(f) == 3 and f[2].isdigit())
    if files or links:
        print("Removed the template's sample model(s) from instance %s: %s%s." % (
            instance_id, ", ".join([f[1] for f in files] + links),
            " (%.1f GB freed)" % (freed / 1e9) if freed else " (only a link into Vast.ai's image; no space freed)"))


# Restart once when a node pack was just installed or moved and ComfyUI is running and idle: a custom node loads only at
# start.
VAST_R4L_RESTART = r"""
if [ "$R4L_NEW" = 1 ] && curl -s -m 3 http://127.0.0.1:18188/system_stats >/dev/null 2>&1; then
  n=$(curl -s -m 5 http://127.0.0.1:18188/queue | "$P" -c 'import json,sys; d=json.load(sys.stdin); print(len(d.get("queue_running") or []) + len(d.get("queue_pending") or []))' 2>/dev/null)
  if [ "$n" = 0 ]; then supervisorctl restart comfyui >/dev/null 2>&1; echo STARTED; exit 0; fi
  echo R4LBUSY
fi
"""


def start_comfy(instance_id):
    """Start ComfyUI on the instance if it is not running; returns a short status word. Vast.ai's template runs
    ComfyUI as a service, which waits for the first-boot provisioning to finish ("provisioning")."""
    code, out = run_remote(instance_id, vast_prepare_script() + VAST_R4L_RESTART + VAST_COMFY_STATE,
                           timeout=SLOW_REMOTE_TIMEOUT if nodes_wanted() else 60)
    if "NOTEMPLATE" in out:
        print(NOT_TEMPLATE)
        return "notemplate"
    _vast_prepare_report(instance_id, out)
    if "R4LBUSY" in out:
        print("A node pack was just installed; ComfyUI is busy, so it loads with the next Restart ComfyUI.")
    word = _last_line(out, lambda l: l in ("ALREADY", "PROVISIONING", "STARTED"))
    state = {"ALREADY": "already", "PROVISIONING": "provisioning", "STARTED": "started"}.get(word, "failed")
    if state == "failed":                  # say what came back: "see above" must have something above it
        print("Starting ComfyUI on instance %s failed (code %s): %s"
              % (instance_id, code, out.strip()[-300:] or "no answer"), flush=True)
    return state


# 0.96.2 (seen on a real instance on 9 Dec 2026: sage chosen, the first start on a new instance used pytorch).
# Vast.ai's service script reads ${WORKSPACE}/.env once and then waits while the instance provisions (comfyui.sh 6 and
# 25-30, base-image 99db19e; SOURCE_REFERENCES 84), so a line SMACLE writes during that wait misses the first start.
# Once ComfyUI answers, its start arguments are read (as VAST_PREVIEW_CHECK does): when the chosen flag is missing and
# nothing is queued, ComfyUI is restarted once; it reads .env again then.
# 0.98.1 (outside review; read in the source, not seen): the launcher's --preview-method in package mode reaches ComfyUI
# through the same .env file, so it can miss the first start in the same way; it is checked together with the
# attention flag, and both together cause at most one restart. The last value of an option counts.
SETTLE_PY = r"""import json, sys; a = [str(x) for x in json.load(sys.stdin)["system"]["argv"]]
attn, want, last = sys.argv[1], sys.argv[2], None
for i, x in enumerate(a):
    if x == "--preview-method" and i + 1 < len(a):
        last = a[i + 1]
    elif x.startswith("--preview-method="):
        last = x.split("=", 1)[1]
miss = (["attention"] if attn and attn not in a else []) + (["preview"] if want and (last or "none") != want else [])
print("MISSING=" + ",".join(miss) if miss else "HASFLAG")
"""


def vast_attention_settle_script(preview=None):
    """Shell: compare what SMACLE wants on ComfyUI's command line (the chosen attention flag, and in package mode the
    launcher's preview method) with ComfyUI's own start arguments; then the queue. NOFLAG: nothing to compare."""
    flag, module = ATTENTIONS.get(attention_choice(), ("", "", ""))[1:3]
    return "\n".join([
        "ATTN=%s; ATTN_MOD=%s; PV=%s; P=%s" % (shlex.quote(flag), shlex.quote(module), shlex.quote(preview or ""),
                                              shlex.quote(COMFY_PYTHON)),
        'if [ -n "$ATTN" ] && [ -n "$ATTN_MOD" ] && ! "$P" -c "import $ATTN_MOD" 2>/dev/null; then ATTN=""; fi',
        '[ -n "$ATTN$PV" ] || { echo NOFLAG; exit 0; }',
        "s=$(curl -s -m 5 http://127.0.0.1:18188/system_stats) || { echo NOTRUNNING; exit 0; }",
        '[ -n "$s" ] || { echo NOTRUNNING; exit 0; }',
        "printf '%%s' \"$s\" | \"$P\" -c %s \"$ATTN\" \"$PV\" || { echo UNKNOWN; exit 0; }" % shlex.quote(SETTLE_PY),
        "q=$(curl -s -m 5 http://127.0.0.1:18188/queue)",
        "printf '%s' \"$q\" | \"$P\" -c 'import json,sys; d=json.load(sys.stdin); "
        "print(\"QUEUE=%d\" % (len(d.get(\"queue_running\") or []) + len(d.get(\"queue_pending\") or [])))'",
    ]) + "\n"


def settle_attention(instance_id, preview=None):
    """Once ComfyUI answers: make sure it runs with the chosen attention flag and (package mode) the launcher's preview
    method, restarting it at most once for both. Returns 'not-yet' (ComfyUI does not answer yet), 'none' (nothing to
    check), 'ok', 'restarted', 'busy' or 'unknown'."""
    if preview not in PREVIEW_METHODS:
        preview = None
    code, out = run_remote(instance_id, vast_attention_settle_script(preview), timeout=60)
    if "NOFLAG" in out:
        return "none"
    if "NOTRUNNING" in out:
        return "not-yet"
    if "HASFLAG" in out:
        return "ok"
    missing = _last_line(out, lambda l: l.startswith("MISSING="))
    if not missing:
        print("Which %s ComfyUI started with on instance %s could not be read; left as it is."
              % ("attention" if preview is None else "start options", instance_id))
        return "unknown"
    names = []
    if "attention" in missing[8:].split(","):
        names.append("the chosen attention (%s)" % ATTENTIONS[attention_choice()][0])
    if "preview" in missing[8:].split(","):
        names.append("live preview off" if preview == "none" else "live preview (%s)" % preview)
    what = " and ".join(names)
    if _last_line(out, lambda l: l.startswith("QUEUE=")) != "QUEUE=0":
        print("ComfyUI on instance %s started without %s and is busy; the choice takes effect with the next Restart "
              "ComfyUI." % (instance_id, what))
        return "busy"
    run_remote(instance_id, "supervisorctl restart comfyui >/dev/null 2>&1; true", timeout=60)
    print("ComfyUI on instance %s was restarted once so %s take%s effect; it had started without %s (on a new "
          "instance it starts before SMACLE's settings can reach it)."
          % (instance_id, what, "" if len(names) > 1 else "s", "them" if len(names) > 1 else "it"))
    return "restarted"


# (10 Dec 2026, the author: evidence in the log instead of a screenshot) Once ComfyUI is up after a (re)start, one
# line with what it says about itself in /system_stats (ComfyUI server.py 775-823 at 74eb0c4: comfyui_version, argv,
# devices): its version, the attention flag and preview method it was started with, and the GPU. Only logged.
VAST_UP_REPORT = r"""
s=$(curl -s -m 5 http://127.0.0.1:18188/system_stats) || { echo NOTRUNNING; exit 0; }
[ -n "$s" ] || { echo NOTRUNNING; exit 0; }
printf '%s' "$s" | /venv/main/bin/python -c 'import json,sys; d=json.load(sys.stdin); s=d.get("system") or {}; print("UP=" + json.dumps({"version": s.get("comfyui_version"), "argv": s.get("argv") or [], "gpu": ((d.get("devices") or [{}])[0] or {}).get("name")}))' || echo UNKNOWN
"""


def _own_file_hash():
    """0.96.3: the first 8 hex digits of the SHA256 of the smacle.py that runs (also when it is loaded as a
    module), so a log shows which file was tested (17 Nov 2026: an old copy was tested without anyone knowing).
    'unknown' when the file cannot be read; never an error."""
    try:
        import hashlib
        with open(__file__, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:8]
    except Exception:
        return "unknown"


OWN_FILE_HASH = _own_file_hash()          # once, when SMACLE starts


def comfy_up_report(instance_id):
    """One line in the log about the ComfyUI that just came up. True when it answered (the line is written)."""
    code, out = run_remote(instance_id, VAST_UP_REPORT, timeout=60)
    line = _last_line(out, lambda l: l.startswith("UP="))
    if not line:
        return False
    try:
        info = json.loads(line[3:])
    except ValueError:
        return False
    argv = [str(a) for a in info.get("argv") or []]
    flags = {v[1]: v[0] for v in ATTENTIONS.values() if v[1]}
    attn = [a for a in argv if a in flags]
    methods = [argv[i + 1] for i in range(len(argv) - 1) if argv[i] == "--preview-method"]
    method = methods[-1] if methods else None     # 0.98.1: the last one counts, as for ComfyUI and VAST_PREVIEW_CHECK
    gpu = re.sub(r"^cuda:\d+\s*|\s*:\s*\w+$", "", str(info.get("gpu") or "")).strip()
    print("ComfyUI on instance %s is up: version %s, attention %s, live preview %s%s (from its start arguments); "
          "SMACLE %s (file %s)." % (
              instance_id, info.get("version") or "unknown",
              "%s (%s)" % (flags[attn[-1]], attn[-1]) if attn else "ComfyUI's default (no flag)",
              method or "ComfyUI's default", ", GPU " + gpu if gpu else "", VERSION, OWN_FILE_HASH))
    return True


def _report_when_up(instance_id, seconds=READY_TIMEOUT):
    """Wait until ComfyUI answers, then write the one line (once per start). A look every 10 s, a fixed number of them."""
    for _ in range(max(1, int(seconds) // 10)):
        if _tunnel["instance"] != instance_id:
            return
        try:
            if comfy_up_report(instance_id):
                return
        except (Exception, SystemExit):
            pass
        time.sleep(10)


def _settle_attention_for_tunnel(instance_id):
    """Tunnel route: wait until ComfyUI answers, then settle the attention once (at most one restart per start)."""
    while _tunnel["instance"] == instance_id and _tunnel.get("comfy") not in ("failed", "crashed") \
            and time.time() - _tunnel.get("opened", time.time()) < READY_TIMEOUT:
        try:
            result = settle_attention(instance_id)
        except (Exception, SystemExit):
            result = "not-yet"
        if result == "restarted" and _tunnel["instance"] == instance_id:
            _tunnel.update(ready=False, opened=time.time(), comfy="started", problem=None)
        if result != "not-yet":
            _report_when_up(instance_id)
            return
        time.sleep(10)


# Accepted per installation: the note lives next to the program, not in .smacle, so a new
# installation shows the disclaimer again even when the user's .smacle folder stayed.
DISCLAIMER_FILE = Path(__file__).resolve().parent / "disclaimer_accepted.txt"
KOFI_URL = "https://ko-fi.com/thetekknician"   # the author's own page (rule 8: his handle may be named)
KOFI_HTML = ('<div style="margin-top:6px">Like SMACLE? <a href="%s" target="_blank" rel="noopener">Support its author '
             'on Ko-fi &#8599;</a> (entirely voluntary; SMACLE does everything without it).</div>' % KOFI_URL)


def ui_accept_disclaimer():
    DISCLAIMER_FILE.write_text("Disclaimer accepted on %s with SMACLE %s.\n"
                               % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), VERSION), encoding="utf-8")
    print("Disclaimer accepted.")
    return None


def balance_alert():
    settings = load_settings()
    return {"enabled": settings.get("balance_alert_enabled", True), "hours": settings.get("balance_alert_hours", 1)}


def ui_save_balance_alert(body):
    try:
        hours = float(body.get("hours"))
    except (TypeError, ValueError):
        raise UiError("Enter a number of hours.")
    if not 0.25 <= hours <= 100:
        raise UiError("Choose between 0.25 and 100 hours.")
    set_settings(balance_alert_enabled=bool(body.get("enabled")), balance_alert_hours=hours)
    return ("You get a pop-up when your balance lasts less than %g hours at the current rate." % hours
            if body.get("enabled") else "Balance pop-up is off.")


# key: (label, ComfyUI launch flag, Python module that must be importable, short explanation)
ATTENTIONS = {
    "auto": ("ComfyUI's default", "", "", "ComfyUI picks itself; on NVIDIA usually PyTorch attention."),
    "sage": ("SageAttention", "--use-sage-attention", "sageattention", "Often the fastest on RTX 30/40 cards; needs the sageattention package."),
    "flash": ("FlashAttention", "--use-flash-attention", "flash_attn", "Fast; needs the flash-attn package built for this PyTorch."),
    "pytorch": ("PyTorch attention", "--use-pytorch-cross-attention", "", "PyTorch's own built-in attention. Always available."),
    "xformers": ("xformers", "", "xformers", "Used automatically when the xformers package is installed."),
    "split": ("Split attention", "--use-split-cross-attention", "", "Uses less VRAM, slower. For tight memory."),
}


def attention_choice():
    choice = load_settings().get("attention", "auto")
    return choice if choice in ATTENTIONS else "auto"


def ui_save_attention(body):
    choice = body.get("choice")
    if choice not in ATTENTIONS:
        raise UiError("Unknown choice.")
    set_settings(attention=choice)
    return "Attention set to %s. It takes effect the next time ComfyUI starts (Restart ComfyUI)." % ATTENTIONS[choice][0]


def ui_attention_check():
    """Which attention packages are installed in ComfyUI's venv on the instance."""
    iid = _tunnel["instance"] or _model_target()
    if not iid:
        raise UiError("Start an instance first.")
    mods = sorted({m for (_l, _f, m, _e) in ATTENTIONS.values() if m})
    py = shlex.quote(COMFY_PYTHON)
    script = "for m in %s; do %s -c \"import $m\" 2>/dev/null && echo \"HAVE $m\" || echo \"MISS $m\"; done" % (" ".join(mods), py)
    code, out = guarded(run_remote, iid, script)
    have = {line[5:].strip() for line in out.splitlines() if line.startswith("HAVE ")}
    return {k: (not v[2]) or v[2] in have for k, v in ATTENTIONS.items()}


def ui_install_sage():
    """Install SageAttention 1.0.6 into ComfyUI's venv (pure Triton, no compiling) when it is missing. Vast.ai's
    template ships it (Dockerfile 49, 99db19e)."""
    iid = _tunnel["instance"] or _model_target()
    if not iid:
        raise UiError("Start an instance first.")
    py = shlex.quote(COMFY_PYTHON)
    code, out = guarded(run_remote, iid, "%s -c 'import sageattention' 2>/dev/null || /usr/local/bin/uv pip install -q "
                        "--python %s sageattention==1.0.6 2>&1; %s -c 'import sageattention' && echo SAGEOK" % (py, py, py),
                        SLOW_REMOTE_TIMEOUT)
    if "SAGEOK" not in out:
        raise UiError("Installing SageAttention failed: %s" % out.strip()[-200:])
    print("SageAttention 1.0.6 installed on instance %s." % iid)
    return "SageAttention is installed. Choose it above and press Restart ComfyUI."


def res4lyf_wanted():
    """Off unless the user switched it on (since 0.56.0; before, it was on by default)."""
    return load_settings().get("res4lyf", False)


def ui_save_res4lyf(body):
    enabled = bool(body.get("enabled"))
    set_settings(res4lyf=enabled)
    return ("RES4LYF (version 1.2.2) will be installed when missing, the next time ComfyUI starts." if enabled
            else "SMACLE will not install RES4LYF. If it is already on the instance, it stays there.")



GPU_GONE = re.compile(r"CUDA unknown error|No CUDA GPUs are available|Found no NVIDIA driver|"
                      r"Unable to determine the device handle for GPU|CUDA driver initialization failed", re.I)


def comfy_start_problem(log_tail):
    """Why ComfyUI stopped while starting, from the end of its log; None when it did not (yet).
    Only the part after its last start counts, only a traceback through main.py (ComfyUI itself), and only when no
    ready line came after it."""
    text = ANSI_CODES.sub("", log_tail or "")
    last_start = text.rfind("** ComfyUI startup time")
    part = text[last_start:] if last_start >= 0 else text
    tb = part.rfind("Traceback (most recent call last)")
    # A crash of ComfyUI itself runs through main.py; a custom node that fails to load prints a traceback too,
    # but ComfyUI carries on (that one does not go through main.py).
    if tb < 0 or 'main.py", line' not in part[tb:] or READY_WORDS in part[tb:]:
        return None
    if GPU_GONE.search(part):
        return ("ComfyUI cannot find the instance's GPU (\"CUDA unknown error\"). This is a problem of the rented "
                "machine, not of SMACLE: stop and start the instance; if it stays, report it to Vast.ai and rent another.")
    errors = [l.strip() for l in part.splitlines() if re.match(r"\s*\w+(Error|Exception)\b", l)]
    return "ComfyUI stopped while starting: %s" % (errors[-1][:200] if errors else "see the ComfyUI log")


def _watch_comfy_start(instance_id):
    """While the tunnel waits for ComfyUI: every 10 s look whether ComfyUI crashed on start, so the screen can say
    so at once instead of waiting the full READY_TIMEOUT (seen on 19 November 2026: a GPU that had gone away)."""
    while _tunnel["instance"] == instance_id and not _tunnel["ready"] and _tunnel.get("comfy") not in ("failed", "provisioning") \
            and time.time() - _tunnel.get("opened", time.time()) < READY_TIMEOUT:
        time.sleep(10)
        try:
            code, out = run_remote(instance_id, "tail -n 80 %s 2>/dev/null" % shlex.quote(COMFY_LOG),
                                   timeout=30)
        except (Exception, SystemExit):
            continue
        problem = comfy_start_problem(out) if code == 0 else None
        if problem and _tunnel["instance"] == instance_id and not _tunnel["ready"]:
            _tunnel.update(comfy="crashed", problem=problem)
            print(problem)
            return


def _start_comfy_for_tunnel(instance_id):
    try:
        _tunnel["comfy"] = start_comfy(instance_id)
        # Vast.ai's image on its first start: it installs and downloads first; ComfyUI starts after that.
        for _ in range(80):                                  # up to 20 minutes
            if _tunnel["comfy"] != "provisioning" or _tunnel["instance"] != instance_id:
                break
            time.sleep(15)
            _tunnel["opened"] = time.time()                  # the 3-minute wait starts after provisioning
            _tunnel["comfy"] = start_comfy(instance_id)
        _tunnel["problem"] = None
        threading.Thread(target=_watch_comfy_start, args=(instance_id,), daemon=True).start()
        if _tunnel.get("comfy") not in ("failed", "notemplate"):
            threading.Thread(target=_settle_attention_for_tunnel, args=(instance_id,), daemon=True).start()
    except BaseException as err:     # SystemExit from ssh_target included
        _tunnel["comfy"] = "failed"
        print("Starting ComfyUI failed: %s" % err)


def ui_comfy_restart(instance_id):
    """Stop ComfyUI on the instance and start it again (e.g. after installing SageAttention)."""
    code, out = guarded(run_remote, instance_id, vast_prepare_script() + "supervisorctl restart comfyui >/dev/null 2>&1; true",
                        SLOW_REMOTE_TIMEOUT if nodes_wanted() else 60)
    if "NOTEMPLATE" in out:
        raise UiError(NOT_TEMPLATE)
    _vast_prepare_report(instance_id, out)
    if _tunnel["instance"] == instance_id:
        _tunnel.update(ready=False, opened=time.time(), comfy="started", problem=None)
        threading.Thread(target=_watch_comfy_start, args=(instance_id,), daemon=True).start()
        threading.Thread(target=_report_when_up, args=(instance_id,), daemon=True).start()
    print("ComfyUI restarted on instance %s." % instance_id)
    return "ComfyUI is restarting on the instance (usually under a minute)."


def ui_comfy_live_log(instance_id):
    code, out = guarded(run_remote, instance_id,
                        "tail -n 120 %s 2>/dev/null || echo '(no log yet)'" % COMFY_LOG)
    return {"log": out.rstrip() or "(the log is empty)"}


ANSI_CODES = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")   # colour codes in ComfyUI's log, meant for a terminal
# Escape sequences and control characters (C0 and C1). Text from the instance or from a model page can carry them,
# and a console may act on them: set the window title, write to the clipboard (OSC 52), clear the screen. Only colour
# codes (ESC [ ... m), tabs and line ends are kept.
_CONSOLE_JUNK = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|[PX^_][^\x1b]*(?:\x1b\\)?|[ -~]?)"
                           r"|[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_COLOUR = re.compile(r"\x1b\[[0-9;]*m")


def console_safe(text, keep="\n"):
    """Text for a console: colour codes, tabs and the characters in `keep` stay; other escape sequences and control
    characters go (0.68.1)."""
    return _CONSOLE_JUNK.sub(lambda m: m.group(0) if (_COLOUR.fullmatch(m.group(0)) or m.group(0) in keep) else "",
                             text)
CONSOLE_LINE_MAX = 300


def shorten_for_console(line):
    """A line of thousands of characters (ComfyUI lists every unexpected weight on one line) is cut short in the
    console; the full line stays in ComfyUI's log on the instance."""
    plain = ANSI_CODES.sub("", line)
    if len(plain) <= CONSOLE_LINE_MAX:
        return line
    return "%s ... (and %s more characters; the full line is in ComfyUI's log on the instance)" % (
        plain[:CONSOLE_LINE_MAX], format(len(plain) - CONSOLE_LINE_MAX, ","))


def ui_comfy_log(instance_id):
    code, out = guarded(run_remote, instance_id,
        "f=%s; [ -f $f ] || { echo '(no log yet)'; exit 0; }; "
        "echo '== Custom nodes =='; grep -E 'IMPORT FAILED|seconds: .*custom_nodes' $f | tail -n 15; "
        "echo; echo '== Last lines =='; tail -n 40 $f" % COMFY_LOG)
    return {"log": ANSI_CODES.sub("", out).strip() or "(the log is empty)"}


# The logs page (0.77.0, the author's wish, 29 November 2026): every log on one page, each in its own box, opened from
# the main screen's Advanced card. SMACLE's own log is read from terminal.txt on this PC; the instance's logs come in
# one SSH command (on the lasting connection), only while the page is open and visible. What is shown is cleaned:
# your tokens and the Vast.ai key, and anything that looks like a token, become [hidden]; your prompts <prompt>.
LOG_DIR = "/var/log/portal"          # Vast.ai's template writes its services' logs here (vast-ai/base-image)
LOGS_LOCAL_LINES = 400
LOGS_REMOTE_LINES = 200
LOGS_OTHER_LINES = 60
LOGS_LINE_MAX = 1000
LOG_SECTION = "==SMACLE_SECTION "
_SECRET_PATTERNS = [
    # token=…, api_key: …, password=… (also OPEN_BUTTON_TOKEN=…, ?token=… in a link)
    (re.compile(r"(?i)(token|api[_-]?key|access[_-]?key|password|secret)(\s*[=:]\s*)([^\s&'\",;]{6,})"), r"\1\2[hidden]"),
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 [hidden]"),
    (re.compile(r"\bhf_[A-Za-z0-9]{20,}"), "[hidden]"),
]


def _mask_secrets(text):
    """For showing a log on the screen: your own tokens and key (exact) and token-like text become [hidden]."""
    known = [_token(kind) for kind in TOKEN_FILES]
    try:
        known.append(os.environ.get("VAST_API_KEY", "").strip() or
                     (KEY_FILE.read_text(encoding="utf-8").strip() if KEY_FILE.is_file() else ""))
    except OSError:
        pass
    for value in sorted({k for k in known if len(k) >= 8}, key=len, reverse=True):
        text = text.replace(value, "[hidden]")
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def _log_for_screen(text):
    lines = []
    for line in ANSI_CODES.sub("", text).replace("\r\n", "\n").split("\n"):
        line = console_safe(line.split("\r")[-1])              # a progress bar keeps only its last state
        lines.append(line if len(line) <= LOGS_LINE_MAX else line[:LOGS_LINE_MAX] + " …")
    return _mask_secrets(_hide_prompts("\n".join(lines))).strip("\n")


def ui_logs_local(_body=None):
    """SMACLE's own log on this PC: the last lines of terminal.txt (prompts and your home folder were already left
    out when it was written)."""
    try:
        with open(LOG_FILE, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 512 * 1024))
            text = f.read().decode("utf-8", "replace")
    except OSError:
        return {"text": "", "note": "No log yet: SMACLE writes terminal.txt next to smacle.py while it runs."}
    lines = text.replace("\r\n", "\n").rstrip("\n").split("\n")   # not splitlines(): "\r" is a progress bar's step
    return {"text": _log_for_screen("\n".join(lines[-LOGS_LOCAL_LINES:])), "file": str(LOG_FILE.name)}


def logs_script(log_dir=LOG_DIR):
    """One command on the instance that prints every log, each after a marker line."""
    d = shlex.quote(log_dir)
    log = ("sec \"$1\"; if [ -f \"$d/$1.log\" ]; then tail -n %d \"$d/$1.log\"; "
           "else echo \"(there is no $1.log)\"; fi" % LOGS_REMOTE_LINES)
    # ComfyUI first (a wide box), then the small ones two by two: the services, the start, every other log
    return ("d=%s; sec() { echo '%s'\"$1\"; }; one() { %s; }; one comfyui; "
            "sec services; (supervisorctl status 2>&1 || echo '(the service list could not be read)') | head -n 40; "
            "one provisioning; "
            "for f in \"$d\"/*.log; do [ -f \"$f\" ] || continue; b=$(basename \"$f\" .log); "
            "case \"$b\" in comfyui|provisioning) continue;; esac; sec \"other:$b\"; tail -n %d \"$f\"; done; true"
            % (d, LOG_SECTION, log, LOGS_OTHER_LINES))


LOG_TITLES = {
    "services": ("Services on the instance",
                 "What runs on the instance and whether it is running (supervisorctl status)."),
    "comfyui": ("ComfyUI on the instance",
                "ComfyUI's own log: its start, custom nodes that loaded or failed, every job, and errors."),
    "provisioning": ("Start of the instance",
                     "What Vast.ai's template did when the instance started: installs and downloads."),
}


def ui_logs_instance(_body=None):
    """The instance's logs (one SSH command): its services, ComfyUI, its start, and every other log there."""
    try:
        iid = _model_target()
    except UiError:
        iid = None
    if not iid:
        return {"instance": None, "note": "No instance to look at: start one, or open the tunnel to one when "
                                          "several are running.", "sections": []}
    code, out = guarded(lambda: run_remote(iid, logs_script(LOG_DIR), timeout=30))
    sections, current = [], None
    for line in out.replace("\r\n", "\n").split("\n"):   # not splitlines(): "\r" is a progress bar's step
        if line.startswith(LOG_SECTION):
            key = re.sub(r"[^A-Za-z0-9:._-]", "", line[len(LOG_SECTION):])[:60] or "log"
            name = key.split(":", 1)[-1]
            title, about = LOG_TITLES.get(key, ("%s (on the instance)" % name,
                                                "Another service of Vast.ai's template (%s/%s.log)." % (LOG_DIR, name)))
            current = {"key": key, "title": title, "about": about, "lines": []}
            sections.append(current)
        elif current is not None:
            current["lines"].append(line)
    if not sections:
        raise UiError("The instance did not answer with its logs (%s)." % (out.strip()[-160:] or "code %s" % code))
    return {"instance": iid, "sections": [{"key": s["key"], "title": s["title"], "about": s["about"],
                                           "text": _log_for_screen("\n".join(s["lines"]))} for s in sections]}


def ui_tunnel_state():
    proc = _tunnel["proc"]
    if proc is not None and proc.poll() is not None:
        _tunnel.update(proc=None, instance=None, ready=False)
    if _tunnel["proc"] is not None and not _tunnel["ready"]:
        _tunnel["ready"] = comfy_answers(TUNNEL_PORT)
    return {"open": _tunnel["proc"] is not None, "instance": _tunnel["instance"],
            "ready": _tunnel["ready"], "comfy": _tunnel.get("comfy"), "problem": _tunnel.get("problem"),
            # stop waiting (and asking) after a while; the screen then says so
            "timeout": bool(_tunnel["proc"] is not None and not _tunnel["ready"]
                            and time.time() - _tunnel.get("opened", time.time()) > READY_TIMEOUT), "url": "http://127.0.0.1:%d" % TUNNEL_PORT}


def set_autostart(instance_id):
    """Opt-in: at SMACLE's start, open the tunnel to this instance and show SMACLE Generate (None = off)."""
    set_settings(autostart=str(instance_id) if instance_id else None)
    return ("At start, SMACLE now opens the tunnel to instance %s and shows SMACLE Generate." % instance_id
            if instance_id else "At start, SMACLE shows its main screen again.")


def autostart_page(url):
    """The extra page to open at start, next to the main screen: SMACLE Generate with the tunnel opening, when the
    chosen instance runs; otherwise just the main screen's own URL. Never starts a stopped instance (it costs money)."""
    iid = load_settings().get("autostart")
    if not iid:
        return url
    try:
        inst = next((i for i in get_instances() if str(i.get("id")) == iid), None)
        if inst is None:
            set_settings(autostart=None)
            print("Auto-start: instance %s no longer exists; showing the main screen (auto-start switched off)." % iid)
            return url
        if not (is_running(inst) and ssh_address(inst)):
            print("Auto-start: instance %s is not running; showing the main screen." % iid)
            return url
        ui_open_tunnel(iid)
        print("Auto-start: opening SMACLE Generate with instance %s." % iid)
        return url + "/generate"
    except (Exception, SystemExit) as err:
        print("[%s] Auto-start: could not open the tunnel (%s); showing the main screen." % (clock(), err if str(err) else "no answer"))
        return url


def ui_open_tunnel(instance_id):
    ui_close_tunnel()
    began = time.time()
    try:
        check_template(instance_id)
    except NoAnswer as err:
        print("[%s] Tunnel: instance %s did not answer over SSH (after %d s): %s" % (clock(), instance_id, time.time() - began, err))
        threading.Thread(target=ssh_diagnose, args=(instance_id,), daemon=True).start()
        raise UiError("The instance is running, but did not answer over SSH within a minute (its SSH connection is slow "
                      "right now). Try again in a moment.")
    except SystemExit as err:
        raise UiError(str(err))
    if time.time() - began > 10:
        print("[%s] Tunnel: instance %s took %d s to answer over SSH." % (clock(), instance_id, time.time() - began))
    options, target = guarded(ssh_target, instance_id)
    # 0.82.2: 127.0.0.1 on both sides: never wider than this PC, even with GatewayPorts in the user's ssh settings
    cmd = ["ssh"] + options + ["-N", "-L", "127.0.0.1:%d:127.0.0.1:%d" % (TUNNEL_PORT, COMFY_REMOTE_PORT),
                               "-o", "ExitOnForwardFailure=yes", "-o", "BatchMode=yes",
                               # quiet: otherwise every knock while ComfyUI is still starting
                               # prints "channel open failed: Connection refused"
                               "-o", "LogLevel=QUIET", target]
    _tunnel.update(proc=subprocess.Popen(cmd, stdin=subprocess.DEVNULL), instance=instance_id,
                   ready=False, comfy="starting", opened=time.time(), problem=None)
    print("Tunnel to instance %s opened on port %d." % (instance_id, TUNNEL_PORT))
    threading.Thread(target=_start_comfy_for_tunnel, args=(instance_id,), daemon=True).start()
    threading.Thread(target=auto_identify, args=(instance_id,), daemon=True).start()
    return "Tunnel opening, and ComfyUI is being started on the instance if needed."



def ui_close_tunnel():
    proc = _tunnel["proc"]
    if proc is not None and proc.poll() is None:
        end_process(proc)                     # 0.81.1: and waited for
        print("Tunnel closed.")
    _tunnel.update(proc=None, instance=None, ready=False, comfy=None)
    return "Tunnel closed."


OUTPUT_PLACEHOLDER = "_output_images_will_be_put_here"   # ComfyUI's empty marker file: not an image


def _outputs_count_cmd():
    """Shell command that prints: number of generated files, their size in MB (placeholder left out)."""
    dirs = " ".join(shlex.quote(d) for d in OUTPUT_DIRS)
    return ("find %s -type f ! -name '%s' -printf '%%s\\n' 2>/dev/null | "
            "awk '{n++; s+=$1} END {print n+0, int(s/1048576+0.5)}'" % (dirs, OUTPUT_PLACEHOLDER))


def _outputs_delete_cmd():
    dirs = " ".join(shlex.quote(d) for d in OUTPUT_DIRS)
    return "find %s -type f ! -name '%s' -delete 2>/dev/null; true" % (dirs, OUTPUT_PLACEHOLDER)


def ui_outputs_info(instance_id):
    code, out = guarded(run_remote, instance_id, _outputs_count_cmd())
    parts = out.split()
    if code != 0 or len(parts) < 2:
        raise UiError("Could not look at the instance. Is it running?")
    return {"files": int(parts[0]), "mb": int(parts[1]) if parts[0] != "0" else 0}


def ui_delete_outputs(instance_id):
    guarded(run_remote, instance_id, _outputs_delete_cmd())
    print("Generated images deleted on instance %s." % instance_id)
    return "The generated images on the instance have been deleted. Files on this PC are untouched."


# ---- Bringing generated images home (requirement 2) ----
# Only these folders are brought home; ComfyUI's temp folder holds previews only.
FETCH_SETTLE_SECONDS = 10       # skip files younger than this: they may still be written
# What is brought home (0.68.1): what ComfyUI makes (images, video, sound, 3D, its workflow and text files). Anything
# else in the output folder (a program, a shortcut, a web page, a saved checkpoint) stays on the instance: the instance
# is a stranger's machine, and nothing from it should land in your pictures folder that could run when opened.
FETCH_KINDS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".avif", ".apng",
               ".mp4", ".webm", ".mov", ".mkv", ".avi", ".m4v",
               ".flac", ".wav", ".mp3", ".ogg", ".opus", ".m4a", ".aac",
               ".glb", ".gltf", ".obj", ".ply", ".stl", ".json", ".txt"}
_fetch_left_said = set()
FETCH_INTERVAL = 30             # seconds between automatic checks
_fetch_lock = threading.Lock()
_fetch_state = {"last": None}


def remote_cmd(instance_id, command):
    """The ssh command line that runs 'command' on the instance (no terminal, binary-safe)."""
    options, target = ssh_target(instance_id)
    return ["ssh"] + options + ["-T", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", target, command]


def default_pictures_folder():
    """The SMACLE folder inside the user's own pictures folder. On Linux that is the folder the desktop names
    (xdg-user-dir PICTURES, e.g. ~/Afbeeldingen on a Dutch system); elsewhere, and as a fallback, ~/Pictures."""
    if sys.platform.startswith("linux") and shutil.which("xdg-user-dir"):
        try:
            found = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True, timeout=5).stdout.strip()
            if found and Path(found).is_absolute() and Path(found) != Path.home():
                return Path(found) / "SMACLE"
        except (OSError, subprocess.SubprocessError):
            pass
    return Path.home() / "Pictures" / "SMACLE"


def outputs_folder():
    folder = load_settings().get("outputs_folder")
    return Path(folder) if folder else default_pictures_folder()


def _free_name(path):
    """path, or 'name (2).png', 'name (3).png' ... if a different file already has that name."""
    n = 2
    candidate = path
    while candidate.exists():
        candidate = path.with_name("%s (%d)%s" % (path.stem, n, path.suffix))
        n += 1
    return candidate


def fetch_outputs(instance_id, command_for=None):
    """Copy finished images from the instance to this PC, check every copy, and only
    then delete those files on the instance. Returns (count, bytes, problems)."""
    command_for = command_for or (lambda cmd: remote_cmd(instance_id, cmd))
    folders = FETCH_DIRS
    with _fetch_lock:
        # 1. What is there? (size, path) per finished file, NUL-separated.
        try:
            listing = subprocess.run(command_for(
            "for d in %s; do [ -d \"$d\" ] && find \"$d\" -type f ! -name '_output_images_will_be_put_here' ! -newermt '%d seconds ago' "
            "-printf '%%s\\t%%p\\0'; done; true"
            % (" ".join(shlex.quote(d) for d in folders.values()), FETCH_SETTLE_SECONDS)),
            capture_output=True, stdin=subprocess.DEVNULL, timeout=REMOTE_TIMEOUT)
        except subprocess.TimeoutExpired:
            raise UiError("The instance did not answer in time. Try again in a moment.")
        if listing.returncode != 0:
            raise UiError("Could not look at the instance. Is it running?")
        wanted, other = {}, []
        for entry in listing.stdout.split(b"\0"):
            if b"\t" in entry:
                size, path = entry.split(b"\t", 1)
                path = path.decode("utf-8", "replace")
                if os.path.splitext(path)[1].lower() in FETCH_KINDS:
                    wanted[path] = int(size)
                else:
                    other.append(path)
        new_other = [p for p in other if p not in _fetch_left_said]
        if new_other:
            _fetch_left_said.update(new_other)
            print("Bringing images home: %d file(s) of another kind stay on instance %s (only what ComfyUI makes, such "
                  "as images, video and sound, comes to this PC): %s" % (len(new_other), instance_id,
                                                     ", ".join(os.path.basename(p) for p in new_other[:5])
                                                     + (" ..." if len(new_other) > 5 else "")))
        if not wanted:
            return 0, 0, 0
        # 2. Stream them as one tar archive (paths relative to /), read it on the fly.
        root = outputs_folder()
        root.mkdir(parents=True, exist_ok=True)
        proc = subprocess.Popen(command_for("tar cf - -C / --null -T -"),
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        names = b"".join(p.lstrip("/").encode("utf-8") + b"\0" for p in wanted)
        writer = threading.Thread(target=lambda: (proc.stdin.write(names), proc.stdin.close()), daemon=True)
        writer.start()
        verified, total = [], 0
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
                for member in archive:
                    if not member.isfile():
                        continue
                    remote = "/" + member.name
                    label = next((k for k, d in folders.items() if remote.startswith(d + "/")), None)
                    if wanted.get(remote) != member.size or label is None:
                        continue                              # changed meanwhile: next round
                    rel = remote[len(folders[label]) + 1:]
                    local = (root / label / rel).resolve()
                    if root.resolve() not in local.parents:   # never write outside the folder
                        continue
                    if os.path.splitext(member.name)[1].lower() not in FETCH_KINDS:
                        continue                              # never asked for: not written here
                    part = None
                    try:
                        if local.exists() and local.stat().st_size == member.size:
                            verified.append(remote)           # already home (an earlier run)
                            continue
                        local.parent.mkdir(parents=True, exist_ok=True)
                        local = _free_name(local)
                        part = local.with_name(local.name + ".part")
                        source = archive.extractfile(member)
                        with open(part, "wb") as out:
                            shutil.copyfileobj(source, out, 1024 * 1024)
                        if part.stat().st_size == member.size:
                            part.replace(local)
                            verified.append(remote)
                            total += member.size
                        else:
                            part.unlink(missing_ok=True)
                    except OSError:                           # a name this PC cannot hold: it stays there
                        if part is not None:
                            try:
                                part.unlink(missing_ok=True)
                            except OSError:
                                pass
                        continue
        except tarfile.TarError:
            pass                                              # whatever was verified still counts
        finally:
            proc.stdout.close()
            proc.wait()
        # 3. Delete on the instance only what is safely on this PC.
        if verified:
            try:
                subprocess.run(command_for("xargs -0 rm -f --"),
                               input=b"".join(v.encode("utf-8") + b"\0" for v in verified),
                               capture_output=True, timeout=REMOTE_TIMEOUT)
            except subprocess.TimeoutExpired:
                pass        # they stay on the instance; the next round finds them already home and removes them
        return len(verified), total, len(wanted) - len(verified)


def ui_fetch_outputs(instance_id, quiet=False):
    count, size, problems = guarded(fetch_outputs, instance_id)
    stamp = datetime.datetime.now().strftime("%H:%M")
    if count or problems or not quiet:
        _fetch_state["last"] = ("%s: %d image(s) brought home%s" % (stamp, count,
                                ", %d could not be copied yet and stay on the instance" % problems if problems else ""))
    if count:
        print("Brought %d image(s) (%.1f MB) home from instance %s to %s; removed them there."
              % (count, size / 1048576, instance_id, outputs_folder()))
    if problems:
        print("%d image(s) on instance %s could not be copied yet; they stay there." % (problems, instance_id))
    if not count and not problems:
        return "There were no new images on the instance."
    return ("%d image(s) are now in %s and have been removed from the instance." % (count, outputs_folder())
            + (" %d could not be copied yet and stay on the instance; try again." % problems if problems else ""))


def fetch_settings():
    """Bringing images home is not a setting (since 0.53.0): while the tunnel is open, whatever ComfyUI makes on the
    instance (images made outside SMACLE Generate, for example in ComfyUI's own screen) is brought home and
    removed there. Generate's own images never stay there in the first place."""
    return True


def ui_save_outputs_folder(body):
    """Where images are saved on this PC (chosen in SMACLE Generate). Empty = the default folder."""
    text = (body.get("folder") or "").strip().strip('"')
    if not text:
        with changing_settings() as settings:
            settings.pop("outputs_folder", None)
        return "Images are saved in %s again (the default)." % outputs_folder()
    folder = Path(os.path.expandvars(os.path.expanduser(text)))
    if not folder.is_absolute():
        raise UiError("Use a full folder path, for example C:\\Users\\you\\Pictures\\SMACLE.")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / ".smacle-write-test"
        probe.write_bytes(b"")
        probe.unlink()
    except OSError as err:
        raise UiError("SMACLE cannot save in that folder: %s" % err)
    set_settings(outputs_folder=str(folder))
    print("Images are now saved in %s." % folder)
    return "Images are now saved in %s." % folder


def ui_open_outputs_folder():
    folder = outputs_folder()
    folder.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(str(folder))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    else:
        subprocess.Popen(["xdg-open", str(folder)])
    return "Opened %s." % folder


def auto_fetch_loop():
    """While the tunnel is open and ComfyUI answers, bring new images home every half minute."""
    while True:
        time.sleep(FETCH_INTERVAL)
        try:
            iid = _tunnel["instance"]
            if iid and _tunnel["ready"] and fetch_settings():
                ui_fetch_outputs(iid, quiet=True)
        except Exception as err:   # never let the watcher die
            print("Bringing images home failed: %s" % err)


def ui_fetch_state():
    return {"auto": fetch_settings(), "folder": str(outputs_folder()), "last": _fetch_state["last"]}


def _close_tunnels_of(instance_id):
    """The ComfyUI tunnel (and the lasting SSH connections) of an instance that is being stopped or deleted."""
    if _tunnel["instance"] == instance_id:
        ui_close_tunnel()
    close_lasting(instance_id)


def ui_set_state(instance_id, state):
    guarded(set_state, instance_id, state)
    if state == "stopped":
        _close_tunnels_of(instance_id)
    word = "starting" if state == "running" else "stopping"
    print("Instance %s %s." % (instance_id, word))
    return "Instance %s is %s. This can take a minute." % (instance_id, word)


def ui_destroy(instance_id, confirmation):
    if str(confirmation).strip() != str(instance_id):
        raise UiError("The number you typed does not match. Nothing has been deleted.")
    _close_tunnels_of(instance_id)
    guarded(call, "DELETE", "/v0/instances/%s/" % instance_id)
    print("Instance %s deleted." % instance_id)
    return "Instance %s has been deleted." % instance_id


_cost = {"start_credit": None, "started": None}


def account_billing():
    """Balance and billing settings. The reply also contains the API key and
    personal details, so only these fields are taken; the rest is never shown or logged."""
    me = guarded(call, "GET", "/v0/users/current")
    me = me if isinstance(me, dict) else {}
    credit = me.get("credit")
    if not isinstance(credit, (int, float)):
        raise UiError("Vast.ai did not report a balance.")
    autobill = me.get("autobill_threshold")
    alert_on = bool(me.get("balance_threshold_enabled"))
    alert_at = me.get("balance_threshold")
    return {
        "credit": float(credit),
        # Auto top-up is on when a threshold is set (Vast.ai docs: "autobilling threshold").
        "auto_topup": autobill not in (None, "", 0, "0"),
        "auto_topup_at": autobill,
        "alert_on": alert_on,
        "alert_at": alert_at,
        "card_saved": bool(me.get("has_billing")),
    }


def ui_costs():
    billing = account_billing()
    credit = billing["credit"]
    if _cost["start_credit"] is None:
        _cost.update(start_credit=credit, started=time.time())
    rate = sum(i.get("dph_total") or 0 for i in guarded(get_instances)
               if is_running(i) and isinstance(i.get("dph_total"), (int, float)))
    return {
        "balance": round(credit, 2),
        "spent": round(max(0.0, _cost["start_credit"] - credit), 3),
        "minutes": int((time.time() - _cost["started"]) / 60),
        "rate": round(rate, 3),
        "hours_left": round(credit / rate, 1) if rate > 0 else None,
        "auto_topup": billing["auto_topup"],
        "auto_topup_at": billing["auto_topup_at"],
        "alert_on": billing["alert_on"],
        "alert_at": billing["alert_at"],
        "card_saved": billing["card_saved"],
    }


_idle = {}   # instance id -> {"since": time it became idle, "comfy": bool}


def instance_activity(instance_id):
    """True = a generation is running or queued, or a model is downloading; False = idle (queue
    empty or ComfyUI not running); None = could not check (e.g. SSH not reachable yet)."""
    with _dl_lock:
        queued_here = any(j.get("instance") == instance_id and j["status"] in ("queued", "downloading")
                          for j in _dl["jobs"].values())
    try:
        code, out = run_remote(instance_id,
            "curl -s -m 5 http://127.0.0.1:%d/queue || echo NOCOMFY; "
            # also downloads started before SMACLE was restarted
            "pgrep -f %s >/dev/null 2>&1 && echo SMACLE_DL_BUSY; true"
            % (COMFY_REMOTE_PORT, _not_self(DL_DIR + "/fetch.py")))
    except SystemExit:
        return None, False
    if code != 0:
        return None, False
    # read line by line: text around the answer (a welcome text, a warning) must not hide it
    lines = [line.strip() for line in out.splitlines()]
    downloading = queued_here or "SMACLE_DL_BUSY" in lines
    out = next((line for line in lines if line.startswith("{")), "")
    if not out:
        return downloading, False
    try:
        queue = json.loads(out)
    except ValueError:
        return (True if downloading else None), True
    busy = len(queue.get("queue_running") or []) + len(queue.get("queue_pending") or [])
    return busy > 0 or downloading, True


def auto_stop_settings():
    settings = load_settings()
    minutes = settings.get("auto_stop_minutes", 30)
    return bool(settings.get("auto_stop_enabled")), int(minutes) if str(minutes).isdigit() else 30


def auto_stop_loop():
    """Runs in the background while SMACLE's window is open."""
    while True:
        try:
            enabled, minutes = auto_stop_settings()
            if not enabled:
                _idle.clear()
            else:
                running = [i for i in guarded(get_instances) if is_running(i) and ssh_address(i)]
                seen = set()
                for inst in running:
                    iid = str(inst.get("id"))
                    seen.add(iid)
                    active, comfy = instance_activity(iid)
                    if active is None:
                        continue                      # unknown: never stop on a guess
                    if active:
                        _idle.pop(iid, None)
                        continue
                    entry = _idle.setdefault(iid, {"since": time.time()})
                    entry["comfy"] = comfy
                    if time.time() - entry["since"] >= minutes * 60:
                        _close_tunnels_of(iid)
                        guarded(set_state, iid, "stopped")
                        _idle.pop(iid, None)
                        print("Auto-stop: instance %s stopped after %d minutes without activity."
                              % (iid, minutes))
                for iid in list(_idle):
                    if iid not in seen:
                        _idle.pop(iid, None)
        except Exception as err:   # never let the watcher die; try again next minute
            print("Auto-stop check failed: %s" % err)
        time.sleep(60)


def ui_auto_stop_state():
    enabled, minutes = auto_stop_settings()
    now = time.time()
    return {"enabled": enabled, "minutes": minutes,
            "instances": {iid: {"idle_min": int((now - e["since"]) / 60), "comfy": e.get("comfy", False)}
                          for iid, e in _idle.items()}}


def ui_save_auto_stop(body):
    try:
        minutes = int(body.get("minutes"))
    except (TypeError, ValueError):
        raise UiError("Please enter a number of minutes.")
    if not 5 <= minutes <= 720:
        raise UiError("Choose between 5 and 720 minutes.")
    enabled = bool(body.get("enabled"))
    set_settings(auto_stop_enabled=enabled, auto_stop_minutes=minutes)
    _idle.clear()
    if enabled:
        return "Automatic stop is ON: idle instances stop after %d minutes (while this window is open)." % minutes
    return "Automatic stop is OFF."



# ---- SMACLE Generate: a basic text-to-image screen (talks to ComfyUI through the tunnel) ----
# Same ideas as Stability Matrix Inference: model, prompt, negative prompt, LoRAs, embeddings,
# sampler settings, size, seed, batch, live preview, stop. The workflow is built in code per
# generation (as SM does), so ComfyUI's own template screen never matters.
GEN_PREFIX = "SMACLE"
GEN_DEFAULTS = {
    "model": "", "positive": "masterpiece, best quality, ",
    "negative": "worst quality, low quality, lowres, bad anatomy, bad hands, extra fingers, "
                "missing fingers, jpeg artifacts, signature, watermark, username, artist name, blurry",
    "loras": [], "sampler": "euler_ancestral", "scheduler": "normal", "steps": 25, "cfg": 5.5,
    "width": 832, "height": 1216, "seed": -1, "batch_size": 1, "batch_count": 1, "clip_skip": 2,
    "text_encoder": "", "te_type": "", "vae": "", "ws_save": True, "upscaler": "", "keep_meta": True,
    "forget_prompt": False,    # 0.75.0: the prompt is not kept in the settings file
    "scale": 1.0,              # 0.80.0: the size times this, the ratio kept (1 to 2)
    # 0.82.0: hires fix, 0, 1 or 2 passes; per pass an upscale model ("" = plainly), "upscale by", denoise, and steps
    # and CFG ("" = the same as the first pass)
    "hires_passes": 0,
    "hires": [{"upscaler": "", "factor": 1.25, "denoise": 0.3, "steps": "", "cfg": ""},
              {"upscaler": "", "factor": 1.2, "denoise": 0.25, "steps": "", "cfg": ""}],
}
_gen = {"cid": secrets.token_hex(8), "ours": [], "done": set(), "value": 0, "max": 0,
        "preview": None, "preview_seq": 0, "results": [], "error": None, "seeds": {}, "plain": set(),
        "ws": None, "ws_thread": None,
        "exec": None,          # (prompt id, node) ComfyUI is running now, from its "executing" messages
        "ws_saves": {},        # prompt id -> {"node", "prefix", "graph", "n"} for images sent over the websocket
        "finished": set(),     # jobs ComfyUI has finished and put in its history (see _forget_job)
        "settled": set(),      # jobs SMACLE is done with: images home, or failed / stopped
        "cmp": {}}             # 0.87.0: prompt id -> {"run", "seed", "letter"} for a comparison's jobs
_gen_lock = threading.Lock()


def comfy_request(path, payload=None, timeout=15, raw=False):
    """Ask ComfyUI (through the tunnel) and return its JSON answer (or bytes with raw=True)."""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (TUNNEL_PORT, path), data=data,
                                 method="POST" if data is not None else "GET")
    req.add_header("Content-Type", "application/json")
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with direct.open(req, timeout=timeout) as resp:
            body = resp.read()
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")
        try:
            info = json.loads(detail)
            detail = (info.get("error") or {}).get("message") or detail
            for node in (info.get("node_errors") or {}).values():
                for e in node.get("errors", []):
                    detail += " (%s: %s)" % (e.get("message"), e.get("details"))
        except (ValueError, AttributeError):
            pass
        raise UiError("ComfyUI refused: %s" % detail[:400])
    except (urllib.error.URLError, OSError):
        raise UiError("ComfyUI does not answer. Open the tunnel on the main SMACLE screen first.")
    return body if raw else (json.loads(body) if body.strip() else {})


def _choices(info, node, field):
    try:
        spec = info[node]["input"]["required"][field]
        if isinstance(spec[0], list):
            return spec[0]
        return spec[1].get("options", [])      # newer ComfyUI: ["COMBO", {"options": [...]}]
    except (KeyError, IndexError, TypeError, AttributeError):
        return []


def ui_gen_options():
    info = {}
    for node in ("CheckpointLoaderSimple", "LoraLoader", "KSampler", "CLIPLoader", "VAELoader", "UpscaleModelLoader",
                 "CLIPLoaderGGUF"):
        try:
            info.update(comfy_request("/object_info/" + node))
        except UiError:
            if node in ("CheckpointLoaderSimple", "KSampler"):
                raise
    try:
        embeddings = comfy_request("/embeddings")
    except UiError:
        embeddings = []
    settings = dict(GEN_DEFAULTS)
    settings.update(load_settings().get("generate", {}))
    return {"checkpoints": _choices(info, "CheckpointLoaderSimple", "ckpt_name"),
            "loras": _choices(info, "LoraLoader", "lora_name"),
            "samplers": _choices(info, "KSampler", "sampler_name"),
            "schedulers": _choices(info, "KSampler", "scheduler"),
            # 0.85.0: with ComfyUI-GGUF on the instance, its .gguf text encoders too (its list also holds the others)
            "text_encoders": _choices(info, "CLIPLoader", "clip_name")
                             + [t for t in _choices(info, "CLIPLoaderGGUF", "clip_name") if t.lower().endswith(".gguf")],
            "te_types": _choices(info, "CLIPLoader", "type"),
            # pixel_space is a special ComfyUI entry for models that work without a VAE; not useful here
            "vaes": [v for v in _choices(info, "VAELoader", "vae_name") if v != "pixel_space"],
            "upscalers": _choices(info, "UpscaleModelLoader", "model_name"),
            "embeddings": embeddings, "settings": settings, "known": known_checkpoints(), "lora_info": known_loras(),
            "compare_tests": [[name, text, COMPARE_TEST_KIND.get(name, "encoders"), COMPARE_TEST_FRAME.get(name, "")]
                              for name, text in COMPARE_TESTS],
            "turbo_words": list(TURBO_WORDS),
            "compare_head": COMPARE_TEST_HEAD, "compare_prefixes": COMPARE_TEST_PREFIX, "compare_tips": COMPARE_TIPS,
            "compare_tip_neutral": COMPARE_TIP_NEUTRAL,
            "ws_save_available": _has_node("SaveImageWebsocket"), "folder": str(outputs_folder()),
            "default_folder": str(default_pictures_folder())}


def _has_node(name):
    """Does ComfyUI on the instance have this node? (/object_info/<node> is empty when it does not.)"""
    try:
        return bool(comfy_request("/object_info/" + name).get(name))
    except (UiError, AttributeError):
        return False


def known_checkpoints():
    """What SMACLE knows about checkpoint files: from your model list and from earlier look-ups."""
    known = dict(load_settings().get("model_info", {}))
    for m in _models():
        if m.get("category") == "StableDiffusion" and m.get("base"):
            known[m["filename"]] = {"base": m["base"], "name": m["name"], "page": model_page(m)}
    return known


def ui_identify_model(body):
    """Unknown checkpoint: fingerprint it on the instance (SHA256) and ask Civitai what it is."""
    name = body.get("model") or ""
    iid = _tunnel["instance"] or _model_target()
    if not name or not iid:
        raise UiError("Open the tunnel to an instance first.")
    folders = "%s/checkpoints %s/diffusion_models" % (MODELS_ROOT, MODELS_ROOT)
    code, out = guarded(run_remote, iid,
        "for d in %s; do [ -f \"$d\"/%s ] && sha256sum \"$d\"/%s | cut -c1-64 && break; done"
        % (folders, shlex.quote(name), shlex.quote(name)))
    digest = _last_line(out, lambda l: re.fullmatch(r"[0-9a-f]{64}", l) is not None)
    if len(digest) != 64:
        raise UiError("Could not find or read that file on the instance.")
    info, code = _civitai_by_hash(digest)
    if info is None:                          # a passing problem: not remembered, asked again next time
        raise UiError("Civitai answered with HTTP %d. Try again in a moment." % code)
    with changing_settings() as settings:
        settings.setdefault("model_info", {})[name] = info
    print("Models: identified %s as %s (%s)." % (name, info["name"], info["base"] or "unknown base model"))
    return info


def _by_hash(digest):
    """(HTTP code, body) of Civitai's look-up by fingerprint (0.71.0). Asked without your token first: the look-up is
    public ("Auth: Public", developer.civitai.com/site/reference/model-versions), and without it Civitai cannot tie
    your models to your account. Only when Civitai does not know the file that way, and a token is set, it is asked
    once more with the token (a file it shows only to signed-in users). Checked on 24 Nov 2026: a model with the
    highest mature level (nsfwLevel 31) was found on civitai.red without a token; civitai.com could not be tried."""
    url = "https://%s/api/v1/model-versions/by-hash/%s" % (civitai_site(), digest)
    code, _h, raw = _web(url)
    token = _token("civitai")
    if code == 404 and token:
        code, _h, raw = _web(url, token=token)
    return code, raw


def _civitai_by_hash(digest):
    """(info, HTTP code) for a model file's SHA256: info is base model, name and page; "not found on Civitai" for a
    404 (worth remembering); None for any other answer (a passing problem, worth asking again later)."""
    code, raw = _by_hash(digest)
    if code == 404:
        return {"base": None, "name": "not found on Civitai", "page": None}, code
    if code != 200:
        return None, code
    data = json.loads(raw)
    return {"base": data.get("baseModel"), "name": "%s - %s" % ((data.get("model") or {}).get("name") or "?", data.get("name") or ""),
            "page": "https://%s/models/%s?modelVersionId=%s" % (civitai_site(), data.get("modelId"), data.get("id"))}, code


# Identifying checkpoints by themselves (0.69.0; the author, 22 Nov 2026): after the tunnel opens, every checkpoint and
# diffusion model on the instance that SMACLE does not know yet is fingerprinted there (SHA256) and looked up at
# Civitai, one at a time, in the background. The answer is remembered per file name and size, "not on Civitai" too, so
# each file is asked once; a passing problem is not remembered. Civitai learns which models you have, nothing else.
# Why: Stability Matrix's Inference chooses its workflow from what it knows about a model (seen on 22 Nov: an Anima
# checkpoint SMACLE did not know got the plain workflow and failed), and SMACLE Generate's settings and maker's notes
# need the base model too.
AUTO_IDENTIFY_DELAY = 30           # seconds after the tunnel opens: the start itself goes first
AUTO_IDENTIFY_LEAST = 100 * 1024 * 1024    # smaller files are not checkpoints
AUTO_IDENTIFY_FOLDERS = ("checkpoints", "diffusion_models")
_auto_identify = {"running": set()}


def auto_identify_wanted():
    """On unless switched off in the main screen (0.71.0: the author chose "on, with a notice and a switch")."""
    return load_settings().get("auto_identify", True)


def ui_save_auto_identify(body):
    enabled = bool(body.get("enabled"))
    set_settings(auto_identify=enabled)
    return ("SMACLE looks up checkpoints it does not know at Civitai by their fingerprint, after the tunnel opens." if enabled
            else "SMACLE no longer looks up checkpoints by itself. \"Identify via Civitai\" in SMACLE Generate still works.")
_auto_identify_lock = threading.Lock()


def auto_identify_list_script():
    """Shell: "<folder>\t<size>\t<name>" per model file in the checkpoint folders. A link counts only when it points
    outside the models folder (Vast.ai's template links SD 1.5 to /opt/model_store, seen on 22 Nov 2026); a link to
    a file inside it (for example a link into diffusion_models) points at a file that is listed already."""
    q = shlex.quote
    names = ("\\( -name '*.safetensors' -o -name '*.ckpt' -o -name '*.sft' -o -name '*.gguf' -o -name '*.pt' "
             "-o -name '*.pth' -o -name '*.bin' \\)")
    root = q(MODELS_ROOT.rstrip("/"))
    return ("R=$(readlink -f %s); for d in %s; do cd %s/\"$d\" 2>/dev/null || continue; "
            "find . -type f -size +%dc %s -printf \"$d\\t%%s\\t%%P\\n\"; "
            "find . -type l %s -print0 | while IFS= read -r -d '' l; do t=$(readlink -f \"$l\"); "
            "case \"$t\" in \"$R\"/*) continue;; esac; [ -f \"$t\" ] || continue; s=$(stat -Lc %%s \"$l\"); "
            "[ \"$s\" -ge %d ] && printf '%%s\\t%%s\\t%%s\\n' \"$d\" \"$s\" \"${l#./}\"; done; done; true"
            % (root, " ".join(AUTO_IDENTIFY_FOLDERS), root, AUTO_IDENTIFY_LEAST - 1, names, names, AUTO_IDENTIFY_LEAST))


def auto_identify_hash_script(folder, name):
    """Shell: the SHA256 of one file, read at the lowest priority so a generation never waits for it."""
    path = "%s/%s/%s" % (MODELS_ROOT, folder, name)
    return ('I=; command -v ionice >/dev/null 2>&1 && I="ionice -c3"; nice -n 19 $I sha256sum -- %s 2>/dev/null '
            '| cut -c1-64' % shlex.quote(path))


def _auto_identify_unknown(listing):
    """(folder, name, size) of the files in the listing that SMACLE does not know (or that changed size)."""
    known = known_checkpoints()
    found = []
    for line in listing.splitlines():
        parts = line.split("\t", 2)
        if len(parts) != 3 or parts[0] not in AUTO_IDENTIFY_FOLDERS or not parts[1].isdigit():
            continue
        folder, size, name = parts[0], int(parts[1]), _safe_filename(parts[2])
        info = known.get(name)
        if (info is None or (info.get("size") not in (None, size))) and name not in {n for _f, n, _s in found}:
            found.append((folder, name, size))
    return found


def auto_identify(instance_id, delay=AUTO_IDENTIFY_DELAY):
    """In the background after the tunnel opened: look up every unknown checkpoint once (see above)."""
    if not auto_identify_wanted():
        return
    with _auto_identify_lock:
        if instance_id in _auto_identify["running"]:
            return
        _auto_identify["running"].add(instance_id)
    try:
        time.sleep(delay)
        try:
            code, out = run_remote(instance_id, auto_identify_list_script(), timeout=60)
        except (Exception, SystemExit):
            return                                    # no answer now: the next tunnel tries again
        todo = _auto_identify_unknown(out)
        if not todo:
            return
        print("Models: %d checkpoint(s) on instance %s not known to SMACLE yet; looking them up at Civitai by their "
              "fingerprint, one at a time, in the background (switch this off in SMACLE's main screen, under Models)."
              % (len(todo), instance_id), flush=True)
        for folder, name, size in todo:
            try:
                began = time.time()
                code, out = run_remote(instance_id, auto_identify_hash_script(folder, name), timeout=900)
                took = time.time() - began
                digest = _last_line(out, lambda l: re.fullmatch(r"[0-9a-f]{64}", l) is not None)
                if len(digest) != 64:
                    continue
                _remember_fingerprint(instance_id, "%s/%s/%s" % (MODELS_ROOT, folder, name), digest, size)
                info, http = _civitai_by_hash(digest)
            except (Exception, SystemExit):
                continue
            if info is None:
                print("Models: Civitai did not answer properly for %s (HTTP %d); asked again next time." % (name, http),
                      flush=True)
                continue
            with changing_settings() as settings:
                settings.setdefault("model_info", {})[name] = dict(info, size=size)
            fingerprint = "fingerprint of %.1f GB took %d s" % (size / 1e9, took)
            if info["base"]:
                print("Models: identified %s as %s (%s; %s)." % (name, info["name"], info["base"], fingerprint), flush=True)
            else:
                print("Models: %s is not on Civitai (remembered; not asked again; %s)." % (name, fingerprint), flush=True)
    finally:
        with _auto_identify_lock:
            _auto_identify["running"].discard(instance_id)


SETTING_WORDS = re.compile(r"\b(cfg|steps?|weights?|strength|trigger\w*|sampler|scheduler|clip ?skip|resolution|size|hi-?res|hires ?fix|denois\w*|"
                           r"upscal\w*|euler|dpm\+*|karras|res_multistep|er_sde|beta ?57|uni_?pc|lcm|"
                           r"\d{3,4} ?[x\u00d7] ?\d{3,4})\b", re.I)
_notes_cache = {}

# One model page, several base models (0.84.0, the author, 3 December 2026). A page with versions for, say,
# Illustrious and Anima often has a block of settings for each ("# Illustrious" ... "### ANIMA" ..., or "(Pony)" ...
# "(Illustrious)" ...). The maker's notes then show the general lines and the block for the chosen version's base
# model, and say which part they leave out. Community short forms count as well (SOURCE_REFERENCES 63), but only for
# base models that the model's own versions have on Civitai: "ANM" is Anima on a page with an Anima version, and
# nothing at all on "Dot ANM" (Dot Anime), whose versions are all Illustrious. A suggestion, not a rule: the whole
# description stays on the model page, and a page without such blocks is shown as before.
BASE_WORDS = {
    "illustrious": ("illustrious", "ilxl", "ill", "il"),
    "noobai": ("noobai", "noob", "noobv", "nai"),
    "pony": ("pony", "pdxl"),
    "anima": ("anima", "anm"),
    "sdxl": ("sdxl",),
    "sd15": ("sd 1.5", "sd1.5", "sd15"),
    "zimage": ("z-image turbo", "z image turbo", "zimage turbo", "zit"),
    "flux": ("flux",),
    "qwen": ("qwen-image", "qwen image"),
}
_MARKER_FILL = {"version", "versions", "ver", "settings", "setting", "recommended", "recommend", "recommendation",
                "recommendations", "for", "model", "models", "checkpoint", "the", "use", "with", "xl", "base", "params",
                "parameters", "config", "generation", "edition", "only", "and", "or", "&", "/", "+"}


def base_family(base):
    """Civitai's base model ("Illustrious", "SDXL 1.0", "ZImageTurbo", ...) as one of BASE_WORDS' keys, or None."""
    b = re.sub(r"[\s_-]+", "", (base or "").lower())
    for key, start in (("illustrious", "illustrious"), ("noobai", "noobai"), ("pony", "pony"), ("anima", "anima"),
                       ("sd15", "sd1."), ("zimage", "zimage"), ("flux", "flux"), ("qwen", "qwen")):
        if b.startswith(start):
            return key
    return "sdxl" if b.startswith("sdxl") else None


def _named_bases(line, present):
    """Which of the present base families this line names, as whole words."""
    low = line.lower()
    return {f for f in present for w in BASE_WORDS[f]
            if re.search(r"(?<![a-z0-9.])%s(?![a-z0-9])" % re.escape(w), low)}


def _is_marker(line, named):
    """A short line that only names base models (a heading such as "# Illustrious", "(Pony):", "ANIMA settings")."""
    if not named or len(line) > 48:
        return False
    rest = line.lower()
    for f in named:
        for w in sorted(BASE_WORDS[f], key=len, reverse=True):
            rest = re.sub(r"(?<![a-z0-9.])%s(?![a-z0-9])" % re.escape(w), " ", rest)
    words = re.sub(r"[#*()\[\]:|,.!=~\-\u2013\u2014\u2022>]+", " ", rest).split()
    return all(w in _MARKER_FILL or re.fullmatch(r"v?\d+(\.\d+)*[a-z]?|\d+(\.\d+)?b", w) for w in words)


def _for_base(text, present, mine):
    """The text without the blocks meant for the page's other base models; and which families were left out."""
    if mine not in present or len(present) < 2:
        return text, set()
    kept, gone, section = [], set(), None
    for line in (text or "").splitlines():
        named = _named_bases(line, present)
        if _is_marker(line.strip(), named):
            section = next(iter(named)) if len(named) == 1 else None
            continue
        inline = re.match(r"\W*([^:\-\u2013]{1,24}?)\s*(:|\s[-\u2013]\s)", line)
        owner = _named_bases(inline.group(1), present) if inline else set()
        owner = next(iter(owner)) if len(owner) == 1 and _is_marker(inline.group(1), owner) else section
        if owner and owner != mine:
            if line.strip():
                gone.add(owner)
            continue
        kept.append(line)
    return "\n".join(kept), gone


def _settings_lines(text):
    """The lines of a maker's text that are about settings. A line that stops before its value ("The recommended
    number of sampling steps is", "Steps", "CFG:") takes the next lines with it until a number comes (a list or a
    table cell usually holds the value), at most three lines and 240 characters."""
    rows = [r.strip() for r in (text or "").splitlines() if r.strip()]
    found, taken = [], set()
    for i, row in enumerate(rows):
        if i in taken or not SETTING_WORDS.search(row):
            continue
        line = row
        for nxt in rows[i + 1:i + 4]:
            unfinished = re.search(r"(:|\b(is|are|of|to|at|around|about|between|from|use|set|cfg|steps?|sampler|"
                                   r"scheduler|clip ?skip|resolution|size|weights?|strength|denois\w*))\s*$", line, re.I)
            if re.search(r"\d", line) or not unfinished:
                break
            line += " " + nxt.lstrip("- ").strip()
            taken.add(rows.index(nxt, i + 1))
        found.append(line[:240])
    return found


def _html_text(html):
    """Plain text from Civitai's HTML descriptions, one line per paragraph / list item / line break."""
    from html.parser import HTMLParser

    class Text(HTMLParser):
        def __init__(self):
            super().__init__()
            self.parts = []

        def handle_starttag(self, tag, attrs):
            if tag in ("p", "br", "li", "div", "tr", "h1", "h2", "h3", "h4", "pre", "blockquote"):
                self.parts.append("\n")
            if tag == "li":
                self.parts.append("- ")

        def handle_endtag(self, tag):
            if tag in ("p", "li", "div", "tr", "h1", "h2", "h3", "h4", "pre", "blockquote"):
                self.parts.append("\n")

        def handle_data(self, data):
            self.parts.append(data)

    parser = Text()
    parser.feed(html or "")
    lines = [re.sub(r"[ \t\u00a0]+", " ", line).strip() for line in "".join(parser.parts).splitlines()]
    text, blank = [], False
    for line in lines:
        if line or not blank:
            text.append(line)
        blank = not line
    return "\n".join(text).strip()


_CIVITAI_SAMPLERS = {"euler a": "euler_ancestral", "euler": "euler", "heun": "heun", "lms": "lms", "ddim": "ddim",
                     "dpm2": "dpm_2", "dpm2 a": "dpm_2_ancestral", "dpm++ 2s a": "dpmpp_2s_ancestral",
                     "dpm++ 2m": "dpmpp_2m", "dpm++ sde": "dpmpp_sde", "dpm++ 2m sde": "dpmpp_2m_sde",
                     "dpm++ 3m sde": "dpmpp_3m_sde", "unipc": "uni_pc", "uni_pc": "uni_pc", "lcm": "lcm",
                     "dpm fast": "dpm_fast", "dpm adaptive": "dpm_adaptive"}
_CIVITAI_SCHEDULERS = ("karras", "exponential", "sgm_uniform", "simple", "normal", "beta", "ddim_uniform")


def comfy_sampler(name, scheduler=None):
    """Civitai's sampler names (A1111 style, e.g. "DPM++ 2M Karras") as ComfyUI's sampler and scheduler.
    Unknown names come back as None, so nothing wrong is filled in."""
    low = re.sub(r"\s+", " ", str(name or "").strip().lower())
    sched = str(scheduler or "").strip().lower().replace(" ", "_") or None
    for word in _CIVITAI_SCHEDULERS:
        if low.endswith(" " + word.replace("_", " ")):
            low, sched = low[:-len(word) - 1].strip(), sched or word
    sampler = _CIVITAI_SAMPLERS.get(low) or (low if re.fullmatch(r"[a-z0-9_]+", low) else None)
    return sampler, (sched if sched in _CIVITAI_SCHEDULERS else None)


def _example_use(metas):
    """The most common example-image values as Generate's own fields (for "Use these settings")."""
    def common(key):
        counts = {}
        for meta in metas:
            if meta.get(key) not in (None, ""):
                counts[str(meta[key])] = counts.get(str(meta[key]), 0) + 1
        return max(counts.items(), key=lambda kv: kv[1])[0] if counts else None
    use = {}
    sampler, sched = comfy_sampler(common("sampler"), common("scheduler"))
    if sampler:
        use["sampler"] = sampler
    if sched:
        use["scheduler"] = sched
    for key, field, kind in (("steps", "steps", int), ("cfgScale", "cfg", float), ("Clip skip", "clip_skip", int)):
        try:
            if common(key) is not None:
                use[field] = kind(float(common(key)))
        except ValueError:
            pass
    size = re.fullmatch(r"(\d{3,4}) ?[x\u00d7] ?(\d{3,4})", common("Size") or "")
    if size:
        use["width"], use["height"] = int(size.group(1)), int(size.group(2))
    return use


def _example_settings(images):
    """What the maker's example images were made with: the most common values per setting."""
    fields = [("sampler", "Sampler"), ("scheduler", "Scheduler"), ("steps", "Steps"), ("cfgScale", "CFG"),
              ("Size", "Size"), ("Clip skip", "Clip skip"), ("Denoising strength", "Denoise")]
    metas = [i.get("meta") for i in images or [] if isinstance(i.get("meta"), dict)]
    found = []
    for key, label in fields:
        counts = {}
        for meta in metas:
            value = meta.get(key)
            if value not in (None, ""):
                counts[str(value)] = counts.get(str(value), 0) + 1
        if counts:
            ranked = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
            found.append([label, ", ".join("%s (%d\u00d7)" % kv if len(counts) > 1 else kv[0] for kv in ranked)])
    return {"count": len(metas), "settings": found, "use": _example_use(metas)}


def ui_maker_notes(body):
    """The maker's own notes for the chosen checkpoint, from its Civitai page: the lines about settings,
    what the example images used, and the full description. Shown only; nothing is filled in."""
    name = body.get("model") or ""
    page = (known_checkpoints().get(name) or {}).get("page") or ""
    if body.get("page"):   # a LoRA's page, as SMACLE found it; only its numbers are used, the host is always ours
        ids = re.search(r"/models/(\d+)\?modelVersionId=(\d+)", str(body["page"]))
        page = "https://%s/models/%s?modelVersionId=%s" % ((civitai_site(),) + ids.groups()) if ids else ""
    found = re.search(r"/models/(\d+)\?modelVersionId=(\d+)", page)
    if not found and body.get("page"):
        raise UiError("This LoRA's page is not a Civitai model page, so there are no maker's notes to read.")
    if not found:
        raise UiError("SMACLE does not know this model's Civitai page yet: identify it first (under Model).")
    model_id, version_id = int(found.group(1)), int(found.group(2))
    if version_id in _notes_cache:
        return _notes_cache[version_id]
    host = urllib.parse.urlparse(page).hostname or civitai_site()
    if not _is_site(host, CIVITAI_SITES):
        # a direct link from another site whose address only looks like a Civitai page: the token stays home
        raise UiError("This model's page is not on Civitai, so there are no maker's notes to read.")
    code, _h, raw = _web("https://%s/api/v1/models/%d" % (host, model_id), token=_token("civitai"))
    if code != 200:
        raise UiError("Civitai answered with HTTP %d. Try again in a moment." % code)
    model = json.loads(raw)
    version = next((v for v in model.get("modelVersions") or [] if v.get("id") == version_id), None) or {}
    texts = [("This version", _html_text(version.get("description"))), ("The model", _html_text(model.get("description")))]
    # 0.84.0: on a page with versions for several base models, only the block for this version's base model
    named = {}
    for v in model.get("modelVersions") or []:
        named.setdefault(base_family(v.get("baseModel")), v.get("baseModel"))
    named.pop(None, None)
    lines, left_out = [], set()
    for _label, text in texts:
        text, gone = _for_base(text, set(named), base_family(version.get("baseModel")))
        left_out |= gone
        for line in _settings_lines(text):
            if line not in lines:
                lines.append(line)
    only = ("Only the settings for %s; the page also has a part for %s." % (
        version.get("baseModel"), " and ".join(sorted(named[f] for f in left_out)))) if left_out else ""
    notes = {"name": "%s - %s" % (model.get("name") or "?", version.get("name") or ""), "page": page,
             "lines": lines[:20], "only": only, "examples": _example_settings(version.get("images")),
             "texts": [[label, text[:6000]] for label, text in texts if text]}
    _notes_cache[version_id] = notes
    return notes


def known_loras():
    """Trigger words and slider flags for LoRAs in your model list, by file name."""
    info = {}
    for m in _models():
        if m.get("category") in ("Lora", "LyCORIS"):
            text = ("%s %s" % (m.get("name", ""), m.get("filename", ""))).lower()
            info[m["filename"]] = {"triggers": m.get("triggers") or [], "slider": "slider" in text, "name": m.get("name"),
                                   "page": model_page(m)}
    # LoRAs that came another way, looked up on Civitai by fingerprint (ui_identify_lora)
    for name, found in load_settings().get("lora_lookup", {}).items():
        text = ("%s %s" % (found.get("name") or "", name)).lower()
        info.setdefault(name.replace("\\", "/").split("/")[-1],
                        {"triggers": found.get("triggers") or [], "slider": "slider" in text,
                         "name": found.get("name"), "page": found.get("page")})
    return info


def ui_identify_lora(body):
    """A LoRA that is not in your model list: fingerprint it on the instance (SHA256) and ask
    Civitai what it is, for its page and trigger words. Remembered, so each file is asked once."""
    name = body.get("lora") or ""
    iid = _tunnel["instance"] or _model_target()
    if not name or not iid:
        raise UiError("Open the tunnel to an instance first.")
    known = load_settings().get("lora_lookup", {})
    if name in known:
        return known[name]
    folders = "%s/loras" % MODELS_ROOT
    code, out = guarded(run_remote, iid,
        "for d in %s; do [ -f \"$d\"/%s ] && sha256sum \"$d\"/%s | cut -c1-64 && break; done"
        % (folders, shlex.quote(name), shlex.quote(name)))
    digest = _last_line(out, lambda l: re.fullmatch(r"[0-9a-f]{64}", l) is not None)
    if len(digest) != 64:
        raise UiError("Could not find or read that LoRA on the instance.")
    code, raw = _by_hash(digest)
    if code == 200:
        data = json.loads(raw)
        info = {"name": "%s - %s" % ((data.get("model") or {}).get("name") or "?", data.get("name") or ""),
                "page": "https://%s/models/%s?modelVersionId=%s" % (civitai_site(), data.get("modelId"), data.get("id")),
                "base": data.get("baseModel"),
                "triggers": [w.strip() for w in (data.get("trainedWords") or []) if w and w.strip()]}
    elif code == 404:
        info = {"name": "not found on Civitai", "page": None, "base": None, "triggers": []}
    else:                                     # a passing problem: not remembered, asked again next time
        raise UiError("Civitai answered with HTTP %d. Try again in a moment." % code)
    with changing_settings() as settings:
        settings.setdefault("lora_lookup", {})[name] = info
    print("Models: looked up LoRA %s: %s." % (name, info["name"]))
    return info


def build_graph(o, seed, prefix):
    """The ComfyUI workflow (API format) for one text-to-image generation."""
    g = {"1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": o["model"]}}}
    model, clip, vae = ["1", 0], ["1", 1], ["1", 2]
    if o.get("text_encoder"):          # models without a built-in text encoder (Anima, Flux, Z-Image, ...)
        loader = "CLIPLoaderGGUF" if o["text_encoder"].lower().endswith(".gguf") else "CLIPLoader"    # 0.85.0
        g["11"] = {"class_type": loader, "inputs": {"clip_name": o["text_encoder"], "type": o.get("te_type") or "stable_diffusion"}}
        clip = ["11", 0]
    if o.get("vae"):                   # a separate VAE instead of the checkpoint's own
        g["12"] = {"class_type": "VAELoader", "inputs": {"vae_name": o["vae"]}}
        vae = ["12", 0]
    for n, lora in enumerate(o.get("loras") or [], start=20):
        w = float(lora.get("weight", 1.0))
        g[str(n)] = {"class_type": "LoraLoader", "inputs": {"model": model, "clip": clip,
                     "lora_name": lora["name"], "strength_model": w, "strength_clip": w}}
        model, clip = [str(n), 0], [str(n), 1]
    if int(o.get("clip_skip", 1)) > 1 and not o.get("text_encoder"):   # CLIP skip is for CLIP-based models only
        g["2"] = {"class_type": "CLIPSetLastLayer",
                  "inputs": {"clip": clip, "stop_at_clip_layer": -int(o["clip_skip"])}}
        clip = ["2", 0]
    g["3"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": clip, "text": o.get("positive", "")}}
    g["4"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": clip, "text": o.get("negative", "")}}
    width, height = gen_size(o)
    g["5"] = {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height,
                                                          "batch_size": int(o.get("batch_size", 1))}}
    g["6"] = {"class_type": "KSampler", "inputs": {
        "model": model, "seed": seed, "steps": int(o["steps"]), "cfg": float(o["cfg"]),
        "sampler_name": o["sampler"], "scheduler": o["scheduler"], "positive": ["3", 0],
        "negative": ["4", 0], "latent_image": ["5", 0], "denoise": 1.0}}
    latent = ["6", 0]
    for i, hp in enumerate(hires_passes(o)):
        # 0.82.0: hires fix, as Stability Matrix's Inference builds it: decode, enlarge (with a model or plainly),
        # scale to the new size, encode, sample again with the same seed and a denoise below 1
        n = 100 + 10 * i
        ids = [str(n + k) for k in range(1, 7)]
        g[ids[0]] = {"class_type": "VAEDecode", "inputs": {"samples": latent, "vae": vae}}
        pixels = [ids[0], 0]
        if hp["upscaler"]:
            g[ids[1]] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": hp["upscaler"]}}
            g[ids[2]] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": [ids[1], 0], "image": pixels}}
            pixels = [ids[2], 0]
        g[ids[3]] = {"class_type": "ImageScale", "inputs": {"image": pixels, "upscale_method": "bilinear",
                                                           "width": hp["width"], "height": hp["height"],
                                                           "crop": "disabled"}}
        g[ids[4]] = {"class_type": "VAEEncode", "inputs": {"pixels": [ids[3], 0], "vae": vae}}
        g[ids[5]] = {"class_type": "KSampler", "inputs": {
            "model": model, "seed": seed, "steps": hp["steps"], "cfg": hp["cfg"], "sampler_name": o["sampler"],
            "scheduler": o["scheduler"], "positive": ["3", 0], "negative": ["4", 0], "latent_image": [ids[4], 0],
            "denoise": hp["denoise"]}}
        latent = [ids[5], 0]
    g["7"] = {"class_type": "VAEDecode", "inputs": {"samples": latent, "vae": vae}}
    image = ["7", 0]
    if o.get("upscaler"):
        # enlarge the finished image with an upscale model (ComfyUI's own nodes); same image, sharper and bigger
        g["9"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": o["upscaler"]}}
        g["10"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["9", 0], "image": image}}
        image = ["10", 0]
    if o.get("ws_save"):
        # the image comes back over the websocket, like the previews: nothing is written on the instance
        g["8"] = {"class_type": "SaveImageWebsocket", "inputs": {"images": image}}
    else:
        g["8"] = {"class_type": "SaveImage", "inputs": {"images": image, "filename_prefix": prefix}}
    return g


# 0.80.0 (the author, 1 December 2026: more pixel room to generate in): the size times a scale, the ratio kept. A
# scaled side is rounded to a multiple of 16, a half upwards, exactly as the screen shows it (scaleText in GEN_PAGE).
GEN_SCALE_MIN, GEN_SCALE_MAX = 1.0, 2.0


def gen_size(o):
    """The size the image is generated at: width and height times the scale; at scale 1 exactly as typed."""
    width, height = int(o["width"]), int(o["height"])
    try:
        scale = float(o.get("scale") or 1)
    except (TypeError, ValueError):
        scale = 1.0
    if scale <= 1.0:
        return width, height
    side = lambda n: max(64, int(n * scale / 16 + 0.5) * 16)
    return side(width), side(height)


# 0.82.0 (the author, 2 December 2026): hires fix in SMACLE Generate, one or two passes, as Stability Matrix's
# Inference does it (HiresFixModule.cs 55-167, ComfyNodeBuilder.cs 1480-1554 at 3e85ca6): decode, enlarge with an
# upscale model (or plainly), scale to the size times "upscale by", encode, and sample again with the same seed and a
# denoise below 1. Sampler and scheduler are those of the first pass; steps and CFG too, unless a pass has its own (with
# a denoise ComfyUI runs exactly that many steps at the bigger size: comfy/samplers.py 1432-1442 at 74eb0c4). Each size
# is rounded to a multiple of 16 like the scale (ComfyUI's VAE would otherwise cut the edge off: comfy/sd.py 1245-1254;
# Stability Matrix rounds down, SizeExtensions.cs 7-10). No tiled VAE: ComfyUI decodes in tiles by itself when memory
# runs out (comfy/sd.py 1403-1410).
GEN_HIRES_FACTOR = (1.0, 2.0)
GEN_HIRES_DENOISE = (0.05, 1.0)


def hires_passes(o):
    """The hires passes asked for, their numbers filled in: [{"upscaler", "factor", "denoise", "steps", "cfg", "width",
    "height"}], [] when hires fix is off. A pass without its own steps or CFG takes the first pass's. UiError for a
    number out of range or a size over 4096."""
    try:
        count = int(o.get("hires_passes") or 0)
    except (TypeError, ValueError):
        count = -1
    if count not in (0, 1, 2):
        raise UiError("Hires fix: choose off, 1 pass or 2 passes.")
    given = o.get("hires") if isinstance(o.get("hires"), list) else []
    width, height = gen_size(o)
    passes = []
    for i in range(count):
        hp = given[i] if i < len(given) and isinstance(given[i], dict) else GEN_DEFAULTS["hires"][i]
        own = lambda key: str(hp.get(key, "")).strip()
        try:
            factor, denoise = float(hp.get("factor", 1.25)), float(hp.get("denoise", 0.3))
            steps = int(own("steps")) if own("steps") else int(o["steps"])
            cfg = float(own("cfg")) if own("cfg") else float(o["cfg"])
        except (KeyError, TypeError, ValueError):
            raise UiError("Hires fix, pass %d: upscale by, denoise, steps and CFG must be numbers." % (i + 1))
        if not (GEN_HIRES_FACTOR[0] <= factor <= GEN_HIRES_FACTOR[1]):
            raise UiError("Hires fix, pass %d: upscale by must be between %g and %g." % ((i + 1,) + GEN_HIRES_FACTOR))
        if not (GEN_HIRES_DENOISE[0] <= denoise <= GEN_HIRES_DENOISE[1]):
            raise UiError("Hires fix, pass %d: denoise must be between %g and %g." % ((i + 1,) + GEN_HIRES_DENOISE))
        if not (1 <= steps <= 150) or not (0 < cfg <= 30):
            raise UiError("Hires fix, pass %d: steps must be 1-150 and CFG 0.1-30." % (i + 1))
        width, height = (max(64, int(width * factor / 16 + 0.5) * 16), max(64, int(height * factor / 16 + 0.5) * 16))
        if width > 4096 or height > 4096:
            raise UiError("With hires fix pass %d the image would be %d x %d; the most is 4096 per side."
                          % (i + 1, width, height))
        passes.append({"upscaler": str(hp.get("upscaler") or ""), "factor": factor, "denoise": denoise,
                       "steps": steps, "cfg": cfg, "width": width, "height": height})
    return passes


def _check_gen_settings(o):
    if not o.get("model"):
        raise UiError("Choose a model first.")
    try:
        width, height = int(o["width"]), int(o["height"])
        steps, cfg = int(o["steps"]), float(o["cfg"])
        size, count = int(o.get("batch_size", 1)), int(o.get("batch_count", 1))
    except (KeyError, TypeError, ValueError):
        raise UiError("Width, height, steps, CFG and batch must be numbers.")
    if not (64 <= width <= 4096 and 64 <= height <= 4096) or width % 8 or height % 8:
        raise UiError("Width and height must be between 64 and 4096 and divisible by 8.")
    try:
        scale = float(o.get("scale") or 1)
    except (TypeError, ValueError):
        raise UiError("The scale must be a number.")
    if not (GEN_SCALE_MIN <= scale <= GEN_SCALE_MAX):
        raise UiError("The scale must be between %g and %g." % (GEN_SCALE_MIN, GEN_SCALE_MAX))
    big_w, big_h = gen_size(o)
    if big_w > 4096 or big_h > 4096:
        raise UiError("At this scale the image would be %d x %d; the most is 4096 per side." % (big_w, big_h))
    if not (1 <= steps <= 150) or not (0 < cfg <= 30):
        raise UiError("Steps must be 1-150 and CFG 0.1-30.")
    if not (1 <= size <= 8) or not (1 <= count <= 50):
        raise UiError("Batch size must be 1-8 and batch count 1-50.")
    hires_passes(o)                           # 0.82.0: its numbers and sizes


def _prompt_request(graph, client_id):
    """What is sent to ComfyUI's /prompt. The live preview is asked for per job: ComfyUI's own default is
    no previews (--preview-method none), and on Vast.ai's template ComfyUI is started by the image, without that
    option. ComfyUI reads extra_data.preview_method
    (execution.py, set_preview_method); versions without it ignore the field."""
    return {"prompt": graph, "client_id": client_id, "extra_data": {"preview_method": "auto"}}


def _gen_to_keep(gen):
    """What Generate keeps in the settings file. With "forget_prompt" ticked, the prompts are not kept: the default
    prompts are saved in their place, so the boxes start with those the next time the screen opens."""
    if gen.get("forget_prompt"):
        gen["positive"], gen["negative"] = GEN_DEFAULTS["positive"], GEN_DEFAULTS["negative"]
    return gen


def ui_gen_remember(o):
    """0.88.2 (the author: settings from a dropped image were gone after a restart): keep Generate's fields as they
    are now, without generating. Until then only Generate saved them. The prompts follow "forget_prompt" as always."""
    with changing_settings() as settings:
        gen = dict(GEN_DEFAULTS, **settings.get("generate", {}))
        for key, default in GEN_DEFAULTS.items():
            if key not in o:
                continue
            value = o[key]
            if isinstance(default, list):
                ok = isinstance(value, list) and len(value) <= 20 and all(isinstance(x, (dict, str)) for x in value)
            else:
                ok = isinstance(value, (str, int, float, bool)) and len(str(value)) <= 20000
            if ok:
                gen[key] = value
        settings["generate"] = _gen_to_keep(gen)
    return {"ok": True}


def ui_gen_saveway(b):
    """Remember where images go, the metadata tick and the forget tick the moment they are clicked, not only on
    Generate. Ticking "forget" removes a prompt saved earlier at once."""
    with changing_settings() as settings:
        gen = dict(GEN_DEFAULTS, **settings.get("generate", {}))
        gen["ws_save"] = bool(b.get("ws_save"))
        gen["keep_meta"] = bool(b.get("keep_meta", True))
        gen["forget_prompt"] = bool(b.get("forget_prompt"))
        settings["generate"] = _gen_to_keep(gen)
    return {"ok": True}


def _keep_prompts_out_of_log(o):
    for key, label in (("positive", "<prompt>"), ("negative", "<negative prompt>")):
        text = (o.get(key) or "").strip()
        if len(text) >= 3:
            _prompt_texts[text] = label


def _queue_job(o, seed, n, cmp=None):
    """Send one generation to ComfyUI; returns its prompt id. `cmp` marks it as part of a comparison."""
    prefix = "%s_%s_%d" % (GEN_PREFIX, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), n)
    graph = build_graph(o, seed, prefix)
    try:
        answer = comfy_request("/prompt", _prompt_request(graph, _gen["cid"]))
    except UiError as err:
        print("Generate: %s" % err)
        raise
    pid = answer.get("prompt_id")
    if not pid:
        raise UiError("ComfyUI did not accept the generation.")
    with _gen_lock:
        _gen["ours"].append(pid)
        _gen["seeds"][pid] = seed
        if cmp:
            _gen["cmp"][pid] = cmp
        # 0.91.0 (the author: "nowhere is it kept which instance was fastest"): what the speed line in the log names
        spec = _gen.setdefault("spec", {})
        spec[pid] = _speed_spec(o)
        while len(spec) > 200:
            del spec[next(iter(spec))]
        if not o.get("keep_meta", True):
            _gen["plain"].add(pid)                     # save this job's images without settings and prompt
        if o.get("ws_save"):
            _gen["ws_saves"][pid] = {"node": "8", "prefix": prefix, "graph": graph, "n": 0,
                                     "meta": o.get("keep_meta", True)}
            while len(_gen["ws_saves"]) > 200:          # old jobs: finished long ago
                del _gen["ws_saves"][next(iter(_gen["ws_saves"]))]
    return pid


def ui_gen_start(o):
    _check_gen_settings(o)
    _keep_prompts_out_of_log(o)
    set_settings(generate=_gen_to_keep({k: o.get(k, v) for k, v in GEN_DEFAULTS.items()}))
    _ensure_ws()
    fixed = int(o.get("seed", -1))
    with _gen_lock:
        _gen.update(error=None, value=0, max=0)
    ids = []
    for i in range(int(o.get("batch_count", 1))):
        seed = (fixed + i) if fixed >= 0 else secrets.randbelow(2 ** 48)
        ids.append(_queue_job(o, seed, i + 1))
    print("Generate: %d job(s) sent to ComfyUI (model %s; %s)." % (
        len(ids), o["model"], "images straight to this PC, nothing saved on the instance" if o.get("ws_save")
        else "saved on the instance, then copied to this PC"))
    return {"queued": len(ids)}


# Compare text encoders (0.87.0, the author, 3 December 2026: four Qwen3 0.6B encoders for Anima, "which is really
# least prudish?"). One image per encoder and seed, everything else from the screen, the same seeds for every encoder:
# with one seed a difference may be that seed's luck, over several it is the encoder's. Blind by default: the
# encoders are A, B, C... in a random order, and the screen only learns their names when asked ("Show which is
# which"); the grid can be saved as one image without names or settings, to judge or to hand on without bias. The
# images themselves are saved as always, with the settings inside when that is ticked (so not blind).
COMPARE_MAX_ENCODERS = 6
COMPARE_MAX_SEEDS = 4
# 0.88.0 (the author, 3 December 2026, after asking what the community expects of such a test): several prompts, each
# a row with the same seeds (A1111's X/Y/Z plot keeps seeds fixed unless "Keep -1 for seeds" is ticked, and its
# "Prompts from file or textbox" takes one prompt per line: scripts/xyz_grid.py 444-449 and scripts/prompts_from_file.py
# 131 at 82a973c); a winner picked per row before the names are shown, as people pick the image that fits a prompt
# best in Hugging Face's PartiPrompts comparisons (diffusers' "Evaluating Diffusion Models").
COMPARE_MAX_PROMPTS = 6
COMPARE_MAX_IMAGES = 64
# 0.89.0 (the author, 5 December 2026: "one prompt through all checkpoints, against the base Anima"): checkpoints can
# be compared the same way, with the text encoder, VAE, sampler and the rest held still. More columns there, since
# people keep many checkpoints of one kind. Community comparisons of Anima checkpoints keep er_sde + simple for every
# model for comparability and give turbo/distilled ones their own steps and CFG (SOURCE_REFERENCES 77-78).
COMPARE_MAX_CHECKPOINTS = 12
COMPARE_LETTERS = "ABCDEFGHIJKL"
# 0.90.0 (the author, 6 December 2026: "it would be nice if these worked together"): checkpoints and text encoders
# crossed, every checkpoint with every encoder. A letter per checkpoint and a digit per encoder ("C2"), so a pick says
# both; at most 4 of each, as 16 images in a row is about what a person can still judge fairly.
COMPARE_MAX_CROSS = 4
TURBO_WORDS = ("turbo", "lightning", "dmd", "dmd2", "distill", "distilled", "lcm", "schnell")   # a hint, never a block
# Test prompts that ship with SMACLE (rule 5 allows default helper prompts; they go in only when ticked, and the card
# shows each one in full). Each tests one thing a text encoder has to understand, after the categories of
# T2I-CompBench (colour binding, spatial and non-spatial relationships, complex compositions) and GenEval (count,
# position, colour). Written for anime models such as Anima: its model card starts a prompt with quality, score, year
# and safety tags, takes Danbooru tags with spaces and plain sentences, mixed, and asks at least two sentences for
# plain language (SOURCE_REFERENCES 67-70). 0.88.3, after feedback from the community (3 December 2026): no
# "masterpiece" (it pulls towards one style), a period tag ("newest", one of the card's own). All safe for work.
COMPARE_TESTS = [
    ("Colours", "best quality, score_7, newest, safe, 1girl, 1boy. A girl with short red hair wears a blue dress. "
                "Next to her stands a boy with blue hair in a red jacket."),
    ("Counting", "best quality, score_7, newest, safe, no humans. Three white cats sit side by side on a wooden bench in "
                 "a sunny park. Each cat looks at the viewer."),
    ("Left and right", "best quality, score_7, newest, safe, no humans, still life. A red apple lies on the left side of "
                       "a white table. A green pear lies on the right side."),
    ("Two figures", "best quality, score_7, newest, safe, 1boy. A tall knight in silver armour holds a large umbrella "
                    "over a small orange fox. It is raining, and the fox stays dry."),
    ("Tags only", "best quality, score_7, newest, safe, 1girl, solo, long hair, silver hair, yellow eyes, black hoodie, "
                  "sitting, holding cup, steam, window, rain, night, indoors, smile, upper body"),
    ("Long sentences", "best quality, score_7, newest, safe, scenery. A busy night market is lit by rows of paper "
                       "lanterns. An old woman in a green apron grills fish at a small wooden stall, while a young "
                       "boy in a yellow raincoat points up at the stars. Behind them, a black cat sleeps on a stack of "
                       "wooden crates. A sign above the stall reads \"OPEN\"."),
    # 0.89.0: for comparing checkpoints (their look rather than their understanding), after the prompts of a
    # community comparison of Anima checkpoints (SOURCE_REFERENCES 77): one figure full body on white, one in motion
    # outdoors, and a scene without people
    ("Full body", "best quality, score_7, newest, safe, 1girl, solo, long blonde hair, blue eyes, white robe, standing, "
                  "looking at viewer, full body, white background. A young woman in a simple white robe stands "
                  "straight and looks at the viewer."),
    ("In motion", "best quality, score_7, newest, safe, 1girl, solo, running, wind, hair blowing, dynamic pose, "
                  "grass field, castle in background, fantasy landscape. A girl runs across a grass field, her hair "
                  "blown by the wind, with a castle on a hill behind her."),
    ("Scenery", "best quality, score_7, newest, safe, no humans, scenery, cafe, indoors, window, table, teacup, "
                "plant, sunlight, wooden floor. A quiet cafe in the morning, with sunlight falling through a large "
                "window onto a table with a teacup."),
    # 0.92.2 (the author, 6 December 2026): where things touch and overlap a model tends to lose the borders, such as
    # fingers that merge, hair over thin straps, a hand gripping white cloth against white cloth. Adults in an
    # everyday scene, safe; mark such flaws with a mark (a numbered ring) on the comparison's screen.
    ("Overlap", "best quality, score_7, newest, safe, 2girls, adult, hug, holding hands, interlocked fingers, "
                "holding towel, upper body, beach. Two young women hug, fingers interlocked. One has long black hair "
                "over the thin straps of her white dress and holds a white towel against it."),
]
# Which of the test prompts suit which comparison (the card groups them; any can be ticked)
COMPARE_TEST_KIND = {"Full body": "checkpoints", "In motion": "checkpoints", "Scenery": "checkpoints",
                     "Overlap": "checkpoints"}
# 0.96.0 (the author, 6 December 2026: "sometimes composition has a big effect"; Overlap at 1216 x 832 cut off a head):
# the frame each test prompt was written for, SMACLE's own judgement from what the prompt shows: "standing" (taller
# than wide: one figure from head to toe, a tall figure over a small one, two people hugging), "lying" (wider than
# tall: things side by side, scenery). Tags only ("upper body") fits either. Only a hint, and with "each test in its
# own frame" ticked the size for that test.
COMPARE_TEST_FRAME = {"Colours": "lying", "Counting": "lying", "Left and right": "lying", "Two figures": "standing",
                      "Long sentences": "lying", "Full body": "standing", "In motion": "lying", "Scenery": "lying",
                      "Overlap": "standing"}
# 0.97.0 (the author, 10 Dec 2026: tips and test prompts for more base models than Anima). Every test prompt above
# starts with Anima's head (its model card's quality, score, period and safety tags); for another base model that head
# is swapped for its own, or left off. Anima's prompts stay exactly as they were. Pony: its model card's score tags
# and its rating_safe tag; Illustrious: quality tags its model card lists; NoobAI: the prompt start its model card
# (1.0) gives; Krea 2, MOSS Image and an unknown base model: none (the rest of each prompt is the same tags and
# sentences). All stay safe for work.
COMPARE_TEST_HEAD = "best quality, score_7, newest, safe, "
COMPARE_TEST_PREFIX = {"Anima": COMPARE_TEST_HEAD,
                       "Pony": "score_9, score_8_up, score_7_up, rating_safe, ",
                       "Illustrious": "masterpiece, best quality, good quality, ",
                       "NoobAI": "masterpiece, best quality, newest, absurdres, highres, safe, "}


def compare_test_text(name, base="Anima"):
    """A shipped test prompt for one base model: Anima's head swapped for that model's prefix (or none)."""
    text = dict(COMPARE_TESTS)[name]
    return COMPARE_TEST_PREFIX.get(base or "", "") + text[len(COMPARE_TEST_HEAD):]


# 0.97.0: the Compare card's tips per base model, each from the model's card (src); what is not on the card is called
# the community's or SMACLE's own. Anima's lines are the ones the card showed until 0.96.3. Shipped text, no user input.
ANIMA_CARD = "https://huggingface.co/circlestone-labs/Anima"
COMPARE_TIPS = {
    "Anima": {"src": ANIMA_CARD, "lines": [
        "<b>Anima's model card:</b> sampler <b>er_sde</b>, <b>30 to 50</b> steps, CFG <b>4 to 5</b>, text encoder "
        "<b>qwen_3_06b_base</b>, VAE <b>qwen_image_vae</b>.<br><b>Scheduler: simple</b> (the card names none; comparisons of "
        "Anima checkpoints in the community use simple).",
        "<b>Negative prompt</b> from the model card (put it in the Negative prompt box yourself: SMACLE adds "
        'nothing to a prompt; one click selects it all):<br><code style="user-select:all; overflow-wrap:anywhere">worst quality, '
        "low quality, score_1, score_2, score_3, artist name, blurry, jpeg artifacts, chromatic aberration</code>"]},
    "Illustrious": {"src": "https://huggingface.co/OnomaAIResearch/Illustrious-xl-early-release-v0", "lines": [
        "<b>Illustrious's model card (v0.1):</b> sampler <b>Euler a</b>, <b>20 to 28</b> steps, CFG <b>5 to 7.5</b>. The card "
        "lists quality tags such as <b>masterpiece, best quality, good quality</b>; composition tags such as "
        "<i>upper body</i> or <i>full body</i> help. <b>CLIP skip 2</b> comes from the community, not from the card.",
        "Version 1.0 mixes plain sentences with tags; check your model's page for its own settings."]},
    "Pony": {"src": "https://huggingface.co/LyliaEngine/Pony_Diffusion_V6_XL", "lines": [
        "<b>Pony's model card:</b> sampler <b>Euler a</b>, <b>25</b> steps, <b>CLIP skip 2</b>, about <b>1024 px</b>. Start "
        "the prompt with <b>score_9, score_8_up, score_7_up, score_6_up, score_5_up, score_4_up</b>; special tags such as "
        "<b>rating_safe</b> work too. It understands plain sentences and tags.",
        "<b>No negative prompt needed</b> in most cases, says the card. It gives no CFG and no scheduler: try your own."]},
    "NoobAI": {"src": "https://huggingface.co/Laxhar/noobai-XL-1.0", "lines": [
        "<b>NoobAI-XL's model card (1.0, based on Illustrious):</b> sampler <b>Euler a</b>, <b>25 to 30</b> steps, CFG "
        "<b>5 to 6</b>. It knows Danbooru and e621 tags.",
        "The card starts a prompt with <b>masterpiece, best quality, newest, absurdres, highres, safe,</b> and also gives a "
        "negative prompt: see the model card.",
        "NoobAI also has V-prediction versions: check your model's page for those."]},
    "Krea 2": {"src": "https://huggingface.co/krea/Krea-2-Turbo", "lines": [
        "<b>Krea 2 Turbo's model card:</b> <b>8</b> steps, guidance <b>0</b> (the card does not explain it); no sampler or "
        "scheduler. Plain sentences.",
        "<b>From the community, not the card:</b> for Turbo <b>er_sde</b>, <b>simple</b>, 8 steps, CFG <b>1</b>; for Raw "
        "52 steps, CFG 3.5. Text encoder <b>Qwen3-VL 4B</b> with encoder type <b>krea2</b>, VAE <b>qwen_image_vae</b>."]},
    "MOSS Image": {"src": "https://huggingface.co/OpenMOSS-Team/MOSS-Image-SFT", "lines": [
        "<b>MOSS Image's model card:</b> sampler <b>Euler</b> (flow matching), <b>50</b> steps, CFG <b>3</b>, shift 5 "
        "(ComfyUI's own model already uses 5), <b>1024 x 1024</b>, sizes in multiples of 16. Plain sentences, tags and JSON "
        "layouts; the negative prompt is empty by default; no quality tags. VAE: the FLUX.2 small decoder.",
        "<b>Not on the card:</b> the scheduler (<b>simple</b> is SMACLE's own choice) and the text encoder (the community "
        "uses <b>Qwen3.5 9B</b>, encoder type <b>moss</b>, VAE <b>flux2-vae</b>)."]},
}
COMPARE_TIP_NEUTRAL = ["SMACLE has no tips for this base model: check your model's page for its own settings and "
                       "negative prompt. The test prompts are used without a quality prefix."]
_compare = {}


def _frame_of(width, height):
    return "standing" if height > width else "lying" if width > height else None


def _test_size(name, width, height, own_frame):
    """The size a test prompt is made at: with "each test in its own frame" ticked, width and height are swapped when
    the test was written for the other frame (the same number of pixels, so the same time); a square size stays."""
    want, have = COMPARE_TEST_FRAME.get(name), _frame_of(width, height)
    if own_frame and want and have and want != have:
        return height, width
    return width, height


def _compare_prompts(body, o):
    """The comparison's prompts, in order: the screen's prompt, the ticked test prompts, then own ones (one per
    line). Each has a label for the grid; a user's own prompt is only ever named by its number (rule 5)."""
    rows = []
    if body.get("screen", True):
        if not (o.get("positive") or "").strip():
            raise UiError("The Prompt box is empty: type a prompt there, or untick \"Your prompt from the Prompt box\".")
        rows.append(("Your prompt", o["positive"]))
    tests = dict(COMPARE_TESTS)
    base = body.get("base", "Anima")        # 0.97.0: the base model chosen in the card; an older screen sends none
    for name in body.get("tests") or []:
        if name not in tests:
            raise UiError("Unknown test prompt: %s." % name)
        text = compare_test_text(name, base if isinstance(base, str) else "")
        if (name, text) not in rows:
            rows.append((name, text))
    own = body.get("own") or []
    if isinstance(own, str):
        own = own.splitlines()
    own = [line.strip() for line in own if isinstance(line, str) and line.strip()]
    rows += [("Own prompt %d" % (i + 1), line) for i, line in enumerate(own)]
    if not rows:
        raise UiError("Choose at least one prompt.")
    if len(rows) > COMPARE_MAX_PROMPTS:
        raise UiError("Compare with at most %d prompts at a time." % COMPARE_MAX_PROMPTS)
    return rows


def _compare_items(body, what, word, least, most):
    items = []
    for e in body.get(what) or []:
        if isinstance(e, str) and e and e not in items:
            items.append(e)
    if len(items) < least:
        raise UiError("Tick at least two %s to compare." % word)
    if len(items) > most:
        raise UiError("Compare at most %d %s at a time." % (most, word))
    return items


def ui_gen_compare(body):
    o = dict(body.get("settings") or {})
    what = body.get("what") or "encoders"
    if what not in ("encoders", "checkpoints", "both"):
        raise UiError("Compare text encoders or checkpoints.")
    if what == "both":
        cks = _compare_items(body, "checkpoints", "checkpoints", 2, COMPARE_MAX_CROSS)
        tes = _compare_items(body, "encoders", "text encoders", 2, COMPARE_MAX_CROSS)
        word = "checkpoints or text encoders"
    elif what == "encoders":
        tes = _compare_items(body, "encoders", "text encoders", 2, COMPARE_MAX_ENCODERS)
        cks, word = [o.get("model")], "text encoders"
    else:
        cks = _compare_items(body, "checkpoints", "checkpoints", 2, COMPARE_MAX_CHECKPOINTS)
        tes, word = [o.get("text_encoder")], "checkpoints"
    try:
        count = int(body.get("seeds", COMPARE_MAX_SEEDS))
    except (TypeError, ValueError):
        count = 0
    if not 1 <= count <= COMPARE_MAX_SEEDS:
        raise UiError("Choose 1 to %d seeds." % COMPARE_MAX_SEEDS)
    o.update({k: v for k, v in (("model", cks[0]), ("text_encoder", tes[0])) if v is not None}, batch_size=1, batch_count=1)
    _check_gen_settings(o)
    prompts = _compare_prompts(body, o)
    # 0.96.0: a test prompt in the frame it was written for, when asked; never the screen's or an own prompt
    own_frame, w0, h0 = bool(body.get("own_frame")), int(o["width"]), int(o["height"])
    tests = dict(COMPARE_TESTS)
    sizes = [_test_size(label, w0, h0, own_frame) if label in tests else (w0, h0) for label, _text in prompts]
    pairs = [(ck, te) for ck in cks for te in tes]      # one checkpoint after the other: each is loaded once
    total = len(pairs) * len(prompts) * count
    if total > COMPARE_MAX_IMAGES:
        raise UiError("That is %d images; one comparison makes at most %d. Choose fewer %s, prompts or seeds."
                      % (total, COMPARE_MAX_IMAGES, word))
    _keep_prompts_out_of_log(o)
    for _label, text in prompts:
        _keep_prompts_out_of_log({"positive": text})
    _ensure_ws()
    base = int(o.get("seed", -1))
    base = base if base >= 0 else secrets.randbelow(2 ** 48)
    seeds = [base + i for i in range(count)]
    rows = [dict({"key": "%d/%d" % (pi, seed), "label": label, "seed": seed},
                 # the size the row's images are made at (Scale included), and whether it is the test's own frame
                 size=list(gen_size(dict(o, width=sizes[pi][0], height=sizes[pi][1]))),
                 **({"own_frame": True} if sizes[pi] != (w0, h0) else {}))
            for pi, (label, _text) in enumerate(prompts) for seed in seeds]
    blind = bool(body.get("blind", True))
    ck_order, te_order = list(cks), list(tes)
    if blind:
        secrets.SystemRandom().shuffle(ck_order)
        secrets.SystemRandom().shuffle(te_order)
    if what == "both":
        axes = {COMPARE_LETTERS[ck_order.index(ck)]: ck for ck in cks}
        axes.update({str(te_order.index(te) + 1): te for te in tes})
        code = {(ck, te): COMPARE_LETTERS[ck_order.index(ck)] + str(te_order.index(te) + 1) for ck, te in pairs}
        names = {code[(ck, te)]: ck + " + " + te for ck, te in pairs}
    else:
        axes = None
        code = {(ck, te): COMPARE_LETTERS[(ck_order.index(ck) if what == "checkpoints" else te_order.index(te))]
                for ck, te in pairs}
        names = {code[(ck, te)]: (ck if what == "checkpoints" else te) for ck, te in pairs}
    run = secrets.token_hex(4)
    with _gen_lock:
        _gen.update(error=None, value=0, max=0)
        _compare.clear()
        _compare.update(run=run, seeds=seeds, blind=blind, revealed=not blind, total=total, rows=rows, picks={}, what=what,
                        names=names, axes=axes, flaws={},
                        # the shipped test prompts used, to show under the grid; never a user's own prompt
                        legend={label: text for label, text in prompts if label in tests})
    n = 0
    for ck, te in pairs:
        for pi, (_label, text) in enumerate(prompts):
            for seed in seeds:
                n += 1
                job = dict(o, positive=text, width=sizes[pi][0], height=sizes[pi][1])
                job.update({k: v for k, v in (("model", ck), ("text_encoder", te)) if v is not None})
                _queue_job(job, seed, n,
                           cmp={"run": run, "seed": seed, "letter": code[(ck, te)], "row": "%d/%d" % (pi, seed)})
    turned = sum(1 for size in sizes if size != (w0, h0))
    if turned:
        print("Generate: %d test prompt(s) in their own frame, at %dx%d instead of %dx%d (before Scale)."
              % (turned, h0, w0, w0, h0))
    if what == "both":
        print("Generate: comparing %d checkpoints x %d text encoders over %d prompt(s) and %d seed(s): %d job(s) sent to "
              "ComfyUI%s." % (len(cks), len(tes), len(prompts), count, n, " (blind)" if blind else ""))
    else:
        print("Generate: comparing %d %s over %d prompt(s) and %d seed(s): %d job(s) sent to ComfyUI (%s%s)."
              % (len(names), word, len(prompts), count, n,
                 ("model " + o["model"]) if what == "encoders" else ("text encoder " + (o.get("text_encoder") or "built in")),
                 "; blind" if blind else ""))
    return {"queued": n, "run": run}


def _compare_order(code):
    """The order of the grid's columns: for a crossed comparison one block per encoder (A1 B1 C1, A2 B2 C2)."""
    return (code[1:], code[0]) if len(code) > 1 else ("", code)


def ui_gen_compare_reveal():
    """Which letter is which encoder, for the latest comparison (blind until asked)."""
    with _gen_lock:
        if not _compare:
            raise UiError("There is no comparison to show.")
        _compare["revealed"] = True
        return {"names": dict(_compare["names"]), "axes": dict(_compare["axes"]) if _compare.get("axes") else None}


def ui_gen_compare_hide():
    """0.88.3 (the author pressed "Show which is which" by accident): hide the names again, and picking works again.
    The screen then says that the names were shown once in between."""
    with _gen_lock:
        if not _compare or not _compare["blind"]:
            raise UiError("There is no blind comparison to hide the names of.")
        if _compare["revealed"]:
            _compare["revealed"] = False
            _compare["peeked"] = True
        return {"ok": True}


def ui_gen_compare_pick(body):
    """The winner of one row, picked while the names are hidden (or none: letter null). Fixed once they are shown,
    so the tally stays a blind one."""
    with _gen_lock:
        if not _compare:
            raise UiError("There is no comparison to pick in.")
        if _compare["revealed"]:
            raise UiError("The names are shown now, so the picks stay as they are." if _compare["blind"]
                          else "This comparison is not blind, so there is nothing to pick blind.")
        row, letter = body.get("row"), body.get("letter")
        if row not in {r["key"] for r in _compare["rows"]}:
            raise UiError("Unknown row.")
        if letter is None:
            _compare["picks"].pop(row, None)
        elif letter in _compare["names"]:
            _compare["picks"][row] = letter
        else:
            raise UiError("Unknown letter.")
        return {"picks": dict(_compare["picks"])}


COMPARE_MAX_CROSSES = 40       # per image; more than enough to mark what is off
COMPARE_MAX_WORD = 40          # 0.94.0: the short word a cross may carry ("fingers", "odd face")


def _cross_word(value):
    word = " ".join(str(value or "").split())
    if len(word) > COMPARE_MAX_WORD:
        raise UiError("Keep the word for a mark short (at most %d characters)." % COMPARE_MAX_WORD)
    return word


def ui_gen_compare_flaw(body):
    """0.92.0 (the author: "I do not look technically, but I can see what is off"): red crosses for what is off.
    0.93.0 (the author: "I would like to set several crosses"): each cross on its own spot of the image (x and y from
    0 to 1), as many as wanted; "remove" takes one away by its number, "undo" the last one. Fixed once the names of a
    blind comparison are shown, like the picks. 0.95.0: on the screen a numbered open ring instead of a cross (the author:
    "the crosses cover the problem"), so the user's word is "mark"; the names in the code stay as they were."""
    with _gen_lock:
        if not _compare:
            raise UiError("There is no comparison to mark.")
        if _compare["blind"] and _compare["revealed"]:
            raise UiError("The names are shown now, so the marks stay as they are.")
        row, letter = body.get("row"), body.get("letter")
        if row not in {r["key"] for r in _compare["rows"]}:
            raise UiError("Unknown row.")
        if letter not in _compare["names"]:
            raise UiError("Unknown letter.")
        flaws = _compare.setdefault("flaws", {})
        key = row + "|" + letter
        spots = flaws.setdefault(key, [])
        if body.get("index") is not None:            # 0.94.0: a word for a cross already set
            try:
                spot = spots[int(body["index"])]
            except (TypeError, ValueError, IndexError):
                raise UiError("Unknown mark.")
            word = _cross_word(body.get("label"))
            del spot[2:]
            if word:
                spot.append(word)
        elif body.get("undo"):
            if spots:
                spots.pop()
        elif body.get("remove") is not None:
            try:
                spots.pop(int(body["remove"]))
            except (TypeError, ValueError, IndexError):
                raise UiError("Unknown mark.")
        else:
            try:
                x, y = float(body.get("x")), float(body.get("y"))
            except (TypeError, ValueError):
                raise UiError("A mark needs a spot on the image.")
            if not (0 <= x <= 1 and 0 <= y <= 1):
                raise UiError("A mark needs a spot on the image.")
            if len(spots) >= COMPARE_MAX_CROSSES:
                raise UiError("That is enough marks for one image.")
            word = _cross_word(body.get("label"))
            spots.append([round(x, 4), round(y, 4)] + ([word] if word else []))
        if not spots:
            del flaws[key]
        return {"flaws": {k: [list(p) for p in v] for k, v in flaws.items()}}


def ui_gen_compare_estimate():
    """For the guess before a comparison: seconds of the last image, and the instance's price per hour."""
    with _gen_lock:
        seconds = _gen.get("last_duration")
    price = None
    iid = _tunnel["instance"]
    if iid:
        try:
            for inst in get_instances():
                if str(inst.get("id")) == str(iid) and isinstance(inst.get("dph_total"), (int, float)):
                    price = round(inst["dph_total"], 3)
        except (Exception, SystemExit):
            pass
    return {"seconds": seconds, "price": price}


def ui_gen_stop():
    with _gen_lock:
        pending = list(_gen["ours"])
    if pending:
        try:
            comfy_request("/queue", {"delete": pending})     # waiting jobs: remove
        except UiError:
            pass
    comfy_request("/interrupt", {})                         # the running one: stop
    with _gen_lock:
        _gen["ours"].clear()
        _gen.update(value=0, max=0)
        stopped = [pid for pid in pending if pid not in _gen["done"]]   # done ones: _collect settles them
    for pid in stopped:
        _forget_job(pid, settled=True)    # the one that ran: removed from the history once ComfyUI has put it there
    print("Generate: stopped.")
    return "Stopped."


def _forget_job(pid, finished=False, settled=False):
    """ComfyUI keeps every job, prompt included, in its job history until it restarts (execution.py, PromptQueue:
    up to 10,000 jobs). Generate removes its own job there (POST /history {"delete": [id]}; server.py,
    post_history) once both are true: ComfyUI has finished it (its last "executing" message, node None, comes after
    it wrote the history entry; main.py, prompt_worker) and SMACLE is done with it (images home, or it failed or
    was stopped). Not before: "Via the instance" reads the history to find its images."""
    with _gen_lock:
        if finished:
            _gen["finished"].add(pid)
        if settled:
            _gen["settled"].add(pid)
        if pid not in _gen["finished"] or pid not in _gen["settled"]:
            return
        _gen["finished"].discard(pid)
        _gen["settled"].discard(pid)

    def delete():
        try:
            comfy_request("/history", {"delete": [pid]})
        except (Exception, SystemExit) as err:
            print("Generate: could not remove a finished job from ComfyUI's job history (%s); it goes when "
                  "ComfyUI restarts or the instance stops." % err)
    threading.Thread(target=delete, daemon=True).start()


_gpu = {"at": 0.0, "info": None, "attention": None, "attention_at": 0.0}


def _gpu_info():
    """GPU name and VRAM from ComfyUI's /system_stats (at most every 3 s)."""
    if time.time() - _gpu["at"] > 3:
        _gpu["at"] = time.time()
        try:
            dev = (comfy_request("/system_stats", timeout=3).get("devices") or [{}])[0]
            _gpu["info"] = {"name": re.sub(r"^cuda:\d+\s*", "", dev.get("name") or "").split(" : ")[0]
                                    .replace("NVIDIA GeForce ", "").replace("NVIDIA ", "").strip(),
                            "total": dev.get("vram_total") or 0, "free": dev.get("vram_free") or 0}
        except UiError:
            _gpu["info"] = None
    return _gpu["info"]


# ComfyUI says itself which attention it uses: once at start ("Using sage attention", comfy/ldm/modules/attention.py
# 926 at 74eb0c4), and when that attention fails for a step it falls back and logs an error (747 sage, 835
# SageAttention3, 909 flash). The log on the instance grows across restarts, so only what follows the last start line
# counts.
ATTENTION_FALLBACK = re.compile(r"Error running sage attention|Error running SageAttention3|Flash Attention failed", re.I)


def attention_lookup_script(log_path):
    return ("awk '/[Uu]sing .*[Aa]ttention/ && !/in VAE/ && !/Error running|failed/ {a=$0; f=0} /Error running sage attention|Error running SageAttention3|"
            "Flash Attention failed/ {f=1} END {print \"ATTN=\" a; if (f) print \"FALLBACK\"}' %s 2>/dev/null"
            % shlex.quote(log_path))


def parse_attention(out):
    """(name, fell_back) from attention_lookup_script's answer; name None when the log does not say."""
    line = _last_line(out, lambda l: l.startswith("ATTN="))
    found = re.search(r"using ([a-z0-9_ -]*?)\s*attention", line, re.I)
    return (found.group(1).strip() or None) if found else None, "FALLBACK" in out.split()


def attention_in_use(instance_id):
    code, out = run_remote(instance_id, attention_lookup_script(COMFY_LOG), timeout=60)
    return parse_attention(out)


def attention_text(name, fell_back):
    if not name:
        return None
    return name + (" (it failed for some steps; ComfyUI then used its normal attention)" if fell_back else "")


def _attention():
    """Which attention ComfyUI uses (from its own log on the instance; looked at every 20 s at most)."""
    iid = _tunnel["instance"]
    if iid and time.time() - _gpu["attention_at"] > 20:
        _gpu["attention_at"] = time.time()
        def look():
            try:
                _gpu["attention"] = attention_text(*attention_in_use(iid))
            except BaseException:
                pass
        threading.Thread(target=look, daemon=True).start()
    return _gpu["attention"]


NOTICES = ("unwanted", "batch", "identify")   # one-time notices (Generate; "identify" in the main screen)


def notice_seen(name):
    if name not in NOTICES:
        raise UiError("Unknown notice.")
    with changing_settings() as settings:
        seen = [n for n in settings.get("notices_seen", []) if n in NOTICES]
        if name not in seen:
            seen.append(name)
        settings["notices_seen"] = seen


def ui_gen_status():
    ready = bool(_tunnel["ready"]) or comfy_answers(TUNNEL_PORT)
    gpu = _gpu_info() if ready else None
    attention = _attention() if ready else None
    with _gen_lock:
        sp = _gen.get("speed") or {}
        rate = sp.get("rate") if _gen["ours"] else None
        eta = round((_gen["max"] - _gen["value"]) / rate) if rate and _gen["max"] else None
        return {"running": bool(_gen["ours"]), "jobs": len(_gen["ours"]), "value": _gen["value"],
                "max": _gen["max"], "preview_seq": _gen["preview_seq"], "error": _gen["error"],
                "results": _gen["results"][-60:], "tunnel_ready": ready, "instance": _tunnel["instance"],
                # 0.82.1: how many in all; the row shows the last 60, and the screen redraws it when this grows
                "result_count": len(_gen["results"]),
                "rate": round(rate, 2) if rate else None, "eta": eta,
                "elapsed": round(time.time() - sp["start"]) if _gen["ours"] and sp.get("start") else None,
                "last_duration": _gen.get("last_duration"), "gpu": gpu, "attention": attention,
                "compare": ({"run": _compare["run"], "seeds": _compare["seeds"], "blind": _compare["blind"],
                             "total": _compare["total"], "letters": sorted(_compare["names"], key=_compare_order),
                             "rows": _compare["rows"], "picks": dict(_compare["picks"]), "legend": dict(_compare["legend"]),
                             "flaws": {k: [list(p) for p in v] for k, v in (_compare.get("flaws") or {}).items()},
                             "what": _compare.get("what", "encoders"),
                             # 0.87.2: its jobs not finished yet, so a screen can tell "busy" from "done" or "stopped"
                             "waiting": sum(1 for pid in _gen["ours"] if (_gen["cmp"].get(pid) or {}).get("run") == _compare["run"]),
                             "peeked": bool(_compare.get("peeked")),
                             "names": dict(_compare["names"]) if _compare["revealed"] else None,
                             # 0.90.0: a crossed comparison's letters and digits, by name, once shown
                             "axes": dict(_compare["axes"]) if _compare["revealed"] and _compare.get("axes") else None}
                            if _compare else None),
                "notices_seen": [n for n in load_settings().get("notices_seen", []) if n in NOTICES]}


def _remove_collected(instance_id, names):
    """Generate's own images, now safely on this PC: remove them from the instance straight away, whatever
    the main screen's setting for bringing images home (that one is for images made outside Generate)."""
    folder = FETCH_DIRS["Text2Img"]
    paths = []
    for subfolder, filename in names:
        rel = _safe_filename("%s/%s" % (subfolder, filename) if subfolder else filename, "")
        if rel:
            paths.append(shlex.quote("%s/%s" % (folder, rel)))
    if paths:
        code, out = run_remote(instance_id, "rm -f -- %s" % " ".join(paths), timeout=60)
        if code != 0:
            print("Generate: could not remove %d image(s) from the instance yet (%s); \"Bring images home\" "
                  "or \"Delete images on instance\" can do it later." % (len(paths), out.strip()[-120:] or code))


def _collect(pid):
    """A job finished: copy its images to this PC straight away, check each copy, and then remove
    them from the instance (requirement 2: nothing left on the rented machine)."""
    on_pc = []
    try:
        history = comfy_request("/history/%s" % pid).get(pid, {})
        root = outputs_folder()
        for node in (history.get("outputs") or {}).values():
            for img in node.get("images", []):
                if img.get("type") != "output":
                    continue
                query = urllib.parse.urlencode({"filename": img["filename"],
                                                "subfolder": img.get("subfolder", ""), "type": "output"})
                data = comfy_request("/view?" + query, raw=True, timeout=120)
                if pid in _gen["plain"]:
                    data = png_without_text(data)        # no settings, prompt or workflow inside
                else:
                    data = with_parameters(data)         # 0.81.0: next to the workflow, the form SM reads
                rel = Path("Text2Img") / (img.get("subfolder") or "") / img["filename"]
                local = (root / rel).resolve()
                if root.resolve() not in local.parents:
                    continue
                local.parent.mkdir(parents=True, exist_ok=True)
                if not (local.exists() and local.stat().st_size == len(data)):
                    local = _free_name(local)
                    local.write_bytes(data)
                if local.is_file() and local.stat().st_size == len(data):
                    on_pc.append((img.get("subfolder") or "", img["filename"]))
                with _gen_lock:
                    _gen["results"].append({"path": local.relative_to(root.resolve()).as_posix(),
                                            "seed": _gen["seeds"].get(pid), "cmp": _gen["cmp"].get(pid)})
    except Exception as err:
        print("Generate: could not fetch the result: %s" % err)
        with _gen_lock:
            _gen["error"] = "Could not fetch the result: %s" % err
    finally:
        if on_pc and _tunnel["instance"]:
            try:
                _remove_collected(_tunnel["instance"], on_pc)
            except (Exception, SystemExit) as err:
                print("Generate: could not remove images from the instance yet (%s)." % err)
        with _gen_lock:
            if pid in _gen["ours"]:
                _gen["ours"].remove(pid)
            if not _gen["ours"]:
                _gen.update(value=0, max=0)
        _forget_job(pid, settled=True)


def _on_ws_text(msg):
    kind, data = msg.get("type"), msg.get("data") or {}
    pid = data.get("prompt_id")
    with _gen_lock:
        ours = pid in _gen["ours"]
        sent = pid in _gen["seeds"]                  # sent by Generate (also when no longer running)
    if sent and kind == "executing" and data.get("node") is None:
        _forget_job(pid, finished=True)             # ComfyUI has finished it and written its history entry
    if not ours:
        return
    if kind == "executing":
        with _gen_lock:
            _gen["exec"] = (pid, data.get("node"))
    if kind == "progress":
        now, value = time.time(), data.get("value", 0)
        with _gen_lock:
            speed = _gen.setdefault("speed", {})
            if value <= 1 or speed.get("pid") != pid or value < speed.get("last_value", 0):
                if speed.get("pid") != pid:
                    speed.update(job_start=now, passes=[])
                elif speed.get("last_value", 0) > 1:      # a new sampling pass of the same job (hires fix)
                    speed["passes"].append((speed["last_value"], speed["last_value"] - speed.get("start_value", 0),
                                            speed["last_time"] - speed["start"]))
                speed.update(pid=pid, start=now, last_time=now, last_value=value, start_value=value, rate=None)
            elif value > speed["last_value"]:
                inst = (value - speed["last_value"]) / max(now - speed["last_time"], 1e-6)
                speed["rate"] = inst if speed.get("rate") is None else 0.6 * speed["rate"] + 0.4 * inst
                speed.update(last_time=now, last_value=value)
            _gen.update(value=value, max=data.get("max", 0))
    elif kind in ("executing", "execution_success") and (kind == "execution_success" or data.get("node") is None):
        with _gen_lock:
            if pid in _gen["done"]:
                return
            _gen["done"].add(pid)
            sp = _gen.get("speed") or {}
            passes = None
            if sp.get("pid") == pid and sp.get("start"):
                # 0.92.3: the whole job from its first step (seen on a real instance on 6 December 2026: a short
                # progress after sampling restarted the clock, so "last image" said 0.8 s for 35 steps, and the
                # comparison's cost estimate went by that)
                _gen["last_duration"] = round(time.time() - sp.get("job_start", sp["start"]), 1)
                # a pass is (its steps, the steps that were timed, their seconds): the first step's message comes
                # when it is done, so the clock starts there and that step is not counted in the speed
                passes = list(sp.get("passes") or []) + [(sp.get("last_value", 0), sp.get("last_value", 0)
                                                          - sp.get("start_value", 0), sp["last_time"] - sp["start"])]
                total = time.time() - sp.get("job_start", sp["start"])
            spec = (_gen.get("spec") or {}).pop(pid, None)
        threading.Thread(target=_collect, args=(pid,), daemon=True).start()
        if passes and spec:
            threading.Thread(target=_speed_line, args=(passes, total, spec), daemon=True).start()
    elif kind in ("execution_error", "execution_interrupted"):
        with _gen_lock:
            if kind == "execution_error":
                _gen["error"] = "ComfyUI: %s" % (data.get("exception_message") or "the generation failed").strip()
            if pid in _gen["ours"]:
                _gen["ours"].remove(pid)
        _forget_job(pid, settled=True)
        if kind == "execution_error":
            print("Generate: ComfyUI reported an error in %s: %s"
                  % (data.get("node_type") or "a node", (data.get("exception_message") or "no details").strip()))


# Only these settings may reach the speed line (the author, 10 Dec 2026: nothing near rule 5, not even a count taken
# from the prompt; LoRA names and weights stay out too, only how many were chosen).
SPEED_KEYS = ("width", "height", "scale", "sampler", "scheduler", "model", "text_encoder", "te_type", "vae",
              "upscaler", "loras", "hires_passes", "hires", "steps", "cfg")


def _speed_spec(o):
    """What the speed line names for one job, taken from a copy that holds only SPEED_KEYS: the prompts never get in."""
    o = {k: o[k] for k in SPEED_KEYS if k in o}
    scale = float(o.get("scale") or 1)
    try:
        hires = hires_passes(o)
    except (UiError, KeyError):
        hires = []
    # 0.98.1 (outside review): the size really made (gen_size: a multiple of 16), not the typed size times Scale
    made = gen_size(o) if o.get("width") and o.get("height") else (0, 0)
    return {"size": "%dx%d" % made,
            "sampler": "%s/%s" % (o.get("sampler") or "?", o.get("scheduler") or "?"),
            "model": o.get("model") or "?", "te": o.get("text_encoder") or "", "hires": len(hires),
            "extra": _speed_extra(te_type=o.get("te_type") if o.get("text_encoder") else "", vae=o.get("vae") or "",
                                  loras=len(o.get("loras") or []), upscaler=o.get("upscaler") or "", scale=scale,
                                  hires=hires)}


def _speed_extra(te_type, vae, loras, upscaler, scale, hires):
    """(10 Dec 2026, the author: evidence in the log instead of a screenshot) What else the speed line names, from
    explicit fields only: the encoder type, the VAE, how many LoRAs were chosen, the upscale model, Scale and the
    hires passes. Empty parts are left out."""
    parts = []
    if te_type:
        parts.append("encoder type %s" % te_type)
    parts.append("VAE %s" % vae if vae else "the checkpoint's own VAE")
    if loras:
        parts.append("%d LoRA%s" % (loras, "" if loras == 1 else "s"))
    if upscaler:
        parts.append("upscaled with %s" % upscaler)
    if abs(scale - 1) > 1e-6:
        parts.append("scale x%g" % scale)
    if hires:
        parts.append("hires %d pass%s (%s)" % (len(hires), "" if len(hires) == 1 else "es", "; ".join(
            "x%g, denoise %g, %d steps%s" % (hp["factor"], hp["denoise"], hp["steps"],
                                             ", " + hp["upscaler"] if hp.get("upscaler") else "") for hp in hires)))
    return ", ".join(parts)


def _speed_line(passes, total, spec):
    """0.91.0: one line per finished image with how fast it went, so instances can be compared afterwards (the logs
    page, or terminal.txt). Steps per second of each sampling pass, the GPU, size, sampler, attention and models;
    never the prompt (rule 5)."""
    gpu = None
    try:
        gpu = (_gpu_info() or {}).get("name")
    except Exception:
        pass
    parts = []
    for i, (steps, timed, secs) in enumerate(passes):
        if timed > 0 and secs > 0:
            parts.append("%s%d steps at %.2f it/s" % ("hires pass %d: " % i if i else "", steps, timed / secs))
    if not parts:
        return
    print("Generate: speed: %s; %.1f s in all, on %s, %s, %s%s, model %s%s%s." % (
        ", ".join(parts), total, gpu or "an unknown GPU", spec["size"], spec["sampler"],
        ", attention " + _gpu["attention"] if _gpu.get("attention") else "", spec["model"],
        ", text encoder " + spec["te"] if spec["te"] else "", ", " + spec["extra"] if spec.get("extra") else ""))


def _on_ws_binary(data):
    """Live preview frame: 4 bytes event type, then the image (type 1), or metadata + image (type 4)."""
    if len(data) < 8:
        return
    kind = int.from_bytes(data[:4], "big")
    if kind == 1:
        image = data[8:]
    elif kind == 4:
        meta_len = int.from_bytes(data[4:8], "big")
        image = data[8 + meta_len:]
    else:
        return
    with _gen_lock:
        pid, node = _gen.get("exec") or (None, None)
        job = _gen["ws_saves"].get(pid)
        final = bool(job) and node == job["node"]
        _gen["preview"] = bytes(image)
        _gen["preview_seq"] += 1
    if final:
        _save_ws_image(pid, job, bytes(image))


def png_without_text(data):
    """PNG data without its text chunks (tEXt, iTXt, zTXt): ComfyUI puts the prompt and the workflow there.
    The picture itself is untouched; anything that is not a PNG is returned as it is."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return data
    out, pos = [data[:8]], 8
    while pos + 12 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        chunk = data[pos:pos + 12 + length]
        if kind not in (b"tEXt", b"iTXt", b"zTXt"):
            out.append(chunk)
        pos += 12 + length
        if kind == b"IEND":
            break
    return b"".join(out)


def _png_text(data, items):
    """PNG data with text chunks added after the header (like ComfyUI's own metadata: key "prompt"). Plain ASCII goes
    in a tEXt chunk; anything else (an é, Japanese) in an iTXt chunk as UTF-8 (0.81.0; until then Latin-1 text went in
    tEXt, which is right by the PNG standard, but Stability Matrix reads tEXt as UTF-8, ImageMetadata.cs 194-201 at
    3e85ca6, so an é came out wrong there)."""
    import zlib
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return data
    end = 8 + 12 + int.from_bytes(data[8:12], "big")         # signature + IHDR chunk
    extra = b""
    for key, text in items:
        if text.isascii():
            kind, body = b"tEXt", key.encode("latin-1") + b"\0" + text.encode("ascii")
        else:                                                 # UTF-8 text chunk, uncompressed, no language
            kind, body = b"iTXt", key.encode("latin-1") + b"\0\0\0\0\0" + text.encode("utf-8")
        extra += len(body).to_bytes(4, "big") + kind + body + zlib.crc32(kind + body).to_bytes(4, "big")
    return data[:end] + extra + data[end:]


def _save_ws_image(pid, job, image):
    """An image that came over the websocket: save it here (with the workflow inside), like _collect does."""
    try:
        with _gen_lock:
            job["n"] += 1
            n = job["n"]
        root = outputs_folder()
        local = _free_name(root / "Text2Img" / ("%s_%05d_.png" % (job["prefix"], n)))
        local.parent.mkdir(parents=True, exist_ok=True)
        items = [("prompt", json.dumps(job["graph"]))]
        params = a1111_parameters(job["graph"])               # 0.81.0: also the form Stability Matrix reads
        if params:
            items.append(("parameters", params))
        local.write_bytes(_png_text(image, items) if job.get("meta", True) else image)
        with _gen_lock:
            _gen["results"].append({"path": local.relative_to(root).as_posix(), "seed": _gen["seeds"].get(pid),
                                    "cmp": _gen["cmp"].get(pid)})
    except Exception as err:
        print("Generate: could not save the image from the websocket: %s" % err)
        with _gen_lock:
            _gen["error"] = "Could not save the image: %s" % err


# Settings in and out of images (0.81.0; the author, 1 December 2026: "make images importable, perhaps compatible with
# Stability Matrix's Inference"; dropped on 20 Nov, taken up again).
# Out: next to its workflow ("prompt"), an image from SMACLE Generate also carries "parameters", the A1111-style text
# that Stability Matrix's Inference reads when an image is dropped on it (InferenceTabViewModelBase.cs 260-290; it
# never uses ComfyUI's "prompt"), and that A1111, Forge and Civitai read too. It is written exactly as Stability Matrix
# writes its own (PngDataHelper.cs 111-116) and read back by its parser (GenerationParameters.cs 64-155), all at
# 3e85ca6; a common format, so SMACLE does not depend on a version of Stability Matrix. Without "Model hash": with a
# hash that Inference cannot find it does not fall back to the name (ModelCardViewModel.cs 983-1003).
# In: SMACLE Generate fills in its fields from an image. The browser reads the image's text chunks on this PC and
# sends only those to SMACLE (127.0.0.1); the picture itself goes nowhere and is not kept. Model names are matched
# against the instance's own lists, and with a fingerprint or a Civitai version only against what this PC already
# knows (your model list, the fingerprints SMACLE read): nothing is asked online. Rule 5: nothing of it is printed, logged
# or saved; the prompt only lands in the boxes on the screen, where the user sees it before pressing Generate.

# Stability Matrix's own table of sampler names (GenerationParametersConverter.cs 9-40 at 3e85ca6; 28 entries): the
# A1111 name and the ComfyUI sampler and scheduler behind it. Inference fills in its sampler only for these.
SM_SAMPLER_NAMES = {
    "DPM++ 2M Karras": ("dpmpp_2m", "karras"), "DPM++ SDE Karras": ("dpmpp_sde", "karras"),
    "DPM++ 2M SDE Exponential": ("dpmpp_2m_sde", "exponential"), "DPM++ 2M SDE Karras": ("dpmpp_2m_sde", "karras"),
    "Euler a": ("euler_ancestral", "normal"), "Euler": ("euler", "normal"), "Euler Simple": ("euler", "simple"),
    "LMS": ("lms", "normal"), "Heun": ("heun", "normal"), "Heun Beta": ("heun", "beta"), "DPM2": ("dpm_2", "normal"),
    "DPM2 Karras": ("dpm_2", "karras"), "DPM2 a": ("dpm_2_ancestral", "normal"),
    "DPM2 a Karras": ("dpm_2_ancestral", "karras"), "DPM++ 2S a": ("dpmpp_2s_ancestral", "normal"),
    "DPM++ 2S a Karras": ("dpmpp_2s_ancestral", "karras"), "DPM++ 2M": ("dpmpp_2m", "normal"),
    "DPM++ SDE": ("dpmpp_sde", "normal"), "DPM++ 2M SDE": ("dpmpp_2m_sde", "normal"),
    "DPM++ 3M SDE": ("dpmpp_3m_sde", "normal"), "DPM++ 3M SDE Karras": ("dpmpp_3m_sde", "karras"),
    "DPM++ 3M SDE Exponential": ("dpmpp_3m_sde", "exponential"), "DPM fast": ("dpm_fast", "normal"),
    "DPM adaptive": ("dpm_adaptive", "normal"), "LMS Karras": ("lms", "karras"), "DDIM": ("ddim", "normal"),
    "DDIM Beta": ("ddim", "beta"), "UniPC": ("uni_pc", "normal")}
_SM_SAMPLER_BY_COMFY = {pair: name for name, pair in SM_SAMPLER_NAMES.items()}
# The nodes SMACLE Generate builds or understands; any other node in an image's workflow is named in the import's notes.
_GRAPH_KNOWN = {"CheckpointLoaderSimple", "UNETLoader", "CLIPLoader", "CLIPLoaderGGUF", "CLIPSetLastLayer", "CLIPTextEncode",
                "EmptyLatentImage", "KSampler", "VAEDecode", "VAELoader", "LoraLoader", "LoraLoaderModelOnly",
                "UpscaleModelLoader", "ImageUpscaleWithModel", "SaveImage", "SaveImageWebsocket", "PreviewImage"}
IMPORT_LABELS = ["model", "prompt", "negative prompt", "sampler", "scheduler", "steps", "CFG", "seed", "size",
                 "batch size", "CLIP skip", "text encoder", "VAE", "upscaler", "hires fix", "LoRAs"]


def _png_text_chunk(kind, body):
    """(key, text) of one PNG text chunk (tEXt, zTXt or iTXt), or None. tEXt and zTXt are read as UTF-8 where that is
    valid (Stability Matrix and others write them so), else as Latin-1 (the PNG standard). At most 16 MB unpacked."""
    import zlib

    def text(raw):
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("latin-1")

    def inflate(raw):
        d = zlib.decompressobj()
        out = d.decompress(raw, 16 << 20)
        if d.unconsumed_tail:
            raise ValueError("too large")
        return out
    key, sep, rest = body.partition(b"\0")
    if not sep or not key or len(key) > 79:
        return None
    key = key.decode("latin-1")
    if kind == "tEXt":
        return key, text(rest)
    if kind == "zTXt":
        return (key, text(inflate(rest[1:]))) if rest[:1] == b"\0" else None
    if kind == "iTXt" and len(rest) >= 2:
        packed, method, rest = rest[0], rest[1], rest[2:]
        _lang, s1, rest = rest.partition(b"\0")
        _translated, s2, rest = rest.partition(b"\0")
        if not (s1 and s2) or (packed and method != 0):
            return None
        return key, (inflate(rest) if packed else rest).decode("utf-8", "replace")
    return None


def png_texts(data):
    """The text chunks of PNG data as {key: text}; the first chunk of a key counts. {} for anything that is not a PNG."""
    texts = {}
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return texts
    pos = 8
    while pos + 12 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        if kind in (b"tEXt", b"iTXt", b"zTXt"):
            try:
                found = _png_text_chunk(kind.decode(), data[pos + 8:pos + 8 + length])
            except Exception:                    # a broken or oversized chunk: skipped
                found = None
            if found and found[0] not in texts:
                texts[found[0]] = found[1]
        if kind == b"IEND":
            break
        pos += 12 + length
    return texts


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _graph_settings(graph):
    """Generate's settings from a ComfyUI workflow in API form (an image's "prompt" text): exact for what SMACLE
    Generate builds (build_graph), as far as it goes for a plain text-to-image workflow from elsewhere. Only the fields
    the workflow shows are in the answer; "notes" says what was left out. None without a KSampler."""
    if not isinstance(graph, dict):
        return None
    nodes = {str(k): v for k, v in graph.items() if isinstance(v, dict) and isinstance(v.get("inputs"), dict)}

    def node(link):
        if isinstance(link, list) and len(link) == 2 and _is_num(link[1]):
            return nodes.get(str(link[0]))
        return None

    def find_up(link, test, depth=8):
        seen, todo = set(), [(link, 0)]
        while todo:
            here, d = todo.pop(0)
            n = node(here)
            if n is None or id(n) in seen or d > depth:
                continue
            seen.add(id(n))
            if test(n):
                return n
            todo += [(v, d + 1) for v in n["inputs"].values() if node(v) is not None]
        return None

    samplers = [n for n in nodes.values() if n.get("class_type") in ("KSampler", "KSamplerAdvanced")]
    if not samplers:
        return None
    first = next((n for n in samplers if str((node(n["inputs"].get("latent_image")) or {}).get("class_type", ""))
                  .startswith("Empty")), samplers[0])
    x = first["inputs"]
    out, notes = {}, []
    if _is_num(x.get("steps")):
        out["steps"] = int(x["steps"])
    if _is_num(x.get("cfg")):
        out["cfg"] = float(x["cfg"])
    for key in ("sampler_name", "scheduler"):
        if isinstance(x.get(key), str):
            out["sampler" if key == "sampler_name" else "scheduler"] = x[key]
    seed = x.get("seed", x.get("noise_seed"))
    if _is_num(seed) and seed >= 0:
        out["seed"] = int(seed)
    has_text = lambda n: isinstance(n["inputs"].get("text"), str)
    pos_node = find_up(x.get("positive"), has_text)
    neg_node = find_up(x.get("negative"), has_text)
    if pos_node:
        out["positive"] = pos_node["inputs"]["text"]
    if neg_node:
        out["negative"] = neg_node["inputs"]["text"]
    # model, and the LoRAs on the way to it (the one nearest the checkpoint first, as Generate builds them)
    loras, n, hops = [], node(x.get("model")), 0
    while n and hops < 30:
        i = n["inputs"]
        if n.get("class_type") in ("LoraLoader", "LoraLoaderModelOnly") and isinstance(i.get("lora_name"), str):
            loras.append({"name": i["lora_name"],
                          "weight": float(i["strength_model"]) if _is_num(i.get("strength_model")) else 1.0})
        if isinstance(i.get("ckpt_name"), str):
            out["model"] = i["ckpt_name"]
            break
        if isinstance(i.get("unet_name"), str):
            out["model"] = i["unet_name"]
            break
        n, hops = node(i.get("model")), hops + 1
    if "model" in out:
        out["loras"] = loras[::-1]
    # text encoder and CLIP skip, from the positive prompt's node back to where its CLIP comes from
    n, hops, skip = node((pos_node or {}).get("inputs", {}).get("clip")), 0, None
    while n and hops < 30:
        i = n["inputs"]
        if n.get("class_type") == "CLIPSetLastLayer" and _is_num(i.get("stop_at_clip_layer")) and skip is None:
            skip = -int(i["stop_at_clip_layer"])
        if n.get("class_type") in ("CLIPLoader", "CLIPLoaderGGUF") and isinstance(i.get("clip_name"), str):
            out["text_encoder"] = i["clip_name"]
            if isinstance(i.get("type"), str):
                out["te_type"] = i["type"]
            break
        if isinstance(i.get("ckpt_name"), str):
            out["text_encoder"] = ""             # the checkpoint's own
            skip = skip or 1                     # Generate only adds CLIPSetLastLayer for CLIP skip 2 and up
            break
        n, hops = node(i.get("clip")), hops + 1
    if skip:
        out["clip_skip"] = skip
    # VAE: the decode of this sampler's result (or else the first decode in the workflow)
    decodes = [d for d in nodes.values() if d.get("class_type") == "VAEDecode"]
    decode = next((d for d in decodes if node(d["inputs"].get("samples")) is first), decodes[0] if decodes else None)
    vae = node((decode or {}).get("inputs", {}).get("vae"))
    if vae is not None:
        if isinstance(vae["inputs"].get("vae_name"), str):
            out["vae"] = vae["inputs"]["vae_name"]
        elif isinstance(vae["inputs"].get("ckpt_name"), str):
            out["vae"] = ""                      # the checkpoint's own
    latent = node(x.get("latent_image"))
    if latent is not None and _is_num(latent["inputs"].get("width")) and _is_num(latent["inputs"].get("height")):
        out["width"], out["height"] = int(latent["inputs"]["width"]), int(latent["inputs"]["height"])
        if _is_num(latent["inputs"].get("batch_size")):
            out["batch_size"] = int(latent["inputs"]["batch_size"])
    # 0.82.0: hires fix, the way Generate and Stability Matrix's Inference build it: a later sampler whose latent comes
    # from this one through decode, (model upscale,) scale and encode, or straight from it
    chain = {"VAEEncode": "pixels", "ImageScale": "image", "ImageScaleBy": "image", "ImageUpscaleWithModel": "image",
             "VAEDecode": "samples", "LatentUpscale": "samples", "LatentUpscaleBy": "samples"}

    def hires_of(sampler):
        """(the sampler it samples again, its upscale model, the size it is scaled to, the nodes on the way)."""
        n, model, size, walked = node(sampler["inputs"].get("latent_image")), "", None, []
        for _ in range(10):
            if n is None:
                return None
            if n.get("class_type") in ("KSampler", "KSamplerAdvanced"):
                return n, model, size, walked
            key = chain.get(n.get("class_type"))
            if key is None:
                return None
            walked.append(n)
            i = n["inputs"]
            if size is None and _is_num(i.get("width")) and _is_num(i.get("height")):
                size = (int(i["width"]), int(i["height"]))
            if n.get("class_type") == "ImageUpscaleWithModel":
                loader = node(i.get("upscale_model"))
                if loader is not None and isinstance(loader["inputs"].get("model_name"), str):
                    model = loader["inputs"]["model_name"]
                    walked.append(loader)
            n = node(i.get(key))
        return None
    passes, seen, current, size = [], {id(first)}, first, (out.get("width"), out.get("height"))
    while len(passes) < 2:
        found = next(((s, link) for s in samplers if id(s) not in seen for link in [hires_of(s)]
                      if link and link[0] is current), None)
        if not found:
            break
        later, (_prev, model, new_size, walked) = found
        y = later["inputs"]
        if later.get("class_type") != "KSampler" or not _is_num(y.get("denoise")) or not all(size):
            break
        new_size = new_size or size
        factor = round(round(new_size[0] / size[0] / 0.05) * 0.05, 2)
        passes.append({"upscaler": model, "factor": factor, "denoise": round(float(y["denoise"]), 2),
                       "steps": "" if y.get("steps") == out.get("steps") else y.get("steps"),
                       "cfg": "" if y.get("cfg") == out.get("cfg") else y.get("cfg")})
        seen |= {id(n) for n in [later] + walked}
        current, size = later, new_size
    out["hires_passes"], out["hires"] = len(passes), passes
    if any(id(s) not in seen for s in samplers):
        notes.append("The image's workflow samples more often than SMACLE Generate's hires fix reads (or in another "
                     "way); only what Generate can do was read.")
    up = next((u for u in nodes.values() if u.get("class_type") == "ImageUpscaleWithModel" and id(u) not in seen), None)
    loader = node((up or {}).get("inputs", {}).get("upscale_model"))
    out["upscaler"] = loader["inputs"]["model_name"] if loader and isinstance(
        loader["inputs"].get("model_name"), str) else ""
    other = sorted({str(n.get("class_type")) for n in nodes.values() if id(n) not in seen} - _GRAPH_KNOWN)
    if other:
        notes.append("The image's workflow also used nodes that SMACLE Generate does not have (%s%s): the result can "
                     "differ." % (", ".join(other[:6]), ", ..." if len(other) > 6 else ""))
    out["notes"] = notes
    return out


def _a1111_fields(line):
    """The fields line of A1111-style text ("Steps: 25, Sampler: Euler a, ...") as a dict, read the way Stability
    Matrix reads it: a comma inside quotes or brackets belongs to the value, the first of a key counts
    (GenerationParameters.ParseLine, GenerationParameters.cs 157-295 at 3e85ca6)."""
    fields, stack, key, start = {}, [], None, 0
    closing = {"]": "[", "}": "{", ")": "(", ">": "<"}

    def keep(k, value):
        k = k.strip()
        if k and k not in fields:
            fields[k] = value.strip()
    for i, c in enumerate(line):
        if c == '"':
            if stack and stack[-1] == '"':
                stack.pop()
            else:
                stack.append(c)
        elif c in "[{(<":
            stack.append(c)
        elif c in closing:
            if stack and stack[-1] == closing[c]:
                stack.pop()
        elif c == ":" and key is None and not stack:
            key, start = line[start:i], i + 1
        elif c == "," and not stack:
            if key is not None:
                keep(key, line[start:i])
            key, start = None, i + 1
    if key is not None:
        keep(key, line[start:])
    return fields


def _a1111_settings(text):
    """Settings from A1111-style text (Stability Matrix, A1111, Forge, Civitai): the prompt, "Negative prompt: ...", and
    a line of fields that starts with "Steps:". None when there is no such line."""
    lines = str(text).replace("\r\n", "\n").split("\n")
    at = max((i for i, line in enumerate(lines) if line.startswith("Steps:")), default=None)
    if at is None:
        return None
    head = "\n".join(lines[:at]).strip()
    if head.endswith("Negative prompt:"):
        head += " "
    out, notes = {}, []
    if "Negative prompt: " in head:
        positive, _, negative = head.partition("Negative prompt: ")
        out["negative"] = negative.strip()
    else:
        positive = head
    out["positive"] = positive.strip()
    f = _a1111_fields(lines[at])

    def number(key, field, kind):
        try:
            value = kind(f[key])
        except (KeyError, ValueError):
            return
        out[field] = value
    number("Steps", "steps", int)
    number("CFG scale", "cfg", float)
    number("Seed", "seed", int)
    number("Clip skip", "clip_skip", int)
    size = re.fullmatch(r"(\d+)\s*x\s*(\d+)", f.get("Size", ""))
    if size:
        out["width"], out["height"] = int(size.group(1)), int(size.group(2))
    if f.get("Sampler"):
        out["sampler_text"] = f["Sampler"]
    if f.get("Schedule type"):
        out["schedule_type"] = f["Schedule type"]
    if f.get("Model"):
        out["model"] = f["Model"]
    if f.get("Model hash"):
        out["model_hash"] = f["Model hash"]
    try:
        resources = json.loads(f.get("Civitai resources") or "[]")
    except ValueError:
        resources = []
    for r in resources if isinstance(resources, list) else []:
        if not isinstance(r, dict) or not _is_num(r.get("modelVersionId")):
            continue
        if r.get("type") == "checkpoint":
            out.setdefault("model_version", int(r["modelVersionId"]))
        elif r.get("type") == "lora":
            out.setdefault("loras", []).append({"version": int(r["modelVersionId"]),
                                                "weight": float(r["weight"]) if _is_num(r.get("weight")) else 1.0})
    if f.get("Hires upscale"):                # 0.82.0: A1111's hires fix is one pass of Generate's
        try:
            hp = {"factor": float(f["Hires upscale"]), "denoise": float(f["Denoising strength"]),
                  "steps": int(f.get("Hires steps") or 0) or "", "cfg": "",
                  "upscaler_text": f.get("Hires upscaler") or ""}
            out["hires_passes"], out["hires"] = 1, [hp]
        except (KeyError, ValueError):
            notes.append("The image's hires fix settings could not be read; hires fix was left as it was.")
    if "<lora:" in out["positive"]:
        notes.append("The prompt names LoRAs as <lora:…>. SMACLE does not read those: add the LoRAs under LoRAs "
                     "yourself, and take the tags out of the prompt if you like.")
    out["notes"] = notes
    return out


def _sm_json_settings(text):
    """Settings from Stability Matrix's "parameters-json" (GenerationParameters as JSON, PascalCase; the same values as
    its "parameters" text, but numbers that do not depend on the language set in Stability Matrix)."""
    try:
        p = json.loads(text)
    except ValueError:
        return None
    if not isinstance(p, dict):
        return None
    out = {"notes": []}
    for key, field in (("PositivePrompt", "positive"), ("NegativePrompt", "negative"), ("Sampler", "sampler_text"),
                       ("ModelName", "model"), ("ModelHash", "model_hash")):
        if isinstance(p.get(key), str) and (p[key] or field in ("positive", "negative")):
            out[field] = p[key]
    for key, field, kind in (("Steps", "steps", int), ("CfgScale", "cfg", float), ("Seed", "seed", int),
                             ("Width", "width", int), ("Height", "height", int), ("ModelVersionId", "model_version", int)):
        if _is_num(p.get(key)) and p[key] > 0 or (key == "Seed" and _is_num(p.get(key))):
            out[field] = kind(p[key])
    versions = p.get("ExtraNetworkModelVersionIds")
    if isinstance(versions, list) and versions:
        out["loras"] = [{"version": int(v), "weight": None} for v in versions if _is_num(v)]
    return out


def _sampler_from_text(text, schedule_type, samplers, schedulers):
    """ComfyUI's sampler and scheduler for a sampler name as A1111-style text writes it: Stability Matrix's table first
    ("Euler a"), then the names of this ComfyUI in any spelling ("ER SDE simple" as Stability Matrix writes what is not in
    its table, "er_sde simple"), then Civitai's names (comfy_sampler). (None, None) when unknown."""
    norm = lambda s: re.sub(r"[\s_\-]", "", str(s).lower().replace("++", "pp"))
    sampler = scheduler = None
    if text in SM_SAMPLER_NAMES:
        sampler, scheduler = SM_SAMPLER_NAMES[text]
    else:
        whole = norm(text)
        for sch in sorted(schedulers, key=lambda s: -len(norm(s))):
            if norm(sch) and whole.endswith(norm(sch)):
                hit = next((s for s in samplers if norm(s) == whole[:-len(norm(sch))]), None)
                if hit:
                    sampler, scheduler = hit, sch
                    break
        if sampler is None:
            sampler = next((s for s in samplers if norm(s) == whole), None)
        if sampler is None:
            sampler, scheduler = comfy_sampler(text)
    if schedule_type and norm(schedule_type) not in ("automatic", ""):
        scheduler = next((s for s in schedulers if norm(s) == norm(schedule_type)), scheduler)
    return sampler, scheduler


def a1111_parameters(graph):
    """The A1111-style "parameters" text for an image from SMACLE Generate, from its own workflow, in the form Stability
    Matrix writes and reads (PngDataHelper.cs 111-116 at 3e85ca6). None when the workflow is not one SMACLE can read.
    Never raises: an image is never lost over its settings text."""
    try:
        s = _graph_settings(graph)
        if not s or not all(k in s for k in ("steps", "cfg", "seed", "width", "height")):
            return None
        pair = (s.get("sampler"), s.get("scheduler"))
        sampler = _SM_SAMPLER_BY_COMFY.get(pair) or " ".join(x for x in pair if x)
        line = ["Steps: %d" % s["steps"], "Sampler: %s" % sampler, "CFG scale: %g" % s["cfg"], "Seed: %d" % s["seed"],
                "Size: %dx%d" % (s["width"], s["height"])]
        if s.get("model"):
            line.append("Model: %s" % re.split(r"[\\/]", s["model"])[-1])
        if s.get("clip_skip", 1) > 1:
            line.append("Clip skip: %d" % s["clip_skip"])
        if s.get("hires"):                    # 0.82.0: A1111's own words for hires fix (its first pass)
            hp = s["hires"][0]
            line += ["Denoising strength: %g" % hp["denoise"], "Hires upscale: %g" % hp["factor"],
                     "Hires steps: %d" % (hp["steps"] if hp["steps"] != "" else s["steps"])]
            if hp["upscaler"]:
                line.append("Hires upscaler: %s" % re.sub(r"\.[A-Za-z0-9]+$", "", re.split(r"[\\/]", hp["upscaler"])[-1]))
        return "%s\nNegative prompt: %s\n%s" % (s.get("positive", ""), s.get("negative", ""), ", ".join(line))
    except Exception:
        return None


def with_parameters(data):
    """PNG data from ComfyUI (with its workflow as "prompt") with the "parameters" text added; unchanged when it has
    one already, has no readable workflow, or is not a PNG. Never raises."""
    try:
        texts = png_texts(data)
        if "parameters" in texts or "prompt" not in texts:
            return data
        params = a1111_parameters(json.loads(texts["prompt"]))
        return _png_text(data, [("parameters", params)]) if params else data
    except Exception:
        return data


def _pick(name, choices):
    """The entry of a ComfyUI list that is this file: the same name, else the same file name in another folder (or any
    case), else the same name without its extension (A1111 writes model names so). None when it is not there."""
    if not isinstance(name, str) or not name:
        return None
    if name in choices:
        return name
    base = lambda s: re.split(r"[\\/]", s)[-1].lower()
    stem = lambda s: re.sub(r"\.(safetensors|ckpt|pt|pth|bin|gguf|sft)$", "", base(s))
    return (next((c for c in choices if base(c) == base(name)), None)
            or next((c for c in choices if stem(c) == stem(name)), None))


def _local_names(digest=None, version=None, instance=None):
    """File names this PC already knows for a fingerprint (at least 10 characters of a SHA256, as A1111's "Model hash")
    or a Civitai version: from your model list and the fingerprints SMACLE read on the instance. Nothing is asked
    online."""
    digest = str(digest or "").strip().lower()
    digest = digest if re.fullmatch(r"[0-9a-f]{10,64}", digest) else ""
    names = []
    for m in _models():
        if (digest and str(m.get("sha256") or "").lower().startswith(digest)) or (
                version and str(m.get("version_id")) == str(version)):
            names.append(m.get("filename"))
    if digest and instance:
        names += [path for path, record in _fingerprints(instance).items()
                  if str((record or [""])[0]).lower().startswith(digest)]
    return [n for n in names if isinstance(n, str) and n]


def import_settings(chunks, choices, instance=None):
    """What SMACLE Generate fills in from an image: its text chunks (as the screen read them, base64), matched against
    the lists the screen shows (choices). Answers {"source", "fields", "loras" (None = leave them), "filled", "kept",
    "notes"}. The workflow inside the image counts first, then Stability Matrix's settings, then A1111-style text; each
    fills only what the ones before it did not have. Prints nothing (rule 5)."""
    import base64
    texts = {}
    for c in (chunks if isinstance(chunks, list) else [])[:64]:
        try:
            found = _png_text_chunk(str(c.get("type")), base64.b64decode(str(c.get("data") or ""), validate=True))
        except Exception:
            found = None
        if found and found[0] not in texts:
            texts[found[0]] = found[1]
    lists = {k: [v for v in (choices or {}).get(k) or [] if isinstance(v, str)] if isinstance(choices, dict) else []
             for k in ("checkpoints", "loras", "samplers", "schedulers", "text_encoders", "te_types", "vaes",
                       "upscalers")}
    found = []
    try:
        graph = json.loads(texts["prompt"]) if "prompt" in texts else None
    except ValueError:
        graph = None
    for label, settings in (("the workflow inside the image", _graph_settings(graph)),
                            ("Stability Matrix's settings in the image",
                             _sm_json_settings(texts["parameters-json"]) if "parameters-json" in texts else None),
                            ("the A1111-style settings text in the image",
                             _a1111_settings(texts["parameters"]) if "parameters" in texts else None)):
        if settings:
            found.append((label, settings))
    if not found:
        raise UiError("This image carries no settings SMACLE can read. It was saved without them, or by a program "
                      "that writes them in another way.")
    s, notes = {}, []
    for _label, settings in found:
        for key, value in settings.items():
            if key == "notes":
                notes += [n for n in value if n not in notes]
            else:
                s.setdefault(key, value)
    fields, filled = {}, []
    # the model: by fingerprint or Civitai version first (what this PC knows), then by name
    model = None
    for name in _local_names(s.get("model_hash"), s.get("model_version"), instance):
        model = model or _pick(name, lists["checkpoints"])
    model = model or _pick(s.get("model"), lists["checkpoints"])
    if model:
        fields["model"] = model
    elif s.get("model") or s.get("model_hash") or s.get("model_version"):
        notes.insert(0, "The model %s is not on the instance, so the model was left as it was." % (
            '"%s"' % s["model"] if s.get("model") else "of this image"))
    for key, label in (("positive", "prompt"), ("negative", "negative prompt")):
        if isinstance(s.get(key), str):
            fields[key] = s[key]
            filled.append(label)
    sampler, scheduler = s.get("sampler"), s.get("scheduler")
    if s.get("sampler_text") and not sampler:
        sampler, scheduler2 = _sampler_from_text(s["sampler_text"], s.get("schedule_type"), lists["samplers"],
                                                 lists["schedulers"])
        scheduler = scheduler or scheduler2
        if not sampler:
            notes.append('SMACLE does not know the sampler "%s"; the sampler was left as it was.' % s["sampler_text"])
    for key, value, label in (("sampler", sampler, "sampler"), ("scheduler", scheduler, "scheduler")):
        if value and value in lists[key + "s"]:
            fields[key] = value
        elif value:
            notes.append('The %s "%s" is not on this ComfyUI, so the %s was left as it was.' % (label, value, label))
    if isinstance(s.get("steps"), int) and 1 <= s["steps"] <= 150:
        fields["steps"] = s["steps"]
    if _is_num(s.get("cfg")) and 0 < s["cfg"] <= 30:
        fields["cfg"] = s["cfg"]
    if isinstance(s.get("seed"), int) and 0 <= s["seed"] < 2 ** 64:
        fields["seed"] = s["seed"]
    w, h = s.get("width"), s.get("height")
    if isinstance(w, int) and isinstance(h, int):
        if 64 <= w <= 4096 and 64 <= h <= 4096 and not w % 8 and not h % 8:
            fields["width"], fields["height"] = w, h
        else:
            notes.append("The image's size, %d x %d, does not fit SMACLE Generate (64 to 4096, divisible by 8); the "
                         "size was left as it was." % (w, h))
    if isinstance(s.get("batch_size"), int) and 1 <= s["batch_size"] <= 8:
        fields["batch_size"] = s["batch_size"]
    if s.get("clip_skip") in (1, 2):
        fields["clip_skip"] = s["clip_skip"]
    elif isinstance(s.get("clip_skip"), int):
        notes.append("CLIP skip %d is not offered here; it was left as it was." % s["clip_skip"])
    for key, label, lst in (("text_encoder", "text encoder", "text_encoders"), ("vae", "VAE", "vaes"),
                            ("upscaler", "upscaler", "upscalers")):
        if key not in s:
            continue
        hit = "" if s[key] == "" else _pick(s[key], lists[lst])
        if hit is None:
            notes.append('The %s "%s" is not on the instance; the %s was left as it was.' % (label, s[key], label))
        else:
            fields[key] = hit
            if key == "text_encoder" and hit and s.get("te_type") in lists["te_types"]:
                fields["te_type"] = s["te_type"]
    loras = None
    if isinstance(s.get("loras"), list):
        loras = []
        for lora in s["loras"]:
            hit = _pick(lora.get("name"), lists["loras"])
            for name in ([] if hit else _local_names(version=lora.get("version"))):
                hit = hit or _pick(name, lists["loras"])
            if hit is None:
                notes.append("A LoRA of this image (%s) is not on the instance; add it yourself when it is there." % (
                    '"%s"' % lora["name"] if lora.get("name") else "Civitai version %s" % lora.get("version")))
                continue
            if lora.get("weight") is None:
                notes.append("The image does not say the weight of %s; it was set to 1." % hit)
            loras.append({"name": hit, "weight": 1.0 if lora.get("weight") is None else lora["weight"]})
    if isinstance(s.get("hires_passes"), int) and isinstance(s.get("hires"), list):     # 0.82.0
        hires = []
        for k, hp in enumerate(s["hires"][:2]):
            factor, denoise = hp.get("factor"), hp.get("denoise")
            if not (_is_num(factor) and GEN_HIRES_FACTOR[0] <= factor <= GEN_HIRES_FACTOR[1] and _is_num(denoise)
                    and GEN_HIRES_DENOISE[0] <= denoise <= GEN_HIRES_DENOISE[1]):
                notes.append("The image's hires fix (pass %d: upscale by %s, denoise %s) does not fit SMACLE Generate "
                             "(upscale by %g to %g, denoise %g to %g); hires fix was left as it was."
                             % ((k + 1, factor, denoise) + GEN_HIRES_FACTOR + GEN_HIRES_DENOISE))
                hires = None
                break
            name = str(hp.get("upscaler", hp.get("upscaler_text")) or "")
            upscaler = "" if name.strip().lower() in ("", "none") else _pick(name, lists["upscalers"])
            if upscaler is None:
                upscaler = ""
                notes.append('The hires upscaler "%s" is not on the instance; pass %d enlarges plainly.' % (name, k + 1))
            steps, cfg = hp.get("steps", ""), hp.get("cfg", "")
            hires.append({"upscaler": upscaler, "factor": round(float(factor), 2), "denoise": round(float(denoise), 2),
                          "steps": steps if isinstance(steps, int) and 1 <= steps <= 150 else "",
                          "cfg": cfg if _is_num(cfg) and 0 < cfg <= 30 else ""})
        if hires is not None:
            fields["hires_passes"], fields["hires"] = len(hires), hires
    labels = {"model": "model", "sampler": "sampler", "scheduler": "scheduler", "steps": "steps", "cfg": "CFG",
              "seed": "seed", "width": "size", "batch_size": "batch size", "clip_skip": "CLIP skip",
              "text_encoder": "text encoder", "vae": "VAE", "upscaler": "upscaler", "hires_passes": "hires fix"}
    filled += [label for key, label in labels.items() if key in fields]
    if loras is not None:
        filled.append("LoRAs")
    if not fields and loras is None:
        raise UiError("This image carries settings, but none that SMACLE Generate can use.")
    filled = [label for label in IMPORT_LABELS if label in filled]
    return {"source": found[0][0], "fields": fields, "loras": loras, "filled": filled,
            "kept": [label for label in IMPORT_LABELS if label not in filled], "notes": notes[:12]}


def ui_gen_import(body):
    """SMACLE Generate: the settings of an image the user dropped or chose (its text only; see import_settings)."""
    try:
        return import_settings(body.get("chunks"), body.get("choices"), _tunnel["instance"])
    except UiError:
        raise
    except Exception:                       # never an exception text here: it could quote the image's prompt
        raise UiError("SMACLE could not read the settings in this image.")


# A minimal WebSocket client (standard library only), just enough to listen to ComfyUI.
def _ws_open(port, path):
    import base64, socket
    sock = socket.create_connection(("127.0.0.1", port), timeout=10)
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall(("GET %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                  "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, port, key)).encode())
    head = b""
    while b"\r\n\r\n" not in head:
        chunk = sock.recv(4096)
        if not chunk:
            raise OSError("closed during handshake")
        head += chunk
    head, rest = head.split(b"\r\n\r\n", 1)
    if b" 101 " not in head.split(b"\r\n", 1)[0]:
        raise OSError("ComfyUI refused the live connection")
    sock.settimeout(None)
    return sock, bytearray(rest)


def _ws_frames(sock, buf):
    """Yield (opcode, payload) for every complete message."""
    def need(n):
        while len(buf) < n:
            chunk = sock.recv(65536)
            if not chunk:
                raise OSError("connection closed")
            buf.extend(chunk)
        out = bytes(buf[:n])
        del buf[:n]
        return out
    message, first_op = bytearray(), None
    while True:
        b0, b1 = need(2)
        fin, op, length = b0 & 0x80, b0 & 0x0F, b1 & 0x7F
        if length == 126:
            length = int.from_bytes(need(2), "big")
        elif length == 127:
            length = int.from_bytes(need(8), "big")
        mask = need(4) if b1 & 0x80 else None
        payload = need(length)
        if mask:
            payload = bytes(c ^ mask[i % 4] for i, c in enumerate(payload))
        if op == 8:
            raise OSError("closed by ComfyUI")
        if op == 9:                                   # ping -> pong (client frames are masked)
            m = os.urandom(4)
            sock.sendall(bytes([0x8A, 0x80 | len(payload)]) + m +
                         bytes(c ^ m[i % 4] for i, c in enumerate(payload)))
            continue
        if op == 10:
            continue
        if op != 0:
            first_op, message = op, bytearray()
        message.extend(payload)
        if fin:
            yield first_op, bytes(message)


def _ws_loop():
    while True:
        try:
            sock, buf = _ws_open(TUNNEL_PORT, "/ws?clientId=" + _gen["cid"])
            _gen["ws"] = sock
            for op, payload in _ws_frames(sock, buf):
                if op == 1:
                    try:
                        _on_ws_text(json.loads(payload.decode("utf-8", "replace")))
                    except ValueError:
                        pass
                elif op == 2:
                    _on_ws_binary(payload)
        except Exception:
            pass
        _gen["ws"] = None
        time.sleep(2)                                 # tunnel closed or ComfyUI restarting: retry


def _ensure_ws():
    if _gen["ws_thread"] is None or not _gen["ws_thread"].is_alive():
        _gen["ws_thread"] = threading.Thread(target=_ws_loop, daemon=True)
        _gen["ws_thread"].start()
        for _ in range(20):                           # give it a moment, so the first preview is not missed
            if _gen["ws"] is not None:
                break
            time.sleep(0.1)


def gen_image_file(rel):
    """A result image on this PC, only from inside the outputs folder."""
    root = outputs_folder().resolve()
    path = (root / rel).resolve()
    if root not in path.parents or path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp") or not path.is_file():
        return None
    return path


# ---- Models: download models straight to the instance (the click version of download_models.sh) ----
# Your list lives on this PC (settings.json), so a fresh instance gets your set back in one go.
# Files land in ComfyUI's own models folder on the instance (MODELS_ROOT, COMFY_FOLDERS).
MODEL_CATEGORIES = ["StableDiffusion", "Lora", "Embeddings", "VAE", "ESRGAN", "ControlNet",
                    "TextEncoders", "DiffusionModels", "ClipVision", "LyCORIS"]
CIVITAI_TYPES = {"Checkpoint": "StableDiffusion", "LORA": "Lora", "LoCon": "Lora", "DoRA": "Lora",
                 "TextualInversion": "Embeddings", "VAE": "VAE", "Upscaler": "ESRGAN",
                 "Controlnet": "ControlNet"}
TOKEN_FILES = {"civitai": Path.home() / ".smacle" / "civitai_token.txt",
               "hf": Path.home() / ".smacle" / "hf_token.txt"}
DL_POLL_SECONDS = 10      # progress of a running download; each look is a new SSH connection
DL_DIR = "/workspace/.smacle-downloads"           # progress and exit files of downloads
_dl = {"jobs": {}, "queue": [], "thread": None, "present": {}, "free": None}
_dl_lock = threading.Lock()


def _token(kind):
    try:
        return TOKEN_FILES[kind].read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def ui_save_token(body):
    kind, value = body.get("kind"), (body.get("value") or "").strip()
    if kind not in TOKEN_FILES:
        raise UiError("Unknown token.")
    path = TOKEN_FILES[kind]
    if not value:
        path.unlink(missing_ok=True)
        return "Token removed from this PC."
    if any(c.isspace() for c in value) or len(value) < 10:
        raise UiError("That does not look like a token. Copy it again and paste only the token.")
    write_private(path, value)
    return "Token saved on this PC (never in the project folder, never in the log)."


def _web(url, method="GET", token="", follow=True):
    """A request from this PC to Civitai / Hugging Face. Returns (status, headers, body)."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    handlers = [_SameHostAuth()] if follow else [NoRedirect()]
    req = urllib.request.Request(url, method=method)
    req.add_header("User-Agent", "smacle/" + VERSION)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.build_opener(*handlers).open(req, timeout=30) as resp:
            return resp.status, resp.headers, resp.read() if method == "GET" else b""
    except urllib.error.HTTPError as err:
        return err.code, err.headers, b""
    except urllib.error.URLError as err:
        raise UiError("Could not reach %s: %s" % (urllib.parse.urlparse(url).netloc, err.reason))


def _head_size(url, token=""):
    """Size and file name of a download without downloading it (follows redirects by hand)."""
    for _ in range(6):
        code, headers, _body = _web(url, "HEAD", token, follow=False)
        size = headers.get("X-Linked-Size") or headers.get("Content-Length") if headers else None
        name = None
        disp = headers.get("Content-Disposition", "") if headers else ""
        if "filename=" in disp:
            name = disp.split("filename=")[-1].strip().strip('"').split(";")[0].strip('"')
        if code in (301, 302, 303, 307, 308) and headers.get("Location"):
            if headers.get("X-Linked-Size"):
                return int(headers["X-Linked-Size"]), name
            url = urllib.parse.urljoin(url, headers["Location"])
            token = ""                                 # never send a token to another host
            continue
        if code == 401 or code == 403:
            raise UiError("Access denied (%d). This model probably needs a token; set it under Tokens." % code)
        if code >= 400:
            raise UiError("The link does not work (HTTP %d)." % code)
        return (int(size) if size and str(size).isdigit() else 0), name
    return 0, None


def _is_site(host, sites):
    """True when host is exactly one of these sites or a subdomain of one. Never "contains": a host such as
    civitai.example.org must not be taken for Civitai, because your API key is sent to the site."""
    host = (host or "").lower().rstrip(".")
    return any(host == site or host.endswith("." + site) for site in sites)


def _safe_filename(name, fallback="model.safetensors"):
    """A file name (sub-folders allowed) that stays inside its models folder: no "..", no absolute path,
    no control characters. Names come from websites, links and imported lists, so they are not trusted."""
    name = "".join(ch for ch in str(name or "") if ch >= " " and ch != "\x7f").replace("\\", "/")
    parts = [part.strip() for part in name.split("/")]
    parts = [part for part in parts if part and part not in (".", "..")]
    if parts and parts[-1].startswith("-"):
        parts[-1] = "_" + parts[-1][1:]
    return "/".join(parts) or fallback


def resolve_model(link):
    """Turn a pasted link into a model entry: name, download url, SM folder, file name, size."""
    link = (link or "").strip()
    if not link:
        raise UiError("Paste a link first.")
    parsed = urllib.parse.urlparse(link if "://" in link else "https://" + link)
    host = (parsed.hostname or "").lower()
    if not link.isdigit() and (parsed.scheme != "https" or not host):
        raise UiError("Use a link that starts with https://")
    entry = {"id": secrets.token_hex(6), "link": link, "selected": True}
    civitai = _is_site(host, CIVITAI_SITES)
    if link.isdigit() or civitai:
        query = urllib.parse.parse_qs(parsed.query)
        parts = [p for p in parsed.path.split("/") if p]
        # civitai.com, or another Civitai domain (e.g. civitai.red): keep using the one in the link
        base = "https://" + (host if civitai else civitai_site())
        version = link if link.isdigit() else (query.get("modelVersionId") or [None])[0]
        if not version and "download" in parts and parts[-1].isdigit():
            version = parts[-1]
        if not version and "models" in parts:
            idx = parts.index("models")
            if idx + 1 < len(parts) and parts[idx + 1].isdigit():
                code, _h, body = _web(base + "/api/v1/models/%s" % parts[idx + 1], token=_token("civitai"))
                if code != 200:
                    raise UiError("Civitai does not know this model (HTTP %d)." % code)
                versions = json.loads(body).get("modelVersions") or []
                if not versions:
                    raise UiError("This Civitai model has no downloadable version.")
                version = str(versions[0]["id"])
        if not version:
            raise UiError("Could not find a model in that Civitai link. Open the model page and copy its address.")
        code, _h, body = _web(base + "/api/v1/model-versions/%s" % version, token=_token("civitai"))
        if code != 200:
            raise UiError("Civitai does not know version %s (HTTP %d)." % (version, code))
        info = json.loads(body)
        files = info.get("files") or []
        file_id = (query.get("fileId") or [None])[0]       # a specific file of this version (e.g. fp16)
        main = next((f for f in files if file_id and str(f.get("id")) == file_id), None) or \
            next((f for f in files if f.get("primary")), files[0] if files else {})
        model = info.get("model") or {}
        entry.update(model_id=info.get("modelId"), version_id=int(version), base=info.get("baseModel"), early=_is_early(info),
                     triggers=[w.strip() for w in (info.get("trainedWords") or []) if w and w.strip()],
                     source="civitai", url=base + "/api/download/models/%s%s" % (version, "?fileId=" + file_id if file_id else ""),
                     name="%s - %s" % (model.get("name") or "Civitai model", info.get("name") or version),
                     category=CIVITAI_TYPES.get(model.get("type"), "StableDiffusion"),
                     filename=_safe_filename(main.get("name"), "civitai_%s.safetensors" % version),
                     size=int(float(main.get("sizeKB") or 0) * 1024),
                     sha256=(((main.get("hashes") or {}).get("SHA256")) or "").lower() or None)
        return entry
    if _is_site(host, ["huggingface.co"]):
        url = link.replace("/blob/", "/resolve/")
        if "/resolve/" not in url:
            raise UiError("Use the link of the file itself (it contains /blob/ or /resolve/), not of the repository.")
        source = "hf"
    else:
        url, source = link if "://" in link else "https://" + link, "web"
    size, name = _head_size(url, _token("hf") if source == "hf" else "")
    filename = _safe_filename((name or urllib.parse.unquote(urllib.parse.urlparse(url).path.rsplit("/", 1)[-1])).replace("\\", "/").rsplit("/", 1)[-1])
    low = filename.lower()
    # 0.78.0: a CLIP Vision model (Stability Matrix's image-to-video asks for one with Wan), by its name or its folder
    vision = any(w in s for w in ("clip_vision", "clipvision", "clip-vision") for s in (low, url.lower()))
    # 0.85.0: a text encoder by its name; a .safetensors is checked again after the download (place_model), a .gguf not
    te = any(w in low for w in ("text_encoder", "textencoder", "text-encoder", "qwen3", "qwen_3", "umt5", "t5xxl", "t5-xxl"))
    category = ("ClipVision" if vision else "Lora" if "lora" in low else "VAE" if "vae" in low else
                "ESRGAN" if ("esrgan" in low or low.startswith(("2x", "4x"))) else "TextEncoders" if te else "StableDiffusion")
    entry.update(source=source, url=url, name=filename, category=category, filename=filename, size=size)
    return entry


def _models():
    return load_settings().get("models", [])


def _change_models(change):
    """Change the model list safely: change(models) gets the list as it is on disk right now,
    changes it in place (no network or SSH inside!) and the result is saved. Returns change's answer."""
    with changing_settings() as settings:
        models = settings.setdefault("models", [])
        return change(models)


def _same_download(m):
    """What a list entry downloads, the same for every Civitai site: civitai.com, .green and .red serve the
    same files, so the same version (and file) through another site is the same model."""
    if m.get("source") == "civitai":
        parsed = urllib.parse.urlparse(m.get("url") or "")
        return ("civitai", parsed.path, parsed.query)
    parsed = urllib.parse.urlparse(m.get("url") or "")
    host = (parsed.hostname or "").lower()
    if host == "huggingface.co" or host.endswith(".huggingface.co"):
        # 0.89.2 (the author: the same text encoder twice in the list): Hugging Face's own download button adds
        # "?download=true", and a page link has /blob/ where a download has /resolve/; neither changes the file
        return ("hf", parsed.path.replace("/blob/", "/resolve/", 1))
    return ("url", m.get("url"))


def _append_new(models, entry):
    """Add entry unless the same download is already listed; True when added."""
    key = _same_download(entry)
    if any(_same_download(m) == key for m in models):
        return False
    models.append(entry)
    return True


def _drop_twins():
    """Once at start: entries that are the same download twice (added through two Civitai sites before
    0.47.0). The first one stays; a twin's tick mark is kept on it."""
    def change(models):
        seen, dropped = {}, []
        for m in list(models):
            key = _same_download(m)
            if key in seen:
                if m.get("selected"):
                    seen[key]["selected"] = True
                models.remove(m)
                dropped.append(m.get("filename") or m.get("name") or "?")
            else:
                seen[key] = m
        return dropped
    dropped = _change_models(change)
    if dropped:
        print("Models: removed %d double entr%s from your list (the same download through another form of its link): %s."
              % (len(dropped), "y" if len(dropped) == 1 else "ies", ", ".join(dropped)))


def _version_of(m):
    """The Civitai version number of a list entry (0 when unknown)."""
    if m.get("version_id"):
        return int(m["version_id"])
    found = re.search(r"/models/(\d+)", m.get("url") or "")
    return int(found.group(1)) if found else 0


MAX_LINKS_AT_ONCE = 20


def ui_models_add(body):
    """One link, or several pasted at once (0.89.1, the author: three links in one go gave "URL can't contain control
    characters"): separated by spaces or new lines, each added in turn."""
    links = str(body.get("link") or "").split()
    if len(links) > 1:
        if len(links) > MAX_LINKS_AT_ONCE:
            raise UiError("That is %d links; add at most %d at a time." % (len(links), MAX_LINKS_AT_ONCE))
        said = []
        for link in links:
            try:
                said.append(_models_add_one(link))
            except UiError as err:
                said.append("%s: %s" % (link[:80], err))
        return " · ".join(said)
    return _models_add_one(links[0] if links else "")


def _models_add_one(link):
    entry = resolve_model(link)
    if not _change_models(lambda models: _append_new(models, entry)):
        return "This model is already in your list."
    print("Models: added %s (%s, %.2f GB) to the list." % (entry["filename"], entry["category"], entry["size"] / 1e9))
    if entry.get("early"):
        return ("Added: %s. Note: this version is in Early Access on Civitai (paid downloads for now); "
                "when the download is refused, SMACLE offers the newest free version." % entry["name"])
    return "Added: %s" % entry["name"]


SCRIPT_DIRS = {"CHECKPOINTS_DIR": "StableDiffusion", "TEXT_ENCODERS_DIR": "TextEncoders", "UPSCALERS_DIR": "ESRGAN",
               "VAE_DIR": "VAE", "LORA_DIR": "Lora", "LORAS_DIR": "Lora", "EMBEDDINGS_DIR": "Embeddings",
               "CONTROLNET_DIR": "ControlNet", "DIFFUSION_MODELS_DIR": "DiffusionModels"}


def _import_lines(text):
    """(identifier, category, filename) from any of: a models.conf list, a download-models.sh
    (download_civitai_url / download_hf lines), or just text with Civitai / Hugging Face links."""
    text = text.replace("\r\n", "\n").replace("\\\n", " ")  # Windows line ends; join shell line continuations
    found = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.count("|") >= 3 and "://" not in line.split("|")[0]:
            source, ident, category, filename = [p.strip() for p in line.split("|")[:4]]
            found.append((ident, category, filename))
            continue
        call = re.match(r'download_\w+\s+"\$\{?(\w+)\}?"\s+"([^"]+)"(?:\s+"([^"]+)")?', line)
        if call:
            found.append((call.group(2), SCRIPT_DIRS.get(call.group(1), ""), call.group(3) or ""))
            continue
        for url in re.findall(r'https?://(?:[\w.-]*civitai\.\w+|huggingface\.co)/[^\s"\'<>]+', line):
            found.append((url, "", ""))
    seen, unique = set(), []
    for item in found:
        if item[0] not in seen:
            seen.add(item[0])
            unique.append(item)
    return unique


def ui_models_import(body):
    """Import from a models.conf list, the old download script, or text with links."""
    added, problems = 0, []
    text = body.get("text") or ""
    items = _import_lines(text)
    print("Models: import of a list (%d characters): %d model link(s) found." % (len(text), len(items)))
    if not items:
        raise UiError("No models found in that text. Choose the file again, or paste lines with Civitai or Hugging Face links.")
    for ident, category, filename in items:
        try:
            entry = resolve_model(ident)
        except UiError as err:
            problems.append("%s: %s" % (filename, err))
            continue
        if category in MODEL_CATEGORIES:
            entry["category"] = category
        if filename:
            entry["filename"] = _safe_filename(filename)
        if _change_models(lambda models, e=entry: _append_new(models, e)):
            added += 1
    print("Models: imported %d model(s) from a list.%s" % (added, (" Problems: " + "; ".join(problems)) if problems else ""))
    return "%d model(s) imported.%s" % (added, (" Problems: " + "; ".join(problems)) if problems else "")


def ui_models_update(body):
    before = next((dict(x) for x in _models() if x["id"] == body.get("id")), None)

    def change(models):
        for m in models:
            if m["id"] == body.get("id"):
                if body.get("category") in MODEL_CATEGORIES:
                    m["category"] = body["category"]
                if "selected" in body:
                    m["selected"] = bool(body["selected"])
    _change_models(change)
    if before and body.get("category") in MODEL_CATEGORIES and body["category"] != before.get("category"):
        return move_on_instance(before, body["category"])
    return None


def move_on_instance(m, category):
    """A type changed in the list: when the file is on the instance, move it to that type's folder too (seen on
    19 November 2026: only the list changed, the file stayed where it was)."""
    try:
        iid = _model_target()
        if not iid:
            return None
        here, there = _remote_path(m), _remote_path(dict(m, category=category))
        if here == there:
            return None
        code, out = run_remote(iid, "[ -f %s ] || { echo ABSENT; exit 0; }; mkdir -p %s && mv -n %s %s && echo MOVED"
                               % (shlex.quote(here), shlex.quote(there.rsplit("/", 1)[0]), shlex.quote(here),
                                  shlex.quote(there)), timeout=60)
    except (Exception, SystemExit):
        return None
    if "MOVED" in out:
        print("Models: %s moved to %s on instance %s (type changed in the list)." % (m["filename"], model_folder(category), iid))
        return "Moved to %s on the instance as well. Press Refresh (↻) in SMACLE Generate to see it there." % model_folder(category)
    return None


def ui_models_updates():
    """Ask Civitai, per model in the list, whether a newer version exists."""
    snapshot, found, checked = _models(), 0, 0
    known_versions = {_version_of(x) for x in snapshot}
    results = {}                              # model id -> what Civitai said; applied at the end
    token = _token("civitai")
    for m in snapshot:
        version = _version_of(m)
        if m.get("source") != "civitai" or not version:
            continue
        base = "https://" + (urllib.parse.urlparse(m["url"]).netloc or "civitai.com")
        result = results.setdefault(m["id"], {})
        model_id = m.get("model_id")
        if not model_id:
            code, _h, raw = _web(base + "/api/v1/model-versions/%s" % version, token=token)
            if code != 200:
                continue
            model_id = json.loads(raw).get("modelId")
            result.update(model_id=model_id, version_id=version)
        code, _h, raw = _web(base + "/api/v1/models/%s" % model_id, token=token)
        if code != 200:
            continue
        checked += 1
        versions = json.loads(raw).get("modelVersions") or []
        newest = versions[0] if versions else None
        if newest and newest.get("id") and int(newest["id"]) != version and int(newest["id"]) not in known_versions:
            result["update"] = {"version_id": newest["id"], "name": newest.get("name") or str(newest["id"]),
                                "link": base + "/models/%s?modelVersionId=%s" % (model_id, newest["id"])}
            found += 1
        else:
            result["update"] = None

    def apply(models):
        for m in models:
            result = results.get(m["id"]) or {}
            m.update({k: v for k, v in result.items() if k != "update"})
            if result.get("update"):
                m["update"] = result["update"]
            elif "update" in result:
                m.pop("update", None)
    _change_models(apply)
    print("Models: checked %d Civitai model(s) for updates, %d newer version(s) found." % (checked, found))
    return ("%d newer version(s) found; see the list." % found) if found else \
        "Checked %d Civitai model(s): all are the newest version." % checked


def ui_models_take_update(body):
    """Add the newer version to the list (ticked, same folder); the old one stays, unticked."""
    listed = next((m for m in _models() if m["id"] == body.get("id") and m.get("update")), None)
    if not listed:
        raise UiError("No update for this model.")
    new = resolve_model(listed["update"]["link"])

    def apply(models):
        old = next((m for m in models if m["id"] == listed["id"]), None)
        if old is not None:
            new["category"] = old["category"]
            old["selected"] = False
            old.pop("update", None)
            models.insert(models.index(old) + 1, new)
        return old
    old = _change_models(apply)
    if old is None:
        raise UiError("That model is no longer in your list.")
    print("Models: added the newer version %s next to %s." % (new["filename"], old["filename"]))
    return "Newer version added and ticked: %s. The old one stays in your list (unticked)." % new["filename"]


def models_export_text():
    """Your list in models.conf format (source|link|folder|file name), ready to import again."""
    lines = ["# SMACLE model list, exported %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
             "# Import it under Models > Import models: your exported list, your old download script, or links.",
             "# Lines starting with # are ignored. Format: source|link|folder|file name", ""]
    for m in _models():
        if not m.get("selected", True):
            lines.append("# (not ticked)")
        lines.append("%s|%s|%s|%s" % (m.get("source", "web"), m.get("link") or m["url"], m["category"], m["filename"]))
    return "\n".join(lines) + "\n"


MODEL_EXTENSIONS = ("safetensors", "ckpt", "pt", "pth", "bin", "gguf", "sft")


def ui_models_inventory(body):
    """All model files on the instance, matched against your list (for the check before deleting)."""
    iid = str(body.get("id"))
    names = " -o ".join("-iname '*.%s'" % e for e in MODEL_EXTENSIONS)
    code, out = guarded(run_remote, iid, "cd %s 2>/dev/null && find . -type f \\( %s \\) -printf '%%s\\t%%P\\n' 2>/dev/null; true"
                        % (shlex.quote(MODELS_ROOT), names))
    files = []
    for line in out.splitlines():
        if "\t" not in line or "/" not in line:
            continue
        size, rel = line.split("\t", 1)
        folder, filename = rel.split("/", 1)
        if size.isdigit():
            files.append({"category": category_of_folder(folder), "folder": folder, "filename": filename,
                          "size": int(size)})
    listed = {(model_folder(m["category"]), m["filename"]): m for m in _models()}
    known, unknown = [], []
    for f in files:
        m = listed.get((f["folder"], f["filename"]))
        (known if m else unknown).append(dict(f, id=m["id"], name=m["name"], selected=m.get("selected", True)) if m else f)
    return {"known": known, "unknown": unknown}


def ui_models_keep(body):
    """Tick or untick models for the next instance."""
    keep, ids = set(body.get("keep") or []), set(body.get("ids") or [])

    def change(models):
        for m in models:
            if m["id"] in ids:
                m["selected"] = m["id"] in keep
    _change_models(change)
    return None


def ui_models_adopt(body):
    """Files on the instance that are not in your list: fingerprint them (SHA256) and ask Civitai
    what they are; found ones are added to your list (ticked), so a new instance gets them too."""
    iid = str(body.get("id"))
    wanted = body.get("files") or []
    if not wanted:
        return {"added": [], "unknown": []}
    root = MODELS_ROOT
    where = lambda f: "%s/%s/%s" % (root, f.get("folder") or model_folder(f["category"]), f["filename"])
    paths = " ".join(shlex.quote(where(f)) for f in wanted)
    code, out = guarded(run_remote, iid, "sha256sum %s 2>/dev/null; true" % paths)
    digests = {}
    for line in out.splitlines():
        if len(line) > 66 and line[64:66] == "  ":
            digests[line[66:].strip()] = line[:64]
    entries, unknown = [], []
    for f in wanted:
        digest = digests.get(where(f))
        info = None
        if digest:
            code, raw = _by_hash(digest)
            if code == 200:
                info = json.loads(raw)
        if not info or not info.get("id"):
            unknown.append(f["filename"])
            continue
        entry = {"id": secrets.token_hex(6), "link": "https://%s/models/%s?modelVersionId=%s" % (civitai_site(), info.get("modelId"), info["id"]),
                 "selected": True, "source": "civitai", "url": "https://%s/api/download/models/%s" % (civitai_site(), info["id"]),
                 "name": "%s - %s" % ((info.get("model") or {}).get("name") or "?", info.get("name") or ""),
                 "category": f["category"], "filename": f["filename"], "size": f["size"],
                 "model_id": info.get("modelId"), "version_id": info["id"], "base": info.get("baseModel"),
                 "sha256": digest}
        entries.append(entry)
    added = _change_models(lambda models: [e["filename"] for e in entries if _append_new(models, e)])
    print("Models: before deleting instance %s, added %d file(s) found on Civitai to the list; %d not found."
          % (iid, len(added), len(unknown)))
    return {"added": added, "unknown": unknown}


_last_removed = {"model": None, "index": 0}   # one step of undo for the remove button, until SMACLE stops


def ui_models_remove(body):
    def change(models):
        for i, m in enumerate(models):
            if m["id"] == body.get("id"):
                _last_removed.update(model=dict(m), index=i)
        models[:] = [m for m in models if m["id"] != body.get("id")]
    _change_models(change)
    return "Removed from your list (files on the instance are not touched)."


def ui_models_undo_remove():
    """Put the last removed model back where it was (once)."""
    m = _last_removed["model"]
    if not m:
        raise UiError("There is nothing to undo.")

    def change(models):
        if not any(x["id"] == m["id"] for x in models):
            models.insert(min(_last_removed["index"], len(models)), m)
    _change_models(change)
    _last_removed["model"] = None
    return "%s is back in your list." % (m.get("name") or m.get("filename") or "The model")


def ui_models_select_all(body):
    """Untick every model, or tick the ones the screen names: those not on the instance yet. Ticking leaves the other
    models as they are: a model on the instance keeps its hidden tick (0.66.0; until 0.76.1 Select all removed it).
    Unticking with "ids" (0.79.0: a search in the list is on) unticks only those."""
    on = bool(body.get("selected"))
    ids = set(body.get("ids") or [])
    only = "ids" in body

    def change(models):
        for m in models:
            if not on and (not only or m["id"] in ids):
                m["selected"] = False
            elif on and m["id"] in ids:
                m["selected"] = True
    _change_models(change)


# Sets of models (0.76.0, the author's wish, 28 November 2026): the ticked models saved under a name, ticked again
# with one click. One set can be ticked by itself on a new instance; downloading stays the user's own click.
# Settings: "model_sets" = [{"name", "ids"}], "standard_set" = the name of that one set, or "".
MODEL_SET_NAME_MAX = 40


def _set_name(body):
    name = " ".join(str(body.get("name") or "").split())
    if not name:
        raise UiError("Give the set a name first.")
    if len(name) > MODEL_SET_NAME_MAX:
        raise UiError("A set's name can be at most %d characters." % MODEL_SET_NAME_MAX)
    return name


def _model_sets_state(settings, models):
    listed = {m["id"] for m in models}
    standard = settings.get("standard_set") or ""
    out = []
    for s in settings.get("model_sets") or []:
        ids = [i for i in s["ids"] if i in listed]
        out.append({"name": s["name"], "count": len(ids), "ids": ids, "standard": s["name"] == standard})
    return out


def _on_instance_ids():
    """The models of your list that are on the instance the list is about (as the screen shows them)."""
    try:
        iid = _model_target()
    except UiError:
        iid = None
    if not iid:
        return set()
    with _dl_lock:
        return set(_dl["present"].get(iid, set())) | {j["id"] for j in _dl["jobs"].values()
                                                      if j.get("instance") == iid and j.get("status") == "done"}


def ui_models_set_save(body):
    """Save a set (a set with the same name is replaced). Without "ids": the ticked models and every model of the
    list that is on the instance now; their tick boxes are greyed out, so they could not be ticked (0.76.1, the
    author's choice). With "ids": exactly those models, when a set is changed afterwards. The first set becomes the
    one that is ticked by itself on a new instance."""
    name = _set_name(body)
    here = set() if "ids" in body else _on_instance_ids()
    with changing_settings() as settings:
        models = settings.get("models") or []
        if "ids" in body:
            wanted = set(body.get("ids") or [])
            ids = [m["id"] for m in models if m["id"] in wanted]
            if not ids:
                raise UiError("Tick at least one model for the set.")
        else:
            ids = [m["id"] for m in models if m.get("selected") or m["id"] in here]
            if not ids:
                raise UiError("Tick the models for the set first.")
        sets = [s for s in settings.get("model_sets") or [] if s["name"] != name]
        settings["model_sets"] = sets + [{"name": name, "ids": ids}]
        made_standard = not settings.get("standard_set")
        if made_standard:
            settings["standard_set"] = name
    on_inst = len([i for i in ids if i in here])
    return 'Set "%s" saved: %d model%s%s.%s' % (
        name, len(ids), "" if len(ids) == 1 else "s",
        " (%d ticked, %d on the instance)" % (len(ids) - on_inst, on_inst) if on_inst else "",
        " It is your default set for new instances." if made_standard else "")


def _tick_set(settings, name):
    """Tick exactly the models of a set (inside changing_settings). Returns (ticked, gone from the list)."""
    found = next((s for s in settings.get("model_sets") or [] if s["name"] == name), None)
    if found is None:
        raise UiError('There is no set "%s" (any more).' % name)
    ids, models = set(found["ids"]), settings.setdefault("models", [])
    for m in models:
        m["selected"] = m["id"] in ids
    ticked = sum(1 for m in models if m["id"] in ids)
    return ticked, len(ids) - ticked


def ui_models_set_apply(body):
    name = _set_name(body)
    with changing_settings() as settings:
        ticked, gone = _tick_set(settings, name)
    return ('Set "%s" ticked: %d model%s. Press "Download selected to instance" to get the ones not there yet.%s'
            % (name, ticked, "" if ticked == 1 else "s",
               " %d model%s of this set %s no longer in your list." % (gone, "" if gone == 1 else "s",
                                                                       "is" if gone == 1 else "are") if gone else ""))


def ui_models_set_delete(body):
    name = _set_name(body)
    with changing_settings() as settings:
        settings["model_sets"] = [s for s in settings.get("model_sets") or [] if s["name"] != name]
        if settings.get("standard_set") == name:
            settings["standard_set"] = ""
    return 'Set "%s" deleted. Your models and ticks stay as they are.' % name


def ui_models_set_standard(body):
    """Choose the set that is ticked by itself on a new instance (one at a time), or none. Choosing another set takes
    it away from the set that had it; the message says which (0.77.4: without that, the author's video showed it
    looking as if the tick was not kept)."""
    name = _set_name(body)
    on = bool(body.get("on"))
    with changing_settings() as settings:
        if not any(s["name"] == name for s in settings.get("model_sets") or []):
            raise UiError('There is no set "%s" (any more).' % name)
        before = settings.get("standard_set") or ""
        if on:
            settings["standard_set"] = name
        elif before == name:
            settings["standard_set"] = ""
    if not on:
        return "There is no default set for new instances now."
    return '"%s" is now the default set for new instances%s.' % (
        name, ', instead of "%s"' % before if before and before != name else "")


def _model_target():
    """The instance downloads go to: the tunnel's instance, else the only running one with SSH."""
    if _tunnel["instance"]:
        return _tunnel["instance"]
    running = [i for i in guarded(get_instances) if is_running(i) and ssh_address(i)]
    return str(running[0]["id"]) if len(running) == 1 else None


def _remote_path(m):
    """Where a model from your list goes on the instance."""
    return "%s/%s/%s" % (MODELS_ROOT, model_folder(m.get("category")),
                         _safe_filename(m.get("filename")))


def ui_models_check():
    """Which models are on the instance, and how much disk is free there (one SSH call)."""
    iid = _model_target()
    if not iid:
        raise UiError("Start an instance first (or open its tunnel, when several are running).")
    models = _models()
    checks = "".join("[ -s %s ] && echo HAVE%s; " % (shlex.quote(_remote_path(m)), m["id"]) for m in models)
    code, out = guarded(run_remote, iid, checks + "echo FREE$(df -B1 --output=avail /workspace | tail -1)")
    if code != 0 and "FREE" not in out:
        raise UiError("Could not look at the instance. Is it running?")
    with _dl_lock:
        _dl["present"] = {iid: {line[4:].strip() for line in out.splitlines() if line.startswith("HAVE")}}
        free = [line[4:].strip() for line in out.splitlines() if line.startswith("FREE")]
        _dl["free"] = int(free[0]) if free and free[0].isdigit() else None
    return None


def model_page(m):
    """The web page of a model, to check that it is the right one."""
    if m.get("source") == "civitai":
        base = "https://" + (urllib.parse.urlparse(m["url"]).netloc or "civitai.com")
        if m.get("model_id"):
            return base + "/models/%s?modelVersionId=%s" % (m["model_id"], m.get("version_id") or "")
        return None
    if m.get("source") == "hf":
        return m["url"].replace("/resolve/", "/blob/")
    return m.get("url")


_ids_filling = {"busy": False, "tried": set()}   # tried: asked once this session (also when Civitai said no)


def _needs_ids(m):
    return (m.get("source") == "civitai" and m["id"] not in _ids_filling["tried"]
            and (not m.get("model_id") or "base" not in m or "triggers" not in m))


def _fill_model_ids():
    """Older Civitai entries do not know their model id, base model or trigger words yet; look each
    one up once per session, in the background (a removed model is not asked again and again)."""
    try:
        found = {}
        for m in [m for m in _models() if _needs_ids(m)]:
            _ids_filling["tried"].add(m["id"])
            version = _version_of(m)
            if not version:
                continue
            base = "https://" + (urllib.parse.urlparse(m["url"]).netloc or "civitai.com")
            try:
                code, _h, raw = _web(base + "/api/v1/model-versions/%s" % version, token=_token("civitai"))
                info = json.loads(raw) if code == 200 else None
            except (UiError, ValueError):
                info = None
            if info:
                found[m["id"]] = {"model_id": info.get("modelId"), "version_id": version, "base": info.get("baseModel"),
                                  "triggers": [w.strip() for w in (info.get("trainedWords") or []) if w and w.strip()]}
        if found:
            def apply(models):
                for m in models:
                    m.update(found.get(m["id"]) or {})
            _change_models(apply)
    except Exception as err:
        print("Models: looking up model pages failed: %s" % err)
    finally:
        _ids_filling["busy"] = False


def _first_look(iid):
    """True while the model list is shown for an instance SMACLE has not worked with before (0.75.1), until the main
    screen has switched its Show filter to "not on the instance" and says so (ui_models_seen). Only the main screen
    does that, so Generate asking for the list first changes nothing. The first time this runs (no list kept yet),
    the instance at hand and every instance SMACLE has had an SSH connection to (a known_hosts file) count as known."""
    if not iid:
        return False
    seen = load_settings().get("instances_seen")
    if seen is not None:
        return iid not in seen
    with changing_settings() as settings:
        if settings.get("instances_seen") is None:
            known = {p.name[len("known_hosts_"):] for p in SSH_KEY.parent.glob("known_hosts_*")}
            settings["instances_seen"] = sorted(known | {iid})
    return False


def ui_models_seen(b):
    """The main screen has shown the new instance's list with "not on the instance": remember the instance, and
    tick the set chosen for new instances, if there is one (0.76.0). Nothing is downloaded by itself."""
    iid = str(b.get("instance") or "")
    if not iid or iid != _model_target():
        return None
    standard = None
    with changing_settings() as settings:
        seen = settings.get("instances_seen") or []
        if iid in seen:
            return None
        settings["instances_seen"] = (seen + [iid])[-50:]
        name = settings.get("standard_set")
        if name and any(s["name"] == name for s in settings.get("model_sets") or []):
            standard = (name,) + _tick_set(settings, name)
    text = "New instance: the list now shows only the models that are not on it yet."
    if standard:
        text += (' Your default set "%s" is ticked (%d model%s). Press "Download selected to instance" when you are ready.'
                 % (standard[0], standard[1], "" if standard[1] == 1 else "s"))
    return text


def ui_models_state():
    if not _ids_filling["busy"] and any(_needs_ids(m) for m in _models()):
        _ids_filling["busy"] = True
        threading.Thread(target=_fill_model_ids, daemon=True).start()
    iid = None
    try:
        iid = _model_target()
    except UiError:
        pass
    inst = None
    if iid:
        inst = next((i for i in guarded(get_instances) if str(i.get("id")) == iid), None)
    first_look = _first_look(iid)
    with _dl_lock:
        present = _dl["present"].get(iid, set()) if iid else set()
        rows = []
        for m in _models():
            job = _dl["jobs"].get(m["id"])
            status = ("present" if m["id"] in present else "-")
            if job and job["instance"] == iid and job["status"] not in ("done", "cancelled"):
                status = job["status"]
            note = None
            if job and job["status"] in ("queued", "downloading"):
                if job.get("retry_at"):
                    note = "%s Trying again in %d s." % (job.get("note") or "", max(0, job["retry_at"] - time.time()))
                elif job.get("quiet_since"):
                    note = ("No answer from the instance for %d s; the download itself goes on there."
                            % (time.time() - job["quiet_since"]))
            rows.append(dict(m, status=status, page=model_page(m), alts=(job or {}).get("alts"), stopping=bool(job and job.get("cancel")),
                             checking=bool(job and job.get("checking")), speed=(job or {}).get("speed"), done=job["done"] if job else 0,
                             note=note, retry_in=int(max(0, job["retry_at"] - time.time())) if job and job.get("retry_at") else None,
                             error=job.get("error") if job else None,
                             starting=int(time.time() - job["starting"]) if job and job.get("starting") and job["status"] == "queued" else None))
        return {"tokens": {k: bool(_token(k)) for k in TOKEN_FILES}, "models": rows, "instance": iid,
                "first_look": first_look, "sets": _model_sets_state(load_settings(), _models()),
                "categories": MODEL_CATEGORIES, "free": _dl["free"],
                "storage_cost": (inst or {}).get("storage_cost"), "down_cost": (inst or {}).get("inet_down_cost"),
                "busy": any(j["status"] in ("queued", "downloading") for j in _dl["jobs"].values()),
                "poll": DL_POLL_SECONDS}


_hdr = {"lock": threading.Lock(), "on": set()}   # instances that have token header files right now


def _upload_token_headers(iid):
    """Put the tokens on the instance as header files (readable by root only), sent over SSH's
    input, so they never appear on a command line or in a log."""
    script, payload = "umask 077; mkdir -p /root/.smacle; ", b""
    for kind in ("civitai", "hf"):
        tok = _token(kind)
        target = "/root/.smacle/" + kind + ".hdr"
        if tok:
            script += "IFS= read -r L; printf '%s\\n' \"$L\" > " + target + "; "
            payload += ("Authorization: Bearer " + tok + "\n").encode()
        else:
            script += "rm -f " + target + "; "
    try:
        done = subprocess.run(remote_cmd(iid, script), input=payload, capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise NoAnswer("The instance did not answer within a minute.")
    if done.returncode != 0:                 # the output never holds a token: the script prints nothing itself
        out = (done.stdout + done.stderr).decode("utf-8", "replace").strip()[-160:]
        if ssh_no_answer(done.returncode, out):
            raise NoAnswer("The instance did not answer over SSH (%s)." % (out or "no answer"))
        raise UiError("Your tokens could not be put on the instance (%s)." % (out or "code %d" % done.returncode))
    _hdr["on"].add(iid)


def _remove_token_headers():
    """All downloads are done: take the tokens off the instance(s) again."""
    with _hdr["lock"]:
        with _dl_lock:
            if _dl["queue"] or _dl["thread"] is not None:
                return                        # new downloads came in meanwhile; they need the tokens
            instances = list(_hdr["on"])
            _hdr["on"].clear()
        for iid in instances:
            try:
                run_remote(iid, "rm -f /root/.smacle/civitai.hdr /root/.smacle/hf.hdr", timeout=60)
            except (Exception, SystemExit):   # stopped or deleted meanwhile
                pass


# A small downloader that runs on the instance: one file over several connections at once
# (DL_CONNECTIONS). Python standard library only; falls back to one connection when the server
# does not allow ranges. Writes its progress to <id>.prog, and since 0.83.0 what happened on the way (a part picked
# up again, the fall-back to one go) to <id>.notes, which SMACLE copies into its log.
FETCH_PY = 'import os, sys, threading, time, urllib.parse, urllib.request, urllib.error\nurl, out, hdr, n, prog = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]\nauth = None\nif hdr and os.path.exists(hdr):\n    line = open(hdr).read().strip()\n    if ": " in line:\n        auth = line.split(": ", 1)\ndef req(u, rng=None):\n    r = urllib.request.Request(u, headers={"User-Agent": "smacle"})\n    if auth and urllib.parse.urlparse(u).netloc == urllib.parse.urlparse(url).netloc:\n        r.add_unredirected_header(auth[0], auth[1])   # only to the site itself, never to the storage host\n    if rng:\n        r.add_header("Range", rng)\n    return r\ntry:\n    first = urllib.request.urlopen(req(url, "bytes=0-0"), timeout=60)\nexcept urllib.error.HTTPError as e:\n    print("curl: (22) The requested URL returned error: %d" % e.code); sys.exit(22)\nfinal, total = first.geturl(), 0\ncr = first.headers.get("Content-Range", "")\nif first.status == 206 and "/" in cr and cr.rsplit("/", 1)[1].isdigit():\n    total = int(cr.rsplit("/", 1)[1])\nfirst.close()\ndone = [0]\nlock = threading.Lock()\nnotes = os.path.splitext(prog)[0] + ".notes"\nnlock = threading.Lock()\ndef note(text):\n    # what happened on the way, for the log on your PC; never a link (storage links are signed)\n    with nlock, open(notes, "a") as f:\n        f.write(text + "\\n")\ndef why(e):\n    if isinstance(e, urllib.error.HTTPError):\n        return "the server answered %d" % e.code\n    if "timed out" in str(e):\n        return "no data for 30 s"\n    return "the connection broke (%s)" % type(e).__name__\ndef where_now():\n    return "%d%%" % (100 * done[0] // total) if total else "%.2f GB" % (done[0] / 1e9)\ndef report():\n    while not stop[0]:\n        with open(prog, "w") as f:\n            f.write("%d %d" % (done[0], total))\n        time.sleep(1)\nstop = [False]\nthreading.Thread(target=report, daemon=True).start()\ndef fresh_url():\n    # Storage links from Civitai are signed and expire; ask the site for a new one (the token goes only to the site:\n    # req() adds it for the site\'s own host, and never on a redirect)\n    try:\n        r = urllib.request.urlopen(req(url, "bytes=0-0"), timeout=30)\n        u = r.geturl(); r.close(); return u\n    except Exception:\n        return final\nwhole = [not (total and n > 1)]\nif not total:\n    note("the server does not offer the file in parts: downloading it in one go")\nif not whole[0]:\n    with open(out, "wb") as f:\n        f.truncate(total)\n    size = -(-total // n)\n    errors = []\n    def part(k, a, b):\n        pos, last, where, again = a, None, final, 0\n        for attempt in range(8):\n            if attempt:\n                time.sleep(2)\n                where = fresh_url()\n            try:\n                # timeout = longest silence allowed; a stalled connection is dropped and resumed\n                with urllib.request.urlopen(req(where, "bytes=%d-%d" % (pos, b)), timeout=30) as r, open(out, "r+b") as f:\n                    if r.status != 206 or not r.headers.get("Content-Range", "").startswith("bytes %d-" % pos):\n                        with lock:\n                            first = not whole[0]\n                            whole[0] = True   # this server sends the whole file instead of a part: one download instead\n                        if first:\n                            note("the server sent the whole file instead of a part: downloading it in one go instead, from the start")\n                        return\n                    f.seek(pos)\n                    while not whole[0]:\n                        chunk = r.read(1 << 20)\n                        if not chunk:\n                            break\n                        f.write(chunk)\n                        pos += len(chunk)\n                        with lock:\n                            done[0] += len(chunk)\n                if pos > b or whole[0]:\n                    if again and not whole[0]:\n                        note("part %d of %d is complete, after picking it up again %d time(s)" % (k + 1, len(spans), again))\n                    return\n                last = "the server stopped sending"\n            except Exception as e:\n                last = why(e)\n            if attempt < 7:\n                again += 1\n                note("part %d of %d stopped (%s; the download stood at %s); picking it up again where it stopped"\n                     % (k + 1, len(spans), last, where_now()))\n        errors.append(last or "incomplete range")\n    spans = [(i * size, min(total, (i + 1) * size) - 1) for i in range(n) if i * size < total]\n    threads = [threading.Thread(target=part, args=(k, a, b)) for k, (a, b) in enumerate(spans)]\n    [t.start() for t in threads]\n    [t.join() for t in threads]\n    if not whole[0]:\n        stop[0] = True\n        if errors or os.path.getsize(out) != total:\n            print("download failed: %s" % (errors[:1] or "size mismatch")); sys.exit(1)\nif whole[0]:\n    done[0] = 0\n    # a fresh link here too: when parts stop late, the link from the start may have expired by now\n    with urllib.request.urlopen(req(fresh_url()), timeout=120) as r, open(out, "wb") as f:\n        total = int(r.headers.get("Content-Length") or 0)\n        while True:\n            chunk = r.read(1 << 20)\n            if not chunk:\n                break\n            f.write(chunk)\n            done[0] += len(chunk)\n    stop[0] = True\nwith open(prog, "w") as f:\n    f.write("%d %d" % (done[0], total))\n'
DL_CONNECTIONS = 4             # the tested setting: a Civitai download reached 17.6 MB/s; other values are untested


def _stop_download_cmd(jid, part):
    """Stop one download on the instance (its whole process group) and remove its files."""
    return ("P=$(cat %s/%s.pid 2>/dev/null); [ -n \"$P\" ] && kill -- -$P 2>/dev/null; kill $P 2>/dev/null; "
            "sleep 1; rm -f %s %s/%s.*" % (DL_DIR, jid, shlex.quote(part), DL_DIR, jid))


# A3 (0.62.0): what a .safetensors file really is, from the names in its header (read on the instance; the header is
# 8 bytes of length, then JSON). Only kinds that are unmistakable are told apart; anything else is left where it is.
SNIFF_PY = r"""
import json, struct, sys
try:
    with open(sys.argv[1], "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        keys = [k for k in json.loads(f.read(min(n, 100000000))) if k != "__metadata__"]
except Exception:
    print("KIND=unknown"); sys.exit(0)
def has(*parts): return any(p in k for k in keys for p in parts)
if has("model.diffusion_model.", "first_stage_model.", "conditioner.", "cond_stage_model."):
    kind = "unknown"                      # a full checkpoint (or part of one): left alone
elif has("lora_down", "lora_up", "lora_A", "lora_B", "lora_unet_", "lora_te"):
    kind = "Lora"
elif keys and all(k.startswith(("encoder.", "decoder.", "quant_conv", "post_quant_conv")) for k in keys):
    kind = "VAE"
elif has("text_model.encoder.", "encoder.block.", "embed_tokens.weight") and not has("decoder.up"):
    kind = "TextEncoders"
elif UPSCALER_NAME:
    kind = "ESRGAN"                       # an upscaler: no names of its own to go by, so only by its file name
else:
    kind = "unknown"
print("KIND=" + kind)
"""
SNIFF_KINDS = ("Lora", "VAE", "TextEncoders", "ESRGAN")
# Upscalers (ESRGAN, RCAN, SwinIR, DAT, ...) have no tensor names in common; their file names nearly always say what
# they are ("2x-AnimeSharpV4_RCAN", "4x_NMKD-Superscale"). Used only when nothing in the header says otherwise.
UPSCALER_NAME = re.compile(r"^[1-8]x[-_ ]|^x[1-8][-_ ]|(?<![a-z])(esrgan|rcan|swinir|span|realcugan|upscal\w*)(?![a-z])", re.I)


def sniff_command(path):
    return ('for p in python3 /venv/main/bin/python python; do command -v "$p" >/dev/null 2>&1 && break; done; '
            '"$p" -c %s %s 2>/dev/null || echo KIND=unknown'
            % (shlex.quote(SNIFF_PY.replace("UPSCALER_NAME", str(bool(UPSCALER_NAME.search(path.rsplit("/", 1)[-1]))))),
               shlex.quote(path)))


def place_model(m, iid):
    """After a download: when the file is plainly something else than its type in the list says (Civitai calls
    text encoders "Checkpoint", for example), move it to the right folder and correct the list. Never fails a
    download; anything unclear stays where it is."""
    if not str(m.get("filename", "")).lower().endswith(".safetensors"):
        return None
    if m.get("category") == "ClipVision":
        return None     # 0.78.0: a full CLIP model holds a text encoder's names too; CLIP Vision is chosen on purpose
    try:
        here = _remote_path(m)
        code, out = run_remote(iid, sniff_command(here), timeout=60)
        kind = _last_line(out, lambda l: l.startswith("KIND=")).replace("KIND=", "")
        current = "Lora" if m.get("category") == "LyCORIS" else m.get("category")
        if kind not in SNIFF_KINDS or kind == current:
            return None
        there = _remote_path(dict(m, category=kind))
        code, out = run_remote(iid, "mkdir -p %s && mv -n %s %s && echo MOVED" % (
            shlex.quote(there.rsplit("/", 1)[0]), shlex.quote(here), shlex.quote(there)), timeout=60)
        if "MOVED" not in out:
            return None

        def change(models):
            for x in models:
                if x["id"] == m["id"]:
                    x["category"] = kind
        _change_models(change)
        names = {"Lora": "a LoRA", "VAE": "a VAE", "TextEncoders": "a text encoder", "ESRGAN": "an upscaler"}
        msg = ("Models: %s was listed as %s, but it is %s: moved to %s on instance %s, and your list corrected."
               % (m["filename"], m.get("category"), names[kind], model_folder(kind), iid))
        print(msg)
        return kind
    except (Exception, SystemExit):
        return None


DL_RETRY_WAITS = (15, 30, 60)   # seconds between tries while the instance does not answer over SSH; the last repeats
DL_RETRY_LIMIT = 600            # after this long without any answer a download start is given up, with a plain message


def _download_running_cmd(jid, target):
    """Shell: STARTED when this download's own process still runs on the instance, ALREADY when the file is there.
    The process is asked (kill -0), not only its pid file: an older download of the same model leaves one behind."""
    return ('P=$(cat %s/%s.pid 2>/dev/null); if [ -n "$P" ] && kill -0 "$P" 2>/dev/null; then echo STARTED; '
            'elif [ -s %s ]; then echo ALREADY; fi' % (DL_DIR, jid, shlex.quote(target)))


def _remote_try(iid, command, timeout):
    """run_remote for the download queue: raises NoAnswer when SSH (or Vast.ai, for the address) did not get through,
    so the queue can wait and try again instead of calling the download failed."""
    code, out = run_remote(iid, command, timeout=timeout)
    if ssh_no_answer(code, out) or (code != 0 and re.search(r"timed out|timeout", out, re.I)):
        raise NoAnswer("no answer over SSH: %s" % (out.strip()[-160:] or "no answer"))
    return code, out


# Fingerprints before a download (0.72.0; the author's idea, 24 Nov 2026). Until now only the file NAME decided whether
# a model was already on the instance: the same file under another name was downloaded again, and another file under
# the same name (a newer version) was called "already there". Now Civitai's own SHA256 of the file (in its version
# data, kept with the model in your list) is compared with the fingerprint of what is on the instance. Fingerprints
# SMACLE has read on an instance are remembered per path and size (settings "fingerprints"), so a file is read once;
# nothing extra goes to Civitai. Models without a SHA256 from Civitai (Hugging Face, other links) keep the name check.
def _fingerprints(instance_id):
    return load_settings().get("fingerprints", {}).get(str(instance_id), {})


def _remember_fingerprint(instance_id, path, digest, size):
    with changing_settings() as settings:
        settings.setdefault("fingerprints", {}).setdefault(str(instance_id), {})[path] = [digest, size]


def _expected_sha256(m):
    """Civitai's SHA256 of this model's file: kept with the model since 0.72.0; for an older entry asked once from
    Civitai's version data (public, without your token) and then kept. None when there is none to compare with."""
    if m.get("sha256"):
        return m["sha256"].lower()
    if m.get("source") != "civitai" or not m.get("version_id"):
        return None
    host = urllib.parse.urlparse(m.get("url") or "").hostname or civitai_site()
    if not _is_site(host, CIVITAI_SITES):
        host = civitai_site()
    code, _h, raw = _web("https://%s/api/v1/model-versions/%s" % (host, m["version_id"]))
    if code != 200:
        return None
    want = m["filename"].rsplit("/", 1)[-1]
    found = next((f for f in json.loads(raw).get("files") or []
                  if _safe_filename(f.get("name")).rsplit("/", 1)[-1] == want), None)
    digest = (((found or {}).get("hashes") or {}).get("SHA256") or "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        return None

    def keep(models):
        for x in models:
            if x["id"] == m["id"]:
                x["sha256"] = digest
    _change_models(keep)
    return digest


def _fingerprint_check(job, m, target, expected):
    """Before a download: the same file already there (under this name or another) -> ("ALREADY", target); another
    file under this name -> ("DIFFERENT", target); otherwise None (download as usual)."""
    iid = job["instance"]
    q = shlex.quote
    known = _fingerprints(iid)
    others = [p for p, (d, _s) in known.items() if d == expected and p != target]
    probe = "[ -e %s ] && printf 'T\\t%%s\\n' \"$(stat -Lc %%s %s)\"; " % (q(target), q(target)) + "".join(
        "[ -s %s ] && printf 'C\\t%%s\\t%%s\\n' \"$(stat -Lc %%s %s)\" %s; " % (q(p), q(p), q(p)) for p in others) + "true"
    code, out = _remote_try(iid, probe, timeout=60)
    lines = [line.split("\t") for line in out.splitlines()]
    here = next((int(x[1]) for x in lines if len(x) == 2 and x[0] == "T" and x[1].isdigit()), None)
    if here is not None:
        record = known.get(target)
        digest = record[0] if record and record[1] == here else None
        if digest is None:
            print("Models: a file named %s is already on instance %s; reading its fingerprint to compare (once)."
                  % (m["filename"], iid), flush=True)
            began = time.time()
            code, out = _remote_try(iid, 'I=; command -v ionice >/dev/null 2>&1 && I="ionice -c3"; nice -n 19 $I '
                                         'sha256sum -- %s 2>/dev/null | cut -c1-64' % q(target), timeout=900)
            digest = _last_line(out, lambda l: re.fullmatch(r"[0-9a-f]{64}", l) is not None)
            if len(digest) != 64:
                return None                                   # could not read it: the name decides, as before
            _remember_fingerprint(iid, target, digest, here)
            print("Models: fingerprint of %s (%.1f GB) took %d s." % (m["filename"], here / 1e9, time.time() - began),
                  flush=True)
        job["said"] = True
        if digest == expected:
            print("Models: %s is already on instance %s (the same file, checked by its fingerprint); not downloaded "
                  "again." % (m["filename"], iid), flush=True)
            return "ALREADY", target
        print("Models: a DIFFERENT file named %s is already on instance %s (perhaps another version); it was left alone "
              "and nothing was downloaded." % (m["filename"], iid), flush=True)
        return "DIFFERENT", target
    for x in lines:
        if len(x) == 3 and x[0] == "C" and x[1].isdigit() and known.get(x[2], [None, None])[1] == int(x[1]):
            code, out = _remote_try(iid, "mkdir -p %s && ln -s %s %s && echo LINKED"
                                    % (q(os.path.dirname(target)), q(x[2]), q(target)), timeout=60)
            if "LINKED" in out:
                _remember_fingerprint(iid, target, expected, int(x[1]))
                job["said"] = True
                print("Models: %s is already on instance %s as %s (the same file, checked by its fingerprint); a link "
                      "under the new name was made instead of downloading it again."
                      % (m["filename"], iid, x[2].rsplit("/", 1)[-1]), flush=True)
                return "ALREADY", target
    return None


# A fingerprint check after a download (0.83.0, the author, 3 December 2026: "opt-in, so it is as cheap as possible by
# default"). The instance reads the whole file once more, at the lowest priority, and its SHA256 is compared with
# Civitai's. A file that does not match is removed: it is damaged, and left there it would make the next download
# refuse ("a different file with this name"). Hugging Face and other links give SMACLE no SHA256, so only Civitai.
def check_downloads_wanted():
    return bool(load_settings().get("check_downloads", False))


def ui_save_check_downloads(body):
    enabled = bool(body.get("enabled"))
    set_settings(check_downloads=enabled)
    return ("After each download from Civitai, the file is checked against Civitai's fingerprint." if enabled
            else "Downloads are no longer checked against Civitai's fingerprint afterwards.")


def _check_download(job, m, target):
    """True when the file may stay (it matches, or could not be checked: then the log says so), False when it does not
    match (then it is removed from the instance)."""
    iid, q = job["instance"], shlex.quote
    expected = job.get("expected")
    if not expected:
        print("Models: %s: Civitai gave no fingerprint for this file, so it was not checked." % m["filename"], flush=True)
        return True
    print("Models: checking %s on instance %s against Civitai's fingerprint." % (m["filename"], iid), flush=True)
    job["checking"], began = True, time.time()
    try:
        code, out = _remote_try(iid, "printf 'SIZE%%s\\n' \"$(stat -Lc %%s %s)\"; I=; command -v ionice >/dev/null 2>&1 && "
                                     'I="ionice -c3"; nice -n 19 $I sha256sum -- %s 2>/dev/null | cut -c1-64'
                                     % (q(target), q(target)), timeout=900)
    except NoAnswer:
        out = ""
    finally:
        job["checking"] = False
    digest = _last_line(out, lambda l: re.fullmatch(r"[0-9a-f]{64}", l) is not None)
    size = _last_line(out, lambda l: l.startswith("SIZE") and l[4:].isdigit())[4:]
    if len(digest) != 64 or not size:
        print("Models: %s: its fingerprint could not be read on instance %s, so it was not checked." % (m["filename"], iid),
              flush=True)
        return True
    if digest == expected:
        _remember_fingerprint(iid, target, digest, int(size))
        print("Models: %s matches Civitai's fingerprint (checked in %d s)." % (m["filename"], time.time() - began),
              flush=True)
        return True
    try:
        run_remote(iid, "rm -f -- %s" % q(target), timeout=60)
    except (Exception, SystemExit):
        pass
    print("Models: %s does NOT match Civitai's fingerprint: the download is damaged. It was removed from instance %s."
          % (m["filename"], iid), flush=True)
    return False


def _start_download(job, m):
    """One try at starting a download on the instance. Returns ("STARTED", target), ("ALREADY", target) or
    ("FAILED", what the instance said); raises NoAnswer when the instance does not answer (the caller waits and
    tries again). Seen on 10, 15 and 20 Nov 2026: the start's answer got lost while the download did run, so after
    a start without a clear answer the next try first looks whether it runs."""
    iid, jid = job["instance"], job["id"]
    target = _remote_path(m)
    job["target"] = target
    part = target + ".part"
    hdr = {"civitai": "/root/.smacle/civitai.hdr", "hf": "/root/.smacle/hf.hdr"}.get(m["source"])
    if hdr:
        with _hdr["lock"]:
            if iid not in _hdr["on"]:
                _upload_token_headers(iid)
    if job.get("maybe_started"):
        code, out = _remote_try(iid, _download_running_cmd(jid, target), timeout=60)
        if "STARTED" in out:
            job["maybe_started"] = False
            print("Models: starting %s gave no clear answer, but it is running on instance %s." % (m["filename"], iid))
            return "STARTED", target
        if "ALREADY" in out:
            return "ALREADY", target
        job["maybe_started"] = False
    try:
        expected = _expected_sha256(m)
    except (UiError, ValueError):
        expected = None                               # Civitai out of reach: the name decides, as before
    job["expected"] = expected                         # 0.83.0: also for the check afterwards (when switched on)
    if expected:
        checked = _fingerprint_check(job, m, target, expected)
        if checked:
            return checked
    header = ("$( [ -s %s ] && echo -H @%s )" % (hdr, hdr)) if hdr else ""
    py = ('PY=$(command -v python3 || command -v %s); ' % COMFY_PYTHON)
    fetch = ('if [ -n "$PY" ]; then "$PY" %s/fetch.py %s %s %s %d %s/%s.prog; '
             'else curl -L --fail -sS --http1.1 --retry 8 --retry-all-errors --retry-delay 3 %s -C - -o %s %s; fi'
             % (DL_DIR, shlex.quote(m["url"]), shlex.quote(part), hdr or "-", DL_CONNECTIONS, DL_DIR, jid,
                header, shlex.quote(part), shlex.quote(m["url"])))
    inner = ("%s{ %s; } > %s/%s.log 2>&1; c=$?; [ $c -eq 0 ] && mv -f %s %s; echo $c > %s/%s.exit"
             % (py, fetch, DL_DIR, jid, shlex.quote(part), shlex.quote(target), DL_DIR, jid))
    start = ("mkdir -p %s %s; cat > %s/fetch.py <<'SMACLE_FETCH_EOF'\n%sSMACLE_FETCH_EOF\n"
             "if [ -s %s ]; then echo ALREADY; exit 0; fi; rm -f %s/%s.exit %s/%s.prog %s/%s.pid %s/%s.notes; "
             % (shlex.quote(os.path.dirname(target)), DL_DIR, DL_DIR, FETCH_PY, shlex.quote(target), DL_DIR, jid,
                DL_DIR, jid, DL_DIR, jid, DL_DIR, jid) +
             "setsid nohup bash -c %s > /dev/null 2>&1 < /dev/null & echo $! > %s/%s.pid; echo STARTED"
             % (shlex.quote(inner), DL_DIR, jid))
    job.setdefault("starting", time.time())
    print("Models: asking instance %s to start %s." % (iid, m["filename"]), flush=True)
    job["maybe_started"] = True                   # until the instance answers: it may have started without telling
    code, out = _remote_try(iid, start, timeout=120)
    job["maybe_started"] = False
    if "ALREADY" in out:
        return "ALREADY", target
    if "STARTED" in out:
        return "STARTED", target
    return "FAILED", out.strip()[-200:] or "no answer from the instance"


def _stop_quietly(job):
    """Best effort: stop a download that may be running on the instance (Cancel while it was not answering)."""
    if not job.get("target"):
        return
    try:
        run_remote(job["instance"], _stop_download_cmd(job["id"], job["target"] + ".part"), timeout=60)
    except (Exception, SystemExit):
        pass


def _download_one(job, m):
    iid, jid = job["instance"], job["id"]
    since, tries = time.time(), 0
    while True:
        try:
            outcome = _start_download(job, m)
            break
        except NoAnswer as err:
            why = str(err)
        tries += 1
        if time.time() - since >= DL_RETRY_LIMIT:
            job.update(status="failed", note=None, retry_at=None,
                       error="The instance did not answer for %d minutes (%s). The download may have started there "
                             "anyway: press \"Check instance\" (next to \"Download selected to instance\") in a while, or "
                             "try again later." % (DL_RETRY_LIMIT // 60, why))
            print("[%s] Models: gave up starting %s on instance %s: no answer for %d minutes."
                  % (clock(), m["filename"], iid, DL_RETRY_LIMIT // 60))
            return
        wait = DL_RETRY_WAITS[min(tries - 1, len(DL_RETRY_WAITS) - 1)]
        job.update(note="The instance does not answer over SSH (attempt %d)." % tries, retry_at=time.time() + wait)
        print("[%s] Models: instance %s did not answer while starting %s (%s); trying again in %d s."
              % (clock(), iid, m["filename"], why, wait))
        for _ in range(int(wait)):
            if job.get("cancel"):
                break
            time.sleep(1)
        if job.get("cancel"):
            if job.get("maybe_started"):
                _stop_quietly(job)
            job.update(status="cancelled", done=0, error=None, note=None, retry_at=None)
            print("Models: download of %s cancelled." % m["filename"])
            return
    job.update(note=None, retry_at=None)
    if outcome[0] == "ALREADY":
        job.update(status="done", done=m["size"])
        if not job.pop("said", False):
            print("Models: %s is already on instance %s (a file with the same name; not compared by fingerprint, as "
                  "Civitai gave none for it); not downloaded again." % (m["filename"], iid), flush=True)
        return
    if outcome[0] == "DIFFERENT":
        job.pop("said", None)
        job.update(status="failed", error="A different file with this name is already on the instance (perhaps another "
                   "version of the model). It was left alone. To get this one, remove the other first with \"Delete on "
                   "instance\", then download again.")
        return
    if outcome[0] == "FAILED":
        job.update(status="failed", error="Could not start the download: %s" % outcome[1])
        print("Models: could not start the download of %s on instance %s: %s" % (m["filename"], iid, outcome[1]))
        return
    target = outcome[1]
    part = target + ".part"
    job["status"] = "downloading"
    job["notes_seen"] = 0          # a fresh start has a fresh notes file (also when another version is tried after a refusal)
    print("Models: downloading %s to instance %s." % (m["filename"], iid))
    last_t, last_b = time.time(), 0
    while True:
        # check for a cancel first: "Stop all" may have come while this download was still starting
        if job.get("cancel"):
            _stop_quietly(job)
            job.update(status="cancelled", done=0, error=None, quiet_since=None)
            print("Models: download of %s cancelled." % m["filename"])
            return
        time.sleep(DL_POLL_SECONDS)
        if job.get("cancel"):
            continue
        try:
            code, out = _remote_try(iid, "if [ -f %s/%s.prog ]; then sed 's/^/PROG/' %s/%s.prog; echo; else stat -c SIZE%%s %s 2>/dev/null; fi; "
                                         "cat %s/%s.exit 2>/dev/null | sed 's/^/EXIT/'; "
                                         "sed 's/^/NOTE/' %s/%s.notes 2>/dev/null; "
                                         "tail -c 300 %s/%s.log 2>/dev/null | sed 's/^/LOG/'"
                                    % (DL_DIR, jid, DL_DIR, jid, shlex.quote(part), DL_DIR, jid, DL_DIR, jid, DL_DIR, jid),
                                    timeout=60)
        except NoAnswer:
            # The download runs on the instance by itself; only the look at it failed. Say so, and look again.
            job["quiet_since"] = job.get("quiet_since") or time.time()
            continue
        if job.get("quiet_since"):
            print("Models: instance %s answers again after %d s; %s kept going."
                  % (iid, time.time() - job["quiet_since"], m["filename"]))
            job["quiet_since"] = None
        # 0.83.0 (the author, 3 December 2026: a pause during a download could not be traced afterwards): what the
        # downloader noted on the way (a part picked up again, the fall-back to one go) goes to the log, once
        notes = [l[4:].strip() for l in out.splitlines() if l.startswith("NOTE")]
        for text in notes[job.get("notes_seen", 0):]:
            print("[%s] Models: %s: %s." % (clock(), m["filename"], text), flush=True)
        job["notes_seen"] = max(job.get("notes_seen", 0), len(notes))
        prog = [l[4:].split() for l in out.splitlines() if l.startswith("PROG")]
        size = [l[4:] for l in out.splitlines() if l.startswith("SIZE")]
        if prog and prog[0] and prog[0][0].isdigit():
            job["done"] = int(prog[0][0])
        elif size and size[0].isdigit():
            job["done"] = int(size[0])
        now = time.time()
        job["speed"] = max(0, job["done"] - last_b) / max(now - last_t, 0.1)
        last_t, last_b = now, job["done"]
        exit_ = [l[4:].strip() for l in out.splitlines() if l.startswith("EXIT")]
        if exit_:
            if exit_[0] == "0" and check_downloads_wanted() and m.get("source") == "civitai" and not _check_download(job, m, target):
                job.update(status="failed", error="The downloaded file does not match Civitai's fingerprint, so it is "
                           "damaged. It was removed from the instance; download it again.")
                return
            if exit_[0] == "0":
                job.update(status="done", done=m["size"] or job["done"])
                print("Models: %s is on instance %s." % (m["filename"], iid))
                place_model(m, iid)
            else:
                log = " ".join(l[3:] for l in out.splitlines() if l.startswith("LOG")).strip()
                hint = ""
                refused = "401" in log or "403" in log
                if refused and m["source"] == "civitai":
                    retry = _civitai_refusal(m, job)
                    if retry:
                        return _download_one(job, retry)
                    hint = " " + job.get("why", "Civitai refused the download.")
                elif refused:
                    hint = " This model needs a token: set your Hugging Face token under Tokens."
                job.update(status="failed", error=("Download failed (%s).%s" % (log[-160:] or "curl %s" % exit_[0], hint)))
                print("Models: downloading %s failed: %s" % (m["filename"], job["error"]))
            return


def _is_early(v):
    return (v.get("availability") or "").lower().startswith("early") or bool(v.get("earlyAccessEndsAt"))


def _downloadable_versions(host, model_id, skip_version, prefer_base=None, limit=8):
    """Versions of a Civitai model that you may download, same base model first.
    Civitai's data does not always say a version is Early Access, so each candidate's download
    address is asked directly (HEAD, no download): a redirect means allowed, 401/403 means not."""
    if not model_id:
        return []
    try:
        code, _h, raw = _web("https://%s/api/v1/models/%s" % (host, model_id), token=_token("civitai"))
        versions = json.loads(raw).get("modelVersions") or [] if code == 200 else []
    except (UiError, ValueError):
        return []
    candidates = [v for v in versions if v.get("id") and int(v["id"]) != int(skip_version) and not _is_early(v)]
    candidates.sort(key=lambda v: 0 if prefer_base and v.get("baseModel") == prefer_base else 1)   # stable: newest first within
    found = []
    for v in candidates[:limit]:
        try:
            code, _h, _b = _web("https://%s/api/download/models/%s" % (host, v["id"]), "HEAD", _token("civitai"), follow=False)
        except UiError:
            code = 0
        if code in (200, 301, 302, 303, 307, 308):
            found.append({"version_id": v["id"], "name": v.get("name") or str(v["id"]), "base": v.get("baseModel") or "",
                          "link": "https://%s/models/%s?modelVersionId=%s" % (host, model_id, v["id"])})
    return found


def _free_alternative(host, model_id, skip_version, prefer_base=None):
    alts = _downloadable_versions(host, model_id, skip_version, prefer_base)
    return alts[0] if alts else None


def ui_models_take_alt(body):
    """Add the free alternative found for an Early Access version (same folder, ticked); the early one is unticked."""
    job = _dl["jobs"].get(body.get("id")) or {}
    alts = job.get("alts") or []
    alt = next((a for a in alts if str(a["version_id"]) == str(body.get("version"))), alts[0] if alts else None)
    if not alt or not any(m["id"] == body.get("id") for m in _models()):
        raise UiError("No free alternative known for this model.")
    new = resolve_model(alt["link"])

    def apply(models):
        old = next((m for m in models if m["id"] == body.get("id")), None)
        if old is not None:
            new["category"] = old["category"]
            old["selected"] = False
            if not any(x["url"] == new["url"] for x in models):
                models.insert(models.index(old) + 1, new)
        return old is not None
    if not _change_models(apply):
        raise UiError("That model is no longer in your list.")
    job.pop("alts", None)
    print("Models: added the free version %s instead of the Early Access one." % new["filename"])
    return "Free version added and ticked: %s. Press Download selected to instance." % new["filename"]


def _civitai_refusal(m, job):
    """Civitai said 401/403. Find out why; return an entry to retry with (via civitai.red), or None."""
    host = urllib.parse.urlparse(m["url"]).netloc or "civitai.com"
    version = m.get("version_id") or int(re.search(r"/models/(\d+)", m["url"]).group(1))
    token = _token("civitai")
    if not token:
        job["why"] = "This model needs your Civitai API key: set it under Tokens."
        return None
    try:
        code, _h, raw = _web("https://%s/api/v1/model-versions/%s" % (host, version), token=token)
        info = json.loads(raw) if code == 200 else {}
    except (UiError, ValueError):
        info = {}
    ends = info.get("earlyAccessEndsAt") or (info.get("earlyAccessConfig") or {}).get("timeframe")
    if (info.get("availability") or "").lower().startswith("early") or info.get("earlyAccessEndsAt"):
        alts = _downloadable_versions(host, info.get("modelId") or m.get("model_id"), version, info.get("baseModel") or m.get("base"))
        job["why"] = ("This version is in Early Access on Civitai%s: the maker only allows paid downloads for now." %
                      ((" until %s" % str(ends)[:10]) if ends else ""))
        if alts:
            job["alts"] = alts
            job["why"] += " Choose a version you can download below."
        else:
            job["why"] += " There is no free version of this model yet."
        return None
    if host != "civitai.red" and not job.get("tried_red"):
        job["tried_red"] = True
        print("Models: %s refused %s; trying civitai.red." % (host, m["filename"]))
        retry = dict(m, url=m["url"].replace("://%s/" % host, "://civitai.red/"))
        def remember(models):                 # remember the working domain for next time
            for x in models:
                if x["id"] == m["id"]:
                    x["url"] = retry["url"]
        _change_models(remember)
        return retry
    alts = _downloadable_versions(host, info.get("modelId") or m.get("model_id"), version, info.get("baseModel") or m.get("base"))
    if alts:
        job["alts"] = alts
        job["why"] = ("Civitai does not let you download this version (most likely Early Access, paid for now). "
                      "Choose a version you can download below; the ones for the same base model come first.")
    else:
        job["why"] = ("Civitai refused it even with your API key, and no other version of this model can be downloaded "
                      "either. Open the model page: it may be Early Access or restricted by the maker.")
    return None


def ui_models_stop_all(body):
    """Stop every download running on the instance, also ones started before SMACLE was restarted."""
    iid = _model_target()
    if not iid:
        raise UiError("Start an instance first.")
    with _dl_lock:
        _dl["queue"].clear()
        for job in _dl["jobs"].values():
            if job["status"] in ("queued", "downloading"):
                job["cancel"] = True
                if job["status"] == "queued":
                    job["status"] = "cancelled"
    guarded(run_remote, iid, "pkill -f %s 2>/dev/null; pkill -f %s 2>/dev/null; sleep 1; "
                             "find %s -name '*.part' -delete 2>/dev/null; rm -f %s/*.exit %s/*.prog %s/*.pid %s/*.notes; true"
                             % (_not_self(DL_DIR + "/fetch.py"), _not_self("curl -L --fail -sS"),
                                shlex.quote(MODELS_ROOT), DL_DIR, DL_DIR, DL_DIR, DL_DIR))
    print("Models: stopped all downloads on instance %s." % iid)
    return "All downloads on the instance are stopped and their partial files removed."


def ui_models_cancel(body):
    with _dl_lock:
        job = _dl["jobs"].get(body.get("id"))
        if not job or job["status"] not in ("queued", "downloading"):
            raise UiError("That model is not being downloaded.")
        job["cancel"] = True                # also stops a download that is starting right now
        if job["status"] == "queued" and job["id"] in _dl["queue"]:
            _dl["queue"].remove(job["id"])
            job.update(status="cancelled")
            return "Removed from the download queue."
        m = next((x for x in _models() if x["id"] == job["id"]), None)
    if m is not None:
        # stop it on the instance straight away, without waiting for the progress check
        try:
            code, _out = guarded(run_remote, job["instance"],
                                 _stop_download_cmd(job["id"], _remote_path(m) + ".part"), 60)
        except UiError:
            code, _out = 124, ""
        if ssh_no_answer(code, _out):
            return ("The instance did not answer in time. The download is marked to stop; SMACLE tries again "
                    "at its next look.")
    print("Models: cancelling the download of %s." % (m["filename"] if m else job["id"]))
    return "Download stopped; the partial file on the instance is removed."


def _dl_worker():
    while True:
        with _dl_lock:
            if not _dl["queue"]:
                _dl["thread"] = None
                break
            jid = _dl["queue"].pop(0)
            job = _dl["jobs"][jid]
        m = next((x for x in _models() if x["id"] == jid), None)
        if m is None:
            job["status"] = "failed"
            continue
        try:
            _download_one(job, m)
        except BaseException as err:   # SystemExit from ssh_target included
            job.update(status="failed", error=str(err))
        try:
            ui_models_check()
        except (Exception, SystemExit):     # no answer just now: the next look shows it
            pass
    _remove_token_headers()


def ui_models_download(body):
    iid = _model_target()
    if not iid:
        raise UiError("Start an instance first (or open its tunnel, when several are running).")
    wanted = [m for m in _models() if m["id"] in set(body.get("ids") or [])]
    if not wanted:
        raise UiError("Tick the models you want first.")
    wanted.sort(key=lambda m: (not m.get("size"), m.get("size") or 0))   # smallest first; unknown sizes last
    with _hdr["lock"]:              # so the clean-up after the last download cannot remove them in between
        _hdr["on"].discard(iid)     # the first download that needs them puts the current tokens up (no SSH here)
        with _dl_lock:
            for m in wanted:
                job = _dl["jobs"].get(m["id"])
                if job and job["status"] in ("queued", "downloading"):
                    continue
                _dl["jobs"][m["id"]] = {"id": m["id"], "instance": iid, "status": "queued", "done": 0}
                _dl["queue"].append(m["id"])
            if _dl["thread"] is None:
                _dl["thread"] = threading.Thread(target=_dl_worker, daemon=True)
                _dl["thread"].start()
    return "%d download(s) started on instance %s. You can keep working meanwhile." % (len(wanted), iid)


def ui_models_delete_remote(body):
    iid = _model_target()
    m = next((x for x in _models() if x["id"] == body.get("id")), None)
    if not iid or not m:
        raise UiError("Nothing to delete.")
    target = _remote_path(m)
    guarded(run_remote, iid, "rm -f %s %s" % (shlex.quote(target), shlex.quote(target + ".part")))
    print("Models: deleted %s from instance %s." % (m["filename"], iid))
    ui_models_check()
    return "Deleted from the instance (it stays in your list)."


CIVITAI_SITES = ["civitai.com", "civitai.green", "civitai.red"]


def civitai_site():
    """Which Civitai site SMACLE browses and downloads from (your choice; links you paste keep their own)."""
    site = load_settings().get("civitai_site", "civitai.com")
    return site if site in CIVITAI_SITES else "civitai.com"


def ui_save_civitai_site(body):
    site = body.get("site")
    if site not in CIVITAI_SITES:
        raise UiError("Unknown Civitai site.")
    set_settings(civitai_site=site)
    _base_models["list"] = None
    return "SMACLE now uses %s for browsing and downloads." % site


_base_models = {"list": None}
POPULAR_BASES = ["Illustrious", "NoobAI", "Pony", "SDXL 1.0", "SD 1.5", "Anima", "ZImageTurbo", "Flux.1 D", "Qwen"]
POPULAR_BASE_STARTS = ("Krea", "MOSS")


TYPE_LABELS = {"Checkpoint": "Checkpoints", "LORA": "LoRAs", "LoCon": "LoCon / LyCORIS", "DoRA": "DoRA",
               "TextualInversion": "Embeddings (Textual Inversion)", "VAE": "VAE", "Upscaler": "Upscalers",
               "Controlnet": "ControlNet"}


def ui_civitai_bases():
    """Civitai's own lists (GET /api/v1/enums): base models (popular first) and model types."""
    if _base_models["list"] is None:
        names, types = [], []
        try:
            code, _h, raw = _web("https://%s/api/v1/enums" % civitai_site())
            if code == 200:
                data = json.loads(raw)
                names, types = data.get("BaseModel") or [], data.get("ModelType") or []
        except (UiError, ValueError):
            pass
        if not names:
            return {"popular": ["Illustrious", "Pony", "SDXL 1.0", "SD 1.5", "Flux.1 D"], "other": [], "site": civitai_site(),
                    "types": [[k, v] for k, v in TYPE_LABELS.items()]}
        _base_models["list"], _base_models["types"] = names, types
    names = _base_models["list"]
    types = _base_models.get("types") or list(TYPE_LABELS)
    popular = [n for n in POPULAR_BASES if n in names]
    # 0.97.0: Krea 2 and MOSS Image in Civitai's own spelling, which SMACLE could not look up: taken by their start
    popular += [n for n in names if n.startswith(POPULAR_BASE_STARTS) and n not in popular]
    # only types SMACLE can put in a model folder, with readable names, in Civitai's exact spelling
    return {"popular": popular, "other": sorted(n for n in names if n not in popular), "site": civitai_site(),
            "types": [[t, TYPE_LABELS[t]] for t in TYPE_LABELS if t in types] or [[k, v] for k, v in TYPE_LABELS.items()]}


def ui_civitai_browse(body):
    """Civitai favourites (needs the token) or a search, for the mini browser in Generate."""
    params = {"limit": 20, "primaryFileOnly": "true"}
    token = _token("civitai")
    if body.get("mode") == "favorites":
        if not token:
            raise UiError("Save your Civitai API key first.")
        params["favorites"] = "true"
    else:
        if (body.get("query") or "").strip():
            params["query"] = body["query"].strip()
        else:
            params["sort"] = "Most Downloaded"
            params["period"] = "AllTime"      # "Month" means "only models from this month" (checked on the site)
    if body.get("types"):
        params["types"] = body["types"]
    if body.get("base"):
        params["baseModels"] = body["base"]
    if body.get("cursor"):
        params["cursor"] = body["cursor"]
    if civitai_site() == "civitai.red":
        # 0.89.5: Civitai's search leaves out models it marks as NSFW unless asked (checked on civitai.red on
        # 5 Dec 2026: "Diving-Anima" came back only with nsfw=true). civitai.red is the site chosen for that;
        # pictures stay blurred until clicked. civitai.com is left as it was (its API could not be tried).
        params["nsfw"] = "true"
    code, _h, raw = _web("https://%s/api/v1/models?" % civitai_site() + urllib.parse.urlencode(params), token=token)
    if code == 401:
        raise UiError("Civitai did not accept your API key. Check it and save it again.")
    if code != 200:
        raise UiError("Civitai answered with HTTP %d. Try again in a moment." % code)
    data = json.loads(raw)
    items = []
    for model in data.get("items") or []:
        version = (model.get("modelVersions") or [{}])[0]
        if not version.get("id"):
            continue
        files = version.get("files") or []
        main = next((f for f in files if f.get("primary")), files[0] if files else {})
        image = next((i for i in version.get("images") or [] if i.get("type", "image") == "image"), None)
        thumb = None
        if image and image.get("url"):
            thumb = image["url"].replace("/original=true/", "/width=96/")
            if "/width=" in thumb:
                thumb = thumb.split("/width=")[0] + "/width=96/" + thumb.split("/width=")[1].split("/", 1)[-1]
        items.append({"version": version["id"], "name": model.get("name") or "?",
                      "page": "https://%s/models/%s?modelVersionId=%s" % (civitai_site(), model.get("id"), version["id"]),
                      "gettable": (model.get("type") or "") in CIVITAI_TYPES,
                      "version_name": version.get("name") or "", "type": model.get("type") or "",
                      "base": version.get("baseModel") or "", "size": int(float(main.get("sizeKB") or 0) * 1024),
                      "thumb": thumb, "nsfw": bool(model.get("nsfw")) or ((image or {}).get("nsfwLevel") or 1) > 1})
    return {"items": items, "next": (data.get("metadata") or {}).get("nextCursor")}


def ui_models_get(body):
    """From the mini browser: add a Civitai version to the list and download it straight away.
    An Early Access version is swapped for the newest free one, and the message says so."""
    entry = resolve_model(str(body.get("version") or ""))
    swapped = None
    if entry.get("early"):
        alt = _free_alternative(civitai_site(), entry.get("model_id"), entry.get("version_id"), entry.get("base"))
        if not alt:
            raise UiError("This version is in Early Access (paid downloads only for now) and there is no free version yet.")
        entry, swapped = resolve_model(alt["link"]), alt["name"]
    def add(models):
        listed = next((m for m in models if m["url"] == entry["url"]), None)
        if listed is None:
            models.append(entry)
        return listed
    existing = _change_models(add)
    if existing is None:
        existing = entry
        print("Models: added %s (%s, %.2f GB) to the list." % (entry["filename"], entry["category"], entry["size"] / 1e9))
    if not _model_target():
        return "Added to your list. Start an instance to download it."
    ui_models_download({"ids": [existing["id"]]})
    if swapped:
        return "The newest version is Early Access (paid for now), so SMACLE takes the newest free one: %s." % existing["filename"]
    return "Downloading %s to the instance." % existing["filename"]


UI_ACTIONS = {   # POST /api/<name>, body {"id": ..., ...}
    "save-key": lambda b: ui_save_api_key(b.get("key")),
    "ssh-setup": lambda b: ui_ssh_setup(),
    "start": lambda b: ui_set_state(b["id"], "running"),
    "stop": lambda b: ui_set_state(b["id"], "stopped"),
    "destroy": lambda b: ui_destroy(b["id"], b.get("confirm")),
    "notice-seen": lambda b: notice_seen(b.get("name")),
    "attach-key": lambda b: (guarded(cmd_ssh_attach, b["id"]), "SMACLE's key is now attached to this instance.")[1],
    "tunnel-open": lambda b: ui_open_tunnel(b["id"]),
    "autostart": lambda b: set_autostart(b.get("id")),
    "tunnel-close": lambda b: ui_close_tunnel(),
    "outputs-info": lambda b: ui_outputs_info(b["id"]),
    "outputs-delete": lambda b: ui_delete_outputs(b["id"]),
    "shutdown": lambda b: ui_shutdown(),
    "auto-stop": lambda b: ui_save_auto_stop(b),
    "outputs-fetch": lambda b: ui_fetch_outputs(b["id"]),
    "outputs-folder": lambda b: ui_save_outputs_folder(b),
    "open-outputs-folder": lambda b: ui_open_outputs_folder(),
    "comfy-log": lambda b: ui_comfy_log(b["id"]),
    "logs-local": ui_logs_local,
    "logs-instance": ui_logs_instance,
    "comfy-restart": lambda b: ui_comfy_restart(b["id"]),
    "comfy-live-log": lambda b: ui_comfy_live_log(b["id"]),
    "gen-start": lambda b: ui_gen_start(b),
    "gen-stop": lambda b: ui_gen_stop(),
    "gen-compare": lambda b: ui_gen_compare(b),
    "gen-compare-reveal": lambda b: ui_gen_compare_reveal(),
    "gen-compare-pick": ui_gen_compare_pick,
    "gen-compare-flaw": ui_gen_compare_flaw,
    "gen-compare-hide": lambda b: ui_gen_compare_hide(),
    "gen-compare-estimate": lambda b: ui_gen_compare_estimate(),
    "gen-saveway": lambda b: ui_gen_saveway(b),
    "gen-remember": ui_gen_remember,
    "gen-import": lambda b: ui_gen_import(b),
    "models-seen": lambda b: ui_models_seen(b),
    "models-set-save": lambda b: ui_models_set_save(b),
    "models-set-apply": lambda b: ui_models_set_apply(b),
    "models-set-delete": lambda b: ui_models_set_delete(b),
    "models-set-standard": lambda b: ui_models_set_standard(b),
    "save-token": lambda b: ui_save_token(b),
    "models-add": lambda b: ui_models_add(b),
    "models-import": lambda b: ui_models_import(b),
    "models-update": lambda b: ui_models_update(b),
    "models-remove": lambda b: ui_models_remove(b),
    "models-undo-remove": lambda b: ui_models_undo_remove(),
    "models-select-all": lambda b: ui_models_select_all(b),
    "models-check": lambda b: ui_models_check(),
    "models-updates": lambda b: ui_models_updates(),
    "models-take-update": lambda b: ui_models_take_update(b),
    "models-take-alt": lambda b: ui_models_take_alt(b),
    "models-cancel": lambda b: ui_models_cancel(b),
    "models-stop-all": lambda b: ui_models_stop_all(b),
    "models-inventory": lambda b: ui_models_inventory(b),
    "models-keep": lambda b: ui_models_keep(b),
    "models-adopt": lambda b: ui_models_adopt(b),
    "models-download": lambda b: ui_models_download(b),
    "models-delete-remote": lambda b: ui_models_delete_remote(b),
    "civitai-browse": lambda b: ui_civitai_browse(b),
    "civitai-bases": lambda b: ui_civitai_bases(),
    "civitai-site": lambda b: ui_save_civitai_site(b),
    "identify-model": lambda b: ui_identify_model(b),
    "maker-notes": lambda b: ui_maker_notes(b),
    "identify-lora": lambda b: ui_identify_lora(b),
    "res4lyf": lambda b: ui_save_res4lyf(b),
    "gguf": lambda b: ui_save_gguf(b),
    "gguf-latest": lambda b: ui_gguf_latest(),
    "gguf-use": lambda b: ui_gguf_use(b),
    "auto-identify": lambda b: ui_save_auto_identify(b),
    "check-downloads": lambda b: ui_save_check_downloads(b),
    "remove-samples": lambda b: ui_save_remove_samples(b),
    "res4lyf-latest": lambda b: ui_res4lyf_latest(),
    "res4lyf-use": lambda b: ui_res4lyf_use(b),
    "attention": lambda b: ui_save_attention(b),
    "attention-check": lambda b: ui_attention_check(),
    "install-sage": lambda b: ui_install_sage(),
    "balance-alert": lambda b: ui_save_balance_alert(b),
    "accept-disclaimer": lambda b: ui_accept_disclaimer(),
    "models-get": lambda b: ui_models_get(b),
}

_server = {"obj": None}


def ui_shutdown():
    """Asked to stop, by a newer SMACLE that wants to take over."""
    print("A newer SMACLE is taking over; this one stops.")
    ui_close_tunnel()
    close_lasting()
    if _server["obj"] is not None:
        threading.Thread(target=_server["obj"].shutdown, daemon=True).start()
    return "stopping"


def _read_lock():
    try:
        return json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _smacle_answers():
    """True if a SMACLE screen really answers on the port (not just a stale lock file)."""
    try:
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with direct.open("http://127.0.0.1:%d/api/state" % UI_PORT, timeout=3) as resp:
            return resp.status == 200
    except Exception:
        return False


def _bind_with_wait(seconds, message):
    """Retry binding while the port is still held; print the message once."""
    print(message)
    for _ in range(seconds * 2):
        time.sleep(0.5)
        try:
            return _ExclusiveServer(("127.0.0.1", UI_PORT), UiHandler)
        except OSError:
            continue
    return None


def _ask_old_smacle_to_stop(lock):
    req = urllib.request.Request("http://127.0.0.1:%d/api/shutdown" % UI_PORT, data=b"{}", method="POST")
    req.add_header("X-Smacle-Token", lock.get("token", ""))
    req.add_header("Content-Type", "application/json")
    try:
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with direct.open(req, timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


class UiHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the window and terminal.txt quiet

    def _local_only(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _send(self, code, body, kind="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Smacle-Session", SESSION_ID)
        self.send_header("X-Frame-Options", "DENY")                       # no other page may show SMACLE in a frame
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._local_only():
            return self._send(403, "{}")
        if self.path == "/":
            return self._send(200, UI_PAGE.replace("__TOKEN__", UI_TOKEN).replace("__SESSION__", SESSION_ID)
                              .replace("__VERSION__", VERSION).replace("__DISCLAIMER__", DISCLAIMER_HTML).replace("__KOFI__", KOFI_HTML), "text/html")
        if self.path == "/api/state":
            return self._json(lambda: {
                "setup": ui_setup_state(),
                "tunnel": ui_tunnel_state(),
                "auto_stop": ui_auto_stop_state(),
                "fetch": ui_fetch_state(),
                "res4lyf": res4lyf_wanted(),
                "gguf": gguf_wanted(),
                "auto_identify": auto_identify_wanted(),
                "check_downloads": check_downloads_wanted(),
                "remove_samples": remove_samples_wanted(),
                "identify_notice_seen": "identify" in load_settings().get("notices_seen", []),
                "res4lyf_newest": res4lyf_commit() != RES4LYF_COMMIT,
                "attention": attention_choice(),
                "attention_used": _attention() if _tunnel["ready"] else None,
                "attentions": {k: [v[0], v[3], bool(v[2])] for k, v in ATTENTIONS.items()},
                "balance_alert": balance_alert(),
                "civitai_site": civitai_site(),
                "disclaimer_accepted": DISCLAIMER_FILE.is_file(),
                "autostart": load_settings().get("autostart"),
                "outputs_folder": str(outputs_folder()),
            })
        if self.path == "/api/instances":
            return self._json(ui_instances)
        if self.path == "/api/costs":
            return self._json(ui_costs)
        if self.path == "/logs":
            return self._send(200, LOGS_PAGE.replace("__TOKEN__", UI_TOKEN).replace("__SESSION__", SESSION_ID)
                              .replace("__VERSION__", VERSION).replace("__DISCLAIMER__", DISCLAIMER_HTML), "text/html")
        if self.path == "/tekk":
            return self._send(200, TEKK_PAGE.replace("__VERSION__", VERSION).replace("__DISCLAIMER__", DISCLAIMER_HTML),
                              "text/html")
        if self.path == "/compare":
            return self._send(200, COMPARE_PAGE.replace("__TOKEN__", UI_TOKEN).replace("__SESSION__", SESSION_ID)
                              .replace("__VERSION__", VERSION).replace("__DISCLAIMER__", DISCLAIMER_HTML), "text/html")
        if self.path == "/generate":
            return self._send(200, GEN_PAGE.replace("__TOKEN__", UI_TOKEN).replace("__SESSION__", SESSION_ID)
                              .replace("__VERSION__", VERSION).replace("__DISCLAIMER__", DISCLAIMER_HTML).replace("__KOFI__", KOFI_HTML), "text/html")
        route, _, query = self.path.partition("?")
        if route == "/api/models":
            return self._json(ui_models_state)
        if route == "/api/models/export":
            data = models_export_text().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="smacle-models.conf"')
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Smacle-Session", SESSION_ID)
            self.end_headers()
            self.wfile.write(data)
            return
        if route == "/api/gen/options":
            return self._json(ui_gen_options)
        if route == "/api/gen/status":
            return self._json(ui_gen_status)
        if route == "/api/gen/preview":
            image = _gen["preview"]
            return self._send(200, image, "image/jpeg") if image else self._send(404, "{}")
        if route == "/api/gen/image":
            path = gen_image_file(urllib.parse.parse_qs(query).get("path", [""])[0])
            if path is None:
                return self._send(404, "{}")
            kind = {".png": "image/png", ".webp": "image/webp"}.get(path.suffix.lower(), "image/jpeg")
            return self._send(200, path.read_bytes(), kind)
        return self._send(404, "{}")

    def do_POST(self):
        if not self._local_only() or self.headers.get("X-Smacle-Token") != UI_TOKEN:
            return self._send(403, json.dumps({"error": "Not allowed."}))
        name = self.path[len("/api/"):] if self.path.startswith("/api/") else ""
        if name not in UI_ACTIONS:
            return self._send(404, "{}")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            body = {}
        return self._json(lambda: UI_ACTIONS[name](body))

    def _json(self, fn):
        try:
            result = fn()
            payload = {"ok": True, "result": result}
            code = 200
        except UiError as err:
            payload, code = {"ok": False, "error": str(err)}, 200
        except Exception as err:  # unexpected: still answer in plain language
            payload, code = {"ok": False, "error": "Unexpected problem: %s" % err}, 200
        return self._send(code, json.dumps(payload))


class _ExclusiveServer(http.server.ThreadingHTTPServer):
    """Only one SMACLE may own the port.
    Windows: Python's default sets SO_REUSEADDR, which there lets several servers
    share a port (an old SMACLE kept answering), so it is switched off; Windows'
    default then refuses a second listener. SO_EXCLUSIVEADDRUSE is deliberately
    not used: it blocks a restart until old connections have fully closed.
    Linux/macOS: SO_REUSEADDR never allows two listeners there and lets a restart
    reuse the port straight away, so it stays on."""
    allow_reuse_address = not sys.platform.startswith("win")
    daemon_threads = True

    def handle_error(self, request, client_address):
        # The browser closing a connection halfway (refresh, closed tab) is harmless:
        # keep it out of the window and terminal.txt. Anything else is still shown.
        if isinstance(sys.exc_info()[1], (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


def cmd_ui(extra_page=""):
    """SMACLE's screen. extra_page: a page opened next to it (the easter egg, `smacle.bat -tekk`)."""
    url = "http://127.0.0.1:%d" % UI_PORT
    try:
        server = _ExclusiveServer(("127.0.0.1", UI_PORT), UiHandler)
    except OSError:
        lock = _read_lock()
        old = lock.get("version")
        server = None
        if not _smacle_answers():
            # Nothing answers: the port is only still held for a moment (for
            # example right after closing SMACLE's window), or by another program.
            server = _bind_with_wait(30, "Waiting for the port to become free ...")
            if server is None:
                print("Port %d is in use by another program. Close it, then start SMACLE again." % UI_PORT)
                time.sleep(8)
                return
        elif old and old != VERSION and _ask_old_smacle_to_stop(lock):
            server = _bind_with_wait(30, "Asked the older SMACLE %s to stop; waiting for it ..." % old)
            if server is not None:
                print("Replaced SMACLE %s with %s." % (old, VERSION))
        if server is None:
            if old == VERSION:
                print("SMACLE %s is already running in another window. Opening its screen." % VERSION)
            else:
                print("Another SMACLE is already running and could not be replaced automatically.")
                print("Close all SMACLE windows, then start again.")
            webbrowser.open(url + extra_page)
            time.sleep(3)
            return
    _server["obj"] = server
    try:
        write_private(LOCK_FILE, json.dumps({"version": VERSION, "token": UI_TOKEN, "pid": os.getpid()}))
    except OSError:
        pass
    threading.Thread(target=auto_stop_loop, daemon=True).start()
    threading.Thread(target=auto_fetch_loop, daemon=True).start()
    print("SMACLE is running. Its screen is open in your browser: %s" % url)
    try:
        _drop_twins()
    except Exception as err:
        print("Models: could not check the list for double entries (%s)." % err)
    print("Keep this window open while you use SMACLE; close it to stop SMACLE.")
    def _open_pages():
        webbrowser.open(url)                    # the main screen always opens
        page = autostart_page(url)
        if page != url:                         # auto-start: SMACLE Generate in a tab of its own, next to it
            time.sleep(1)
            webbrowser.open(page)
        if extra_page:
            time.sleep(1)
            webbrowser.open(url + extra_page)
    threading.Timer(0.5, _open_pages).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        ui_close_tunnel()
        close_lasting()
        server.server_close()
        if _read_lock().get("token") == UI_TOKEN:   # only remove our own lock
            try:
                LOCK_FILE.unlink()
            except OSError:
                pass


DISCLAIMER_HTML = """<b>Disclaimer.</b> SMACLE is provided "as is", without warranty of any kind. You, the end user,
    are solely responsible for your actions, your input and your output, including all costs on your
    Vast.ai account and anything you generate. The authors accept no liability of any kind.
    Your use of Vast.ai is governed by Vast.ai's own terms of service. SMACLE is an independent
    tool and is not affiliated with or endorsed by Vast.ai. SMACLE is not an official Stability Matrix product; it is its own program, to be used by itself as a simple text-to-image tool (SMACLE Generate), and built so that Stability Matrix's Inference can use it through a package of its own, which does not exist yet."""


# An easter egg (0.70.0; the author's wish, 22 Nov 2026): `smacle.bat -tekk` opens a little snake game next to the
# screen. It runs in the browser on this PC only: no instance, no cost. Calm on purpose (rule 10): it moves in steps,
# nothing flashes, and the game-over notice simply appears.
LOGS_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE logs</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui, "Segoe UI", sans-serif; }
  main { max-width:1200px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:22px; margin:4px 0 2px; }
  .sub { color:var(--muted); margin:0 0 14px; font-size:13px; }
  a { color:var(--accent); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .grow { flex:1 1 220px; }
  .muted { color:var(--muted); font-size:13px; }
  .bad { color:var(--bad); }
  button { font:inherit; font-size:13px; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:4px 10px; cursor:pointer; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(460px, 1fr)); gap:14px; margin-top:14px; }
  .wide { grid-column:1 / -1; }
  .pane h2 { font-size:15px; margin:0; }
  .pane .about { margin:2px 0 8px; }
  pre.log { margin:0; height:300px; overflow:auto; background:var(--bg); border:1px solid var(--line); border-radius:7px;
            padding:8px 10px; font:12px/1.45 ui-monospace, Consolas, "Cascadia Mono", monospace;
            white-space:pre-wrap; overflow-wrap:anywhere; }
  .wide pre.log { height:380px; }
  footer { color:var(--muted); font-size:12px; margin-top:18px; border-top:1px solid var(--line); padding-top:10px; }
  @media (max-width:520px) { .grid { grid-template-columns:1fr; } }
</style>
</head>
<body>
<main>
  <h1>SMACLE logs</h1>
  <p class="sub">version __VERSION__ &middot; <a href="/">Main SMACLE screen</a></p>
  <div class="card">
    <div class="row">
      <label class="row" style="gap:6px"><input type="checkbox" id="pause"> Pause updates</label>
      <button onclick="refreshAll(true)">Refresh now</button>
      <span class="muted grow" id="status">Loading…</span>
    </div>
    <p class="muted" style="margin:8px 0 0">SMACLE's own log is updated every 3 seconds, the instance's logs every 15
      seconds, and only while this page is in view. Each box keeps your place when you scroll up; at the bottom it
      follows the newest lines. Logs can contain instance numbers, addresses and model names: read them before you
      share them. Tokens and keys are shown as [hidden], your prompts as &lt;prompt&gt;.</p>
  </div>
  <div class="grid" id="panes"></div>
  <footer>__DISCLAIMER__</footer>
</main>
<script>
const TOKEN = "__TOKEN__";
const SESSION = "__SESSION__";
async function act(name, body) {
  const r = await fetch("/api/" + name, { method: "POST",
    headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body || {}) });
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  const j = await r.json();
  if (!j.ok) throw new Error(j.error);
  return j.result;
}
const panes = {};
function pane(key, title, about, wide) {
  if (panes[key]) return panes[key];
  const card = document.createElement("section");
  card.className = "card pane" + (wide ? " wide" : "");
  const head = document.createElement("div"); head.className = "row";
  const h = document.createElement("h2"); h.className = "grow"; h.textContent = title;
  const copy = document.createElement("button"); copy.textContent = "Copy";
  const end = document.createElement("button"); end.textContent = "To the newest";
  head.append(h, copy, end);
  const p = document.createElement("div"); p.className = "muted about"; p.textContent = about;
  const pre = document.createElement("pre"); pre.className = "log"; pre.textContent = "…";
  copy.onclick = () => navigator.clipboard.writeText(pre.textContent).then(() => { copy.textContent = "Copied"; setTimeout(() => copy.textContent = "Copy", 1500); }, () => {});
  end.onclick = () => { pre.scrollTop = pre.scrollHeight; };
  card.append(head, p, pre);
  document.getElementById("panes").appendChild(card);
  return (panes[key] = { card, pre });
}
function setText(key, text) {
  const pre = panes[key].pre;
  const atEnd = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 30 || pre.textContent === "…";
  if (pre.textContent !== text) { pre.textContent = text; if (atEnd) pre.scrollTop = pre.scrollHeight; }
}
function dropInstancePanes(keep) {
  for (const key of Object.keys(panes))
    if (key.startsWith("i:") && !keep.has(key)) { panes[key].card.remove(); delete panes[key]; }
}
let localAt = "", instAt = "", instProblem = "";
function showStatus() {
  document.getElementById("status").innerHTML = (localAt ? "This PC: " + localAt : "") +
    (instAt ? " &middot; instance: " + instAt : "") + (instProblem ? ' &middot; <span class="bad"></span>' : "");
  if (instProblem) document.querySelector("#status .bad").textContent = instProblem;
}
async function loadLocal() {
  pane("local", "SMACLE on this PC", "SMACLE's own log (terminal.txt next to smacle.py): what it did, and why something did not work.", true);
  try {
    const r = await act("logs-local");
    setText("local", r.text || r.note || "(empty)");
    localAt = new Date().toLocaleTimeString();
  } catch (e) { localAt = "no answer (" + e.message + ")"; }
  showStatus();
}
async function loadInstance() {
  try {
    const r = await act("logs-instance");
    if (!r.instance) {
      dropInstancePanes(new Set(["i:none"]));
      pane("i:none", "The instance", "The logs on the rented machine.", true);
      setText("i:none", r.note);
    } else {
      const keep = new Set(r.sections.map(s => "i:" + s.key));
      dropInstancePanes(keep);
      for (const s of r.sections) {
        pane("i:" + s.key, s.title, s.about, s.key === "comfyui");
        setText("i:" + s.key, s.text || "(empty)");
      }
    }
    instAt = new Date().toLocaleTimeString() + (r.instance ? " (instance " + r.instance + ")" : "");
    instProblem = "";
  } catch (e) { instProblem = e.message + " The boxes show the last answer."; }
  showStatus();
}
let tick = 0;
async function refreshAll(force) {
  if (!force && (document.hidden || document.getElementById("pause").checked)) return;
  tick += 1;
  await loadLocal();
  if (force || tick === 1 || tick % 5 === 0) await loadInstance();
}
refreshAll(true);
setInterval(() => refreshAll(false), 3000);
</script>
</body>
</html>
"""


# The comparison's own screen (0.87.1, the author: in Generate's right-hand column the grid did not fit). Opened by
# itself in a tab of its own when a comparison starts, and from a link in Generate's Compare card.
COMPARE_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE comparison</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui, "Segoe UI", sans-serif; }
  main { max-width:1800px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:22px; margin:4px 0 2px; }
  .sub { color:var(--muted); margin:0 0 14px; font-size:13px; }
  a { color:var(--accent); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; margin-bottom:14px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .grow { flex:1 1 220px; }
  .muted { color:var(--muted); font-size:13px; }
  button { font:inherit; font-size:13px; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:4px 10px; cursor:pointer; }
  #grid { overflow-x:auto; }
  #grid table { border-collapse:collapse; margin:0 auto; }
  #grid th { padding:4px; text-align:center; font-size:18px; }
  #grid th .name { font-weight:normal; font-size:12px; color:var(--muted); overflow-wrap:anywhere; }
  #grid td { padding:4px; vertical-align:top; }
  #grid td.seed { color:var(--muted); font-size:12px; padding-right:8px; max-width:120px; }
  #grid td.seed b { color:var(--ink); font-size:13px; }
  #grid img { display:block; width:100%; border-radius:6px; cursor:zoom-in; }
  #grid .cell { position:relative; }
  #grid .pickable img { cursor:pointer; }
  #grid .full { position:absolute; top:6px; right:6px; background:rgba(0,0,0,.55); color:#fff; border-radius:5px;
                padding:0 7px; text-decoration:none; font-size:15px; line-height:24px; }
  #grid .picked img { outline:4px solid var(--accent); outline-offset:-4px; }
  #grid .badge { position:absolute; left:6px; top:6px; background:var(--accent); color:#fff; border-radius:5px;
                 padding:0 7px; font-size:12px; line-height:22px; }
  #legend p { margin:4px 0; font-size:13px; }
  /* 0.92.0: the full-size view with a caption and keys; a red cross per image */
  .lightbox .cap { margin-top:8px; font-size:13px; display:flex; flex-wrap:wrap; gap:6px 12px; align-items:center; }
  .lightbox .keys { color:var(--muted); font-size:12px; margin-top:4px; }
  .lightbox .tag { border-radius:5px; padding:0 7px; color:#fff; font-size:12px; line-height:22px; }
  /* 0.95.0 (the author: "the crosses cover the problem"): an open, numbered ring around the spot, so the flaw stays
     visible; the reason goes in words next to it and under the image */
  .spot { position:absolute; transform:translate(-50%, -50%); width:26px; height:26px; border:3px solid var(--bad);
          border-radius:50%; box-shadow:0 0 0 2px #fff, inset 0 0 0 1px #fff; pointer-events:none; }
  .spot .n { position:absolute; right:-12px; top:-13px; min-width:17px; height:17px; padding:0 4px; border-radius:9px;
             background:var(--bad); color:#fff; font:bold 11px/17px system-ui, sans-serif; text-align:center; font-style:normal; }
  #grid .spot { width:16px; height:16px; border-width:2px; }
  #grid .spot .n { right:-9px; top:-10px; min-width:13px; height:13px; font-size:9px; line-height:13px; padding:0 2px; }
  .lightbox .spot { width:46px; height:46px; pointer-events:auto; cursor:pointer; }
  .lightbox .spot.sel { box-shadow:0 0 0 2px #fff, 0 0 0 5px var(--accent); }
  .spot .w { position:absolute; left:100%; top:50%; transform:translateY(-50%); margin-left:10px; font-size:13px;
             font-weight:600; white-space:nowrap; background:rgba(255,255,255,.9); color:var(--bad); border-radius:4px;
             padding:0 5px; font-style:normal; }
  #grid .spot .w { display:none; }
  .lightbox .stage { position:relative; display:inline-block; }
  .lightbox .stage img { cursor:crosshair; }
  /* the caption, the reasons and the keys wrap to the image's width instead of widening the panel */
  .lightbox .cap, .lightbox .keys { width:0; min-width:100%; }
  .lightbox .why { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:6px; width:0; min-width:100%; }
  .lightbox .notes { margin-top:4px; font-size:13px; color:var(--bad); width:0; min-width:100%; min-height:1.5em; }
  #lbword { flex:1 1 220px; max-width:360px; }
  /* 0.89.4 (the author): full size floats over the page, as in SMACLE Generate */
  .lightbox { position:fixed; inset:0; z-index:50; background:rgba(0,0,0,.4); display:flex; align-items:center;
              justify-content:center; }
  .lightbox .panel { position:relative; background:var(--card); border:1px solid var(--line); border-radius:12px;
              padding:10px; box-shadow:0 10px 40px rgba(0,0,0,.45); max-width:92vw; }
  .lightbox img { max-width:calc(92vw - 20px); max-height:calc(92vh - 150px); height:calc(92vh - 150px); width:auto;
              object-fit:contain; display:block; border-radius:6px; }
  .lightbox .x { position:absolute; top:-12px; right:-12px; width:28px; height:28px; border-radius:50%; padding:0;
              line-height:26px; text-align:center; font-size:18px; }
  #steps { margin:8px 0 0; padding-left:20px; font-size:14px; }
  #steps li { margin:3px 0; color:var(--muted); }
  #steps li.now { color:var(--ink); font-weight:600; }
  #steps li.ok { color:var(--ok); }
  button:disabled { opacity:.5; cursor:not-allowed; }
  .wait { border:1px dashed var(--line); border-radius:6px; display:flex; align-items:center; justify-content:center;
          color:var(--muted); font-size:13px; aspect-ratio:var(--ratio, 2 / 3); }
  footer { color:var(--muted); font-size:12px; margin-top:18px; border-top:1px solid var(--line); padding-top:10px; }
</style>
</head>
<body>
<main>
  <h1>SMACLE comparison</h1>
  <p class="sub">version __VERSION__ &middot; <a href="/generate">SMACLE Generate</a> &middot; <a href="/">Main SMACLE screen</a></p>
  <div class="card">
    <div class="row"><b class="grow" id="progress">Looking for a comparison…</b>
      <button onclick="reveal()" id="reveal" style="display:none">Show which is which</button>
      <button onclick="hideNames()" id="hide" style="display:none" title="Blind again: the letters lose their names, and you can pick again">Hide the names again</button>
      <button onclick="saveGrid()" id="save" style="display:none" title="One image of the grid at the images' own size: letters and seeds, names only after Show which is which, no settings">Save as one image</button>
      <button onclick="saveGrid(true)" id="savejudged" style="display:none" title="The same, with your picks and numbered marks drawn on it and the reasons under each image: to keep, or to hand to someone or to a language model">Save with my picks and marks</button></div>
    <ol id="steps" style="display:none"></ol>
    <div class="muted" id="key" style="margin-top:6px"></div>
    <div id="tally" style="margin-top:6px; font-size:14px"></div>
    <div id="flawtally" style="margin-top:4px; font-size:14px"></div>
    <div class="muted" id="saved" style="margin-top:4px"></div>
  </div>
  <div class="card"><div id="grid"></div><div id="legend" class="muted"></div></div>
  <footer>__DISCLAIMER__</footer>
</main>
<script>
const TOKEN = "__TOKEN__";
const SESSION = "__SESSION__";
function esc(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
async function call(path, opts) {
  const r = await fetch(path, opts);
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  const j = await r.json();
  if (!j.ok) throw new Error(j.error);
  return j.result;
}
const act = (name, body) => call("/api/" + name, { method: "POST",
  headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body || {}) });
let shown = "", last = null;
function imgUrl(r) { return "/api/gen/image?path=" + encodeURIComponent(r.path); }
const cellKey = (r) => (r.cmp.row || "0/" + r.cmp.seed) + "|" + r.cmp.letter;
function draw(st) {
  const c = st.compare;
  if (!c) { document.getElementById("progress").textContent = "No comparison yet: start one in SMACLE Generate, under Compare " +
    "text encoders or checkpoints. (SMACLE forgets a comparison when it is restarted; its images stay in your folder.)"; document.title = "SMACLE comparison"; return; }
  const done = {};
  st.results.forEach(r => { if (r.cmp && r.cmp.run === c.run) done[cellKey(r)] = r; });
  last = { c, done };
  const n = Object.keys(done).length, width = Math.max(120, Math.min(440, Math.floor((window.innerWidth - 170) / c.letters.length) - 8));
  // 0.87.2 (the author: "I can't see whether it is done"): done, busy or stopped, also in the tab's title
  const state = n >= c.total ? "done" : c.waiting ? "busy" : "stopped";
  const key = c.run + ":" + n + ":" + state + ":" + (c.names ? 1 : 0) + ":" + (c.peeked ? 1 : 0) + ":" + width + ":" + JSON.stringify(c.picks) + ":" + JSON.stringify(c.flaws || {});
  if (key === shown) return;
  shown = key;
  const pr = document.getElementById("progress");
  pr.textContent = state === "done" ? "Done: all " + c.total + " images are in." : state === "busy" ? n + " of " + c.total +
    " done · making the rest…" : "Stopped at " + n + " of " + c.total + ": the rest was not made (stopped, or an error; SMACLE Generate says which).";
  pr.style.color = state === "done" ? "var(--ok)" : state === "stopped" ? "var(--warn)" : "";
  document.title = (state === "done" ? "✓ " : state === "busy" ? "(" + n + "/" + c.total + ") " : "") + "SMACLE comparison";
  document.getElementById("reveal").style.display = c.names ? "none" : "";
  document.getElementById("hide").style.display = c.names && c.blind ? "" : "none";
  document.getElementById("save").style.display = n ? "" : "none";
  document.getElementById("savejudged").style.display = n && (Object.keys(c.picks || {}).length || Object.keys(c.flaws || {}).length) ? "" : "none";
  // 0.88.0: a winner per row, picked blind (as in PartiPrompts comparisons: which image fits the prompt best)
  const picking = c.blind && !c.names;
  const thing = c.what === "checkpoints" ? "checkpoint" : "encoder", both = c.what === "both";
  document.getElementById("key").textContent = picking ? (both ? "A letter is a checkpoint and a digit a text encoder, each in a " +
    "random order: C2 is checkpoint C with encoder 2. One block per encoder. " : "The letters A, B, C… are the " + thing + "s in a random order. ") +
    "\u201cSave as one image\u201d keeps it blind and leaves your picks off; the images in your folder carry their settings." +
    (c.peeked ? " (The names were shown once in between, so this is no longer fully blind.)" : "") : "";
  const picks = c.picks || {}, tally = {};
  c.letters.forEach(l => tally[l] = 0);
  Object.values(picks).forEach(l => tally[l] = (tally[l] || 0) + 1);
  const picked = Object.keys(picks).length, left = c.rows.length - picked;
  // 0.88.4 (the author pressed "Show which is which" too early): the steps in order, and that button only once every
  // row has a pick
  const steps = [
    [state === "done", state === "busy", state === "done" ? "All images are in." : "Wait until all images are in (" + n + " of " + c.total + ")."],
    [!left, state === "done" && left > 0, "Click the best image in each row (\u2922 opens it full size: arrow keys go through them, a click on the image puts a numbered mark where something is off and asks why, F picks; click again to change). " +
      (left ? (left === 1 ? "1 row" : left + " rows") + " still to pick." : "Every row has a pick.")],
    [false, !left, "Press \u201cShow which is which\u201d to see which " + (both ? "checkpoint and encoder each code is" : thing + " each letter is") + ", and which won your picks."]];
  const stepsBox = document.getElementById("steps");
  stepsBox.style.display = picking ? "" : "none";
  stepsBox.innerHTML = steps.map(([ok, now, t]) => '<li class="' + (ok ? "ok" : now ? "now" : "") + '">' + (ok ? "\u2713 " : "") + esc(t) + "</li>").join("");
  const rv = document.getElementById("reveal");
  rv.disabled = picking && left > 0;
  rv.textContent = picking && left > 0 ? "Show which is which (pick " + left + " more first)" : "Show which is which";
  document.getElementById("tally").innerHTML = !c.blind ? "" : !picked ? (picking ? "" : "No picks were made before the names were shown.") :
    "<b>" + (c.names ? "Your blind picks" : "Your picks") + ":</b> " + c.letters.slice().sort((x, y) => tally[y] - tally[x])
      .map(l => esc(l) + (c.names ? " (" + esc(c.names[l]) + ")" : "") + " " + tally[l]).join(" &middot; ") +
    ' <span class="muted">(' + picked + " of " + c.rows.length + " rows)</span>" + (both ? axisTally(c, picks) : "");
  // 0.90.0: in a crossed comparison a gap before each new encoder's block
  const gap = l => both && c.letters.indexOf(l) > 0 && c.letters[c.letters.indexOf(l) - 1].slice(1) !== l.slice(1) ? ' style="padding-left:22px"' : "";
  const head = l => esc(l) + (c.names ? '<div class="name">' + esc(c.names[l]) + "</div>" : "");
  // 0.93.0: crosses on the spot of a flaw, set in the full-size view (a click on the image), kept like the picks
  const flaws = c.flaws || {};
  const cross = (row, l) => (flaws[row.key + "|" + l] || []).map(([x, y, w], i) =>
    '<span class="spot" title="' + (i + 1) + (w ? " " + esc(w) : "") + '" style="left:' + (x * 100) + "%; top:" + (y * 100) + '%"><i class="n">' + (i + 1) + "</i></span>").join("");
  const cell = (row, l) => { const r = done[row.key + "|" + l];
    if (!r) return "<td" + gap(l) + '><div class="wait"' + (row.size ? ' style="aspect-ratio:' + Number(row.size[0]) + " / " + Number(row.size[1]) + '"' : "") + ">…</div></td>";
    const on = picks[row.key] === l, url = imgUrl(r), at = "'" + esc(row.key) + "','" + esc(l) + "'";
    if (!picking) return "<td" + gap(l) + '><div class="cell' + (on ? " picked" : "") + '">' + (on ? '<span class="badge">★ pick</span>' : "") +
      '<img src="' + url + '" onload="ratio(this)" title="Full size (arrow keys to go through them)" onclick="openAt(' + at + ')">' + cross(row, l) + "</div></td>";
    return "<td" + gap(l) + '><div class="cell pickable' + (on ? " picked" : "") + '">' + (on ? '<span class="badge">★ pick</span>' : "") +
      '<img src="' + url + '" onload="ratio(this)" title="Pick this one as the best of its row" onclick="pick(' + at + ')">' +
      '<a class="full" href="' + url + '" title="Full size: arrow keys go through them, a click on the image marks a flaw, F picks" onclick="openAt(' + at + '); return false;">⤢</a>' +
      cross(row, l) + "</div></td>"; };
  document.getElementById("grid").innerHTML = "<table><tr><th></th>" + c.letters.map(l => '<th style="width:' + width + 'px' + (gap(l) ? "; padding-left:22px" : "") + '">' + head(l) + "</th>").join("") + "</tr>" +
    c.rows.map(row => '<tr><td class="seed"><b>' + esc(row.label) + "</b><br>seed " + esc(row.seed) + frameNote(row, "<br>") + "</td>" +
      c.letters.map(l => cell(row, l)).join("") + "</tr>").join("") + "</table>";
  const fl = [].concat(...Object.entries(flaws).map(([k, v]) => v.map(() => k.split("|")[1]))), per = {};
  fl.forEach(l => per[l] = (per[l] || 0) + 1);
  const axisFlaws = pos => { const t = {}; fl.forEach(l => t[l[pos]] = (t[l[pos]] || 0) + 1);
    return Object.keys(t).sort((x, y) => t[y] - t[x] || (x < y ? -1 : 1)).map(k => esc(k) + (c.axes ? " (" + esc(c.axes[k]) + ")" : "") + ": " + t[k]).join(" &middot; "); };
  document.getElementById("flawtally").innerHTML = !fl.length ? "" : '<b style="color:var(--bad)">Flaws (marked):</b> ' +
    Object.keys(per).sort((x, y) => per[y] - per[x] || (x < y ? -1 : 1)).map(l => esc(l) + (c.names ? " (" + esc(c.names[l]) + ")" : "") + " " + per[l]).join(" &middot; ") +
    (both ? "<br><b>Per checkpoint:</b> " + axisFlaws(0) + "<br><b>Per text encoder:</b> " + axisFlaws(1) : "") +
    ' <span class="muted">(fewer is better)</span>' + consistency(c, done, flaws, both);
  if (lb) lbShow();
  document.getElementById("legend").innerHTML = Object.entries(c.legend || {}).map(([l, t]) => "<p><b>" + esc(l) + ":</b> " + esc(t) + "</p>").join("");
}
// 0.90.0: in a crossed comparison the picks also added up per checkpoint (letter) and per text encoder (digit)
function axisTally(c, picks) {
  const per = (pos, label) => { const t = {};
    c.letters.forEach(l => t[l[pos]] = 0);
    Object.values(picks).forEach(l => t[l[pos]] = (t[l[pos]] || 0) + 1);
    return "<br><b>" + label + ":</b> " + Object.keys(t).sort((x, y) => t[y] - t[x] || (x < y ? -1 : 1))
      .map(k => esc(k) + (c.axes ? " (" + esc(c.axes[k]) + ")" : "") + ": " + t[k]).join(" &middot; "); };
  return per(0, "Per checkpoint") + per(1, "Per text encoder");
}
// 0.94.0 (the author): how many images came out without a mark (a cross until 0.95.0), per model; a steady model and one that varies per
// seed (a base model) show it differently from the picks
function consistency(c, done, flaws, both) {
  const tally = (keyOf) => { const t = {};
    c.rows.forEach(row => c.letters.forEach(l => { if (!done[row.key + "|" + l]) return;
      const k = keyOf(l), e = t[k] = t[k] || [0, 0]; e[1]++; if (!(flaws[row.key + "|" + l] || []).length) e[0]++; }));
    return Object.keys(t).sort((x, y) => t[y][0] / t[y][1] - t[x][0] / t[x][1] || (x < y ? -1 : 1))
      .map(k => esc(k) + (c.names && !both ? " (" + esc(c.names[k]) + ")" : c.axes && both ? " (" + esc(c.axes[k] || "") + ")" : "") + " " + t[k][0] + " of " + t[k][1]).join(" &middot; "); };
  return "<br><b>Without a mark:</b> " + (both ? "per checkpoint " + tally(l => l[0]) + "<br><b>Without a mark:</b> per text encoder " + tally(l => l[1]) : tally(l => l)) +
    ' <span class="muted">(more is better: how steady a model is over the seeds)</span>';
}
// 0.92.0 (the author): the full-size view goes through the images with the keyboard, marks a flaw and picks
let lb = null;     // {row, letter, box}
function lbCells() {
  const { c, done } = last, out = [];
  c.rows.forEach((row, ri) => c.letters.forEach((l, li) => { if (done[row.key + "|" + l]) out.push({ row: row.key, letter: l, ri, li }); }));
  return out;
}
function openAt(row, letter) {
  if (!lb) {
    const box = document.createElement("div");
    box.className = "lightbox"; box.title = "Click outside the image, or press Esc, to close";
    box.innerHTML = '<div class="panel"><div class="stage"><img alt=""><div class="spots"></div></div><div class="cap"></div><div class="notes"></div>' +
      '<div class="why"><input id="lbword" maxlength="40" placeholder="Why? A word for the selected mark (optional), Enter to keep">' +
      '<button id="lbdel" title="Take the selected mark away (or press Delete)">Remove this mark</button></div>' +
      '<div class="keys">' +
      "Click the image: a numbered mark where something is off, then type why and press Enter (or just go on with the " +
      "arrow keys) &middot; click a mark to " +
      "change its word &middot; Delete removes the selected mark, X the last one &middot; \u2190 \u2192 images &middot; " +
      "\u2191 \u2193 rows &middot; Shift+\u2190 \u2192 blocks &middot; Ctrl+\u2190 \u2192 first / last &middot; " +
      'F or Enter pick &middot; Esc close</div><button class="x" title="Close">\u00d7</button></div>';
    box.addEventListener("click", e2 => { if (e2.target === box) lbClose(); });
    box.querySelector(".x").addEventListener("click", lbClose);
    box.querySelector(".stage img").addEventListener("click", lbClickImage);
    box.querySelector(".stage img").addEventListener("load", () => lbShow());
    box.querySelector("#lbword").addEventListener("keydown", e2 => {
      e2.stopPropagation();
      if (e2.key === "Escape") { e2.target.blur(); return; }
      // an empty field has nothing for the arrow keys to move through: they go on to the next image straight away
      if (!e2.target.value && e2.key.startsWith("Arrow")) { e2.target.blur(); lbKey(e2, true); return; }
      if (e2.key !== "Enter" || !lb || !last) return;
      const spots = (last.c.flaws || {})[lb.row + "|" + lb.letter] || [], i = lbSelected(spots);
      if (i !== null) flaw(lb.row, lb.letter, { index: i, label: e2.target.value });
      e2.target.blur();
    });
    box.querySelector("#lbdel").addEventListener("click", e2 => { e2.stopPropagation(); lbRemoveSelected(); });
    document.addEventListener("keydown", lbKey);
    document.body.appendChild(box);
    lb = { box };
  }
  if (lb.row !== row || lb.letter !== letter) lb.sel = null;   // a new image: nothing selected
  lb.row = row; lb.letter = letter;
  lbShow();
}
// The selected mark: the one clicked last, or else the last one set
function lbSelected(spots) {
  if (!spots.length) return null;
  return lb.sel !== null && lb.sel !== undefined && lb.sel < spots.length ? lb.sel : spots.length - 1;
}
function lbRemoveSelected() {
  if (!lb || !last) return;
  const spots = (last.c.flaws || {})[lb.row + "|" + lb.letter] || [], i = lbSelected(spots);
  if (i === null || (last.c.blind && last.c.names)) return;
  lb.sel = null;
  flaw(lb.row, lb.letter, { remove: i });
}
function lbClose() { if (!lb) return; lb.box.remove(); document.removeEventListener("keydown", lbKey); lb = null; }
function lbShow() {
  const { c, done } = last, r = done[lb.row + "|" + lb.letter];
  if (!r) return;
  const img = lb.box.querySelector("img");
  if (img.dataset.path !== r.path) { img.src = imgUrl(r); img.dataset.path = r.path; }
  const row = c.rows.find(x => x.key === lb.row) || {}, picked = (c.picks || {})[lb.row] === lb.letter;
  const spots = (c.flaws || {})[lb.row + "|" + lb.letter] || [], marking = !(c.blind && c.names);
  const rect = contentRect(img), layer = lb.box.querySelector(".spots");
  const sel = lbSelected(spots);
  layer.innerHTML = spots.map(([x, y, w], i) => '<span class="spot' + (marking && i === sel ? " sel" : "") + '" title="' +
    (marking ? "Click to select this mark and change its word" : "") + '" style="left:' + (rect.left + x * rect.width) + "px; top:" +
    (rect.top + y * rect.height) + 'px" data-i="' + i + '"><i class="n">' + (i + 1) + "</i>" +
    (w ? '<i class="w">' + esc(w) + "</i>" : "") + "</span>").join("");
  const word = lb.box.querySelector("#lbword"), why = lb.box.querySelector(".why");
  why.style.visibility = marking && spots.length ? "visible" : "hidden";   // its room is kept, so the image does not jump
  if (document.activeElement !== word) word.value = (sel !== null && spots[sel][2]) || "";
  word.placeholder = "Why mark " + (sel === null ? "" : sel + 1) + "? A word (optional), Enter to keep";
  layer.querySelectorAll(".spot").forEach(el => el.addEventListener("click", e2 => { e2.stopPropagation();
    if (!marking) return;
    lb.sel = Number(el.dataset.i); lbShow(); word.focus(); word.select(); }));
  // the reasons in words under the image, so the motivation is there even where a mark is small
  lb.box.querySelector(".notes").innerHTML = spots.length ? spots.map(([x, y, w], i) => "<b>" + (i + 1) + "</b> " + (w ? esc(w) : '<span class="muted">no word</span>')).join(" &middot; ") : "";
  lb.box.querySelector(".cap").innerHTML = "<b>" + esc(lb.letter) + "</b>" + (c.names ? " " + esc(c.names[lb.letter]) : "") +
    '<span class="muted">' + esc(row.label || "") + " &middot; seed " + esc(row.seed) + frameNote(row, " &middot; ") + "</span>" +
    (picked ? '<span class="tag" style="background:var(--accent)">\u2605 pick</span>' : "") +
    (spots.length ? '<span class="tag" style="background:var(--bad)">' + spots.length + (spots.length === 1 ? " mark" : " marks") + "</span>" : "");
}
function lbKey(e, fromWord) {
  if (!lb || !last) return;
  if (!fromWord && e.target && e.target.tagName === "INPUT") return;
  const { c } = last, cells = lbCells(), i = cells.findIndex(x => x.row === lb.row && x.letter === lb.letter);
  if (i < 0) return;
  const here = cells[i], go = x => { if (x) { e.preventDefault(); openAt(x.row, x.letter); } };
  const k = e.key;
  if (k === "Escape") { e.preventDefault(); lbClose(); return; }
  if (k === "x" || k === "X") { e.preventDefault(); lb.sel = null; flaw(here.row, here.letter, { undo: true }); return; }
  if (k === "Delete" || k === "Backspace") { e.preventDefault(); lbRemoveSelected(); return; }
  if (k === "f" || k === "F" || k === "Enter") { e.preventDefault(); if (c.blind && !c.names && (c.picks || {})[here.row] !== here.letter) pick(here.row, here.letter); return; }
  if (k !== "ArrowLeft" && k !== "ArrowRight" && k !== "ArrowUp" && k !== "ArrowDown") return;
  const fwd = k === "ArrowRight" || k === "ArrowDown";
  if (e.ctrlKey || e.metaKey) { if (k === "ArrowLeft" || k === "ArrowRight") go(fwd ? cells[cells.length - 1] : cells[0]); return; }
  if (k === "ArrowUp" || k === "ArrowDown") { go(cells.find(x => x.li === here.li && x.ri === here.ri + (fwd ? 1 : -1))); return; }
  if (e.shiftKey) {
    if (c.what === "both") {          // the first image of the next / previous block in this row
      const block = l => l.slice(1), blocks = [...new Set(c.letters.map(block))], bi = blocks.indexOf(block(here.letter));
      const to = blocks[bi + (fwd ? 1 : -1)];
      go(to === undefined ? null : cells.find(x => x.ri === here.ri && block(x.letter) === to));
    } else go(cells.find(x => x.li === here.li && x.ri === here.ri + (fwd ? 1 : -1)));
    return;
  }
  go(cells[i + (fwd ? 1 : -1)]);
}
// Where the picture itself is inside the <img> (object-fit: contain leaves bands when the box has another shape)
function contentRect(img) {
  const bw = img.clientWidth, bh = img.clientHeight, nw = img.naturalWidth || bw, nh = img.naturalHeight || bh;
  const scale = Math.min(bw / nw, bh / nh), w = nw * scale, h = nh * scale;
  return { left: img.offsetLeft + (bw - w) / 2, top: img.offsetTop + (bh - h) / 2, width: w, height: h };
}
function lbClickImage(e) {
  if (!lb || !last) return;
  const c = last.c;
  if (c.blind && c.names) return;                     // fixed once the names are shown
  const img = e.currentTarget, r = img.getBoundingClientRect(), rect = contentRect(img);
  const x = (e.clientX - r.left - (rect.left - img.offsetLeft)) / rect.width, y = (e.clientY - r.top - (rect.top - img.offsetTop)) / rect.height;
  if (x < 0 || x > 1 || y < 0 || y > 1) return;
  const at = { row: lb.row, letter: lb.letter };
  flaw(at.row, at.letter, { x: Math.round(x * 10000) / 10000, y: Math.round(y * 10000) / 10000 }).then(() => {
    if (!lb || lb.row !== at.row || lb.letter !== at.letter) return;
    lb.sel = null; lbShow();                          // the new mark is the last one, so it is the selected one
    const word = lb.box.querySelector("#lbword"); word.value = ""; word.focus();
  });
}
async function flaw(row, letter, how) {
  try { await act("gen-compare-flaw", Object.assign({ row, letter }, how)); shown = ""; draw(await call("/api/gen/status")); return true; }
  catch (e) { document.getElementById("saved").textContent = e.message; }
}
async function pick(row, letter) {
  const c = last && last.c;
  if (!c) return;
  try { await act("gen-compare-pick", { row, letter: (c.picks || {})[row] === letter ? null : letter }); shown = "";
        draw(await call("/api/gen/status")); }
  catch (e) { document.getElementById("saved").textContent = e.message; }
}
// 0.96.0: a test prompt made in its own frame says so, with its size
function frameNote(row, sep) {
  return row && row.own_frame && row.size ? sep + '<span title="This test prompt was made in the frame it was written for">' +
    Number(row.size[0]) + "\u00d7" + Number(row.size[1]) + ", own frame</span>" : "";
}
// A place still waiting has the shape of the images that are there already
function ratio(img) { document.documentElement.style.setProperty("--ratio", img.naturalWidth + " / " + img.naturalHeight); }
async function poll() {
  try { draw(await call("/api/gen/status")); } catch (e) { document.getElementById("progress").textContent = e.message; }
  setTimeout(poll, document.hidden ? 6000 : 2000);
}
window.addEventListener("resize", () => { shown = ""; if (last) poll(); });
async function reveal() {
  if (document.getElementById("reveal").disabled) return;
  const w = last && last.c.what;
  if (!confirm("Show which " + (w === "both" ? "checkpoint and encoder are behind each code" : (w === "checkpoints" ? "checkpoint" : "encoder") + " is which letter") + "? Your picks stay as they are from then on (you can hide the names again).")) return;
  try { await act("gen-compare-reveal"); shown = ""; draw(await call("/api/gen/status")); } catch (e) {}
}
async function hideNames() { try { await act("gen-compare-hide"); shown = ""; draw(await call("/api/gen/status")); } catch (e) {} }
// 0.87.2 (the author): a contact sheet at the images' own size, to look closely; only a very large sheet is made smaller
const SHEET_MAX = 50e6;     // pixels; 16 images of 832 x 1216 are 16 million
let saving = false;
async function saveGrid(judged) {
  if (!last || saving) return;
  const btn = document.getElementById(judged ? "savejudged" : "save"), label = btn.textContent, note = document.getElementById("saved");
  saving = true; btn.disabled = true; btn.textContent = "Making the image…"; note.textContent = "";
  try {
    const { c, done } = last, imgs = {};
    await Promise.all(Object.entries(done).map(([k, r]) => new Promise(ok => { const i = new Image();
      i.onload = () => { imgs[k] = i; ok(); }; i.onerror = ok; i.src = imgUrl(r); })));
    const any = Object.values(imgs)[0];
    if (!any) { note.textContent = "No image could be read."; return; }
    const cols = c.letters.length;
    // 0.96.0: a test in its own frame makes rows of another shape: every row as high as its own images, every column
    // as wide as the widest image, each image at its own shape (until 0.95.0 all were drawn in the first one's shape)
    const rowNat = c.rows.map(row => { let w = 0, h = 0;
      c.letters.forEach(l => { const im = imgs[row.key + "|" + l]; if (im) { w = Math.max(w, im.naturalWidth); h = Math.max(h, im.naturalHeight); } });
      return w ? [w, h] : (row.size ? [Number(row.size[0]), Number(row.size[1])] : [any.naturalWidth, any.naturalHeight]); });
    const natW = Math.max(...rowNat.map(x => x[0])), natH = rowNat.reduce((sum, x) => sum + x[1], 0);
    const scale = Math.min(1, Math.sqrt(SHEET_MAX / (cols * natW * natH)));
    const cw = Math.round(natW * scale), rowH = rowNat.map(x => Math.round(x[1] * scale));
    const u = Math.max(1, cw / 400);                     // letters and labels grow with the images
    const pad = Math.round(8 * u), left = Math.round(130 * u), top = Math.round((c.names ? 46 : 30) * u);
    const cv = document.createElement("canvas");
    cv.width = left + cols * (cw + pad);
    let g = cv.getContext("2d");
    const wrap = (text, max) => { const out = []; let line = "";
      String(text).split(" ").forEach(w => { const t = line ? line + " " + w : w;
        if (g.measureText(t).width > max && line) { out.push(line); line = w; } else line = t; });
      if (line) out.push(line); return out; };
    g.font = Math.round(13 * u) + "px sans-serif";
    const legend = [];
    Object.entries(c.legend || {}).forEach(([l, t]) => legend.push(...wrap(l + ": " + t, cv.width - Math.round(24 * u))));
    // 0.95.0: in "Save with my picks and marks" every image gets its marks' reasons in words underneath, so a row is
    // as much higher as its longest list of reasons needs
    const notesOf = (row, l) => ((c.flaws || {})[row.key + "|" + l] || []).map(([fx, fy, w], i) => (i + 1) + " " + (w || "\u2014")).join(" \u00b7 ");
    const nlh = Math.round(19 * u);
    g.font = Math.round(14 * u) + "px sans-serif";
    const widthOf = k => imgs[k] ? Math.round(imgs[k].naturalWidth * scale) : cw;
    const rowExtra = c.rows.map(row => !judged ? 0 : Math.max(0, ...c.letters.map(l => { const t = notesOf(row, l);
      return t ? wrap(t, widthOf(row.key + "|" + l) - Math.round(8 * u)).length * nlh + Math.round(8 * u) : 0; })));
    const rowY = []; let yy = top;
    c.rows.forEach((row, i) => { rowY.push(yy); yy += rowH[i] + pad + rowExtra[i]; });
    g.font = Math.round(13 * u) + "px sans-serif";
    const legendTop = yy + Math.round(8 * u), lh = Math.round(19 * u);
    cv.height = legendTop + (legend.length ? legend.length * lh + Math.round(12 * u) : 0);
    g = cv.getContext("2d");
    g.fillStyle = "#ffffff"; g.fillRect(0, 0, cv.width, cv.height);
    g.fillStyle = "#111111"; g.textAlign = "center"; g.imageSmoothingQuality = "high";
    c.letters.forEach((l, j) => { const x = left + j * (cw + pad) + cw / 2;
      g.font = "bold " + Math.round(20 * u) + "px sans-serif"; g.fillText(l, x, Math.round(22 * u));
      if (c.names) { g.font = Math.round(13 * u) + "px sans-serif"; g.fillText(c.names[l].slice(0, 52), x, Math.round(40 * u)); } });
    g.textAlign = "left"; g.font = Math.round(13 * u) + "px sans-serif";
    c.rows.forEach((row, i) => { const y = rowY[i];
      g.font = "bold " + Math.round(13 * u) + "px sans-serif";
      const label = wrap(row.label, left - Math.round(12 * u));
      label.forEach((t, k) => g.fillText(t, Math.round(6 * u), y + Math.round((18 + 17 * k) * u)));
      g.font = Math.round(13 * u) + "px sans-serif";
      g.fillText("seed " + row.seed, Math.round(6 * u), y + Math.round((18 + 17 * label.length) * u));
      if (row.own_frame && row.size) g.fillText(Number(row.size[0]) + "\u00d7" + Number(row.size[1]) + ", own frame", Math.round(6 * u),
                                                y + Math.round((35 + 17 * label.length) * u));
      c.letters.forEach((l, j) => { const im = imgs[row.key + "|" + l]; if (!im) return;
        const iw = Math.round(im.naturalWidth * scale), ih = Math.round(im.naturalHeight * scale);
        const x0 = left + j * (cw + pad) + Math.round((cw - iw) / 2); g.drawImage(im, x0, y, iw, ih);
        if (!judged) return;
        // 0.94.0: your picks and marks drawn on, only in "Save with my picks and marks"
        if ((c.picks || {})[row.key] === l) {
          g.save(); g.strokeStyle = "#5b4bdb"; g.lineWidth = Math.round(8 * u); g.strokeRect(x0 + g.lineWidth / 2, y + g.lineWidth / 2, iw - g.lineWidth, ih - g.lineWidth);
          g.fillStyle = "#5b4bdb"; g.fillRect(x0, y, Math.round(90 * u), Math.round(28 * u));
          g.fillStyle = "#ffffff"; g.font = "bold " + Math.round(16 * u) + "px sans-serif"; g.fillText("\u2605 pick", x0 + Math.round(8 * u), y + Math.round(20 * u)); g.restore(); }
        // 0.95.0: an open ring with its number, so the flaw itself stays visible; the reasons go under the image
        ((c.flaws || {})[row.key + "|" + l] || []).forEach(([fx, fy, w], k) => {
          const cx = x0 + fx * iw, cy = y + fy * ih, r = Math.round(18 * u);
          g.save();
          [["#ffffff", 7], ["#d92d20", 3.5]].forEach(([col, lw]) => { g.strokeStyle = col; g.lineWidth = Math.round(lw * u);
            g.beginPath(); g.arc(cx, cy, r, 0, 2 * Math.PI); g.stroke(); });
          const bx = cx + r * 0.8, by = cy - r * 0.8, br = Math.round(11 * u);
          g.fillStyle = "#ffffff"; g.beginPath(); g.arc(bx, by, br + Math.round(2 * u), 0, 2 * Math.PI); g.fill();
          g.fillStyle = "#d92d20"; g.beginPath(); g.arc(bx, by, br, 0, 2 * Math.PI); g.fill();
          g.fillStyle = "#ffffff"; g.font = "bold " + Math.round(13 * u) + "px sans-serif"; g.textAlign = "center";
          g.fillText(String(k + 1), bx, by + Math.round(4.5 * u));
          g.restore(); });
        const t = notesOf(row, l);
        if (t) { g.save(); g.fillStyle = "#d92d20"; g.font = Math.round(14 * u) + "px sans-serif";
          wrap(t, iw - Math.round(8 * u)).forEach((line, k) => g.fillText(line, x0 + Math.round(4 * u), y + rowH[i] + Math.round(16 * u) + k * nlh));
          g.restore(); } }); });
    legend.forEach((t, k) => g.fillText(t, Math.round(12 * u), legendTop + Math.round(14 * u) + k * lh));
    const blob = await new Promise(ok => cv.toBlob(ok, "image/png"));
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
    a.download = "SMACLE-compare-" + c.run + (c.names ? "" : "-blind") + (judged ? "-judged" : "") + ".png"; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    note.textContent = "Saved, " + cv.width + " x " + cv.height + " pixels, about " + Math.max(1, Math.round(blob.size / 1e6)) + " MB" +
      (scale < 1 ? ": made smaller (" + Math.round(scale * 100) + "% of the images' own size) to keep the file manageable." : ", at the images' own size.");
  } finally { saving = false; btn.disabled = false; btn.textContent = label; }
}
poll();
</script>
</body>
</html>
"""

TEKK_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE Snake</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --cable:#0e9fb8; --gpu:#b45309; --ok:#1f8a4c; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --cable:#38d6ef; --gpu:#fbbf24; --ok:#4ade80; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:14px/1.45 system-ui, "Segoe UI", sans-serif; }
  main { max-width:560px; margin:0 auto; padding:16px; }
  h1 { font-size:20px; margin:0 0 4px; }
  .muted { color:var(--muted); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; margin:12px 0; }
  canvas { display:block; width:100%; height:auto; background:var(--bg); border-radius:8px; border:1px solid var(--line); }
  .row { display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; margin-bottom:8px; }
  #notice { text-align:center; margin-top:8px; min-height:1.5em; font-weight:600; }
  #effect { text-align:center; min-height:1.4em; font-size:13px; }
  .legend { display:grid; grid-template-columns:1fr 1fr; gap:2px 14px; font-size:12px; }
  .legend b { font-weight:600; }
  .silly { font-size:12px; color:var(--muted); font-style:italic; }
  footer { color:var(--muted); font-size:11px; margin-top:12px; border-top:1px solid var(--line); padding-top:10px; }
</style>
</head>
<body>
<main>
  <h1>SMACLE Snake</h1>
  <div class="silly"><b>Snake disclaimer.</b> In this game SMACLE stands for <b>S</b>lither <b>M</b>indfully
    <b>A</b>round <b>C</b>orners, <b>L</b>est <b>E</b>verything ends. Do not SMACK into the edges. Cables are not
    responsible for knots tied by their operators. No GPUs were harmed in the making of this game; they were merely
    collected. Power-ups are provided "as is", power-downs even more so. Any resemblance to your actual Vast.ai bill
    is purely coincidental, and your balance will not go up, however many GPUs you collect.</div>
  <div class="card">
    <div class="row"><span>GPUs collected: <b id="score">0</b></span><span>Best on this PC: <b id="best">0</b></span></div>
    <canvas id="board" width="480" height="480" aria-label="Snake game"></canvas>
    <div id="effect" class="muted"></div>
    <div id="notice">Press an arrow key to start.</div>
  </div>
  <div class="card">
    <div class="muted" style="margin-bottom:4px">Arrow keys or WASD to steer, space to pause, Enter to start again.
      Now and then something turns up for a few seconds:</div>
    <div class="legend">
      <span>&#x1F4B2; <b>Auto top-up</b>: +3 GPUs</span>
      <span>&#x1F4C8; <b>Price surge</b>: faster for a while</span>
      <span>&#x1F9F9; <b>Clean-up</b>: a shorter cable</span>
      <span>&#x1F500; <b>No Clip Type Selected</b>: steering reversed</span>
      <span>&#x1F6E1;&#xFE0F; <b>Lasting connection</b>: through the walls</span>
      <span>&#x1F512; <b>Early Access</b>: -2 GPUs</span>
      <span>&#x1F422; <b>Price drop</b>: slower for a while</span>
      <span>&#x23F3; <b>SSH time-out</b>: the cable hangs a moment</span>
    </div>
  </div>
  <div class="muted">This game: $0.000 an hour. It runs on your own PC, the instance is not involved.
    <a href="/">Back to SMACLE</a></div>
  <footer>SMACLE __VERSION__ &middot; by TheTekknician<br>__DISCLAIMER__</footer>
</main>
<script>
const N = 24, C = 20, STEP = 140;              // 24 x 24 cells; one step every 140 ms (calm, no flashing)
const calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const board = document.getElementById("board"), g = board.getContext("2d");
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
// Power-ups and power-downs: one at a time, now and then, gone again after a while (nothing blinks)
const KINDS = {
  topup:  {icon: "\u{1F4B2}", name: "Auto top-up", good: true},
  broom:  {icon: "\u{1F9F9}", name: "Clean-up", good: true},
  shield: {icon: "\u{1F6E1}️", name: "Lasting connection", good: true, secs: 10},
  turtle: {icon: "\u{1F422}", name: "Price drop", good: true, secs: 8},
  surge:  {icon: "\u{1F4C8}", name: "Price surge", good: false, secs: 8},
  noclip: {icon: "\u{1F500}", name: "No Clip Type Selected", good: false, secs: 6},
  lock:   {icon: "\u{1F512}", name: "Early Access", good: false},
  hang:   {icon: "⏳", name: "SSH time-out", good: false, secs: 1.5}};
let snake, dir, next, food, item, score, timer = null, paused = false, over = false, started = false;
let effects = {}, nextItemAt = 0;
let best = 0;
try { best = parseInt(localStorage.getItem("smacle-snake-best") || "0", 10) || 0; } catch (e) {}
document.getElementById("best").textContent = best;
const now = () => performance.now();
const free = () => { let p; do { p = {x: Math.floor(Math.random() * N), y: Math.floor(Math.random() * N)}; }
  while (snake.some(q => q.x === p.x && q.y === p.y) || (food && food.x === p.x && food.y === p.y)
         || (item && item.x === p.x && item.y === p.y)); return p; };
function reset() {
  snake = [{x: 11, y: 12}, {x: 10, y: 12}, {x: 9, y: 12}];
  dir = {x: 1, y: 0}; next = dir; score = 0; over = false; paused = false; started = false;
  food = null; item = null; effects = {}; nextItemAt = now() + 6000;
  food = free();
  setScore(0); showEffects(); draw();
}
function setScore(v) { score = Math.max(0, v); document.getElementById("score").textContent = score; }
function active(kind) { return (effects[kind] || 0) > now(); }
function showEffects() {
  const parts = Object.keys(effects).filter(active).map(k =>
    KINDS[k].icon + " " + KINDS[k].name + ": " + Math.ceil((effects[k] - now()) / 1000) + " s");
  document.getElementById("effect").textContent = parts.join("  ·  ");
}
function cell(x, y, colour, inset) {
  g.fillStyle = colour;
  g.beginPath(); g.roundRect(x * C + inset, y * C + inset, C - 2 * inset, C - 2 * inset, 5); g.fill();
}
function draw() {
  g.clearRect(0, 0, board.width, board.height);
  cell(food.x, food.y, css("--gpu"), 2);                       // the GPU: a little card with three fins
  g.fillStyle = css("--card");
  for (let i = 0; i < 3; i++) g.fillRect(food.x * C + 5 + i * 4, food.y * C + 6, 2, 8);
  if (item) {
    cell(item.x, item.y, KINDS[item.kind].good ? css("--ok") : css("--bad"), 1);
    g.font = "14px system-ui, 'Segoe UI Emoji', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
    g.fillText(KINDS[item.kind].icon, item.x * C + C / 2, item.y * C + C / 2 + 1);
  }
  const shield = active("shield");
  snake.forEach((p, i) => cell(p.x, p.y, i === 0 ? css("--accent") : css("--cable"), 1));
  if (shield) { g.strokeStyle = css("--ok"); g.lineWidth = 2;
    g.beginPath(); g.roundRect(snake[0].x * C, snake[0].y * C, C, C, 6); g.stroke(); }
}
function speed() {
  if (active("turtle")) return STEP * 1.6;
  if (active("surge")) return STEP * 0.65;
  return STEP;
}
function take(kind) {
  const k = KINDS[kind];
  if (kind === "topup") setScore(score + 3);
  else if (kind === "lock") setScore(score - 2);
  else if (kind === "broom") snake.length = Math.max(3, snake.length - 3);
  else if (kind === "surge" && calm) setScore(score - 2);    // reduced motion: no speeding up, a fee instead
  else if (k.secs) effects[kind] = now() + k.secs * 1000;
  if (kind === "turtle") delete effects.surge;
  if (kind === "surge") delete effects.turtle;
  document.getElementById("notice").textContent = k.icon + " " + k.name + "!";
}
function end() {
  over = true; clearTimeout(timer); timer = null;
  if (score > best) { best = score; try { localStorage.setItem("smacle-snake-best", best); } catch (e) {} }
  document.getElementById("best").textContent = best;
  document.getElementById("notice").textContent = "Tunnel closed. " + score + " GPU" + (score === 1 ? "" : "s") +
    " collected. Press Enter to rent... er, to play again.";
}
function step() {
  timer = null;
  if (over) return;
  if (!paused && !active("hang")) {
    dir = next;
    let head = {x: snake[0].x + dir.x, y: snake[0].y + dir.y};
    if (active("shield")) head = {x: (head.x + N) % N, y: (head.y + N) % N};
    if (head.x < 0 || head.y < 0 || head.x >= N || head.y >= N || snake.some(p => p.x === head.x && p.y === head.y)) {
      return end();
    }
    snake.unshift(head);
    if (head.x === food.x && head.y === food.y) { setScore(score + 1); food = free(); }
    else snake.pop();
    if (item && head.x === item.x && head.y === item.y) { take(item.kind); item = null; nextItemAt = now() + 5000 + Math.random() * 7000; }
    if (item && item.until < now()) { item = null; nextItemAt = now() + 5000 + Math.random() * 7000; }
    if (!item && now() > nextItemAt) {
      const kinds = Object.keys(KINDS);
      item = Object.assign(free(), {kind: kinds[Math.floor(Math.random() * kinds.length)], until: now() + 8000});
    }
    draw();
  }
  showEffects();
  timer = setTimeout(step, speed());
}
const keys = {ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0],
              w: [0, -1], s: [0, 1], a: [-1, 0], d: [1, 0]};
document.addEventListener("keydown", e => {
  let k = keys[e.key] || keys[(e.key || "").toLowerCase()];
  if (k) {
    e.preventDefault();
    if (active("noclip")) k = [-k[0], -k[1]];
    if (k[0] !== -dir.x || k[1] !== -dir.y) next = {x: k[0], y: k[1]};
    if (!started && !over) { started = true; document.getElementById("notice").textContent = ""; step(); }
  } else if (e.key === " ") {
    e.preventDefault();
    if (started && !over) { paused = !paused; document.getElementById("notice").textContent = paused ? "Paused. Space to go on." : ""; }
  } else if (e.key === "Enter" && over) {
    reset(); document.getElementById("notice").textContent = "Press an arrow key to start.";
  }
});
reset();
</script>
</body>
</html>
"""


GEN_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE Generate</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:14px/1.45 system-ui, "Segoe UI", sans-serif; }
  main { max-width:1400px; margin:0 auto; padding:14px 16px 40px; }
  footer { color:var(--muted); font-size:12px; margin-top:12px; border-top:1px solid var(--line); padding-top:10px; }
  header { display:flex; align-items:baseline; gap:12px; flex-wrap:wrap; margin-bottom:12px; }
  h1 { font-size:20px; margin:0; } h2 { font-size:14px; margin:0 0 8px; }
  /* the right column may shrink (minmax(0, ...)), so nothing is pushed past the window's edge (the author, 21 Nov) */
  .grid { display:grid; grid-template-columns: minmax(320px, 420px) minmax(0, 1fr); gap:14px; align-items:start; }
  @media (max-width: 980px) { .grid { grid-template-columns: minmax(0, 1fr); } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; margin-bottom:12px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:8px; }
  .row > label { flex:0 0 92px; color:var(--muted); font-size:13px; }
  .grow { flex:1 1 120px; min-width:0; }
  select, input, textarea { font:inherit; padding:5px 8px; border-radius:7px; border:1px solid var(--line);
                            background:var(--bg); color:var(--ink); min-width:0; }
  textarea { width:100%; resize:vertical; }
  input.num { width:80px; }
  button { font:inherit; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:5px 12px; cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; padding:8px 22px; }
  button.danger { color:var(--bad); }
  button:disabled { opacity:.5; cursor:default; }
  .muted { color:var(--muted); font-size:12px; } .bad { color:var(--bad); } .ok { color:var(--ok); } .warn { color:var(--warn); }
  .lora { display:flex; gap:6px; align-items:center; margin-bottom:6px; }
  .lora select { flex:1 1 auto; } .lora input { width:64px; }
  .bar { height:6px; background:var(--line); border-radius:99px; overflow:hidden; margin:8px 0; }
  .bar > div { height:100%; width:0; background:var(--accent); transition:width .2s; }
  .stage { display:flex; justify-content:center; align-items:center; min-height:420px; position:relative; background:var(--bg);
           border-radius:8px; border:1px solid var(--line); overflow:hidden; }
  .stage img { max-width:100%; max-height:72vh; display:block; }
  .stage img[src*="/api/gen/image"] { cursor:zoom-in; }
  /* larger view (0.73.0): click the finished image; it floats over SMACLE Generate in a panel as tall as the window
     allows, the page stays visible (dimmed) behind it. A click outside it, the x or Esc closes it. No animation (rule 10). */
  .lightbox { position:fixed; inset:0; z-index:50; background:rgba(0,0,0,.4); display:flex; align-items:center;
              justify-content:center; }
  .lightbox .panel { position:relative; background:var(--card); border:1px solid var(--line); border-radius:12px;
              padding:10px; box-shadow:0 10px 40px rgba(0,0,0,.45); max-width:92vw; }
  .lightbox img { max-width:calc(92vw - 20px); max-height:calc(92vh - 20px); height:calc(92vh - 20px); width:auto;
              object-fit:contain; display:block; border-radius:6px; }
  .lightbox .x { position:absolute; top:-12px; right:-12px; width:28px; height:28px; border-radius:50%; padding:0;
              line-height:26px; text-align:center; font-size:18px; }
  .stage img.fade { animation: smacle-fade .35s ease-out; }
  @keyframes smacle-fade { from { opacity:0; } to { opacity:1; } }
  @media (prefers-reduced-motion: reduce) { .stage img.fade { animation:none; } }
  .saveway { margin-top:2px; }
  /* 0.96.0: the frame a test prompt was written for, next to its name */
  .tagframe { font-size:11px; color:var(--muted); border:1px solid var(--line); border-radius:4px; padding:0 4px;
              white-space:nowrap; }
  .saveway label { display:flex; gap:8px; align-items:flex-start; margin-top:6px; color:var(--muted); font-size:13px; cursor:pointer; }
  .saveway label b { color:var(--fg, inherit); }
  .savefolder { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:10px; }
  .savefolder > span { flex:0 0 100%; }
  .savefolder input { flex:1 1 auto; min-width:0; }
  .saveway input[type=radio], .saveway input[type=checkbox] { width:auto; padding:0; margin:3px 0 0; flex:0 0 auto; border:0; }
  .row > label.previewpick { flex:0 0 auto; display:flex; gap:6px; align-items:center; white-space:nowrap; }
  .thumbs { display:flex; gap:6px; flex-wrap:wrap; margin-top:10px; }
  .notice { margin-top:8px; padding:8px 10px; border:1px solid var(--line); border-left:3px solid var(--accent);
            border-radius:6px; font-size:13px; line-height:1.45; }
  .notice button { margin-left:6px; }
  .thumbs img { height:84px; border-radius:6px; border:2px solid transparent; cursor:pointer; }
  .thumbs img.sel { border-color:var(--accent); }
  #strip { font-size:13px; color:var(--muted); display:flex; flex-wrap:wrap; gap:6px 18px; align-items:center; }
  #strip b { color:var(--ink); font-weight:600; }
  #strip .bad b, #strip .bad { color:var(--bad); }
  #msg { display:none; }
  #import-box { max-height:30vh; overflow-y:auto; }
  a { color:var(--accent); }
  .ticker { font:12px ui-monospace, Consolas, monospace; color:var(--muted); margin-top:6px; white-space:nowrap;
            overflow:hidden; text-overflow:ellipsis; }
  .ticker b { color:var(--ink); font-weight:600; }
  #logdrawer { position:fixed; left:0; right:0; bottom:0; height:38vh; background:var(--card); border-top:2px solid var(--accent);
               z-index:5; display:none; flex-direction:column; }
  #logdrawer pre { flex:1; margin:0; padding:8px 14px; overflow:auto; font:12px ui-monospace, Consolas, monospace; white-space:pre-wrap; }
  /* Fit to the window: no page scrolling; the image scales, the settings column scrolls on its own. */
  @media (min-width: 901px) {
    html, body { height:100%; overflow:hidden; }
    main { height:100vh; display:flex; flex-direction:column; padding-bottom:12px; }
    main > header, #msg, #import-box, #notready, #stripcard { flex:0 0 auto; }
    #stripcard { margin:0; padding:8px 12px; }
    .grid { flex:1 1 auto; min-height:0; grid-template-rows:100%; margin-bottom:10px; }
    .left { height:100%; overflow-y:auto; padding-right:4px; }
    .left .card:last-child { margin-bottom:0; }
    .right { height:100%; min-height:0; display:flex; flex-direction:column; }
    .right .card { flex:0 0 auto; }
    .right .stagecard { flex:1 1 auto; min-height:0; display:flex; flex-direction:column; margin-bottom:0; }
    .stage { flex:1 1 auto; min-height:120px; }
    .stagecard > :not(.stage) { flex:0 0 auto; }   /* only the image shrinks; the lines under it keep their height */
    .right .stagecard { overflow-y:auto; }          /* a very low window: scroll inside the card rather than hide things */
    .stage img { max-height:100%; object-fit:contain; }
    .thumbs { flex-wrap:nowrap; overflow-x:auto; flex:0 0 auto; }
    .thumbs img { height:64px; }
  }
</style>
</head>
<body>
<main>
  <header>
    <h1>SMACLE Generate</h1>
    <span class="muted">text to image on your cloud GPU &middot; version __VERSION__</span>
    <span id="working-on" style="font-size:13px"></span>
    <span class="grow"></span>
    <button onclick="document.getElementById('import-file').click()"
      title="Fill in the settings a PNG image was made with: from SMACLE, ComfyUI, Stability Matrix, A1111, Forge or Civitai. You can also drop the image on this screen.">Settings from an image</button>
    <input type="file" id="import-file" accept="image/png" style="display:none" onchange="importImage(this.files[0]); this.value = ''">
    <button onclick="toggleLog()" id="log-btn">ComfyUI log</button>
    <button onclick="restartComfy()" title="Stop and start ComfyUI on the instance">Restart ComfyUI</button>
    <a href="/" target="_blank">Main SMACLE screen</a>
  </header>
  <div id="msg" class="card"></div>
  <div id="import-box" class="card" style="display:none"></div>
  <div id="notready" class="card" style="display:none">
    <b>ComfyUI is not reachable yet.</b> If SMACLE is opening the tunnel by itself (auto-start), just wait: this
    usually takes under a minute, and this screen then fills itself. Otherwise, on the main SMACLE screen, press
    <b>Open tunnel to ComfyUI</b> on your instance and wait until its link appears.
  </div>

  <div class="grid" id="app" style="display:none">
    <div class="left">
      <section class="card">
        <h2>Model</h2>
        <div class="row"><select id="model" class="grow" onchange="modelInfo()"></select>
          <button title="Reload the lists of models, LoRAs and embeddings from the instance" onclick="reloadLists()">&#8635;</button></div>
        <div class="row"><label>CLIP skip</label><select id="clip_skip"><option value="1">1</option><option value="2">2</option></select>
          <span class="muted grow">Pony's model card asks for 2; check your model's page</span></div>
        <div id="model-info" class="muted" style="margin-top:2px"></div>
        <div class="row" style="margin-top:6px"><label>Text encoder</label><select id="text_encoder" class="grow" onchange="teTypeRow()"></select></div>
        <div class="row" id="te-type-row"><label>Encoder type</label><select id="te_type" class="grow"></select></div>
        <div class="row"><label>VAE</label><select id="vae" class="grow"></select></div>
        <div class="muted">"From the checkpoint" works for most SD 1.5 / SDXL / Illustrious / Pony models. Anima, Flux,
          Z-Image and the like need their own text encoder (and often VAE).</div>
      </section>
      <section class="card">
        <h2>LoRAs</h2>
        <div id="loras"></div>
        <div id="lora-notes" style="display:none; margin-top:8px"></div>
        <button onclick="addLora()">+ Add LoRA</button>
        <div class="muted" style="margin-top:6px">Weight 1 = full strength. The right weight differs per LoRA (turbo and slider LoRAs especially): see its notes. Trigger words go in the prompt.</div>
      </section>
      <section class="card">
        <h2>Sampler</h2>
        <div class="row"><label>Sampler</label><select id="sampler" class="grow"></select></div>
        <div class="row"><label>Scheduler</label><select id="scheduler" class="grow"></select></div>
        <div class="row"><label>Steps</label><input id="steps" class="num" inputmode="numeric" oninput="hiresText()">
          <label style="flex-basis:auto">CFG</label><input id="cfg" class="num" inputmode="decimal" oninput="hiresText()"></div>
        <button onclick="showPresets()">Suggested settings</button>
        <button onclick="showNotes()" title="What the maker writes on the checkpoint's Civitai page about settings">Checkpoint maker's notes</button>
        <div id="presets" style="display:none; margin-top:8px"></div>
        <div id="notes" style="display:none; margin-top:8px"></div>
      </section>
      <section class="card">
        <h2>Size</h2>
        <div class="row"><select id="preset" class="grow" onchange="pickPreset()"></select></div>
        <div class="row"><input id="width" class="num" inputmode="numeric" title="Width" oninput="scaleText()"><span>&times;</span>
          <input id="height" class="num" inputmode="numeric" title="Height" oninput="scaleText()">
          <button title="Swap width and height" onclick="swapSize()">&#8646;</button>
          <span class="muted">width &times; height</span></div>
        <div class="row" style="margin-top:6px"><label for="scale">Scale</label>
          <input id="scale" type="range" min="1" max="2" step="0.05" value="1" class="grow" oninput="scaleText()"
            title="Makes the image bigger in the same ratio, so there is more room for what you describe">
          <span id="scale-text" class="muted" style="white-space:nowrap"></span></div>
        <div id="scale-warn" class="muted" style="display:none; font-size:13px; margin-top:4px"></div>
        <div class="row" style="margin-top:6px"><label>Upscale with</label><select id="upscaler" class="grow"
          title="Enlarges the finished image with an upscale model on the instance (a 2x model doubles width and height). A few seconds more GPU time."></select></div>
      </section>
      <section class="card">
        <h2>Hires fix</h2>
        <div class="row"><label>Passes</label><select id="hires_passes" class="grow" onchange="hiresText()">
          <option value="0">Off</option><option value="1">1 pass</option><option value="2">2 passes</option></select></div>
        <div class="muted" style="font-size:13px">Makes the image, enlarges it and paints it again at the bigger size, for
          finer detail. Every pass costs GPU time. Sampler and scheduler are those above; steps and CFG too, unless you
          fill them in.</div>
        <div id="hires-p1" style="display:none; margin-top:8px">
          <div style="font-weight:600; font-size:13px">Pass 1</div>
          <div class="row"><label>Upscaler</label><select id="hr1_upscaler" class="grow"
            title="Enlarges the image with an upscale model on the instance before it is painted again; none = plainly"></select></div>
          <div class="row"><label for="hr1_factor">Upscale by</label>
            <input id="hr1_factor" type="range" min="1" max="2" step="0.05" value="1.25" class="grow" oninput="hiresText()">
            <span id="hr1_factor_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label for="hr1_denoise">Denoise</label>
            <input id="hr1_denoise" type="range" min="0.05" max="1" step="0.01" value="0.3" class="grow" oninput="hiresText()"
              title="How much is painted again: low keeps the image and adds detail, high changes more">
            <span id="hr1_denoise_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label>Steps</label><input id="hr1_steps" class="num" style="width:96px" inputmode="numeric"
              title="Empty: the same as above. Each step runs at the bigger size.">
            <label style="flex-basis:auto">CFG</label><input id="hr1_cfg" class="num" style="width:96px" inputmode="decimal"
              title="Empty: the same as above"></div>
        </div>
        <div id="hires-p2" style="display:none; margin-top:8px">
          <div style="font-weight:600; font-size:13px">Pass 2</div>
          <div class="row"><label>Upscaler</label><select id="hr2_upscaler" class="grow"
            title="Enlarges the image with an upscale model on the instance before it is painted again; none = plainly"></select></div>
          <div class="row"><label for="hr2_factor">Upscale by</label>
            <input id="hr2_factor" type="range" min="1" max="2" step="0.05" value="1.25" class="grow" oninput="hiresText()">
            <span id="hr2_factor_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label for="hr2_denoise">Denoise</label>
            <input id="hr2_denoise" type="range" min="0.05" max="1" step="0.01" value="0.3" class="grow" oninput="hiresText()"
              title="How much is painted again: low keeps the image and adds detail, high changes more">
            <span id="hr2_denoise_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label>Steps</label><input id="hr2_steps" class="num" style="width:96px" inputmode="numeric"
              title="Empty: the same as above. Each step runs at the bigger size.">
            <label style="flex-basis:auto">CFG</label><input id="hr2_cfg" class="num" style="width:96px" inputmode="decimal"
              title="Empty: the same as above"></div>
        </div>
        <div id="hires-text" class="muted" style="display:none; margin-top:6px"></div>
      </section>
      <section class="card">
        <h2>Seed and batch</h2>
        <div class="row"><label>Seed</label><input id="seed" inputmode="numeric" style="width:120px">
          <button onclick="document.getElementById('seed').value=-1" title="Random">&#127922; Random</button></div>
        <div class="row"><label>Batch size</label><input id="batch_size" class="num" inputmode="numeric" oninput="batchNotice()">
          <span class="muted">images at once</span></div>
        <div class="row"><label>Batch count</label><input id="batch_count" class="num" inputmode="numeric" oninput="batchNotice()">
          <span class="muted">runs after each other</span></div>
        <div class="notice" id="notice-batch" style="display:none">Tip: try a new prompt on a single image first. A batch
          repeats the same prompt, so one look first saves GPU time.
          <button onclick="noticeSeen('batch')">Got it</button></div>
        <div class="muted">Seed -1 = a new random seed each time.</div>
      </section>
      <section class="card">
        <details id="cmp-box" ontoggle="if(this.open) compareOpen()"><summary><b>Compare text encoders or checkpoints</b>
          <span class="muted">(same settings and seeds, one or more prompts)</span></summary>
          <div class="row" style="margin:6px 0"><label>Compare</label>
            <label style="flex-basis:auto; display:flex; gap:6px; align-items:center"><input type="radio" name="cmp-what"
              id="cmp-what-enc" value="encoders" checked onchange="compareOpen()"> text encoders</label>
            <label style="flex-basis:auto; display:flex; gap:6px; align-items:center"><input type="radio" name="cmp-what"
              id="cmp-what-ck" value="checkpoints" onchange="compareOpen()"> checkpoints</label>
            <label style="flex-basis:auto; display:flex; gap:6px; align-items:center" title="Every ticked checkpoint with every ticked text encoder"><input type="radio" name="cmp-what"
              id="cmp-what-both" value="both" onchange="compareOpen()"> both, crossed</label></div>
          <div class="muted" style="margin:6px 0" id="cmp-intro"></div>
          <div id="cmp-list"></div>
          <div class="muted" style="margin:6px 0 10px" id="cmp-tip"></div>
          <div><b style="font-size:13px">Prompts</b> <span class="muted">(each a row per seed in the grid; up to 6)</span></div>
          <label style="display:flex; gap:6px; align-items:center; margin:4px 0"><input type="checkbox"
            id="cmp-screen" checked onchange="compareEstimate()"> Your prompt from the Prompt box</label>
          <details id="cmp-tests-box" style="margin:4px 0"><summary class="muted">Test prompts from SMACLE: each tests one
            thing</summary>
            <div id="cmp-tests"></div>
            <div class="muted" style="margin-top:4px">Written for anime models such as Anima (tags and sentences). The
              negative prompt from the Prompt box goes with every prompt. "Standing" or "lying": the frame a test was
              written for; in the other frame a head or feet can fall off the edge.</div></details>
          <div id="cmp-frame" style="display:none; margin:6px 0; font-size:13px">
            <div id="cmp-frame-text" style="color:var(--warn)"></div>
            <label style="display:flex; gap:6px; align-items:center; margin-top:4px"><input type="checkbox"
              id="cmp-own-frame" onchange="compareFrames()"> Make those in their own frame (width and height swapped:
              the same number of pixels, so the same time)</label></div>
          <label class="muted" for="cmp-own" style="display:block; margin-top:4px">Own prompts, one per line (optional;
            not saved)</label>
          <textarea id="cmp-own" rows="2" oninput="compareEstimate()"></textarea>
          <div class="row"><label>Seeds</label><select id="cmp-seeds" onchange="compareEstimate()"><option>1</option>
            <option>2</option><option>3</option><option selected>4</option></select>
            <label class="muted" style="flex-basis:auto; display:flex; gap:6px; align-items:center"><input type="checkbox"
              id="cmp-blind" checked> blind: A, B, C… in a random order</label></div>
          <div class="muted" id="cmp-estimate"></div>
          <div class="row" style="margin-top:6px"><span class="grow muted">The result opens in a screen of its own.</span>
            <button class="primary" id="cmp-go" onclick="compareStart()">Compare</button></div>
        </details>
        <div class="muted" id="cmp-status" style="margin-top:4px"></div>
      </section>
      <section class="card">
        <h2>Where your images go</h2>
        <div class="saveway" id="ws-save-row">
          <label><input type="radio" name="saveway" id="ws_save"><span><b>Straight to this PC.</b> Nothing is saved on the
            instance; ComfyUI sends the finished image back like a preview, and SMACLE writes the workflow into it.</span></label>
          <label><input type="radio" name="saveway" id="ws_save_off"><span><b>Via the instance.</b> ComfyUI saves the image
            there first; SMACLE copies it here and removes it there right away. A fallback, for when sending straight
            here does not work.</span></label>
          <div class="savefolder"><span class="muted">Saved in</span>
            <input id="outfolder" spellcheck="false" title="A full folder path on this PC. Empty = the default folder.">
            <button onclick="saveFolder()">Save</button></div>
          <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:6px 0"><input type="checkbox" id="keep_meta" style="margin-top:3px">
            <span>Save the settings, prompt and workflow inside each image (so you can see later how it was made). Untick it
            before sharing images: then they carry only the picture.</span></label>
          <div class="muted" style="font-size:12px">Images made another way on the instance (for example in ComfyUI's own
            screen) are brought here too while the tunnel is open, and removed there.</div>
        </div>
      </section>
      <section class="card" id="getmodels">
        <h2>Get models from Civitai</h2>
        <div id="gm-key" style="display:none">
          <p class="muted" style="margin:0 0 6px">Many models (and your favourites) need your Civitai API key.
            On civitai.com: click your round profile picture top right &rsaquo; <b>Account settings</b>
            (gear icon) &rsaquo; scroll down to <b>API Keys</b> &rsaquo; <b>+ Add API key</b>, give it a name, copy the key.</p>
          <div class="row"><input id="gm-key-in" type="password" class="grow" placeholder="Paste your Civitai API key">
            <button onclick="gmSaveKey()">Save</button></div>
        </div>
        <div class="row">
          <button id="gm-tab-fav" onclick="gmMode('favorites')">My favourites</button>
          <button id="gm-tab-search" onclick="gmMode('search')">Search</button>
        </div>
        <div class="row" id="gm-search" style="display:none">
          <input id="gm-q" class="grow" placeholder="Search Civitai" onkeydown="if(event.key==='Enter')gmLoad()">
          <label class="muted" for="gm-type">Model type</label>
          <select id="gm-type"><option value="">All</option><option value="Checkpoint">Checkpoints</option>
            <option value="LORA">LoRAs</option><option value="TextualInversion">Embeddings (Textual Inversion)</option></select>
          <button onclick="gmLoad()">Go</button>
        </div>
        <div class="row">
          <span class="muted" style="width:40px">Site</span>
          <select id="gm-site" class="grow" onchange="gmSaveSite()" title="Which Civitai site SMACLE browses and downloads from">
            <option value="civitai.com">civitai.com</option><option value="civitai.green">civitai.green</option>
            <option value="civitai.red">civitai.red</option></select>
        </div>
        <div class="row" id="gm-base-row">
          <select id="gm-base" class="grow" onchange="gmSaveBase(); gmLoad()" title="Only models for this base model"><option value="">All base models</option></select>
        </div>
        <div id="gm-dl"></div>
        <div id="gm-list" class="muted"></div>
        <button id="gm-more" style="display:none; margin-top:6px" onclick="gmLoad(true)">More</button>
        <div class="muted" style="margin-top:6px">Favourites = the models you bookmarked on Civitai. Downloads go to your
          instance and appear in the lists above when they are done.</div>
      </section>
    </div>

    <div class="right">
      <section class="card">
        <h2>Prompt</h2>
        <textarea id="positive" rows="3" onfocus="lastBox=this"></textarea>
        <h2 style="margin-top:10px">Negative prompt</h2>
        <textarea id="negative" rows="2" onfocus="lastBox=this"></textarea>
        <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:6px 0 0"><input type="checkbox" id="forget_prompt" style="margin-top:3px">
          <span>Forget my prompts when this screen closes. They are not saved on this PC, and the next time the boxes
          start with the default prompts. (Images keep their prompt if "Save the settings, prompt and workflow inside
          each image" is ticked.)</span></label>
        <div class="row" style="margin-top:8px">
          <select id="emb" class="grow"></select>
          <button onclick="insertEmbedding()">Insert embedding</button>
          <select id="lora-ins" class="grow"></select>
          <button onclick="insertLora()" title="Adds the LoRA to the LoRA list and its trigger words (if the maker gives any) to the prompt">Insert LoRA</button>
          <span class="grow"></span>
          <button class="danger" id="stop" onclick="stopGen()" disabled>Stop</button>
          <button class="primary" id="go" onclick="generate()">Generate</button>
        </div>
        <div class="bar"><div id="bar"></div></div>
        <div class="muted" id="status">Ready.</div>
      </section>
      <section class="card stagecard">
        <div class="stage" id="stage" onclick="fullSize(event)"><span class="muted">Your image appears here, with a live preview while it is made.</span></div>
        <div class="row" style="margin-top:8px">
          <span class="muted grow" id="info"></span>
          <label class="previewpick muted" title="The live preview changes while the image is made. Calm shows at most one picture a second, with a soft change; Off shows only the finished image.">Live preview
            <select id="previewmode" onchange="setPreviewMode(this.value)">
              <option value="calm">calm</option><option value="fast">fast</option><option value="off">off</option>
            </select></label>
          <button onclick="reuseSeed()" id="reuse" disabled>Use this seed</button>
          <button onclick="act('open-outputs-folder')">Open folder</button>
        </div>
        <div id="ticker" class="ticker"></div>
        <div class="thumbs" id="thumbs"></div>
        <div style="margin-top:6px; display:none" id="unwanted-link"><a href="#" class="muted" style="font-size:12px"
          onclick="showUnwanted(); return false">Unwanted image?</a></div>
        <div class="notice" id="notice-unwanted" style="display:none"></div>
      </section>
    </div>
  </div>
  <section class="card" id="stripcard" style="display:none"><div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap">
    <div id="strip" style="flex:1 1 auto"></div>
    <span class="muted" style="display:flex; gap:6px; align-items:center; white-space:nowrap" title="A pop-up when your balance would last less than this, at the current rate">
      <input type="checkbox" id="ba-on" onchange="saveBalanceAlert()"> &#9200; Warn me below
      <input id="ba-h" type="text" inputmode="decimal" style="width:48px" onchange="saveBalanceAlert()"> hours of balance</span>
  </div></section>
  <footer>__DISCLAIMER__ __KOFI__</footer>
</main>
<div id="logdrawer"><div class="row" style="padding:6px 14px; margin:0; border-bottom:1px solid var(--line)">
  <b class="grow">ComfyUI log on the instance (live)</b>
  <label class="row muted" style="gap:4px"><input type="checkbox" id="log-follow" checked> follow</label>
  <button onclick="toggleLog()">Close</button></div><pre id="logtext">Loading…</pre></div>
<script>
const TOKEN = "__TOKEN__";
// A tab left open from an earlier SMACLE start talks to the new SMACLE with an old key, so its
// buttons would fail. As soon as it notices the restart, it reloads itself.
const SESSION = "__SESSION__";
const _fetch = window.fetch.bind(window);
window.fetch = async (...args) => {
  const r = await _fetch(...args);
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  return r;
};
const PRESETS = [["1024 x 1024 (SDXL square)",1024,1024],["832 x 1216 (SDXL portrait)",832,1216],
  ["896 x 1152 (SDXL portrait)",896,1152],["768 x 1344 (SDXL tall)",768,1344],["1216 x 832 (SDXL landscape)",1216,832],
  ["1152 x 896 (SDXL landscape)",1152,896],["1344 x 768 (SDXL wide)",1344,768],["512 x 512 (SD 1.5)",512,512],
  ["512 x 768 (SD 1.5 portrait)",512,768],["768 x 512 (SD 1.5 landscape)",768,512]];
let opts = null, lastBox = null, selected = null, shownSeq = 0, seenResults = 0, pollTimer = null, noticesSeen = [], noticesKnown = false;
// One-time notices (A2): shown once per installation, then only on request. Prompts never go into them.
function showUnwanted() {
  const box = document.getElementById("notice-unwanted");
  box.innerHTML = settings().ws_save
    ? "<b>Only for images made in SMACLE Generate with \"Straight to this PC\".</b><br>Got an image you did not want? " +
      "No harm done. What you type as a prompt is never written to SMACLE's log. The image is only on this PC: delete " +
      "it and it is gone. Nothing of it was saved on the rented machine."
    : "<b>Only for images made in SMACLE Generate.</b><br>With \"Via the instance\", an image passes through the " +
      "rented machine first; SMACLE Generate removes it there after bringing it home. What you type as a prompt is " +
      "never written to SMACLE's log.";
  box.innerHTML += ' <button onclick="noticeSeen(\'unwanted\')">Got it</button>';
  box.style.display = "block";
}
async function noticeSeen(name) {
  document.getElementById("notice-" + name).style.display = "none";
  if (noticesSeen.indexOf(name) < 0) noticesSeen.push(name);
  try { await act("notice-seen", { name: name }); } catch (e) {}
}
function batchNotice() {
  const many = ["batch_size", "batch_count"].some(id => parseInt(document.getElementById(id).value, 10) > 1);
  if (many && noticesKnown && noticesSeen.indexOf("batch") < 0) document.getElementById("notice-batch").style.display = "block";
}
// Live preview: images that change fast with strong contrast can bother people who are sensitive to flashing
// (guideline: no more than three flashes a second, WCAG 2.3.1). "calm" (the default) shows at most one picture
// a second with a soft change; "off" shows only the finished image. When the system asks for less motion
// (Windows: Accessibility > Visual effects > Animation effects off), the preview starts off. The person's own
// choice is remembered in this browser.
const PREVIEW_CALM_MS = 1000;
let lastPreviewAt = 0;
function storedPreviewMode() { try { return localStorage.getItem("smacle-preview"); } catch (e) { return null; } }
function systemWantsLessMotion() {
  try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; }
}
let previewMode = (["calm", "fast", "off"].includes(storedPreviewMode()) ? storedPreviewMode()
                   : (systemWantsLessMotion() ? "off" : "calm"));
function setPreviewMode(mode) {
  previewMode = mode;
  try { localStorage.setItem("smacle-preview", mode); } catch (e) {}
}
function showPreview(src) {
  const stage = document.getElementById("stage");
  const img = new Image();
  img.onload = () => {
    if (previewMode === "off") return;
    const old = stage.querySelector("img.live");
    img.className = "live" + (previewMode === "calm" && old ? " fade" : "");
    if (!old) { stage.innerHTML = ""; stage.appendChild(img); return; }
    img.style.position = "absolute";               // the new picture fades in on top of the old one
    stage.appendChild(img);
    setTimeout(() => { old.remove(); img.style.position = ""; }, previewMode === "calm" ? 380 : 0);
  };
  img.src = src;
}

function fullSize(e) {          // the finished image (not the live preview), as large as the window allows
  const img = e.target;
  if (img.tagName !== "IMG" || img.src.indexOf("/api/gen/image") < 0) return;
  const box = document.createElement("div");
  box.className = "lightbox"; box.title = "Click outside the image, or press Esc, to close";
  const panel = document.createElement("div"); panel.className = "panel";
  const big = document.createElement("img"); big.src = img.src; big.alt = "";
  const x = document.createElement("button"); x.className = "x"; x.textContent = "\u00d7"; x.title = "Close";
  panel.appendChild(big); panel.appendChild(x); box.appendChild(panel);
  const close = () => { box.remove(); document.removeEventListener("keydown", onKey); };
  const onKey = k => { if (k.key === "Escape") close(); };
  box.addEventListener("click", e2 => { if (e2.target === box) close(); });
  x.addEventListener("click", close); document.addEventListener("keydown", onKey);
  document.body.appendChild(box);
}
function esc(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function say(text, kind) {
  const m = document.getElementById("msg");
  m.innerHTML = '<span class="' + (kind || "") + '">' + esc(text) + "</span>"; m.style.display = "block";
  clearTimeout(say.t); say.t = setTimeout(() => m.style.display = "none", 9000);
}
async function get(path) { const r = await fetch(path); const j = await r.json(); if (!j.ok) throw new Error(j.error); return j.result; }
async function act(name, body) {
  const r = await fetch("/api/" + name, { method: "POST",
    headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body || {}) });
  const j = await r.json();
  if (!j.ok) { say(j.error, "bad"); throw new Error(j.error); }
  if (typeof j.result === "string") say(j.result, "ok");
  return j.result;
}
function fill(id, list, value) {
  const el = document.getElementById(id);
  el.innerHTML = list.map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (value !== undefined && list.includes(value)) el.value = value;
}
function loraInfo(name) {
  const base = (name || "").split(/[\\/]/).pop();
  const k = (opts.lora_info || {})[base] || {};
  return { triggers: k.triggers || [], slider: k.slider || /slider/i.test(name || ""), page: k.page || "", name: k.name || "",
           known: base in (opts.lora_info || {}) };
}
// A LoRA SMACLE knows nothing about: look it up on Civitai by fingerprint (once per file), quietly.
const loraLookups = new Set();
async function lookUpLora(name) {
  const base = (name || "").split(/[\\/]/).pop();
  if (!name || loraLookups.has(base)) return;
  loraLookups.add(base);
  let found = null;
  try {
    const r = await fetch("/api/identify-lora", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify({ lora: name }) });
    const j = await r.json();
    if (j.ok) found = j.result;
  } catch (e) {}
  if (!found) loraLookups.delete(base);       // e.g. no tunnel yet: try again after the lists are reloaded
  opts.lora_info = opts.lora_info || {};
  opts.lora_info[base] = found ? { triggers: found.triggers || [], slider: /slider/i.test(name + " " + (found.name || "")),
                                   name: found.name, page: found.page, notfound: !found.page }
                               : { triggers: [], failed: true };
  document.querySelectorAll("#loras .lora").forEach(el => { if (el._draw) el._draw(el.querySelector("input.w").value); });
}
// Slider LoRAs: -3..+3 unless the maker's notes mention a wider weight, or the user typed a bigger number.
// Remembered per LoRA file in this browser; a failed look-up just keeps -3..+3, without a message.
function loraKey(name) { return String(name).split(/[\\/]/).pop(); }
function loraRanges() { try { return JSON.parse(localStorage.getItem("smacle-lora-range") || "{}"); } catch (e) { return {}; } }
function loraRangeSet(name, how, value) {
  const all = loraRanges(), k = loraKey(name), old = all[k] || {};
  old[how] = value; all[k] = old;
  try { localStorage.setItem("smacle-lora-range", JSON.stringify(all)); } catch (e) {}
}
function loraRange(name) {
  const r = loraRanges()[loraKey(name)] || {};
  return Math.max(3, r.user || 0, r.maker || 0);
}
function weightFromNotes(lines) {
  let top = 0;
  (lines || []).filter(l => /weight|strength/i.test(l)).forEach(l =>
    (l.match(/[-+]?\d+(?:\.\d+)?/g) || []).map(Number).forEach(n => { if (Math.abs(n) <= 20 && Math.abs(n) > top) top = Math.abs(n); }));
  return Math.ceil(top);
}
async function loraDetectRange(name, page, redraw) {
  loraRangeSet(name, "maker", 0);                          // asked once per LoRA file
  try {
    const r = await fetch("/api/maker-notes", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify({ page: page }) });
    const j = await r.json();
    const top = j.ok ? weightFromNotes(j.result.lines) : 0;
    if (top > 3) { loraRangeSet(name, "maker", top); redraw(); }
  } catch (e) {}
}
function hideLoraNotes() { const b = document.getElementById("lora-notes"); if (b) { b.style.display = "none"; b.dataset.page = ""; } }
function addLora(name, weight) {
  hideLoraNotes();
  if (!opts.loras.length) { say("There are no LoRAs on the instance.", "bad"); return; }
  const d = document.createElement("div"); d.className = "lora"; d.style.flexWrap = "wrap";
  const sel = document.createElement("select");
  sel.innerHTML = opts.loras.map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (name && opts.loras.includes(name)) sel.value = name;
  d.appendChild(sel);
  const rest = document.createElement("span"); rest.style.cssText = "display:contents";
  d.appendChild(rest);
  const draw = (w) => {
    const info = loraInfo(sel.value);
    const val = w !== undefined ? w : (info.slider ? 0 : 1);
    rest.innerHTML = (info.slider
      ? '<input type="range" min="' + (-loraRange(sel.value)) + '" max="' + loraRange(sel.value) + '" step="0.05" value="' +
        Math.max(-loraRange(sel.value), Math.min(loraRange(sel.value), val)) + '" style="flex:1 1 90px" title="Slider LoRA: -' +
        loraRange(sel.value) + ' to +' + loraRange(sel.value) + ' (type a bigger number in the box and the slider follows)">'
      : "") +
      '<input type="text" inputmode="decimal" class="w" value="' + val + '" title="Weight" style="width:56px">' +
      (info.page ? '<a href="' + esc(info.page) + '" target="_blank" title="' + esc(info.name || "Model page") +
        '" style="white-space:nowrap">model page &#8599;</a>' +
        ' <a href="#" style="white-space:nowrap" title="What the maker writes on this LoRA\'s Civitai page" onclick="showNotes(' +
        esc(JSON.stringify(info.page)) + '); return false">notes</a>'
        : !info.known ? '<span class="muted" style="font-size:12px; white-space:nowrap">finding page…</span>'
        : (opts.lora_info[sel.value.split(/[\\/]/).pop()] || {}).notfound
          ? '<span class="muted" style="font-size:12px; white-space:nowrap" title="SMACLE fingerprinted this file; Civitai does not know it">not on Civitai</span>' : "") +
      '<button title="Remove" onclick="this.closest(\'.lora\').remove(); hideLoraNotes()">&times;</button>' +
      (info.triggers.length ? '<div class="muted" style="flex-basis:100%; font-size:12px">Trigger: ' + esc(info.triggers.join(", ")) +
        ' <a href="#" onclick="addTriggers(' + esc(JSON.stringify(info.triggers)) + '); return false">insert</a></div>' : "") +
      (info.slider ? '<div class="muted" style="flex-basis:100%; font-size:12px">Slider LoRA: 0 = no effect, negative and positive push opposite ways.</div>' : "");
    const range = rest.querySelector("input[type=range]"), box = rest.querySelector("input.w");
    if (range) {
      range.oninput = () => box.value = range.value;
      box.oninput = () => {
        const n = parseFloat(box.value);
        if (isNaN(n)) return;
        if (Math.abs(n) > loraRange(sel.value)) {             // the user goes further: the slider follows, and remembers
          loraRangeSet(sel.value, "user", Math.ceil(Math.abs(n)));
          range.min = -loraRange(sel.value); range.max = loraRange(sel.value);
        }
        range.value = n;
      };
      if (info.page && loraRanges()[loraKey(sel.value)] === undefined) loraDetectRange(sel.value, info.page,
        (n => () => { if (loraKey(sel.value) === n) draw(rest.querySelector("input.w").value); })(loraKey(sel.value)));
    }
    if (!info.known) lookUpLora(sel.value);
  };
  d._draw = draw;
  sel.onchange = () => { hideLoraNotes(); draw(); };
  draw(weight);
  document.getElementById("loras").appendChild(d);
}
function addTriggers(words) {
  const box = document.getElementById("positive");
  const missing = words.filter(w => !box.value.toLowerCase().includes(w.toLowerCase()));
  if (!missing.length) { say("The trigger words are already in the prompt.", "ok"); return; }
  box.value = box.value.replace(/[\s,]*$/, "") + (box.value.trim() ? ", " : "") + missing.join(", ");
  say("Trigger words added: " + missing.join(", "), "ok");
}
function insertLora() {
  const name = document.getElementById("lora-ins").value; if (!name) return;
  addLora(name);
  const info = loraInfo(name);
  if (info.triggers.length) addTriggers(info.triggers);
  else say("LoRA added. Its maker gives no trigger words" + (info.slider ? " (slider LoRA: set its strength with the slider)." : "."), "ok");
}
function pickPreset() {
  const p = PRESETS[document.getElementById("preset").selectedIndex - 1];
  if (p) { document.getElementById("width").value = p[1]; document.getElementById("height").value = p[2]; }
  scaleText();
}
function swapSize() { const a = document.getElementById("width"), b = document.getElementById("height"); [a.value, b.value] = [b.value, a.value]; scaleText(); }
// 0.80.0: the size times the scale, the ratio kept; a scaled side rounded to a multiple of 16, a half upwards
// (gen_size in smacle.py does the same)
function scaleText() {
  const s = +document.getElementById("scale").value || 1;
  const w = parseInt(document.getElementById("width").value, 10), h = parseInt(document.getElementById("height").value, 10);
  const out = document.getElementById("scale-text"), warn = document.getElementById("scale-warn");
  if (!(w > 0 && h > 0)) { out.textContent = "\u00d7" + s.toFixed(2); warn.style.display = "none"; return; }
  const side = n => s <= 1 ? n : Math.max(64, Math.round(n * s / 16) * 16);
  const bw = side(w), bh = side(h), mp = (bw * bh / 1e6).toFixed(1);
  out.textContent = "\u00d7" + s.toFixed(2) + ": " + bw + " \u00d7 " + bh + " (" + mp + " MP)";
  out.className = bw > 4096 || bh > 4096 ? "bad" : "muted";
  warn.style.display = s > 1.5 || bw > 4096 || bh > 4096 ? "" : "none";
  warn.textContent = bw > 4096 || bh > 4096 ? "Too big: at most 4096 per side."
    : "Above about \u00d71.5 many models can start to repeat things (a second figure, an extra head). More room, but a try: an unwanted image is simply deleted.";
  hiresText();
  compareFrames();
}
// 0.82.0: hires fix, one or two passes; each size rounded to a multiple of 16, a half upwards (hires_passes in
// smacle.py does the same). Empty steps and CFG fields show and use the values above.
function hiresText() {
  const el = document.getElementById("hires_passes"); if (!el) return;
  const n = +el.value || 0, v = id => document.getElementById(id).value;
  const s = +v("scale") || 1, w0 = parseInt(v("width"), 10), h0 = parseInt(v("height"), 10);
  const sideS = x => s <= 1 ? x : Math.max(64, Math.round(x * s / 16) * 16);
  let w = sideS(w0), h = sideS(h0); const parts = [];
  for (const i of [1, 2]) {
    const f = +v("hr" + i + "_factor") || 1, d = +v("hr" + i + "_denoise") || 0;
    document.getElementById("hires-p" + i).style.display = i <= n ? "" : "none";
    document.getElementById("hr" + i + "_factor_text").textContent = "\u00d7" + f.toFixed(2);
    document.getElementById("hr" + i + "_denoise_text").textContent = d.toFixed(2);
    document.getElementById("hr" + i + "_steps").placeholder = "same (" + (v("steps") || "?") + ")";
    document.getElementById("hr" + i + "_cfg").placeholder = "same (" + (v("cfg") || "?") + ")";
    if (i <= n && w > 0 && h > 0) {
      w = Math.max(64, Math.round(w * f / 16) * 16); h = Math.max(64, Math.round(h * f / 16) * 16);
      parts.push('<span class="' + (w > 4096 || h > 4096 ? "bad" : "") + '">pass ' + i + ": " + w + " \u00d7 " + h +
        " (" + (w * h / 1e6).toFixed(1) + " MP)</span>");
    }
  }
  const t = document.getElementById("hires-text");
  t.style.display = parts.length ? "" : "none";
  t.innerHTML = "Size after " + parts.join(", ") + (w > 4096 || h > 4096 ? ". Too big: at most 4096 per side." : ".");
}
function fillHiresUpscalers(values) {
  const list = opts.upscalers || [];
  [1, 2].forEach((i, k) => { const el = document.getElementById("hr" + i + "_upscaler");
    el.innerHTML = '<option value="">none: plainly</option>' + list.map(x => '<option value="' + esc(x) + '">' + esc(x) + "</option>").join("");
    if (values[k] && list.includes(values[k])) el.value = values[k]; });
}
function setHires(passes, list) {
  if (passes !== undefined && passes !== null) document.getElementById("hires_passes").value = String(passes);
  (list || []).slice(0, 2).forEach((p, k) => { const i = k + 1, put = (id, x) => { if (x !== undefined && x !== null) document.getElementById(id).value = String(x); };
    put("hr" + i + "_upscaler", p.upscaler); put("hr" + i + "_factor", p.factor); put("hr" + i + "_denoise", p.denoise);
    put("hr" + i + "_steps", p.steps); put("hr" + i + "_cfg", p.cfg); });
  hiresText();
}
function insertEmbedding() {
  const name = document.getElementById("emb").value; if (!name) return;
  const box = lastBox || document.getElementById("negative");
  const add = "embedding:" + name;
  box.value = box.value.replace(/\s*$/, "") + (box.value.trim() ? ", " : "") + add;
  box.focus();
}
function settings() {
  const v = id => document.getElementById(id).value;
  return { model: v("model"), text_encoder: v("text_encoder"), te_type: v("te_type"), vae: v("vae"), upscaler: v("upscaler"), clip_skip: +v("clip_skip"), sampler: v("sampler"), scheduler: v("scheduler"),
    steps: v("steps"), cfg: v("cfg"), width: v("width"), height: v("height"), scale: +v("scale"), seed: v("seed") || -1,
    batch_size: v("batch_size"), batch_count: v("batch_count"), positive: v("positive"), negative: v("negative"),
    ws_save: document.getElementById("ws_save").checked && !document.getElementById("ws_save").disabled,
    keep_meta: document.getElementById("keep_meta").checked,
    forget_prompt: document.getElementById("forget_prompt").checked,
    hires_passes: +v("hires_passes"),
    hires: [1, 2].map(i => ({ upscaler: v("hr" + i + "_upscaler"), factor: +v("hr" + i + "_factor"),
      denoise: +v("hr" + i + "_denoise"), steps: v("hr" + i + "_steps").trim(), cfg: v("hr" + i + "_cfg").trim() })),
    loras: [...document.querySelectorAll("#loras .lora")].map(d => ({ name: d.querySelector("select").value,
      weight: parseFloat(d.querySelector("input.w").value) || 0 })) };
}
async function load() {
  try { opts = await get("/api/gen/options"); }
  catch (e) { document.getElementById("notready").style.display = "block"; setTimeout(load, 4000); return; }
  document.getElementById("notready").style.display = "none";
  document.getElementById("app").style.display = "grid";
  const s = opts.settings;
  fill("model", opts.checkpoints, s.model); fill("sampler", opts.samplers, s.sampler); fill("scheduler", opts.schedulers, s.scheduler);
  fillOpt("text_encoder", opts.text_encoders, s.text_encoder);
  fillUpscalers("");                         // upscaling starts at "none" every time (the author's choice)
  document.getElementById("keep_meta").checked = s.keep_meta !== false;
  document.getElementById("forget_prompt").checked = !!s.forget_prompt;
  fill("te_type", opts.te_types, s.te_type);
  for (const id of ["ws_save", "ws_save_off", "keep_meta", "forget_prompt"])
    document.getElementById(id).onchange = () => { const o = settings();
      act("gen-saveway", { ws_save: o.ws_save, keep_meta: o.keep_meta, forget_prompt: o.forget_prompt }).catch(() => {}); };
  { const w = document.getElementById("ws_save"), off = document.getElementById("ws_save_off");
    w.checked = !!s.ws_save && opts.ws_save_available; off.checked = !w.checked; w.disabled = !opts.ws_save_available;
    const f = document.getElementById("outfolder"); f.value = opts.folder; f.placeholder = opts.default_folder;
    if (!opts.ws_save_available) w.parentNode.title = "This ComfyUI does not have the SaveImageWebsocket node."; }
  fillOpt("vae", opts.vaes, s.vae);
  teTypeRow();
  modelInfo();
  fill("emb", opts.embeddings);
  if (!opts.embeddings.length) document.getElementById("emb").innerHTML = '<option value="">(no embeddings on the instance)</option>';
  fill("lora-ins", opts.loras);
  if (!opts.loras.length) document.getElementById("lora-ins").innerHTML = '<option value="">(no LoRAs on the instance)</option>';
  document.getElementById("preset").innerHTML = '<option>Choose a size…</option>' + PRESETS.map(p => "<option>" + p[0] + "</option>").join("");
  for (const k of ["clip_skip","steps","cfg","width","height","seed","batch_size","batch_count","positive","negative"])
    document.getElementById(k).value = s[k];
  document.getElementById("scale").value = s.scale || 1;
  // 0.82.0: hires fix starts off every time, like "Upscale with"; the numbers of each pass are remembered
  const hires = Array.isArray(s.hires) ? s.hires : [];
  fillHiresUpscalers(hires.map(p => p && p.upscaler));
  setHires(0, hires.map(p => Object.assign({}, p, { upscaler: undefined })));
  scaleText();
  document.getElementById("loras").innerHTML = "";
  (s.loras || []).forEach(l => addLora(l.name, l.weight));
  poll();
}
async function reloadLists(quiet) {
  if (!opts) return;
  const cur = settings();
  try { opts = await get("/api/gen/options"); } catch (e) { say(e.message, "bad"); return; }
  fill("model", opts.checkpoints, cur.model);
  fill("sampler", opts.samplers, cur.sampler); fill("scheduler", opts.schedulers, cur.scheduler);
  fillOpt("text_encoder", opts.text_encoders, cur.text_encoder); fill("te_type", opts.te_types, cur.te_type);
  fillUpscalers(cur.upscaler);
  fillHiresUpscalers(cur.hires.map(p => p.upscaler)); hiresText();
  fillOpt("vae", opts.vaes, cur.vae); teTypeRow(); modelInfo();
  fill("emb", opts.embeddings);
  if (!opts.embeddings.length) document.getElementById("emb").innerHTML = '<option value="">(no embeddings on the instance)</option>';
  fill("lora-ins", opts.loras);
  document.getElementById("loras").innerHTML = "";
  cur.loras.forEach(l => addLora(l.name, l.weight));
  if (!quiet) say("Lists reloaded from the instance.", "ok");
}
// Starting points per base model. Where a model card gives settings, the text says so and links it;
// the others are plain starting points, not official advice. Your model's own page always comes first.
const PONY_CARD = "https://huggingface.co/LyliaEngine/Pony_Diffusion_V6_XL";
const NOOB_CARD = "https://huggingface.co/Laxhar/noobai-XL-1.0";
const ILLUSTRIOUS_CARD = "https://huggingface.co/OnomaAIResearch/Illustrious-xl-early-release-v0";
const KREA_TURBO_CARD = "https://huggingface.co/krea/Krea-2-Turbo";
const MOSS_CARD = "https://huggingface.co/OpenMOSS-Team/MOSS-Image-SFT";
const ANIMA_CARD = "https://huggingface.co/circlestone-labs/Anima";
const PRESETS_BY_BASE = {
  "Illustrious": [
    { name: "Euler a, normal", sampler: "euler_ancestral", scheduler: "normal", steps: 25, cfg: 5.5, clip: 2, src: ILLUSTRIOUS_CARD,
      why: "Illustrious's model card (v0.1): Euler a, 20-28 steps, CFG 5-7.5. CLIP skip 2 and the scheduler come from the community, not the card. Check your model's page for the maker's own settings." },
    { name: "DPM++ 2M, Karras", sampler: "dpmpp_2m", scheduler: "karras", steps: 28, cfg: 5, clip: 2,
      why: "Not ancestral: no fresh noise every step, so the image settles as steps go up (Euler a keeps changing)." }],
  "NoobAI": [
    { name: "Euler a, normal", sampler: "euler_ancestral", scheduler: "normal", steps: 28, cfg: 5, clip: 2, src: NOOB_CARD,
      why: "NoobAI-XL's model card (1.0, based on Illustrious): Euler a, 25-30 steps, CFG 5-6. CLIP skip 2 and the scheduler come from the community. NoobAI also has V-prediction versions; check your model's page." }],
  "Pony": [
    { name: "Euler a, normal", sampler: "euler_ancestral", scheduler: "normal", steps: 25, cfg: 7, clip: 2, src: PONY_CARD,
      why: "Pony's model card: Euler a, 25 steps, CLIP skip 2, about 1024 px, score tags (score_9, score_8_up, …), no negative prompt needed. The card gives no CFG or scheduler; 7 is a guess." }],
  "SDXL 1.0": [
    { name: "DPM++ 2M, Karras", sampler: "dpmpp_2m", scheduler: "karras", steps: 30, cfg: 7, clip: 1,
      why: "A starting point, not an official recommendation: check your model's page." },
    { name: "Euler a, normal", sampler: "euler_ancestral", scheduler: "normal", steps: 25, cfg: 6, clip: 1,
      why: "Ancestral: fresh noise every step, so the image keeps changing when you change the number of steps." }],
  "SD 1.5": [
    { name: "DPM++ 2M, Karras", sampler: "dpmpp_2m", scheduler: "karras", steps: 25, cfg: 7, clip: 1,
      why: "A starting point, not an official recommendation: check your model's page, also for CLIP skip." }],
  "Anima": [
    { name: "er_sde, normal", sampler: "er_sde", scheduler: "normal", steps: 35, cfg: 4.5, clip: 1, src: ANIMA_CARD,
      why: "Anima's model card: er_sde is 'a reasonable default', 30-50 steps, CFG 4-5 (it names no scheduler). " +
           "Its negative prompt: worst quality, low quality, score_1, score_2, score_3, artist name, blurry, jpeg artifacts, chromatic aberration." },
    { name: "er_sde, beta57", sampler: "er_sde", scheduler: "beta57", steps: 35, cfg: 4.5, clip: 1, r4l: true, src: ANIMA_CARD,
      why: "Anima's model card suggests the beta57 scheduler (from RES4LYF) for a more realistic or painterly look and better textures." },
    { name: "res_multistep, beta57", sampler: "res_multistep", scheduler: "beta57", steps: 35, cfg: 4.5, clip: 1, r4l: true,
      why: "Not from the model card: a combination from the community (res_multistep with RES4LYF's beta57)." },
    { name: "Turbo: er_sde, normal", sampler: "er_sde", scheduler: "normal", steps: 10, cfg: 1, clip: 1, src: ANIMA_CARD,
      why: "Only for Anima Turbo. Its model card: CFG 1 and 8-12 steps." }],
  // 0.97.0: Krea 2 and MOSS Image
  "Krea 2": [
    { name: "Turbo: er_sde, simple", sampler: "er_sde", scheduler: "simple", steps: 8, cfg: 1, clip: 1, src: KREA_TURBO_CARD,
      why: "Krea 2 Turbo's model card: 8 steps, guidance 0 (not explained), no sampler or scheduler. er_sde, simple and CFG 1 come from the community (a ComfyUI package)." },
    { name: "Raw: er_sde, simple", sampler: "er_sde", scheduler: "simple", steps: 52, cfg: 3.5, clip: 1,
      why: "From the community, not an official card: 52 steps, CFG 3.5 for Krea 2 Raw. er_sde, simple is SMACLE's own choice." }],
  "MOSS Image": [
    { name: "Euler, simple", sampler: "euler", scheduler: "simple", steps: 50, cfg: 3, clip: 1, src: MOSS_CARD,
      why: "MOSS Image's model card (SFT): flow-matching Euler, 50 steps, CFG 3, shift 5 (ComfyUI's own model already uses 5), 1024 x 1024, sizes in multiples of 16, negative prompt empty. The card names no scheduler: simple is SMACLE's own choice." }],
};
const NEEDS_OWN_FLOW = ["Anima", "Flux", "ZImage", "Qwen", "Wan", "HiDream", "Chroma", "Lumina", "SD 3", "Krea", "MOSS"];
function baseKey(base) {
  if (!base) return null;
  if (PRESETS_BY_BASE[base]) return base;
  for (const k of Object.keys(PRESETS_BY_BASE)) if (base.startsWith(k)) return k;
  // 0.97.0: Civitai's exact names for these were not looked up, so their start decides
  if (/^Krea\s*2/i.test(base)) return "Krea 2";
  if (/^MOSS/i.test(base)) return "MOSS Image";
  if (/^SDXL/.test(base)) return "SDXL 1.0";
  if (/^SD 1/.test(base)) return "SD 1.5";
  return null;
}
function fillUpscalers(value) {
  const el = document.getElementById("upscaler"), list = opts.upscalers || [];
  el.innerHTML = '<option value="">none</option>' + list.map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (value && list.includes(value)) el.value = value;
}
function fillOpt(id, list, value) {
  const el = document.getElementById(id);
  el.innerHTML = '<option value="">From the checkpoint</option>' + (list || []).map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (value && (list || []).includes(value)) el.value = value;
}
function teTypeRow() {
  document.getElementById("te-type-row").style.display = document.getElementById("text_encoder").value ? "flex" : "none";
}
// For models that need their own text encoder: pick likely files and encoder type, if nothing is chosen yet.
function suggestParts(base) {
  if (!base) return;
  const pick = (list, res) => { for (const re of res) { const f = (list || []).find(x => re.test(x)); if (f) return f; } return ""; };
  const te = document.getElementById("text_encoder"), tt = document.getElementById("te_type"), va = document.getElementById("vae");
  let rules = null;
  if (/^Anima/i.test(base)) rules = { te: [/anima/i, /qwen.?3/i, /qwen/i], type: [/anima/i, /cosmos/i, /qwen/i], vae: [/qwen.?image/i, /wan/i, /anima/i] };
  else if (/^Flux/i.test(base)) rules = { te: [/t5xxl/i, /t5/i], type: [/^flux$/i], vae: [/^ae\./i, /flux/i] };
  else if (/^ZImage|^Z-Image/i.test(base)) rules = { te: [/qwen.?3/i, /qwen/i], type: [/lumina/i, /qwen/i], vae: [/^ae\./i, /flux/i] };
  else if (/^Qwen/i.test(base)) rules = { te: [/qwen.?2\.?5/i, /qwen/i], type: [/qwen.?image/i, /qwen/i], vae: [/qwen.?image/i] };
  // 0.97.0: the encoder type is matched in the instance's own list (MOSS showed as "moss" there, "moss_image" in its docs)
  else if (/^Krea/i.test(base)) rules = { te: [/qwen3.?vl/i], type: [/krea2/i, /krea/i], vae: [/qwen.?image/i] };
  else if (/^MOSS/i.test(base)) rules = { te: [/qwen3\.?5/i], type: [/moss/i], vae: [/flux.?2/i] };
  if (!rules) return;
  let changed = false;
  if (!te.value) { const f = pick(opts.text_encoders, rules.te); if (f) { te.value = f; changed = true; } }
  if (te.value) { const t = pick(opts.te_types, rules.type); if (t) tt.value = t; }
  if (!va.value) { const f = pick(opts.vaes, rules.vae); if (f) { va.value = f; changed = true; } }
  teTypeRow();
  if (changed) say("Text encoder / VAE suggested for " + base + "; check them under Model.", "ok");
}
function modelInfo() {
  const name = document.getElementById("model").value, el = document.getElementById("model-info");
  const k = (opts.known || {})[name];
  document.getElementById("presets").style.display = "none";
  document.getElementById("notes").style.display = "none";
  const box = document.getElementById("cmp-box");
  if (cmpTipBase === null && box && box.open && opts) compareOpen();   // 0.97.0: the Compare tips follow the model
  if (!k) {
    el.innerHTML = 'Base model unknown. <button onclick="identify()">Identify via Civitai</button>';
    return;
  }
  const own = k.base && NEEDS_OWN_FLOW.some(x => k.base.startsWith(x));
  if (own) suggestParts(k.base);
  el.innerHTML = "Base model: <b>" + esc(k.base || "unknown") + "</b>" +
    (k.page ? ' &middot; <a href="' + esc(k.page) + '" target="_blank">' + esc(k.name) + " &#8599;</a>" : " &middot; " + esc(k.name || "")) +
    (own ? '<br><span class="warn">This type needs its own text encoder (and often VAE): choose them below.</span>' : "");
}
async function identify() {
  const el = document.getElementById("model-info");
  el.textContent = "Fingerprinting the file on the instance and asking Civitai… (big files take a little while)";
  try {
    const info = await act("identify-model", { model: document.getElementById("model").value });
    opts.known = opts.known || {}; opts.known[document.getElementById("model").value] = info;
  } catch (e) {}
  modelInfo();
}
// 0.88.2: fields filled in for you (from an image, or "Use these settings") are kept at once, not only at Generate
function rememberFields() { act("gen-remember", settings()).catch(() => {}); }
// A7: on the user's click only. Takes the example images' most common values; prompts are never touched.
function useExampleSettings(u) {
  const names = { sampler: "sampler", scheduler: "scheduler", steps: "steps", cfg: "CFG", clip_skip: "CLIP skip",
                  width: "width", height: "height" };
  const filled = [], kept = [];
  Object.keys(names).forEach(k => {
    const el = document.getElementById(k);
    if (!el) return;
    const ok = u[k] !== undefined && u[k] !== null &&
      (el.tagName !== "SELECT" || Array.from(el.options).some(o => o.value === String(u[k])));
    if (ok) { el.value = String(u[k]); el.dispatchEvent(new Event("input")); el.dispatchEvent(new Event("change")); filled.push(names[k]); }
    else kept.push(names[k]);
  });
  // the examples' own size is the size they were made at: the scale goes back to 1 (0.80.0)
  if (filled.includes("width") || filled.includes("height")) { document.getElementById("scale").value = 1; scaleText(); }
  if (filled.length) rememberFields();
  say(filled.length ? "Filled in: " + filled.join(", ") + "." + (kept.length ? " Kept yours: " + kept.join(", ") +
      " (not in the examples, or not available here)." : "") : "None of the example values fit this screen; nothing was changed.",
      filled.length ? "ok" : "bad");
}
// 0.81.0: the settings an image was made with, filled in here (from SMACLE, ComfyUI, Stability Matrix, A1111, Forge,
// Civitai). The image is read in this browser; only its text goes to SMACLE on this PC (127.0.0.1), never the picture,
// and SMACLE keeps and logs nothing of it. Only on the user's own drop or click; the prompt is shown, not sent anywhere.
function pngTexts(buf) {
  const u = new Uint8Array(buf), d = new DataView(buf), sig = [137, 80, 78, 71, 13, 10, 26, 10];
  if (u.length < 8 || sig.some((b, i) => u[i] !== b)) return null;
  const out = []; let pos = 8, total = 0;
  while (pos + 12 <= u.length) {
    const len = d.getUint32(pos), type = String.fromCharCode(u[pos + 4], u[pos + 5], u[pos + 6], u[pos + 7]);
    if (pos + 12 + len > u.length) break;
    if ((type === "tEXt" || type === "iTXt" || type === "zTXt") && total + len <= 8000000) {
      let s = ""; const body = u.subarray(pos + 8, pos + 8 + len);
      for (let i = 0; i < body.length; i += 32768) s += String.fromCharCode.apply(null, body.subarray(i, i + 32768));
      out.push({ type: type, data: btoa(s) }); total += len;
    }
    if (type === "IEND") break;
    pos += 12 + len;
  }
  return out;
}
async function importImage(file) {
  if (!file) return;
  if (!opts) { say("Wait until this screen has its lists from the instance, then try again.", "bad"); return; }
  let chunks = null;
  try { chunks = pngTexts(await file.arrayBuffer()); } catch (e) {}
  if (chunks === null) { say("SMACLE reads the settings from PNG images only, and this file is not one.", "bad"); return; }
  if (!chunks.length) { say("This image carries no settings: it was saved without them, or by a program that does not write them.", "bad"); return; }
  let r;
  try {
    r = await act("gen-import", { chunks: chunks, choices: { checkpoints: opts.checkpoints, loras: opts.loras,
      samplers: opts.samplers, schedulers: opts.schedulers, text_encoders: opts.text_encoders, te_types: opts.te_types,
      vaes: opts.vaes, upscalers: opts.upscalers || [] } });
  } catch (e) { return; }
  applyImport(r, file.name || "");
}
function applyImport(r, name) {
  const f = r.fields, put = (id, v) => { document.getElementById(id).value = String(v); };
  for (const k of ["text_encoder", "te_type", "vae", "upscaler", "model", "sampler", "scheduler", "steps", "cfg",
                   "clip_skip", "width", "height", "seed", "batch_size", "positive", "negative"])
    if (k in f) put(k, f[k]);
  if ("width" in f) document.getElementById("scale").value = 1;   // the image's own size: the scale goes back to 1
  scaleText();
  if (r.loras) { hideLoraNotes(); document.getElementById("loras").innerHTML = ""; r.loras.forEach(l => addLora(l.name, l.weight)); }
  if ("hires_passes" in f) setHires(f.hires_passes, f.hires);
  teTypeRow(); modelInfo(); batchNotice();
  rememberFields();
  const box = document.getElementById("import-box");
  box.innerHTML = '<button style="float:right" title="Close" onclick="this.parentNode.style.display=\'none\'">&times;</button>' +
    "<b>Settings from the image</b>" + (name ? ' <span class="muted">' + esc(name) + "</span>" : "") +
    '<div class="muted" style="font-size:13px">Read from ' + esc(r.source) + ".</div>" +
    '<div style="margin-top:4px">Filled in: ' + esc(r.filled.join(", ")) + ".</div>" +
    (r.kept.length ? '<div class="muted">Not in the image or not available here, so left as they were: ' + esc(r.kept.join(", ")) + ".</div>" : "") +
    (r.notes.length ? '<ul style="margin:6px 0 0 18px; padding:0">' + r.notes.map(n => '<li class="warn">' + esc(n) + "</li>").join("") + "</ul>" : "") +
    ("seed" in f ? '<div class="muted" style="margin-top:4px">The seed is the image\'s own, so the same settings give this ' +
      "picture again (or very nearly). Press Random under Seed for a new one.</div>" : "");
  box.style.display = "block";
  box.scrollIntoView({ block: "nearest" });
}
// Drop a PNG anywhere on this screen, or one of the pictures in the row under the image (made here).
function dropKind(e) {
  const t = e.dataTransfer ? [...e.dataTransfer.types] : [];
  return t.includes("Files") ? "file" : t.includes("text/uri-list") ? "link" : "";
}
document.addEventListener("dragover", e => { if (dropKind(e)) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; } });
document.addEventListener("drop", async e => {
  if (e.dataTransfer && e.dataTransfer.files.length) { e.preventDefault(); importImage(e.dataTransfer.files[0]); return; }
  if (dropKind(e) !== "link") return;
  let url = null;
  try { url = new URL(e.dataTransfer.getData("text/uri-list").split("\n")[0].trim(), location.href); } catch (err) {}
  if (!url || url.origin !== location.origin || url.pathname !== "/api/gen/image") return;   // anything else: as before
  e.preventDefault();
  try { const r = await fetch(url.href); importImage(new File([await r.blob()], url.searchParams.get("path") || "")); }
  catch (err) { say("Could not read that picture.", "bad"); }
});
async function showNotes(loraPage) {
  const box = document.getElementById(loraPage ? "lora-notes" : "notes");
  if (box.style.display === "block" && box.dataset.page === (loraPage || "")) { box.style.display = "none"; return; }  // the button opens and closes
  if (!loraPage) document.getElementById("presets").style.display = "none";        // one panel at a time
  box.dataset.page = loraPage || "";
  box.style.display = "block";
  box.innerHTML = '<span class="muted">Reading the model page on Civitai…</span>';
  let n;
  try {
    const r = await fetch("/api/maker-notes", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN },
      body: JSON.stringify(loraPage ? { page: loraPage } : { model: document.getElementById("model").value }) });
    const j = await r.json();
    if (!j.ok) { box.innerHTML = '<span class="muted">' + esc(j.error) + "</span>"; return; }
    n = j.result;
  } catch (e) { box.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; return; }
  const ex = n.examples;
  box.innerHTML =
    '<div class="muted" style="margin-bottom:4px">From <a href="' + esc(n.page) + '" target="_blank">' + esc(n.name) + " &#8599;</a>. Shown only; nothing is filled in.</div>" +
    (n.lines.length ? '<div style="border-top:1px solid var(--line); padding:6px 0"><b>About settings, in the maker\'s words</b>' +
       (n.only ? '<div class="muted" style="font-size:12px; margin-top:2px">' + esc(n.only) + "</div>" : "") +
       n.lines.map(l => '<div style="font-size:13px; margin-top:3px">' + esc(l) + "</div>").join("") + "</div>"
     : '<div class="muted" style="border-top:1px solid var(--line); padding:6px 0">SMACLE found no settings in the maker\'s ' +
       'text. Have a look at the <a href="' + esc(n.page) + '" target="_blank">model page &#8599;</a> itself.</div>') +
    (ex.settings.length ? '<div style="border-top:1px solid var(--line); padding:6px 0"><b>Used for the ' + ex.count + ' example image(s)</b>' +
       ex.settings.map(s => '<div style="font-size:13px; margin-top:3px"><span class="muted" style="display:inline-block; width:72px">' + esc(s[0]) + "</span>" + esc(s[1]) + "</div>").join("") +
       (!loraPage && ex.use && Object.keys(ex.use).length
         ? '<div style="margin-top:6px"><button id="use-ex" title="Fills in only these values; your prompts are never touched">Use these settings</button></div>' : "") +
       "</div>" : "");
  const useBtn = document.getElementById("use-ex");
  if (useBtn) useBtn.onclick = () => useExampleSettings(ex.use);
}
function showPresets() {
  const box = document.getElementById("presets");
  if (box.style.display === "block") { box.style.display = "none"; return; }   // the button opens and closes
  document.getElementById("notes").style.display = "none";                     // one panel at a time
  const k = (opts.known || {})[document.getElementById("model").value];
  const key = baseKey(k && k.base);
  const list = key ? PRESETS_BY_BASE[key] : null;
  if (!list) {
    box.innerHTML = '<span class="muted">' + (k ? "No suggested settings known for " + esc(k.base || "this model") + ". Check your model's page."
      : "First let SMACLE find out what this model is (see under Model).") + "</span>";
  } else {
    box.innerHTML = '<div class="muted" style="margin-bottom:4px">For <b>' + esc(key) + "</b>:</div>" + list.map((p, i) => {
      const missing = !opts.samplers.includes(p.sampler) || !opts.schedulers.includes(p.scheduler);
      return '<div style="border-top:1px solid var(--line); padding:6px 0">' +
        "<b>" + esc(p.name) + "</b> &middot; " + p.steps + " steps &middot; CFG " + p.cfg + " &middot; CLIP skip " + p.clip +
        '<div class="muted">' + esc(p.why) + (p.src ? ' <a href="' + esc(p.src) + '" target="_blank">model card &#8599;</a>' : "") + "</div>" +
        (missing ? '<div class="warn" style="font-size:12px">Not available on this ComfyUI' + (p.r4l ? " (needs RES4LYF; switch it on in the main screen and restart ComfyUI)." : ".") + "</div>"
                 : '<button style="margin-top:4px" onclick="usePreset(\'' + key + '\',' + i + ')">Use this</button>') + "</div>";
    }).join("");
  }
  box.style.display = "block";
}
function usePreset(key, i) {
  const p = PRESETS_BY_BASE[key][i];
  const has = (id, v) => [...document.getElementById(id).options].some(o => o.value === v);
  if (!has("sampler", p.sampler) || !has("scheduler", p.scheduler)) {
    say("This ComfyUI does not offer " + p.sampler + " / " + p.scheduler + ". Press the reload button next to the model list; " +
        (p.r4l ? "if it is still missing, RES4LYF did not load (see Show ComfyUI log on the main screen)." : ""), "bad");
    return;
  }
  document.getElementById("sampler").value = p.sampler; document.getElementById("scheduler").value = p.scheduler;
  document.getElementById("steps").value = p.steps; document.getElementById("cfg").value = p.cfg;
  document.getElementById("clip_skip").value = p.clip;
  say("Suggested settings applied: " + p.name + ".", "ok");
  document.getElementById("presets").style.display = "none";
}
let lastStatus = null, logTimer = null;
function toggleLog() {
  const d = document.getElementById("logdrawer");
  const open = d.style.display !== "flex";
  d.style.display = open ? "flex" : "none";
  clearTimeout(logTimer);
  if (open) pullLog();
}
async function pullLog() {
  const d = document.getElementById("logdrawer");
  if (d.style.display !== "flex") return;
  if (lastStatus && lastStatus.instance) {
    try {
      const r = await act("comfy-live-log", { id: lastStatus.instance });
      const pre = document.getElementById("logtext");
      pre.textContent = r.log;
      if (document.getElementById("log-follow").checked) pre.scrollTop = pre.scrollHeight;
    } catch (e) {}
  } else document.getElementById("logtext").textContent = "No tunnel open: start it on the main SMACLE screen.";
  logTimer = setTimeout(pullLog, 2000);
}
async function restartComfy() {
  if (!lastStatus || !lastStatus.instance) { say("Open the tunnel on the main SMACLE screen first.", "bad"); return; }
  if (!confirm("Restart ComfyUI on the instance? A running generation stops.")) return;
  try { await act("comfy-restart", { id: lastStatus.instance }); } catch (e) { return; }
  if (document.getElementById("logdrawer").style.display !== "flex") toggleLog();
}
function fmtTime(sec) { return sec >= 60 ? Math.floor(sec / 60) + "m " + (sec % 60) + "s" : sec + "s"; }
function drawTicker(st) {
  const parts = [];
  if (st.gpu && st.gpu.name) parts.push("<b>" + esc(st.gpu.name) + "</b>");
  if (st.gpu && st.gpu.total) parts.push("VRAM " + ((st.gpu.total - st.gpu.free) / 1073741824).toFixed(1) + "/" + (st.gpu.total / 1073741824).toFixed(0) + " GB");
  if (st.running) {
    parts.push("<b>" + (st.rate ? st.rate.toFixed(2) + " it/s" : "… it/s") + "</b>");
    if (st.max) parts.push("step " + st.value + "/" + st.max);
    if (st.eta !== null && st.eta !== undefined) parts.push("ETA " + fmtTime(st.eta));
    if (st.elapsed !== null && st.elapsed !== undefined) parts.push("elapsed " + fmtTime(st.elapsed));
  } else if (st.last_duration) parts.push("last image " + st.last_duration + " s");
  parts.push("attention: <b>" + esc(st.attention || "unknown") + "</b>");
  document.getElementById("ticker").innerHTML = parts.join(" &middot; ");
}
async function generate() {
  try { await act("gen-start", settings()); } catch (e) { return; }
  document.getElementById("go").disabled = true; document.getElementById("stop").disabled = false;
  document.getElementById("status").textContent = "Sent to ComfyUI…";
  poll();
}
async function saveFolder() {
  try {
    const msg = await act("outputs-folder", { folder: document.getElementById("outfolder").value });
    say(msg, "ok");
    opts = await get("/api/gen/options"); document.getElementById("outfolder").value = opts.folder;
  } catch (e) {}
}
async function stopGen() { try { await act("gen-stop"); } catch (e) {} }
// Compare text encoders (0.87.0): the same prompt and settings, the same seeds, one image per encoder and seed
// 0.89.0: text encoders or checkpoints; the ticks of each are kept apart
const cmpTicks = { encoders: new Set(), checkpoints: new Set() };
let cmpShownWhat = "";
function compareWhat() { return document.getElementById("cmp-what-both").checked ? "both" :
  document.getElementById("cmp-what-ck").checked ? "checkpoints" : "encoders"; }
// 0.90.0: "both" shows both lists; every tick box carries its kind, so the ticks carry over between the three choices
function compareTicked(kind) { return [...document.querySelectorAll('#cmp-list input[data-kind="' + kind + '"]:checked')].map(i => i.value); }
function compareOpen() {
  const what = compareWhat(), list = document.getElementById("cmp-list");
  ["encoders", "checkpoints"].forEach(k => { if (list.querySelector('input[data-kind="' + k + '"]')) cmpTicks[k] = new Set(compareTicked(k)); });
  cmpShownWhat = what;
  const turbo = new RegExp("(^|[^a-z])(" + ((opts && opts.turbo_words) || []).join("|") + ")([^a-z]|$)", "i");
  const one = kind => { const names = (opts && (kind === "encoders" ? opts.text_encoders : opts.checkpoints)) || [], was = cmpTicks[kind];
    return names.length ? names.map(t => '<label style="display:flex; gap:6px; align-items:flex-start; margin:2px 0">' +
      '<input type="checkbox" data-kind="' + kind + '" style="flex:none; margin-top:3px" value="' + esc(t) + '"' + (was.has(t) ? " checked" : "") +
      // 0.97.0: a ticked checkpoint can change which base models the tips offer, so the card is drawn again
      ' onchange="' + (kind === "checkpoints" ? "compareOpen()" : "compareEstimate()") + '"><span>' + esc(t) + (kind === "checkpoints" && turbo.test(t) ? '<br><span class="muted" ' +
      'style="font-size:12px">name says turbo or distilled: usually wants its own steps and CFG, often CFG 1</span>' : "") +
      "</span></label>").join("")
      : '<span class="muted">No ' + (kind === "encoders" ? "text encoders" : "checkpoints") + " on the instance yet.</span>"; };
  const head = t => '<div class="muted" style="margin-top:6px; font-size:12px; text-transform:uppercase; letter-spacing:.04em">' + t + "</div>";
  list.innerHTML = what === "both" ? head("Checkpoints: A, B, C, D") + one("checkpoints") + head("Text encoders: 1, 2, 3, 4") + one("encoders") : one(what);
  document.getElementById("cmp-intro").textContent = what === "encoders"
    ? "Tick two or more (at most 6). Everything else comes from this screen; every encoder gets the same prompts and the " +
      "same seeds (your seed and the next ones, or random ones with seed -1), one image each."
    : what === "checkpoints"
    ? "Tick two or more (at most 12). Everything else comes from this screen, the same for every checkpoint: text encoder, " +
      "VAE, sampler, scheduler, steps, CFG, size, prompts and seeds; one image each."
    : "Tick 2 to 4 checkpoints and 2 to 4 text encoders: every checkpoint is made with every encoder, the rest from this " +
      "screen. In the grid a letter is a checkpoint and a digit an encoder: C2 is checkpoint C with encoder 2.";
  // 0.90.1 (the author: "a bit of a wall of text"): the tip in short blocks, the settings in bold, the negative prompt
  // selected whole with one click
  const tipPart = html => '<div style="margin-top:6px">' + html + "</div>";
  // 0.97.0: tips per base model (from the model on this screen, or chosen by hand); shipped text from the server
  // (the author, live test of 0.97.0) the list offers only the base models that matter here, see cmpBases()
  const tips = (opts && opts.compare_tips) || {}, base = cmpBase(), tip = base ? tips[base] : null;
  const offered = cmpBases(), shown = base && !offered.includes(base) ? offered.concat([base]) : offered;
  const choose = '<div style="margin-bottom:4px">Tips for: <select onchange="cmpSetBase(this.value)">' +
    shown.map(k => '<option value="' + esc(k) + '"' + (k === base ? " selected" : "") + ">" + esc(k) + "</option>").join("") +
    '<option value=""' + (base ? "" : " selected") + ">Other / not sure</option></select>" +
    (cmpTipBase === null && base && base === cmpScreenBase() ? ' <span class="muted">(from the model on this screen)</span>' : "") + "</div>";
  const baseTips = tip ? tip.lines.map(tipPart).join("") + tipPart('<a href="' + esc(tip.src) + '" target="_blank">model card &#8599;</a>')
    : ((opts && opts.compare_tip_neutral) || []).map(tipPart).join("");
  document.getElementById("cmp-tip").innerHTML = choose + (what === "encoders"
    ? "<b>Tip:</b> tick the text encoder the model was made with as well, as a reference." +
      tipPart("Encoders of one kind often differ only a little; several prompts and seeds show it better than one image.") + baseTips
    : "<b>Tip:</b> tick the base model as well, as a reference, and use the base model's settings above." + baseTips +
      tipPart("<b>Turbo or distilled</b> checkpoints want their own steps and CFG: compare those apart.") +
      (what === "both" ? tipPart("<b>Crossing grows fast:</b> 4 \u00d7 4 is 16 images per prompt and seed.") : ""));
  const box = document.getElementById("cmp-tests"), was2 = new Set([...box.querySelectorAll("input:checked")].map(i => i.value));
  const kind = what === "encoders" ? "encoders" : "checkpoints";
  const tests = (opts && opts.compare_tests) || [], mine = tests.filter(x => x[2] === kind), other = tests.filter(x => x[2] !== kind);
  const test = ([name, text, _kind, frame]) => '<label style="display:flex; gap:6px; align-items:flex-start; margin:4px 0"><input type="checkbox" ' +
    'style="flex:none; margin-top:3px" value="' + esc(name) + '"' + (was2.has(name) ? " checked" : "") + ' onchange="compareEstimate()"><span><b>' +
    esc(name) + "</b>" + (frame ? ' <span class="tagframe" title="Written for a ' + esc(frame) + ' image">' + esc(frame) + "</span>" : "") +
    ' <span class="muted">' + esc(cmpTestText(text)) + "</span></span></label>";
  box.innerHTML = head(kind === "checkpoints" ? "For checkpoints: how they look" : "For text encoders: how well they understand") +
    mine.map(test).join("") + head("Also useful") + other.map(test).join("");
  compareEstimate();
}
// 0.97.0: which base model the Compare card's tips and test prompts are for (null: from the model on this screen)
let cmpTipBase = null;
// the base model of one checkpoint, when the Compare card has tips for it ("" otherwise)
function cmpBaseOf(name) {
  const k = ((opts && opts.known) || {})[name], key = baseKey(k && k.base);
  return key && ((opts && opts.compare_tips) || {})[key] ? key : "";
}
function cmpScreenBase() { return cmpBaseOf(document.getElementById("model").value); }
// the base models "Tips for:" offers: those of the ticked checkpoints (when checkpoints are compared), else those in
// the model list, else all with tips; in the order of the tips
function cmpBases() {
  const all = Object.keys((opts && opts.compare_tips) || {});
  const of = names => { const found = new Set(names.map(cmpBaseOf).filter(Boolean)); return all.filter(k => found.has(k)); };
  let found = compareWhat() === "encoders" ? [] : of(compareTicked("checkpoints"));
  if (!found.length) found = of((opts && opts.checkpoints) || []);
  return found.length ? found : all;
}
function cmpBase() {
  if (cmpTipBase !== null) return cmpTipBase;
  const screen = cmpScreenBase(), offered = cmpBases();
  return !screen || offered.includes(screen) ? screen : (offered[0] || "");
}
function cmpSetBase(v) { cmpTipBase = v; compareOpen(); }
// a shipped test prompt as it is sent: Anima's head swapped for the chosen base model's prefix (or none)
function cmpTestText(text) {
  const head = (opts && opts.compare_head) || "", pre = ((opts && opts.compare_prefixes) || {})[cmpBase()] || "";
  return head && text.startsWith(head) ? pre + text.slice(head.length) : text;
}
// 0.96.0 (the author: "sometimes composition has a big effect"): a ticked test prompt written for the other frame
// than the size on this screen gets a quiet warning, and the choice to make it in its own frame
function compareFrames() {
  const el = document.getElementById("cmp-frame");
  if (!el || !opts) return;
  const w = parseInt(document.getElementById("width").value, 10), h = parseInt(document.getElementById("height").value, 10);
  const have = h > w ? "standing" : w > h ? "lying" : "", ticked = new Set(comparePrompts().tests);
  const off = ((opts && opts.compare_tests) || []).filter(t => ticked.has(t[0]) && t[3] && have && t[3] !== have).map(t => t[0]);
  el.style.display = off.length ? "" : "none";
  if (!off.length) return;
  const names = off.length === 1 ? off[0] : off.slice(0, -1).join(", ") + " and " + off[off.length - 1];
  const want = have === "lying" ? "standing" : "lying", text = document.getElementById("cmp-frame-text");
  // 0.96.1: "the other prompts" only when there are any (the screen's prompt, own prompts, tests that are not turned)
  const p = comparePrompts();
  const others = (p.screen ? 1 : 0) + p.own.length + p.tests.filter(t => !off.includes(t)).length;
  text.style.color = document.getElementById("cmp-own-frame").checked ? "var(--muted)" : "var(--warn)";
  text.textContent = document.getElementById("cmp-own-frame").checked
    ? names + " will be made at " + h + " \u00d7 " + w + " (" + want + ", " + (off.length === 1 ? "its" : "their") + " own frame)"
      + (others ? "; the other prompts at " + w + " \u00d7 " + h : "") + "."
    : names + (off.length === 1 ? " is" : " are") + " written for a " + want + " image; at " + w + " \u00d7 " + h + (want === "standing" ? " a head or feet may fall off the edge." : " what stands side by side may not fit.");
}
function comparePrompts() {
  return { screen: document.getElementById("cmp-screen").checked,
           tests: [...document.querySelectorAll("#cmp-tests input:checked")].map(i => i.value),
           own: document.getElementById("cmp-own").value.split("\n").map(l => l.trim()).filter(Boolean) };
}
async function compareEstimate() {
  compareFrames();
  const p = comparePrompts(), prompts = (p.screen ? 1 : 0) + p.tests.length + p.own.length, what = compareWhat();
  const seeds = Number(document.getElementById("cmp-seeds").value), el = document.getElementById("cmp-estimate"), go = document.getElementById("cmp-go");
  const nck = compareTicked("checkpoints").length, nte = compareTicked("encoders").length;
  const enc = what === "both" ? nck * nte : what === "encoders" ? nte : nck;
  const thing = what === "encoders" ? "encoders" : what === "checkpoints" ? "checkpoints" : "pairs";
  const n = enc * prompts * seeds;
  el.style.color = ""; go.dataset.tooMany = "";
  const stop = t => { el.style.color = "var(--warn)"; go.dataset.tooMany = "1"; go.disabled = true; el.textContent = t; };
  if (what === "both" && (nck > 4 || nte > 4)) return stop(nck + " checkpoints and " + nte + " text encoders ticked; crossed takes at most 4 of each.");
  if (what === "both" && (nck < 2 || nte < 2) && (nck || nte)) { el.textContent = "Tick at least 2 checkpoints and 2 text encoders."; return; }
  const most = what === "encoders" ? 6 : 12;
  if (what !== "both" && enc > most) return stop(enc + " ticked; one comparison takes at most " + most + ".");
  if (prompts > 6 || n > 64)
    return stop(prompts > 6 ? prompts + " prompts; one comparison takes at most 6." : enc + " " + thing + " \u00d7 " + prompts + " prompt(s) \u00d7 " +
      seeds + " seed(s) = " + n + " images; one comparison makes at most 64. Choose fewer seeds, prompts or " +
      (what === "encoders" ? "encoders." : what === "checkpoints" ? "checkpoints." : "checkpoints or encoders."));
  if (!n) { el.textContent = enc && !prompts ? "Choose at least one prompt." : ""; return; }
  let r = {};
  try { r = await act("gen-compare-estimate"); } catch (e) {}
  let t = enc + " × " + prompts + " × " + seeds + " = " + n + " image" + (n === 1 ? "" : "s");
  if (r.seconds) {
    const sec = n * r.seconds;
    t += ", about " + (sec < 90 ? Math.round(sec) + " s" : Math.round(sec / 60) + " min") +
         (r.price ? " and about $" + (sec / 3600 * r.price).toFixed(2) : "") + " (a guess from your last image, " + r.seconds +
         " s" + (r.price ? ", at $" + r.price + "/h" : "") + "; loading each " + (what === "encoders" ? "encoder" : "checkpoint") + " once comes on top).";
  } else t += ". Time and cost: a guess is possible after one image.";
  el.textContent = t;
}
async function compareStart() {
  const what = compareWhat(), crossed = { checkpoints: compareTicked("checkpoints"), encoders: compareTicked("encoders") };
  const tab = window.open("/compare", "smacle-compare");     // opened now, while the click still counts as yours
  try {
    await act("gen-compare", Object.assign({ settings: settings(), what, checkpoints: what === "encoders" ? [] : crossed.checkpoints,
                              encoders: what === "checkpoints" ? [] : crossed.encoders, seeds: Number(document.getElementById("cmp-seeds").value),
                              blind: document.getElementById("cmp-blind").checked,
                              own_frame: document.getElementById("cmp-own-frame").checked, base: cmpBase() }, comparePrompts()));
  } catch (e) { if (tab) tab.close(); return; }
  document.getElementById("go").disabled = true; document.getElementById("stop").disabled = false;
  document.getElementById("status").textContent = "Sent to ComfyUI…";
  poll();
}
function renderCompare(st) {
  document.getElementById("cmp-go").disabled = st.running || !st.tunnel_ready || !!document.getElementById("cmp-go").dataset.tooMany;
  const c = st.compare, el = document.getElementById("cmp-status");
  if (!c) { el.innerHTML = ""; return; }
  const n = st.results.filter(r => r.cmp && r.cmp.run === c.run).length;
  el.innerHTML = (n >= c.total ? "All " + c.total + " done &#10003;" : c.waiting ? n + " of " + c.total + " done" : "Stopped at " + n +
    " of " + c.total) + " &middot; " + '<a href="/compare" target="smacle-compare">Open the comparison</a>';
}
document.addEventListener("DOMContentLoaded", () => { const p = document.getElementById("previewmode"); if (p) p.value = previewMode; });
function show(r) {
  selected = r;
  document.getElementById("stage").innerHTML = '<img src="/api/gen/image?path=' + encodeURIComponent(r.path) +
    '" title="Click to see it full size">';
  document.getElementById("info").textContent = r.path + (r.seed !== null && r.seed !== undefined ? "  ·  seed " + r.seed : "");
  document.getElementById("reuse").disabled = r.seed === null || r.seed === undefined;
  document.querySelectorAll("#thumbs img").forEach(i => i.classList.toggle("sel", i.dataset.path === r.path));
}
function reuseSeed() { if (selected && selected.seed !== null) document.getElementById("seed").value = selected.seed; }
async function poll() {
  clearTimeout(pollTimer);
  let st;
  try { st = await get("/api/gen/status"); } catch (e) { pollTimer = setTimeout(poll, 2000); return; }
  (st.notices_seen || []).forEach(n => { if (noticesSeen.indexOf(n) < 0) noticesSeen.push(n); });
  noticesKnown = true;
  if (st.running && previewMode === "off" && !document.getElementById("nopreview")) {
    document.getElementById("stage").innerHTML = '<span class="muted" id="nopreview">Making your image… ' +
      "(the live preview is off; you can switch it on under the image)</span>";
  } else if (st.preview_seq !== shownSeq && st.running && previewMode !== "off"
             && (previewMode === "fast" || Date.now() - lastPreviewAt >= PREVIEW_CALM_MS)) {
    shownSeq = st.preview_seq;
    lastPreviewAt = Date.now();
    showPreview("/api/gen/preview?seq=" + shownSeq);
  }
  const wo = document.getElementById("working-on"), label = st.instance ? String(st.instance) : "";
  if (wo.dataset.inst !== label) {
    wo.dataset.inst = label;
    wo.innerHTML = label ? '&middot; working on instance <b>' + esc(label) + '</b> <a href="https://cloud.vast.ai/instances/" ' +
      'target="_blank" rel="noopener" title="Your instances on the Vast.ai website">Vast.ai &#8599;</a>' : "";
    document.title = label ? "SMACLE Generate · " + label : "SMACLE Generate";
  }
  // 0.82.1: redrawn when the number of images in all changes; the last 60 stay 60 from the 61st image on
  const resultCount = st.result_count === undefined ? st.results.length : st.result_count;
  if (resultCount !== seenResults) {
    const t = document.getElementById("thumbs");
    t.innerHTML = st.results.slice().reverse().map(r => '<img loading="lazy" data-path="' + esc(r.path) +
      '" src="/api/gen/image?path=' + encodeURIComponent(r.path) + '">').join("");
    t.querySelectorAll("img").forEach((img, i) => img.onclick = () => show(st.results[st.results.length - 1 - i]));
    if (resultCount > seenResults) show(st.results[st.results.length - 1]);
    if (st.results.length) document.getElementById("unwanted-link").style.display = "block";
    if (st.results.length && noticesSeen.indexOf("unwanted") < 0) showUnwanted();
    seenResults = resultCount;
  }
  renderCompare(st);
  const pct = st.max ? Math.round(100 * st.value / st.max) : 0;
  document.getElementById("bar").style.width = (st.running ? pct : 0) + "%";
  document.getElementById("status").innerHTML = st.error ? '<span class="bad">' + esc(st.error) + "</span>"
    : st.running ? "Generating" + (st.max ? ": step " + st.value + " of " + st.max : "…") + (st.jobs > 1 ? " · " + st.jobs + " runs to go" : "")
    : (st.tunnel_ready ? "Ready. Images go " + (settings().ws_save ? "straight to this PC (nothing is saved on the instance)."
                                                 : "via the instance to this PC (copied here, then removed there).")
                       : "The tunnel is closed; open it on the main SMACLE screen.");
  document.getElementById("go").disabled = st.running || !st.tunnel_ready;
  document.getElementById("stop").disabled = !st.running;
  lastStatus = st; drawTicker(st);
  pollTimer = setTimeout(poll, st.running ? 400 : 2500);
}
// ---- Get models from Civitai (mini browser) ----
let gm = { mode: "favorites", next: null, items: [], hasKey: false, wasBusy: false, timer: null };
function gmSize(b) { return b ? (b >= 1073741824 ? (b / 1073741824).toFixed(1) + " GB" : b >= 1048576 ? Math.round(b / 1048576) + " MB" : Math.max(1, Math.round(b / 1024)) + " KB") : ""; }
async function gmState() {
  let s; try { s = await get("/api/models"); } catch (e) { return; }
  gm.hasKey = s.tokens.civitai;
  document.getElementById("gm-key").style.display = gm.hasKey ? "none" : "block";
  const active = s.models.filter(m => m.status === "downloading" || m.status === "queued" || (m.status === "failed" && m.error));
  document.getElementById("gm-dl").innerHTML = active.map(m =>
    '<div class="muted" style="margin:4px 0">' + (m.status === "failed" ? '<span class="bad">' + esc(m.filename) + ": " + esc(m.error) + "</span>"
      : esc(m.filename) + ": " + (m.status === "queued" ? (m.starting != null && m.retry_in == null ? "starting… " + m.starting + " s" : "waiting") : (m.size ? Math.round(100 * m.done / m.size) + "%" : gmSize(m.done)) +
        (m.speed ? " · " + (m.speed / 1048576).toFixed(1) + " MB/s" : "")) + (m.note ? " · " + esc(m.note) : "")) + "</div>").join("");
  if (gm.wasBusy && !s.busy) reloadLists(true);
  gm.wasBusy = s.busy;
  clearTimeout(gm.timer);
  gm.timer = setTimeout(gmState, s.busy ? 3000 : 20000);
}
function gmMode(mode) {
  gm.mode = mode;
  document.getElementById("gm-search").style.display = mode === "search" ? "flex" : "none";
  document.getElementById("gm-tab-fav").className = mode === "favorites" ? "primary" : "";
  document.getElementById("gm-tab-search").className = mode === "search" ? "primary" : "";
  document.getElementById("gm-tab-fav").style.padding = document.getElementById("gm-tab-search").style.padding = "5px 12px";
  gmLoad();
}
async function gmLoad(more) {
  const list = document.getElementById("gm-list");
  if (gm.mode === "favorites" && !gm.hasKey) { list.textContent = "Save your API key above to see your favourites."; return; }
  if (!more) { gm.items = []; gm.next = null; list.textContent = "Loading…"; }
  let r;
  try {
    const body = { mode: gm.mode, query: document.getElementById("gm-q").value, types: document.getElementById("gm-type").value,
                   base: document.getElementById("gm-base").value };
    if (more) body.cursor = gm.next;
    const resp = await fetch("/api/civitai-browse", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body) });
    const j = await resp.json(); if (!j.ok) throw new Error(j.error); r = j.result;
  } catch (e) { list.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; return; }
  gm.items = gm.items.concat(r.items); gm.next = r.next;
  document.getElementById("gm-more").style.display = r.next ? "inline-block" : "none";
  if (!gm.items.length) { list.textContent = gm.mode === "favorites" ? "No favourites yet: bookmark models on Civitai." : "Nothing found."; return; }
  list.className = "";
  list.innerHTML = gm.items.map((it, i) =>
    '<div style="display:flex; gap:8px; align-items:center; padding:6px 0; border-top:1px solid var(--line)">' +
      (it.thumb ? '<img src="' + esc(it.thumb) + '" style="width:44px; height:56px; object-fit:cover; border-radius:5px;' +
        (it.nsfw ? ' filter:blur(8px); cursor:pointer" title="Click to show" onclick="this.style.filter=\'none\'"' : '"') + ">"
        : '<div style="width:44px; height:56px; border-radius:5px; background:var(--line)"></div>') +
      '<div style="flex:1; min-width:0"><div style="font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap" title="' +
        esc(it.name) + '"><a href="' + esc(it.page) + '" target="_blank">' + esc(it.name) + '</a></div><div class="muted">' + esc([it.type, it.base, gmSize(it.size)].filter(Boolean).join(" · ")) + "</div></div>" +
      (it.gettable ? '<button onclick="gmGet(' + i + ', this)">Get</button>'
                     : '<span class="muted" title="Not a model (for example a workflow); open its page instead" style="font-size:11px">not a model</span>') + "</div>").join("");
}
async function gmGet(i, btn) {
  const it = gm.items[i];
  if (!confirm("Download " + it.name + " (" + (gmSize(it.size) || "size unknown") + ") to your instance?\n\n" +
               "It takes up paid storage for as long as the instance exists.")) return;
  btn.disabled = true;
  try { await act("models-get", { version: it.version }); btn.textContent = "✓"; } catch (e) { btn.disabled = false; }
  gmState();
}
async function gmSaveKey() {
  const box = document.getElementById("gm-key-in");
  try { await act("save-token", { kind: "civitai", value: box.value }); box.value = ""; } catch (e) { return; }
  await gmState(); gmMode("favorites");
}
async function gmSaveSite() {
  try { await act("civitai-site", { site: document.getElementById("gm-site").value }); } catch (e) { return; }
  await gmBases(); gmLoad();
}
function gmSaveBase() { try { localStorage.setItem("smacle-base", document.getElementById("gm-base").value); } catch (e) {} }
async function gmBases() {
  let b; try { b = await act("civitai-bases"); } catch (e) { return; }
  const el = document.getElementById("gm-base");
  const opt = n => '<option value="' + esc(n) + '">' + esc(n) + "</option>";
  el.innerHTML = '<option value="">All base models</option>' +
    (b.popular.length ? '<optgroup label="Popular">' + b.popular.map(opt).join("") + "</optgroup>" : "") +
    (b.other.length ? '<optgroup label="All others">' + b.other.map(opt).join("") + "</optgroup>" : "");
  if (b.types && b.types.length) {
    const t = document.getElementById("gm-type"), cur = t.value;
    t.innerHTML = '<option value="">All</option>' + b.types.map(x => '<option value="' + esc(x[0]) + '">' + esc(x[1]) + "</option>").join("");
    t.value = cur;
  }
  if (b.site) document.getElementById("gm-site").value = b.site;
  let saved = ""; try { saved = localStorage.getItem("smacle-base") || ""; } catch (e) {}
  if (saved && [...el.options].some(o => o.value === saved)) el.value = saved;
}
gmState().then(gmBases).then(() => gmMode(gm.hasKey ? "favorites" : "search"));
// Compact status, the essentials of the main screen.
let stripState = {}, stripCosts = null;
async function strip() {
  try {
    const [st, rows] = await Promise.all([get("/api/state"), get("/api/instances")]);
    stripState = { st, rows };
  } catch (e) { return; }
  drawStrip();
}
async function stripCost() {
  try { stripCosts = await get("/api/costs"); drawStrip(); balanceCheck(stripCosts, stripState.st && stripState.st.balance_alert); } catch (e) {}
}
async function saveBalanceAlert() {
  try { await act("balance-alert", { enabled: document.getElementById("ba-on").checked, hours: document.getElementById("ba-h").value }); } catch (e) {}
  strip().then(stripCost);
}
// Balance pop-up: once when the balance would last less than the chosen hours (again after it recovered).
function balanceCheck(c, ba) {
  if (!c || !ba || !ba.enabled || c.hours_left === null || c.hours_left === undefined) return;
  let shown = false;
  try { shown = sessionStorage.getItem("smacle-balance-alert") === "1"; } catch (e) {}
  if (c.hours_left >= ba.hours) { try { sessionStorage.removeItem("smacle-balance-alert"); } catch (e) {} return; }
  if (shown || document.getElementById("balance-pop")) return;
  try { sessionStorage.setItem("smacle-balance-alert", "1"); } catch (e) {}
  const d = document.createElement("div");
  d.id = "balance-pop";
  d.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.55); z-index:20; display:flex; align-items:center; justify-content:center";
  d.innerHTML = '<div style="background:var(--card); color:var(--ink); border:2px solid var(--bad); border-radius:12px; padding:20px 24px; max-width:460px">' +
    '<h2 style="margin:0 0 8px; color:var(--bad)">Your balance is running low</h2>' +
    "<p>At the current rate ($" + c.rate.toFixed(3) + "/hour) your balance of <b>$" + c.balance.toFixed(2) + "</b> lasts about <b>" + c.hours_left + " hours</b>.</p>" +
    (c.auto_topup ? "<p>Auto top-up is on, so Vast.ai will charge your card.</p>"
                  : "<p><b>Auto top-up is OFF.</b> When the balance reaches zero, Vast.ai stops your instances, also in the middle of a generation.</p>") +
    '<p class="muted">Top up on the Vast.ai website (Billing). You can change or switch off this warning at the bottom of SMACLE Generate.</p>' +
    '<div style="text-align:right"><button class="primary" onclick="document.getElementById(\'balance-pop\').remove()">OK</button></div></div>';
  document.body.appendChild(d);
}

function drawStrip() {
  const { st, rows } = stripState; if (!st) return;
  const on = document.getElementById("ba-on"), hrs = document.getElementById("ba-h");
  if (st.balance_alert && document.activeElement !== on && document.activeElement !== hrs) {
    on.checked = st.balance_alert.enabled; hrs.value = st.balance_alert.hours;
  }
  const parts = [];
  const t = st.tunnel;
  const inst = rows.find(r => r.id === t.instance) || rows.find(r => r.running);
  if (inst) parts.push("<span><b>" + esc(inst.gpu) + "</b> &middot; " + esc(inst.id) + " &middot; " + esc(inst.status) +
                       " &middot; " + esc(inst.price) + "</span>");
  else parts.push('<span class="bad">No running instance</span>');
  parts.push("<span>Tunnel: <b>" + (t.open ? (t.ready ? "open" : "starting") : "closed") + "</b></span>");
  const c = stripCosts;
  if (c) {
    parts.push("<span>Session: <b>$" + c.spent.toFixed(3) + "</b> &middot; balance <b>$" + c.balance.toFixed(2) + "</b>" +
               (c.hours_left !== null ? " (about " + c.hours_left + " h)" : "") + "</span>");
    parts.push(c.auto_topup ? "<span>Auto top-up: <b>on</b></span>"
                            : '<span class="bad">Auto top-up: <b>OFF</b></span>');
  }
  const a = st.auto_stop;
  if (!a.enabled) parts.push("<span>Auto-stop: <b>off</b></span>");
  else {
    const e = inst && a.instances[inst.id];
    parts.push("<span>Auto-stop: <b>" + (e ? "idle " + e.idle_min + " of " + a.minutes + " min" : "on, " + a.minutes + " min") + "</b></span>");
  }
  if (st.fetch && st.fetch.last) parts.push("<span>Images: " + esc(st.fetch.last) + "</span>");
  document.getElementById("strip").innerHTML = parts.join("");
  document.getElementById("stripcard").style.display = "block";
}
load();
strip().then(stripCost);
setInterval(strip, 15000);
setInterval(stripCost, 60000);
</script>
</body>
</html>
"""


UI_PAGE = r"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
         font:15px/1.5 system-ui, "Segoe UI", sans-serif; }
  main { max-width:860px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:22px; margin:4px 0 2px; } h2 { font-size:16px; margin:0 0 10px; }
  .sub { color:var(--muted); margin:0 0 18px; font-size:13px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px;
          padding:16px; margin-bottom:14px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .grow { flex:1 1 220px; }
  button { font:inherit; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:6px 12px; cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  button.danger { color:var(--bad); }
  button:disabled { opacity:.5; cursor:default; }
  input[type=password], input[type=text], input[type=search] { font:inherit; padding:6px 10px; border-radius:7px;
           border:1px solid var(--line); background:var(--bg); color:var(--ink); width:100%; }
  .ok { color:var(--ok); } .warn { color:var(--warn); } .bad { color:var(--bad); }
  .muted { color:var(--muted); font-size:13px; }
  .inst { border-top:1px solid var(--line); padding:12px 0; }
  .inst:first-of-type { border-top:none; padding-top:0; }
  .pill { font-size:12px; padding:1px 8px; border-radius:99px; border:1px solid var(--line); }
  .notice { border-color:var(--warn); }
  footer { color:var(--muted); font-size:12px; margin-top:24px; border-top:1px solid var(--line); padding-top:12px; }
  #msg { position:sticky; top:0; z-index:2; display:none; }
  /* Fold-out sections look and behave like buttons (the little arrows were not seen as clickable). */
  details > summary { cursor:pointer; list-style:none; display:inline-flex; align-items:center; gap:8px;
                      padding:6px 12px; border:1px solid var(--line); border-radius:7px; background:var(--card);
                      color:var(--ink); font-size:14px; user-select:none; }
  details > summary::-webkit-details-marker { display:none; }
  details > summary::before { content:"\25B8"; color:var(--accent); font-size:15px; }
  details[open] > summary::before { content:"\25BE"; }
  details > summary:hover { border-color:var(--accent); }
  details > summary .hint { color:var(--muted); font-size:12px; }
  details[open] > summary .hint { display:none; }
  textarea { background:var(--bg); color:var(--ink); border:1px solid var(--line); border-radius:7px; padding:6px 8px; }
  a { color:var(--accent); }
  /* the model section's tick boxes half as large again (the author, 28 November 2026: clearer) */
  #models input[type=checkbox] { width:20px; height:20px; margin:2px 4px 0 0; flex:0 0 auto; vertical-align:middle; }
  #models .m-name { display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; overflow-wrap:anywhere; font-size:14px; }
  #models .m-file { display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:13px; }
  #models .m-src { display:inline-block; margin-top:3px; font-size:11px; padding:0 5px; border:1px solid var(--line); border-radius:99px; color:var(--muted); }
</style>
</head>
<body>
<main>
  <h1>SMACLE</h1>
  <p class="sub">Surely Making Artificially Created Legends Exciting &middot; version __VERSION__ &middot; renting is done on the Vast.ai website</p>
  <div id="msg" class="card"></div>

  <section class="card" id="costs" style="display:none">
    <div class="row"><h2 class="grow" style="margin:0">Costs</h2>
      <span id="cost-text" class="muted"></span></div>
    <div id="topup" style="margin-top:10px"></div>
  </section>

  <section class="card" id="setup">
    <h2>Set-up</h2>
    <div id="setup-body" class="muted">Checking…</div>
  </section>

  <section class="card" id="autostop">
    <h2>Automatic stop</h2>
    <div class="row">
      <label class="row" style="gap:6px"><input type="checkbox" id="as-on" onchange="autoStopWarning()"> Stop instances after</label>
      <input id="as-min" type="text" inputmode="numeric" style="width:70px">
      <span>minutes without activity</span>
      <span class="grow"></span>
      <button onclick="saveAutoStop()">Save</button>
    </div>
    <p class="muted" style="margin:8px 0 0">Activity = a generation running or waiting in ComfyUI's queue, or a model
      download. Checked every minute, only while this SMACLE window is open. Stopping ends GPU costs; storage keeps
      costing until the instance is deleted. Anything else you do on the instance counts as idle.
      <b>Note:</b> while an instance is stopped, someone else may rent its GPU. Starting it again
      then has to wait until that GPU is free (Vast.ai queues the start).</p>
    <div id="as-warn" class="bad" style="display:none; margin-top:10px; padding:10px 12px;
         border:2px solid var(--bad); border-radius:8px; font-size:16px">
      <b>CAREFUL: you can lose your instance for the time being!</b><br>
      Once it is stopped, anyone can rent its GPU. You then cannot start it again until that GPU is
      free, which can take hours. Your files stay on its disk, but you cannot use the instance meanwhile.
      <div class="muted" style="font-size:13px; margin-top:6px">Not gone for good while your balance lasts: Vast.ai
        starts it again by itself once the GPU is free, and nothing on it is lost. A stopped instance still costs
        storage. If your balance runs out, Vast.ai stops your instances, and after a short grace period it deletes
        them with everything on them, unless Vast.ai can charge a payment card saved on your account for the shortfall.</div>
    </div>
  </section>

  <section class="card" id="extras">
    <h2>ComfyUI extras</h2>
    <label style="display:flex; gap:8px; align-items:flex-start"><input type="checkbox" id="r4l-on" style="margin-top:3px"
      onchange="act('res4lyf',{enabled:this.checked})"><span>Install <b>RES4LYF</b> on the instance when it is missing
      (extra samplers and schedulers such as res_multistep and beta57)</span></label>
    <p class="muted" style="margin:6px 0 0">Off unless you switch it on. RES4LYF is code by other people (not part of SMACLE or
      ComfyUI) that then runs on your instance. SMACLE always installs the same checked version (1.2.2), never a newer one
      by itself. The first time adds a minute or so; on a ComfyUI that is already running, use "Restart ComfyUI".
      Switching it off does not remove it from an instance.</p>
    <div class="row" style="margin:8px 0 0"><button onclick="r4lLatest()">Look for a newer RES4LYF</button>
      <span id="r4l-latest" class="muted" style="flex:1 1 300px"></span></div>
    <label style="display:flex; gap:8px; align-items:flex-start; margin-top:12px"><input type="checkbox" id="gguf-on"
      style="margin-top:3px" onchange="act('gguf',{enabled:this.checked})"><span>Install <b>ComfyUI-GGUF</b> on the instance
      when it is missing (to use text encoders in the <b>.gguf</b> format in SMACLE Generate)</span></label>
    <p class="muted" style="margin:6px 0 0">Off unless you switch it on. ComfyUI itself cannot read .gguf files. ComfyUI-GGUF
      (by city96) is code by other people that then runs on your instance; SMACLE always installs the same version (of
      12 January 2026), never a newer one by itself. With it, SMACLE Generate lists .gguf text encoders too and loads
      them with its "CLIPLoader (GGUF)". Stability Matrix's Inference does not use it. Switching it off does not remove
      it from an instance.</p>
    <div class="row" style="margin:8px 0 0"><button onclick="ggufLatest()">Look for a newer ComfyUI-GGUF</button>
      <span id="gguf-latest" class="muted" style="flex:1 1 300px"></span></div>
    <label style="display:flex; gap:8px; align-items:flex-start; margin-top:12px"><input type="checkbox" id="samples-off"
      style="margin-top:3px" onchange="act('remove-samples',{enabled:this.checked})"><span>Remove the template's sample
      models (<b>SDXL Turbo</b> and <b>SD 1.5</b>) from an instance when SMACLE starts ComfyUI there</span></label>
    <p class="muted" style="margin:6px 0 0">Off unless you switch it on. Vast.ai's ComfyUI template puts these two on every
      new instance. Removing SDXL Turbo frees about 7 GB there; SD 1.5 is only a link into Vast.ai's image, so removing it
      just tidies the model list. A model with the same name in your own list is never removed.</p>
    <div class="row" style="margin-top:12px">
      <span style="width:90px"><b>Attention</b></span>
      <select id="attn" class="grow" onchange="saveAttention()"></select>
      <button onclick="checkAttention()">Check instance</button>
    </div>
    <div class="muted" id="attn-info" style="margin-top:4px"></div>
    <p class="muted" style="margin:4px 0 0">Applies when SMACLE starts ComfyUI; press <b>Restart ComfyUI</b> after changing it.
      The ticker under the preview in SMACLE Generate shows which one is really in use.</p>
  </section>


  <section class="card">
    <div class="row"><h2 class="grow">Your instances</h2>
      <button onclick="refresh()">Refresh</button></div>
    <div id="instances" class="muted">Loading…</div>
    <pre id="comfylog" style="display:none; max-height:260px; overflow:auto; font-size:12px; white-space:pre-wrap"></pre>
    <details id="keybox" style="margin-top:10px">
      <summary>Using SMACLE on another PC, or after reinstalling? <span class="hint">(click to open)</span></summary>
      <p class="muted" style="margin:8px 0">Each SMACLE installation has its own key. An instance only lets in the keys it
        knew when it was made. If you rented the instance from another PC, or before you (re)installed SMACLE, it will
        refuse this one ("Permission denied").</p>
      <p class="muted" style="margin:0 0 8px">Pick the instance and press "Attach SMACLE's key". Wait about half a minute,
        then open the tunnel. You only need to do this once for each new instance that refuses.</p>
      <div class="row"><select id="keyinst"></select>
        <button onclick="attachKey(document.getElementById('keyinst').value)">Attach SMACLE's key</button></div>
      <div id="key-wait" class="muted" style="display:none; margin-top:6px; font-size:14px"></div>
    </details>
  </section>

  <section class="card" id="models">
    <h2>Models</h2>
    <div id="id-notice" class="warnbox" style="display:none; border:1px solid var(--warn); border-radius:8px; padding:8px 10px; margin:0 0 10px">
      <b>New:</b> after the tunnel opens, SMACLE looks up checkpoints it does not know at Civitai, by a fingerprint of the
      file (not the file itself), so Stability Matrix and SMACLE Generate know what they are. Your Civitai token is not
      sent with it, unless Civitai does not know a file without it. You can switch it off just below.
      <button onclick="act('notice-seen',{name:'identify'}).then(refresh)">Got it</button></div>
    <label style="display:flex; gap:8px; align-items:flex-start; margin:0 0 8px"><input type="checkbox" id="aid-on"
      style="margin-top:3px" onchange="act('auto-identify',{enabled:this.checked})"><span>Look up checkpoints SMACLE does
      not know at Civitai by themselves (by their fingerprint, once per file)</span></label>
    <label style="display:flex; gap:8px; align-items:flex-start; margin:0 0 8px"><input type="checkbox" id="chk-dl"
      style="margin-top:3px" onchange="act('check-downloads',{enabled:this.checked})"><span>After a download from Civitai,
      check the file against Civitai's fingerprint. The instance reads the whole file once more, so it takes a little
      longer; a damaged file is removed and you are told. Off by default.</span></label>
    <p class="muted" style="margin:0 0 8px">Paste the link of a model on Civitai or Hugging Face. SMACLE looks up its size first;
      you choose what goes to the instance. Your list stays on this PC, so a new instance gets your set back in one go.</p>
    <div class="row">
      <input class="grow" id="m-link" type="text" placeholder="https://civitai.com/models/… or https://huggingface.co/…/blob/…">
      <button class="primary" onclick="addModel()">Look up and add</button>
    </div>
    <details id="m-details" style="margin-top:10px">
      <summary id="m-summary">Your model list <span class="hint">(click to open)</span></summary>
      <div class="row" style="margin:8px 0 0">
        <input id="m-search" class="grow" type="search" placeholder="Find in your list: name, file name, base model, type or site"
          title="Shows only the models that contain all these words; Select all and Deselect all then work on those" oninput="mSearchSet(this.value)"></div>
      <div class="row" style="margin:8px 0 0">
        <button title="Ticks every model that is not on the instance yet (with Show: all, also the ones that are; nothing is downloaded twice)" onclick="mSelectAll(true)">Select all</button>
        <button onclick="mSelectAll(false)">Deselect all</button>
        <span class="grow" style="flex-basis:0"></span><label class="muted">Show
          <select id="m-filter" style="width:auto" onchange="mFilterSet(this.value)">
            <option value="all">all</option>
            <option value="on">on the instance</option>
            <option value="off">not on the instance</option>
          </select></label>
        <label class="muted">From
          <select id="m-from" style="width:auto" onchange="mFromSet(this.value)">
            <option value="all">all sites</option>
            <option value="civitai">Civitai</option>
            <option value="hf">Hugging Face</option>
            <option value="web">other links</option>
          </select></label>
        <label class="muted">Sort
          <select id="m-sort" style="width:auto" onchange="mSortSet(this.value)">
            <option value="status">on the instance and ticked first</option>
            <option value="size">size, biggest first</option>
            <option value="type">type</option>
            <option value="typesize">type, then size</option>
          </select></label></div>
      <div style="margin:6px 0 0" id="m-sets-row">
       <div class="row">
        <label class="muted">Sets <select id="m-set" style="width:auto" onchange="mSetChosen=this.value; renderSets(mState)"></select></label>
        <button id="m-set-tick" title="Ticks exactly the models of this set" onclick="act('models-set-apply',{name:mSetChosen}).then(loadModels)">Tick this set</button>
        <button id="m-set-change" title="Choose the models of this set yourself, also the ones on the instance" onclick="mEditStart()">Change this set</button>
        <button id="m-set-del" onclick="if(confirm('Delete the set &quot;' + mSetChosen + '&quot;? Your models and ticks stay as they are.')) act('models-set-delete',{name:mSetChosen}).then(loadModels)">Delete set</button></div>
       <div class="row" style="margin:6px 0 0">
        <label class="muted" title="On a new instance the models of this set are ticked by themselves; downloading stays your own click. Only one set can be the default: choosing it here takes it away from the other set.">
          <input type="checkbox" id="m-set-std" onchange="act('models-set-standard',{name:mSetChosen,on:this.checked}).then(loadModels,loadModels)"> Default set for new instances<span id="m-set-std-now"></span></label>
        <span class="grow" style="flex-basis:0"></span>
        <input id="m-set-name" maxlength="40" placeholder="Name for a new set" style="width:180px">
        <button onclick="mSetSave()" title="Saves the ticked models and the ones already on this instance under this name">Save as set</button></div></div>
      <div class="row" id="m-set-edit" style="display:none; margin:6px 0 0; padding:6px 10px; border:1px solid var(--line); border-radius:6px">
        <span class="grow" id="m-set-edit-text" style="flex-basis:100%"></span>
        <button class="primary" onclick="mEditSave(false)">Save</button>
        <input id="m-set-edit-name" maxlength="40" placeholder="or a new name" style="width:160px">
        <button onclick="mEditSave(true)">Save as new set</button>
        <button onclick="mEditStop()">Cancel</button></div>
      <div id="m-undo" style="display:none; margin-top:8px; padding:6px 10px; border:1px solid var(--line); border-radius:6px; font-size:13px"></div>
      <div id="m-list" style="margin-top:8px" class="muted">Loading…</div>
    </details>
    <div class="row" style="margin-top:8px">
      <span class="grow muted" id="m-sum"></span>
      <button onclick="say('Asking Civitai…','ok'); act('models-updates').then(loadModels)">Check for updates</button>
      <button onclick="act('models-check').then(loadModels)">Check instance</button>
      <a href="/api/models/export" download><button>Export list</button></a>
      <button title="Stops every download on the instance, also ones from before a SMACLE restart"
        onclick="if(confirm('Stop all downloads on the instance and remove their partial files?')) act('models-stop-all').then(loadModels)">Stop all downloads</button>
      <button class="primary" id="m-go" onclick="downloadModels()">Download selected to instance</button>
    </div>
    <details style="margin-top:10px">
      <summary>Tokens for Civitai and Hugging Face <span class="hint">(click to open)</span></summary>
      <div class="row" style="margin-top:8px">
        <span style="width:120px">Civitai: <b id="tok-civitai"></b></span>
        <input class="grow" id="tok-civitai-in" type="password" placeholder="Paste your Civitai API key (Civitai: Account settings > API Keys)">
        <button onclick="saveTok('civitai')">Save</button>
      </div>
      <div class="row" style="margin-top:6px">
        <span style="width:120px">Hugging Face: <b id="tok-hf"></b></span>
        <input class="grow" id="tok-hf-in" type="password" placeholder="Paste a Hugging Face read token (Settings > Access Tokens)">
        <button onclick="saveTok('hf')">Save</button>
      </div>
      <div class="row" style="margin-top:6px">
        <span style="width:120px">Civitai site:</span>
        <select id="civ-site" class="grow" onchange="act('civitai-site',{site:this.value})">
          <option value="civitai.com">civitai.com</option><option value="civitai.green">civitai.green</option>
          <option value="civitai.red">civitai.red</option></select>
      </div>
      <p class="muted">Civitai: many models need a key. Hugging Face: only for gated models. Stored only on this PC. For a download SMACLE hands it to the instance over the private SSH connection;
        it never appears in a command or in terminal.txt. Save an empty field to remove a token.</p>
    </details>
    <details style="margin-top:6px">
      <summary>Import models: your exported list, your old download script, or links <span class="hint">(click to open)</span></summary>
      <p class="muted" style="margin:8px 0 6px">Choose the file: a list you exported with <b>Export list</b> (<b>smacle-models.conf</b>), your old <b>download-models.sh</b> or a <b>models.conf</b>,
        or paste text that contains Civitai or Hugging Face links. SMACLE picks out the models and looks each one up.
        Extras such as custom nodes are skipped.</p>
      <div class="row"><input type="file" id="m-file" onchange="readImportFile(this.files[0])"></div>
      <textarea id="m-import" rows="4" style="width:100%; margin-top:8px; font:12px monospace"
        placeholder="…or drag the file onto this box, or paste its text here"
        ondragover="event.preventDefault()" ondrop="event.preventDefault(); readImportFile(event.dataTransfer.files[0])"></textarea>
      <button onclick="importModels()">Import</button>
      <div id="m-import-result" style="margin-top:6px"></div>
    </details>
  </section>

  <section class="card" id="advanced">
    <h2>Advanced</h2>
    <p class="muted" style="margin:0 0 10px">For when you want to see more of what goes on. Nothing here is needed for normal use.</p>
    <div class="row">
      <a href="/logs" target="_blank" rel="noopener"><button>Open the logs</button></a>
      <span class="muted grow">Every log on one page, each in its own box: SMACLE on this PC, and ComfyUI, the services and
        the start of the instance. Opens in a new tab.</span>
    </div>
  </section>

  <footer>__DISCLAIMER__ __KOFI__</footer>
</main>
<script>
const TOKEN = "__TOKEN__";
// A tab left open from an earlier SMACLE start talks to the new SMACLE with an old key, so its
// buttons would fail. As soon as it notices the restart, it reloads itself.
const SESSION = "__SESSION__";
const _fetch = window.fetch.bind(window);
window.fetch = async (...args) => {
  const r = await _fetch(...args);
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  return r;
};
let state = {};

function say(text, kind) {
  const m = document.getElementById("msg");
  m.innerHTML = '<span class="' + (kind || "") + '">' + esc(text) + "</span>";
  m.style.display = "block";
  clearTimeout(say.t); say.t = setTimeout(() => m.style.display = "none", 9000);
  const kb = document.getElementById("keybox");
  if (kb && kind === "bad" && String(text).indexOf("Attach SMACLE's key") >= 0) kb.open = true;
}
function esc(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

async function get(path) {
  const r = await fetch(path); const j = await r.json();
  if (!j.ok) throw new Error(j.error); return j.result;
}
async function act(name, body) {
  const r = await fetch("/api/" + name, { method: "POST",
    headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN },
    body: JSON.stringify(body || {}) });
  const j = await r.json();
  if (!j.ok) { say(j.error, "bad"); throw new Error(j.error); }
  if (typeof j.result === "string") say(j.result, "ok");
  return j.result;
}

const VAST_KEYS_URL = "https://cloud.vast.ai/manage-keys/";   // docs.vast.ai/guides/reference/api-keys
function renderSetup(s) {
  const el = document.getElementById("setup-body");
  let h = "";
  if (s.key_in_project_folder)
    h += '<p class="bad">There is a vast_api_key.txt in the project folder, which may be shared. Move or delete it first.</p>';
  h += '<div class="row" style="margin-bottom:10px"><span class="grow">Vast.ai API key: ' +
       (s.api_key ? '<b class="ok">set</b>' : '<b class="warn">not set yet</b>') + "</span></div>";
  if (!s.api_key) {
    h += '<p class="muted">Create an API key on Vast.ai\'s <a href="' + VAST_KEYS_URL + '" target="_blank" rel="noopener">Keys page &#8599;</a> ' +
         '(sign in, then "API Keys", "+New"), copy it and paste it here. It is stored only on this PC, never in the project folder.</p>' +
         '<div class="row"><input class="grow" id="key" type="password" placeholder="Paste your Vast.ai API key">' +
         '<button class="primary" onclick="saveKey()">Save key</button></div>';
  }
  h += '<div class="row" style="margin-top:10px"><span class="grow">SMACLE\'s SSH key (for the private tunnel): ' +
       (s.ssh_key ? '<b class="ok">ready</b>' : '<b class="warn">not created yet</b>') +
       ' <a href="' + VAST_KEYS_URL + '" target="_blank" rel="noopener" style="font-size:12px" ' +
       'title="Vast.ai\'s Keys page, where SMACLE\'s SSH key appears under SSH Keys">see it on Vast.ai &#8599;</a></span>' +
       (s.api_key ? '<button onclick="act(\'ssh-setup\').then(refresh)">' + (s.ssh_key ? "Check on Vast.ai" : "Create and register") + "</button>" : "") +
       "</div>";
  if (!s.ssh_tools)
    h += '<p class="bad">ssh and ssh-keygen were not found. ' + esc(s.ssh_hint || "") + '</p>';
  el.className = ""; el.innerHTML = h;
}
function renderAutoStop(a) {
  const on = document.getElementById("as-on"), mins = document.getElementById("as-min");
  if (document.activeElement !== mins && document.activeElement !== on) {
    on.checked = a.enabled; mins.value = a.minutes;
    autoStopWarning();
  }
}
function autoStopWarning() {
  document.getElementById("as-warn").style.display =
    document.getElementById("as-on").checked ? "block" : "none";
}
async function saveAutoStop() {
  const on = document.getElementById("as-on").checked;
  if (on && !(state.auto_stop && state.auto_stop.enabled) && !confirm(
      "ARE YOU SURE?\n\n" +
      "Once stopped, anyone can rent its GPU. Starting again then waits until it is free, " +
      "which can take hours. Your files stay safe.\n\n" +
      "Switch automatic stop ON?")) return;
  await act("auto-stop", { enabled: on, minutes: document.getElementById("as-min").value });
  refresh();
}
async function saveKey() {
  const v = document.getElementById("key").value;
  await act("save-key", { key: v }); refresh();
}

async function r4lLatest() {
  const el = document.getElementById("r4l-latest");
  el.textContent = "Asking GitHub…";
  let r;
  try { r = await act("res4lyf-latest"); } catch (e) { el.textContent = ""; return; }
  const short = x => x.slice(0, 7);
  let h = "Newest on GitHub: <b>" + short(r.latest) + "</b>" + (r.date ? " (" + esc(r.date) + ")" : "") +
          (r.message ? ", \u201c" + esc(r.message) + "\u201d" : "") +
          ' <a href="' + esc(r.page) + '" target="_blank" rel="noopener">changes &#8599;</a>. ';
  if (r.using !== r.checked)
    h += "SMACLE uses a newer version you chose (" + short(r.using) + "). " +
         '<button onclick="act(\'res4lyf-use\',{newest:false}).then(r4lLatest)">Back to the checked version (1.2.2)</button>';
  else if (r.latest === r.checked)
    h += "That is the version SMACLE checked (1.2.2): nothing newer.";
  else
    h += "SMACLE uses the checked version (1.2.2, " + short(r.checked) + ") and never updates by itself. " +
         '<button onclick="if(confirm(\'Use RES4LYF\\\'s newest version instead?\\n\\nIt is code by other people that SMACLE has not checked; ' +
         'it may not work with your ComfyUI. You can go back to the checked version here at any time.\')) ' +
         'act(\'res4lyf-use\',{newest:true}).then(r4lLatest)">Use the newest instead</button>';
  el.innerHTML = h;
}
// 0.86.0: the same for ComfyUI-GGUF; its own version is the newest on GitHub when it was chosen (12 January 2026)
async function ggufLatest() {
  const el = document.getElementById("gguf-latest");
  el.textContent = "Asking GitHub…";
  let r;
  try { r = await act("gguf-latest"); } catch (e) { el.textContent = ""; return; }
  const short = x => x.slice(0, 7);
  let h = "Newest on GitHub: <b>" + short(r.latest) + "</b>" + (r.date ? " (" + esc(r.date) + ")" : "") +
          (r.message ? ", \u201c" + esc(r.message) + "\u201d" : "") +
          ' <a href="' + esc(r.page) + '" target="_blank" rel="noopener">changes &#8599;</a>. ';
  if (r.using !== r.pinned)
    h += "SMACLE uses a newer version you chose (" + short(r.using) + "). " +
         '<button onclick="act(\'gguf-use\',{newest:false}).then(ggufLatest)">Back to SMACLE\'s version</button>';
  else if (r.latest === r.pinned)
    h += "That is the version SMACLE installs: nothing newer.";
  else
    h += "SMACLE installs its own version (" + short(r.pinned) + ") and never updates by itself. " +
         '<button onclick="if(confirm(\'Use ComfyUI-GGUF\\\'s newest version instead?\\n\\nIt is code by other people that SMACLE has not tried; ' +
         'it may not work with your ComfyUI. You can go back to SMACLE\\\'s version here at any time.\')) ' +
         'act(\'gguf-use\',{newest:true}).then(ggufLatest)">Use the newest instead</button>';
  el.innerHTML = h;
}
async function attachKey(id) {
  if (!id) { say("There is no running instance to attach the key to.", "bad"); return; }
  try { await act("attach-key", { id: id }); } catch (e) { return; }
  say("SMACLE's key is attached to this instance. Wait about half a minute before opening the tunnel.", "ok");
  // a visible countdown: half a minute feels long without one
  const box = document.getElementById("key-wait");
  clearInterval(attachKey.timer);
  let left = 30;
  const tick = () => {
    box.innerHTML = left > 0
      ? "Vast.ai is putting the key on the instance… <b>" + left + "</b> s"
      : '<span class="ok">Ready: open the tunnel now.</span>';
    left--;
    if (left < -1) clearInterval(attachKey.timer);
  };
  box.style.display = "block"; tick();
  attachKey.timer = setInterval(tick, 1000);
}
async function stopInstance(id) {
  if (!confirm("Stop this instance?\n\n" +
               "- The GPU costs stop. Storage keeps costing until the instance is deleted.\n" +
               "- Everything on it stops, also a generation or download that is still running.\n" +
               "- While it is stopped, someone else may rent its GPU. Starting it again then has to wait until " +
               "that GPU is free (Vast.ai queues the start).")) return;
  try { await act("stop", { id: id }); } catch (e) {}
  refresh();
}
function idleText(id) {
  const a = state.auto_stop, e = a.instances[id];
  if (!e) return "Auto-stop: active (or not checked yet).";
  return "Auto-stop: idle for " + e.idle_min + " min" + (e.comfy ? "" : " (ComfyUI not running)") +
         ", stops at " + a.minutes + " min.";
}
function waitText(t, id) {
  const c = t.comfy;
  if (c === "notemplate")
    return '<span class="bad">This instance does not run Vast.ai\'s ComfyUI template (the template named "ComfyUI", ' +
           'image vastai/comfy). SMACLE works with that template only: rent an instance with it.</span> ';
  if (c === "crashed")
    return '<span class="bad">' + esc(t.problem || "ComfyUI stopped while starting.") + '</span> ';
  if (t.timeout)
    return '<span class="bad">ComfyUI did not answer within 3 minutes.</span> ' +
           '<button onclick="act(\'tunnel-open\',{id:\'' + id + '\'}).then(refresh)">Try again</button> ';
  if (c === "provisioning")
    return '<span class="muted">The instance is still setting itself up (first start: installing and downloading, ' +
           'can take several minutes). ComfyUI starts by itself after that; SMACLE keeps checking.</span> ';
  if (c === "failed")
    return '<span class="bad">Starting ComfyUI failed.</span> ';
  const what = c === "started" ? "ComfyUI is starting on the instance (usually under a minute)…"
             : c === "already" ? "ComfyUI is running; connecting…" : "Checking ComfyUI on the instance…";
  return '<span class="muted">' + what + '</span> ';   // the log button is in the row already
}
async function comfyLog(id) {
  const r = await act("comfy-log", { id });
  const box = document.getElementById("comfylog");
  box.textContent = r.log; box.style.display = "block";
}
function renderInstances(rows, t) {
  const el = document.getElementById("instances");
  const ks = document.getElementById("keyinst");
  if (ks) { const keep = ks.value;
    ks.innerHTML = rows.filter(i => i.running && i.ssh).map(i => '<option value="' + esc(i.id) + '">' + esc(i.gpu) +
      ' &middot; instance ' + esc(i.id) + (i.label ? " &middot; " + esc(i.label) : "") + '</option>').join("");
    if (keep) ks.value = keep; }
  if (!rows.length) { el.className = "muted"; el.textContent = "You have no instances. Rent one on the Vast.ai website, then press Refresh."; return; }
  el.className = "";
  el.innerHTML = rows.map(i => {
    const tunnelHere = t.open && t.instance === i.id;
    let tunnel = "";
    if (i.running && i.ssh) {
      tunnel = tunnelHere
        ? (t.ready ? '<a href="/generate" target="_blank"><button class="primary">Open SMACLE Generate</button></a> ' +
                    '<span class="muted">or ComfyUI itself:</span> <a href="' + t.url + '" target="_blank">' + t.url + '</a> ' : waitText(t, i.id)) +
          '<button onclick="act(\'tunnel-close\').then(refresh)">Close tunnel</button>' +
          '<button onclick="comfyLog(\'' + i.id + '\')">Show ComfyUI log</button>' +
          '<button title="Stop and start ComfyUI on the instance, e.g. after installing a Python package" onclick="act(\'comfy-restart\',{id:\'' + i.id + '\'}).then(refresh)">Restart ComfyUI</button>' +
          (state.attention_used ? ' <span class="muted" title="What ComfyUI itself says in its log on the instance">Attention in use: <b>' +
                                  esc(state.attention_used) + '</b></span>' : '')
        : '<button class="primary" onclick="openTunnel(\'' + i.id + '\', this)">Open tunnel to ComfyUI</button>';
    } else if (i.running) {
      tunnel = '<span class="muted">No SSH on this instance yet (still starting, or the template lacks SMACLE\'s SSH set-up).</span>';
    }
    return '<div class="inst">' +
      '<div class="row"><b class="grow">' + esc(i.gpu) + ' &middot; instance ' + esc(i.id) + (i.label ? " &middot; " + esc(i.label) : "") + '</b>' +
      '<span class="pill ' + (i.running ? "ok" : "muted") + '">' + esc(i.status) + '</span><span class="muted">' + esc(i.price) + '</span></div>' +
      '<div class="row" style="margin-top:8px">' + tunnel + '</div>' +
      ('<label class="muted" style="display:flex; gap:6px; align-items:center; margin-top:8px" title="Opt-in. ' +
        'When SMACLE starts and this instance is running, SMACLE opens the tunnel and shows SMACLE Generate. A stopped ' +
        'instance is never started by itself.">' +
        '<input type="checkbox" ' + (state.autostart === i.id ? "checked" : "") + ' onchange="act(\'autostart\',{id:this.checked?\'' +
        i.id + '\':null}).then(refresh)"> When SMACLE starts, go straight to SMACLE Generate with this instance</label>') +
      (i.running && state.auto_stop && state.auto_stop.enabled
        ? '<div class="muted" style="margin-top:6px">' + idleText(i.id) + '</div>' : "") +
      '<div class="row" style="margin-top:8px">' +
        (i.on_way ? '<span class="muted">Vast.ai is ' + esc(i.on_way) + ' this instance; that can take a few minutes. ' +
                    'This list refreshes by itself.</span>'
         : i.running ? '<button onclick="stopInstance(\'' + i.id + '\')">Stop instance</button>'
                   : '<button onclick="act(\'start\',{id:\'' + i.id + '\'}).then(refresh)">Start instance</button>') +
        (i.running && i.ssh ? '<button onclick="fetchHome(\'' + i.id + '\')">Bring images home</button>' +
                              '<button onclick="outputs(\'' + i.id + '\')">Delete images on instance</button>' : "") +
        '<div style="flex-basis:100%; display:flex; justify-content:flex-end">' +    // always its own line: same place for every kind
          '<button class="danger" onclick="destroy(\'' + i.id + '\')">Delete instance</button></div>' +
      '</div></div>';
  }).join("");
}

async function openTunnel(id, btn) {
  // The first time per instance SMACLE looks at it over SSH before the tunnel opens: say so, it can take a while.
  if (btn) { btn.disabled = true; btn.textContent = "Opening…"; }
  say("Opening the tunnel. SMACLE first checks the instance over SSH; that usually takes a few seconds, " +
      "but can take up to a minute.", "ok");
  try { await act("tunnel-open", { id }); } catch (e) { if (btn) { btn.disabled = false; btn.textContent = "Open tunnel to ComfyUI"; } }
  refresh();
}
async function fetchHome(id) {
  say("Bringing images home…", "ok");
  await act("outputs-fetch", { id }); refresh();
}
async function outputs(id) {
  const info = await act("outputs-info", { id });
  if (!info.files) { say("There are no generated images on this instance.", "ok"); return; }
  if (confirm(info.files + " generated file(s), about " + info.mb + " MB, are on the instance.\n\nDelete them there WITHOUT bringing them home first? Images that are not on this PC yet are lost. Files on this PC are not touched."))
    await act("outputs-delete", { id });
}
async function destroy(id) {
  // First: what is on the instance, and what should a next instance get back?
  const box = document.createElement("div");
  box.id = "destroy-pop";
  box.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.55); z-index:20; display:flex; align-items:center; justify-content:center";
  box.innerHTML = '<div class="card" style="max-width:680px; width:94%; max-height:86vh; overflow:auto; margin:0">' +
    "<h2>Delete instance " + esc(id) + "</h2><p class=\"muted\">Looking at the models on the instance…</p></div>";
  document.body.appendChild(box);
  let inv = { known: [], unknown: [] };
  try { inv = await act("models-inventory", { id }); } catch (e) { /* instance not reachable: still allow deleting */ }
  const row = (f, i, kind, checked) => '<label class="row" style="margin:2px 0; gap:6px"><input type="checkbox" data-kind="' + kind +
    '" data-i="' + i + '"' + (checked ? " checked" : "") + '><span class="grow">' + esc(f.name || f.filename) +
    ' <span class="muted">' + esc(f.category) + " &middot; " + gbs(f.size) + "</span></span></label>";
  box.firstChild.innerHTML = "<h2>Delete instance " + esc(id) + "</h2>" +
    '<p>This permanently deletes the instance and its disk. Before that: choose what a <b>next</b> instance should get back.</p>' +
    (inv.known.length ? "<h2 style=\"margin-top:12px\">In your model list</h2><p class=\"muted\" style=\"margin:0 0 4px\">Ticked = downloaded again with one click on a new instance.</p>" +
      inv.known.map((f, i) => row(f, i, "known", f.selected)).join("") : "") +
    (inv.unknown.length ? "<h2 style=\"margin-top:12px\">Not in your list (downloaded another way)</h2><p class=\"muted\" style=\"margin:0 0 4px\">" +
      "Ticked = SMACLE fingerprints the file and looks it up on Civitai; found ones go into your list. Takes a few seconds per GB.</p>" +
      inv.unknown.map((f, i) => row(f, i, "unknown", false)).join("") : "") +
    (!inv.known.length && !inv.unknown.length ? '<p class="muted">No model files found on the instance (or it could not be reached).</p>' : "") +
    '<p style="margin-top:14px">Type the instance number to confirm:</p><input id="destroy-num" type="text" style="width:160px">' +
    '<div class="row" style="margin-top:12px"><span class="grow muted" id="destroy-msg"></span>' +
    '<button onclick="document.getElementById(\'destroy-pop\').remove()">Cancel</button>' +
    '<button class="danger" id="destroy-go">Save choices and delete instance</button></div>';
  document.getElementById("destroy-go").onclick = async () => {
    const typed = document.getElementById("destroy-num").value, msg = document.getElementById("destroy-msg");
    if (typed.trim() !== String(id)) { msg.innerHTML = '<span class="bad">The number does not match.</span>'; return; }
    const checks = [...box.querySelectorAll("input[type=checkbox]")];
    const keep = checks.filter(c => c.dataset.kind === "known" && c.checked).map(c => inv.known[+c.dataset.i].id);
    const adopt = checks.filter(c => c.dataset.kind === "unknown" && c.checked).map(c => inv.unknown[+c.dataset.i]);
    try {
      if (inv.known.length) await act("models-keep", { ids: inv.known.map(f => f.id), keep });
      if (adopt.length) {
        msg.textContent = "Fingerprinting " + adopt.length + " file(s) and asking Civitai…";
        const r = await act("models-adopt", { id, files: adopt });
        if (r.unknown.length && !confirm("Not found on Civitai, so they cannot come back automatically:\n\n" + r.unknown.join("\n") + "\n\nDelete the instance anyway?")) return;
      }
      msg.textContent = "Deleting…";
      await act("destroy", { id, confirm: typed });
      box.remove(); refresh(); loadModels();
    } catch (e) { msg.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; }
  };
}

async function refresh() {
  try {
    state = await get("/api/state");
    renderSetup(state.setup);
    renderAutoStop(state.auto_stop);
    { const r = document.getElementById("r4l-on"); if (document.activeElement !== r) r.checked = state.res4lyf; }
    { const g = document.getElementById("gguf-on"); if (document.activeElement !== g) g.checked = state.gguf; }
    { const so = document.getElementById("samples-off"); if (document.activeElement !== so) so.checked = state.remove_samples; }
    { const c = document.getElementById("chk-dl"); if (document.activeElement !== c) c.checked = state.check_downloads; }
    { const a = document.getElementById("aid-on"); if (document.activeElement !== a) a.checked = state.auto_identify;
      document.getElementById("id-notice").style.display = state.identify_notice_seen ? "none" : "block"; }
    renderAttention();
    { const cs = document.getElementById("civ-site"); if (document.activeElement !== cs && state.civitai_site) cs.value = state.civitai_site; }
    if (!state.disclaimer_accepted) showDisclaimer();
    if (!state.setup.api_key) { document.getElementById("instances").textContent = "Set your API key first."; return; }
    const rows = await get("/api/instances");
    renderInstances(rows, state.tunnel);
    if (state.tunnel.open && !state.tunnel.ready && !state.tunnel.timeout) setTimeout(refresh, 3000);
  } catch (e) { say(e.message, "bad"); }
}
async function costs() {
  if (!state.setup || !state.setup.api_key) return;
  try {
    const c = await get("/api/costs");
    document.getElementById("costs").style.display = "block";
    document.getElementById("cost-text").innerHTML =
      "Spent since SMACLE started (" + c.minutes + " min): <b>$" + c.spent.toFixed(3) + "</b>" +
      " &middot; running now: <b>$" + c.rate.toFixed(3) + "/hour</b>" +
      " &middot; balance: $" + c.balance.toFixed(2);
    const t = document.getElementById("topup"), card = document.getElementById("costs");
    const left = c.hours_left === null ? "" : " At the current rate your balance lasts about <b>" + c.hours_left + " hours</b>.";
    if (c.auto_topup) {
      card.style.borderColor = "";
      t.innerHTML = '<b class="ok">Auto top-up: ON</b> <span class="muted">(Vast.ai charges your card when the balance gets low.)</span>' + left;
    } else {
      const urgent = c.hours_left !== null && c.hours_left < 3;
      card.style.borderColor = "var(--bad)";
      t.innerHTML = '<b class="bad" style="font-size:16px">Auto top-up: OFF</b><br>' +
        (urgent ? '<b class="bad">Your balance runs out soon.</b> ' : "") +
        "When your balance reaches zero, Vast.ai <b>stops your instances</b>, also in the middle of a generation. " +
        (c.card_saved ? "After a short grace period your saved card is charged for any negative balance."
                      : "After a short grace period, <b>instances and their data are deleted</b>, because no card is saved.") +
        left + (c.alert_on ? ' <span class="muted">Your low-balance e-mail alert is set at $' + esc(c.alert_at) + ".</span>" : "");
    }
    balanceCheck(c, state.balance_alert);
  } catch (e) { /* costs are a convenience; never block the screen */ }
}
// Balance pop-up: once when the balance would last less than the chosen hours (again after it recovered).
function balanceCheck(c, ba) {
  if (!c || !ba || !ba.enabled || c.hours_left === null || c.hours_left === undefined) return;
  let shown = false;
  try { shown = sessionStorage.getItem("smacle-balance-alert") === "1"; } catch (e) {}
  if (c.hours_left >= ba.hours) { try { sessionStorage.removeItem("smacle-balance-alert"); } catch (e) {} return; }
  if (shown || document.getElementById("balance-pop")) return;
  try { sessionStorage.setItem("smacle-balance-alert", "1"); } catch (e) {}
  const d = document.createElement("div");
  d.id = "balance-pop";
  d.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.55); z-index:20; display:flex; align-items:center; justify-content:center";
  d.innerHTML = '<div style="background:var(--card); color:var(--ink); border:2px solid var(--bad); border-radius:12px; padding:20px 24px; max-width:460px">' +
    '<h2 style="margin:0 0 8px; color:var(--bad)">Your balance is running low</h2>' +
    "<p>At the current rate ($" + c.rate.toFixed(3) + "/hour) your balance of <b>$" + c.balance.toFixed(2) + "</b> lasts about <b>" + c.hours_left + " hours</b>.</p>" +
    (c.auto_topup ? "<p>Auto top-up is on, so Vast.ai will charge your card.</p>"
                  : "<p><b>Auto top-up is OFF.</b> When the balance reaches zero, Vast.ai stops your instances, also in the middle of a generation.</p>") +
    '<p class="muted">Top up on the Vast.ai website (Billing). You can change or switch off this warning at the bottom of SMACLE Generate.</p>' +
    '<div style="text-align:right"><button class="primary" onclick="document.getElementById(\'balance-pop\').remove()">OK</button></div></div>';
  document.body.appendChild(d);
}
// ---- First start: the disclaimer, once per installation ----
function showDisclaimer() {
  if (document.getElementById("disclaimer-pop")) return;
  const d = document.createElement("div");
  d.id = "disclaimer-pop";
  d.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.65); z-index:30; display:flex; align-items:center; justify-content:center";
  d.innerHTML = '<div class="card" style="max-width:560px; margin:0; border:2px solid var(--warn)">' +
    '<h2 style="font-size:18px">Before you start</h2>' +
    '<h3 style="font-size:15px; margin:12px 0 4px">Disclaimer</h3>' +
    "<p>SMACLE is provided <b>\"as is\"</b>, without warranty of any kind.</p>" +
    "<p>You, the end user, are <b>solely responsible</b> for your actions, your input and your output, including " +
    "<b>all costs on your Vast.ai account</b> and anything you generate. The authors accept no liability of any kind.</p>" +
    "<p>Your use of Vast.ai is governed by Vast.ai's own terms of service. SMACLE is an independent tool and is not " +
    "affiliated with or endorsed by Vast.ai.</p>" +
    "<p>SMACLE is not an official Stability Matrix product; it is its own program, to be used by itself as a simple text-to-image tool (SMACLE Generate), and built so that Stability Matrix's Inference can use it through a package of its own, which does not exist yet.</p>" +
    '<p class="muted">This disclaimer also stays at the bottom of every SMACLE screen.</p>' +
    '<div style="margin:14px 0; padding:10px 12px; border:2px solid var(--warn); border-radius:8px">' +
    '<h2 style="font-size:16px; margin:0 0 6px; color:var(--warn)">&#9888; LIVE PREVIEW: IMAGES THAT CHANGE</h2>' +
    "<p style=\"margin:0\">While an image is made, SMACLE Generate shows a <b>live preview that keeps changing</b>. " +
    "If fast-changing or flashing images bother you, set <b>Live preview</b> under the image to <b>off</b>. " +
    "It is calm by default, and off when your system is set to reduce animations.</p></div>" +
    '<h3 style="font-size:15px; margin:12px 0 4px">Where your images go</h3>' +
    '<p style="margin:0 0 6px">Your images are saved on this PC, in this folder. You can change it later in SMACLE Generate, ' +
    'under <b>Where your images go</b>.</p>' +
    '<input id="first-folder" spellcheck="false" style="width:100%" title="A full folder path on this PC">' +
    '<p class="muted">You see this window once per installation. SMACLE is free; if you like it, you can support ' +
    'its author on <a href="https://ko-fi.com/thetekknician" target="_blank" rel="noopener">Ko-fi &#8599;</a>.</p>' +
    '<div style="text-align:right"><button class="primary" id="disclaimer-ok">I understand and accept</button></div></div>';
  document.body.appendChild(d);
  const folder = document.getElementById("first-folder");
  folder.value = state.outputs_folder || "";
  document.getElementById("disclaimer-ok").onclick = async () => {
    const chosen = folder.value.trim();
    if (chosen && chosen !== state.outputs_folder) {
      try { await act("outputs-folder", { folder: chosen }); } catch (e) { return; }   // a folder SMACLE cannot use: say so, stay open
    }
    try { await act("accept-disclaimer"); } catch (e) { return; }
    d.remove(); state.disclaimer_accepted = true;
  };
}
// ---- Attention choice ----
let attnHave = null;
function renderAttention() {
  const el = document.getElementById("attn");
  if (document.activeElement === el) return;
  const a = state.attentions;
  el.innerHTML = Object.keys(a).map(k => '<option value="' + k + '">' + esc(a[k][0]) +
    (attnHave && a[k][2] ? (attnHave[k] ? " (installed)" : " (not installed)") : "") + "</option>").join("");
  el.value = state.attention;
  let info = esc(a[state.attention][1]);
  if (attnHave && !attnHave[state.attention])
    info += ' <span class="warn">Not installed on this instance: ComfyUI would start with its default.</span>' +
            (state.attention === "sage" ? ' <button onclick="installSage()">Install SageAttention 1.0.6</button>' : "");
  document.getElementById("attn-info").innerHTML = info;
}
async function saveAttention() {
  try { await act("attention", { choice: document.getElementById("attn").value }); } catch (e) {}
  document.getElementById("attn").blur(); refresh();
}
async function checkAttention() {
  say("Looking at the instance…", "ok");
  try { attnHave = await act("attention-check"); } catch (e) { return; }
  renderAttention();
}
async function installSage() {
  say("Installing SageAttention on the instance… (up to a minute)", "ok");
  try { await act("install-sage"); attnHave = await act("attention-check"); } catch (e) {}
  renderAttention();
}
// ---- Models card ----
let mState = null, mChecked = false, mTimer = null, mShowAll = false, mOpenedOnce = false;
let mSort = "status"; try { mSort = localStorage.getItem("smacle-model-sort") || "status"; } catch (e) {}
function mSortSet(v) { mSort = v; try { localStorage.setItem("smacle-model-sort", v); } catch (e) {} loadModels(); }
let mFilter = "all"; try { mFilter = localStorage.getItem("smacle-model-filter") || "all"; } catch (e) {}
const mSeenAsked = new Set();
let mSetChosen = "", mSetKey = "";
function renderSets(s) {
  const sets = (s && s.sets) || [], sel = document.getElementById("m-set");
  if (!sets.some(x => x.name === mSetChosen)) mSetChosen = ((sets.find(x => x.standard) || sets[0]) || {}).name || "";
  const key = JSON.stringify(sets);                      // rebuilt only when something changed (keeps an open list open)
  if (key !== mSetKey) {
    mSetKey = key;
    sel.innerHTML = sets.length ? sets.map(x => '<option value="' + esc(x.name) + '">' + esc(x.name) + " (" + x.count +
      " model" + (x.count === 1 ? "" : "s") + (x.standard ? ", default" : "") + ")</option>").join("")
      : '<option value="">no sets yet</option>';
  }
  sel.value = mSetChosen;
  const cur = sets.find(x => x.name === mSetChosen);
  document.getElementById("m-set-std").checked = !!(cur && cur.standard);
  const std = sets.find(x => x.standard);                // only one set at a time: say which one has it now
  document.getElementById("m-set-std-now").textContent = std && cur && !cur.standard ? ' (now "' + shortText(std.name, 16) + '")' : "";
  for (const id of ["m-set", "m-set-tick", "m-set-change", "m-set-std", "m-set-del"]) document.getElementById(id).disabled = !cur;
  document.getElementById("m-sets-row").style.display = mEdit ? "none" : "";
  document.getElementById("m-set-edit").style.display = mEdit ? "" : "none";
  if (mEdit) mEditText();
}
// Changing a set (0.76.1): the tick boxes then show the set, also for models on the instance; the download ticks
// stay as they are. Kept in this page only until Save or Cancel.
let mEdit = null;
function mEditStart() {
  const cur = ((mState && mState.sets) || []).find(x => x.name === mSetChosen);
  if (!cur) return;
  mEdit = { name: cur.name, ids: new Set(cur.ids), first: new Set(cur.ids) };
  loadModels();
}
function mEditToggle(id, on) { if (!mEdit) return; if (on) mEdit.ids.add(id); else mEdit.ids.delete(id); mEditText(); }
function mEditText() {
  document.getElementById("m-set-edit-text").innerHTML = "Changing the set <b>" + esc(mEdit.name) + "</b>: tick the models " +
    "that belong in it, also the ones on the instance (" + mEdit.ids.size + " now). Your download ticks stay as they are.";
}
function mEditSave(asNew) {
  const name = asNew ? document.getElementById("m-set-edit-name").value.trim().replace(/\s+/g, " ") : mEdit.name;
  act("models-set-save", { name, ids: [...mEdit.ids] }).then(() => { mSetChosen = name; mEditStop(); }).catch(() => {});
}
function mEditStop() { mEdit = null; document.getElementById("m-set-edit-name").value = ""; loadModels(); }
function mSelectAll(on) {
  // with a search on (0.79.0) or a From filter (0.83.0), Select all and Deselect all work on the models shown
  const words = mWords(), all = ((mState && mState.models) || []).filter(m => mFound(m, words));
  if (mEdit) {
    if (!mNarrowed()) mEdit.ids = new Set(on ? all.map(m => m.id) : []);
    else all.forEach(m => on ? mEdit.ids.add(m.id) : mEdit.ids.delete(m.id));
    loadModels(); return;
  }
  // with Show: all, also the models on the instance (their boxes can be ticked there); nothing is downloaded twice
  act("models-select-all", on ? { selected: true, ids: all
    .filter(m => mFilter === "all" || (m.status !== "present" && m.status !== "done")).map(m => m.id) }
    : mNarrowed() ? { selected: false, ids: all.map(m => m.id) } : { selected: false }).then(loadModels);
}
// A search over the list (0.79.0, the author: with 2000 models you want to find one quickly). Every word must occur in
// the name, the file name, the base model or the type; not remembered, so the list is whole again after a reload.
let mSearch = "", mSearchT = null;
function mSearchSet(v) { mSearch = v; clearTimeout(mSearchT); mSearchT = setTimeout(loadModels, 200); }
function mWords() { return mSearch.toLowerCase().split(/\s+/).filter(Boolean); }
// The From filter (0.83.0, the author): only the models from one site. Not remembered, like the search.
let mFrom = "all";
const M_FROM = { civitai: "Civitai", hf: "Hugging Face", web: "other links" };
function mFromSet(v) { mFrom = v; loadModels(); }
function mFromOk(m) { return mFrom === "all" || (mFrom === "web" ? m.source !== "civitai" && m.source !== "hf" : m.source === mFrom); }
function mNarrowed() { return mWords().length > 0 || mFrom !== "all"; }
function mFound(m, words) {
  if (!mFromOk(m)) return false;
  if (!words.length) return true;
  const text = [m.name, m.filename, m.base, m.category, mSource(m)].filter(Boolean).join(" ").toLowerCase();
  return words.every(w => text.includes(w));
}
function mSetSave() {
  const box = document.getElementById("m-set-name"), name = box.value.trim().replace(/\s+/g, " ");
  act("models-set-save", { name }).then(() => { box.value = ""; mSetChosen = name; loadModels(); }).catch(() => {});
}
// Where a model comes from, as a small label under its size (0.82.3): the site, or the host of any other link
// (shortened; whole when full is true).
function mSource(m, full) {
  if (m.source === "civitai") return "Civitai";
  if (m.source === "hf") return "Hugging Face";
  try { const host = new URL(m.url).hostname.replace(/^www\./, ""); return full ? host : shortText(host, 13); } catch (e) { return ""; }
}
// Long names in the model list (0.76.5): cut at a word where possible; a file name keeps its start and its end.
function shortText(t, max) {
  t = String(t || "");
  if (t.length <= max) return t;
  const cut = t.slice(0, max - 1), sp = cut.lastIndexOf(" ");
  return (sp > max * 0.6 ? cut.slice(0, sp) : cut).replace(/[\s\-|,(\[]+$/, "") + "\u2026";
}
function shortFile(f, max) {
  f = String(f || "");
  if (f.length <= max) return f;
  const tail = Math.floor((max - 1) * 0.45);
  return f.slice(0, max - 1 - tail) + "\u2026" + f.slice(-tail);
}
function mFilterSet(v) { mFilter = v; try { localStorage.setItem("smacle-model-filter", v); } catch (e) {} loadModels(); }
const mHere = m => m.status === "present" || m.status === "done";     // on the instance
function gbs(b) { return b ? (b >= 1073741824 / 2 ? (b / 1073741824).toFixed(2) + " GB" : b >= 1048576 ? Math.round(b / 1048576) + " MB" : Math.max(1, Math.round(b / 1024)) + " KB") : "size unknown"; }
async function loadModels() {
  try { mState = await get("/api/models"); } catch (e) { return; }
  const s = mState;
  // a new instance: show what still has to go there (once; the choice can be changed back as always)
  if (s.first_look && !mSeenAsked.has(s.instance)) {   // once per instance on this page, also if it fails
    mSeenAsked.add(s.instance);
    act("models-seen", { instance: s.instance }).catch(() => {})
      .then(() => { if (mFilter !== "off") mFilterSet("off"); else loadModels(); });
    return;
  }
  renderSets(s);
  document.getElementById("tok-civitai").innerHTML = s.tokens.civitai ? '<span class="ok">set</span>' : '<span class="muted">not set</span>';
  document.getElementById("tok-hf").innerHTML = s.tokens.hf ? '<span class="ok">set</span>' : '<span class="muted">not set</span>';
  const el = document.getElementById("m-list");
  // the list is folded in by default; it opens by itself while something is downloading or failed
  const onInst = s.models.filter(m => m.status === "present" || m.status === "done").length;
  const busy = s.models.some(m => ["downloading", "queued", "failed"].includes(m.status));
  document.getElementById("m-summary").innerHTML = "<span>Your model list: <b>" + s.models.length + "</b> model" +
    (s.models.length === 1 ? "" : "s") + (onInst ? ", " + onInst + " on the instance" : "") +
    (busy ? ' <span class="warn">&middot; downloads running</span>' : "") + '</span><span class="hint">(click to open)</span>';
  if ((busy || mShowAll) && !mOpenedOnce) { document.getElementById("m-details").open = true; mOpenedOnce = true; }
  if (!busy && !mShowAll) mOpenedOnce = false;
  if (!s.models.length) { el.className = "muted"; el.textContent = "Your list is empty."; }
  else {
    el.className = "";
    // At most 10 rows: models on the instance, ticked or busy first; the rest behind "Show all".
    const rank = m => (["downloading", "queued", "failed"].includes(m.status) ? 0 : m.status === "present" || m.status === "done" ? 1 : m.selected ? 2 : 3);
    const typ = m => { const i = s.categories.indexOf(m.category); return i < 0 ? 999 : i; };
    const big = (a, b) => (b.size || 0) - (a.size || 0);
    const how = { status: (a, b) => rank(a) - rank(b), size: big, type: (a, b) => typ(a) - typ(b),
                  typesize: (a, b) => typ(a) - typ(b) || big(a, b) }[mSort] || ((a, b) => rank(a) - rank(b));
    // while a set is changed (0.76.6): the whole list, the set's models first (as they were when changing began, so
    // nothing jumps while you click); the Show filter waits until Save or Cancel
    const view = mEdit ? "all" : mFilter;
    const words = mWords(), from = mFrom !== "all" ? " from " + M_FROM[mFrom] : "",
          found = from + (words.length ? " matching \u201c" + esc(mSearch.trim()) + "\u201d" : "");
    const ordered = s.models.map((m, i) => [m, i]).sort((a, b) =>
        (mEdit ? mEdit.first.has(b[0].id) - mEdit.first.has(a[0].id) : 0) || how(a[0], b[0]) || a[1] - b[1]).map(x => x[0])
      .filter(m => view === "all" || (view === "on") === mHere(m))
      .filter(m => mFound(m, words));
    document.getElementById("m-sort").value = mSort;
    document.getElementById("m-filter").value = view;
    document.getElementById("m-filter").disabled = !!mEdit;
    // folded in: the first 10, and every ticked model after them too (0.77.3, "show fewer, but include selected")
    const ticked = m => mEdit ? mEdit.ids.has(m.id) : !!m.selected;
    const shown = mShowAll ? ordered : ordered.filter((m, i) => i < 10 || ticked(m));
    const extra = shown.length - Math.min(10, ordered.length);
    el.innerHTML = shown.map(m => {
      const pct = m.size ? Math.min(100, Math.round(100 * m.done / m.size)) : 0;
      const st = m.status === "present" ? '<span class="ok">on instance</span>'
        : m.stopping && (m.status === "downloading" || m.status === "queued") ? '<span class="muted">stopping…</span>'
        : m.checking ? '<span class="muted" title="Comparing the file on the instance with Civitai\'s fingerprint">checking the file…</span>'
        : m.status === "downloading" ? '<span class="warn" style="white-space:nowrap">' + (m.size ? pct + "%" : gbs(m.done)) +
            (m.speed ? " &middot; " + (m.speed / 1048576).toFixed(1) + " MB/s" : "") + "</span>"
        : m.status === "queued" ? '<span class="muted">' + (m.retry_in != null ? "no answer, again in " + m.retry_in + " s"
            : m.starting != null ? "starting on the instance… " + m.starting + " s" : "waiting") + '</span>'
        : m.status === "failed" ? '<span class="bad" title="' + esc(m.error || "") + '">failed</span>'
        : m.status === "done" ? '<span class="ok">on instance</span>' : '<span class="muted">not on instance</span>';
      // a grid, so every column has a fixed place and nothing wraps onto its own line
      return '<div style="display:grid; grid-template-columns:26px minmax(0,1fr) 86px 122px 105px 150px 34px; gap:5px; align-items:center; border-top:1px solid var(--line); padding:6px 0">' +
        (mEdit ? '<input type="checkbox" ' + (mEdit.ids.has(m.id) ? "checked" : "") + ' title="Part of the set you are changing" onchange="mEditToggle(\'' + m.id + '\', this.checked)">'
          : mHere(m) && mFilter !== "all" ? '<input type="checkbox" disabled' + (m.selected ? " checked" : "") + ' title="Already on the instance: nothing to download. ' +
            'A grey tick: it is in your selection for a next instance. To tick it or not: Show all, or Change this set.">'
          : '<input type="checkbox" ' + (m.selected ? "checked" : "") + (mHere(m) ? ' title="Already on the instance. A tick keeps it in your selection for a next instance; it is not downloaded twice."' : "") + ' onchange="act(\'models-update\',{id:\'' + m.id + '\',selected:this.checked}).then(loadModels)">') +
        // long names: at most 60 characters on at most two lines, the file name shortened in the middle (0.76.5)
        '<span style="min-width:0">' + (m.page ? '<a href="' + esc(m.page) + '" target="_blank" title="' + esc(m.name) + ' (open the model page)"><span class="m-name"><b>' + esc(shortText(m.name, 60)) + '</b> &#8599;</span></a>'
          : '<span class="m-name" title="' + esc(m.name) + '"><b>' + esc(shortText(m.name, 60)) + '</b></span>') +
          '<span class="muted m-file" title="' + esc(m.filename) + '">' + esc(shortFile(m.filename, 32)) + "</span></span>" +
        // the size in a column of its own (0.73.1, the author: it has to stand out more)
        // under it, where the model comes from (0.82.3; there, so the file name keeps its full width)
        '<span style="text-align:right; white-space:nowrap"><span title="File size" style="font-weight:600; font-variant-numeric:tabular-nums">' +
          (m.size ? gbs(m.size) : '<span class="muted">?</span>') + "</span>" +
          (mSource(m) ? '<br><span class="m-src" title="Downloaded from ' + esc(mSource(m, true)) + '">' + esc(mSource(m)) + "</span>" : "") + "</span>" +
        '<select style="width:100%" onchange="act(\'models-update\',{id:\'' + m.id + '\',category:this.value}).then(loadModels)">' +
          s.categories.map(c => '<option' + (c === m.category ? " selected" : "") + ">" + c + "</option>").join("") + "</select>" +
        '<span style="font-size:13px">' + st + "</span>" +
        '<span style="text-align:right">' + (m.status === "present" || m.status === "done"
          ? '<button style="white-space:nowrap" title="Delete this file from the instance" onclick="delRemote(\'' + m.id + '\')">Delete on instance</button>'
          : (m.status === "downloading" || m.status === "queued") && !m.stopping && !m.checking
          ? '<button onclick="act(\'models-cancel\',{id:\'' + m.id + '\'}).then(loadModels)">Cancel</button>' : "") + "</span>" +
        '<button title="Remove from your list" onclick="removeModel(\'' + m.id + '\')">&times;</button>' +
        (m.update ? '<div style="grid-column:1/-1; font-size:13px"><span class="warn">Newer version on Civitai: <b>' + esc(m.update.name) +
          '</b></span> <button onclick="act(\'models-take-update\',{id:\'' + m.id + '\'}).then(loadModels)">Add newer version</button></div>' : "") +
        (m.status === "failed" && m.error ? '<div class="bad" style="grid-column:1/-1; font-size:13px">' + esc(m.error) + "</div>" : "") +
        (m.note && !m.stopping ? '<div class="warn" style="grid-column:1/-1; font-size:13px">' + esc(m.note) + "</div>" : "") +
        (m.alts && m.alts.length ? '<div class="row" style="grid-column:1/-1; font-size:13px; margin:4px 0 0">' +
          '<select id="alt-' + m.id + '" class="grow">' + m.alts.map(a => '<option value="' + a.version_id + '">' + esc(a.name) +
            (a.base ? " (" + esc(a.base) + ")" : "") + (a.base && a.base === m.base ? " - same base model" : "") + "</option>").join("") + "</select>" +
          '<button onclick="act(\'models-take-alt\',{id:\'' + m.id + '\',version:document.getElementById(\'alt-' + m.id + '\').value}).then(loadModels)">Use this version instead</button></div>' : "") +
        "</div>";
    }).join("") +
    (!ordered.length ? '<div class="muted" style="padding:6px 0">' +
        (mNarrowed() ? "No model" + (view === "on" ? " on the instance" : view === "off" ? " that is not on the instance" : " in your list") +
          from + (words.length ? " matches \u201c" + esc(mSearch.trim()) + "\u201d" : "") + "."
        : view === "on" ? "None of your models is on the instance." : "All your models are on the instance.") + "</div>" : "") +
    (ordered.length > 10
      ? '<div class="row" style="border-top:1px solid var(--line); padding-top:8px; margin:0"><span class="muted grow">' +
        (mShowAll ? "Showing all " + ordered.length + " models" + found + "." : "Showing the first 10 of " + ordered.length + " models" + found +
          (extra ? ", and the " + extra + " ticked further down." : ".")) +
        "</span>" +
        '<button onclick="mShowAll=!mShowAll; loadModels()">' + (mShowAll ? "Show fewer" : "Show all " + ordered.length) + "</button></div>"
      : ordered.length && mNarrowed() ? '<div class="muted" style="border-top:1px solid var(--line); padding-top:8px">' +
        ordered.length + (ordered.length === 1 ? " model" : " models") + found + ".</div>" : "");
  }
  const sel = s.models.filter(m => m.selected && m.status !== "present" && m.status !== "done");
  const total = sel.reduce((a, m) => a + (m.size || 0), 0);
  let sum = sel.length ? sel.length + " selected to download: <b>" + gbs(total) + "</b>" : "Tick models to download them.";
  if (s.free !== null && s.free !== undefined) {
    sum += " &middot; free on the instance: " + gbs(s.free);
    if (total > s.free) sum += ' <b class="bad">(not enough room)</b>';
    else if (sel.length) sum += " &middot; left after the download: <b>" + gbs(s.free - total) + "</b>";
  }
  if (sel.length && s.storage_cost) sum += " &middot; storage about $" + (total / 1073741824 * s.storage_cost).toFixed(2) + "/month while the instance exists";
  if (sel.length && s.down_cost) sum += " &middot; download traffic about $" + (total / 1073741824 * s.down_cost).toFixed(2);
  if (!s.instance) sum += ' &middot; <span class="warn">no running instance to download to</span>';
  if (s.models.some(m => m.status === "downloading"))
    sum += ' &middot; <span class="muted">progress and speed are updated every ' + s.poll + ' seconds (each look is a ' +
           'separate connection to the instance)</span>';
  document.getElementById("m-sum").innerHTML = sum;
  document.getElementById("m-go").disabled = !sel.length || !s.instance;
  if (s.instance && !mChecked) { mChecked = true; act("models-check").then(loadModels).catch(() => {}); }
  clearTimeout(mTimer);
  if (s.busy) mTimer = setTimeout(loadModels, 3000);
}
async function addModel() {
  const box = document.getElementById("m-link");
  say("Looking it up…", "ok");
  try {
    await act("models-add", { link: box.value }); box.value = "";
    // the new model is always in sight (the author, 22 November 2026): no search, Show back to all
    mSearch = ""; document.getElementById("m-search").value = "";
    mFrom = "all"; document.getElementById("m-from").value = "all";
    if (mFilter !== "all") { mFilterSet("all"); return; }
  } catch (e) {}
  loadModels();
}
async function downloadModels() {
  const s = mState;
  const sel = s.models.filter(m => m.selected && m.status !== "present" && m.status !== "done");
  const total = sel.reduce((a, m) => a + (m.size || 0), 0);
  let text = "Download " + sel.length + " model(s), " + gbs(total) + ", to instance " + s.instance + "?\n\n" +
    "They take up paid storage for as long as the instance exists" +
    (s.storage_cost ? " (about $" + (total / 1073741824 * s.storage_cost).toFixed(2) + " per month)" : "") + ".";
  if (s.down_cost) text += "\nDownload traffic: about $" + (total / 1073741824 * s.down_cost).toFixed(2) + ".";
  if (s.free !== null && total > s.free) text += "\n\nWARNING: only " + gbs(s.free) + " is free on the instance.";
  else if (s.free !== null && s.free !== undefined) text += "\nFree on the instance afterwards: about " + gbs(s.free - total) + ".";
  if (!confirm(text)) return;
  await act("models-download", { ids: sel.map(m => m.id) });
  loadModels();
}
async function removeModel(id) {
  const m = (mState.models || []).find(x => x.id === id);
  try { await act("models-remove", { id }); } catch (e) { return; }
  const u = document.getElementById("m-undo");
  u.innerHTML = "Removed <b>" + esc(m ? m.name || m.filename : "a model") + "</b> from your list. " +
    '<button onclick="undoRemove()">Undo</button>';
  u.style.display = "block";
  loadModels();
}
async function undoRemove() {
  document.getElementById("m-undo").style.display = "none";
  try { await act("models-undo-remove"); } catch (e) {}
  loadModels();
}
async function delRemote(id) {
  if (confirm("Delete this model file from the instance? It stays in your list, so you can download it again later."))
    { await act("models-delete-remote", { id }); loadModels(); }
}
async function saveTok(kind) {
  const box = document.getElementById("tok-" + kind + "-in");
  await act("save-token", { kind, value: box.value }); box.value = ""; loadModels();
}
function readImportFile(f) {
  if (!f) return;
  const r = new FileReader();
  r.onload = () => { document.getElementById("m-import").value = r.result; importModels(); };
  r.readAsText(f);
}
async function importModels() {
  const out = document.getElementById("m-import-result");
  out.innerHTML = '<span class="muted">Importing and looking up each model… this can take a few seconds per model.</span>';
  try {
    const msg = await act("models-import", { text: document.getElementById("m-import").value });
    out.innerHTML = '<span class="ok">' + esc(msg) + "</span>";
  } catch (e) { out.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; }
  mShowAll = true;                     // after an import, show the whole list
  loadModels();
}
loadModels();
setInterval(() => { if (!mState || !mState.busy) loadModels(); }, 30000);
refresh().then(costs);
setInterval(refresh, 15000);
setInterval(costs, 60000);
</script>
</body>
</html>
"""


LOG_FILE = Path(__file__).resolve().parent / "terminal.txt"
LOG_MAX_BYTES = 1024 * 1024   # above this, the log moves to terminal.old.txt


_HOME = str(Path.home())
_HOME_RE = re.compile("|".join(re.escape(h) for h in sorted({_HOME, Path.home().as_posix()}, key=len, reverse=True)),
                      re.I) if len(_HOME) > 3 else None


# Prompt texts never go into terminal.txt (a log that may be shared): the prompts of this session's
# generations are replaced by <prompt> / <negative prompt> in anything written to the log.
_prompt_texts = {}


def _hide_prompts(text):
    for secret, label in sorted(_prompt_texts.items(), key=lambda kv: -len(kv[0])):
        if secret in text:                    # not inside another word: the prompt "cat" leaves "location" alone
            text = re.sub(r"(?<!\w)%s(?!\w)" % re.escape(secret), lambda _m, label=label: label, text)
    return text


def _tilde(text):
    """C:\\Users\\<name>\\Pictures -> ~\\Pictures, so the log does not show your user name."""
    return _HOME_RE.sub("~", text) if _HOME_RE else text


class _Tee:
    """Writes to the screen and to the log file at the same time."""

    def __init__(self, stream, log):
        self.stream, self.log = stream, log

    def write(self, text):
        text = console_safe(text, keep="\n\r")
        self.stream.write(text)
        try:
            self.log.write(_hide_prompts(_tilde(text)))
            self.log.flush()
        except Exception:
            pass
        return len(text)

    def flush(self):
        self.stream.flush()

    def __getattr__(self, name):
        return getattr(self.stream, name)


def start_log(argv):
    """Append this run's output to terminal.txt, so Claude can read it."""
    try:
        if LOG_FILE.is_file() and LOG_FILE.stat().st_size > LOG_MAX_BYTES:
            LOG_FILE.replace(LOG_FILE.with_name("terminal.old.txt"))
        new = not LOG_FILE.is_file()
        log = open(LOG_FILE, "a", encoding="utf-8")
    except OSError:
        return  # logging is a convenience; never stop SMACLE for it
    if new:
        log.write("SMACLE's log, for troubleshooting. It can contain instance numbers, addresses and model names:\n"
                  "read it before you share it with anyone.\n")
    log.write("\n===== %s  smacle %s  (version %s) =====\n" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), " ".join(argv[1:]), VERSION))
    log.flush()
    sys.stdout = _Tee(sys.stdout, log)
    sys.stderr = _Tee(sys.stderr, log)
    original_input = builtins.input

    def logged_input(prompt=""):
        # Print the question ourselves: on Windows, input() writes it straight
        # to the console, bypassing the log.
        sys.stdout.write(str(prompt))
        sys.stdout.flush()
        answer = original_input("")
        try:
            log.write(_tilde(answer) + "\n")
            log.flush()
        except Exception:
            pass
        return answer

    builtins.input = logged_input


BILLING_FIELDS = ["credit", "autobill_threshold", "balance_threshold_enabled", "balance_threshold", "has_billing"]


def cmd_billing():
    """Show only the billing-related fields; the reply also holds the API key
    and personal details, which are never printed."""
    me = call("GET", "/v0/users/current")
    me = me if isinstance(me, dict) else {}
    for name in BILLING_FIELDS:
        print("%-28s %r" % (name, me.get(name, "(not in reply)")))
    print("Auto top-up is %s." % ("ON" if me.get("autobill_threshold") not in (None, "", 0, "0") else "OFF"))


# ---------------------------------------------------------------------------------------------------------------
# Package mode (0.54.0): how a launcher such as Stability Matrix starts SMACLE, without swapping ComfyUI's main.py
# and without writing anything into its Models folder. The contract, for the launcher:
#   start:   python smacle.py --port <port>        (or: python smacle.py package --port <port>)
#   ready:   the line "To see the GUI go to: http://127.0.0.1:<port>" on standard output, printed only when
#            ComfyUI on the instance answers through the tunnel (ComfyUI's own words for the same moment)
#   stop:    end the process; the tunnel closes, ComfyUI keeps running on the instance
#   failure: the process ends with exit code 1 and a sentence for people on standard error
# ---------------------------------------------------------------------------------------------------------------
READY_WORDS = "To see the GUI go to"
# ComfyUI logs the folder of every model it loads (comfy/storage.py: "Model storage policy: ... paths=[...]",
# with os.path.realpath). On Vast.ai's template that is ComfyUI/models/<folder>.
MODEL_LOADED = re.compile(r"paths=\['[^']*/models/(?:checkpoints|diffusion_models)/([^']+)'\]")
PACKAGE_CLEAN_MINUTES = 1      # 3 until 0.68.1; shorter now that everything works (the author, 22 Nov 2026)
_announced = set()


def launch_port(argv):
    """The port the launcher connects to: its --port option, else ComfyUI's default (8188)."""
    for i, arg in enumerate(argv):
        if arg == "--port" and i + 1 < len(argv) and argv[i + 1].isdigit():
            return int(argv[i + 1])
        if arg.startswith("--port=") and arg[7:].isdigit():
            return int(arg[7:])
    return COMFY_PORT


def _is_package_launch(argv):
    """`smacle package ...`, or only options (`smacle --port 8189`): a launcher starting SMACLE as a package.
    `smacle --port 8189 tunnel` keeps working as before, because a command word follows."""
    rest = list(argv[1:])
    if rest and rest[0] == "package":
        return True
    if not rest or not rest[0].startswith("--") or rest[0] in ("--help", "--version"):
        return False
    # a word that is not an option and not an option's value ("--port 8189", "--preview-method auto") is a command
    words = [a for i, a in enumerate(rest) if not a.startswith("--") and not (i and rest[i - 1].startswith("--"))]
    return not words


def _console():
    """The screen without terminal.txt: lines from ComfyUI's log on the instance go here only, because they can
    hold text from a workflow (requirement: prompts are never written to the log)."""
    return getattr(sys.stdout, "stream", sys.stdout)


# The cost line (0.58.0): the same facts as the strip at the top of SMACLE Generate, as one line at the bottom of the
# launcher's console, rewritten in place once a minute. A line that starts with "\r" replaces the current line in
# Stability Matrix's console (ConsoleViewModel.cs 255 ff., ProcessOutput.cs 85, public main 54c66e2) and in a normal
# console. Anything else printed first ends the cost line, so it is never written over; the next minute it starts again
# at the bottom. Not kept in terminal.txt.
COST_TICKER_SECONDS = 60
_console_lock = threading.RLock()


# Who says what (0.77.1, the author, 29 November 2026): Stability Matrix's console shows no colours
# (SOURCE_REFERENCES 48), so in package mode every line of SMACLE itself starts with MARK_SMACLE and every line from
# the instance's log with MARK_INSTANCE: plain ASCII (the console gets Python's text in the Windows code page and reads
# it as UTF-8), the same width, and the old [SMACLE] / [instance] words kept. The ready line stays exactly as the launch
# contract says; the banner explains the marks.
MARK_SMACLE = ">> [SMACLE]   "
MARK_INSTANCE = "<< [instance] "


def mark_smacle(line):
    """One line of SMACLE's own output in package mode, with its mark."""
    if not line.strip() or READY_WORDS in line or line.startswith(("==", "||", ">> ", "<< ")):
        return line
    if line.startswith("[SMACLE] "):
        line = line[len("[SMACLE] "):]
    return MARK_SMACLE + line


class _TickerConsole:
    """sys.stdout in package mode: normal printing as before, plus one line that can be rewritten in place."""

    def __init__(self, inner):
        self.inner, self.open_len, self.line_start = inner, 0, True

    def _raw(self):
        return getattr(self.inner, "stream", self.inner)

    def _close(self):
        if self.open_len:
            self._raw().write("\n")
            self.open_len = 0
            self.line_start = True

    def write(self, text):
        with _console_lock:
            if text:
                self._close()
            pieces = []
            for piece in re.split(r"(\n)", text):
                if piece == "\n":
                    self.line_start = True
                elif piece:
                    if self.line_start:
                        piece = mark_smacle(piece)
                    self.line_start = False
                pieces.append(piece)
            self.inner.write(console_safe("".join(pieces), keep="\n\r"))
            return len(text)

    def console_only(self, text):
        with _console_lock:
            self._close()
            raw = self._raw()
            raw.write(console_safe(text))
            raw.flush()
            self.line_start = True

    def ticker(self, text):
        with _console_lock:
            raw = self._raw()
            text = mark_smacle(console_safe(text, keep=""))
            raw.write("\r" + text + " " * max(0, self.open_len - len(text)))
            raw.flush()
            self.open_len = max(len(text), 1)

    def flush(self):
        self.inner.flush()

    def __getattr__(self, name):
        return getattr(self.inner, name)


def _console_write(text):
    out = sys.stdout
    if isinstance(out, _TickerConsole):
        out.console_only(text)
    else:
        raw = _console()
        raw.write(console_safe(text))
        raw.flush()


def cost_ticker_text(instance_id):
    """One line: GPU and price, spent since this launch, balance, auto top-up, automatic stop."""
    stamp = datetime.datetime.now().strftime("%H:%M")
    try:
        inst = next((i for i in get_instances() if str(i.get("id")) == str(instance_id)), {})
        costs = ui_costs()
    except (Exception, SystemExit):
        return "[SMACLE] Costs: Vast.ai could not be asked just now (tried %s)." % stamp
    price = inst.get("dph_total")
    parts = ["%sx %s" % (inst.get("num_gpus", 1), inst.get("gpu_name", "?"))
             + (" $%.3f/h" % price if isinstance(price, (int, float)) else "")]
    parts.append("this launch $%.3f" % costs["spent"])
    parts.append("balance $%.2f" % costs["balance"] + (" (about %s h)" % costs["hours_left"] if costs["hours_left"] is not None else ""))
    parts.append("auto top-up %s" % ("on" if costs["auto_topup"] else "OFF"))
    enabled, minutes = auto_stop_settings()
    parts.append("auto-stop %s" % ("on, %d min (works while SMACLE's own window is open)" % minutes if enabled else "off"))
    return "[SMACLE] " + " | ".join(parts) + " | %s" % stamp


def cost_ticker(instance_id):
    while True:
        text = cost_ticker_text(instance_id)
        out = sys.stdout
        if isinstance(out, _TickerConsole):
            out.ticker(text)
        else:
            print(text, flush=True)
        time.sleep(COST_TICKER_SECONDS)


def package_tunnel_command(instance_id, port):
    options, target = ssh_target(instance_id)
    return ["ssh"] + options + ["-N", "-L", "127.0.0.1:%d:127.0.0.1:%d" % (port, COMFY_REMOTE_PORT),
                                "-o", "ExitOnForwardFailure=yes", "-o", "BatchMode=yes",
                                # quiet: otherwise every knock while ComfyUI is still starting
                                # prints "channel N: open failed: connect failed: Connection refused"
                                "-o", "LogLevel=QUIET", target]


def announce_notes(name):
    """Print the maker's notes for a model that was just loaded (once per model per session), read only."""
    try:
        notes = ui_maker_notes({"model": name})
    except UiError as err:
        if "identify" in str(err):
            print("[SMACLE] No Civitai page known for %s yet: open SMACLE Generate, choose it under Model and press "
                  "\"Identify via Civitai\" once; from then on its notes show here." % name, flush=True)
        else:
            print("[SMACLE] Maker's notes for %s: %s" % (name, err), flush=True)
        return
    except (Exception, SystemExit) as err:
        print("[SMACLE] Maker's notes for %s could not be read (%s)." % (name, err), flush=True)
        return
    print("[SMACLE] Maker's notes for %s (%s), shown only:" % (notes["name"], notes["page"]), flush=True)
    if notes.get("only"):
        print("[SMACLE]   (%s)" % notes["only"], flush=True)
    for line in notes["lines"] or ["(the description does not seem to mention settings)"]:
        print("[SMACLE]   " + line, flush=True)
    ex = notes["examples"]
    if ex["settings"]:
        print("[SMACLE]   Example images (%d): %s" % (ex["count"], "; ".join("%s %s" % (k, v) for k, v in ex["settings"])),
              flush=True)


def package_log_line(line):
    """One line of ComfyUI's log, as the launcher's console shows it. ComfyUI's own ready line is reworded:
    the launcher must only see SMACLE's, which comes when the tunnel works."""
    if READY_WORDS in line:
        line = line.replace(READY_WORDS, "ComfyUI on the instance is ready at")
    return MARK_INSTANCE + shorten_for_console(console_safe(line, keep=""))


LOG_NOW = "SMACLE-LOG-NOW"
# Plain ASCII, so every console shows it the same way
NEW_LAUNCH_BANNER = "\n".join(["=" * 72] + ["||" + text.ljust(68) + "||" for text in (
    "",
    "   NEW LAUNCH.  The lines ABOVE were already in ComfyUI's log",
    "   when SMACLE started following it.  New lines follow BELOW.",
    "",
    "   Who says what in this console:",
    "   >> [SMACLE]     SMACLE itself, on this PC",
    "   << [instance]   ComfyUI's log, on the rented instance",
    "   (no mark)       the launcher, or Python",
    "")] + ["=" * 72])


def follow_log_command(log_path, backlog=15):
    """The last `backlog` lines from before this launch, a marker, then new lines as they come."""
    q = shlex.quote(log_path)
    if not backlog:                       # a reconnect: no old lines, and no new-launch banner either
        return "tail -n 0 -F %s 2>/dev/null" % q
    return "tail -n %d %s 2>/dev/null; echo %s; tail -n 0 -F %s 2>/dev/null" % (backlog, q, LOG_NOW, q)


_fallback_said = set()


def attention_fallback_notice(line):
    """Once per launch: the chosen attention failed and ComfyUI fell back (the error repeats for every step)."""
    found = ATTENTION_FALLBACK.search(line)
    if not found:
        return None
    which = "FlashAttention" if "flash" in found.group(0).lower() else "SageAttention"
    if which in _fallback_said:
        return None
    _fallback_said.add(which)
    return ("[SMACLE] %s failed on the instance; ComfyUI used its normal attention instead (slower, same image). "
            "Shown once per launch." % which)


PROGRESS_BAR = re.compile(r"\d{1,3}%\|")       # tqdm, as ComfyUI prints a sampler's progress


def log_pieces(buffer):
    """Split what came from the log into (line, end) pieces, end being "\r" (a progress bar rewriting its line)
    or "\n"; the unfinished rest comes back separately."""
    parts = re.split(rb"(\r|\n)", buffer)
    rest = parts.pop()
    return [(parts[i], parts[i + 1]) for i in range(0, len(parts), 2)], rest


def show_log_piece(line, end):
    """One piece of ComfyUI's log in the console. A progress bar is rewritten in place on one line, like the cost
    line (0.61.0); everything else gets a line of its own, as before."""
    out = sys.stdout
    if PROGRESS_BAR.search(line) and isinstance(out, _TickerConsole):
        out.ticker(package_log_line(line))
        if end == b"\n":                  # the bar is finished: keep its last state, and go on below it
            out.console_only("")
        return
    _console_write(package_log_line(line) + "\n")


def follow_log(instance_id):
    """Pass ComfyUI's log on the instance on to the console, line by line, as it grows."""
    options, target = ssh_target(instance_id)
    base = ["ssh"] + options + ["-T", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR", target]
    backlog = 15
    while True:
        cmd = base + [follow_log_command(COMFY_LOG, backlog)]
        backlog = 0                       # after a dropped connection: only new lines, no repeats
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        pending = b""
        for chunk in iter(lambda: proc.stdout.read1(4096), b""):
            pieces, pending = log_pieces(pending + chunk)
            for raw, end in pieces:
                line = raw.decode("utf-8", "replace").rstrip()
                if not line:
                    continue
                if line == LOG_NOW:
                    print(NEW_LAUNCH_BANNER, flush=True)
                    continue
                show_log_piece(line, end)
                notice = attention_fallback_notice(line)
                if notice:
                    print(notice, flush=True)
                loaded = MODEL_LOADED.search(line)
                if loaded and loaded.group(1) not in _announced:
                    _announced.add(loaded.group(1))
                    threading.Thread(target=announce_notes, args=(loaded.group(1),), daemon=True).start()
        proc.wait()
        time.sleep(5)                     # connection dropped: follow again


def package_clean_script():
    """Only ComfyUI's temp folder: a launcher's workflow that ends with a PreviewImage node (Stability Matrix's
    Inference does) writes there, and the launcher fetches its copy right away. The output folder is left
    alone, so images made another way are never deleted from here. Since 0.68.1 nothing is removed while ComfyUI
    is still working on a job: with only a minute, an image from early in a long job must not go before the launcher
    has fetched it. When the queue cannot be read (ComfyUI not running), the age alone decides, as before."""
    dirs = " ".join(shlex.quote(d) for d in OUTPUT_DIRS if d.rstrip("/").endswith("/temp"))
    busy = ('P=$(command -v python3 || echo %s); n=$(curl -s -m 5 http://127.0.0.1:%d/queue | "$P" -c '
            '\'import json,sys; d=json.load(sys.stdin); print(len(d.get("queue_running") or []) + '
            'len(d.get("queue_pending") or []))\' 2>/dev/null); '
            'if [ -n "$n" ] && [ "$n" != 0 ]; then echo 0; exit 0; fi; ' % (shlex.quote(COMFY_PYTHON), COMFY_REMOTE_PORT))
    return busy + ("for d in %s; do [ -d \"$d\" ] && find \"$d\" -type f ! -name '_output_images_will_be_put_here' "
                   "-mmin +%d -print -delete; done 2>/dev/null | wc -l" % (dirs, PACKAGE_CLEAN_MINUTES))


def package_clean(instance_id):
    """Every minute: delete files in ComfyUI's temp folder on the instance older than PACKAGE_CLEAN_MINUTES."""
    while True:
        time.sleep(60)
        try:
            code, out = run_remote(instance_id, package_clean_script(), timeout=60)
            count = _last_line(out, str.isdigit)
            if code == 0 and count.isdigit() and int(count):
                print("[SMACLE] Removed %s image(s) older than %s from the instance's temp folder "
                      "(the launcher keeps its own copy)." % (count, "a minute" if PACKAGE_CLEAN_MINUTES == 1
                                                              else "%d minutes" % PACKAGE_CLEAN_MINUTES), flush=True)
        except (Exception, SystemExit):
            pass                                  # instance busy or unreachable: try again next minute


# Live preview for a launcher on Vast.ai's image (0.55.0). TEMPORARY, until the launcher asks ComfyUI for a preview
# with every job (`extra_data.preview_method`, as SMACLE Generate does): to be removed then, by the developers or an
# AI assistant working on this file. Stability Matrix passes `--preview-method auto` to the package, but does not ask
# per job (ComfyClient.QueuePromptAsync, 54c66e2); ComfyUI then uses the method it was started with (latent_preview.py
# set_preview_method, 74eb0c4), and Vast.ai's image starts it without one (comfyui.sh 30, 99db19e). That script reads
# ${WORKSPACE}/.env each start (utils/environment.sh), so SMACLE puts one marked line there that adds the option to
# the image's own arguments (kept, not replaced), and restarts ComfyUI once if it runs without it and is idle.
PREVIEW_METHODS = ("none", "auto", "latent2rgb", "taesd")
PREVIEW_MARK = "# SMACLE: live preview for Stability Matrix (temporary)"
VAST_DEFAULT_ARGS = "--disable-auto-launch --port 18188 --enable-cors-header"


def launch_option(argv, name):
    """The value of `--name value` or `--name=value` in the launcher's options, or None."""
    for i, arg in enumerate(argv):
        if arg == name and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith(name + "="):
            return arg[len(name) + 1:]
    return None


def vast_env_script(mark, flags_word, env_file="/workspace/.env"):
    """Shell: replace SMACLE's line with this mark in the image's .env file. `flags_word` is one shell word (quoted
    literal or "$VAR"); its flags are added to ComfyUI's arguments, the image's own (or a custom COMFYUI_ARGS) kept.
    Empty: the line is only removed. Each mark has its own line, so the preview and the attention choice never
    overwrite each other."""
    q = shlex.quote
    f, m = q(env_file), q(mark)
    fmt = q('COMFYUI_ARGS="${COMFYUI_ARGS:-%s} %s"  %s\\n')
    return ("touch %s && { grep -vF %s %s 2>/dev/null > %s.smacle; FL=%s; "
            "if [ -n \"$FL\" ]; then printf %s %s \"$FL\" %s >> %s.smacle; fi; "
            "cat %s.smacle > %s && rm -f %s.smacle && echo ENV_OK; }"
            % (f, m, f, f, flags_word, fmt, q(VAST_DEFAULT_ARGS), m, f, f, f, f))


def vast_preview_env_script(method, env_file="/workspace/.env"):
    """Shell: the live-preview line (package mode); no method = the line is removed."""
    return vast_env_script(PREVIEW_MARK, shlex.quote("--preview-method %s" % method if method else ""), env_file)


VAST_PREVIEW_CHECK = r"""
s=$(curl -s -m 5 http://127.0.0.1:18188/system_stats) || { echo NOTRUNNING; exit 0; }
[ -n "$s" ] || { echo NOTRUNNING; exit 0; }
printf '%s' "$s" | /venv/main/bin/python -c 'import json,sys; a=json.load(sys.stdin)["system"]["argv"]; m=[a[i+1] for i in range(len(a)-1) if a[i]=="--preview-method"]; print("METHOD=" + (m[-1] if m else "none"))'
q=$(curl -s -m 5 http://127.0.0.1:18188/queue)
printf '%s' "$q" | /venv/main/bin/python -c 'import json,sys; d=json.load(sys.stdin); print("QUEUE=%d" % (len(d.get("queue_running") or []) + len(d.get("queue_pending") or [])))'
"""


def vast_package_preview(instance_id, method, restart_anyway=False):
    """Make ComfyUI on Vast.ai's image use the launcher's preview method. Returns a short word for the console.
    restart_anyway: something else that loads only at start changed: a list of what (changed_packs), or True for
    "a node pack"."""
    if method is not None and method not in PREVIEW_METHODS:
        print("Live preview: '%s' is not a preview method ComfyUI knows; left as it is." % method, flush=True)
        return "unknown"
    code, out = run_remote(instance_id, vast_preview_env_script(method), timeout=60)
    if "ENV_OK" not in out:
        print("Live preview: could not set it up on the instance (%s)." % (out.strip()[-200:] or code), flush=True)
        return "failed"
    if method is None:
        return "removed"
    code, out = run_remote(instance_id, VAST_PREVIEW_CHECK, timeout=60)
    running = _last_line(out, lambda l: l.startswith("METHOD="))
    if not running:
        return "next-start"                           # not running yet: it starts with the option
    if running[7:] == method and not restart_anyway:
        return "already"
    queue = _last_line(out, lambda l: l.startswith("QUEUE="))
    if queue != "QUEUE=0":
        print("Live preview: ComfyUI on the instance is busy; the preview starts with its next restart.", flush=True)
        return "busy"
    run_remote(instance_id, "supervisorctl restart comfyui >/dev/null 2>&1; true", timeout=60)
    print("ComfyUI on the instance is restarted once for: %s." % ", ".join(
        ((["live preview off"] if method == "none" else ["live preview (%s)" % method]) if running[7:] != method else [])
        + ((list(restart_anyway) if isinstance(restart_anyway, (list, tuple)) else ["a node pack"])
           if restart_anyway else [])), flush=True)
    return "restarted"


def used_launch_options(argv, used):
    """The launcher's options SMACLE uses, with their values, for the console."""
    out = []
    for i, arg in enumerate(argv):
        if arg in used and i + 1 < len(argv):
            out += [arg, argv[i + 1]]
        elif any(arg.startswith(name + "=") for name in used):
            out.append(arg)
    return out


def unused_launch_options(argv, used):
    """The launcher's options SMACLE does not use, for the console. `used` options are left out with their value."""
    skip, out = False, []
    for arg in argv:
        if skip:
            skip = False
            continue
        if arg == "package" or arg in used:
            skip = arg != "package"
            continue
        if any(arg.startswith(name + "=") for name in used):
            continue
        out.append(arg)
    return out


def run_package(argv, before_ready=None):
    """Package mode (see the contract above). before_ready(instance_id, port) runs after ComfyUI answers and
    before the ready line (a hook for a launcher that loads SMACLE as a module). The console is marked from
    SMACLE's first line on (0.77.1; until then only once ComfyUI's log followed), and a failure's one sentence on
    standard error carries the mark too."""
    plain_stdout = sys.stdout
    if not isinstance(plain_stdout, _TickerConsole):
        sys.stdout = _TickerConsole(plain_stdout)
    try:
        return _run_package(argv, before_ready)
    except SystemExit as err:
        if isinstance(err.code, str):
            raise SystemExit(mark_smacle(err.code)) from None
        raise
    finally:
        sys.stdout = plain_stdout


def _run_package(argv, before_ready):
    port = launch_port(argv)
    print("SMACLE %s, package mode, port %d." % (VERSION, port), flush=True)
    try:
        running = [i for i in get_instances() if is_running(i) and ssh_address(i)]
    except SystemExit as err:
        if "No API key" in str(err):
            sys.exit("SMACLE has no Vast.ai API key yet. Open SMACLE's own screen once (double-click smacle.bat) and "
                     "paste it there, then launch again.")
        sys.exit("Could not ask Vast.ai for your instances: %s" % err)
    if not running:
        sys.exit("No running Vast.ai instance with SSH. Start one in SMACLE first, then launch again.")
    iid = str(running[0]["id"])
    if len(running) > 1:
        print("Several instances are running; using instance %s." % iid, flush=True)
    print("Starting ComfyUI on instance %s if needed ..." % iid, flush=True)
    try:
        used = ("--port", "--preview-method")
        ignored = unused_launch_options(argv, used)
        taken = used_launch_options(argv, used)
        if taken:
            print("Launch options used by SMACLE: %s" % " ".join(taken), flush=True)
        if ignored:
            print("Launch options not used by SMACLE: %s" % " ".join(ignored), flush=True)
        # first everything ComfyUI reads at start (RES4LYF, attention, preview), then at most one restart
        code, out = run_remote(iid, vast_prepare_script(), timeout=SLOW_REMOTE_TIMEOUT if nodes_wanted() else 60)
        if "NOTEMPLATE" in out:
            sys.exit(NOT_TEMPLATE)
        if code in (124, 255):
            raise SystemExit("%s%s" % (out.strip()[-200:] or "no answer", ssh_key_hint(out)))
        _vast_prepare_report(iid, out)
        vast_package_preview(iid, launch_option(argv, "--preview-method"), restart_anyway=changed_packs(out))
        state = start_comfy(iid)
    except SystemExit as err:
        sys.exit("Could not reach instance %s over SSH: %s%s" % (iid, err, ssh_busy_hint(str(err))))
    if state == "notemplate":
        sys.exit(NOT_TEMPLATE)
    if state == "failed":
        sys.exit("ComfyUI could not be started on instance %s (see above)." % iid)
    proc = subprocess.Popen(package_tunnel_command(iid, port), stdin=subprocess.DEVNULL)
    print("Private tunnel to instance %s opening on port %d ..." % (iid, port), flush=True)
    if state == "started":
        print("ComfyUI is starting on the instance; this usually takes about a minute. Please wait.", flush=True)
    if state == "provisioning":
        print("The instance is still setting itself up (first start: installing and downloading). ComfyUI starts "
              "there by itself when that is done; this can take several minutes. Please wait.", flush=True)
    waited = 0
    for attempt in (1, 2):                    # 0.96.2: a second wait only after the one attention restart
        while proc.poll() is None and not comfy_answers(port):
            time.sleep(1)
            waited += 1
            if waited % 15 == 0:
                print("Still waiting for ComfyUI on the instance (%d s) ..." % waited, flush=True)
        if proc.poll() is not None:
            sys.exit("The tunnel stopped (ssh exit code %s). Is port %d already in use, for example by "
                     "SMACLE's own tunnel?" % (proc.returncode, port))
        if attempt == 2:
            break
        try:
            settled = settle_attention(iid, launch_option(argv, "--preview-method"))
        except (Exception, SystemExit):
            settled = "unknown"
        if settled != "restarted":
            break
        flush_wait = time.time() + 30         # the restart takes ComfyUI down first; wait until it is gone
        while comfy_answers(port) and time.time() < flush_wait:
            time.sleep(1)
    try:
        comfy_up_report(iid)                  # one line about the ComfyUI that is up (only logged)
    except (Exception, SystemExit):
        pass
    if before_ready:
        try:
            before_ready(iid, port)
        except (Exception, SystemExit) as err:
            print("Before connecting: %s (carrying on)." % err, flush=True)
    # The same words ComfyUI uses: the launcher waits for this line, then connects.
    print("%s: http://127.0.0.1:%d" % (READY_WORDS, port), flush=True)
    try:
        name, fell_back = attention_in_use(iid)
        print("[SMACLE] ComfyUI uses: %s (from ComfyUI's own log on the instance)."
              % (attention_text(name, fell_back) or "not known yet; its log does not say"), flush=True)
    except (Exception, SystemExit):
        print("[SMACLE] Which attention ComfyUI uses could not be read from its log.", flush=True)
    print("ComfyUI's log on the instance follows below (lines start with %s; shown here, not kept in "
          "terminal.txt)." % MARK_INSTANCE.strip(), flush=True)
    threading.Thread(target=follow_log, args=(iid,), daemon=True).start()
    threading.Thread(target=package_clean, args=(iid,), daemon=True).start()
    threading.Thread(target=cost_ticker, args=(iid,), daemon=True).start()
    threading.Thread(target=auto_identify, args=(iid,), daemon=True).start()
    try:
        proc.wait()
    except KeyboardInterrupt:
        end_process(proc)                     # 0.81.1: waited for, so the exit code below is known
    print("Tunnel closed (ssh exit code %s). ComfyUI keeps running on the instance." % proc.returncode, flush=True)
    return proc.returncode


def main(argv):
    if KEY_FILE.parent.is_dir():
        private_folder()                      # 0.81.1: also for installations made before
    if len(argv) < 2 or argv[1] == "ui":
        cmd_ui()   # double-clicking smacle.bat opens the screen
        return
    if argv[1].lower() in ("-tekk", "--tekk"):
        cmd_ui("/tekk")   # an easter egg
        return
    if argv[1] in ("-h", "--help", "help"):
        print("SMACLE version %s" % VERSION)
        print(__doc__)
        return
    if _is_package_launch(argv):
        run_package(argv[1:])
        return
    argv = list(argv)
    local_port = COMFY_PORT
    if "--port" in argv:
        i = argv.index("--port")
        if i + 1 >= len(argv) or not argv[i + 1].isdigit():
            sys.exit("--port needs a number, for example: smacle tunnel --port 8189")
        local_port = int(argv[i + 1])
        del argv[i:i + 2]
    cmd = argv[1]
    arg = argv[2] if len(argv) > 2 else None
    needs_id = {"stop": cmd_stop, "start": cmd_start, "destroy": cmd_destroy,
                "ssh-attach": cmd_ssh_attach,
                "tunnel": lambda i: cmd_tunnel(i, local_port),
                "clean-outputs": cmd_clean_outputs}
    if cmd in ("version", "--version", "-v"):
        print("SMACLE version %s" % VERSION)
    elif cmd == "status":
        cmd_status()
    elif cmd == "stop-all":
        cmd_stop_all()
    elif cmd == "volumes":
        cmd_volumes()
    elif cmd == "ssh-keys":
        cmd_ssh_keys()
    elif cmd == "billing":
        cmd_billing()
    elif cmd == "ssh-setup":
        cmd_ssh_setup()
    elif cmd == "shell":
        rest = argv[2:]
        if rest and rest[0].isdigit():
            instance_id, rest = rest[0], rest[1:]
        else:
            instance_id = pick_instance(cmd)
        cmd_shell(instance_id, " ".join(rest) if rest else None)
    elif cmd in needs_id:
        if arg is None:
            arg = pick_instance(cmd)
        elif not arg.isdigit():
            sys.exit("'%s' is not an instance number, for example: smacle %s 12345" % (arg, cmd))
        needs_id[cmd](arg)
    else:
        sys.exit("Unknown command '%s'. Type: smacle help" % cmd)


if __name__ == "__main__":
    start_log(sys.argv)
    try:
        main(sys.argv)
    except SystemExit as exit_:
        # Messages passed to sys.exit() are printed by Python after main()
        # returns; print them here so they also end up in the log.
        if exit_.code not in (None, 0) and not isinstance(exit_.code, int):
            print(exit_.code, file=sys.stderr)
            raise SystemExit(1)
        raise
