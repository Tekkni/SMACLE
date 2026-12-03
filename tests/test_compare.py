"""Compare text encoders in SMACLE Generate (0.87.0; its own screen since 0.87.1): the same prompt and settings, the same seeds for every encoder,
one image each; blind by default (letters in a random order, names only when asked). ComfyUI is a fake here."""
import builtins
import itertools

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()
sent = []
counter = itertools.count(1)


def fake_comfy(path, payload=None, timeout=15, raw=False):
    if path == "/prompt":
        sent.append(payload["prompt"])
        return {"prompt_id": "p%d" % next(counter)}
    return {}


sm.comfy_request = fake_comfy
sm._ensure_ws = lambda: None
O = dict(sm.GEN_DEFAULTS, model="anima.safetensors", positive="a secret prompt text", negative="blurry", seed=1000,
         text_encoder="base.safetensors", te_type="cosmos", batch_size=3, batch_count=2)
TES = ["base.safetensors", "iwaku.safetensors", "Qwen3-0.6B-heretic-Genesis-F16.gguf"]
sm.save_settings({"generate": {"text_encoder": "mine.safetensors"}})


def refused(body):
    try:
        sm.ui_gen_compare(body)
        return ""
    except sm.UiError as err:
        return str(err)


check("at least two" in refused({"settings": O, "encoders": ["a.safetensors"]})
      and "at least two" in refused({"settings": O, "encoders": ["a.safetensors", "a.safetensors"]})
      and "at most 6" in refused({"settings": O, "encoders": ["e%d" % i for i in range(7)]})
      and "1 to 4" in refused({"settings": O, "encoders": TES[:2], "seeds": 5})
      and "1 to 4" in refused({"settings": O, "encoders": TES[:2], "seeds": "x"}) and not sent,
      "fewer than two encoders, more than six, or a wrong number of seeds: refused, nothing sent")

said = []
orig = builtins.print
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    r = sm.ui_gen_compare({"settings": O, "encoders": TES, "seeds": 4})
finally:
    builtins.print = orig
check(r["queued"] == 12 and len(sent) == 12, "3 encoders x 4 seeds: 12 jobs")
order = [(g["11"]["inputs"]["clip_name"], g["6"]["inputs"]["seed"]) for g in sent]
check(order == [(te, s) for te in TES for s in (1000, 1001, 1002, 1003)],
      "one encoder after the other (each loaded once), every encoder with the same seeds: your seed and the next ones")
check(all(g["5"]["inputs"]["batch_size"] == 1 for g in sent), "one image per job, whatever batch size the screen has")
check(sent[-1]["11"]["class_type"] == "CLIPLoaderGGUF" and sent[0]["11"]["class_type"] == "CLIPLoader",
      "a .gguf encoder in the comparison is loaded with its own loader")
check(sm.load_settings()["generate"] == {"text_encoder": "mine.safetensors"},
      "the screen's saved settings are not changed by a comparison")
check(not any("a secret prompt text" in s for s in said) and any("comparing 3 text encoders over 4 seed(s)" in s and "blind" in s
                                                                  for s in said), "the log names the comparison, never the prompt")

st = sm.ui_gen_status()["compare"]
tags = {pid: t for pid, t in sm._gen["cmp"].items() if t["run"] == r["run"]}
check(st["run"] == r["run"] and st["blind"] and st["names"] is None and st["letters"] == ["A", "B", "C"] and st["total"] == 12
      and st["seeds"] == [1000, 1001, 1002, 1003], "blind: the screen gets letters and seeds, no names")
by_te = {}
for g, (pid, t) in zip(sent, sorted(tags.items(), key=lambda kv: int(kv[0][1:]))):
    by_te.setdefault(g["11"]["inputs"]["clip_name"], set()).add(t["letter"])
check(all(len(v) == 1 for v in by_te.values()) and sorted(next(iter(v)) for v in by_te.values()) == ["A", "B", "C"],
      "each encoder has one letter of its own, on every one of its images")
names = sm.ui_gen_compare_reveal()["names"]
check(all(names[next(iter(by_te[te]))] == te for te in TES) and sm.ui_gen_status()["compare"]["names"] == names,
      "Show which is which: the letters' names, and from then on the screen has them")
import inspect
check(inspect.getsource(sm).count('"cmp": _gen["cmp"].get(pid)') == 2,
      "every image that comes home carries its comparison tag (both ways home)")

# Not blind: A is the first encoder ticked, and the names are there from the start; seed -1 gives random seeds in a row
sent.clear()
sm.ui_gen_compare({"settings": dict(O, seed=-1), "encoders": TES[:2], "seeds": 2, "blind": False})
st = sm.ui_gen_status()["compare"]
s0 = sent[0]["6"]["inputs"]["seed"]
check(st["names"] == {"A": TES[0], "B": TES[1]} and [g["6"]["inputs"]["seed"] for g in sent] == [s0, s0 + 1, s0, s0 + 1],
      "not blind: in the order ticked, names shown; seed -1: random seeds, the same for both encoders")

# The guess before a comparison: the last image's seconds and the instance's price per hour
sm._gen["last_duration"] = 35.1
sm._tunnel["instance"] = "7"
sm.get_instances = lambda: [{"id": 6, "dph_total": 0.5}, {"id": 7, "dph_total": 0.187}]
check(sm.ui_gen_compare_estimate() == {"seconds": 35.1, "price": 0.187}, "the guess uses the last image and the instance's price")
sm.get_instances = lambda: (_ for _ in ()).throw(SystemExit("no key"))
check(sm.ui_gen_compare_estimate() == {"seconds": 35.1, "price": None}, "without Vast.ai's answer: time only")

# The screen
G = sm.GEN_PAGE
check('id="cmp-box"' in G and 'id="cmp-blind" checked' in G and "<option selected>4</option>" in G and "compareStart()" in G,
      "Generate has the comparison card: encoders to tick, 4 seeds and blind by default")
check("a guess from your last image" in G, "the guess before a comparison")
# 0.87.1 (the author): the grid has a screen of its own; in Generate's right-hand column it did not fit
check('id="cmp-card"' not in G and 'window.open("/compare", "smacle-compare")' in G
      and '<a href="/compare" target="smacle-compare">Open the comparison</a>' in G and 'id="cmp-status"' in G,
      "Generate opens the comparison's own screen when it starts, and keeps a line with progress and a link")
C = sm.COMPARE_PAGE
check("reveal()" in C and '"gen-compare-reveal"' in C and "saveGrid()" in C and '"-blind"' in C and "No comparison yet" in C
      and "__DISCLAIMER__" in C and "__TOKEN__" in C and "document.hidden" in C,
      "the comparison's screen: the grid, Show which is which, Save as one image (blind unless shown), the disclaimer")
import http.server
import threading
import urllib.request
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), sm.UiHandler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
        "http://127.0.0.1:%d/compare" % srv.server_port, timeout=5) as resp:
    page = resp.read().decode()
srv.shutdown()
check("SMACLE comparison" in page and sm.UI_TOKEN in page and sm.VERSION in page and "__" not in page.replace("__proto__", ""),
      "the screen is served at /compare, with its placeholders filled in")
# 0.87.2 (the author: "I can't see whether it is done"): the screens tell busy, done and stopped apart
run = sm._compare["run"]
mine = [pid for pid, t in sm._gen["cmp"].items() if t["run"] == run]
sm._gen["ours"] = mine[:3] + ["someone-else"]
check(sm.ui_gen_status()["compare"]["waiting"] == 3, "the status says how many of the comparison's jobs are not finished")
sm._gen["ours"] = ["someone-else"]
check(sm.ui_gen_status()["compare"]["waiting"] == 0, "other jobs of Generate do not count")
check('"Done: all "' in C and "making the rest" in C and '"Stopped at "' in C and "document.title" in C and "c.waiting" in C
      and '"All " + c.total + " done &#10003;"' in G and '"Stopped at "' in G,
      "the comparison's screen and Generate's line say done, busy or stopped; the tab's title too")
check("SHEET_MAX = 50e6" in C and "any.naturalWidth" in C and "at the images' own size" in C and "Making the image" in C,
      "Save as one image makes a contact sheet at the images' own size, smaller only past 50 million pixels")
check(all(k in sm.UI_ACTIONS for k in ("gen-compare", "gen-compare-reveal", "gen-compare-estimate")), "the actions exist")
finish()
