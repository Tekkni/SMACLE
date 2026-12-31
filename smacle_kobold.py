"""KoboldCpp next to ComfyUI on a SMACLE instance (1.0.0; shipped next to smacle.py and smacle_pages.py).

smacle.py calls attach(globals()) once, adds ACTIONS to its UI_ACTIONS, puts PAGE_HTML into the main screen and
GEN_HTML into Generate, and calls close_tunnel() and activity() from its own tunnel and automatic-stop code.
Everything else lives here.

On the instance everything lives in /workspace/kobold and KoboldCpp listens on 127.0.0.1:5001 only; this PC reaches
KoboldAI Lite through an SSH tunnel of its own (127.0.0.1:5001 on both sides), separate from the ComfyUI tunnel.

Read in the source, not run (LostRuins/koboldcpp, koboldcpp.py, commit bc74893ef2ea394273bdc0a43bb4368a85d13151,
6 December 2026):
- flags: --usecuda (line 15988), --model (15992), --contextsize (15995, default 16384 at line 78), --gpulayers (15996,
  default -1 = autofit), --host (15997), --port (16002, default 5001 at line 190), --quiet (16077: hides generation
  inputs and outputs in the terminal), --remotetunnel (16080) and --savedatafile (16082) are never used,
  --skiplauncher (16101).
- --preloadstory (16073): a "story json save file" that frontends such as KoboldAI Lite can fetch; read once at
  start-up into memory (lines 14923-14949: open(..., 'rb').read()) and served from memory at /api/extra/preloadstory
  (lines 8301-8305), so the file is not needed once KoboldCpp answers.
- activity: GET /api/extra/perf (lines 7973-8017) answers "queue" (requests waiting), "idle" (0 while a generation
  runs: modelbusy locked or a batch running, line 8012) and "idletime" (seconds since last_req_time, line 7991;
  last_req_time is set when a generation request is accepted, line 9039, and at start-up, line 250).
"""
import base64
import hashlib
import json
import re
import shlex
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

KOBOLD_DIR = "/workspace/kobold"
KOBOLD_BIN = KOBOLD_DIR + "/koboldcpp-linux-x64"
# KoboldCpp is pinned to one release and checked by its SHA256 on the instance after the download; a file that does
# not match is deleted and nothing is started. Release v1.126.2 (tag -> commit bc74893, the commit read above), asset
# koboldcpp-linux-x64: size and SHA256 from GitHub's release data, and checked on 18 December 2026 by downloading the
# asset and hashing it (not run). Moving to a newer release is a deliberate change: new URL, size and SHA256 together,
# tried on a real instance first.
KOBOLD_VERSION = "1.126.2"
KOBOLD_BIN_URL = "https://github.com/LostRuins/koboldcpp/releases/download/v%s/koboldcpp-linux-x64" % KOBOLD_VERSION
KOBOLD_BIN_SIZE = 668218528
KOBOLD_BIN_SHA256 = "13c5fc9bb3b389a1b6faf390a08c8c6eb7447e161b02b00161919dbfebdd654d"
KOBOLD_BIN_MARK = KOBOLD_BIN + ".sha256"  # holds the SHA256 once the program was checked; without it there is none
MODELS_DIR = KOBOLD_DIR + "/models"
KOBOLD_PORT = 5001                       # on the instance and on this PC
KOBOLD_LOG = KOBOLD_DIR + "/kobold.log"
KOBOLD_PID = KOBOLD_DIR + "/kobold.pid"
DL_LOG = KOBOLD_DIR + "/dl.log"
DL_EXIT = KOBOLD_DIR + "/dl.exit"
DL_PID = KOBOLD_DIR + "/dl.pid"
RUN_MARK = KOBOLD_BIN + " --model"       # how a running KoboldCpp looks in the process list
SPACE_MARGIN = 2 * 10**9                 # never fill the disk to the last byte (ComfyUI writes there too)
POLL = 4                                 # seconds between looks at the instance while starting
LOAD_LIMIT = 1800                        # seconds for loading a model before SMACLE gives up
DELETE_LIMIT = 100                       # seconds for deleting one file (a big one can take a moment on a slow disk)
TUNNEL_WAIT = 30                         # looks through a new tunnel, a second apart, before SMACLE gives up
ACTIVE_WINDOW = 120                      # a generation request this recent counts as a chat going on (auto-stop)
CONTEXT_SIZES = (2048, 4096, 8192, 12288, 16384, 32768)
DEFAULT_CONTEXT = 8192
URL_MAX = 600

# A story file (a KoboldAI Lite save, JSON) the user picks on this PC: only its path is kept in SMACLE's settings.
# For a start it goes to the instance over the lasting SSH connection (never on a command line), readable for its
# owner only; KoboldCpp gets --preloadstory and reads it once; once KoboldCpp answers the file is removed there.
# What is left on the instance is a mark with its SHA256 (no text), so a later start knows whether the KoboldCpp that
# runs there already has this story. Its text is never logged or shown: messages name the file and its size only.
STORY_KEY = "kobold_story_path"
STORY_MAX = 2 * 1024 * 1024
STORY_DIR = KOBOLD_DIR + "/story"
STORY_FILE = STORY_DIR + "/preload.json"
STORY_MARK = KOBOLD_DIR + "/story.sha256"

# File names and sizes checked on Hugging Face (the repositories' file lists), 14 December 2026.
_HF = "https://huggingface.co/%s/resolve/main/%s"
PRESETS = [
    {"key": "gemma4-12b-q4", "label": "Gemma 4 12B QAT Uncensored (HauhauCS, Balanced) - Q4_K_M",
     "repo": "HauhauCS/Gemma4-12B-QAT-Uncensored-HauhauCS-Balanced",
     "file": "Gemma4-12B-QAT-Uncensored-HauhauCS-Balanced-Q4_K_M.gguf", "size": 7381381760},
    {"key": "artemis-31b-q4", "label": "TheDrummer Artemis 31B v1.2 (bartowski) - Q4_K_M",
     "repo": "bartowski/TheDrummer_Artemis-31B-v1.2-GGUF",
     "file": "TheDrummer_Artemis-31B-v1.2-Q4_K_M.gguf", "size": 19517721024},
    {"key": "artemis-31b-q6", "label": "TheDrummer Artemis 31B v1.2 (bartowski) - Q6_K, for 48 GB cards",
     "repo": "bartowski/TheDrummer_Artemis-31B-v1.2-GGUF",
     "file": "TheDrummer_Artemis-31B-v1.2-Q6_K.gguf", "size": 26964040128},
    {"key": "josie-3-9b-q5", "label": "JOSIE 3 9B OSS (prithivMLmods) - Q5_K_M",
     "repo": "prithivMLmods/JOSIE-3-9B-OSS-GGUF",
     "file": "JOSIE-3-9B-OSS.Q5_K_M.gguf", "size": 6669288672},
]
for _p in PRESETS:
    _p["url"] = _HF % (_p["repo"], _p["file"])

_S = None                                 # smacle.py's globals (a live view: what it changes, this file sees)
_lock = threading.RLock()
BUSY = ("checking", "downloading", "loading", "tunnel")
_st = {"run": 0, "phase": "idle", "text": "", "instance": None, "label": None, "file": None, "ctx": DEFAULT_CONTEXT,
       "bin": None, "mod": None, "log": "", "proc": None}
_deleting = set()                         # 1.7.0: instances on which a model is being deleted (guarded by _lock)


def attach(smacle_globals):
    global _S
    _S = smacle_globals


def _say(text):
    print("[%s] KoboldCpp: %s" % (time.strftime("%H:%M:%S"), text), flush=True)


def _set(run, **values):
    """Change the state, but only for the start that is still current (a Stop or a new Start ends an older one)."""
    with _lock:
        if run is not None and run != _st["run"]:
            raise _Cancelled()
        _st.update(values)


class _Cancelled(Exception):
    pass


# ---- choosing a model ----
_URL_OK = re.compile(r"https://([A-Za-z0-9-]+\.)+[A-Za-z]{2,63}(:[0-9]{1,5})?/[A-Za-z0-9._~%/+-]*\.gguf")
_NAME_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,200}\.gguf")


def own_model(url):
    """A model from the user's own link: https, a host name, a path that ends in .gguf, nothing else (no query, no
    user name, no IP address). Returns (url, file name). 1.1.3: the ?download=true that Hugging Face's own download
    button adds is dropped, on huggingface.co only; what is left is checked like any other link."""
    url = (url or "").strip()
    bare, mark, rest = url.partition("?")
    if mark and rest == "download=true" and bare.startswith("https://huggingface.co/"):
        url = bare
    if not url:
        raise _S["UiError"]("Paste a link to a .gguf file first.")
    hf = urllib.parse.urlsplit(url)
    if hf.scheme == "https" and hf.netloc == "huggingface.co":
        segs = hf.path.split("/")             # ["", owner, repo, blob|resolve|tree|..., ref, file...]
        if len(segs) > 3 and segs[3] == "blob":
            segs[3] = "resolve"               # the web page of a file -> its download link
            url = urllib.parse.urlunsplit(hf._replace(path="/".join(segs)))
        elif len(segs) <= 3 or segs[3] != "resolve":
            raise _S["UiError"]("That Hugging Face link is not the file's download link. Use the link with "
                                "/resolve/ in it (the download button next to the file), ending in .gguf.")
    if len(url) > URL_MAX or not _URL_OK.fullmatch(url):
        raise _S["UiError"]("That link is not accepted. Use a direct https link that ends in .gguf (no ?... at the end, "
                            "no IP address, no spaces). On Hugging Face: the file's download link with /resolve/main/.")
    parts = urllib.parse.urlsplit(url)
    if parts.username or parts.password or parts.query or parts.fragment:
        raise _S["UiError"]("That link is not accepted: it must not contain a user name, password or ?... part.")
    if re.search(r"%(2f|5c|00)", parts.path, re.I):
        raise _S["UiError"]("That link is not accepted: it contains an encoded slash.")
    path = urllib.parse.unquote(parts.path)
    if "\\" in path or any(seg in ("..", ".") for seg in path.split("/")):
        raise _S["UiError"]("That link is not accepted: it contains '..'.")
    name = path.rsplit("/", 1)[-1]
    if not _NAME_OK.fullmatch(name) or _S["_safe_filename"](name, fallback="") != name:
        raise _S["UiError"]("The file name in that link is not accepted (letters, digits, . _ + - only, ending in .gguf).")
    return url, name


def _pick(body):
    key = str(body.get("model") or "")
    if key == "own":
        url, name = own_model(body.get("url"))
        return {"key": "own", "label": "a model from your own link", "url": url, "file": name, "size": 0}
    preset = next((p for p in PRESETS if p["key"] == key), None)
    if preset is None:
        raise _S["UiError"]("Choose a model first.")
    return dict(preset)


# ---- remembered own links: only on this PC, in SMACLE's own settings.json ----
# Stored under one key as [{"url": ..., "file": ...}, ...], newest first, at most SAVED_MAX, no duplicates. Only links
# that passed own_model() (so https, no query, /blob/ already turned into /resolve/); every entry is checked again
# with own_model() when read, and one that fails is left out. Never sent to the instance.
SAVED_KEY = "kobold_saved_links"
SAVED_MAX = 20


def _clean_saved(raw):
    out, seen = [], set()
    for entry in raw if isinstance(raw, list) else []:
        try:
            url, name = own_model(entry.get("url") if isinstance(entry, dict) else None)
        except Exception:
            continue
        if url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "file": name})
        if len(out) >= SAVED_MAX:
            break
    return out


def saved_links():
    """The remembered links; a missing or unreadable settings file means none."""
    try:
        return _clean_saved(_S["load_settings"]().get(SAVED_KEY))
    except Exception:
        return []


def remember_link(url, name):
    """Put an accepted own link at the top of the list (moved up when it was there already)."""
    with _S["changing_settings"]() as settings:
        kept = [e for e in _clean_saved(settings.get(SAVED_KEY)) if e["url"] != url]
        settings[SAVED_KEY] = ([{"url": url, "file": name}] + kept)[:SAVED_MAX]


def forget_link(url):
    """Remove one remembered link; True when it was there."""
    url = str(url or "").strip()
    with _S["changing_settings"]() as settings:
        kept = _clean_saved(settings.get(SAVED_KEY))
        left = [e for e in kept if e["url"] != url]
        settings[SAVED_KEY] = left
    return len(left) != len(kept)


# ---- a story file on this PC ----
def _story_clean_path(path):
    path = str(path or "").strip()
    if len(path) >= 2 and path[0] == path[-1] and path[0] in "\"'":     # Windows' "Copy as path" adds quotes
        path = path[1:-1].strip()
    return path


def _kb(n):
    return "%d KB" % max(1, round(n / 1024)) if n < 1024 * 1024 else "%.1f MB" % (n / 1048576)


def story_read(path):
    """The story file, checked on this PC: (bytes, file name, size). Every message names only the file and its size,
    never anything from inside it."""
    p = Path(_story_clean_path(path)).expanduser()
    name = p.name or "the story file"
    try:
        if not p.is_file():
            raise _S["UiError"]("The story file %s was not found on this PC. Check the path." % name)
        size = p.stat().st_size
        if size == 0:
            raise _S["UiError"]("The story file %s is empty." % name)
        if size > STORY_MAX:
            raise _S["UiError"]("The story file %s is too large (%s; at most %s)." % (name, _kb(size), _kb(STORY_MAX)))
        with open(p, "rb") as f:
            data = f.read(STORY_MAX + 1)
    except OSError:
        raise _S["UiError"]("The story file %s could not be read on this PC." % name)
    if len(data) > STORY_MAX:
        raise _S["UiError"]("The story file %s is too large (at most %s)." % (name, _kb(STORY_MAX)))
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]                       # a byte-order mark some editors add; JSON itself has none
    try:
        obj = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        obj = None
    if not isinstance(obj, dict):
        raise _S["UiError"]("The story file %s (%s) is not a JSON save: it must be a JSON file with { ... } around it, "
                            "as KoboldAI Lite saves one." % (name, _kb(len(data))))
    return data, name, len(data)


def story_path():
    try:
        return _story_clean_path(_S["load_settings"]().get(STORY_KEY)) or None
    except Exception:
        return None


def ui_story(body):
    """Use a story file (checked now, only its path is kept) or, with an empty path, use none."""
    path = _story_clean_path(body.get("path"))
    if not path:
        with _S["changing_settings"]() as settings:
            settings.pop(STORY_KEY, None)
        _say("no story file for the next start.")
        return "No story file: KoboldCpp starts without one."
    _data, name, size = story_read(path)
    with _S["changing_settings"]() as settings:
        settings[STORY_KEY] = str(Path(path).expanduser())
    _say("story file for the next start: %s (%s)." % (name, _kb(size)))
    return ("%s (%s) will be loaded into KoboldAI Lite at the next start of KoboldCpp. A KoboldCpp that runs now is "
            "started again for it." % (name, _kb(size)))


# ---- commands for the instance ----
def _q(text):
    return shlex.quote(text)


def status_cmd(fname=None):
    """One look at the instance; answers KB_... lines (read line by line, as SMACLE does)."""
    model = KOBOLD_DIR + "/models/" + fname if fname else None
    lines = [
        'sz() { if [ -f "$1" ]; then stat -c %s "$1"; else echo -; fi; }',
        # a .gguf that does not start with GGUF (an HTML page saved under its name) counts as missing, so a new
        # start downloads it again instead of loading it
        'gz() { if [ -f "$1" ] && [ "$(head -c 4 "$1" 2>/dev/null)" = GGUF ]; then stat -c %s "$1"; else echo -; fi; }',
        'echo "KB_FREE=$(df -PB1 /workspace 2>/dev/null | awk \'NR==2{print $4}\')"',
        # the program counts only once it was checked against KOBOLD_BIN_SHA256 (an older, unpinned one does not)
        'if [ "$(cat %s 2>/dev/null)" = %s ]; then echo "KB_BIN=$(sz %s)"; else echo KB_BIN=-; fi'
        % (_q(KOBOLD_BIN_MARK), _q(KOBOLD_BIN_SHA256), _q(KOBOLD_BIN)),
        'echo "KB_BINPART=$(sz %s)"' % _q(KOBOLD_BIN + ".part"),
    ]
    if model:
        lines += ['echo "KB_MOD=$(%s %s)"' % ("gz" if model.endswith(".gguf") else "sz", _q(model)), 'echo "KB_MODPART=$(sz %s)"' % _q(model + ".part")]
    lines += [
        'P=$(cat %s 2>/dev/null); if [ -n "$P" ] && kill -0 "$P" 2>/dev/null; then echo KB_DL=1; else echo KB_DL=0; fi'
        % _q(DL_PID),
        'echo "KB_DLEXIT=$(cat %s 2>/dev/null)"' % _q(DL_EXIT),
        'echo "KB_STORY=$(cat %s 2>/dev/null | head -c 64)"' % _q(STORY_MARK),
        'A=$(pgrep -af %s | head -n 1); if [ -n "$A" ]; then echo KB_RUN=1; echo "KB_ARGS=$A"; else echo KB_RUN=0; fi'
        % _S["_not_self"](RUN_MARK),
        'echo "KB_UP=$(curl -s -m 5 -o /dev/null -w "%%{http_code}" http://127.0.0.1:%d/api/extra/version 2>/dev/null)"'
        % KOBOLD_PORT,
        'printf "KB_PERF=%%s\\n" "$(curl -s -m 5 http://127.0.0.1:%d/api/extra/perf 2>/dev/null | head -c 4000 | tr -d \'\\r\\n\')"'
        % KOBOLD_PORT,
        "true",
    ]
    return "; ".join(lines)


def parse_status(out):
    st = {}
    for line in (out or "").splitlines():
        line = line.strip()
        if line.startswith("KB_") and "=" in line:
            key, _, value = line.partition("=")
            st.setdefault(key[3:].lower(), value)
    def num(key):
        value = st.get(key, "")
        return int(value) if value.isdigit() else None
    perf = None
    if st.get("perf", "").startswith("{"):
        try:
            perf = json.loads(st["perf"])
        except ValueError:
            perf = None
    return {"free": num("free"), "bin": num("bin"), "binpart": num("binpart"), "mod": num("mod"),
            "modpart": num("modpart"), "dl": st.get("dl") == "1", "dlexit": st.get("dlexit", ""),
            "run": st.get("run") == "1", "args": st.get("args", ""), "up": st.get("up") == "200",
            "story": st.get("story", "") if re.fullmatch(r"[0-9a-f]{64}", st.get("story", "")) else None,
            "perf": perf if isinstance(perf, dict) else None, "seen": "free" in st}


def download_cmd(model):
    """Starts the downloads detached (setsid/nohup, as SMACLE's own downloads), one after the other: the program,
    then the model. Each goes to <file>.part (curl -C - picks it up where it stopped) and is renamed when complete;
    a file that is already there under its own name is complete and is not downloaded again. The program is kept
    only when its SHA256 is KOBOLD_BIN_SHA256; otherwise it is deleted and the model is not fetched."""
    target = KOBOLD_DIR + "/models/" + model["file"]
    # ok(): a .gguf counts as complete only if it starts with the bytes GGUF (an HTML page saved under that name
    # does not); other files (the program) only need to be non-empty
    get = ('ok() { [ -s "$1" ] || return 1; case "$1" in *.gguf) [ "$(head -c 4 "$1" 2>/dev/null)" = GGUF ];; esac; }; '
           'get() { f="$2"; n="$3"; ok "$f" && return 0; rm -f "$f"; '
           'if [ "$n" -gt 0 ] && [ "$(stat -c %s "$f.part" 2>/dev/null || echo 0)" = "$n" ]; then mv -f "$f.part" "$f"; '
           'else curl -L --fail -sS --http1.1 --retry 8 --retry-all-errors --retry-delay 3 -C - -o "$f.part" "$1" '
           '&& mv -f "$f.part" "$f" || return 1; fi; '
           'ok "$f" && return 0; rm -f "$f"; '
           'echo "ERROR: the link did not lead to a real .gguf file (the download does not start with GGUF); '
           'it was deleted. Use the file\'s direct download link." >&2; return 1; }')
    # getbin(): the program, kept only with the pinned SHA256; the check leaves a mark (KOBOLD_BIN_MARK) so a later
    # start does not hash 0.7 GB again
    getbin = ('getbin() { u="$1"; f="$2"; n="$3"; h="$4"; m="$f.sha256"; '
              '[ -x "$f" ] && [ "$(cat "$m" 2>/dev/null)" = "$h" ] && return 0; rm -f "$f" "$m"; '
              'p=$(stat -c %%s "$f.part" 2>/dev/null || echo 0); [ "$p" -gt "$n" ] && rm -f "$f.part"; '
              'if [ "$p" != "$n" ]; then curl -L --fail -sS --http1.1 --retry 8 --retry-all-errors --retry-delay 3 '
              '-C - -o "$f.part" "$u" || return 1; fi; '
              'if echo "$h  $f.part" | sha256sum -c --status 2>/dev/null; then '
              'mv -f "$f.part" "$f" && chmod +x "$f" && echo "$h" > "$m"; '
              'else rm -f "$f.part"; echo "ERROR: the downloaded KoboldCpp program does not match its expected '
              'fingerprint (SHA256 of version %s); it was deleted and nothing was started. Try again later; if it '
              'keeps happening, the release on GitHub has changed and SMACLE needs an update." >&2; return 1; fi; }'
              % KOBOLD_VERSION)
    inner = ('%s; %s; { getbin %s %s %d %s && get %s %s %d; } > %s 2>&1; echo $? > %s; rm -f %s'
             % (get, getbin, _q(KOBOLD_BIN_URL), _q(KOBOLD_BIN), KOBOLD_BIN_SIZE, _q(KOBOLD_BIN_SHA256),
                _q(model["url"]), _q(target), int(model.get("size") or 0), _q(DL_LOG), _q(DL_EXIT), _q(DL_PID)))
    # separate commands, not "a && b &": that would put the whole list in a subshell, and $! would not be the
    # process group that Stop ends
    return ("mkdir -p %s; rm -f %s; setsid nohup bash -c %s > /dev/null 2>&1 < /dev/null & echo $! > %s; "
            "echo KB_STARTED" % (_q(KOBOLD_DIR + "/models"), _q(DL_EXIT), _q(inner), _q(DL_PID)))


def kobold_args(fname, ctx, story=False):
    args = [KOBOLD_BIN, "--model", KOBOLD_DIR + "/models/" + fname, "--usecuda", "--host", "127.0.0.1",
            "--port", str(KOBOLD_PORT), "--contextsize", str(int(ctx)), "--quiet", "--skiplauncher"]
    return args + ["--preloadstory", STORY_FILE] if story else args


def start_cmd(fname, ctx, story=False):
    # cd inside the started shell: the lasting SSH connection's own shell keeps its folder. Without a story, a story
    # file or mark from an earlier start is removed first.
    inner = "cd %s && exec %s" % (_q(KOBOLD_DIR), " ".join(_q(a) for a in kobold_args(fname, ctx, story)))
    clear = "" if story else "%s; " % story_clear_cmd()
    return ("%ssetsid nohup bash -c %s > %s 2>&1 < /dev/null & echo $! > %s; echo KB_STARTED"
            % (clear, _q(inner), _q(KOBOLD_LOG), _q(KOBOLD_PID)))


def story_put_cmd(data):
    """Writes the story file on the instance, for its owner only. The text travels base64-encoded inside the command,
    which run_remote sends over the lasting SSH connection's input (printf is a shell builtin there and here, so it is
    on no process's command line). Answers KB_STORY_OK <sha256 of what was written>."""
    tmp = STORY_FILE + ".tmp"
    return ("umask 077; mkdir -p %s && chmod 700 %s && printf %%s %s | base64 -d > %s && mv -f %s %s && "
            "echo \"KB_STORY_OK $(sha256sum %s | cut -c1-64)\"; rm -f %s"
            % (_q(STORY_DIR), _q(STORY_DIR), _q(base64.b64encode(data).decode("ascii")), _q(tmp), _q(tmp),
               _q(STORY_FILE), _q(STORY_FILE), _q(tmp)))


def story_gone_cmd():
    """After KoboldCpp has read the story (it answers): the file goes, the mark with its SHA256 stays."""
    return "rm -rf %s; echo KB_STORY_GONE" % _q(STORY_DIR)


def story_clear_cmd():
    """After a failed start: the file and its mark go, so a KoboldCpp that runs there after all is not taken for one that
    has read this story."""
    return "rm -rf %s; rm -f %s; echo KB_STORY_CLEARED" % (_q(STORY_DIR), _q(STORY_MARK))


def stop_cmd():
    """Stops KoboldCpp and its downloads (each started in a process group of its own); the program and the models
    stay, a story file and its mark go."""
    return ('for f in %s %s; do P=$(cat "$f" 2>/dev/null); [ -n "$P" ] && kill -- -"$P" 2>/dev/null; done; '
            'pkill -f %s 2>/dev/null; sleep 2; pkill -9 -f %s 2>/dev/null; rm -f %s %s; %s; echo KB_STOPPED'
            % (_q(DL_PID), _q(KOBOLD_PID), _S["_not_self"](RUN_MARK), _S["_not_self"](RUN_MARK), _q(KOBOLD_PID),
               _q(DL_PID), story_clear_cmd()))


# ---- 1.7.0: the models on the instance: looking and deleting ----
# Only files directly inside MODELS_DIR whose name a download of SMACLE's could have given them (the same check, plus
# .part for an unfinished one) are listed by name and can be deleted; anything else there is only counted. Both
# commands run in the bash of the lasting SSH connection.
def _model_name_ok(name):
    if not isinstance(name, str):
        return False
    base = name[:-5] if name.endswith(".part") else name
    return bool(_NAME_OK.fullmatch(base)) and _S["_safe_filename"](base, fallback="") == base


def _in_use_sh():
    """Shell lines that set DL (1: a download runs, also one another SMACLE window started), RC (pgrep's answer: 0
    found, 1 none, anything else: not known) and R (the command lines of every running KoboldCpp, on one line)."""
    return ('LC_ALL=C; D=%s; DL=0; P=$(cat %s 2>/dev/null); if [ -n "$P" ] && kill -0 "$P" 2>/dev/null; then DL=1; fi; '
            'R=$(pgrep -af %s 2>/dev/null); RC=$?; R="${R//$\'\\n\'/ } "; '
            'used() { case "$R" in *[/\\ =]"$1 "*) return 0;; esac; return 1; }'
            % (_q(MODELS_DIR), _q(DL_PID), _S["_not_self"](RUN_MARK)))


def _list_sh():
    """Shell lines (after _in_use_sh) that answer KB_F=<size> <run or -> <name> per model file, KB_OTHER=<number of
    other things in the folder; their names are not sent>, and KB_END last, so a cut-off answer is noticed."""
    return ('O=0; if [ -d "$D" ] && ! { [ -r "$D" ] && [ -x "$D" ]; }; then echo KB_DIR=unreadable; fi; '
            'for f in "$D"/* "$D"/.[!.]* "$D"/..?*; do [ -e "$f" ] || [ -L "$f" ] || continue; n="${f##*/}"; '
            'if [ -f "$f" ] && [ ! -L "$f" ] && [[ "$n" =~ ^[A-Za-z0-9][A-Za-z0-9._+-]{0,200}\\.gguf(\\.part)?$ ]]; then '
            'u=-; if used "$n"; then u=run; fi; echo "KB_F=$(stat -c %s "$f" 2>/dev/null || echo -) $u $n"; '
            'else O=$((O+1)); fi; done; echo "KB_DL=$DL"; echo "KB_OTHER=$O"; '
            'echo "KB_FREE=$(df -PB1 /workspace 2>/dev/null | awk \'NR==2{print $4}\')"; echo KB_END')


def models_cmd():
    return "%s; %s" % (_in_use_sh(), _list_sh())


def delete_cmd(name):
    """Looks whether the file is in use and deletes it, in one command, so nothing can change in between; answers
    KB_DEL=<word> after looking whether the file is really gone, then the list as models_cmd() does."""
    if not _model_name_ok(name):                       # ui_delete checked this already; a command is never built without
        raise _S["UiError"]("SMACLE does not delete a file with that name.")
    return ('%s; N=%s; F="$D/$N"; '
            'if [ "$DL" = 1 ]; then echo KB_DEL=download; '
            'elif [ "$RC" -gt 1 ]; then echo KB_DEL=unknown; '
            'elif used "$N"; then echo KB_DEL=running; '
            'elif [ -L "$F" ] || { [ -e "$F" ] && [ ! -f "$F" ]; }; then echo KB_DEL=notfile; '
            'elif [ ! -d "$D" ] || [ ! -e "$F" ]; then echo KB_DEL=missing; '
            'else S=$(stat -c %%s "$F" 2>/dev/null); rm -f -- "$F" > /dev/null 2>&1 < /dev/null; '
            'if [ -e "$F" ]; then echo KB_DEL=failed; else echo "KB_DELSIZE=$S"; echo KB_DEL=gone; fi; fi; %s'
            % (_in_use_sh(), _q(name), _list_sh()))


def parse_models(out):
    """The list of models_cmd() / delete_cmd(), or None when the answer is not complete. What the instance says is
    data: a name that is not one of SMACLE's own kind is counted with the others, never passed on."""
    files, other, odd, free, dl, end = [], None, 0, None, False, False
    for line in (out or "").splitlines():
        key, _, value = line.strip().partition("=")
        if key == "KB_F":
            size, _, rest = value.partition(" ")
            use, _, name = rest.partition(" ")
            if _model_name_ok(name):
                files.append({"name": name, "size": int(size) if re.fullmatch(r"[0-9]{1,18}", size) else None,
                              "part": name.endswith(".part"), "in_use": use == "run"})
            else:
                odd += 1
        elif key == "KB_DIR":
            return None
        elif key == "KB_DL":
            dl = value == "1"
        elif key == "KB_OTHER" and re.fullmatch(r"[0-9]{1,9}", value):
            other = int(value)
        elif key == "KB_FREE" and re.fullmatch(r"[0-9]{1,18}", value):
            free = int(value)
        elif key == "KB_END":
            end = True
    if not end or other is None:
        return None
    files.sort(key=lambda f: f["name"].lower())
    return {"files": files, "other": other + odd, "free": free, "downloading": dl}


def tail_cmd(path, lines=40):
    return "tail -n %d %s 2>/dev/null || echo '(no log)'" % (lines, _q(path))


def _remote(iid, command, timeout=60):
    try:
        return _S["run_remote"](iid, command, timeout=timeout)
    except SystemExit as err:
        return 255, str(err.code or "no answer")


def _look(run, iid, fname):
    code, out = _remote(iid, status_cmd(fname))
    st = parse_status(out)
    if not st["seen"]:
        raise RuntimeError("The instance did not answer over SSH (%s)." % (out.strip()[-160:] or "code %s" % code))
    return st


def _tail(iid, path):
    _code, out = _remote(iid, tail_cmd(path))
    return _S["_log_for_screen"](out)


# ---- the start, in the background ----
def _gb(n):
    return "%.1f GB" % ((n or 0) / 1e9)


def _worker(run, iid, model, ctx, story=None):
    try:
        _start(run, iid, model, ctx, story)
    except _Cancelled:
        return
    except (Exception, SystemExit) as err:          # never a silent end: the screen says what happened
        try:
            _set(run, phase="failed", text=str(err) or "Something went wrong.")
            _say("could not start on instance %s: %s" % (iid, err))
        except _Cancelled:
            pass


# Who put the story file that is on an instance: {instance: run}. An older start that is still ending may only remove
# its own file, never the one of a newer start; the lock keeps "is it still mine?" and the removal together with the
# putting of a new one.
_story_lock = threading.Lock()
_story_owner = {}


def _story_put(run, iid, story, sha):
    _set(run, phase="loading", text="Putting your story file on the instance…", bin=None, mod=None)
    with _story_lock:
        _set(run)                                       # stopped while waiting for the lock?
        _story_owner[iid] = run
        code, out = _remote(iid, story_put_cmd(story[0]) + "; " + "printf %%s %s > %s" % (_q(sha), _q(STORY_MARK)))
    if ("KB_STORY_OK " + sha) not in out:
        # the answer is not shown: it is about the story file, so only its name and size are named
        raise RuntimeError("The story file %s (%s) could not be put on the instance (code %s), so KoboldCpp "
                           "was not started." % (story[1], _kb(story[2]), code))
    _say("story file %s (%s) put on instance %s for the start." % (story[1], _kb(story[2]), iid))


def _story_off(run, iid, command, answer):
    """Remove the story file this run put on the instance (1.1.3). True when it is gone, or was not this run's (any more);
    False when the instance did not confirm it. Never raises: it must not hide why a start failed."""
    try:
        with _story_lock:
            if _story_owner.get(iid) != run:
                return True
            for _ in range(2):
                _code, out = _remote(iid, command, timeout=30)
                if answer in out:
                    _story_owner.pop(iid, None)
                    return True
    except Exception:
        pass
    _say("the story file could not be removed from instance %s (no answer); it may still be there. Stop KoboldCpp "
         "removes it when the instance answers again." % iid)
    return False


def _start(run, iid, model, ctx, story=None):
    """story: None, or (bytes, file name, size) from story_read()."""
    _set(run, phase="checking", text="Looking at the instance over SSH…")
    try:
        _S["check_template"](iid)
    except SystemExit as err:
        raise RuntimeError(str(err.code))
    st = _look(run, iid, model["file"])
    want = " ".join(kobold_args(model["file"], ctx, bool(story))[1:])
    sha = hashlib.sha256(story[0]).hexdigest() if story else None
    # used again only when its program is the pinned, checked one, and it has the same story (or none) as asked
    same_story = (st["story"] == sha and "--preloadstory" in st["args"]) if story else "--preloadstory" not in st["args"]
    if st["run"] and want in st["args"] and st["up"] and st["bin"] is not None and same_story:
        _say("already running on instance %s with this model; opening the tunnel." % iid)
        if story:                               # 1.1.3: a removal that failed at an earlier start is made up for here
            with _story_lock:
                _set(run)
                _story_owner[iid] = run
            _story_off(run, iid, story_gone_cmd(), "KB_STORY_GONE")
    else:
        if st["run"] or st["dl"]:
            _set(run, text="Stopping the KoboldCpp that runs there now…")
            _remote(iid, stop_cmd())
            st = _look(run, iid, model["file"])
        if st["bin"] is None or st["mod"] is None:
            _download(run, iid, model, st)
        try:
            if story:
                _story_put(run, iid, story, sha)
            _load(run, iid, model, ctx, story)
        except BaseException as err:
            # 1.1.3: however the start ended (not started, no answer, stopped while loading, cancelled), the story file
            # does not stay there. Before the screen says "failed", so no new start can have put its own file meanwhile;
            # after a Stop it can, and then _story_off leaves that one alone.
            if story and not _story_off(run, iid, story_clear_cmd(), "KB_STORY_CLEARED") and isinstance(err, RuntimeError):
                raise RuntimeError("%s The story file could not be removed from the instance (no answer): it may still "
                                   "be there. Press Stop KoboldCpp when the instance answers again; that removes it."
                                   % err) from err
            raise
    _open_tunnel(run, iid)


def _load(run, iid, model, ctx, story):
    """Start KoboldCpp on the instance and wait until it answers there."""
    _set(run, phase="loading", text="Starting KoboldCpp and loading the model into the GPU…", bin=None, mod=None)
    _say("starting on instance %s (context size %d%s)." % (iid, ctx, ", with the story file" if story else ""))
    code, out = _remote(iid, start_cmd(model["file"], ctx, bool(story)))
    if "KB_STARTED" not in out:
        raise RuntimeError("The instance did not start KoboldCpp (%s)." % (out.strip()[-160:] or "code %s" % code))
    began, misses = time.time(), 0
    while True:
        time.sleep(POLL)
        _set(run)                                   # stopped meanwhile?
        try:
            st = _look(run, iid, model["file"])
            misses = 0
        except RuntimeError:
            misses += 1
            if misses >= 5:
                raise
            continue
        if st["up"]:
            if story:                               # read into its memory at start-up: the file is not needed now
                _story_off(run, iid, story_gone_cmd(), "KB_STORY_GONE")
            return
        if not st["run"]:
            log = _tail(iid, KOBOLD_LOG)
            _set(run, log=log)
            raise RuntimeError("KoboldCpp stopped while loading the model. The last lines of its log are below.")
        waited = int(time.time() - began)
        _set(run, text="Loading the model into the GPU… (%d s; a large model can take a few minutes)" % waited)
        if waited > LOAD_LIMIT:
            log = _tail(iid, KOBOLD_LOG)
            _remote(iid, stop_cmd())
            _set(run, log=log)
            raise RuntimeError("KoboldCpp did not finish loading within %d minutes, so it was stopped. "
                               "The last lines of its log are below." % (LOAD_LIMIT // 60))


def _download(run, iid, model, st):
    need_bin = 0
    bin_total = 0
    if st["bin"] is None:
        bin_total = KOBOLD_BIN_SIZE
        need_bin = max(0, bin_total - (st["binpart"] or 0))
    mod_total = model.get("size") or 0
    if st["mod"] is None and not mod_total:
        try:
            mod_total = _S["_head_size"](model["url"])[0]
        except _S["UiError"] as err:
            raise RuntimeError("The model link does not work: %s" % err)
        model["size"] = mod_total
    need_mod = max(0, mod_total - (st["modpart"] or 0)) if st["mod"] is None else 0
    need = need_bin + need_mod
    if st["free"] is None:
        raise RuntimeError("Could not read the free disk space on the instance, so nothing was downloaded.")
    if st["mod"] is None and not mod_total:
        raise RuntimeError("The size of the model could not be asked, so SMACLE cannot check the free disk space. "
                           "Nothing was downloaded.")
    if need + SPACE_MARGIN > st["free"]:
        raise RuntimeError("Not enough free disk space on the instance: about %s is needed (plus %s spare), %s is free. "
                           "Choose a smaller model, or rent an instance with a larger disk."
                           % (_gb(need), _gb(SPACE_MARGIN), _gb(st["free"])))
    _set(run, phase="downloading", text="Downloading to the instance…", bin=[st["binpart"] or 0, bin_total],
         mod=[st["modpart"] or 0, mod_total], log="")
    _say("downloading to instance %s: %s for the program and the model." % (iid, _gb(need)))
    code, out = _remote(iid, download_cmd(model))
    if "KB_STARTED" not in out:
        raise RuntimeError("The instance did not start the download (%s)." % (out.strip()[-160:] or "code %s" % code))
    misses = 0
    while True:
        time.sleep(POLL)
        _set(run)
        try:
            st = _look(run, iid, model["file"])
            misses = 0
        except RuntimeError:
            misses += 1                       # SSH can be slow for a moment; the download goes on meanwhile
            if misses >= 15:
                raise
            continue
        b = [bin_total, bin_total] if st["bin"] is not None else [st["binpart"] or 0, bin_total]
        m = [mod_total, mod_total] if st["mod"] is not None else [st["modpart"] or 0, mod_total]
        _set(run, bin=b, mod=m, text="Downloading to the instance…")
        if st["dl"]:
            continue
        if st["dlexit"] == "0" and st["bin"] is not None and st["mod"] is not None:
            _say("download on instance %s complete." % iid)
            return
        log = _tail(iid, DL_LOG)
        _set(run, log=log)
        raise RuntimeError("The download stopped (exit code %s); the last lines of its log (dl.log) are below "
                           "and say why." % (st["dlexit"] or "unknown"))


def _answers_here():
    try:
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never via a proxy
        with direct.open("http://127.0.0.1:%d/api/extra/version" % KOBOLD_PORT, timeout=3) as resp:
            return resp.status == 200
    except Exception:
        return False


def _open_tunnel(run, iid):
    _set(run, phase="tunnel", text="Opening the private tunnel to KoboldCpp…")
    close_tunnel(cancel=False)
    try:
        options, target = _S["guarded"](_S["ssh_target"], iid)
    except _S["UiError"] as err:
        raise RuntimeError(str(err))
    # 127.0.0.1 on both sides, as SMACLE's ComfyUI tunnel: never wider than this PC
    cmd = ["ssh"] + options + ["-N", "-L", "127.0.0.1:%d:127.0.0.1:%d" % (KOBOLD_PORT, KOBOLD_PORT),
                               "-o", "ExitOnForwardFailure=yes", "-o", "BatchMode=yes", "-o", "LogLevel=QUIET", target]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL)
    with _lock:
        if run != _st["run"]:
            _S["end_process"](proc)
            raise _Cancelled()
        _st["proc"] = proc
    try:
        _wait_tunnel(run, iid, proc)
    except BaseException:
        # 1.1.3: a tunnel that did not get through is ended, or its ssh would keep port 5001 on this PC taken
        with _lock:
            if _st["proc"] is proc:
                _st["proc"] = None
        _S["end_process"](proc)
        raise


def _wait_tunnel(run, iid, proc):
    time.sleep(1.5)
    for _ in range(TUNNEL_WAIT):
        if proc.poll() is not None:
            raise RuntimeError("The tunnel to KoboldCpp could not open. Is port %d on this PC already in use (a "
                               "KoboldCpp on this PC, for example)? Close that, then press Start KoboldCpp again; "
                               "KoboldCpp keeps running on the instance meanwhile." % KOBOLD_PORT)
        if _answers_here():
            _set(run, phase="ready", text="KoboldCpp is ready.", log="")
            _say("ready on instance %s; tunnel open on port %d." % (iid, KOBOLD_PORT))
            return
        time.sleep(1)
        _set(run)
    # no number of seconds: each of the TUNNEL_WAIT looks can itself take a few seconds when nothing answers
    raise RuntimeError("KoboldCpp did not answer through the tunnel in time, so SMACLE closed the tunnel again. Press "
                       "Start KoboldCpp to try once more; if KoboldCpp still runs on the instance, it is not loaded "
                       "again.")


# ---- hooks for smacle.py ----
def close_tunnel(instance_id=None, cancel=True):
    """Close the KoboldCpp tunnel: always (instance_id None: Stop, SMACLE closing), or only when it goes to this
    instance (that instance is being stopped or deleted). cancel=True also ends a start that is still going on."""
    with _lock:
        if instance_id is not None and str(_st["instance"]) != str(instance_id):
            return
        proc = _st["proc"]
        _st["proc"] = None
        if cancel:
            _st["run"] += 1
            if _st["phase"] in BUSY + ("ready",):
                _st.update(phase="idle", text="The tunnel to KoboldCpp is closed.", bin=None, mod=None)
    if proc is not None and proc.poll() is None:
        _S["end_process"](proc)
        _say("tunnel closed.")


def activity(instance_id):
    """For SMACLE's automatic stop, asked only when ComfyUI is idle. True: a KoboldCpp download runs, or a
    generation runs or waits, or a generation request came in during the last ACTIVE_WINDOW seconds. False:
    no KoboldCpp there, or it has been idle longer than that (an idle KoboldCpp does not keep the instance alive).
    None: KoboldCpp runs but its state cannot be read (still loading, or no answer): never stop on a guess."""
    iid = str(instance_id)
    with _lock:
        if str(_st["instance"]) == iid and _st["phase"] in ("downloading", "loading"):
            return True
    code, out = _remote(iid, status_cmd(), timeout=60)
    st = parse_status(out)
    if code != 0 or not st["seen"]:
        return None
    if st["dl"]:
        return True
    if not st["run"]:
        return False
    perf = st["perf"]
    if perf is None:
        return None
    if perf.get("idle") == 0 or (isinstance(perf.get("queue"), (int, float)) and perf["queue"] > 0):
        return True
    idle_for = perf.get("idletime")
    if not isinstance(idle_for, (int, float)):
        return None
    return idle_for < ACTIVE_WINDOW


def ui_start(body):
    iid = str(body.get("id") or "").strip()
    if not iid.isdigit():
        raise _S["UiError"]("Choose a running instance first.")
    model = _pick(body)
    try:
        ctx = int(body.get("ctx") or DEFAULT_CONTEXT)
    except (TypeError, ValueError):
        ctx = 0
    if ctx not in CONTEXT_SIZES:
        raise _S["UiError"]("Choose one of the context sizes in the list.")
    path = story_path()
    story = story_read(path) if path else None        # checked on this PC before anything starts
    with _lock:
        if _st["phase"] in BUSY:
            raise _S["UiError"]("KoboldCpp is already starting. Wait, or press Stop KoboldCpp first.")
        old = _st["instance"]
    if old is not None and str(old) != iid:
        close_tunnel()                    # one KoboldCpp tunnel at a time (one port on this PC)
    with _lock:
        if iid in _deleting:              # 1.7.0: a start must not count on a file that is just being deleted
            raise _S["UiError"]("SMACLE is deleting a model on instance %s right now. Press Start KoboldCpp again when "
                                "that is done." % iid)
        _st["run"] += 1
        run = _st["run"]
        _st.update(phase="checking", text="Starting…", instance=iid, label=model["label"], file=model["file"],
                   ctx=ctx, bin=None, mod=None, log="")
    # the link itself is not logged (it was typed by the user); presets are named
    _say("start asked for instance %s with %s." % (iid, model["label"]))
    if model["key"] == "own":                 # accepted (own_model passed): remember it on this PC
        try:
            remember_link(model["url"], model["file"])
        except Exception as err:              # never blocks the start; the link itself is not printed
            _say("could not remember the link on this PC (%s)." % type(err).__name__)
    threading.Thread(target=_worker, args=(run, iid, model, ctx, story), daemon=True).start()
    return "KoboldCpp is being started on instance %s. Follow the progress in the KoboldCpp section." % iid


def ui_stop(body):
    with _lock:
        iid = str(body.get("id") or _st["instance"] or "").strip()
    if not iid.isdigit():
        close_tunnel()
        raise _S["UiError"]("Choose the instance first.")
    close_tunnel(iid)                     # 1.1.3: only when it goes to this instance; one to another instance stays open
    with _lock:
        run, mine = _st["run"], str(_st["instance"]) == iid
    code, out = _remote(iid, stop_cmd())
    with _lock:
        if mine and run == _st["run"]:    # the text is about this instance, and no new start began meanwhile
            _st.update(phase="idle", bin=None, mod=None, log="")
            if "KB_STOPPED" in out:
                _st["text"] = "KoboldCpp stopped on instance %s. Its files stay there for a next start." % iid
            else:
                _st["text"] = "The tunnel is closed, but the instance did not confirm that KoboldCpp stopped."
    _say("stop on instance %s: %s" % (iid, "done" if "KB_STOPPED" in out else "no confirmation"))
    if "KB_STOPPED" not in out:
        raise _S["UiError"]("Its tunnel is closed, but instance %s did not answer the stop (%s). Try again in a moment."
                            % (iid, out.strip()[-120:] or "code %s" % code))
    return "KoboldCpp stopped on instance %s." % iid


def ui_forget(body):
    if not forget_link(body.get("url")):
        raise _S["UiError"]("That link was not in the list of saved links (any more).")
    return "The link was forgotten on this PC."


def _size(n):
    """A file size as the card shows it (kbSize in the section's script does the same)."""
    if n is None:
        return "size unknown"
    return "%.1f MB" % (n / 1e6) if n < 1e8 else "%.*f GB" % (1 if n >= 1e10 else 2, n / 1e9)


def _with_links(iid, found):
    """The list for the screen; "link": this PC still has the link a next Start needs to download the file again."""
    known = {p["file"] for p in PRESETS} | {e["file"] for e in saved_links()}
    for f in found["files"]:
        f["link"] = (f["name"][:-5] if f["part"] else f["name"]) in known
    return dict(found, instance=iid)


def _no_answer(code):
    return "no answer in time" if code == 124 else "code %s" % code


def _not_now(why):
    """A delete refused on this PC: the instance was not asked, so the list on the screen may stay ("same")."""
    return {"ok": False, "said": why, "list": None, "same": True}


def ui_models(body):
    """1.7.0: the models on the chosen instance, looked at only when the user asks."""
    iid = str(body.get("id") or "").strip()
    if not re.fullmatch(r"[0-9]{1,20}", iid):
        raise _S["UiError"]("Choose a running instance first.")
    code, out = _remote(iid, models_cmd())
    found = parse_models(out)
    if found is None:
        raise _S["UiError"]("The list of models on instance %s could not be read (%s). Try again in a moment."
                            % (iid, _no_answer(code)))
    return _with_links(iid, found)


def ui_delete(body):
    """1.7.0: delete one model file on the instance, on the user's click only. "Deleted" is said only when the instance
    looked and the file was gone. Answers {"ok", "said", "list", "same"}; no usable answer is an error that says so."""
    iid, name = str(body.get("id") or "").strip(), body.get("name")
    if not re.fullmatch(r"[0-9]{1,20}", iid):
        raise _S["UiError"]("Choose a running instance first.")
    if not _model_name_ok(name):
        raise _S["UiError"]("SMACLE does not delete a file with that name.")
    with _lock:
        if iid in _deleting:
            return _not_now("SMACLE is already deleting a model on instance %s. Wait until that is done." % iid)
        if _st["phase"] in BUSY and str(_st["instance"]) == iid:
            return _not_now("%s was not deleted: KoboldCpp is being started on instance %s. Wait until it is ready, or "
                            "press Stop KoboldCpp first." % (name, iid))
        _deleting.add(iid)
    try:
        code, out = _remote(iid, delete_cmd(name), timeout=DELETE_LIMIT)
    finally:
        with _lock:
            _deleting.discard(iid)
    answers = re.findall(r"^KB_DEL=([a-z]+)\s*$", out or "", re.M)
    answer = answers[0] if len(answers) == 1 else ""
    size = re.search(r"^KB_DELSIZE=([0-9]{1,18})\s*$", out or "", re.M)
    said = {
        "gone": "Deleted %s (%s) from instance %s." % (name, _size(int(size.group(1)) if size else None), iid),
        "missing": "%s is not on instance %s (any more), so there was nothing to delete." % (name, iid),
        "running": "%s was not deleted: the KoboldCpp that runs on instance %s uses it. Press Stop KoboldCpp first, then "
                   "delete it." % (name, iid),
        "download": "%s was not deleted: a download for KoboldCpp is still running on instance %s. Wait until it is done, "
                    "or press Stop KoboldCpp first." % (name, iid),
        "unknown": "%s was not deleted: SMACLE could not check on instance %s whether KoboldCpp uses it." % (name, iid),
        "notfile": "%s was not deleted: on instance %s it is a folder or a link, not a file SMACLE downloaded." % (name, iid),
        "failed": "%s could not be deleted: it is still on instance %s." % (name, iid),
    }.get(answer)
    if said is None:
        _say("deleting %s on instance %s: not confirmed (%s)." % (name, iid, _no_answer(code)))
        raise _S["UiError"]("Instance %s did not confirm that %s was deleted (%s). It may be gone or still be there. "
                            "Press Show downloaded models to look." % (iid, name, _no_answer(code)))
    _say(said[0].lower() + said[1:] if answer == "gone" else said)
    if answer == "gone":
        with _lock:                       # "Its files stay there for a next start" is no longer true
            if _st["phase"] == "idle" and str(_st["instance"]) == iid:
                _st["text"] = ""
    found = parse_models(out)
    return {"ok": answer == "gone", "said": said, "list": _with_links(iid, found) if found else None,
            "same": False}


def ui_state(_body=None):
    with _lock:
        proc = _st["proc"]
        if _st["phase"] == "ready" and (proc is None or proc.poll() is not None):
            _st.update(phase="idle", proc=None, text="The tunnel to KoboldCpp closed. Press Start KoboldCpp to open "
                       "it again; if KoboldCpp still runs there, it is not loaded again.")
        out = {k: v for k, v in _st.items() if k not in ("proc", "run")}
    out.update(url="http://127.0.0.1:%d" % KOBOLD_PORT, busy=out["phase"] in BUSY,
               presets=[{"key": p["key"], "label": p["label"], "size": _gb(p["size"])} for p in PRESETS],
               contexts=list(CONTEXT_SIZES), default_ctx=DEFAULT_CONTEXT, saved=saved_links(),
               story_path=story_path() or "")
    return out


ACTIONS = {
    "kobold-start": ui_start,
    "kobold-stop": ui_stop,
    "kobold-state": ui_state,
    "kobold-forget": ui_forget,
    "kobold-story": ui_story,
    "kobold-models": ui_models,
    "kobold-delete": ui_delete,
}


# ---- the main screen's section (moved under "Your instances" by its own script) ----
PAGE_HTML = r"""
<section class="card" id="kobold">
  <h2>KoboldCpp: chat with a language model</h2>
  <p class="muted" style="margin:0 0 10px">Runs KoboldCpp on a running instance, next to ComfyUI, and opens its chat page
    (KoboldAI Lite) on this PC through a private tunnel. The first start downloads KoboldCpp and the model to the
    instance; that can take a while. KoboldCpp and ComfyUI share the GPU's memory.</p>
  <div class="row"><span style="min-width:110px">Instance</span><select id="kb-inst" class="grow" onchange="kbPicked = true" oninput="kbFilesCheck()"></select></div>
  <div class="row" style="margin-top:6px"><span style="min-width:110px">Model</span><div class="row grow" style="min-width:0">
    <select id="kb-model" style="flex:1 1 140px; min-width:0" onchange="kbOwnRow()"></select>
    <button id="kb-forget" style="display:none" onclick="kbForget()" title="Remove this saved link from the list on this PC">Forget this link</button>
    <a id="kb-visit" style="display:none" target="_blank" rel="noopener noreferrer"
      title="Open this model's page on Hugging Face in a new tab. Nothing is downloaded."><button>Visit this link</button></a></div></div>
  <div id="kb-own" style="display:none; margin-top:6px">
    <input type="text" id="kb-url" placeholder="https://huggingface.co/.../resolve/main/model.gguf" autocomplete="off"
      spellcheck="false" maxlength="600">
    <div class="muted">A direct https link to one .gguf file, downloadable without signing in (no tokens are used).</div>
  </div>
  <div class="row" style="margin-top:6px"><span style="min-width:110px">Story file</span>
    <input type="text" id="kb-story" class="grow" placeholder="Optional: a KoboldAI Lite save (.json) on this PC"
      autocomplete="off" spellcheck="false" maxlength="1000">
    <button onclick="kbStory(true)">Use</button> <button onclick="kbStory(false)">Clear</button></div>
  <div class="muted" style="margin-left:116px">Optional: the full path of a saved story or character (.json, at most
    2 MB). KoboldAI Lite gets it when KoboldCpp starts. It goes to the instance only for that start and is removed
    there once KoboldCpp has read it; SMACLE keeps only the path, on this PC.</div>
  <div class="row" style="margin-top:6px"><span style="min-width:110px">Context size</span><select id="kb-ctx"></select>
    <span class="muted">tokens KoboldCpp remembers; more needs more GPU memory</span></div>
  <div class="row" style="margin-top:10px">
    <button class="primary" id="kb-start" onclick="kbStart()">Start KoboldCpp</button>
    <button id="kb-stop" onclick="kbStop()">Stop KoboldCpp</button>
    <span id="kb-open"></span>
  </div>
  <div id="kb-status" style="margin-top:8px"></div>
  <div id="kb-bars"></div>
  <div class="row" style="margin-top:12px"><button id="kb-look" onclick="kbLook()">Show downloaded models</button>
    <span class="muted">See which language models are on this instance and how big they are, and delete the ones you no
    longer need.</span></div>
  <div id="kb-files"></div>
  <pre id="kb-log" style="display:none; max-height:260px; overflow:auto; font-size:12px; white-space:pre-wrap"></pre>
</section>
<script>
(function () {
  const sec = document.getElementById("kobold"), models = document.getElementById("models");
  if (sec && models) models.parentNode.insertBefore(sec, models);
})();
let kbPicked = false;      // 1.1.3: the user chose an instance in the list; until then it follows the one in use
let kbS = null, kbT = null, kbFilled = false, kbSavedSig = null;
async function kbCall(name, body) {
  const r = await fetch("/api/" + name, { method: "POST",
    headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body || {}) });
  const j = await r.json();
  if (!j.ok) throw new Error(j.error);
  return j.result;
}
function kbPage(url) {
  // the model's page of a saved Hugging Face link; "" for any other site, where the link itself would start the download
  const m = /^https:\/\/huggingface\.co\/([A-Za-z0-9._-]+)\/([A-Za-z0-9._-]+)\/resolve\//.exec(url);
  if (!m || [m[1], m[2]].some(p => p === "." || p === "..")) return "";
  return "https://huggingface.co/" + m[1] + "/" + m[2];
}
function kbOwnRow() {
  const v = document.getElementById("kb-model").value;
  document.getElementById("kb-own").style.display = v === "own" ? "block" : "none";
  document.getElementById("kb-forget").style.display = v.startsWith("saved:") ? "" : "none";
  const visit = document.getElementById("kb-visit"), page = v.startsWith("saved:") ? kbPage(v.slice(6)) : "";
  if (page) visit.href = page; else visit.removeAttribute("href");
  visit.style.display = page ? "" : "none";
}
function kbModels(s) {
  // saved links: value "saved:" + the link; labelled with the file name, the link as a tooltip
  const saved = Array.isArray(s.saved) ? s.saved : [];
  const sig = JSON.stringify(saved);
  if (sig === kbSavedSig) return;
  kbSavedSig = sig;
  const sel = document.getElementById("kb-model"), keep = sel.value;
  sel.innerHTML = s.presets.map(p => '<option value="' + esc(p.key) + '">' +
    esc(p.label) + " (" + esc(p.size) + ")</option>").join("") +
    (saved.length ? '<optgroup label="Your saved links">' + saved.map(e => '<option value="' + esc("saved:" + e.url) +
      '" title="' + esc(e.url) + '">' + esc(e.file) + "</option>").join("") + "</optgroup>" : "") +
    '<option value="own">Your own link to a .gguf file…</option>';
  if (keep && Array.from(sel.options).some(o => o.value === keep)) sel.value = keep;
  kbOwnRow();
}
function kbFill(s) {
  kbModels(s);
  if (kbFilled) return;
  kbFilled = true;
  document.getElementById("kb-ctx").innerHTML = s.contexts.map(c => '<option value="' + esc(c) + '"' +
    (c === s.default_ctx ? " selected" : "") + ">" + esc(c) + "</option>").join("");
  document.getElementById("kb-story").value = s.story_path || "";
  kbOwnRow();
}
async function kbStory(use) {
  const box = document.getElementById("kb-story");
  if (!use) box.value = "";
  try { await act("kobold-story", { path: use ? box.value : "" }); } catch (e) { /* act() said why */ }
}
async function kbForget() {
  const v = document.getElementById("kb-model").value;
  if (!v.startsWith("saved:")) return;
  if (!confirm("Forget this saved link on this PC? Files already downloaded to an instance stay there; " +
               "Show downloaded models lets you delete those.")) return;
  try { await act("kobold-forget", { url: v.slice(6) }); } catch (e) { /* act() said why */ }
  document.getElementById("kb-model").selectedIndex = 0;
  kbSavedSig = null;
  kbPoll();
}
function kbInstances(rows) {
  const s = document.getElementById("kb-inst"); if (!s) return;
  const keep = s.value;
  const run = rows.filter(i => i.running && i.ssh);
  s.innerHTML = run.length ? run.map(i => '<option value="' + esc(i.id) + '">' + esc(i.gpu) + " &middot; instance " +
    esc(i.id) + (i.label ? " &middot; " + esc(i.label) : "") + "</option>").join("")
    : '<option value="">No running instance with SSH</option>';
  if (keep && run.some(i => String(i.id) === keep)) s.value = keep;
  else kbPicked = false;                       // the chosen one is no longer there
  kbFollow();
}
function kbFollow() {
  const s = document.getElementById("kb-inst"), used = kbS && kbS.instance ? String(kbS.instance) : "";
  if (s && !kbPicked && used && Array.from(s.options).some(o => o.value === used)) s.value = used;
  kbFilesCheck();
}
// 1.7.0: the models on the chosen instance, looked at on a click only (and by the instance itself after a delete).
// What the instance says goes into the page as text, never as HTML.
let kbFiles = null, kbFilesAsk = 0, kbFilesBusy = false;
function kbSize(n) { return n === null || n === undefined ? "size unknown" : n < 1e8 ? (n / 1e6).toFixed(1) + " MB" : kbGb(n); }
function kbFilesCheck() {
  // another instance is chosen: its list is not this one
  if (kbFiles && document.getElementById("kb-inst").value !== kbFiles.instance) { kbFiles = null; kbFilesDraw(); }
}
function kbFilesDraw(note) {
  const box = document.getElementById("kb-files"), l = kbFiles;
  const add = (to, tag, text, cls) => { const e = document.createElement(tag); e.textContent = text || "";
    if (cls) e.className = cls; to.appendChild(e); return e; };
  box.textContent = "";
  document.getElementById("kb-look").disabled = kbFilesBusy;
  if (note) add(box, "div", note).style.marginTop = "6px";
  if (!l) return;
  const free = l.free === null ? "The free disk space could not be read." : "Free disk space there: " + kbSize(l.free) + ".";
  const total = l.files.reduce((n, f) => n + (f.size || 0), 0);
  add(box, "div", (l.files.length ? "On instance " + l.instance + " at " + l.at + ": " + l.files.length +
    (l.files.length === 1 ? " file, " : " files, ") + kbSize(total) + ". " :
    "No downloaded models on instance " + l.instance + " (looked at " + l.at + "). ") + free, "muted").style.marginTop = "6px";
  if (l.downloading) add(box, "div", "A download is running there. Until it is done or stopped nothing can be deleted; look again then.", "warn");
  for (const f of l.files) {
    const row = add(box, "div", "", "row"); row.style.marginTop = "6px";
    const text = add(row, "span", "", "grow"); text.style.overflowWrap = "anywhere"; text.style.minWidth = "0";
    add(text, "span", f.name);
    add(text, "span", " " + kbSize(f.size) + (f.part ? ", unfinished download" : "") +
      (f.in_use ? ", in use: press Stop KoboldCpp, then look again" : ""), "muted");
    const b = add(row, "button", "Delete on instance", "danger");
    b.disabled = kbFilesBusy || f.in_use || l.downloading;
    b.onclick = () => kbDelete(f);
  }
  if (l.other) add(box, "div", (l.other === 1 ? "There is 1 other item" : "There are " + l.other + " other items") +
    " in this folder (/workspace/kobold/models) with a name SMACLE does not use for its downloads, or not an ordinary " +
    "file. SMACLE leaves " + (l.other === 1 ? "it" : "them") + " alone.", "muted");
  if (l.files.length) add(box, "div", "The KoboldCpp program itself is not in this list and stays.", "muted");
}
function kbFilesSet(list) {
  if (list) list.at = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  kbFiles = list && document.getElementById("kb-inst").value === list.instance ? list : null;
}
async function kbLook() {
  const id = document.getElementById("kb-inst").value;
  if (!id) { say("Choose a running instance first.", "bad"); return; }
  if (kbFilesBusy) return;
  const ask = ++kbFilesAsk;
  kbFiles = null; kbFilesBusy = true; kbFilesDraw("Looking at instance " + id + "…");
  let list = null, note = "";
  try { list = await act("kobold-models", { id }); } catch (e) { note = e.message; }
  if (ask !== kbFilesAsk) return;
  kbFilesBusy = false; kbFilesSet(list); kbFilesDraw(note);
}
async function kbDelete(f) {
  if (kbFilesBusy || !kbFiles) return;
  const id = kbFiles.instance;
  if (!confirm("Delete " + f.name + " (" + kbSize(f.size) + (f.part ? ", unfinished download" : "") + ") from instance " + id +
      "?\n\nThis cannot be undone. " + (f.part ? "The next Start with this model begins its download again from zero."
        : "The next Start with this model downloads it again.") +
      (f.link ? "" : " SMACLE has no saved link for it on this PC, so for that you need its link."))) return;
  const ask = ++kbFilesAsk;
  kbFilesBusy = true; kbFilesDraw("Deleting " + f.name + " on instance " + id + "…");
  let r = null, note = "";
  try { r = await act("kobold-delete", { id, name: f.name }); note = r.said; say(note, r.ok ? "ok" : "bad"); }
  catch (e) { note = e.message; }              // what is there now is not known, so the old list goes
  if (ask !== kbFilesAsk) return;
  kbFilesBusy = false;
  if (!r || !r.same) kbFilesSet(r && r.list);
  kbFilesDraw(note);                           // stays in the card; the message at the top goes away after a while
  kbPoll();
}
const _kbRenderInstances = renderInstances;
renderInstances = function (rows, t) { _kbRenderInstances(rows, t); try { kbInstances(rows); } catch (e) {} };
function kbGb(n) { return (n / 1e9).toFixed(n >= 1e10 ? 1 : 2) + " GB"; }
function kbBar(what, p) {
  if (!p) return "";
  const done = p[0] || 0, total = p[1] || 0;
  const pct = total ? Math.min(100, Math.floor(100 * done / total)) : null;
  return '<div class="muted" style="margin-top:4px">' + esc(what) + ": " + esc(kbGb(done)) +
    (total ? " of " + esc(kbGb(total)) + " (" + pct + "%)" : "") + "</div>" +
    (total ? '<div style="height:8px; border:1px solid var(--line); border-radius:99px; overflow:hidden">' +
      '<div style="height:100%; width:' + pct + '%; background:var(--accent)"></div></div>' : "");
}
function kbShow(s) {
  kbS = s; kbFill(s); kbFollow();
  const st = document.getElementById("kb-status");
  const cls = s.phase === "failed" ? "bad" : s.phase === "ready" ? "ok" : "";
  st.innerHTML = s.text ? '<span class="' + cls + '">' + esc(s.text) + "</span>" +
    (s.instance && s.phase !== "idle" ? ' <span class="muted">(instance ' + esc(s.instance) +
      (s.label ? ", " + esc(s.label) : "") + ")</span>" : "") : "";
  document.getElementById("kb-bars").innerHTML = s.phase === "downloading"
    ? kbBar("KoboldCpp itself", s.bin) + kbBar("The model", s.mod) : "";
  const log = document.getElementById("kb-log");
  log.style.display = s.log ? "block" : "none"; log.textContent = s.log || "";
  document.getElementById("kb-start").disabled = !!s.busy;
  document.getElementById("kb-open").innerHTML = s.phase === "ready"
    ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener"><button class="primary">Open KoboldAI Lite</button></a> ' +
      '<span class="muted">' + esc(s.url) + "</span>" : "";
}
async function kbPoll() {
  clearTimeout(kbT);
  try { kbShow(await kbCall("kobold-state")); } catch (e) { /* the next look tries again */ }
  kbT = setTimeout(kbPoll, kbS && kbS.busy ? 2000 : 10000);
}
async function kbStart() {
  const m = document.getElementById("kb-model").value, saved = m.startsWith("saved:");
  // a saved link starts exactly as an own link (checked again on this PC by own_model)
  const body = { id: document.getElementById("kb-inst").value, model: saved ? "own" : m,
                 url: saved ? m.slice(6) : document.getElementById("kb-url").value, ctx: document.getElementById("kb-ctx").value };
  try { await act("kobold-start", body); } catch (e) { return; }
  kbPoll();
}
async function kbStop() {
  // 1.1.3: the instance chosen in the list, as Start does (it was the one used last, also with another one chosen)
  const id = document.getElementById("kb-inst").value || (kbS && kbS.instance);
  if (!id) { say("Choose the instance first.", "bad"); return; }
  if (!confirm("Stop KoboldCpp on instance " + id + "? An open chat in KoboldAI Lite loses its connection; " +
               "the downloaded files stay on the instance.")) return;
  try { await act("kobold-stop", { id }); } catch (e) { /* act() said why */ }
  kbPoll();
}
kbPoll();
</script>
"""


# ---- the Generate page's chat column: KoboldAI Lite as a third column on a wide window ----
# smacle.py puts this where GEN_PAGE has __KOBOLD_GEN__. Shown only while the tunnel is up (ui_state's phase "ready");
# the address comes from ui_state's url (KOBOLD_PORT), so the port is not written twice. Only override rules here,
# so GEN_PAGE's own CSS stays as it is.
GEN_HTML = r"""
<style>
  #kbg-col { display:none; min-width:0; min-height:0; }
  #kbg-col iframe { display:block; width:100%; height:100%; border:1px solid var(--line); border-radius:10px;
                    background:var(--card); }
  @media (min-width: 1700px) {
    body.kbg-on main { max-width:none; }
    body.kbg-on .grid { grid-template-columns: minmax(320px, 420px) minmax(0, 1fr) minmax(420px, 34vw); }
    body.kbg-on #kbg-col { display:block; height:100%; max-height:calc(100vh - 28px); position:sticky; top:14px; }
  }
</style>
<script>
(function () {
  const hdr = document.querySelector("main > header"), grid = document.getElementById("app");
  if (!hdr || !grid) return;
  const bar = document.createElement("span");
  bar.id = "kbg-bar"; bar.className = "row"; bar.style.gap = "6px";
  const main = hdr.querySelector('a[href="/"]');
  hdr.insertBefore(bar, main || null);
  const col = document.createElement("div");
  col.id = "kbg-col";
  col.innerHTML = '<iframe id="kbg-frame" title="KoboldAI Lite chat" referrerpolicy="no-referrer"></iframe>';
  grid.appendChild(col);
  const frame = col.querySelector("iframe"), wide = window.matchMedia("(min-width: 1700px)");
  let up = false, url = "", hidden = false;
  try { hidden = sessionStorage.getItem("smacle-kobold-chat-hidden") === "1"; } catch (e) {}
  function draw() {
    const show = up && !hidden && wide.matches;
    document.body.classList.toggle("kbg-on", show);
    if (show && !frame.getAttribute("src")) frame.setAttribute("src", url + "/");
    if (!up) bar.innerHTML = "";
    else if (!wide.matches) bar.innerHTML = '<span class="muted">KoboldAI Lite: widen the window to show the chat here; ' +
      'or open it from the main screen.</span>';
    else bar.innerHTML = '<button id="kbg-toggle" title="Show or hide the KoboldAI Lite chat on the right">' +
      (hidden ? "Show chat" : "Hide chat") + "</button>";
    const b = document.getElementById("kbg-toggle");
    if (b) b.onclick = function () {
      hidden = !hidden;
      try { sessionStorage.setItem("smacle-kobold-chat-hidden", hidden ? "1" : "0"); } catch (e) {}
      draw();
    };
  }
  async function look() {
    try {
      const r = await fetch("/api/kobold-state", { method: "POST",
        headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: "{}" });
      const j = await r.json();
      const now = !!(j.ok && j.result && j.result.phase === "ready");
      if (now && j.result.url) url = String(j.result.url).replace(/\/+$/, "");
      if (!now && up) frame.removeAttribute("src");   // tunnel gone: drop the page, load it fresh when it is back
      up = now;
    } catch (e) { /* the next look tries again */ }
    draw();
    setTimeout(look, 5000);
  }
  if (wide.addEventListener) wide.addEventListener("change", draw); else if (wide.addListener) wide.addListener(draw);
  look();
})();
</script>
"""
