"""The text for a Discord or Tweakers post about an image (1.2.0; the author, 26 December 2026): what is in it, that a
typed prompt is only in it with the tick (rule 5), that no stored address or token gets in, that names and prompts from
outside cannot format, notify or break out, Discord's 2000 characters, and smacle-tnet.bat. Made-up data; ComfyUI's
answers are played, the real server and handler run on a port of this PC. How Discord and Tweakers show the text is not
tested here. With Playwright and Chromium installed, the box itself is tried in a headless browser too."""
import contextlib
import http.client
import io
import json
import re
import threading
import time
import zlib

from _helpers import ROOT, check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
if not hasattr(sm, "ui_gen_post"):
    # an older smacle.py: one FAIL per part instead of a crash
    for part in ("the action gen-post", "rule 5", "links", "names", "Discord", "Tweakers", "smacle-tnet.bat", "the page"):
        check(False, "not there yet: " + part)
    finish()

ROOTDIR = HOME / "pictures"
(ROOTDIR / "Text2Img").mkdir(parents=True)
sm.set_settings(outputs_folder=str(ROOTDIR))
sm._tunnel["instance"] = "1"
said = io.StringIO()


def png(width=832, height=1216):
    head = b"IHDR" + width.to_bytes(4, "big") + height.to_bytes(4, "big") + b"\x08\x02\0\0\0"
    chunk = lambda body: (len(body) - 4).to_bytes(4, "big") + body + zlib.crc32(body).to_bytes(4, "big")
    return b"\x89PNG\r\n\x1a\n" + chunk(head) + chunk(b"IEND")


TOKEN = "SECRETTOKEN0123456789"
SHA = {n: (n * 64)[:64] for n in "abcd"}
sm.set_settings(models=[
    {"id": "1", "source": "civitai", "category": "StableDiffusion", "filename": "moss_v1.safetensors", "sha256": SHA["a"],
     "name": "DaSiWa | MOSS - v1 TwilightKiss", "model_id": 111, "version_id": 222, "link": "https://civitai.com/models/111",
     "url": "https://civitai.com/api/download/models/222?token=" + TOKEN},
    {"id": "2", "source": "civitai", "category": "VAE", "filename": "flux2-vae.safetensors", "model_id": 111,
     "version_id": 222, "name": "DaSiWa | MOSS - v1 TwilightKiss", "url": "https://civitai.com/api/download/models/222?fileId=9"},
    {"id": "3", "source": "hf", "category": "Lora", "filename": "soft_light.safetensors", "name": "soft_light.safetensors",
     "url": "https://user:%s@huggingface.co/maker/soft-light/resolve/main/soft_light.safetensors?token=%s" % (TOKEN, TOKEN)},
    {"id": "4", "source": "web", "category": "Lora", "filename": "private.safetensors", "name": "private.safetensors",
     "url": "https://files.example.org/private.safetensors?key=" + TOKEN, "link": "https://files.example.org/x?key=" + TOKEN},
    {"id": "5", "source": "civitai", "category": "Embeddings", "filename": "goodhands.safetensors", "name": "Good Hands - v1",
     "url": "https://civitai.com/api/download/models/5"}],
    lora_lookup={"looked_up.safetensors": {"name": "Looked Up - v2", "page": "https://civitai.red/models/333?modelVersionId=444"},
                 "nowhere.safetensors": {"name": "not found on Civitai", "page": None}},
    fingerprints={"1": {"%s/checkpoints/other_name.safetensors" % sm.MODELS_ROOT: [SHA["a"], 5],
                        "%s/checkpoints/swapped/moss_v1.safetensors" % sm.MODELS_ROOT: [SHA["b"], 5]}})

PROMPT, NEGATIVE = "PRIVATEWORD a red fox, embedding:goodhands, embedding:MYSECRETNAME", "NEGWORD blurry"
JOB = dict(sm.GEN_DEFAULTS, model="moss_v1.safetensors", positive=PROMPT, negative=NEGATIVE, sampler="euler",
           scheduler="simple", steps=30, cfg=4.5, width=832, height=1216, scale=1.5, clip_skip=1,
           text_encoder="qwen_9b.safetensors", vae="flux2-vae.safetensors", upscaler="", keep_meta=False, ws_save=True,
           loras=[{"name": "soft_light.safetensors", "weight": 0.8}, {"name": "private.safetensors", "weight": 1},
                  {"name": "looked_up.safetensors", "weight": -0.5}, {"name": "nowhere.safetensors", "weight": 1}])
numbers = iter(range(1, 1000))
sm.comfy_request = lambda path, payload=None, **kw: {"prompt_id": "p%d" % next(numbers)} if path == "/prompt" else {}


def make(o=JOB, seed=234875765666466, size=(1248, 1824), **change):
    """One image, the way it goes: the job queued, the picture back over the websocket, saved. Its path."""
    with contextlib.redirect_stdout(said):
        pid = sm._queue_job(dict(o, **change), seed, 1, cmp=change.get("cmp"))
        sm._save_ws_image(pid, sm._gen["ws_saves"][pid], png(*size))
    return sm._gen["results"][-1]["path"]


def ask(path, kind="discord", prompt=False):
    with contextlib.redirect_stdout(said):
        try:
            return sm.UI_ACTIONS["gen-post"]({"path": path, "format": kind, "prompt": prompt})
        except sm.UiError as err:
            return str(err)


# 1. What is in a post, from the job in memory (its image is saved without settings) -------------------------------
path = make()
check(sm.png_texts((ROOTDIR / path).read_bytes()) == {}, "the test's image carries no settings, so the job in memory is used")
got = ask(path)
text = got["parts"][0]
check(text.split("\n") == [
    "**Model:** DaSiWa \\| MOSS - v1 TwilightKiss <https://civitai.com/models/111?modelVersionId=222>",
    "- Seed: 234875765666466", "- 30 steps, CFG 4.5, euler/simple, 1248x1824, Scale x1.5 of 832x1216",
    "- LoRA, weight 0.8: soft\\_light.safetensors <https://huggingface.co/maker/soft-light>",
    "- LoRA, weight 1: `private.safetensors`",
    "- LoRA, weight -0.5: Looked Up - v2 <https://civitai.red/models/333?modelVersionId=444>",
    "- LoRA, weight 1: `nowhere.safetensors`", "- Embedding: `goodhands`",
    "- Text encoder: `qwen_9b.safetensors`", "- VAE: `flux2-vae.safetensors`"] and len(got["parts"]) == 1,
      "Discord: model, seed, settings, LoRAs, embedding, encoder and VAE; the VAE by its file name, unused things left out:\n%s" % text)
plain = ask(make(loras=[], text_encoder="", vae="", scale=1.0, clip_skip=2, positive="x", size=(832, 1216)))["parts"][0]
check(plain.split("\n")[2:] == ["- 30 steps, CFG 4.5, euler/simple, 832x1216", "- CLIP skip 2"],
      "a plain job: no Scale, LoRA, encoder or VAE lines; CLIP skip only when it is not 1: %r" % plain)
rich = dict(hires_passes=2, upscaler="4x_big.pth", size=(4096, 5984), scale=1.0, loras=[], text_encoder="", vae="",
            hires=[{"upscaler": "sub/2x_soft.pth", "factor": 1.12, "denoise": 0.3, "steps": "12", "cfg": ""},
                   {"upscaler": "", "factor": 1.2, "denoise": 0.25, "steps": "", "cfg": "3"}])
big = ask(make(**rich))["parts"][0]
check("- Hires fix, pass 1: x1.12, denoise 0.3, 12 steps, with `2x_soft.pth`\n- Hires fix, pass 2: x1.2, denoise 0.25, CFG 3\n"
      "- Upscaled with: `4x_big.pth`\n- Final size: 4096x5984" in big, "hires fix, the upscale model and the final size: %r" % big)

# from the PNG, when SMACLE no longer has the job (a restart), and plainly said when there is nothing
inside, bare = make(keep_meta=True), make()
sm._gen["jobs"].clear()
from_png = ask(inside)
check(isinstance(from_png, dict) and "Seed: 234875765666466" in from_png["parts"][0] and "1248x1824" in from_png["parts"][0]
      and "PRIVATEWORD" not in json.dumps(from_png), "without the job in memory: read from the PNG on this PC: %r" % (from_png,))
check("no settings for this image" in str(ask(bare)), "neither in memory nor in the PNG: said plainly: %r" % (ask(bare),))
broken = ROOTDIR / "Text2Img" / "broken.png"
broken.write_bytes(sm._png_text(png(), [("prompt", '{"1": PRIVATEWORD')]))
check(ask("Text2Img/broken.png") == "SMACLE could not read the settings of this image.",
      "a damaged workflow gives a plain message without its text: %r" % (ask("Text2Img/broken.png"),))
via = "p%d" % next(numbers)
sm.comfy_request = lambda p, payload=None, raw=False, **kw: (
    {"prompt_id": via} if p == "/prompt" else {via: {"outputs": {"8": {"images": [{"filename": "via.png", "type": "output"}]}}}}
    if p.startswith("/history/") else png() if p.startswith("/view") else {})
sm._remove_collected = lambda *a: None
with contextlib.redirect_stdout(said):
    sm._collect(sm._queue_job(dict(JOB, ws_save=False), 7, 1))
check("Seed: 7" in str(ask(sm._gen["results"][-1]["path"])), "\"Via the instance\" without settings inside: from the job in memory too")
sm.comfy_request = lambda path, payload=None, **kw: {"prompt_id": "p%d" % next(numbers)} if path == "/prompt" else {}
for _ in range(sm.POST_JOBS_KEPT + 5):
    make()
check(len(sm._gen["jobs"]) == sm.POST_JOBS_KEPT, "at most %d jobs are kept in memory" % sm.POST_JOBS_KEPT)

# 2. Rule 5 ----------------------------------------------------------------------------------------------------------
path = make()
sm._tnet["on"] = True
for kind in ("discord", "tweakers"):
    off, on = [json.dumps(ask(path, kind, tick)) for tick in (False, True)]
    check(not re.search("PRIVATEWORD|NEGWORD|MYSECRETNAME|fox|blurry", off) and "PRIVATEWORD a red fox" in on and "NEGWORD" in on,
          "rule 5, %s: nothing typed is in the answer without the tick (also no unknown name after embedding:), all of it with" % kind)
check(all("PRIVATEWORD" not in json.dumps(ask(path, "discord", odd)) for odd in ("true", 1, None, "false", [1])),
      "rule 5: only a real tick counts")
check("Prompt" not in ask(make(positive="", negative=""), "discord", True)["parts"][0], "an empty prompt gets no block")
kept = "".join(p.read_text(encoding="utf-8", errors="replace") for p in (HOME / ".smacle").rglob("*") if p.is_file())
check(not re.search("PRIVATEWORD|NEGWORD|\\*\\*Model|\\[b\\]Model", kept + said.getvalue()),
      "rule 5: no prompt and no post text in the settings folder or in anything printed")

# 3. Rule 1: links ---------------------------------------------------------------------------------------------------
everything = "".join(json.dumps(ask(path, kind, True)) for kind in ("discord", "tweakers"))
check(TOKEN not in everything and "example.org" not in everything and "api/download" not in everything and "resolve" not in everything,
      "rule 1: no token, download address or pasted address in a post")
good = {"https://civitai.com/models/1/some-name?modelVersionId=2&token=T#x": "https://civitai.com/models/1?modelVersionId=2",
        "https://a:b@www.civitai.com:444/models/1": "https://civitai.com/models/1",
        "https://civitai.green/models/1?modelVersionId=2x": "https://civitai.green/models/1",
        "https://huggingface.co/o/r/blob/main/f.gguf?token=T": "https://huggingface.co/o/r",
        "https://huggingface.co/gpt2/resolve/main/f.bin": "https://huggingface.co/gpt2"}
bad = ["https://civitai.com/api/download/models/2", "https://civitai.com.evil.org/models/1", "https://evil.org/civitai.com/models/1",
       "http://civitai.com/models/1", "https://notcivitai.com/models/1", "https://civitai.com/models/1x", "https://civitai.com/models/\u0661",
       "https://cdn.huggingface.co/o/r/resolve/main/f", "https://huggingface.co/datasets/o/r/resolve/main/f", "https://[bad", None, "",
       "https://huggingface.co/o/r%22]/resolve/main/f", "https://huggingface.co/../r/resolve/main/f", "javascript:alert(1)"]
wrong = {u: sm.post_link(u) for u in good if sm.post_link(u) != good[u]}
wrong.update({u: sm.post_link(u) for u in bad if sm.post_link(u)})
check(not wrong, "links: only a Civitai model page or a Hugging Face repository, built anew: %r" % wrong)
check(sm._post_known("other_name.safetensors", "model", "1") == ("DaSiWa | MOSS - v1 TwilightKiss",
                                                                 "https://civitai.com/models/111?modelVersionId=222")
      and sm._post_known("swapped/moss_v1.safetensors", "model", "1") == ("moss_v1.safetensors", ""),
      "a known fingerprint counts before the file name: another name is recognised, another file under the name gets no link")
asked = []
real_open = sm.urllib.request.OpenerDirector.open
sm.urllib.request.OpenerDirector.open = lambda self, *a, **k: asked.append(a) or real_open(self, *a, **k)
ask(path), ask(path, "tweakers", True)
sm.urllib.request.OpenerDirector.open = real_open
check(not asked, "nothing is asked online for a post")

# 4. Names from outside ------------------------------------------------------------------------------------------------
NASTY = "@everyone <@123> **b** [x](https://evil.org) `c` ~~s~~ ||p|| [/url][~\"someone\"][img]z[/img] :) \u202eabc\nnew \\"
model = {"id": "9", "source": "civitai", "category": "StableDiffusion", "filename": "nasty.safetensors", "name": NASTY,
         "model_id": 1, "version_id": 2, "url": "https://civitai.com/api/download/models/2"}
with sm.changing_settings() as settings:
    settings["models"].append(model)
nasty = make(model="nasty.safetensors", loras=[{"name": "x/`@here [b]_y_`.safetensors", "weight": 1}], sampler="a[b]@everyone")
d, t = ask(nasty)["parts"][0], ask(nasty, "tweakers")["parts"][0]
check("@" not in d and "\n".join(d.split("\n")[:1]).endswith("<https://civitai.com/models/1?modelVersionId=2>")
      and not re.search(r"(?<!\\)(?:\\\\)*[*_~|\[\]<>`]", re.sub(r" <https://\S+>$", "", d.split("\n")[0][len("**Model:** "):]))
      and "https" not in d.split("\n")[0].split(" <https")[0] and "\u202e" not in d and "- LoRA, weight 1: `'\uff20here [b]_y_'.safetensors`" in d,
      "Discord: a name cannot format, link or notify:\n%s" % d)
OUR_TAGS = r'\[(?:/?(?:b|list|li|nosmilies|url)|url="https://civitai\.com/models/1\?modelVersionId=2")\]'
rest = re.sub(OUR_TAGS, "", t)
check("[" not in rest and "]" not in rest and "\\" not in t and t.count("[url=") == t.count("[/url]") == 1 and "\u202e" not in t
      and "[nosmilies][url=" in t.split("\n")[0], "Tweakers: a name holds no tag, mention, backslash or smiley:\n%s" % t)

# 5. Discord's limit and code blocks -------------------------------------------------------------------------------------
sm.set_settings(models=sm._models()[:-1])
HARD = "a ``` b ```` @everyone and @here <@99> @artist ``"
hard = ask(make(positive=HARD, negative=""), "discord", True)
block = hard["parts"][0].split("**Prompt:**\n```\n")[1]
check(block == "a ''' b '''' \uff20everyone and \uff20here <\uff2099> @artist ``\n```" and hard["notes"],
      "Discord: a prompt cannot close its block or notify anyone, an artist tag stays, and the box says it was changed: %r" % block)
check(ask(path, "discord", True)["notes"] == [], "an ordinary prompt is left as it is, without a note")
units = lambda s: len(s.encode("utf-16-le", "surrogatepass")) // 2
for name, long in (("words", "a red fox in the snow, " * 260), ("one long word", "x" * 5000), ("emoji", "\U0001F98A" * 2500),
                   ("lines", "line one\n" * 500), ("just over a part", "y" * 1600)):
    long = long.strip()
    parts = ask(make(positive=long, negative="n " * 900), "discord", True)["parts"]
    blocks = "\n".join(parts).split("**Negative prompt")[0]
    back = "".join(re.findall(r"\*\*Prompt(?: \(continued\))?:\*\*\n```\n(.*?)\n```", blocks, re.S))
    check(len(parts) > 1 and max(map(units, parts)) <= 2000 and all(p.count("```") % 2 == 0 and p.strip() for p in parts) and back == long,
          "Discord, %s: %d parts of at most 2000, every block closed, nothing lost: %r" % (name, len(parts), [units(p) for p in parts]))
many = ask(make(loras=[{"name": "lora_%d_%s.safetensors" % (i, "n" * 60), "weight": 1} for i in range(40)]))["parts"]
check(len(many) > 1 and max(map(units, many)) <= 2000 and sum(p.count("- LoRA") for p in many) == 40, "many LoRAs are split between lines")

# 6. Tweakers --------------------------------------------------------------------------------------------------------------
tw = ask(path, "tweakers", True)
check(tw["parts"][0].startswith('[b]Model:[/b] [url="https://civitai.com/models/111?modelVersionId=222"]DaSiWa | MOSS - v1 TwilightKiss[/url]\n'
                                "[list]\n[li]Seed: 234875765666466[/li]\n[li]30 steps, CFG 4.5, euler/simple,")
      and tw["parts"][0].endswith("[/list]\n[b]Prompt:[/b]\n[quote][nosmilies][norml]%s[/norml][/nosmilies][/quote]\n[b]Negative prompt:[/b]\n"
                                  "[quote][nosmilies][norml]%s[/norml][/nosmilies][/quote]" % (PROMPT, NEGATIVE))
      and tw["limit"] is None and len(tw["parts"]) == 1, "Tweakers: the shape the author asked for:\n%s" % tw["parts"][0])
HARD = "a [/norml] [/PLAIN] [ / norml] [norml] [/] [/quote] [~\"someone\"] (tag:1.2) [soft light] \\"
hard = ask(make(positive=HARD, negative=""), "tweakers", True)
block = hard["parts"][0].split("[norml]", 1)[1]
check(block == "a (/norml] (/PLAIN] ( / norml] (norml] (/] (/quote] [~\"someone\"] (tag:1.2) [soft light] \\ [/norml][/nosmilies][/quote]"
      and hard["notes"], "Tweakers: a prompt cannot end its block, also not with a backslash at the end: %r" % block)
sm._tnet["on"] = False
check("smacle-tnet.bat" in str(ask(path, "tweakers")), "without smacle-tnet.bat there is no Tweakers post")

# 7. The request: like every other button, and only an image from the outputs folder -----------------------------------------
looked = []
real_real = sm.os.path.realpath
sm.os.path.realpath = lambda p, *a, **k: looked.append(str(p)) or real_real(p, *a, **k)
refused = [ask(p) for p in ("//server/share/a.png", "\\\\server\\share\\a.png", "C:\\a.png", "/etc/a.png")]
sm.os.path.realpath = real_real
refused += [ask(p) for p in ("../a.png", "../.smacle/settings.json", "Text2Img/none.png", "a\0.png", "", None, 5, ["a"])]
check(all("not in your images folder" in str(r) for r in refused) and not any("server" in p for p in looked),
      "network, full and outside paths are refused, the first before the disk is looked at: %r" % set(map(str, refused)))
ui = sm._ExclusiveServer(("127.0.0.1", 0), sm.UiHandler)
port = ui.server_address[1]
threading.Thread(target=ui.serve_forever, daemon=True).start()


def post(name, body, token=None, host="127.0.0.1", method="POST"):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request(method, "/api/" + name, json.dumps(body), {"Host": host, **({"X-Smacle-Token": token} if token else {})})
    r = c.getresponse()
    return r.status, r.read().decode()


ask_body = {"path": path, "format": "discord", "prompt": True}
check(post("gen-post", ask_body)[0] == 403 and post("gen-post", ask_body, sm.UI_TOKEN, "evil.example")[0] == 403
      and post("gen-post", ask_body, method="GET")[0] == 404 and "PRIVATEWORD" in post("gen-post", ask_body, sm.UI_TOKEN)[1],
      "the text only comes with the button token, for this PC, by POST")

# a blind comparison stays blind
blind = make(cmp={"run": 5, "seed": 1, "letter": "A"})
sm._compare.update(run=5, blind=True, revealed=False)
hidden = ask(blind)
sm._compare["revealed"] = True
check("blind comparison" in str(hidden) and "moss" not in str(hidden).lower() and isinstance(ask(blind), dict),
      "an image of a comparison whose names are hidden gives nothing away: %r" % (hidden,))
sm._compare.clear()

# 8. smacle-tnet.bat ----------------------------------------------------------------------------------------------------------
bat, normal = (ROOT / "smacle-tnet.bat").read_bytes(), (ROOT / "smacle.bat").read_bytes()
check(b'python "%~dp0smacle.py" -tnet %*\r\n' in bat and b"\n" not in bat.replace(b"\r\n", b"") and b"tnet" not in normal,
      "smacle-tnet.bat starts smacle.py with -tnet; smacle.bat does not")
calls, real_ui = [], sm.cmd_ui
sm.cmd_ui = lambda extra_page="": calls.append((sm._tnet["on"], extra_page))
for args in ([], ["-tekk"], ["-tnet"], ["-tnet", "-tekk"]):
    sm._tnet["on"] = False
    sm.main(["smacle"] + args)
sm.cmd_ui = real_ui
check(calls == [(False, ""), (False, "/tekk"), (True, ""), (True, "/tekk")], "-tnet switches the button on, also with -tekk: %r" % calls)

# SMACLE already runs (the server above plays it: the same process, so its flag is this module's)
sm.UI_PORT, opened, slept = port, [], []
sm.webbrowser.open = lambda url, *a: opened.append(url)


def second_start(tnet, token, version=sm.VERSION):
    sm._read_lock = lambda: {"version": version, "token": token}
    sm._ask_old_smacle_to_stop = lambda lock: False
    sm._tnet["on"] = tnet
    out, real_sleep = io.StringIO(), sm.time.sleep
    seen, real_on = [], sm.UI_ACTIONS["tnet-on"]
    sm.UI_ACTIONS["tnet-on"] = lambda b: seen.append(1) or real_on(b)
    sm.time.sleep = lambda s: slept.append(s)
    try:
        with contextlib.redirect_stdout(out):
            sm.cmd_ui()
    finally:
        sm.time.sleep, sm.UI_ACTIONS["tnet-on"] = real_sleep, real_on
    return out.getvalue(), len(seen)


text, pressed = second_start(True, sm.UI_TOKEN)
check(pressed == 1 and "is now on in the SMACLE that was already running" in text and len(opened) == 1,
      "SMACLE already runs: smacle-tnet.bat switches the button on there and says so: %r" % text)
text, pressed = second_start(True, "old-token", "1.0.0")
check(pressed == 0 and "could NOT be switched on" in text and "close SMACLE's window, then start smacle-tnet.bat again" in text,
      "when that does not work, it says what to do: %r" % text)
text, pressed = second_start(False, sm.UI_TOKEN)
check(pressed == 0 and "Tweakers" not in text and "already running in another window" in text and slept[-1] == 3,
      "smacle.bat while SMACLE runs: as before: %r" % text)

# 9. The page -------------------------------------------------------------------------------------------------------------------
G = sm.GEN_PAGE
script = G[G.index("let postFor"):G.index("function reuseSeed")]
check("innerHTML" not in script and "area.value = text" in script and "localStorage" not in script,
      "rule 11: the box puts text on the page only as .value and .textContent, and remembers nothing")
check("SMACLE aims to leave none of your prompts, stories or generated images on the rented machine (only the models and "
      "programs stay there)." in G[G.index("<h2>Where your images go"):G.index('id="getmodels"')],
      "the author's sentence of 25 December stands under \"Where your images go\"")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
    print("     (skipped: Playwright is not installed here, so the box was not tried in a browser)")
if sync_playwright:
    sm.ui_gen_options = lambda: {"checkpoints": ["moss_v1.safetensors"], "loras": [], "samplers": ["euler"], "schedulers": ["simple"],
                                 "text_encoders": [], "te_types": [], "vaes": [], "upscalers": [], "embeddings": [],
                                 "settings": dict(sm.GEN_DEFAULTS), "known": {}, "lora_info": {}, "compare_tests": [], "turbo_words": []}
    sm.comfy_answers = lambda *a, **k: True
    sm._web = lambda *a, **k: (503, {}, b"")                          # nothing goes to the internet
    sm._gpu_info, sm._attention = lambda: None, lambda: None
    sm._gen["results"].clear()
    markup = "<img src=x onerror=\"window.hacked=1\"></textarea><b>"
    first, second = make(positive="FIRSTPROMPT " + markup, negative="n"), make(positive="SECONDPROMPT " + "word " * 900, seed=99)
    sm._tnet["on"] = False
    with sync_playwright() as pw, contextlib.redirect_stdout(said):
        try:
            browser = pw.chromium.launch()
        except Exception as err:
            browser = None
            why = str(err).split("\n")[0]
        if browser:
            context = browser.new_context(permissions=["clipboard-read", "clipboard-write"], viewport={"width": 1300, "height": 900})
            page = context.new_page()
            errors, sent = [], []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: sent.append(r.url))
            page.goto("http://127.0.0.1:%d/generate" % port)
            page.wait_for_function("document.querySelectorAll('#thumbs img').length === 2")
            before = page.is_visible("#post-discord"), page.is_visible("#post-tweakers")
            sm._tnet["on"] = True
            page.wait_for_selector("#post-tweakers", state="visible", timeout=8000)
            page.click("#thumbs img >> nth=1")                       # the older image: the box follows the choice
            page.click("#post-discord")
            page.wait_for_selector("#post-parts textarea")
            plain = page.input_value("#post-parts textarea")
            ticked = page.is_checked("#post-prompt")
            page.check("#post-prompt")
            page.wait_for_function("document.querySelector('#post-parts textarea').value.includes('FIRSTPROMPT')")
            with_prompt = page.input_value("#post-parts textarea")
            page.click("#post-parts button")
            page.wait_for_function("document.querySelector('#post-parts button').textContent === 'Copied'")
            copied = page.evaluate("navigator.clipboard.readText()")
            page.keyboard.press("Escape")
            page.wait_for_function("!document.getElementById('post-box').open")
            page.wait_for_function("document.querySelectorAll('#post-parts textarea').length === 0")
            page.click("#thumbs img >> nth=0")
            page.click("#post-discord")
            page.wait_for_selector("#post-parts textarea")
            again = page.is_checked("#post-prompt"), page.input_value("#post-parts textarea")
            page.check("#post-prompt")
            page.wait_for_function("document.querySelectorAll('#post-parts textarea').length > 1")
            split = page.eval_on_selector_all("#post-parts textarea", "els => els.map(e => e.value.length)")
            counts = page.eval_on_selector_all("#post-parts .grow", "els => els.map(e => e.textContent)")
            page.click("#post-parts button >> nth=1")
            page.wait_for_function("document.querySelectorAll('#post-parts button')[1].textContent === 'Copied'")
            second_part = page.evaluate("navigator.clipboard.readText()") == page.input_value("#post-parts textarea >> nth=1")
            import os
            if os.environ.get("SMACLE_SHOT"):
                page.screenshot(path=os.environ["SMACLE_SHOT"])
            page.click("#post-box >> text=Close")
            page.click("#post-tweakers")
            page.wait_for_selector("#post-parts textarea")
            tweakers = page.input_value("#post-parts textarea")
            hacked = page.evaluate("window.hacked")
            browser.close()
    if browser is None:
        print("     (skipped: no browser could be started here: %s)" % why)
    else:
        check(before == (True, False), "browser: Discord post is there; Tweakers post only after -tnet, without a reload: %r" % (before,))
        check(not ticked and "FIRSTPROMPT" not in plain and "Seed: 234875765666466" in plain and markup in with_prompt and hacked is None,
              "browser: the box is about the chosen image, starts without the prompt, and shows markup as plain text")
        check(copied == with_prompt, "browser: Copy puts exactly the shown text on the clipboard")
        check(again[0] is False and "SECONDPROMPT" not in again[1] and "Seed: 99" in again[1],
              "browser: the tick is off again when the box opens again")
        check(len(split) > 1 and max(split) <= 2000 and counts[1] == "Part 2 of %d · %d of 2000 characters" % (len(split), split[1])
              and second_part, "browser: a long post in parts, each counted and with its own Copy: %r" % counts)
        check(tweakers.startswith("[b]Model:[/b] [url=") and not errors and all("127.0.0.1" in u for u in sent),
              "browser: the Tweakers post opens; no script errors, nothing sent elsewhere: %r" % errors)
ui.shutdown()
print("     (the examples for the report)\n%s\n\n%s" % (ask(path, "discord", True)["parts"][0], ask(path, "tweakers", True)["parts"][0]))
finish()
