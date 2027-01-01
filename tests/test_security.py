"""Security checks: the fixes of the review of 10 November 2026 (0.46.0; until now tested by hand scripts) and of
the review of 22 November 2026 (0.68.1). Nothing here talks to the internet: redirects are tried against small
local web servers, the instance is a local bash in a temporary folder."""
import http.client
import http.server
import subprocess
import os
import sys
import threading
import time
import urllib.request

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()


def serve(handler_class):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_class)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


# ---------------------------------------------------------------------------------------------------------------
# 0.46.0: tokens only to their own site (exact host or a subdomain, never "contains")
check(sm._is_site("civitai.com", sm.CIVITAI_SITES) and sm._is_site("www.civitai.com", sm.CIVITAI_SITES)
      and sm._is_site("CIVITAI.RED.", sm.CIVITAI_SITES),
      "a Civitai site and its subdomains count as Civitai")
check(not any(sm._is_site(h, sm.CIVITAI_SITES) for h in
              ("civitai.com.example.org", "evilcivitai.com", "civitai.example.org", "civitai", "", None)),
      "look-alike hosts are not Civitai (the token would be sent there)")

# 0.46.0: file names from websites, links and imported lists stay inside their folder
names = {"../../etc/passwd": "etc/passwd", "/root/.ssh/authorized_keys": "root/.ssh/authorized_keys",
         "sub/../x.safetensors": "sub/x.safetensors", "a\\..\\..\\b.ckpt": "a/b.ckpt", "-rf": "_rf",
         "x\nrm.safetensors": "xrm.safetensors", "": "model.safetensors"}
got = {k: sm._safe_filename(k) for k in names}
check(got == names, "file names lose '..', leading '/', control characters and a leading '-': %r" % got)
# 1.0.2 (the author, 20 December 2026, prevention): invisible direction marks, zero-width characters (Unicode category
# Cf) and C1 controls (U+0080 to U+009F) are dropped too, so a name shows as what it is (U+202E can make "x\u202egpj.exe"
# look like "xexe.jpg"); the log says once that it happened, without the name
import contextlib as _cl, io as _io, unicodedata as _ud
sneaky = {"an\u202eima\u200b.safe\ufefftensors": "anima.safetensors", "lo\u0085ra.safetensors": "lora.safetensors",
          "sub\u2066/\u2069x\u200d.ckpt": "sub/x.ckpt", "\u202e\u200b": "model.safetensors",
          "\u00adname.gguf": "name.gguf", "-\u200brf": "_rf"}
plain = {"Café_crème v2.safetensors": "Café_crème v2.safetensors", "日本語モデル.safetensors": "日本語モデル.safetensors",
         "ordinary-name_1.0.safetensors": "ordinary-name_1.0.safetensors"}
_said = _io.StringIO()
sm._SAFE_NAME_TOLD = False if hasattr(sm, "_SAFE_NAME_TOLD") else None
with _cl.redirect_stdout(_said):
    got_plain = {k: sm._safe_filename(k) for k in plain}
    quiet = _said.getvalue()
    got_sneaky = {k: sm._safe_filename(k) for k in sneaky}
    got_empty = sm._safe_filename("\u202e", "")
check(got_plain == plain and not quiet, "plain names and names with accents or other scripts stay as they are, and nothing is "
      "logged for them: %r %r" % (got_plain, quiet))
check(got_sneaky == sneaky and got_empty == ""
      and not any(_ud.category(c) == "Cf" or 0x80 <= ord(c) <= 0x9f for v in got_sneaky.values() for c in v),
      "direction marks, zero-width characters and C1 controls are dropped from names from outside; a name of only those "
      "falls back as before: %r" % got_sneaky)
_lines = [l for l in _said.getvalue().splitlines() if l.strip()]
check(len(_lines) == 1 and "invisible" in _lines[0] and not any(w in _lines[0] for w in ("anima", "lora", "sub/x", "_rf", ".gguf", ".ckpt", ".safetensors")),
      "the log says once per run that invisible characters were removed from a name, without the name: %r" % _lines)
# the same everywhere the function is used: a model's place on the instance and a file name from a link
_t = sm._remote_path({"category": "Lora", "filename": "x\u202egpj.safetensors"})
check(_t.endswith("/xgpj.safetensors") and "\u202e" not in _t, "a model's place on the instance has them removed too: %r" % _t)
target = sm._remote_path({"category": "Lora", "filename": "../../../../root/.bashrc"})
check(target.startswith(sm.MODELS_ROOT + "/") and ".." not in target,
      "a model's place on the instance stays inside the models folder: %s" % target)

# 0.46.0: direct links must be https
refused = []
for link in ("http://example.com/x.safetensors", "file:///etc/passwd", "ftp://example.com/x"):
    try:
        sm.resolve_model(link)
    except sm.UiError:
        refused.append(link)
check(len(refused) == 3, "links that are not https are refused: %r" % refused)

# 0.46.0: the downloader on the instance sends the token only to the site itself, never after a redirect
check("add_unredirected_header(auth[0], auth[1])" in sm.FETCH_PY
      and "urllib.parse.urlparse(u).netloc == urllib.parse.urlparse(url).netloc" in sm.FETCH_PY,
      "the instance's downloader: token only to the link's own host, not carried along on a redirect")


# ---------------------------------------------------------------------------------------------------------------
# Redirects from this PC (0.68.1). Python's urllib copies an Authorization header to wherever a redirect points
# (seen with Python 3.13 on 22 November 2026), so a token or the Vast.ai key would follow a redirect to another host.
seen = {}


class Storage(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        seen[self.path] = self.headers.get("Authorization")
        body = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    do_HEAD = do_GET

    def log_message(self, *args):
        pass


storage, storage_port = serve(Storage)


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/elsewhere"):          # to another host: "localhost" instead of "127.0.0.1"
            self.send_response(302)
            self.send_header("Location", "http://localhost:%d%s" % (storage_port, self.path))
        elif self.path.startswith("/same"):             # to the same host
            self.send_response(302)
            self.send_header("Location", "/final" + self.path)
        else:
            seen[self.path] = self.headers.get("Authorization")
            self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"{}")
    do_HEAD = do_GET
    do_POST = do_GET

    def log_message(self, *args):
        pass


site, site_port = serve(Site)
base = "http://127.0.0.1:%d" % site_port
real_opener = urllib.request.build_opener
urllib.request.build_opener = lambda *h: real_opener(urllib.request.ProxyHandler({}), *h)   # no proxy in tests
real_urlopen = urllib.request.urlopen
urllib.request.urlopen = lambda req, timeout=None: urllib.request.build_opener().open(req, timeout=timeout)

sm._web(base + "/elsewhere/web", token="CIVITAI-TOKEN")
sm._web(base + "/same/web", token="CIVITAI-TOKEN")
check(seen.get("/elsewhere/web", "missing") is None,
      "a Civitai / Hugging Face token is not sent along when a redirect points to another host (got %r)"
      % seen.get("/elsewhere/web", "missing"))
check(seen.get("/final/same/web") == "Bearer CIVITAI-TOKEN", "a redirect within the same host keeps it")

sm._head_size(base + "/elsewhere/head", "HF-TOKEN")
check(seen.get("/elsewhere/head", "missing") is None, "a size look (HEAD, redirects by hand) drops the token too")

sm._key_cache = "VAST-KEY"
real_api = sm.API
sm.API = base
try:
    sm.call("GET", "/elsewhere/vast")
except (Exception, SystemExit):
    pass
sm.call("GET", "/same/vast")
sm.API = real_api
check(seen.get("/elsewhere/vast", "missing") is None,
      "the Vast.ai API key is not sent along when a redirect points to another host (got %r)"
      % seen.get("/elsewhere/vast", "missing"))
check(seen.get("/final/same/vast") == "Bearer VAST-KEY", "a redirect within Vast.ai's own host keeps it")
urllib.request.build_opener, urllib.request.urlopen = real_opener, real_urlopen

# The maker's notes of a checkpoint ask Civitai, also when the model list holds a direct link from another site whose
# address happens to look like a Civitai page (0.68.1): the token went to that site's host.
asked = []
real_web = sm._web
sm._web = lambda url, method="GET", token="", follow=True: (asked.append((url, token)), (404, {}, b""))[1]
sm.set_settings(models=[{"id": "w1", "source": "web", "category": "StableDiffusion", "base": "SDXL 1.0",
                         "name": "a direct link", "filename": "direct.safetensors",
                         "url": "https://files.example.org/models/12?modelVersionId=34"}])
(HOME / ".smacle" / "civitai_token.txt").write_text("CIVITAI-TOKEN")
try:
    sm.ui_maker_notes({"model": "direct.safetensors"})
except sm.UiError:
    pass
sm._web = real_web
hosts = [urllib.request.urlparse(u).hostname for u, t in asked if t]
check(all(sm._is_site(h, sm.CIVITAI_SITES) for h in hosts),
      "maker's notes: the Civitai token goes only to a Civitai site, never to a direct link's host: %r" % hosts)
(HOME / ".smacle" / "civitai_token.txt").unlink()
sm.set_settings(models=[])


# ---------------------------------------------------------------------------------------------------------------
# The local screen (0.46.0): only for this PC (Host header), buttons need the session's token, never in a frame
ui, ui_port = serve(sm.UiHandler)


def ask(method, path, host="127.0.0.1", token=None):
    conn = http.client.HTTPConnection("127.0.0.1", ui_port, timeout=10)
    headers = {"Host": "%s:%d" % (host, ui_port), "Content-Type": "application/json"}
    if token:
        headers["X-Smacle-Token"] = token
    conn.request(method, path, body=b"{}" if method == "POST" else None, headers=headers)
    resp = conn.getresponse()
    resp.read()
    return resp.status, resp.headers


status, headers = ask("GET", "/")
check(status == 200 and headers.get("X-Frame-Options") == "DENY"
      and "frame-ancestors 'none'" in (headers.get("Content-Security-Policy") or "")
      and headers.get("X-Content-Type-Options") == "nosniff",
      "the screen may not be shown in another site's frame, and its answers are not sniffed")
check(ask("GET", "/", host="attacker.example")[0] == 403 and ask("GET", "/api/state", host="attacker.example")[0] == 403,
      "another host name pointing at this PC (DNS rebinding) gets nothing")
check(ask("POST", "/api/close-tunnel")[0] == 403 and ask("POST", "/api/close-tunnel", token="wrong")[0] == 403,
      "a button without the session's token is refused (another website cannot press it)")
check(ask("POST", "/api/no-such-action", token=sm.UI_TOKEN)[0] == 404, "with the token, only known actions exist")
check(ask("GET", "/api/gen/image?path=../../.smacle/settings.json")[0] == 404,
      "the image route gives only images from inside the outputs folder")
status, headers = ask("GET", "/tekk")
check(status == 200 and headers.get("X-Frame-Options") == "DENY" and ask("GET", "/tekk", host="attacker.example")[0] == 403,
      "the easter egg (0.70.0) is a page like the others: only for this PC, never in a frame")
ui.shutdown()
opened = []
real_ui = sm.cmd_ui
sm.cmd_ui = lambda extra_page="": opened.append(extra_page)
sm.main(["smacle", "-tekk"])
sm.main(["smacle"])
sm.cmd_ui = real_ui
check(opened == ["/tekk", ""], "`smacle.bat -tekk` opens the screen with the game next to it; a plain start does not: %r" % opened)

# Both pages escape a single quote too (0.68.1; no unsafe use was found, this keeps it that way)
for page_name in ("UI_PAGE", "GEN_PAGE"):
    page = getattr(sm, page_name)
    check("\"'\":\"&#39;\"" in page.replace(" ", ""), "%s: esc() also escapes a single quote" % page_name)


# ---------------------------------------------------------------------------------------------------------------
# What comes from the instance or from Civitai and is shown in a console (0.68.1): escape sequences other than
# colours are removed (they could set the window title, write to the clipboard (OSC 52) or clear the screen).
line = sm.package_log_line("ok \x1b]52;c;ZWNobyBoaQ==\x07 \x1b[2J\x1b[32mgreen\x1b[0m \x07\x08done")
check("\x1b]" not in line and "\x1b[2J" not in line and "\x07" not in line and "\x08" not in line
      and "\x1b[32mgreen\x1b[0m" in line and line.endswith("done"),
      "instance log: only colour codes survive: %r" % line)
check(sm.console_safe("a\tb\x1b]0;title\x07c\rd") == "a\tbcd", "console_safe keeps tabs, drops the rest")


# ---------------------------------------------------------------------------------------------------------------
# Bringing images home (0.68.1): only images, videos, sound and 3D files come to this PC; other files (a program, a
# shortcut, a script) are left on the instance, and a name this PC cannot hold does not stop the others.
# Since 1.9.1 ComfyUI's queue is asked too: a stand-in for curl answers it (idle), as in test_package.
_fake = HOME / "fakecurl"
_fake.mkdir()
(_fake / "curl").write_text('#!/bin/bash\ncase "$*" in */api/queue*) printf \'%s\\n\' \'{"queue_running": [], "queue_pending": []}\';; '
                             '*) echo "404: Not Found";; esac\n')
(_fake / "curl").chmod(0o755)
(_fake / "python3").write_text("#!/bin/sh\nexec '%s' \"$@\"\n" % sys.executable)
(_fake / "python3").chmod(0o755)
os.environ["PATH"] = str(_fake) + os.pathsep + os.environ["PATH"]
VAST = HOME / "instance"
(VAST / "output").mkdir(parents=True)
for name, data in (("img.png", b"P" * 50), ("clip.mp4", b"M" * 30), ("run.exe", b"MZ"), ("a.png.lnk", b"L"),
                   ("page.html", b"<script>"), ("workflow.json", b"{}")):
    (VAST / "output" / name).write_bytes(data)
subprocess.run(["touch", "-d", "2 minutes ago"] + [str(p) for p in (VAST / "output").iterdir()])
sm.FETCH_DIRS = {"Text2Img": str(VAST / "output")}
sm.set_settings(outputs_folder=str(HOME / "pictures"))
count, size, problems, still = sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd])
home = HOME / "pictures" / "Text2Img"
brought = sorted(p.name for p in home.iterdir()) if home.is_dir() else []
left = sorted(p.name for p in (VAST / "output").iterdir())
check(brought == ["clip.mp4", "img.png", "workflow.json"] and left == ["a.png.lnk", "page.html", "run.exe"] and still == 0,
      "only media (and ComfyUI's workflow files) come home; programs, shortcuts and pages stay there: %r / %r"
      % (brought, left))


# 1.1.4 (review item A3): a name and a size that match do not make it the same picture. The file on the instance goes only
# when a copy with exactly its content is on this PC; another picture is kept under a free name; and when the removal
# there fails, the next rounds make no new copies.
_out, _pc = VAST / "output", HOME / "pictures" / "Text2Img"


def _make_there(name, data):
    (_out / name).write_bytes(data)
    os.utime(_out / name, (1, 1))


def _bring(rm_works=True):
    return sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd if rm_works or "xargs" not in cmd
                                                          else "cat > /dev/null; exit 1"])


(_pc / "same.png").write_bytes(b"A" * 500)
_make_there("same.png", b"B" * 500)
count, size, problems, still = _bring()
check((_pc / "same.png").read_bytes() == b"A" * 500 and (_pc / "same (2).png").is_file()
      and (_pc / "same (2).png").read_bytes() == b"B" * 500 and not (_out / "same.png").exists()
      and (count, problems, still) == (1, 0, 0),
      "another picture with the same name and size is saved under a free name before it is removed there: %r"
      % sorted(p.name for p in _pc.iterdir()))
_make_there("same.png", b"A" * 500)
count, size, problems, still = _bring()
check((count, size, still) == (1, 0, 0) and not (_out / "same.png").exists() and not (_pc / "same (3).png").exists(),
      "the very same picture is already home: removed there, no second copy")
_make_there("same.png", b"C" * 500)
for _round in range(3):
    _bring(rm_works=False)
_names = sorted(p.name for p in _pc.iterdir() if p.name.startswith("same"))
check(_names == ["same (2).png", "same (3).png", "same.png"] and (_out / "same.png").exists(),
      "the removal there fails three times: one copy, not one per round: %r" % _names)
_bring()
check(not (_out / "same.png").exists() and sorted(p.name for p in _pc.iterdir() if p.name.startswith("same")) == _names,
      "and once it works, it is removed there, found in the numbered copy")


# ---------------------------------------------------------------------------------------------------------------
# The SSH address comes from Vast.ai's API; a host name that is not a plain name or address is not used (0.68.1)
good = {"public_ipaddr": "203.0.113.7", "ports": {"22/tcp": [{"HostPort": "40022"}]}}
check(sm.ssh_address(good) == ("203.0.113.7", 40022) and sm.ssh_address(dict(good, public_ipaddr=" 203.0.113.7\n"))
      == ("203.0.113.7", 40022), "a normal address is used (white space around it is dropped)")
bad = [dict(good, public_ipaddr=h) for h in ("-oProxyCommand=calc", "1.2.3.4 -p 1", "host\nname", "a;b")]
bad.append({"ssh_host": "ssh5.vast.ai", "ssh_port": "99999"})
check(all(sm.ssh_address(i) is None for i in bad), "odd host names and ports outside 1-65535 are not used")
check(sm.ssh_address({"ssh_host": "ssh5.vast.ai", "ssh_port": "12345"}) == ("ssh5.vast.ai", 12345),
      "Vast.ai's SSH proxy still works")


# ---------------------------------------------------------------------------------------------------------------
# Look-ups by fingerprint (0.71.0, after a review): without the Civitai token, so Civitai cannot tie someone's models
# to their account; the token only when Civitai does not know the file without it. And the automatic look-up can be
# switched off (on by default, with a one-time notice in the main screen).
calls = []
answers = {}
real_web = sm._web
sm._web = lambda url, method="GET", token="", follow=True: (calls.append(bool(token)), answers[(url[-4:], bool(token))])[1]
(HOME / ".smacle" / "civitai_token.txt").write_text("CIVITAI-TOKEN")
answers.update({("aaaa", False): (200, {}, b'{"baseModel": "Anima", "modelId": 1, "id": 2, "name": "v", "model": {"name": "m"}}'),
                ("bbbb", False): (404, {}, b""), ("bbbb", True): (200, {}, b'{"baseModel": "Pony", "modelId": 3, "id": 4}'),
                ("cccc", False): (404, {}, b""), ("cccc", True): (404, {}, b""),
                ("dddd", False): (503, {}, b"")})
got = {}
for digest in ("aaaa", "bbbb", "cccc", "dddd"):
    calls.clear()
    info, code = sm._civitai_by_hash("0" * 60 + digest)
    got[digest] = (list(calls), (info or {}).get("base"), code)
check(got["aaaa"] == ([False], "Anima", 200) and got["bbbb"] == ([False, True], "Pony", 200)
      and got["cccc"] == ([False, True], None, 404) and got["dddd"] == ([False], None, 503),
      "a look-up by fingerprint goes without the token; only a file Civitai does not know is asked again with it: %r" % got)
(HOME / ".smacle" / "civitai_token.txt").unlink()
calls.clear()
sm._civitai_by_hash("0" * 60 + "cccc")
check(calls == [False], "without a token set, a file Civitai does not know is asked once")
sm._web = real_web
_PAGES_SRC = (lambda p: open(p, encoding="utf-8").read() if os.path.isfile(p) else "")(
    os.path.join(os.path.dirname(sm.__file__), "smacle_pages.py"))      # 0.98.3: the pages live there
check(not any("by-hash" in line and "token=_token" in line
              for line in open(sm.__file__, encoding="utf-8").read().splitlines() + _PAGES_SRC.splitlines()),
      "no look-up by fingerprint sends the token directly any more (all go through _by_hash)")

asked_remote = []
real_remote = sm.run_remote
sm.run_remote = lambda *a, **k: (asked_remote.append(a), (0, ""))[1]
sm.set_settings(auto_identify=False)
sm.auto_identify("x", delay=0)
off = list(asked_remote)
sm.set_settings(auto_identify=True)
sm.auto_identify("x", delay=0)
sm.run_remote = real_remote
check(off == [] and len(asked_remote) == 1 and "identify" in sm.NOTICES,
      "switched off, nothing is looked at; on (the default), it looks; the main screen has a one-time notice for it")

# SMACLE Generate (0.73.0): the finished image opens full size on a click; the live preview does not
check("function fullSize" in sm.GEN_PAGE and 'onclick="fullSize(event)"' in sm.GEN_PAGE
      and 'indexOf("/api/gen/image") < 0) return' in sm.GEN_PAGE and "animation" not in sm.GEN_PAGE.split(".lightbox {")[1].split("}")[0],
      "a click on the finished image shows it full size (no animation); the live preview is not opened")

# 0.74.1: right after Start, Vast.ai still reports the instance as stopped; the screen says "starting" (not a Start
# button again, as seen on 28 Nov 2026), using intended_status the way Vast.ai's own CLI does
real_get = sm.get_instances
sm.get_instances = lambda: [{"id": 1, "intended_status": "running", "actual_status": "exited"},
                            {"id": 2, "intended_status": "running", "actual_status": "running"},
                            {"id": 3, "intended_status": "stopped", "actual_status": "running"},
                            {"id": 4, "intended_status": "stopped", "actual_status": "exited"}]
rows = {r["id"]: r for r in sm.ui_instances()}
sm.get_instances = real_get
check([rows[k].get("on_way") for k in "1234"] == ["starting", None, "stopping", None]
      and rows["1"]["status"].startswith("starting") and rows["2"]["running"] and 'i.on_way ?' in sm.UI_PAGE,
      "an instance on its way is shown as starting / stopping, with no Start button meanwhile: %r"
      % [(k, rows[k]["status"]) for k in "1234"])

# ---------------------------------------------------------------------------------------------------------------
# 0.81.1 (an outside review, 2 December 2026): on Linux and macOS, SMACLE's own folder and its secret files are for
# their owner only. Windows keeps its own rights (a folder in the user's profile); there is nothing to check there.
import os
import stat
mode = lambda path: stat.S_IMODE(os.stat(path).st_mode)
folder = sm.KEY_FILE.parent
folder.mkdir(parents=True, exist_ok=True)
os.chmod(folder, 0o755)                                       # as an older SMACLE left it
real_get = sm.get_instances
real_call = sm.call
sm.call = lambda *a, **k: {"success": True, "instances": []}    # no Vast.ai: the key "works"
sm.ui_save_api_key("k" * 32)
sm.call = real_call
sm.ui_save_token({"kind": "civitai", "value": "t" * 20})
sm.save_settings({"generate": {"positive": "a prompt"}})
check(mode(folder) == 0o700, "SMACLE's folder is for its owner only, also when an older SMACLE made it open: %o"
      % mode(folder))
check([oct(mode(f)) for f in (sm.KEY_FILE, sm.TOKEN_FILES["civitai"], sm.SETTINGS_FILE)] == ["0o600"] * 3,
      "the Vast.ai key, a token and the settings (which can hold a prompt) are readable by their owner only: %r"
      % [oct(mode(f)) for f in (sm.KEY_FILE, sm.TOKEN_FILES["civitai"], sm.SETTINGS_FILE)])
os.chmod(sm.KEY_FILE, 0o644)                                   # a key file from an older SMACLE
sm.call = lambda *a, **k: {"success": True, "instances": []}
sm.ui_save_api_key("q" * 32)
sm.call = real_call
check(mode(sm.KEY_FILE) == 0o600, "a file an older SMACLE left open is closed when it is written again")
os.chmod(folder, 0o755)
import contextlib
import io
with contextlib.redirect_stdout(io.StringIO()):
    sm.main(["smacle", "--help"])
check(mode(folder) == 0o700, "every start of SMACLE closes the folder too (installations made before 0.81.1): %o"
      % mode(folder))

# 0.82.2 (an outside review, 2 December 2026, A5 (a) and (b)), reproduced first with a real OpenSSH 9.6 client and
# server: (a) a space in the path of the known-hosts file split it in two, so ssh kept the instance's host key in a
# file named after the part before the space ("C:\\Users\\First"); quoted, it is one path. (b) "-L port:localhost:port"
# left the address to listen on to ssh, which listens on every network interface when the user's own ssh settings
# say GatewayPorts yes (ComfyUI open to the whole network); 127.0.0.1 on both sides keeps it on this PC.
sm._SRC = open(sm.__file__, encoding="utf-8").read() + _PAGES_SRC
real_which, real_get, real_addr = sm.shutil.which, sm.get_instances, sm.ssh_address
sm.shutil.which = lambda name: "/usr/bin/" + name
sm.get_instances = lambda: [{"id": 7}]
sm.ssh_address = lambda inst: ("203.0.113.9", 40022)
sm.SSH_KEY.parent.mkdir(parents=True, exist_ok=True)
sm.SSH_KEY.write_text("not a real key")
options, target = sm.ssh_target("7")
tunnel = sm.package_tunnel_command("7", 8189)
sm.shutil.which, sm.get_instances, sm.ssh_address = real_which, real_get, real_addr
known = [options[i + 1] for i, o in enumerate(options) if o == "-o" and options[i + 1].startswith("UserKnownHostsFile=")]
check(known == ['UserKnownHostsFile="%s"' % (sm.SSH_KEY.parent / "known_hosts_7")],
      "the known-hosts file is passed to ssh in quotes, so a space in the user name does not split it: %r" % known)
check(tunnel[tunnel.index("-L") + 1] == "127.0.0.1:8189:127.0.0.1:%d" % sm.COMFY_REMOTE_PORT
      and sm.__dict__["_SRC"].count('"127.0.0.1:%d:127.0.0.1:%d"') == 3 and ":localhost:%d" not in sm.__dict__["_SRC"],
      "every tunnel (package mode, Open tunnel, the command line) listens on 127.0.0.1 and reaches ComfyUI at 127.0.0.1")

# The log lines with evidence (speed line, the line once ComfyUI is up; 10 Dec 2026) never read the prompt, not even to
# count something in it (rule 5; the author: nothing near it). Only listed settings reach the speed line.
import inspect
evidence = "".join(inspect.getsource(f) for f in (sm._speed_spec, sm._speed_extra, sm._speed_line, sm.comfy_up_report,
                                                  sm._report_when_up, getattr(sm, "_own_file_hash", lambda: None))) \
    + sm.VAST_UP_REPORT
check(not set(sm.SPEED_KEYS) & {"positive", "negative"}
      and not any(w in evidence for w in ("positive", "negative", "embedding:", "_prompt")),
      "the log's evidence lines take nothing from the prompt: no prompt key in their settings, no prompt in their code")
# 0.98.5: an image from the outputs folder only (gen_image_file, behind /api/gen/image?path=...). A NUL character in
# the path made Path.resolve() raise instead of refusing; now every odd path is simply refused (404)
_out = HOME / "pictures-test"
(_out / "sub").mkdir(parents=True)
(_out / "sub" / "fine.png").write_bytes(b"\x89PNG")
(_out / "notes.txt").write_text("x")
(HOME / "outside.png").write_bytes(b"\x89PNG")
sm.set_settings(outputs_folder=str(_out))
_link_ok = True
try:
    (_out / "link.png").symlink_to(HOME / "outside.png")
except (OSError, NotImplementedError):
    _link_ok = False                    # no symlinks here (for example Windows without the right): that case is skipped


def _gif(rel):
    try:
        return sm.gen_image_file(rel)
    except Exception as err:            # an error instead of a refusal counts as a failure
        return "error: %s" % type(err).__name__


check(_gif("sub/fine.png") == (_out / "sub" / "fine.png").resolve(), "an image inside the outputs folder is served")
_bad = {rel: _gif(rel) for rel in ["../outside.png", str(HOME / "outside.png"), "..\\outside.png", "", "notes.txt",
                                   "sub", "sub/fine.png\x00", "a.png\x00"] + (["link.png"] if _link_ok else [])}
check(all(v is None for v in _bad.values()),
      "outside the folder, a link to outside%s, a backslash path, an empty path, another kind of file, a folder and a "
      "NUL character are all refused, never an error: %r" % ("" if _link_ok else " (skipped: no symlinks here)",
                                                             {k: v for k, v in _bad.items() if v is not None}))
_ui2, _ui2_port = serve(sm.UiHandler)  # the screen above was stopped already; a fresh one for this check


def _status(path):
    conn = http.client.HTTPConnection("127.0.0.1", _ui2_port, timeout=10)
    try:
        conn.request("GET", path, headers={"Host": "127.0.0.1:%d" % _ui2_port})
        resp = conn.getresponse()
        resp.read()
        return resp.status
    except Exception as err:            # no answer (the handler broke off) counts as a failure
        return type(err).__name__


_st = _status("/api/gen/image?path=a.png%00"), _status("/api/gen/image?path=sub/fine.png")
check(_st == (404, 200), "through the screen: %%00 in the path gives 404, a real image 200 (%s, %s)" % _st)

# 1.1.1: on Windows a rooted path takes the place of the outputs folder when the two are joined, so "//server/share/a.png"
# would be looked up on that server before the check that refuses it (a suspicion from the code, not run on Windows). A GET
# needs no button token, so another website can send it. Such text is refused before anything looks at the disk. Judged
# here by Windows' own path rules in Python (ntpath, PureWindowsPath), which also work on Linux.
import itertools
import ntpath
import pathlib
import urllib.parse as _up
_network = ["//server/share/a.png", "\\\\server\\share\\a.png", "/\\server/share/a.png", "\\/server\\share\\a.png",
            "//server@8080/share/a.png", "//?/UNC/server/share/a.png", "\\\\?\\UNC\\server\\share\\a.png",
            "\\\\.\\UNC\\server\\share\\a.png", "\\??\\UNC\\server\\share\\a.png"]
_rooted = ["/etc/a.png", "\\a.png", "/a.png", "C:/a.png", "C:\\a.png", "C:a.png", "c:", "z:sub/a.png", "\\\\.\\C:\\a.png",
           "\\\\?\\C:\\a.png", "\\\\.\\pipe\\a.png", "//./pipe/a.png", "1:a.png"]
_touched, _real_resolve, _real_realpath = [], pathlib.Path.resolve, os.path.realpath


def _watch(fn):
    """fn() with every look at the disk through Path.resolve, os.path.realpath and Path.is_file written down."""
    _touched.clear()
    real_is_file = pathlib.Path.is_file
    pathlib.Path.resolve = lambda self, *a, **k: _touched.append(str(self)) or _real_resolve(self, *a, **k)
    pathlib.Path.is_file = lambda self, *a, **k: _touched.append(str(self)) or real_is_file(self, *a, **k)
    os.path.realpath = lambda path, *a, **k: _touched.append(str(path)) or _real_realpath(path, *a, **k)
    try:
        return fn(), list(_touched)
    finally:
        pathlib.Path.resolve, pathlib.Path.is_file, os.path.realpath = _real_resolve, real_is_file, _real_realpath


for _what, _paths in (("network", _network), ("rooted, drive and device", _rooted)):
    _seen = {rel: _watch(lambda: _gif(rel)) for rel in _paths}
    check(all(answer is None for answer, _t in _seen.values()), "%s paths are refused: %r"
          % (_what, {k: str(v[0]) for k, v in _seen.items() if v[0] is not None}))
    check(not any(t for _a, t in _seen.values()), "%s paths: refused from the text alone, nothing on the disk was looked at: %r"
          % (_what, {k: t for k, (_a, t) in _seen.items() if t}))
_st = [_watch(lambda: _status("/api/gen/image?path=" + _up.quote(rel, safe=""))) for rel in _network + _rooted]
check(all(code == 404 and not any("server" in t or "pipe" in t for t in touched) for code, touched in _st),
      "the same through the screen: 404, and no such path was looked up: %r" % [x for x in _st if x[0] != 404 or x[1]][:3])

# what the pages really send: made with as_posix() from a file under the outputs folder ("Text2Img/...")
_real = ["Text2Img/smacle_00001_.png", "Text2Img/my pictures/a b (1).png", "Text2Img/caf\u00e9 \u56f3 \U0001f600.png", "Text2Img/a..b.png",
         "Text2Img/-x.png", "a.png", " a.png", "\u00e9.png"]
for _rel in _real:
    (_out / _rel).parent.mkdir(parents=True, exist_ok=True)
    (_out / _rel).write_bytes(b"\x89PNG" + _rel.encode())
_got = {rel: (_gif(rel), _status("/api/gen/image?path=" + _up.quote(rel, safe=""))) for rel in _real + ["Text2Img/../a.png", "./a.png"]}
check(all(p == (_out / rel).resolve() and code == 200 for rel, (p, code) in _got.items()),
      "images in subfolders, with spaces and with other letters are still served: %r" % {k: v for k, v in _got.items() if v[1] != 200})
_check = getattr(sm, "_rooted_path", lambda rel: False)
check(not any(_check(rel) for rel in _real + ["Text2Img\\a b.png", "Text2Img\\sub\\caf\u00e9.png", "", "..", "../a.png"]),
      "a relative path with / or \\ is not taken for a rooted one")
# every short text of these characters: what is not refused stays in the folder's drive when Windows joins it
_short = ["".join(c) for n in range(6) for c in itertools.product("/\\:.aC?", repeat=n)]
_loose = [t for t in _short if not _check(t) and not (ntpath.join("Q:\\out", t).startswith("Q:\\out")
                                                      and str(pathlib.PureWindowsPath("Q:\\out") / t).startswith("Q:\\out"))]
_strict = [t for t in _short if _check(t) and not pathlib.PureWindowsPath(t).anchor and not pathlib.PurePosixPath(t).is_absolute()]
check(not _loose and all(t[1] == ":" for t in _strict), "%d short texts: nothing that Windows would put in the folder's place gets "
      "through: %d do, for example %r" % (len(_short), len(_loose), _loose[:4]))
_ui2.shutdown()

# 1.1.1: the same gap with names from the instance (a Linux file name may hold backslashes and colons): bringing images
# home, and Generate's own images. Such a name is refused before anything looks at the disk here, stays on the instance,
# and does not stop the others.
import tarfile


def _watch_all(fn):
    """_watch, plus the other ways a path is looked up or made here (exists, stat, mkdir, write_bytes)."""
    real = {n: getattr(pathlib.Path, n) for n in ("exists", "stat", "mkdir", "write_bytes")}
    for n, f in real.items():
        setattr(pathlib.Path, n, lambda self, *a, _f=f, **k: _touched.append(str(self)) or _f(self, *a, **k))
    try:
        return _watch(fn)
    finally:
        for n, f in real.items():
            setattr(pathlib.Path, n, f)


_odd = ["\\\\server\\share\\a.png", "\\\\?\\UNC\\server\\share\\b.png", "\\rooted.png", "C:\\drive.png", "C:relative.png"]
_fine = {"img.png": "img.png", "a b (1).png": "a b (1).png", "caf\u00e9 \u56f3.png": "caf\u00e9 \u56f3.png",
         "sub/deep/x.png": "sub/deep/x.png", "sub/back\\slash.png": "sub/back\\slash.png", "sub\\y.png": "sub\\y.png",
         "sub/\\\\server\\in the middle.png": "sub/\\\\server\\in the middle.png", "sub/C:z.png": "sub/C:z.png"}
_there = HOME / "instance-odd" / "output"
for _i, _name in enumerate(_odd + list(_fine)):
    _f = os.path.join(str(_there), _name)
    os.makedirs(os.path.dirname(_f), exist_ok=True)
    with open(_f, "wb") as _h:
        _h.write(b"P" * (10 + _i))
    os.utime(_f, (1, 1))
sm.FETCH_DIRS = {"Text2Img": str(_there)}
_pics = HOME / "pictures-odd"
sm.set_settings(outputs_folder=str(_pics))
_log = io.StringIO()
with contextlib.redirect_stdout(_log):
    (_n, _bytes, _left, _still), _t = _watch_all(lambda: sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd]))
_hits = [t for t in _t if any(o in t for o in ("server\\share", "rooted.png", "drive.png", "relative.png"))]
check(not _hits, "bringing home: a rooted name from the instance is refused before anything looks at the disk: %r" % _hits[:3])
check(all(os.path.isfile(os.path.join(str(_there), o)) for o in _odd) and _left == len(_odd),
      "it is not removed from the instance and counts as not copied (%d)" % _left)
_home = {n: os.path.isfile(os.path.join(str(_pics / "Text2Img"), n)) and not os.path.exists(os.path.join(str(_there), n)) for n in _fine}
check(all(_home.values()) and _n == len(_fine), "every other file comes home and is removed there, also with a backslash further on: %r"
      % {k: v for k, v in _home.items() if not v})

# a path with a double slash, as only a hostile instance would send it: its own listing and archive
_o = str(_there)
_send = [(_o + "//server/share/n.png", b"evil"), (_o + "/good.png", b"good")]
_list, _tar, _gone = HOME / "listing", HOME / "archive.tar", HOME / "removed"
_list.write_bytes(b"".join(b"%d\t%s\0" % (len(d), n.encode()) for n, d in _send)
                  + b"QUEUE\t0\0LISTED\t%d\0" % int(time.time()))
with tarfile.open(_tar, "w") as _a:
    for _name, _data in _send:
        _info = tarfile.TarInfo(_name[1:])
        _info.size = len(_data)
        _a.addfile(_info, io.BytesIO(_data))


def _hostile(cmd):
    if cmd.startswith("T="):
        return ["cat", str(_list)]
    return ["bash", "-c", "cat > /dev/null; cat '%s'" % _tar] if cmd.startswith("tar") else ["bash", "-c", "cat > '%s'" % _gone]


(_n, _bytes, _left, _still), _t = _watch_all(lambda: sm.fetch_outputs("v", command_for=_hostile))
check(not any("server" in t for t in _t) and (_n, _left, _still) == (1, 1, 1)
      and _gone.read_bytes() == (_o + "/good.png").encode() + b"\0",
      "a network path in the instance's own listing: not looked up, not removed; the file after it comes home: %r" % [t for t in _t if "server" in t][:2])

# Generate's own images: subfolder and file name are joined one after the other, so either can take the folder's place
_imgs = [("", "\\\\server\\share\\g.png"), ("\\\\server\\share", "h.png"), ("//server/share", "i.png"), ("C:", "j.png"),
         ("sub", "C:k.png"), ("sub", "/etc/l.png"), ("", "ok.png"), ("sub/deep", "caf\u00e9 b.png"), ("sub\\w", "m.png"), (None, "last.png")]
_asked, _removed = [], []
_real_comfy, _real_remove = sm.comfy_request, sm._remove_collected


def _comfy(path, *a, **k):
    if path.startswith("/history/"):
        return {"odd": {"outputs": {"8": {"images": [{"filename": f, "subfolder": d, "type": "output"} for d, f in _imgs]}}}}
    _asked.append(path)
    return b"not a picture"


sm.comfy_request, sm._remove_collected = _comfy, lambda iid, names: _removed.extend(names)
sm._tunnel["instance"] = "v"
sm._gen["results"], sm._gen["error"] = [], None
_log = io.StringIO()
with contextlib.redirect_stdout(_log):
    _none, _t = _watch_all(lambda: sm._collect("odd"))
sm.comfy_request, sm._remove_collected = _real_comfy, _real_remove
sm._tunnel["instance"] = None
_hits = [t for t in _t if any(o in t for o in ("server", "/etc/l.png", "C:"))]
check(not _hits, "Generate: a rooted subfolder or file name is refused before anything looks at the disk: %r" % _hits[:3])
check(_removed == [("", "ok.png"), ("sub/deep", "caf\u00e9 b.png"), ("sub\\w", "m.png"), ("", "last.png")],
      "only the images that are on this PC are removed from the instance, the refused ones stay: %r" % _removed)
check([r["path"] for r in sm._gen["results"]] == ["Text2Img/ok.png", "Text2Img/sub/deep/caf\u00e9 b.png", "Text2Img/sub\\w/m.png", "Text2Img/last.png"]
      and not sm._gen["error"], "the images after a refused one still come home and show: %r" % [r["path"] for r in sm._gen["results"]])
_lines = [x for x in _log.getvalue().splitlines() if "stay on the instance" in x]
check(len(_lines) == 1 and "6 image(s)" in _lines[0] and "server" not in _lines[0], "one line in the log, with the number and no name: %r" % _lines)

# 1.1.3: the instance number from Vast.ai becomes part of a file name (known_hosts_<number>): only plain digits
real_which, real_get, real_addr = sm.shutil.which, sm.get_instances, sm.ssh_address
sm.shutil.which = lambda name: "/usr/bin/" + name
sm.ssh_address = lambda inst: ("203.0.113.9", 40022)
sm.SSH_KEY.write_text("not a real key")
taken, said_ids = [], []
for odd in ("../../evil", "7/../x", "7 -o ProxyCommand=x", "7\n", "", "-7", "\u0667", "\u00b2", "None", 'a"b'):
    sm.get_instances = lambda odd=odd: [{"id": odd}]
    try:
        sm.ssh_target(odd)
        taken.append(odd)
    except SystemExit as err:
        said_ids.append(str(err.code))
sm.get_instances = lambda: [{"id": 12345678}]
fine = [sm.ssh_target(i)[1] for i in ("12345678", 12345678)]
sm.shutil.which, sm.get_instances, sm.ssh_address = real_which, real_get, real_addr
check(not taken and all("not a plain number" in s for s in said_ids) and fine == ["root@203.0.113.9"] * 2,
      "an instance number that is not plain digits is refused before a file name is made from it: taken %r" % taken)

# ---------------------------------------------------------------------------------------------------------------
# 1.9.0: a new Vast.ai key takes the place of the old one only after Vast.ai accepted it. Until 1.8.0 the new key was
# written over the old one first and the file was removed on any error, also when the network was down. Vast.ai is a
# small web server on this PC here; what the real one answers to a wrong key was not tried.
OLD, GOOD, WRONG = "old-" + "o" * 40, "good-" + "g" * 40, "wrong-" + "w" * 40
during = []


class FakeVast(http.server.BaseHTTPRequestHandler):
    answer = None                         # (status, body) for every key, instead of looking at the key

    def do_GET(self):
        key = (self.headers.get("Authorization") or "").replace("Bearer ", "", 1)
        try:                              # what another thread of SMACLE gets while the check runs
            other = sm.load_key()
        except SystemExit:
            other = None
        during.append((key, other, sm.KEY_FILE.read_text() if sm.KEY_FILE.is_file() else None))
        code, body = self.answer or ((200, '{"success": true, "instances": []}') if key in (OLD, GOOD)
                                     else (401, '{"msg": "invalid key %s"}' % key))
        self.send_response(code)
        self.end_headers()
        self.wfile.write(body.replace("KEY", key).encode())

    def log_message(self, *a):
        pass


vast, vast_port = serve(FakeVast)
real_api = sm.API
sm.API = "http://127.0.0.1:%d/api" % vast_port
os.environ["no_proxy"] = os.environ["NO_PROXY"] = "127.0.0.1"


def try_key(new, old=OLD, env="", answer=None, warm=False):
    """Save a key; returns (accepted, what the screen says, the file afterwards, the key SMACLE uses afterwards)."""
    during.clear()
    FakeVast.answer = answer
    os.environ.pop("VAST_API_KEY", None)
    if env:
        os.environ["VAST_API_KEY"] = env
    sm.KEY_FILE.unlink(missing_ok=True)
    if old:
        sm.write_private(sm.KEY_FILE, old)
    sm._key_cache = None
    sm._instances_cache.update(at=sm.time.time() if warm else 0.0, data=[{"id": 1}] if warm else None)
    out = _io.StringIO()
    with _cl.redirect_stdout(out), _cl.redirect_stderr(out):
        try:
            ok, text = True, sm.ui_save_api_key(new)
        except sm.UiError as err:
            ok, text = False, str(err)
        except Exception as err:          # what the page would show as "Unexpected problem"
            ok, text = False, "CRASH %s: %s" % (type(err).__name__, err)
    everything.append(text + out.getvalue())
    try:
        uses = sm.load_key()
    except SystemExit:
        uses = None
    return ok, text, sm.KEY_FILE.read_text() if sm.KEY_FILE.is_file() else None, uses


everything = []
KEPT = "is kept"
ok, text, file, uses = try_key(WRONG)
check(not ok and file == OLD and uses == OLD and "did not accept" in text and KEPT in text,
      "a wrong key: refused, the working key stays in the file and in use, and the message says both: %r" % text)
check(during and all(k == WRONG and other == OLD and f == OLD for k, other, f in during),
      "while Vast.ai checks the new key, the rest of SMACLE goes on with the old one (file and memory)")
ok, text, file, uses = try_key(WRONG, warm=True)
check(not ok and [d[0] for d in during] == [WRONG],
      "a list of instances fetched a moment ago does not make a wrong key pass: Vast.ai is asked, with that key")
ok, text, file, uses = try_key(GOOD, answer=(500, "broken KEY"))
check(not ok and file == OLD and uses == OLD and "could not check" in text and "500" in text and KEPT in text
      and "not accept" not in text, "Vast.ai has a fault: not checked, not called wrong, the old key stays: %r" % text)
sm.API = "http://127.0.0.1:1/api"
ok, text, file, uses = try_key(GOOD)
sm.API = "http://127.0.0.1:%d/api" % vast_port
check(not ok and file == OLD and uses == OLD and "could not check" in text and "connect" in text and KEPT in text
      and "not accept" not in text, "no connection: not checked, not called wrong, the old key stays: %r" % text)
pages = [try_key(GOOD, answer=(200, a)) for a in ("<html>Sign in to this wifi</html>", "", '{"success": false, "msg": "KEY"}')]
check(all(not p[0] and p[2] == OLD and p[3] == OLD and "could not check" in p[1] for p in pages),
      "an answer that is not Vast.ai's list proves nothing: not saved, the old key stays: %r" % [p[1] for p in pages])
first = [try_key(WRONG, old=None), try_key(GOOD, old=None, answer=(500, ""))]
check(all(not p[0] and p[2] is None and p[3] is None and KEPT not in p[1] for p in first),
      "no key yet: a refused key is not saved, and nothing is said about an earlier key: %r" % [p[1] for p in first])
ok, text, file, uses = try_key(GOOD)
check(ok and file == GOOD and uses == GOOD and sm._instances_cache["at"] == 0.0,
      "a key Vast.ai accepts takes the old one's place, in the file and in use, and the instances are asked again: %r" % text)
ok, text, file, uses = try_key(WRONG, env=OLD)
check(not ok and file == OLD and uses == OLD and [d[0] for d in during] == [WRONG],
      "with VAST_API_KEY set, the check still tests the new key, not that one: %r" % text)
ok, text, file, uses = try_key(GOOD, old=None, env=OLD)
check(ok and file == GOOD and uses == OLD and "VAST_API_KEY" in text,
      "with VAST_API_KEY set, a good key is saved, and the message says SMACLE goes on with the other: %r" % text)
real_replace = os.replace


def full_disk(*a, **k):
    raise OSError(28, "No space left on device")


os.replace = full_disk
ok, text, file, uses = try_key(GOOD)
os.replace = real_replace
check(not ok and file == OLD and uses == OLD and "could not save" in text and KEPT in text
      and not list(sm.KEY_FILE.parent.glob("vast_api_key*tmp*")),
      "the new key works but cannot be written: the old one stays whole, and no half file is left: %r" % text)
odd = [try_key(k) for k in ("x" * 30 + "\u2019", "x" * 30 + "\x00", "short", "two words " * 4)]
check(all(not p[0] and p[2] == OLD and "does not look like" in p[1] for p in odd) and not during,
      "text that cannot be a key is refused before anything is sent: %r" % odd[0][1])
check(len(everything) == 17 and not any(k in t for t in everything for k in (OLD, GOOD, WRONG, "x" * 30)),
      "no message or log line holds a key, also when Vast.ai's answer repeats it")
os.environ.pop("VAST_API_KEY", None)
sm.API, sm._key_cache = real_api, None
sm.KEY_FILE.unlink(missing_ok=True)
vast.shutdown()
finish()
