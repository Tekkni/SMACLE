"""Compare text encoders in SMACLE Generate (0.87.0; its own screen since 0.87.1): the same prompt and settings, the same seeds for every encoder,
one image each; blind by default (letters in a random order, names only when asked). ComfyUI is a fake here."""
import builtins
import itertools
import re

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
# 1.3.0: a blind comparison is made in the order of the letters, not of the ticks (that order gave the names away)
by_letter = [te for te, _s in order][::4]
check(sorted(by_letter) == sorted(TES) and order == [(te, s) for te in by_letter for s in (1000, 1001, 1002, 1003)],
      "one encoder after the other (each loaded once), every encoder with the same seeds: your seed and the next ones")
check(all(g["5"]["inputs"]["batch_size"] == 1 for g in sent), "one image per job, whatever batch size the screen has")
check(all(g["11"]["class_type"] == ("CLIPLoaderGGUF" if g["11"]["inputs"]["clip_name"].endswith(".gguf") else "CLIPLoader") for g in sent),
      "a .gguf encoder in the comparison is loaded with its own loader")
check(sm.load_settings()["generate"] == {"text_encoder": "mine.safetensors"},
      "the screen's saved settings are not changed by a comparison")
check(not any("a secret prompt text" in s for s in said) and any("comparing 3 text encoders over 1 prompt(s) and 4 seed(s)" in s
                                                                  and "blind" in s for s in said), "the log names the comparison, never the prompt")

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
C = sm.COMPARE_PAGE      # 1.3.0: set up on the comparison's own page; Generate has a button to it
check('id="setup"' in C and 'id="cmp-blind" checked' in C and "<option selected>4</option>" in C and "compareStart()" in C
      and 'onclick="compareOpenPage()"' in G and 'id="cmp-box"' not in G,
      "the comparison's page sets one up: encoders to tick, 4 seeds and blind by default; Generate has a button to it")
check("a guess from your last image" in C, "the guess before a comparison")
# 0.87.1 (the author): the grid has a screen of its own; in Generate's right-hand column it did not fit
check('id="cmp-card"' not in G and 'window.open("", "smacle-compare")' in G
      and '<a href="/compare" onclick="compareOpenPage(); return false">Open the comparison</a>' in G and 'id="cmp-status"' in G,
      "Generate opens the comparison's own page (an open one is not loaded again), and keeps a line with progress and a link")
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
# 0.88.0 (the author chose these after asking what the community expects): prompts as rows, SMACLE's test prompts,
# blind picks per row, and a tip to take the model's own encoder along as a reference
check(len(sm.COMPARE_TESTS) == 10 and len(dict(sm.COMPARE_TESTS)) == 10
      and all(t.startswith("best quality, score_7, newest, safe, ") and "masterpiece" not in t for _n, t in sm.COMPARE_TESTS),
      "ten test prompts with names of their own: quality, score, period and safety tags first, no masterpiece (0.88.3)")
sent.clear()
said.clear()
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    r = sm.ui_gen_compare({"settings": O, "encoders": TES[:2], "seeds": 2, "tests": ["Colours", "Counting"],
                           "own": "my own secret line\n\n  another own line  "})
finally:
    builtins.print = orig
tests = dict(sm.COMPARE_TESTS)
want = ["a secret prompt text", tests["Colours"], tests["Counting"], "my own secret line", "another own line"]
got = [(g["11"]["inputs"]["clip_name"], g["3"]["inputs"]["text"], g["6"]["inputs"]["seed"]) for g in sent]
check(r["queued"] == 20 and got == [(te, p, s) for te in (got[0][0], got[-1][0]) for p in want for s in (1000, 1001)],
      "2 encoders x 5 prompts x 2 seeds: each encoder once, then prompt by prompt, every prompt with the same seeds")
check(all(g["4"]["inputs"]["text"] == "blurry" for g in sent), "the negative prompt above goes with every prompt")
st = sm.ui_gen_status()["compare"]
check([x["label"] for x in st["rows"]][::2] == ["Your prompt", "Colours", "Counting", "Own prompt 1", "Own prompt 2"]
      and [x["seed"] for x in st["rows"]][:2] == [1000, 1001] and st["total"] == 20,
      "a row per prompt and seed, named by test prompt or only by number")
check(st["legend"] == {"Colours": tests["Colours"], "Counting": tests["Counting"]},
      "under the grid: the test prompts used, written out")
import json as _json
check(not any(x in _json.dumps(sm.ui_gen_status()) for x in ("a secret prompt text", "my own secret line"))
      and not any("secret" in s for s in said), "a user's own prompts are in neither the status nor the log")
tags = [t for t in sm._gen["cmp"].values() if t["run"] == r["run"]]
check({t["row"] for t in tags} == {x["key"] for x in st["rows"]}, "every image carries the row it belongs to")


def why(body):
    try:
        sm.ui_gen_compare(dict({"settings": O, "encoders": TES[:2], "seeds": 1}, **body))
        return ""
    except sm.UiError as err:
        return str(err)


sent.clear()
check("at most 6 prompts" in why({"own": ["x%d" % i for i in range(6)]})
      and "72 images. Confirm" in why({"encoders": TES + ["d", "e", "f"], "seeds": 4, "tests": ["Colours", "Counting"]})
      and "at most 200" in why({"encoders": TES + ["d", "e", "f"], "seeds": 4, "tests": ["Colours", "Counting"],
                                "cfg": {"from": 3, "to": 5, "step": 1}})
      and "Prompt box is empty" in why({"settings": dict(O, positive="  ")})
      and "Unknown test prompt" in why({"tests": ["Nope"]})
      and "at least one prompt" in why({"screen": False}) and not sent,
      "too many prompts or images, an empty prompt above, an unknown test or no prompt at all: refused, nothing sent")

# Blind picks: one winner per row, changeable until the names are shown, then fixed
sm.ui_gen_compare({"settings": O, "encoders": TES, "seeds": 2})
rows = [x["key"] for x in sm.ui_gen_status()["compare"]["rows"]]
sm.ui_gen_compare_pick({"row": rows[0], "letter": "B"})
sm.ui_gen_compare_pick({"row": rows[1], "letter": "A"})
sm.ui_gen_compare_pick({"row": rows[1], "letter": "C"})
check(sm.ui_gen_status()["compare"]["picks"] == {rows[0]: "B", rows[1]: "C"}, "a pick per row; picking again changes it")
sm.ui_gen_compare_pick({"row": rows[0], "letter": None})
check(sm.ui_gen_status()["compare"]["picks"] == {rows[1]: "C"}, "and a pick can be taken back")


def pick_refused(body):
    try:
        sm.ui_gen_compare_pick(body)
        return ""
    except sm.UiError as err:
        return str(err)


check("Unknown row" in pick_refused({"row": "9/9", "letter": "A"}) and "Unknown letter" in pick_refused({"row": rows[0], "letter": "Z"}),
      "a row or letter that is not there: refused")
sm.ui_gen_compare_reveal()
check("stay as they are" in pick_refused({"row": rows[0], "letter": "A"}) and sm.ui_gen_status()["compare"]["picks"] == {rows[1]: "C"},
      "after Show which is which the picks are fixed: the tally stays a blind one")
# 0.88.3 (the author pressed Show which is which by accident): the names can be hidden again, and picking works again
sm.ui_gen_compare_hide()
st = sm.ui_gen_status()["compare"]
check(st["names"] is None and st["peeked"] and not pick_refused({"row": rows[0], "letter": "A"}),
      "Hide the names again: blind again, picks can change, and the screen knows the names were seen once")
check('id="steps"' in C and "rv.disabled = picking && left > 0" in C and "Show which is which (\" + rowsLeft + \")" in C
      and 'if (document.getElementById("reveal").disabled) return;' in C,
      "0.88.4: the steps in order, and Show which is which stays grey until every row has a pick")
check('id="hide"' in C and '"gen-compare-hide"' in C and "confirm(" in C and "no longer fully blind" in C
      and "gen-compare-hide" in sm.UI_ACTIONS, "the screen asks before showing the names, and has a button to hide them again")
sm.ui_gen_compare({"settings": O, "encoders": TES[:2], "seeds": 1, "blind": False})
check("not blind" in pick_refused({"row": "0/1000", "letter": "A"}), "a comparison that is not blind has nothing to pick blind")
try:
    sm.ui_gen_compare_hide(); hide_refused = False
except sm.UiError:
    hide_refused = True
check(hide_refused, "nor names to hide")
# 0.97.0: the tips per base model are shipped data the page shows (COMPARE_TIPS), no longer text inside the page
GT = G + " ".join(line for tip in sm.COMPARE_TIPS.values() for line in tip["lines"])
check('id="cmp-screen" checked' in C and 'id="cmp-tests"' in C and 'id="cmp-own"' in C and "comparePrompts()" in C
      and "opts.compare_tests" in C and "<b>Tip:</b> tick the text encoder the model was made with" in C and "user-select:all" in GT and "p.problem" in C,
      "setting up: the prompt above, the test prompts, own prompts, the tip, and the limit before starting")
check('"gen-compare-pick"' in C and "pick(" in C and "leaves your picks off" in C and 'id="legend"' in C and "Your blind picks" in C
      and "c.rows.forEach" in C and "c.legend" in C and "gen-compare-pick" in sm.UI_ACTIONS,
      "the comparison's screen: picks and their tally, the test prompts under the grid, and the sheet by rows")
sm.comfy_request = lambda path, *a, **k: [] if path == "/embeddings" else {
    k2: {"input": {"required": {"ckpt_name": [["m"]], "sampler_name": [["s"]], "scheduler": [["n"]]}}}
    for k2 in ("CheckpointLoaderSimple", "KSampler") if path == "/object_info/" + k2}
opt = sm.ui_gen_options()
check(opt["compare_tests"] == [[n, x, sm.COMPARE_TEST_KIND.get(n, "encoders"), sm.COMPARE_TEST_FRAME.get(n, "")]
                               for n, x in sm.COMPARE_TESTS]
      and [n for n, _x, k, _f in opt["compare_tests"] if k == "checkpoints"] == ["Full body", "In motion", "Scenery", "Overlap"]
      and opt["turbo_words"] == list(sm.TURBO_WORDS),
      "the screen gets the test prompts, each marked for encoders or checkpoints, and the words that hint at turbo")
sm.comfy_request = fake_comfy

# 0.87.2 (the author: "I can't see whether it is done"): the screens tell busy, done and stopped apart
sm.ui_gen_compare({"settings": O, "encoders": TES, "seeds": 4})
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
# 0.89.0 (the author: "one prompt through all checkpoints, against the base Anima"): checkpoints compared the same way
CKS = ["anima-base.safetensors", "mix-one.safetensors", "mix-two.safetensors", "a-turbo.safetensors",
       "e.safetensors", "f.safetensors", "g.safetensors"]
sent.clear()
said.clear()
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    r = sm.ui_gen_compare({"settings": O, "what": "checkpoints", "checkpoints": CKS, "seeds": 2, "blind": False})
finally:
    builtins.print = orig
got = [(g["1"]["inputs"]["ckpt_name"], g["11"]["inputs"]["clip_name"], g["6"]["inputs"]["seed"]) for g in sent]
check(r["queued"] == 14 and got == [(ck, "base.safetensors", s) for ck in CKS for s in (1000, 1001)],
      "7 checkpoints (more than the 6 encoders allowed): each loaded once, the text encoder from the screen for all")
st = sm.ui_gen_status()["compare"]
check(st["what"] == "checkpoints" and st["letters"] == list("ABCDEFG") and st["names"]["A"] == CKS[0],
      "the status says what is compared; letters go past F")
check(any("comparing 7 checkpoints over 1 prompt(s) and 2 seed(s)" in s and "text encoder base.safetensors" in s for s in said)
      and not any("a secret prompt text" in s for s in said), "the log names the checkpoint comparison, never the prompt")


def ck_why(body):
    try:
        sm.ui_gen_compare(dict({"settings": O, "seeds": 1}, **body))
        return ""
    except sm.UiError as err:
        return str(err)


sent.clear()
check("at least two checkpoints" in ck_why({"what": "checkpoints", "checkpoints": CKS[:1]})
      and "at most 200" in ck_why({"what": "checkpoints", "checkpoints": ["c%d" % i for i in range(201)]})
      and "Compare text encoders or checkpoints" in ck_why({"what": "loras", "loras": CKS})
      and "at most 6 text encoders" in ck_why({"encoders": ["e%d" % i for i in range(7)]}) and not sent,
      "too few or too many checkpoints, or something else to compare: refused, nothing sent")
check('id="cmp-what-ck"' in C and "info.turbo" in C and "For checkpoints: how they look" in C
      and 'compareTicked("checkpoints")' in C and "qwen_image_vae" in GT
      and "score_1, score_2, score_3, artist name, " in GT and "chromatic aberration" in GT and "SMACLE adds " in GT,
      "setting up: encoders or checkpoints, a turbo hint, the test prompts grouped, Anima's base settings in the tip")
check("function openAt(row, letter)" in C and ".lightbox {" in C and 'target="_blank"' not in C and C.count("openAt(") >= 4,
      "0.89.4: full size floats over the comparison's screen, as in Generate, instead of opening a tab")
check('c.what === "checkpoints" ? "checkpoint" : "encoder"' in C, "the comparison's screen speaks of checkpoints when it compares them")
# 0.90.0 (the author, 6 December 2026: "it would be nice if these worked together"): checkpoints and text encoders
# crossed, at most 4 x 4; a letter per checkpoint and a digit per encoder ("C2"), one block per encoder
CK4, TE4 = CKS[:3], TES[:2]
sent.clear()
said.clear()
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    r = sm.ui_gen_compare({"settings": O, "what": "both", "checkpoints": CK4, "encoders": TE4, "seeds": 2})
finally:
    builtins.print = orig
got = [(g["1"]["inputs"]["ckpt_name"], g["11"]["inputs"]["clip_name"], g["6"]["inputs"]["seed"]) for g in sent]
check(r["queued"] == 12 and got == [(ck, te, s) for ck in dict.fromkeys(x[0] for x in got) for te in dict.fromkeys(x[1] for x in got)
                                    for s in (1000, 1001)] and {x[0] for x in got} == set(CK4) and {x[1] for x in got} == set(TE4),
      "3 checkpoints x 2 encoders x 2 seeds: 12 jobs, each checkpoint loaded once, every pair with the same seeds")
st = sm.ui_gen_status()["compare"]
check(st["what"] == "both" and st["names"] is None and st["axes"] is None
      and st["letters"] == ["A1", "B1", "C1", "A2", "B2", "C2"], "blind: codes such as C2, in one block per encoder")
pair = {}
ids = sorted((pid for pid, t in sm._gen["cmp"].items() if t["run"] == r["run"]), key=lambda x: int(x[1:]))
for g, pid in zip(sent, ids):
    pair.setdefault((g["1"]["inputs"]["ckpt_name"], g["11"]["inputs"]["clip_name"]), set()).add(sm._gen["cmp"][pid]["letter"])
codes = {k: next(iter(v)) for k, v in pair.items() if len(v) == 1}
check(len(codes) == 6 and len({c[0] for c in codes.values()}) == 3
      and all(codes[(ck, TE4[0])][0] == codes[(ck, TE4[1])][0] for ck in CK4)
      and all(codes[(CK4[0], te)][1] == codes[(CK4[2], te)][1] for te in TE4),
      "a checkpoint keeps its letter with every encoder, an encoder its digit with every checkpoint")
rv = sm.ui_gen_compare_reveal()
check(all(rv["axes"][code[0]] == ck and rv["axes"][code[1]] == te and rv["names"][code] == ck + " + " + te
          for (ck, te), code in codes.items()) and sm.ui_gen_status()["compare"]["axes"] == rv["axes"],
      "Show which is which: every letter and digit named, and each pair")
check(any("comparing 3 checkpoints x 2 text encoders over 1 prompt(s) and 2 seed(s)" in s for s in said)
      and not any("a secret prompt text" in s for s in said), "the log names the crossed comparison, never the prompt")
sent.clear()
check("at most 4 checkpoints" in ck_why({"what": "both", "checkpoints": ["c%d" % i for i in range(5)], "encoders": TE4})
      and "at most 4 text encoders" in ck_why({"what": "both", "checkpoints": CK4, "encoders": ["e%d" % i for i in range(5)]})
      and "at least two text encoders" in ck_why({"what": "both", "checkpoints": CK4, "encoders": TE4[:1]})
      and "at least two checkpoints" in ck_why({"what": "both", "checkpoints": CK4[:1], "encoders": TE4})
      and "at most 200" in ck_why({"what": "both", "checkpoints": ["c%d" % i for i in range(4)],
                                   "encoders": ["e%d" % i for i in range(4)], "seeds": 4, "tests": ["Colours", "Scenery", "Overlap"]})
      and not sent, "crossed: 2 to 4 of each, and at most 200 images; otherwise refused, nothing sent")
check('id="cmp-what-both"' in C and "data-kind" in C and 'compareTicked("encoders")' in C,
      "setting up: a third choice, both lists ticked at once")
check("c.axes" in C and "Per checkpoint" in C and "Per text encoder" in C, "the comparison's screen tallies per checkpoint and per encoder")
# 0.92.0 (the author: "I do not look technically, but I can see what is off"): a red cross per image for a flaw, the
# start of the red-cross plan; kept like the picks (fixed once the names of a blind comparison are shown)
sent.clear()
r = sm.ui_gen_compare({"settings": O, "what": "both", "checkpoints": CK4, "encoders": TE4, "seeds": 1})
st = sm.ui_gen_status()["compare"]
row, (l1, l2) = st["rows"][0]["key"], st["letters"][:2]
check(st["flaws"] == {}, "a new comparison has no crosses")
# 0.93.0 (the author: "I would like to set several crosses"): crosses on the spot of the flaw, as many as wanted
sm.ui_gen_compare_flaw({"row": row, "letter": l1, "x": 0.25, "y": 0.5})
sm.ui_gen_compare_flaw({"row": row, "letter": l1, "x": 0.75, "y": 0.1})
sm.ui_gen_compare_flaw({"row": row, "letter": l2, "x": 0.5, "y": 0.5})
check(sm.ui_gen_status()["compare"]["flaws"] == {row + "|" + l1: [[0.25, 0.5], [0.75, 0.1]], row + "|" + l2: [[0.5, 0.5]]},
      "several crosses per image, each at its own spot")
sm.ui_gen_compare_flaw({"row": row, "letter": l1, "remove": 0})
sm.ui_gen_compare_flaw({"row": row, "letter": l2, "undo": True})
check(sm.ui_gen_status()["compare"]["flaws"] == {row + "|" + l1: [[0.75, 0.1]]},
      "a mark removed by its number, X removes the last one; an image without marks drops out")
# 0.94.0: a word per mark, on adding or afterwards by its number (0.95.0: numbered rings, "marks", instead of crosses)
sm.ui_gen_compare_flaw({"row": row, "letter": l2, "x": 0.3, "y": 0.3, "label": "  hands  "})
sm.ui_gen_compare_flaw({"row": row, "letter": l1, "index": 0, "label": "hair"})
check(sm.ui_gen_status()["compare"]["flaws"] == {row + "|" + l1: [[0.75, 0.1, "hair"]], row + "|" + l2: [[0.3, 0.3, "hands"]]},
      "a word kept with its mark, trimmed")
sm.ui_gen_compare_flaw({"row": row, "letter": l1, "index": 0, "label": ""})
check(sm.ui_gen_status()["compare"]["flaws"][row + "|" + l1] == [[0.75, 0.1]], "an empty word takes the word away, not the mark")
def flaw_why(body):
    try:
        sm.ui_gen_compare_flaw(body)
        return ""
    except sm.UiError as err:
        return str(err)


check("Unknown row" in flaw_why({"row": "9/9", "letter": l1, "x": .5, "y": .5})
      and "Unknown" in flaw_why({"row": row, "letter": "Z9", "x": .5, "y": .5})
      and "spot" in flaw_why({"row": row, "letter": l1, "x": 1.5, "y": .5})
      and "spot" in flaw_why({"row": row, "letter": l1, "x": "a", "y": .5})
      and "short" in flaw_why({"row": row, "letter": l1, "x": .5, "y": .5, "label": "w" * (sm.COMPARE_MAX_WORD + 1)})
      and "Unknown mark" in flaw_why({"row": row, "letter": l1, "index": 9, "label": "a"}),
      "a mark only on an image of this comparison, and inside it, with a short word")
sm.ui_gen_compare_reveal()
check("stay as they are" in flaw_why({"row": row, "letter": l2, "x": .5, "y": .5}), "fixed once the names are shown, like the picks")
r = sm.ui_gen_compare({"settings": O, "what": "checkpoints", "checkpoints": CKS[:2], "seeds": 1, "blind": False})
st = sm.ui_gen_status()["compare"]
sm.ui_gen_compare_flaw({"row": st["rows"][0]["key"], "letter": "A", "x": 0.1, "y": 0.9})
check(sm.ui_gen_status()["compare"]["flaws"] == {st["rows"][0]["key"] + "|A": [[0.1, 0.9]]}, "in a comparison that is not blind, crosses work too")
check("gen-compare-flaw" in sm.UI_ACTIONS and "function lbKey" in C and "ArrowRight" in C and "shiftKey" in C
      and "ctrlKey" in C and '"x"' in C and "Your marks" in C and "function lbClickImage" in C and "contentRect" in C
      and "saveGrid(true)" in C and "Images without a mark" in C and ">Save with my picks and marks<" in C and 'id="lbword"' in C
      and 'id="lbdel"' in C and "function lbSelected" in C and '"Delete"' in C and "notesOf" in C and "g.arc(" in C
      and "lbKey(e2, true)" in C,
      "the screen: keys in the full-size view, numbered marks with a word, Delete, X for the last one, a tally, the judged sheet")

# 0.96.0 (the author, 6 Dec: "sometimes composition has a big effect"; Overlap at 1216 x 832 cut off a head): each test
# prompt has the frame it was written for, and on request it is made in that frame (width and height swapped)
check(set(sm.COMPARE_TEST_FRAME) <= set(dict(sm.COMPARE_TESTS)) and set(sm.COMPARE_TEST_FRAME.values()) == {"standing", "lying"}
      and sm.COMPARE_TEST_FRAME["Full body"] == "standing" and sm.COMPARE_TEST_FRAME["Overlap"] == "standing"
      and sm.COMPARE_TEST_FRAME["Scenery"] == "lying" and "Tags only" not in sm.COMPARE_TEST_FRAME,
      "a frame per test prompt: standing, lying, or none when either fits")
L = dict(O, width=1216, height=832)
TESTS = ["Full body", "Scenery", "Tags only"]


def sizes_sent(body):
    del sent[:]
    said.clear()
    builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
    try:
        sm.ui_gen_compare(body)
    finally:
        builtins.print = orig
    return [(g["5"]["inputs"]["width"], g["5"]["inputs"]["height"]) for g in sent]


got = sizes_sent({"settings": L, "what": "checkpoints", "checkpoints": ["a.safetensors", "b.safetensors"], "seeds": 1,
                  "blind": False, "tests": TESTS})
rows = sm.ui_gen_status()["compare"]["rows"]
check(got == [(1216, 832)] * 8 and all(r["size"] == [1216, 832] and "own_frame" not in r for r in rows),
      "without the tick every prompt keeps the screen's size")
got = sizes_sent({"settings": L, "what": "checkpoints", "checkpoints": ["a.safetensors", "b.safetensors"], "seeds": 1,
                  "blind": False, "tests": TESTS, "own_frame": True})
rows = sm.ui_gen_status()["compare"]["rows"]
check(got == [(1216, 832), (832, 1216), (1216, 832), (1216, 832)] * 2,
      "with the tick a standing test is made standing; your prompt, a lying test and one that fits either keep the size")
check([(r["label"], r["size"], r.get("own_frame", False)) for r in rows]
      == [("Your prompt", [1216, 832], False), ("Full body", [832, 1216], True), ("Scenery", [1216, 832], False),
          ("Tags only", [1216, 832], False)],
      "each row says its size, and which one is in its own frame")
check(any("1 test prompt(s) in their own frame, at 832x1216 instead of 1216x832" in x for x in said)
      and not any("a secret prompt text" in x for x in said), "the log says so, never the prompt (rule 5)")
got = sizes_sent({"settings": dict(O, width=1024, height=1024), "what": "checkpoints", "screen": False,
                  "checkpoints": ["a.safetensors", "b.safetensors"], "seeds": 1, "tests": TESTS, "own_frame": True})
check(got == [(1024, 1024)] * 6 and not any("own frame" in x for x in said), "a square size stays square")
got = sizes_sent({"settings": dict(L, width=832, height=1216, scale=1.5), "what": "checkpoints", "screen": False,
                  "checkpoints": ["a.safetensors", "b.safetensors"], "seeds": 1, "tests": TESTS, "own_frame": True})
rows = sm.ui_gen_status()["compare"]["rows"]
check(got[:3] == [(1248, 1824), (1824, 1248), (1248, 1824)]
      and [r["size"] for r in rows] == [[1248, 1824], [1824, 1248], [1248, 1824]] and rows[1].get("own_frame"),
      "a lying test from a standing size turns too, Scale included: the row's size is the size the image is made at")
check("function compareFrames" in C and 'id="cmp-own-frame"' in C and 'own_frame: byId("cmp-own-frame").checked' in C
      and "a head or feet may fall off the edge" in C and "tagframe" in C and "compareFrames();" in C,
      "setting up: the frame next to each test, a warning when it does not fit the size, and the tick")
check("function frameNote" in C and "own frame" in C and "rowH[i]" in C and "iw - g.lineWidth" in C and "aspect-ratio:" in C,
      "the comparison's screen and sheet: a row in its own frame says so, and the sheet draws each image in its own shape")

# 0.96.1 (seen on 8 Dec 2026: with only Overlap ticked and "own frame" on, the card still said "the other prompts at
# 1216 x 832"). A text check of compareFrames() in the page source, not run in a browser: the half sentence about the
# other prompts must depend on a count of them (the screen's prompt, own prompts, and ticked tests that are not turned).
fn = C[C.index("function compareFrames"):C.index("function comparePrompts")]
others = re.search(r"const others = ([^;]+);", fn)
tail = fn[fn.index("the other prompts at") - 60:fn.index("the other prompts at")] if "the other prompts at" in fn else ""
check(others is not None and "p.screen" in others.group(1) and "p.own.length" in others.group(1)
      and "p.tests" in others.group(1) and "off" in others.group(1) and "(others && !own ?" in tail,
      "setting up: 'the other prompts at ...' only when there are other prompts (text check of the page source)")
finish()
