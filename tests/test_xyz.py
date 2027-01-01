"""The comparison over all checkpoints (1.3.0): types with their own text encoder and VAE, settings and CFG in steps per type
(1.5.0; requests without them, "best" and "same", still work), quality tags per type (rule 5), blind, the number of images, Stop,
a picture dropped on the page, the ticker, and the view of the result (1.4.0). ComfyUI is a fake here; no instance,
no internet. With Playwright and Chromium installed the page is also opened in a headless browser."""
import base64
import builtins
import contextlib
import http.server
import io
import itertools
import json
import os
import re
import shutil
import struct
import subprocess
import threading
import zlib

from _helpers import browser_skipped, check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
sm.comfy_answers = lambda *a, **k: True
sm._web = lambda *a, **k: (503, {}, b"")                    # nothing goes to the internet
sm._gpu_info, sm._attention, sm._ensure_ws = lambda: None, lambda: None, lambda: None
sm.get_instances = lambda: [{"id": 7, "dph_total": 0.4}]
sm._tunnel.update(instance="7", ready=True)

ANIMA = ["anima-%02d.safetensors" % i for i in range(1, 13)] + ["anima-turbo.safetensors", "anima-aio.safetensors"]
ILL, FLUX, ODD = "illustrious.safetensors", "flux-dev.safetensors", "mystery.safetensors"
ALL = ANIMA + [ILL, FLUX, ODD]
known = {n: {"base": "Anima", "name": n[:-12], "page": None} for n in ANIMA}
known.update({ILL: {"base": "Illustrious", "name": "Ill", "page": None}, FLUX: {"base": "Flux.1 D", "name": "Flux", "page": None}})
SAMPLERS, SCHEDULERS = ["euler_ancestral", "euler", "er_sde", "dpmpp_2m"], ["normal", "simple", "karras"]
OUT = HOME / "images"
OUT.mkdir()
sm.save_settings({"model_info": known, "outputs_folder": str(OUT), "checkpoint_presets": {
    "types": {"Anima": {"values": {"sampler": "er_sde", "scheduler": "simple", "steps": "30", "cfg": "4", "clip_skip": 1,
                                   "width": "1536", "height": "1536"}}},
    "models": {"name:anima-01.safetensors": {"label": "anima-01.safetensors", "values": {
        "sampler": "euler", "scheduler": "beta57", "steps": "44", "cfg": "3.5", "clip_skip": 1, "width": "832", "height": "1216"}}}}})
SECRET, NEG = "my very private prompt", "my private negative"
O = dict(sm.GEN_DEFAULTS, model=ANIMA[1], text_encoder="qwen.safetensors", te_type="cosmos", vae="qwen_vae.safetensors",
         sampler="dpmpp_2m", scheduler="karras", steps=21, cfg=6, clip_skip=2, width=832, height=1216, seed=100,
         positive=SECRET, negative=NEG)
PARTS = {"Anima": {"text_encoder": "qwen.safetensors", "te_type": "cosmos", "vae": "qwen_vae.safetensors"}}

sent, calls, counter, queue = [], [], itertools.count(1), {"running": [], "waiting": []}
refuse = {"model": None}


def fake_comfy(path, payload=None, timeout=15, raw=False):
    calls.append((path, payload))
    if path == "/prompt":
        g = payload["prompt"]
        if g["1"]["inputs"]["ckpt_name"] == refuse["model"]:
            raise sm.UiError("ComfyUI refused: not in list")
        pid = "p%d" % next(counter)
        sent.append((pid, g))
        queue["waiting"].append(pid)
        return {"prompt_id": pid}
    if path == "/queue" and payload:
        queue["waiting"] = [p for p in queue["waiting"] if p not in payload["delete"]]
    if path == "/queue":
        return {"queue_running": [[0, p] for p in queue["running"]], "queue_pending": [[0, p] for p in queue["waiting"]]}
    if path == "/interrupt":
        queue["running"] = [p for p in queue["running"] if p != payload["prompt_id"]]
    if path.startswith("/object_info/"):
        lists = {"CheckpointLoaderSimple": {"ckpt_name": [ALL]}, "KSampler": {"sampler_name": [SAMPLERS], "scheduler": [SCHEDULERS]},
                 "CLIPLoader": {"clip_name": [["qwen.safetensors", "t5xxl.safetensors", "qwen-b.safetensors"]], "type": [["stable_diffusion", "cosmos", "flux"]]},
                 "VAELoader": {"vae_name": [["qwen_vae.safetensors", "ae.safetensors"]]}, "SaveImageWebsocket": {},
                 "LoraLoader": {"lora_name": [["detail.safetensors", "generate-only.safetensors"]]},
                 "UpscaleModelLoader": {"model_name": [["4x-final.pth", "2x-soft.pth"]]}}
        node = path.rsplit("/", 1)[1]
        return {node: {"input": {"required": lists[node]}}} if node in lists else {}
    return [] if path == "/embeddings" else {}


sm.comfy_request = fake_comfy
said = []


def safe(fn, *args):
    """The function's answer, or the exception, so a check on an older SMACLE fails instead of ending the run."""
    orig = builtins.print
    builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
    try:
        return fn(*args)
    except Exception as err:
        return "%s: %s" % (type(err).__name__, err)
    finally:
        builtins.print = orig


def run(settings=None, **body):
    """Start a comparison of checkpoints; {checkpoint: [its graphs]} and SMACLE's answer."""
    sent.clear()
    sm._gen["ours"].clear()
    sm._compare.clear()
    queue.update(running=[], waiting=[])
    full = dict({"settings": settings or O, "what": "checkpoints", "seeds": 1, "groups": PARTS, "mode": "same"}, **body)
    answer = safe(lambda: sm.ui_gen_compare(full))
    graphs = {}
    for _pid, g in sent:
        graphs.setdefault(g["1"]["inputs"]["ckpt_name"], []).append(g)
    return graphs, answer


def action(name, body=None):
    return safe(lambda: sm.UI_ACTIONS[name](body or {}))


def ks(g):
    k = g["6"]["inputs"]
    return (k["sampler_name"], k["scheduler"], k["steps"], k["cfg"], g["5"]["inputs"]["width"], g["5"]["inputs"]["height"])


# 1. An encoder only goes to the type it was chosen for ----------------------------------------------------------------------
G, a = run(checkpoints=ALL)
check(set(G) == set(ANIMA + [ILL, ODD]) and all("11" in G[n][0] and G[n][0]["11"]["inputs"] == {"clip_name": "qwen.safetensors", "type": "cosmos"}
                                              and G[n][0]["12"]["inputs"]["vae_name"] == "qwen_vae.safetensors" for n in ANIMA if "aio" not in n),
      "14 Anima, 1 Illustrious, 1 unknown and 1 Flux checkpoint: every Anima one gets Anima's encoder, type and VAE")
check(set(G) >= {ILL, ODD, "anima-aio.safetensors"} and not any("11" in G[n][0] or "12" in G[n][0] for n in (ILL, ODD, "anima-aio.safetensors") if n in G),
      "Illustrious, an unknown one and an all-in-one file use their own: never another type's encoder or VAE")
wrong = {"Illustrious": {"text_encoder": "@checkpoint", "te_type": "cosmos", "vae": "@checkpoint"}}
G, a = run(checkpoints=[ANIMA[0], ILL], groups=dict(PARTS, **wrong))
check(ILL in G and "11" not in G[ILL][0] and "@checkpoint" not in json.dumps(G), "\"From the checkpoint\" is never sent as a file name")

# 2. A type that misses a part is not made; the rest is ------------------------------------------------------------------------
G, a = run(checkpoints=[ANIMA[0], ILL, FLUX])
st = safe(sm.ui_gen_status)["compare"] or {}
check(isinstance(a, dict) and a["queued"] == 2 and FLUX not in G and st.get("na") == [
    {"name": FLUX, "reason": "Flux.1 D needs its own text encoder and VAE, and none was chosen"}] and st.get("letters") == ["A", "B"],
      "Flux without an encoder and VAE: N/A with the reason, and the other two are made: %r" % (st.get("na"),))
G, a = run(checkpoints=[ANIMA[0], ILL, FLUX], groups=dict(PARTS, **{"Flux.1 D": {"text_encoder": "t5xxl.safetensors", "vae": "ae.safetensors"}}))
check("encoder type" in str((safe(sm.ui_gen_status)["compare"] or {}).get("na")), "an encoder without its type is a missing part too")
G, a = run(checkpoints=ANIMA[:2], groups={})
check("None of the ticked checkpoints can be made" in str(a) and not sent, "nothing left to make: refused, nothing sent")

# 3. "Each with its own settings": this model's saved settings, its type's, SMACLE's starting settings, the screen's -----------------------
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL, ODD], mode="best")
got = {n: ks(g[0]) for n, g in G.items()}
check(got.get(ANIMA[0]) == ("euler", "karras", 44, 3.5, 832, 1216),
      "saved for this model comes first (its scheduler beta57 is not on the instance, so the screen's is used): %r" % (got.get(ANIMA[0]),))
check(got.get(ANIMA[1]) == ("er_sde", "simple", 30, 4.0, 1264, 1856),
      "then saved for the type, its 1536 x 1536 pixels in the screen's frame, sides a multiple of 16: %r" % (got.get(ANIMA[1]),))
check(got.get(ILL) == ("euler_ancestral", "normal", 25, 5.5, 832, 1216) and G[ILL][0]["2"]["inputs"]["stop_at_clip_layer"] == -2,
      "then SMACLE's starting settings for the type: %r" % (got.get(ILL),))
check(got.get(ODD) == ("dpmpp_2m", "karras", 21, 6.0, 832, 1216), "and else the screen's: %r" % (got.get(ODD),))
plan = action("gen-compare-plan", {"settings": O, "what": "checkpoints", "checkpoints": [ANIMA[0], ANIMA[12], ILL, FLUX], "groups": PARTS, "mode": "best", "seeds": 1})
cols = {c["name"]: c for c in plan["columns"]} if isinstance(plan, dict) else {}
check(cols and "this model" in cols[ANIMA[0]]["source"] and "beta57 is not on this instance" in " ".join(cols[ANIMA[0]]["notes"])
      and "the type Anima" in cols[ANIMA[12]]["source"] and "turbo" in " ".join(cols[ANIMA[12]]["notes"])
      and "starting settings for Illustrious" in cols[ILL]["source"] and cols[FLUX]["na"] and plan["total"] == 3 and plan["price"] == 0.4,
      "before Start the page is told per checkpoint what it gets, from where, and what will not be made")
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL, ODD], mode="same")
check(G and {ks(g[0]) for g in G.values()} == {("dpmpp_2m", "karras", 21, 6.0, 832, 1216)}, "\"Same for all\": the screen's settings for every one")
kept = sm.load_settings()
sm.set_settings(checkpoint_presets={"types": {}, "models": {}})
G, a = run(checkpoints=[ANIMA[1], ANIMA[12]], mode="best")
got = {n: ks(g[0])[:4] for n, g in G.items()}
check(got == {ANIMA[1]: ("er_sde", "normal", 35, 4.5), ANIMA[12]: ("er_sde", "normal", 10, 1.0)},
      "nothing saved: a turbo file gets the type's own turbo starting settings, the others the normal ones: %r" % got)
sm.save_settings(kept)

# 4. CFG in steps: rows, and it replaces the CFG in both ways -----------------------------------------------------------------------
for mode in ("best", "same"):
    G, a = run(dict(O, hires_passes=1, hires=[{"upscaler": "", "factor": 1.25, "denoise": 0.3, "steps": "", "cfg": "9"}]), checkpoints=[ANIMA[0], ILL], mode=mode, seeds=2,
               cfg={"from": "3", "to": 4, "step": 0.5})
    rows = (safe(sm.ui_gen_status)["compare"] or {}).get("rows") or []
    check(len(rows) == 6 and [(r["seed"], r.get("cfg")) for r in rows] == [(s, c) for s in (100, 101) for c in (3, 3.5, 4)]
          and len({r["key"] for r in rows}) == 6 and G and all([g["6"]["inputs"]["cfg"] for g in gs] == [3, 3.5, 4] * 2
                                                      and all(g["106"]["inputs"]["cfg"] == g["6"]["inputs"]["cfg"] for g in gs) for gs in G.values()),
          "%s: 2 seeds x CFG 3, 3.5 and 4 are 6 rows, and every checkpoint gets that CFG, the hires pass too" % mode)
row = rows[1]["key"] if rows else ""
check(action("gen-compare-pick", {"row": row, "letter": "A"}) == {"picks": {row: "A"}}, "a pick is per row, so per CFG")
bad = [run(checkpoints=[ANIMA[0], ILL], cfg=c)[1] for c in ({"from": 0, "to": 5, "step": 1}, {"from": 5, "to": 31, "step": 1}, {"from": 5, "to": 4, "step": 1},
       {"from": 1, "to": 5, "step": 0}, {"from": "x", "to": 5, "step": 1}, {"from": "nan", "to": "nan", "step": 1}, {"from": 1, "to": 30, "step": 0.1}, {"from": 1})]
check(all(str(b).startswith("UiError: CFG in steps") for b in bad) and not sent, "a CFG outside SMACLE's limits, or too many steps: refused: %r" % bad[-2])
G, a = run(what="encoders", encoders=["qwen.safetensors", "qwen-b.safetensors"], checkpoints=[], groups=None, cfg={"from": 4, "to": 5, "step": 1})
check(len(sent) == 4 and {g["6"]["inputs"]["cfg"] for _p, g in sent} == {4, 5}, "CFG in steps works for text encoders as well")

# 5. The number of images, and letters past L and past Z -----------------------------------------------------------------------------
G, a = run(checkpoints=ANIMA[:13] + [ILL], seeds=1)
check((safe(sm.ui_gen_status)["compare"] or {}).get("letters") == list("ABCDEFGHIJKLMN"), "14 checkpoints: A to N")
many = ["m%03d.safetensors" % i for i in range(70)]
G, a = run(checkpoints=many)
check("70 images. Confirm" in str(a) and not sent, "above 64 images SMACLE wants the number confirmed: %r" % (a,))
G, a = run(checkpoints=many, confirmed=64)
check("Confirm" in str(a) and not sent, "and exactly that number")
G, a = run(checkpoints=many, confirmed=70)
L = (safe(sm.ui_gen_status)["compare"] or {}).get("letters") or []
check(len(G) == 70 and L[:3] == ["A", "B", "C"] and L[25:28] == ["Z", "AA", "AB"] and L[-1] == "BR" and len(set(L)) == 70,
      "70 checkpoints: A to Z, then AA, in that order")
G, a = run(checkpoints=many, seeds=3, confirmed=210)
check("at most 200" in str(a) and not sent, "more than 200 images: refused")
G, a = run(checkpoints=many[:50], seeds=4, confirmed=200)
pids = [p for p, _g in sent]
check(len(pids) == 200 and set(pids) <= set(sm._gen["ws_saves"]) and set(pids) <= set(sm._gen["spec"]), "200 images at once: all are kept track of")
safe(lambda: sm._queue_job(O, 1, 1))
check(set(pids) <= set(sm._gen["ws_saves"]), "one job more does not push out a waiting one, whose image would be lost")
sm._gen["results"][:] = [{"path": "Text2Img/%s.png" % p, "seed": 1, "cmp": sm._gen["cmp"][p]} for p in pids]
state = safe(lambda: sm.ui_compare_state())
check(isinstance(state, dict) and len(state["results"]) == 200 and state["compare"]["made"] == 200 and len(sm.ui_gen_status()["results"]) == 60,
      "the comparison's page gets all 200 images, not only the last 60")
sm._gen["results"].clear()

# 6. Rule 5: only what stands in the boxes on the screen is added ---------------------------------------------------------------------
tests = dict(sm.COMPARE_TESTS)
G, a = run(checkpoints=[ANIMA[1], ILL])
check(G and all(g[0]["3"]["inputs"]["text"] == SECRET and g[0]["4"]["inputs"]["text"] == NEG for g in G.values()),
      "empty boxes: exactly your prompt and your negative prompt, for every type")
boxes = {"Anima": dict(PARTS["Anima"], before="best quality, score_7, newest, safe,", negative="worst quality"), "Illustrious": {"before": "masterpiece,"}}
G, a = run(checkpoints=[ANIMA[1], ILL], groups=boxes, tests=["Colours"])
text = {n: [g["3"]["inputs"]["text"] for g in gs] for n, gs in G.items()}
body = tests["Colours"][len(sm.COMPARE_TEST_HEAD):]
check(text.get(ANIMA[1]) == ["best quality, score_7, newest, safe,\n\n" + SECRET, "best quality, score_7, newest, safe,\n\n" + body]
      and text.get(ILL) == ["masterpiece,\n\n" + SECRET, "masterpiece,\n\n" + body] and G[ANIMA[1]][0]["4"]["inputs"]["text"] == "worst quality\n\n" + NEG
      and G[ILL][0]["4"]["inputs"]["text"] == NEG,
      "a type's box goes before the prompts of that type only, and a test prompt then loses its own start: never two")
G, a = run(checkpoints=[ANIMA[1], ILL], tests=["Colours"], screen=False)
check([G[n][0]["3"]["inputs"]["text"] for n in G and (ANIMA[1], ILL)] == [tests["Colours"], sm.compare_test_text("Colours", "Illustrious")],
      "without text in the boxes a test prompt has its own type's start, once")
known["pony.safetensors"] = {"base": "Pony", "name": "p", "page": None}
sm.set_settings(model_info=known)
G, a = run(checkpoints=["pony.safetensors", ILL], groups={"Pony": {"before": sm.QUALITY_PROMPTS["Pony"]["positive"]}}, tests=["Overlap"], screen=False)
got = G["pony.safetensors"][0]["3"]["inputs"]["text"] if G else ""
check(got.count("score_9") == 1 and "\n\nrating_safe, 2girls" in got, "the safety tag of a test prompt stays when the box has none")
said.clear()
G, a = run(checkpoints=[ANIMA[1], ILL], groups=boxes, own="own secret line", tests=["Colours"])
status = json.dumps(sm.ui_gen_status()) + json.dumps(safe(lambda: sm.ui_compare_state()))
disk = "".join(p.read_text(errors="replace") for p in (HOME / ".smacle").rglob("*") if p.is_file())
check(said and sent and not any(x in " ".join(said) + status + disk for x in (SECRET, NEG, "own secret line")),
      "no prompt in the log, the status or SMACLE's settings on disk")
log = sm._hide_prompts("ComfyUI says: " + (sent[0][1]["3"]["inputs"]["text"] if sent else SECRET))
check(SECRET not in log, "and one that ComfyUI repeats is hidden from the log, with a type's tags before it too")

# 7. Blind: nothing gives a column away --------------------------------------------------------------------------------------------------
orders = set()
for _ in range(12):
    G, a = run(checkpoints=ANIMA[:4] + [ILL], mode="best")
    made = [sm._gen["cmp"][p]["letter"] for p, _g in sent]
    orders.add((tuple(g["1"]["inputs"]["ckpt_name"] for _p, g in sent), made == sorted(made)))
check(len(orders) > 3 and all(ok for _o, ok in orders), "the columns fill in the order of the letters, which is random: not the order of the ticks")
state = json.dumps([safe(lambda: sm.ui_compare_state()), sm.ui_gen_status()])
check(sent and not any(x in state for x in ANIMA + [ILL, "er_sde", "Illustrious", "1264", "saved settings", "qwen"]) and '"names": null' in state,
      "what the pages are told while it is blind holds no name, setting or size of a column")
check("blind" in str(action("gen-compare-sent", {"letter": "A"})), "asking what was sent is refused while the names are hidden")
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL], mode="best", groups=boxes, cfg={"from": 3, "to": 4, "step": 1})
sm.ui_gen_compare_reveal()
names = sm._compare["names"]
facts = {names[letter]: action("gen-compare-sent", {"letter": letter}) for letter in names}
ok = all(isinstance(f, dict) for f in facts.values())
check(ok and dict(facts[ANIMA[1]]["lines"])["Size"] == "1264 x 1856" and dict(facts[ANIMA[1]]["lines"])["CFG"] == "3, 4"
      and "type Anima" in facts[ANIMA[1]]["source"] and facts[ANIMA[1]]["prompts"] == [["Your prompt", G[ANIMA[1]][0]["3"]["inputs"]["text"]]]
      and facts[ILL]["negative"] == G[ILL][0]["4"]["inputs"]["text"], "once the names are shown: the settings and the exact text each one was sent with")
sm.ui_gen_compare_hide()
check("blind" in str(action("gen-compare-sent", {"letter": "A"})), "hidden again: refused again")

# 8. Stop: only this comparison's own jobs -----------------------------------------------------------------------------------------------
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL])
mine = [p for p, _g in sent]
other = safe(lambda: sm._queue_job(O, 1, 1))
queue.update(running=["inference-1"], waiting=["inference-2"] + mine + [other])
calls.clear()
answer = action("gen-compare-stop")
check(answer == "Stopped." and queue == {"running": ["inference-1"], "waiting": ["inference-2", other]} and not any(p == "/interrupt" for p, _b in calls)
      and sm._gen["ours"] == [other], "Stop takes away the comparison's waiting jobs; Inference's and Generate's own job stay: %r" % (queue,))
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL])
mine = [p for p, _g in sent]
queue.update(running=[mine[0]], waiting=mine[1:] + ["inference-2"])
calls.clear()
action("gen-compare-stop")
check([b for p, b in calls if p == "/interrupt"] == [{"prompt_id": mine[0]}] and queue == {"running": [], "waiting": ["inference-2"]},
      "its running job is stopped by its own number")
check("nothing to stop" in str(action("gen-compare-stop")), "nothing left: it says so")
real = sm._queue_job


def stop_halfway(*args, **kw):
    pid = real(*args, **kw)
    if len(sent) == 2:
        sm.UI_ACTIONS["gen-compare-stop"]({})
    return pid


sm._queue_job = stop_halfway
G, a = run(checkpoints=ANIMA[:6])
sm._queue_job = real
check(len(sent) == 2 and not sm._gen["ours"] and not queue["waiting"] and (sm.ui_gen_status()["compare"] or {}).get("waiting") == 0,
      "Stop while it is still being sent: the rest is not sent, and nothing is left in the queue")
G, a = run(checkpoints=[ANIMA[0], ILL], blind=False)
first = sm._compare["run"]
refuse["model"] = ILL
full = {"settings": O, "what": "checkpoints", "seeds": 2, "groups": PARTS, "mode": "same", "blind": False, "checkpoints": [ANIMA[0], ILL]}
queue["waiting"], before = [], list(sm._gen["ours"])
answer = safe(lambda: sm.ui_gen_compare(full))
refuse["model"] = None
check("refused" in str(answer) and not queue["waiting"] and sm._gen["ours"] == before and sm._compare.get("run") == first,
      "ComfyUI refuses one halfway: what was sent is taken back and the comparison before stays on the page")

# 9. Crossed, and a job that fails ---------------------------------------------------------------------------------------------------------
cross = {"what": "both", "encoders": ["qwen.safetensors", "qwen-b.safetensors"], "groups": None, "mode": None}
G, a = run(checkpoints=[ANIMA[0], ILL], **cross)
check("fits one type of checkpoint" in str(a) and not sent, "crossed: an Anima encoder never goes to an Illustrious checkpoint: %r" % (a,))
G, a = run(checkpoints=ANIMA[:2], **cross)
check((sm.ui_gen_status()["compare"] or {}).get("letters") == ["A1", "B1", "A2", "B2"], "crossed within one type works as before")
G, a = run(checkpoints=[ANIMA[0], ILL])
safe(lambda: sm._on_ws_text({"type": "execution_error", "data": {"prompt_id": sent[0][0], "exception_message": "boom"}}))
check((sm.ui_gen_status()["compare"] or {}).get("failed") == ["0/100|A"], "an image that ends in an error is told apart from one that is still coming")

# 10. The pages ------------------------------------------------------------------------------------------------------------------------------
C, GP = sm.COMPARE_PAGE, sm.GEN_PAGE
script = C[C.index("// ---- Setting up"):C.index("// ---- The result")] if "// ---- Setting up" in C else ""
check(script and [m for m in re.findall(r"(\w+)\.innerHTML", script)] == ["d", "d"] and re.findall(r"localStorage\.(\w+)\(([^)]*)\)", script) == [("getItem", "key"), ("setItem", 'key, "1"')]
      and 'key = "smacle-tip-" + id' in script and "sessionStorage" not in script,
      "rule 11: setting up puts outside names on the page as text only, and remembers nothing but which tips were read")
check("max-width:1800px" not in C and "loading: \"lazy\"" in C and "SHEET_SIDE" in C, "the page uses the whole width; images load when they are needed; the sheet knows a browser's limits")


def png(width, height, shade):
    raw = b"".join(b"\0" + bytes((shade, 120, 200 - shade // 2)) * width for _ in range(height))
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw, 1)) + part(b"IEND", b"")


def picture(graph, width=16, height=16, extra=()):
    """A PNG as SMACLE keeps it: with its workflow inside."""
    return sm._png_text(png(width, height, 90), [("prompt", json.dumps(graph))] + list(extra))


def dropped(data, name="gen-compare-import", size=None):
    """SMACLE's answer for a picture dropped on the comparison page: what the page sends is its text chunks and its size."""
    chunks, pos = [], 8
    while pos + 12 <= len(data):
        length, kind = int.from_bytes(data[pos:pos + 4], "big"), data[pos + 4:pos + 8]
        if kind in (b"tEXt", b"iTXt", b"zTXt"):
            chunks.append({"type": kind.decode(), "data": base64.b64encode(data[pos + 8:pos + 8 + length]).decode()})
        pos += 12 + length
    return action(name, {"chunks": chunks, "size": size or len(data), "choices": {"loras": ["detail.safetensors"],
                  "samplers": SAMPLERS, "schedulers": SCHEDULERS, "upscalers": []}})


def deliver(most=None):
    """The fake instance makes every waiting image, or the first few."""
    (OUT / "Text2Img").mkdir(exist_ok=True)
    for i, (pid, g) in enumerate(sent[:most]):
        name = g["8"]["inputs"].get("filename_prefix", "SMACLE") + "_%s.png" % pid
        size = g["5"]["inputs"]
        (OUT / "Text2Img" / name).write_bytes(sm._png_text(png(size["width"], size["height"], 40 + i * 37 % 200), [("prompt", json.dumps(g))]))
        with sm._gen_lock:
            sm._gen["results"].append({"path": "Text2Img/" + name, "seed": 1, "cmp": sm._gen["cmp"].get(pid)})
            if pid in sm._gen["ours"]:
                sm._gen["ours"].remove(pid)


# 11. A picture dropped on the page: its prompt and settings, never its checkpoint, text encoder and VAE --------------------------------
DROPPED, DROPPED_NEG = "a prompt that was in a picture", "its negative"
D = dict(O, model="not-here.safetensors", text_encoder="also-not-here.safetensors", vae="nor-this.safetensors", sampler="er_sde",
         scheduler="simple", steps=33, cfg=4.5, clip_skip=1, width=1024, height=1536, seed=4242, positive=DROPPED, negative=DROPPED_NEG,
         loras=[{"name": "detail.safetensors", "weight": 0.7}, {"name": "gone.safetensors", "weight": 1}])
drop_png = picture(sm.build_graph(D, 4242, "SMACLE"))
said.clear()
kept = json.dumps(sm.load_settings(), sort_keys=True)
a = dropped(drop_png)
f = a["fields"] if isinstance(a, dict) else {}
check(isinstance(a, dict) and [f.get(k) for k in ("positive", "negative", "sampler", "scheduler", "steps", "cfg", "width", "height", "seed")]
      == [DROPPED, DROPPED_NEG, "er_sde", "simple", 33, 4.5, 1024, 1536, 4242] and a["loras"] == [{"name": "detail.safetensors", "weight": 0.7}],
      "a dropped picture gives its prompts, settings, seed and LoRAs")
check(isinstance(a, dict) and not {"model", "text_encoder", "te_type", "vae", "batch_size"} & set(f) and not any(x in json.dumps(a) for x in ("not-here", "nor-this"))
      and not {"model", "text encoder", "VAE", "batch size"} & set(a["kept"] + a["filled"]) and "gone.safetensors" in " ".join(a["notes"]),
      "never its checkpoint, text encoder or VAE, and nothing is said about those; a LoRA that is not there is named")
a = dropped(sm._png_text(png(16, 16, 9), [("parameters", "a cat <lora:x:1>\nNegative prompt: dog\nSteps: 20, Sampler: Euler a, CFG scale: 7, Seed: 5, Size: 512x768, Model: secretmodel")]))
check(isinstance(a, dict) and a["loras"] == [] and a["fields"].get("hires_passes") == 0 and a["fields"].get("upscaler") == "" and "secretmodel" not in json.dumps(a)
      and "without them" in " ".join(a["notes"]) and "under LoRAs yourself" not in json.dumps(a),
      "a picture that says nothing of LoRAs, upscaler or hires fix has none: Generate's do not go along")
check(str(dropped(png(16, 16, 9))).startswith("UiError: This image carries no settings"), "a picture without settings: refused, in plain words")
check(not any(DROPPED in x or "a cat" in x for x in said) and json.dumps(sm.load_settings(), sort_keys=True) == kept, "nothing of it is logged or kept (rule 5)")
# 1.8.0: the page has fields of its own, so what a picture filled in is simply "this page"; the request no longer says from_image
IMG = dict(O, **{k: v for k, v in D.items() if k not in ("model", "text_encoder", "te_type", "vae", "loras")}, loras=[])
plan = action("gen-compare-plan", {"settings": IMG, "what": "checkpoints", "checkpoints": [ANIMA[0], ANIMA[1], ILL, ODD], "groups": PARTS, "mode": "best", "seeds": 1})
cols = {c["name"]: c for c in plan["columns"]} if isinstance(plan, dict) else {}
check(cols and "settings of this page" in cols[ODD]["source"] and "from this page is used" in " ".join(cols[ANIMA[0]]["notes"]) and "SMACLE Generate" not in json.dumps(plan),
      "where a setting comes from is said: this page, not Generate: %r" % (cols and cols[ODD]["source"],))
G, a = run(IMG, checkpoints=[ANIMA[0], ANIMA[1], ILL, ODD], mode="best")
got = {n: ks(g[0]) for n, g in G.items()}
check(got == {ANIMA[0]: got.get(ANIMA[0]), ANIMA[1]: ("er_sde", "simple", 30, 4.0, 1248, 1888),
              ILL: ("euler_ancestral", "normal", 25, 5.5, 1024, 1536), ODD: ("er_sde", "simple", 33, 4.5, 1024, 1536)}
      and got[ANIMA[0]][:4] == ("euler", "simple", 44, 3.5) and all(g[0]["6"]["inputs"]["seed"] == 4242 and g[0]["3"]["inputs"]["text"] == DROPPED for g in G.values()),
      "own settings keep their precedence: saved, then starting settings; the picture gives the prompt, the seed and the size where none is saved: %r" % (got,))

# A picture of a comparison that is still blind: only what its whole row shares
tags = {"Anima": dict(PARTS["Anima"], before="best quality, score_7,", negative="worst quality"), "Illustrious": {"before": "masterpiece,"}}
G, a = run(checkpoints=[ANIMA[0], ILL], mode="best", groups=tags, tests=["Colours"], cfg={"from": 3, "to": 4, "step": 1})
deliver()
paths = {r["cmp"]["letter"] + "|" + r["cmp"]["row"]: OUT / r["path"] for r in sm._gen["results"] if (r.get("cmp") or {}).get("run") == sm._compare["run"]}
answers = {k: dropped(p.read_bytes()) for k, p in paths.items()}
rows = {k.split("|")[1] for k in answers}
check(len(answers) == 8 and all(isinstance(a, dict) and a["blind"] and not a["notes"] and not a["filled"] for a in answers.values())
      and all(answers["A|" + row] == answers["B|" + row] for row in rows),
      "blind: every picture of a row gives exactly the same answer, whichever checkpoint made it")
check(answers and not any(x in json.dumps(list(answers.values())) for x in (ANIMA[0], ILL, "score_7", "masterpiece", "worst quality", "qwen", '"steps": 44', '"steps": 25')),
      "no name, no tags of a type, no settings of a column in it")
one = next((a["fields"] for k, a in answers.items() if isinstance(a, dict) and k.endswith("/4")), {})
check(one.get("positive") in (SECRET, tests["Colours"][len(sm.COMPARE_TEST_HEAD):]) and (one.get("steps"), one.get("cfg"), one.get("seed")) == (21, 4, 100),
      "but the row's own prompt, seed and CFG, and the settings the comparison was started with")
sm.ui_gen_compare_reveal()
open_now = {k: dropped(p.read_bytes()) for k, p in paths.items()}
letter = next(iter([l for l, n in sm._compare["names"].items() if n == ANIMA[0]]))
check(all(isinstance(a, dict) and not a["blind"] for a in open_now.values()) and {a["fields"]["steps"] for k, a in open_now.items() if k[0] == letter} == {44},
      "once the names are shown, a picture gives its own settings")
sm.ui_gen_compare_hide()
check(paths and dropped(next(iter(paths.values())).read_bytes()).get("blind") is True if isinstance(dropped(drop_png), dict) else False, "hidden again: only the shared ones again")
check(SECRET not in json.dumps([safe(sm.ui_compare_state), sm.ui_gen_status()]), "none of it is in what the pages poll")
check("Each at its best" not in C + GP and "cmp-mode" not in C and "Same for all.</b>" not in C and 'id="give-all"' in C, "no choice of a mode any more: one button gives every type the same settings")
check(C.count("setTimeout(tick,") == 1 and len(re.findall(r"(?<!function )\btick\(\);", C)) == 1 and C.count('id="ticker"') == 1,
      "the ticker has one loop, started once")

def function(page, name):
    found = re.search(r"\nfunction %s\(.*?(?:\n}|}(?=\n))\n" % name, page, re.S) if "function %s(" % name in page else None
    return found.group(0) if found else None


check(all(function(C, n) and function(C, n) == function(GP, n) for n in ("pngTexts", "dropKind", "fmtTime", "drawTicker")),
      "the ticker and the reading of a PNG are the same code on both pages")

# 1.6.0 (the author, 27 December 2026): zoom in the full-size view. The sums, run in node without a page
node = shutil.which("node")
if not node:
    print("     (skipped: node is not installed here, so the zoom's sums were not run)")
elif not (function(C, "zoomRect") and function(C, "zoomSpot")):
    check(False, "the page has zoomRect and zoomSpot to run in node")
else:
    sums = function(C, "zoomRect") + function(C, "zoomSpot") + """
const bad = [], near = (a, b) => Math.abs(a - b) < 1e-6;
const f = zoomRect(500, 700, 832, 1216, 1, 0.5, 0.5);
if (!near(f.height, 700) || !near(f.left, (500 - f.width) / 2) || !near(f.top, 0)) bad.push("fit");
if (JSON.stringify(zoomRect(500, 700, 832, 1216, 1, 0.1, 0.9)) !== JSON.stringify(f)) bad.push("fit is not moved");
let pinned = 0;
for (const [bw, bh, nw, nh] of [[500, 700, 832, 1216], [700, 500, 832, 1216], [600, 600, 1024, 1024], [500, 700, 1536, 640]])
  for (let z = 1; z <= 4.01; z += 0.1) for (const cx of [-1, 0, 0.3, 0.5, 1, 2]) for (const cy of [-1, 0, 0.6, 1, 2]) {
    const r = zoomRect(bw, bh, nw, nh, z, cx, cy), say = [bw, bh, nw, nh, z.toFixed(1), cx, cy].join();
    if (!near(r.width / r.height, nw / nh)) bad.push("shape " + say);
    for (const [at, size, room] of [[r.left, r.width, bw], [r.top, r.height, bh]])
      if (size > room + 1e-9 ? at > 1e-9 || at + size < room - 1e-9 : !near(at, (room - size) / 2)) bad.push("edge " + say);
    // zooming in further around a point: what was under it stays there, unless an edge is in the way
    const px = bw * 0.4, py = bh * 0.7, u = (px - r.left) / r.width, v = (py - r.top) / r.height, to = zoomSpot(bw, bh, r, px, py, 1.5, 0, 0), n = zoomRect(bw, bh, nw, nh, z * 1.5, to.cx, to.cy);
    if (r.width >= bw && r.height >= bh) { pinned++; if (!near(n.left + u * n.width, px) || !near(n.top + v * n.height, py)) bad.push("point " + say); }
    const m = zoomSpot(bw, bh, r, 0, 0, 1, 7, -9);
    if (!near(bw / 2 - m.cx * r.width, r.left + 7) || !near(bh / 2 - m.cy * r.height, r.top - 9)) bad.push("move " + say);
  }
console.log(JSON.stringify([bad.slice(0, 5), pinned > 100]));"""
    result = subprocess.run([node, "-e", sums], capture_output=True, text=True, timeout=60)
    check(result.returncode == 0 and json.loads(result.stdout) == [[], True], "zoom, the sums (in node): the shape stays, no edge comes inside the box, the point under the mouse stays, a move is a move: %s"
          % (result.stdout + result.stderr[-300:]).strip())
view_code = C[C.index("function lbZoomEvents"):C.index("function lbClickImage")] if "function lbZoomEvents" in C else ""
check("] in and [ out" in C and "mouse wheel over the image" in C and "drag the image to move it" in C and 'id="lbzoom" type="range" min="100" max="400" step="10"' in C, "zoom: the slider, and the help line names the wheel, the keys and the drag")
check(view_code and "innerHTML" not in view_code and "Storage" not in view_code and "transition" not in C[C.index("  .lightbox .stage {"):C.index("  #steps {")], "zoom: nothing from outside in HTML, nothing stored, no animation")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
    browser_skipped("Playwright is not installed here, so the page was not tried in a browser")
FIELDS = """() => [document.getElementById('positive').value, document.getElementById('negative').value, pageSet.sampler, String(pageSet.steps),
  String(pageSet.cfg), String(pageSet.width), String(pageSet.height), String(pageSet.seed), (pageSet.loras || []).map(l => l.name).join()]"""
DROP = """([name, type, data, target]) => { const dt = new DataTransfer();
  if (type === 'link') dt.setData('text/uri-list', data); else dt.items.add(new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], name, { type }));
  const over = new DragEvent('dragover', { dataTransfer: dt, bubbles: true, cancelable: true }), drop = new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true });
  const at = document.querySelector(target || 'main'); at.dispatchEvent(over); at.dispatchEvent(drop); return [over.defaultPrevented, drop.defaultPrevented]; }"""

def steps_on(page, name, start, end, step):
    """CFG in steps for one type, on the page."""
    page.evaluate("([n, a, b, c]) => { const g = boxes.groups[n]; if (!g) return; g.cfgOn.click(); [['from', a], ['to', b], ['step', c]].forEach(([k, v]) => { const e = g['cfg_' + k]; e.value = v; e.dispatchEvent(new Event('input')); }); }",
                  [name, start, end, step])


SHOTS = os.environ.get("XYZ_SHOTS")           # a folder for screenshots, to look at the page


def drop_steps(page, gen, seen, root):
    """In the browser: a picture dropped on the page, and what Generate can and cannot do to it. The comparison of the checks
    before this one is there, blind again."""
    shot = lambda name: page.screenshot(path=os.path.join(SHOTS, name), full_page=True) if SHOTS else None
    b64 = lambda data: base64.b64encode(data).decode()
    text = lambda: page.inner_text("#from-gen") + "\n" + page.inner_text("#size-now") + "\n" + page.text_content("#sum-sampler")
    gen.evaluate("addLora('generate-only.safetensors', 1)")
    gen.dispatch_event("#steps", "change")
    page.evaluate("byId('setup').open = true")
    page.click("#take-gen")
    page.wait_for_function("(pageSet.loras || []).length === 1")
    before = page.evaluate(FIELDS)
    seen["not a png"] = page.evaluate(DROP, ["notes.txt", "text/plain", b64(b"hello"), "#positive"])
    page.wait_for_selector("text=PNG images only")
    page.evaluate(DROP, ["bare.png", "image/png", b64(png(16, 16, 5)), ""])
    page.wait_for_selector("text=carries no settings")
    seen["link"] = page.evaluate(DROP, ["", "link", "https://example.com/api/gen/image?path=x.png", ""])
    seen["unchanged"] = page.evaluate(FIELDS) == before and page.evaluate("picture") is None
    evil_name = "<img src=x onerror=window.hacked=1>.png"
    seen["file"] = page.evaluate(DROP, [evil_name, "image/png", b64(drop_png), "#positive"])
    page.wait_for_function("!!picture")
    seen["values"], seen["text"], seen["box"] = page.evaluate(FIELDS), text(), page.inner_text("#drop-box")
    page.wait_for_function("plan && !plan.problem")
    seen["odd"] = page.evaluate("boxes.lines['mystery.safetensors'].textContent")
    shot("drop_setup.png")
    # Generate's fields change, its tab broadcasts, the window gets the focus, the lists are loaded again
    gen.fill("#steps", "17")
    gen.fill("#positive", "typed later in Generate")
    gen.dispatch_event("#steps", "change")
    page.wait_for_timeout(300)
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    page.wait_for_timeout(300)
    page.evaluate("loadOptions()")
    page.wait_for_timeout(500)
    page.check("#cmp-what-enc")
    seen["encoders"] = page.evaluate("(() => { const s = setupBody().settings; return [s.model, s.te_type, s.vae, s.steps]; })()")
    page.check("#cmp-what-ck")
    page.evaluate("loadOptions()")
    page.wait_for_timeout(500)
    seen["after"], seen["after text"] = page.evaluate(FIELDS), text()
    seen["sent"] = page.evaluate("(() => { const b = setupBody(); return ['from_image' in b, b.settings.positive, b.settings.steps, b.settings.loras.length]; })()")
    page.click("#take-gen")
    page.wait_for_function("String(pageSet.steps) === '17' && byId('positive').value === 'typed later in Generate'")
    seen["back"], seen["back text"] = page.evaluate(FIELDS), text()
    # one of the comparison's own pictures, dragged with the mouse while the names are hidden: the one of anima-01
    names = sm._compare["names"]
    letter = next(l for l, n in names.items() if n == ANIMA[0])
    got = []
    page.on("response", lambda r: got.append(r.text()) if r.url.endswith("gen-compare-import") else None)
    page.evaluate("byId('setup').open = false")
    mine = page.locator("#grid td:nth-child(%d) img" % (sorted(names).index(letter) + 2)).first
    mine.scroll_into_view_if_needed()
    at = mine.bounding_box()
    page.mouse.move(at["x"] + 20, at["y"] + 60)
    page.mouse.down()
    page.mouse.move(at["x"] + 40, at["y"] + 75, steps=6)
    page.mouse.up()
    page.wait_for_timeout(400)
    seen["slip"] = page.evaluate("picture") is None and not got
    mine.drag_to(page.locator("h1"))
    page.wait_for_function("!!picture")
    seen["blind"] = page.inner_text("#drop-box") + text() + "".join(got) + json.dumps(page.evaluate("[picture, Object.assign({}, pageSet, { model: 0 })]"))
    page.evaluate("window.wasPicture = picture")
    seen["blind values"] = page.evaluate(FIELDS)
    shot("drop_blind.png")
    page.once("dialog", lambda d: d.accept())
    page.evaluate("reveal()")
    page.wait_for_selector("text=What was sent")
    page.evaluate("byId('setup').open = false")
    mine.drag_to(page.locator("h1"))
    page.wait_for_function("picture && picture !== window.wasPicture")
    seen["open"], seen["open text"] = page.evaluate(FIELDS), text()
    seen["still here"] = page.url == root + "/compare" and page.evaluate("typeof picture") == "object"
    # the ticker, on the same page
    page.wait_for_selector("#ticker b", state="attached")
    seen["idle"] = page.inner_text("#ticker")
    polls = []
    page.on("request", lambda r: polls.append(r.url) if r.url.endswith("/api/gen/compare-ticker") else None)
    sm._gpu_info, sm._attention = lambda: {"name": "RTX <b>", "total": 24 << 30, "free": 12 << 30}, lambda: "sage"
    with sm._gen_lock:
        sm._gen.update(ours=["x"], value=11, max=44, speed={"pid": "x", "rate": 3.0, "start": sm.time.time()})
    page.wait_for_function("byId('ticker').textContent.includes('step 11/44')")
    seen["busy"] = page.inner_text("#ticker")
    page.click("#hide")
    page.wait_for_function("byId('ticker').textContent.includes('25%')")
    seen["busy blind"] = page.inner_text("#ticker")
    for width in (1800, 1700, 1600, 1500):
        page.set_viewport_size({"width": width, "height": 1000})
    polls.clear()
    page.wait_for_timeout(3000)
    seen["polls"] = len(polls)
    seen["below"] = page.evaluate("byId('ticker').getBoundingClientRect().top >= byId('grid-card').getBoundingClientRect().bottom")
    page.locator("#ticker").scroll_into_view_if_needed()
    shot("ticker.png")
    with sm._gen_lock:
        sm._gen.update(ours=[], value=0, max=0, speed=None)
    page.wait_for_function("!byId('ticker').textContent.includes('ETA')")


# 13. The view of the result (1.4.0) ----------------------------------------------------------------------------------------------------------
def judged_on(text):
    answer = run(checkpoints=ANIMA[:2], judge=text)[1]
    return answer if isinstance(answer, str) else sm._compare.get("judge")


said.clear()
check(judged_on("  looks \n best ") == "looks best" and (sm.ui_gen_status()["compare"] or {}).get("judge") == "looks best" and judged_on(None) == "",
      "what you judge on goes along with the comparison, and nothing is required")
check("at most 60" in str(judged_on("x" * 61)) and not sent, "too long: refused, nothing sent")
judged_on("private judge words")
check(not any("private judge" in x for x in said) and "private judge" not in json.dumps(sm.load_settings()), "it is not logged and not kept on disk")
grid = C[C.index("// ---- The result"):C.index("// 0.92.0 (the author): the full-size view")]
check("innerHTML" not in grid.replace('document.getElementById("legend").innerHTML', ""), "rule 11: names reach the grid and the tally as text only")
check(all(x in C for x in ('try { kept = localStorage.getItem(key); } catch (e) {}', 'try { localStorage.setItem(key, view); } catch (e) {}')) and C.count("localStorage") == 4,
      "only the choice of view is remembered, and a browser that refuses that is no problem")

# 14. Settings per type (1.5.0): what stands in a type's boxes on the page is what is sent ----------------------------------------------------
sm.set_settings(model_info=dict(known))
KEYS = ("sampler", "scheduler", "steps", "cfg", "clip_skip")
types = getattr(sm, "compare_types", lambda names: {})(ALL)
check(types.get("Anima", {}).get("saved") == {"sampler": "er_sde", "scheduler": "simple", "steps": "30", "cfg": "4", "clip_skip": 1} and types["Anima"]["size"] == ["1536", "1536"]
      and types["Anima"]["turbo"]["steps"] == 10 and types["Illustrious"]["saved"] is None and types["Illustrious"]["start"]["name"] == "Euler a, normal"
      and types["Unknown"] == {"saved": None, "size": None, "start": None, "turbo": None}, "the page gets per type what is saved and SMACLE's starting settings: %r" % (types.get("Anima"),))


def type_box(values=("euler", "normal", "12", "3.25", "1"), **more):
    return dict({"settings": dict(zip(KEYS, values)), "from": "start"}, **more)


def typed(anima=None, ill=None, odd=None):
    return {"Anima": dict(PARTS["Anima"], **(anima or type_box())), "Illustrious": ill or type_box(("dpmpp_2m", "karras", "28", "5", "2")),
            "Unknown": odd or type_box(("euler_ancestral", "simple", "9", "8", "1"), **{"from": "screen"})}


G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL, ODD], groups=typed())
got = {n: ks(g[0])[:4] for n, g in G.items()}
check(got == {ANIMA[0]: got.get(ANIMA[0]), ANIMA[1]: ("euler", "normal", 12, 3.25), ILL: ("dpmpp_2m", "karras", 28, 5.0), ODD: ("euler_ancestral", "simple", 9, 8.0)}
      and G[ILL][0]["2"]["inputs"]["stop_at_clip_layer"] == -2, "every checkpoint gets what stands in the boxes of its type: %r" % (got,))
check(got.get(ANIMA[0]) == ("euler", "normal", 44, 3.5), "one with its own saved settings keeps them (its beta57 is not here, so the type's box is used): %r" % (got.get(ANIMA[0]),))
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], "anima-turbo.safetensors"], groups=typed(type_box(own=False, turbo=False, size=False)))
check({ks(g[0]) for g in G.values()} == {("euler", "normal", 12, 3.25, 832, 1216)}, "with its ticks off all of a type get its boxes, and the page's size: %r" % ({ks(g[0]) for g in G.values()},))
G, a = run(checkpoints=[ANIMA[1], "anima-turbo.safetensors"], groups=typed(type_box(turbo=True)))
got = {n: ks(g[0]) for n, g in G.items()}
check(got == {ANIMA[1]: ("euler", "normal", 12, 3.25, 1264, 1856), "anima-turbo.safetensors": ("er_sde", "normal", 10, 1.0, 1264, 1856)}, "the turbo tick: only the turbo file gets those; the size saved for the type is used: %r" % (got,))


def plan_of(**body):
    return action("gen-compare-plan", dict({"settings": O, "what": "checkpoints", "seeds": 1, "mode": "best"}, **body))


plan = plan_of(checkpoints=[ANIMA[0], ANIMA[1], "anima-turbo.safetensors", ILL, ODD], groups=typed(type_box(edited=["steps", "cfg"], turbo=True), type_box(**{"from": "generate"})))
cols = {c["name"]: c for c in plan["columns"]} if isinstance(plan, dict) else {}
check(cols and "this model" in cols[ANIMA[0]]["source"] and cols[ANIMA[1]]["source"] == "SMACLE's starting settings for Anima, with your own steps and CFG" and "turbo starting" in cols["anima-turbo.safetensors"]["source"]
      and "given to every type" in cols[ILL]["source"] and "nothing saved" in cols[ODD]["source"], "each one's line says what it gets and why: %r" % ([c["source"] for c in cols.values()],))
ok = bool(cols)
G, a = run(checkpoints=list(cols), groups=typed(type_box(edited=["steps", "cfg"], turbo=True), type_box(**{"from": "generate"})))
for n, c in cols.items():
    line, k = dict(c["lines"]), ks(G[n][0])
    ok = ok and [line["Sampler and scheduler"], line["Steps"], float(line["CFG"]), line["Size"]] == ["%s, %s" % k[:2], str(k[2]), k[3], "%d x %d" % k[4:]]
check(ok, "what is shown is what is sent, for every checkpoint")
plan = plan_of(checkpoints=[ANIMA[1], ILL], groups=typed(None, type_box(("", "karras", "20", "5", "1"))))
check(isinstance(plan, dict) and [c["na"] for c in plan["columns"]] == [None, "choose a sampler for Illustrious"] and plan["total"] == 1, "an empty choice is said, never guessed: %r" % ([c["na"] for c in plan["columns"]],))
plan = plan_of(checkpoints=[ANIMA[1], ILL], groups=typed(None, type_box(("euler", "karras", "", "5", "1"))))
check("must be numbers" in str(plan["columns"][1]["na"]), "and so is an empty number")

# Save for this type: the same place as Generate's; a size and Scale saved earlier stay
kept = sm.load_settings()
sm.set_settings(checkpoint_presets={"types": {"Anima": {"values": {"sampler": "euler", "steps": "5", "width": "1024", "height": "1536", "scale": "1.25", "positive": "kept words"}}}, "models": {}})
MINE = dict(zip(KEYS, ("er_sde", "karras", "31", "4.2", "1")))
save = lambda **more: action("preset-save", dict({"scope": "type", "key": "Anima", "values": MINE, "merge": True}, **more))
saved = save()["types"]["Anima"]["values"]
check(saved == dict(MINE, width="1024", height="1536", scale="1.25", positive="kept words"), "Save for this type changes its five settings; a saved size and Scale stay: %r" % sorted(saved))
check("positive" not in save(forget_prompt=True)["types"]["Anima"]["values"], "with \"Forget my prompts\" a prompt kept there earlier is not written again (rule 5)")
action("preset-save", {"scope": "type", "key": "Illustrious", "values": MINE, "merge": True})
G, a = run(checkpoints=[ANIMA[1], ILL], mode="best")
got = {n: ks(g[0]) for n, g in G.items()}
check(got.get(ILL) == ("er_sde", "karras", 31, 4.2, 832, 1216) and got.get(ANIMA[1], (0,) * 6)[4:] != (832, 1216) and safe(lambda: sm.compare_types([ILL])["Illustrious"]["size"]) is None,
      "an entry without a size works: then it is Generate's: %r" % (got,))
sm.save_settings(kept)

# CFG in steps per type: a row is a step; a type with fewer steps has no image in the later rows
three, two = {"from": 3, "to": 4, "step": 0.5}, {"from": 6, "to": 7, "step": 1}
STEPS = typed(type_box(cfg=three), type_box(("dpmpp_2m", "karras", "28", "5", "2"), cfg=two))
HIRES = dict(O, hires_passes=1, hires=[{"upscaler": "", "factor": 1.25, "denoise": 0.3, "steps": "", "cfg": "9"}])
G, a = run(HIRES, checkpoints=[ANIMA[0], ANIMA[1], ILL, ODD], groups=STEPS, seeds=2)
got = {n: [g["6"]["inputs"]["cfg"] for g in gs] for n, gs in G.items()}
check(got == {ANIMA[0]: [3, 3.5, 4] * 2, ANIMA[1]: [3, 3.5, 4] * 2, ILL: [6, 7] * 2, ODD: [8] * 2} and isinstance(a, dict) and a["queued"] == 18,
      "each type its own CFG values, 3, 2 and one: 18 real images, no double ones: %r" % (got,))
check(G and all(g["106"]["inputs"]["cfg"] == g["6"]["inputs"]["cfg"] for g in G[ANIMA[1]] + G[ILL]) and G[ODD][0]["106"]["inputs"]["cfg"] == 9, "a hires pass follows the step; without steps it keeps its own CFG")
st = sm.ui_gen_status()["compare"]
code = {n: l for l, n in sm._compare["names"].items()}
check([(r["seed"], r.get("step")) for r in st["rows"]] == [(s, i) for s in (100, 101) for i in (1, 2, 3)] and st["total"] == 18
      and set(st.get("empty") or []) == {"0/%d/3|%s" % (s, code[ILL]) for s in (100, 101)} | {"0/%d/%d|%s" % (s, i, code[ODD]) for s in (100, 101) for i in (2, 3)},
      "the rows are prompt x seed x step number, and the empty places are told: %r" % (st.get("empty"),))
hidden = json.dumps([safe(sm.ui_compare_state), sm.ui_gen_status()["compare"], safe(lambda: sm.ui_compare_ticker())])
check('"cfgs": null' in hidden and '"cfg": 3' not in hidden and not re.search(r"\b(3\.5|3\.25|4\.0|6\.0|7\.0|8\.0)\b", hidden) and not any(x in hidden for x in ANIMA + [ILL, ODD, "Illustrious", "Anima", "er_sde", "dpmpp"]),
      "blind: no CFG value, name, type or setting in what the page is told")
row3 = "0/100/3"
check("no image in that place" in str(action("gen-compare-pick", {"row": row3, "letter": code[ILL]})) and isinstance(action("gen-compare-pick", {"row": row3, "letter": code[ANIMA[1]]}), dict),
      "an empty place cannot be picked; one of the others can")
sm.ui_gen_compare_reveal()
own = sm.ui_gen_status()["compare"].get("cfgs") or {}
check(own.get("0/100/2|" + code[ILL]) == 7 and own.get("0/101/3|" + code[ANIMA[1]]) == 4 and own.get("0/100/1|" + code[ODD]) == 8 and len(own) == 18, "with the names shown every image has its own CFG")
check(dict(dict(action("gen-compare-sent", {"letter": code[ILL]})).get("lines") or [["CFG", ""]])["CFG"] == "6, 7", "and What was sent lists a column's values")
G, a = run(checkpoints=[ANIMA[1], ILL], groups=typed(type_box(cfg=three)))
one = next(l for l, n in sm._compare["names"].items() if n == ANIMA[1])
check("only one image" in str(action("gen-compare-pick", {"row": row3, "letter": one})), "a row with one image has nothing to choose from")
bad = plan_of(checkpoints=[ANIMA[1], ILL], groups=typed(type_box(cfg={"from": 1, "to": 30, "step": 1})))
check("CFG in steps for Anima" in str(bad["problem"]) and "at most 10" in str(bad["problem"]), "too many steps: refused, with the type: %r" % (bad["problem"],))
G, a = run(checkpoints=[ANIMA[1], ILL], groups=typed(type_box(cfg={"from": 3, "to": 3, "step": 1})))
check([g["6"]["inputs"]["cfg"] for g in G.get(ANIMA[1], [])] == [3] and "step" not in sm.ui_gen_status()["compare"]["rows"][0], "one single value is used too, without rows for it")
plan = plan_of(checkpoints=many[:60] + [ANIMA[1]], groups=typed(type_box(cfg={"from": 1, "to": 10, "step": 1})))
check(plan["total"] == 70 and not plan["problem"], "the limits count real images only: 60 + 1 x 10 = %r" % plan["total"])
plan = plan_of(checkpoints=many[:60] + ANIMA[1:3], groups=typed(type_box(cfg={"from": 1, "to": 10, "step": 1})), seeds=3)
check("at most 200" in str(plan["problem"]), "and refuse above 200")
plan = plan_of(checkpoints=[ANIMA[1], ILL], groups=STEPS)
check("not fully blind" in " ".join(plan.get("warnings", "?")) and not plan_of(checkpoints=[ANIMA[1], ILL], groups=STEPS, blind=False).get("warnings", "?")
      and not plan_of(checkpoints=ANIMA[1:3], groups=STEPS).get("warnings", "?"), "unequal numbers of steps in a blind comparison: it says that the empty places tell something")
# Send the negative prompt, per type: on unless switched off, and what CFG 1 does to it
negs = lambda G: {n: gs[0]["4"]["inputs"]["text"] for n, gs in G.items()}
TAGS = {"negative": "worst quality"}
G, a = run(checkpoints=[ANIMA[1], ILL], groups=typed(type_box(**TAGS)))
check(negs(G) == {ANIMA[1]: "worst quality\n\n" + NEG, ILL: NEG}, "without that field in the request the negative prompt goes along as before")
NO = typed(type_box(send_negative=False, **TAGS), type_box(send_negative=True))
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL], groups=NO)
check(negs(G) == {ANIMA[0]: "", ANIMA[1]: "", ILL: NEG}, "switched off for a type: neither yours nor the type's own tags, for that type only: %r" % (negs(G),))
hidden = json.dumps([safe(sm.ui_compare_state), sm.ui_gen_status(), safe(lambda: sm.ui_compare_ticker())])
check("negative" not in hidden, "blind: nothing tells that a type went without")
deliver()
back = [dropped((OUT / r["path"]).read_bytes()) for r in sm._gen["results"] if (r.get("cmp") or {}).get("run") == sm._compare["run"]]
check(len(back) == 3 and all(b == back[0] and b["blind"] and b["fields"]["negative"] == NEG for b in back), "a picture of it dropped back in while blind gives the shared negative prompt, whichever type made it")
sm.ui_gen_compare_reveal()
facts = {n: action("gen-compare-sent", {"letter": l}) for l, n in sm._compare["names"].items()}
line = lambda c: dict(c.get("lines") or []).get("Negative prompt")
check(line(facts[ANIMA[1]]) == "not sent: switched off for this type" and facts[ANIMA[1]].get("no_negative") is True and facts[ANIMA[1]]["negative"] == "" and line(facts[ILL]) == "sent", "What was sent says so: %r" % ({n: line(c) for n, c in facts.items()},))
sm._gen["results"].clear()
plan = plan_of(checkpoints=[ANIMA[1], ILL], groups=NO)
cols = {c["name"]: c for c in plan["columns"]}
check(cols[ANIMA[1]].get("negative_note") == "no negative prompt" and cols[ANIMA[1]]["negative"] == "" and cols[ILL].get("negative_note") == "" and "Without a negative prompt: Anima." in plan["notes"], "and so do the lines before Start")


def cfg1(name=ANIMA[1], settings=O, **box):
    plan = plan_of(settings=settings, checkpoints=[ANIMA[1], "anima-turbo.safetensors", ILL], groups=typed(type_box(**box) if "values" not in box else type_box(box["values"])))
    return next((c.get("cfg1"), c.get("negative_note")) for c in plan["columns"] if c["name"] == name)


check(cfg1() == ("", "") and cfg1("anima-turbo.safetensors", turbo=True) == ("all", "negative prompt not used at CFG 1") and cfg1(turbo=True) == ("", ""), "CFG 1 is said per checkpoint: only the turbo file that gets it")
check(cfg1(cfg={"from": 1, "to": 3, "step": 1}) == ("some", "negative prompt not used where the CFG is 1") and cfg1(ILL, cfg={"from": 1, "to": 3, "step": 1}) == ("", ""), "and for a CFG step of 1")
ONE = ("euler", "normal", "8", "1", "1")
check(cfg1(values=ONE)[0] == "all" and cfg1(settings=HIRES, values=ONE)[0] == "", "a hires pass with a CFG of its own does use it")
SAMPLERS.append("euler_cfg_pp")
sm._ksampler_lists["at"] = 0
check(cfg1(values=("euler_cfg_pp",) + ONE[1:])[0] == "", "and so do the cfg_pp samplers, also at CFG 1")
SAMPLERS.remove("euler_cfg_pp")
sm._ksampler_lists["at"] = 0
says = getattr(sm, "NEGATIVE_SAYS", {})
check(set(says) == set(sm.QUALITY_PROMPTS) and "in most cases" in says["Pony"] and "empty by default" in says["MOSS Image"] and "not mention" in says["Krea 2"] and "Neither" in says["Illustrious"], "the page says what each card says, no stronger")
run(what="encoders", encoders=["qwen.safetensors", "qwen-b.safetensors"], checkpoints=[], groups=None, blind=False)
check(line(action("gen-compare-sent", {"letter": "A"})) is None and all(g["4"]["inputs"]["text"] == NEG for _p, g in sent), "text encoder comparisons are as they were")

# LoRAs
LORA = dict(O, loras=[{"name": "detail.safetensors", "weight": 1}])
plan = plan_of(settings=LORA, checkpoints=[ANIMA[1], ILL], groups=typed())
check("The LoRA you added goes to every checkpoint, also to another type (you ticked Anima and Illustrious)" in " ".join(plan.get("warnings", "?")), "a LoRA over more than one type is said plainly: %r" % (plan.get("warnings", "?"),))
check(not plan_of(settings=LORA, checkpoints=ANIMA[1:3], groups=typed()).get("warnings", "?") and not plan_of(checkpoints=[ANIMA[1], ILL], groups=typed()).get("warnings", "?"), "one type, or no LoRA: nothing is said")
# 15. The page's own settings (1.8.0): kept like Generate's fields, never a prompt, and the size a type really gets --------------------------------
SAVED = json.loads(json.dumps(sm.load_settings()))
sm.set_settings(checkpoint_presets={"types": {"Anima": {"values": {"sampler": "er_sde", "scheduler": "simple", "steps": "30", "cfg": "4", "clip_skip": 1, "width": "832", "height": "1216"}}}, "models": {}},
                generate=dict(O, width=1024, height=1024, upscaler="4x-final.pth", hires_passes=2))
for page_size, made in (((1024, 1024), (1024, 1024)), ((832, 1216), (832, 1216)), ((1216, 832), (1216, 832)), ((512, 512), (1008, 1008))):
    settings = dict(O, width=page_size[0], height=page_size[1])
    plan = plan_of(settings=settings, checkpoints=[ANIMA[1], ILL], groups=typed())
    G, a = run(settings, checkpoints=[ANIMA[1], ILL], groups=typed())
    check(isinstance(plan, dict) and (plan.get("sizes") or {}).get("Anima") == [list(made)] and (plan.get("sizes") or {}).get("Illustrious") == [list(page_size)]
          and ks(G[ANIMA[1]][0])[4:] == made and ks(G[ILL][0])[4:] == page_size, "832 x 1216 saved, the page at %d x %d: the plan says per type the size that is sent: %r" % (page_size + (plan.get("sizes"),)))
# a saved size with about as many pixels as the page's (within 10%) leaves the page's size and Scale alone: (saved, page, page's Scale) -> sent
sizes = {}
for saved, page_size, scale, made in (((1024, 1024, 1), (832, 1216), 1, (832, 1216)), ((896, 1152, 1), (832, 1216), 1, (832, 1216)), ((512, 512, 1), (832, 1216), 1, (416, 624)),
                                      ((1536, 1536, 1), (832, 1216), 1, (1264, 1856)), ((1024, 1024, 1.5), (832, 1216), 1, (1264, 1856)), ((1024, 1024, 1.5), (832, 1216), 1.5, (1248, 1824)),
                                      ((1024, 1024, 1), (832, 1216), 1.5, (848, 1232)), ((1000, 1088, 1), (1000, 1000), 1, (1000, 1000)), ((1000, 1112, 1), (1000, 1000), 1, (1056, 1056))):
    values = {"sampler": "euler", "scheduler": "simple", "steps": 30, "cfg": 4, "clip_skip": 1, "width": str(saved[0]), "height": str(saved[1]), "scale": saved[2]}
    for where in ("types", "models"):               # saved for the type, and for the checkpoint itself
        sm.set_settings(checkpoint_presets={"types": {}, "models": {}, where: {"Anima" if where == "types" else "name:" + ANIMA[0]: {"values": values}}})
        settings = dict(O, width=page_size[0], height=page_size[1], scale=scale)
        G, a = run(settings, checkpoints=ANIMA[:2], groups=typed())
        plan = plan_of(settings=settings, checkpoints=ANIMA[:2], groups=typed())
        line = {c["name"]: dict(c["lines"])["Size"] for c in plan["columns"]}[ANIMA[0]]
        sizes[(where, saved, page_size, scale)] = (ks(G[ANIMA[0]][0])[4:], line, plan["sizes"]["Anima"]) == (made, "%d x %d" % made, [list(made if where == "types" else ks(G[ANIMA[1]][0])[4:])])
check(len(sizes) == 18 and all(sizes.values()), "a saved size within 10%% of the page's number of pixels leaves the page's size alone (832 x 1216 stays that), a larger difference counts; for a type and a checkpoint, plan and sent alike: %r" % ([k for k, ok in sizes.items() if not ok],))
sm.set_settings(checkpoint_presets={"types": {"Anima": {"values": {"width": "1024", "height": "1024", "scale": 1.5}}}, "models": {}})
check(sm.compare_types([ANIMA[1]])["Anima"].get("scale") == 1.5, "the page hears of a Scale saved with a size")
plan = plan_of(settings=dict(O, scale=1.5), checkpoints=[], groups=typed(type_box(size=False)), tests=[next(n for n, frame in sm.COMPARE_TEST_FRAME.items() if frame == "lying")], own_frame=True)
check(plan["problem"] and plan.get("sizes", {}).get("Anima") == [[1248, 1824], [1824, 1248]], "also before anything is ticked, with Scale, and a test prompt in its own frame: %r" % (plan.get("sizes"),))
check(plan_of(settings=dict(O, width="8x"), checkpoints=[], groups=typed()).get("sizes") == {}, "and nothing is said about a size that is not a number")

fresh = safe(lambda: sm.compare_page_settings())
check(isinstance(fresh, dict) and [fresh[k] for k in ("width", "height", "steps", "sampler", "model", "vae", "upscaler", "hires_passes", "seeds")] == [1024, 1024, 21, "dpmpp_2m", ANIMA[1], "qwen_vae.safetensors", "", 0, 4]
      and not {"positive", "negative"} & set(fresh), "the first time the page starts with what SMACLE remembers of Generate, upscaler and hires fix off, no prompt: %r" % (fresh,))
said.clear()
KEEP = dict(O, width="832", height="1216", steps="33", cfg="4.5", seed="77", seeds="2", loras=[{"name": "detail.safetensors", "weight": "0.7"}], upscaler="4x-final.pth", hires_passes="1",
            hires=[{"upscaler": "4x-final.pth", "factor": 1.5, "denoise": 0.4, "steps": "12", "cfg": ""}, {"upscaler": "", "factor": 1.2, "denoise": 0.25, "steps": "", "cfg": ""}],
            parts={"Anima": dict(PARTS["Anima"], before="private tags", negative="private tags")}, judge="private judge", own=["private own"], before="private tags")
a = action("gen-compare-keep", KEEP)
back = safe(lambda: sm.compare_page_settings())
check(a == {"ok": True} and [back[k] for k in ("width", "height", "steps", "cfg", "seed", "seeds", "upscaler", "hires_passes")] == [832, 1216, 33, 4.5, "77", 2, "", 0] and back["loras"] == [{"name": "detail.safetensors", "weight": 0.7}]
      and back["hires"][0] == {"upscaler": "", "factor": 1.5, "denoise": 0.4, "steps": 12, "cfg": ""} and back["parts"] == {"Anima": PARTS["Anima"]}, "what the page tells is kept and given back; upscaler and hires fix start off again: %r" % (back,))
part = json.dumps(sm.load_settings().get("compare_page"))
check("detail" in part and not any(x in part + " ".join(said) for x in (SECRET, NEG, "private", "positive", "keep_meta")), "rule 5: no prompt, tags or typed text is kept or printed, also when a request carries them")
check((sm.load_settings()["generate"]["width"], sm.load_settings()["generate"]["steps"]) == (1024, 21), "Generate's own fields stay as they were")
bad = {"width": "83", "height": "99999", "scale": 9, "seed": "-5", "steps": "", "cfg": float("nan"), "sampler": "x" * 301, "scheduler": "a\nb", "vae": "x\u202egnp.exe", "model": {"a": 1}, "seeds": True, "clip_skip": 3,
       "loras": [{"name": "x", "weight": 1}] * 21, "hires": [{}], "parts": {"Anima": "x"}, "extra": "y"}
a = action("gen-compare-keep", bad)
check(a == {"ok": True} and safe(lambda: sm.compare_page_settings()) == dict(back, width=83), "a value that cannot be right is left out, the one before it stays (rule 11)")
sm.set_settings(compare_page=["broken"])
check(isinstance(safe(lambda: sm.compare_page_settings()), dict) and "Error" not in str(safe(lambda: sm.compare_page_settings()))[:30], "a settings file with something odd there does not stop the page")
a = action("gen-compare-types", {"names": ALL})
check(isinstance(a, dict) and a.get("engine") == {"ws_save": True, "keep_meta": True, "forget_prompt": False}, "where images go and what is in them stays Generate's, and the page hears it")
check(function(C, "x") is None and C[C.index("const PRESETS = "):].split(";")[0] == GP[GP.index("const PRESETS = "):].split(";")[0] if "const PRESETS = " in C else False, "the page offers the same sizes as Generate")
sm.save_settings(SAVED)

# the ticker of this page
sm._gpu_info = lambda: {"name": "RTX", "total": 24 << 30, "free": 12 << 30}
G, a = run(checkpoints=[ANIMA[1], ILL], groups=typed())
with sm._gen_lock:
    sm._gen.update(value=7, max=28, last_duration=44.4, speed={"pid": sent[0][0], "rate": 3.0, "start": sm.time.time()})
tick = safe(lambda: sm.ui_compare_ticker())
check(isinstance(tick, dict) and tick["hidden"] and (tick["value"], tick["max"]) == (25, 100) and tick["gpu"] == {"name": "RTX"} and not any(tick[k] for k in ("rate", "eta", "elapsed", "last_duration")),
      "blind: the page's ticker gets a percentage, no steps, speed, time or memory: %r" % (tick,))
check(plan_of(checkpoints=[ANIMA[1], ILL], groups=typed())["seconds"] != 44.4, "and the guess for the next comparison does not use the time of one hidden image")
sm.ui_gen_compare_reveal()
tick = safe(lambda: sm.ui_compare_ticker())
check(isinstance(tick, dict) and tick["max"] == 28, "with the names shown it gets everything")
sm._gpu_info = lambda: None
with sm._gen_lock:
    sm._gen.update(ours=[], value=0, max=0, speed=None, last_duration=None)

# The author's own kind of picture: an Anima checkpoint, hires fix with its own steps and upscaler, and a final upscaler
FULL = dict(O, model="DaSiWa-ANIMA_v2.safetensors", text_encoder="anima_te.safetensors", te_type="cosmos", vae="qwen_image_sharp.safetensors", sampler="res_multistep", scheduler="beta57", steps=24,
            cfg=3.5, clip_skip=1, width=832, height=1216, scale=1, seed=77, hires_passes=1, hires=[{"upscaler": "2x-AnimeSharpV4_RCAN.safetensors", "factor": 1.5, "denoise": 0.3, "steps": "5", "cfg": ""}],
            upscaler="4x-final.pth", loras=[{"name": "detail.safetensors", "weight": 0.8}])
real_lists = dict(samplers=SAMPLERS + ["res_multistep"], schedulers=SCHEDULERS + ["beta57"], loras=["detail.safetensors"], upscalers=["2x-AnimeSharpV4_RCAN.safetensors", "4x-final.pth"])
data = picture(sm.build_graph(FULL, 77, "SMACLE"))
chunk = data[8 + 25:]                                 # after the signature and IHDR
length = int.from_bytes(chunk[:4], "big")
got = action("gen-compare-import", {"chunks": [{"type": chunk[4:8].decode(), "data": base64.b64encode(chunk[8:8 + length]).decode()}], "size": len(data), "choices": real_lists})
f = got["fields"] if isinstance(got, dict) else {}
check([f.get(k) for k in ("sampler", "scheduler", "steps", "cfg", "width", "height", "seed", "upscaler", "hires_passes")] == ["res_multistep", "beta57", 24, 3.5, 832, 1216, 77, "4x-final.pth", 1]
      and f["hires"][0] == {"upscaler": "2x-AnimeSharpV4_RCAN.safetensors", "factor": 1.5, "denoise": 0.3, "steps": 5, "cfg": ""} and got["loras"] == [{"name": "detail.safetensors", "weight": 0.8}]
      and not got["notes"] and set(got["kept"]) <= {"CLIP skip"}, "a picture with hires fix and a final upscaler imports whole: %r" % (got,))


WIDTHS = """() => [...document.querySelectorAll('#grid img')].map(i => { const b = i.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; })"""
FITS = """() => { const head = document.querySelector('#grid tr').getBoundingClientRect().height;
  return [...document.querySelectorAll('#grid tr')].slice(1).every(t => t.getBoundingClientRect().height + head <= innerHeight); }"""
# the white stretches between the pictures of a saved sheet, on a line through its first row: their widths
GAPS = """async data => { const im = await createImageBitmap(await (await fetch('data:image/png;base64,' + data)).blob()), cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d');
  g.drawImage(im, 0, 0); const line = (across, at) => { const d = across ? g.getImageData(0, at, im.width, 1).data : g.getImageData(at, 0, 1, im.height).data, out = []; let from = -1, seen = false;
    for (let i = 0; i < d.length; i += 4) { const white = d[i] > 250 && d[i + 1] > 250 && d[i + 2] > 250; if (white && seen && from < 0) from = i / 4;
      if (!white) { if (from >= 0) out.push(i / 4 - from); from = -1; seen = true; } } return out; };
  return [line(true, 400), line(false, im.width - 60), im.width, im.height]; }"""


def view_steps(context, root, seen):
    """In the browser: the result of a comparison on a very wide and on a small window."""
    page = context.new_page()
    page.set_viewport_size({"width": 2400, "height": 1200})
    shot = lambda name: page.screenshot(path=os.path.join(SHOTS, name)) if SHOTS else None
    wait_images = lambda n: page.wait_for_function("document.querySelectorAll('#grid img').length === %d" % n, timeout=9000)
    html = lambda: page.evaluate("[...document.querySelectorAll('#grid-card, #tally, #steps, #progress, #key, #reveal, .lightbox')].map(x => x.outerHTML).join('')")

    def step(name, fn):
        try:
            seen[name] = fn()
        except Exception as err:
            seen[name] = "stopped: " + str(err).split("\n")[0]

    def fresh(n, most=None, **body):
        run(**body)
        sm._gen["results"].clear()
        deliver(most)
        page.goto(root + "/compare")
        wait_images(n)
        page.wait_for_timeout(300)

    def sheet(button="#save"):
        with page.expect_download() as dl:
            page.click(button)
        return page.evaluate(GAPS, base64.b64encode(open(dl.value.path(), "rb").read()).decode())

    big = dict(cross, checkpoints=ANIMA[:3], seeds=2, judge="looks <b>best</b>")
    step("start", lambda: fresh(12, **big))
    step("side", lambda: page.evaluate(WIDTHS))
    step("fits side", lambda: page.evaluate(FITS))
    shot("crossed_side_2400.png")
    step("sheet side", sheet)
    step("button", lambda: page.inner_text("#reveal") + "|" + page.inner_text("#steps"))
    step("below", lambda: (page.click("#view-below", timeout=2000), page.wait_for_timeout(200), page.evaluate(WIDTHS))[-1])
    step("fits below", lambda: page.evaluate(FITS))
    shot("crossed_below_2400.png")
    step("sheet below", sheet)
    step("kept", lambda: (page.reload(), wait_images(12), page.get_attribute("#view-below", "aria-pressed"))[-1])
    step("side again", lambda: page.click("#view-side", timeout=2000))
    # the full-size view beside the grid
    page.evaluate("byId('setup').open = true")
    step("open", lambda: page.click("#grid tr:nth-child(3) .full >> nth=4", timeout=2000))
    page.wait_for_timeout(400)
    BOXES = "() => { const p = document.querySelector('.lightbox .panel').getBoundingClientRect(), g = byId('grid').getBoundingClientRect(); return [p.left - g.right, p.top, innerHeight - p.bottom, innerWidth - p.right]; }"
    step("beside", lambda: page.evaluate(BOXES))
    cap = lambda: page.inner_text(".lightbox .cap")
    step("cap", cap)
    step("map", lambda: page.evaluate("() => { const i = [...document.querySelectorAll('.map i:not(.sep)')]; return [i.length, i.findIndex(x => x.className === 'now')]; }"))
    step("here", lambda: page.evaluate("[...document.querySelectorAll('#grid .here')].map(x => x.dataset.at)"))
    step("blind", html)
    shot("fullsize_beside_2400.png")
    page.keyboard.press("ArrowLeft")
    step("left", cap)
    page.keyboard.press("Shift+ArrowLeft")
    step("block", cap)
    page.keyboard.press("ArrowUp")
    step("up", cap)
    page.focus("#cmp-own")
    page.keyboard.type("fx")
    step("typed", lambda: [page.input_value("#cmp-own"), dict(sm._compare["picks"])])
    page.evaluate("document.activeElement.blur(); byId('setup').open = false")
    page.keyboard.press("f")
    page.wait_for_function("document.querySelector('#grid .picked')")
    step("one pick", lambda: page.inner_text("#reveal") + "|" + page.inner_text("#tally"))
    step("map click", lambda: (page.click(".map i:not(.sep) >> nth=11", timeout=2000), cap())[-1])
    step("mark", lambda: (page.click(".lightbox .stage img", position={"x": 200, "y": 300}), page.wait_for_selector("#grid .spot"), page.keyboard.type("hand"),
                          page.keyboard.press("Enter"), page.wait_for_function("document.querySelector('.lightbox .notes').textContent.includes('hand')"),
                          len(sm._compare["flaws"]))[-1])
    # a small window: over the page, as before
    page.set_viewport_size({"width": 900, "height": 900})
    page.wait_for_timeout(600)
    step("over", lambda: page.evaluate("() => { const b = document.querySelector('.lightbox').getBoundingClientRect(), p = document.querySelector('.lightbox .panel').getBoundingClientRect(); return [b.width, b.height, p.top, p.bottom]; }"))
    shot("fullsize_over_900.png")
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    step("small", lambda: [page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"), page.evaluate(FITS), page.query_selector(".lightbox") is None])
    step("small widths", lambda: page.evaluate(WIDTHS))
    shot("crossed_900.png")
    page.set_viewport_size({"width": 2400, "height": 1200})
    # the tally, after a second pick
    second = sm._compare["rows"][1]["key"]
    letter = next(iter(sm._compare["picks"].values()))
    sm.ui_gen_compare_pick({"row": second, "letter": letter})
    page.wait_for_function("!byId('reveal').disabled", timeout=6000)
    page.once("dialog", lambda d: d.accept())
    page.click("#reveal")
    page.wait_for_selector("text=What was sent")
    step("tally", lambda: page.inner_text("#tally"))
    seen["names"] = dict(sm._compare["axes"])
    seen["picked"], seen["marked"] = letter, next(iter(sm._compare["flaws"])).split("|")[1]
    shot("tally_2400.png")
    step("judged sheet", lambda: sheet("#savejudged")[2:])
    if SHOTS:
        with page.expect_download() as dl:
            page.click("#savejudged")
        dl.value.save_as(os.path.join(SHOTS, "sheet_judged_crossed.png"))
    step("fits names", lambda: page.evaluate(FITS))
    # stopped halfway: two of three columns, and the third not at all
    run(checkpoints=ANIMA[:3], seeds=2)
    sm._gen["results"].clear()
    deliver(5)
    action("gen-compare-stop")
    page.goto(root + "/compare")
    wait_images(5)
    step("stopped", lambda: page.eval_on_selector_all("#grid .wait", "els => els.map(e => e.textContent)"))
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, "stopped_2400.png"), full_page=True)
    for row in sm._compare["rows"]:
        sm.ui_gen_compare_pick({"row": row["key"], "letter": "A"})
    step("stopped reveal", lambda: (page.wait_for_function("!byId('reveal').disabled", timeout=5000), True)[-1])
    run(checkpoints=ANIMA[:3], seeds=3)
    sm._gen["results"].clear()
    deliver(4)                                    # column A whole, one of B: only that row has something to choose from
    action("gen-compare-stop")
    page.goto(root + "/compare")
    wait_images(4)
    step("little left", lambda: page.inner_text("#reveal"))
    # CFG in steps: the seeds are groups of rows
    step("cfg start", lambda: fresh(12, checkpoints=ANIMA[:2], seeds=2, cfg={"from": 3, "to": 5, "step": 1}))
    step("cfg below", lambda: [len(page.query_selector_all("#grid table")), page.inner_text("#view")])
    step("cfg fits", lambda: page.evaluate(FITS))
    shot("cfg_below_2400.png")
    step("cfg side", lambda: (page.click("#view-side", timeout=2000), page.wait_for_timeout(200),
                              page.eval_on_selector_all("#grid table", "els => els.map(e => [Math.round(e.getBoundingClientRect().left), Math.round(e.getBoundingClientRect().top)])"))[-1])
    shot("cfg_side_2400.png")
    step("cfg one", lambda: (fresh(2, checkpoints=ANIMA[:2]), page.is_visible("#view"))[-1])
    # lying and standing rows together
    step("three", lambda: (fresh(3, checkpoints=ANIMA[:3]), max(h for _x, _y, _w, h in page.evaluate(WIDTHS)))[-1])
    shot("three_columns_2400.png")
    step("frames", lambda: (fresh(4, settings=dict(O, width=1216, height=832), checkpoints=ANIMA[:2], tests=["Full body"], own_frame=True), page.evaluate(FITS), page.evaluate(WIDTHS))[1:])
    shot("frames_2400.png")
    # the list of a type's checkpoints
    page.evaluate("byId('setup').open = true")
    page.click(".grp > summary >> nth=0")
    page.wait_for_timeout(200)
    step("columns", lambda: len(set(page.eval_on_selector_all(".grp >> nth=0 >> input[data-kind]", "els => els.map(e => Math.round(e.getBoundingClientRect().left))"))))
    shot("setup_2400.png")
    page.set_viewport_size({"width": 900, "height": 900})
    page.wait_for_timeout(300)
    step("columns small", lambda: page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
    shot("setup_900.png")
    page.evaluate("localStorage.clear()")         # "Side by side" is kept, also for the steps after these
    page.close()


# where the picture is on the screen, from what the browser drew: its own transform and shape, not the page's sums
DRAWN = """() => { const i = document.querySelector('.lightbox .stage img'), s = i.parentNode.getBoundingClientRect(), r = i.getBoundingClientRect(),
  k = Math.min(r.width / i.naturalWidth, r.height / i.naturalHeight), w = i.naturalWidth * k, h = i.naturalHeight * k;
  return { left: r.left + (r.width - w) / 2, top: r.top + (r.height - h) / 2, width: w, height: h, box: [s.left, s.top, s.right, s.bottom], z: r.width / s.width,
    cursor: getComputedStyle(i).cursor, says: byId('lbzoomed').textContent, slider: byId('lbzoom').value,
    marks: [...i.parentNode.querySelectorAll('.spot')].map(m => { const b = m.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2, b.width, getComputedStyle(m).visibility]; }) }; }"""


def zoom_steps(context, root, seen, width, height):
    """In the browser (1.6.0): zooming and moving in the full-size view, with a real wheel, mouse and keys."""
    run(settings=dict(O, width=1216, height=832), checkpoints=ANIMA[:2], tests=["Full body"], own_frame=True)     # a lying and a standing row
    sm._gen["results"].clear()
    deliver()
    page = context.new_page()
    page.set_viewport_size({"width": width, "height": height})
    page.goto(root + "/compare")
    page.wait_for_function("document.querySelectorAll('#grid img').length === 4", timeout=9000)
    drawn = lambda: page.evaluate(DRAWN)
    spots = lambda: [m[:2] for v in sm._compare["flaws"].values() for m in v]
    shot = lambda name: page.screenshot(path=os.path.join(SHOTS, name % width)) if SHOTS else None
    at = lambda d, x, y: ((x - d["left"]) / d["width"], (y - d["top"]) / d["height"])
    near = lambda a, b, by: all(abs(p - q) <= by for p, q in zip(a, b))
    covers = lambda d: d["left"] <= d["box"][0] + 1 and d["top"] <= d["box"][1] + 1 and d["left"] + d["width"] >= d["box"][2] - 1 and d["top"] + d["height"] >= d["box"][3] - 1

    def click(x, y):
        """A click on the image; the mark that came of it, once SMACLE has it."""
        had = len(spots())
        page.mouse.click(x, y)
        for _ in range(20):
            page.wait_for_timeout(50)
            if len(spots()) > had:
                break
        page.wait_for_timeout(150)
        page.evaluate("document.activeElement.blur()")
        return spots()[had:]

    def drag(x, y, dx, dy):
        page.mouse.move(x, y)
        page.mouse.down()
        for i in range(1, 6):
            page.mouse.move(x + dx * i / 5, y + dy * i / 5)
        cursor = drawn()["cursor"]
        page.mouse.up()
        page.wait_for_timeout(100)
        return cursor

    def step(name, fn):
        try:
            seen[name] = fn()
        except Exception as err:
            seen[name] = "stopped: " + str(err).split("\n")[0]

    page.click("#grid .full >> nth=2")            # the standing row
    page.wait_for_function("document.querySelector('.lightbox .stage img').naturalHeight > 0")
    page.wait_for_timeout(300)
    fit = drawn()
    seen["fit"] = [round(fit["z"], 3), fit["cursor"], fit["says"], fit["slider"]]
    step("whole", lambda: page.evaluate("() => { const p = document.querySelector('.lightbox .panel'), r = p.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight && p.scrollHeight <= p.clientHeight + 1; }"))
    x, y = fit["left"] + fit["width"] * 0.45, fit["top"] + fit["height"] * 0.4
    step("mark at fit", lambda: near(click(x, y)[0], (0.45, 0.4), 0.002))
    fit = drawn()                                 # with a mark the caption can take a line more, as before
    x, y = fit["left"] + fit["width"] * 0.45, fit["top"] + fit["height"] * 0.4

    def still():
        """A drag at the whole image: the browser takes the picture along, as before; no mark, and the picture stays."""
        had = len(spots())
        drag(x, y, 50, 30)
        page.wait_for_timeout(300)
        return [len(spots()) - had, drawn()["left"] == fit["left"], page.query_selector(".lightbox") is not None]
    step("drag at fit", still)

    def wheel():
        scrolled = page.evaluate("scrollY")
        page.mouse.move(x, y)
        page.mouse.wheel(0, -500)
        page.wait_for_timeout(100)
        d = drawn()
        return [round(d["z"], 2), d["says"], d["slider"], d["cursor"], near(at(d, x, y), (0.45, 0.4), 0.002), d["box"] == fit["box"], page.evaluate("scrollY") == scrolled,
                near(d["marks"][0][:2], (x, y), 1.5), d["marks"][0][2] == fit["marks"][0][2] if fit["marks"] else d["marks"][0][2] == 46]
    step("wheel", wheel)

    def pan():
        before, had = drawn(), len(spots())
        cursor = drag(x, y, 60, 40)
        d = drawn()
        return [cursor, d["cursor"], round(d["left"] - before["left"]), round(d["top"] - before["top"]), near(d["marks"][0][:2], (x + 60, y + 40), 1.5), len(spots()) - had]
    step("pan", pan)

    def mark():
        d = drawn()
        u, px, py = [], d["box"][0] + 0.6 * (d["box"][2] - d["box"][0]), d["box"][1] + 0.7 * (d["box"][3] - d["box"][1])
        u.append(near(click(px, py)[0], at(d, px, py), 0.002))
        page.mouse.move(px - 60, py - 60)             # a hand that is not quite still still clicks
        page.mouse.down()
        page.mouse.move(px - 58, py - 59)
        page.mouse.up()
        page.wait_for_timeout(500)
        u.append(near(spots()[-1], at(d, px - 58, py - 59), 0.004))
        page.evaluate("document.activeElement.blur()")
        d = drawn()
        u.append(near(d["marks"][1][:2], (px, py), 1.5))
        page.mouse.click(d["marks"][0][0], d["marks"][0][1])
        page.wait_for_timeout(100)
        u.append(page.evaluate("document.querySelector('.lightbox .spot.sel').dataset.i"))
        page.evaluate("document.activeElement.blur()")
        return u + [len(spots())]
    step("mark zoomed", mark)
    shot("zoomed_marks_%d.png")

    def edges():
        out, had = [], len(spots())
        for _ in range(8):                                      # far enough in for marks to go out of sight
            page.keyboard.press("]")
        for way in (1, -1):                                     # to one corner, and on; then to the other
            d = drawn()
            mid = (d["box"][0] + d["box"][2]) / 2, (d["box"][1] + d["box"][3]) / 2
            for _ in range(8):
                drag(mid[0], mid[1], way * 0.45 * (d["box"][2] - d["box"][0]), way * 0.45 * (d["box"][3] - d["box"][1]))
            out.append(covers(drawn()))
        d = drawn()
        out.append([(m[3] == "hidden") == (not (d["box"][0] <= m[0] <= d["box"][2] and d["box"][1] <= m[1] <= d["box"][3])) for m in d["marks"]] == [True] * 3 and "hidden" in [m[3] for m in d["marks"]])
        return out + [len(spots()) - had, page.query_selector(".lightbox") is not None]
    step("edges", edges)

    def beside_it():
        d, had = drawn(), len(spots())
        page.mouse.move(d["box"][0] + 80, d["box"][1] + 80)
        page.mouse.down()
        page.mouse.move(d["box"][0] + 20, d["box"][1] + 60)
        page.mouse.move(d["box"][0] - 60, d["box"][1] + 60)     # let go outside the view
        page.mouse.up()
        page.wait_for_timeout(200)
        return [page.query_selector(".lightbox") is not None, len(spots()) - had]
    step("let go outside", beside_it)

    def keys():
        page.keyboard.press("0")
        out = [round(drawn()["z"], 2)]
        for key in ("]", "]", "[", "Control+]", "Control+]", "Control+["):
            page.keyboard.press(key)
            out.append(round(drawn()["z"], 2))
        # AltGr on a German keyboard, as Windows sends it; and with Cmd (back, on a Mac) it is not ours
        out.append(page.evaluate("[[{ key: ']', ctrlKey: true, altKey: true }], [{ key: '[', metaKey: true }], [{ key: '0', ctrlKey: true }]].map(([o]) => document.body.dispatchEvent(new KeyboardEvent('keydown', Object.assign({ bubbles: true, cancelable: true }, o))))"))
        out.append(round(drawn()["z"], 2))
        for _ in range(40):
            page.keyboard.press("]")
        out.append(round(drawn()["z"], 2))
        return out
    step("keys", keys)

    def slider():
        out = []
        for value in ("250", "100", "400"):
            page.fill("#lbzoom", value)
            d = drawn()
            out.append([round(d["z"], 2), d["says"], near(at(d, (d["box"][0] + d["box"][2]) / 2, (d["box"][1] + d["box"][3]) / 2), (0.5, 0.5), 0.3), d["box"] == fit["box"]])
        page.dblclick("#lbzoom")
        out.append([round(drawn()["z"], 2), page.evaluate("document.activeElement.id")])
        page.click("#lbzoom")
        out.append([1.5 < drawn()["z"] < 3.5, page.evaluate("document.activeElement.id")])
        page.focus("#lbzoom")
        page.keyboard.press("0")
        out.append(round(drawn()["z"], 2))
        page.evaluate("document.activeElement.blur()")
        return out
    step("slider", slider)

    def others():
        page.keyboard.press("0")
        page.mouse.move(x, y)
        page.mouse.wheel(0, -1000)
        page.wait_for_timeout(100)
        middle = lambda d: at(d, (d["box"][0] + d["box"][2]) / 2, (d["box"][1] + d["box"][3]) / 2)
        one = drawn()
        out = []
        for key in ("ArrowRight", "ArrowUp", "ArrowDown"):        # the same shape, the lying row, and back
            page.keyboard.press(key)
            page.wait_for_timeout(300)
            d = drawn()
            out.append([page.inner_text(".lightbox .cap b"), round(d["z"], 2), covers(d), [round(v, 3) for v in middle(d)]])
        return [[round(v, 3) for v in middle(one)]] + out
    step("others", others)
    shot("zoomed_other_%d.png")

    def outside():
        page.evaluate("document.body.style.paddingBottom = '3000px'; scrollTo(0, 0)")
        z = drawn()["z"]
        page.mouse.move(20, 300)
        page.mouse.wheel(0, 200)
        page.wait_for_timeout(300)
        out = [page.evaluate("scrollY") > 0, drawn()["z"] == z]
        page.evaluate("document.body.style.paddingBottom = ''")
        return out
    step("wheel elsewhere", outside)

    def typing():
        page.keyboard.press("ArrowLeft")
        d = drawn()
        page.mouse.click(d["marks"][0][0], d["marks"][0][1]) if d["marks"][0][3] == "visible" else page.focus("#lbword")
        page.fill("#lbword", "")
        page.keyboard.type("[0]")
        page.keyboard.press("Control+[")
        drag(d["box"][0] + 100, d["box"][1] + 200, 30, 10)
        out = [page.input_value("#lbword"), page.evaluate("document.activeElement.id"), round(d["z"] - drawn()["z"], 2)]
        page.evaluate("document.activeElement.blur()")
        return out
    step("typing", typing)

    def named():
        for row in sm._compare["rows"]:
            sm.ui_gen_compare_pick({"row": row["key"], "letter": "A"})
        page.wait_for_function("!byId('reveal').disabled", timeout=6000)
        sm.ui_gen_compare_reveal()
        page.wait_for_function("last.c.names", timeout=6000)
        page.wait_for_timeout(300)
        page.mouse.move(x, y)
        z, had = drawn()["z"], len(spots())
        page.mouse.wheel(0, 100)
        page.wait_for_timeout(100)
        d = drawn()
        drag(x, y, -40, -30)
        e = drawn()
        page.mouse.click(x, y)
        page.wait_for_timeout(300)
        return [round(z - d["z"], 2), round(e["left"] - d["left"]), round(e["top"] - d["top"]), len(spots()) - had]
    step("names shown", named)

    def again():
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        page.click("#grid img >> nth=2")
        page.wait_for_timeout(300)
        return [round(drawn()["z"], 2), page.evaluate("Object.keys(localStorage).concat(Object.keys(sessionStorage)).filter(k => /zoom/i.test(k)).length")]
    step("opened again", again)
    page.close()


def anyway_steps(context, root, seen):
    """In the browser (1.6.0): "Show the names anyway", only for a stopped blind comparison with rows still to pick."""
    page, asked = context.new_page(), []
    page.set_viewport_size({"width": 1920, "height": 1080})
    there = lambda: [page.is_visible("#reveal-anyway"), page.is_visible("#reveal") and page.is_disabled("#reveal")]

    def fresh(most, stop=False, **body):
        run(checkpoints=ANIMA[:3], seeds=3, **body)
        sm._gen["results"].clear()
        deliver(most)
        if stop:
            action("gen-compare-stop")
        page.goto(root + "/compare")
        page.wait_for_function("document.querySelectorAll('#grid img').length === %d" % (most or 9), timeout=9000)
        page.wait_for_timeout(200)

    def answer(yes):
        page.once("dialog", lambda d: (asked.append(d.message), d.accept() if yes else d.dismiss()))
        page.click("#reveal-anyway")
        page.wait_for_timeout(400)

    fresh(5)
    seen["busy"] = there()
    fresh(None)
    seen["done"] = there()
    fresh(8, stop=True, blind=False)
    seen["not blind"] = there()
    fresh(8, stop=True)                           # A and B whole, two of C
    seen["stopped"] = there()
    rows = [row["key"] for row in sm._compare["rows"]]
    sm.ui_gen_compare_pick({"row": rows[0], "letter": "B"})
    sm.ui_gen_compare_flaw({"row": rows[1], "letter": "A", "x": 0.5, "y": 0.5, "label": "hand"})
    page.wait_for_function("byId('reveal').textContent.includes('2 rows')", timeout=6000)
    answer(False)
    seen["refused"] = there() + [sm._compare["revealed"]]
    answer(True)
    names = sm._compare["names"]
    seen["shown"] = there() + [sm._compare["revealed"], all(n in page.inner_text("#grid") for n in names.values()), page.is_visible("#hide")]
    seen["tally"] = page.inner_text("#tally")
    seen["tally right"] = [names[l] in seen["tally"] for l in "ABC"]
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, "anyway_1920.png"))
    with page.expect_download() as dl:
        page.click("#savejudged")
    seen["sheet"] = [open(dl.value.path(), "rb").read(8) == b"\x89PNG\r\n\x1a\n", page.inner_text("#saved")]
    if SHOTS:
        dl.value.save_as(os.path.join(SHOTS, "anyway_sheet.png"))
    page.click("#hide")
    page.wait_for_timeout(400)
    seen["hidden"] = there()
    for key in rows[1:]:
        sm.ui_gen_compare_pick({"row": key, "letter": "A"})
    page.wait_for_function("!byId('reveal').disabled", timeout=6000)
    seen["all picked"] = there()
    sm.ui_gen_compare_pick({"row": rows[1], "letter": None})
    fresh(8, stop=True)
    answer(True)                                  # nothing picked, nothing marked
    seen["nothing"] = [page.inner_text("#tally"), page.is_visible("#savejudged")]
    seen["asked"] = asked[0]
    page.close()


def seed_steps(browser, root, seen):
    """In the browser (1.6.0): seeds as blocks without CFG steps, and the whole image again when another one is clicked."""
    context = browser.new_context(viewport={"width": 1920, "height": 1080}, color_scheme="dark")       # nothing kept from other steps
    page, errors = context.new_page(), []
    page.on("pageerror", lambda e: errors.append(str(e)))
    shot = lambda name: page.screenshot(path=os.path.join(SHOTS, name)) if SHOTS else None
    cap = lambda: page.inner_text(".lightbox .cap")
    zoom = lambda: page.evaluate("[lb.z, lb.cx, lb.cy].map(v => Math.round(v * 1000) / 1000)")
    tables = lambda: page.eval_on_selector_all("#grid table", "els => els.map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top)]; })")
    texts = lambda: "|".join(page.inner_text(x) for x in ("#reveal", "#steps", "#tally"))

    def step(name, fn):
        try:
            seen[name] = fn()
        except Exception as err:
            seen[name] = "stopped: " + str(err).split("\n")[0]

    def fresh(n, **body):
        run(**body)
        sm._gen["results"].clear()
        deliver()
        page.goto(root + "/compare")
        page.wait_for_function("document.querySelectorAll('#grid img').length === %d" % n, timeout=20000)
        page.wait_for_timeout(300)

    def click(what):
        page.click(what, timeout=2000)
        page.wait_for_timeout(200)

    def sheet(button="#save", name=None):
        with page.expect_download() as dl:
            page.click(button)
        if SHOTS and name:
            dl.value.save_as(os.path.join(SHOTS, name))
        return page.evaluate(GAPS, base64.b64encode(open(dl.value.path(), "rb").read()).decode())

    step("start", lambda: fresh(6, checkpoints=ANIMA[:2], seeds=3))
    step("below", lambda: [page.is_visible("#view"), page.inner_text("#view-what"), page.get_attribute("#view-below", "aria-pressed"), len(tables()), page.query_selector("#grid tr.first") is None,
                           page.query_selector("#grid h3") is None])
    step("below texts", texts)
    step("below widths", lambda: page.evaluate(WIDTHS))
    step("sheet below", sheet)
    shot("seeds_below_1920.png")
    step("side", lambda: (click("#view-side"), tables())[-1])
    step("titles", lambda: page.eval_on_selector_all("#grid h3", "els => els.map(e => e.textContent)"))
    seen["seeds"] = ["Seed %s" % row["seed"] for row in sm._compare["rows"]]
    step("side widths", lambda: page.evaluate(WIDTHS))
    step("side texts", lambda: texts() + "|" + page.get_attribute("#grid img", "title"))
    step("sheet side", lambda: sheet(name="seeds_sheet_side.png"))
    shot("seeds_side_1920.png")
    # the full-size view: where it is, the map, the keys
    rows = [row["key"] for row in sm._compare["rows"]]
    cell = lambda i, l: '#grid .cell[data-at="%s|%s"]' % (rows[i], l)
    step("open", lambda: (click(cell(0, "B") + " .full"), page.wait_for_timeout(300), cap())[-1])
    step("map", lambda: page.evaluate("() => [byId('lbmap').className, document.querySelectorAll('.map .line').length, [...document.querySelectorAll('.map i:not(.sep)')].findIndex(x => x.className === 'now')]"))
    step("keys", lambda: [(page.keyboard.press(k), page.wait_for_timeout(100), " ".join(cap().split()))[-1] for k in ("Shift+ArrowRight", "ArrowRight", "Shift+ArrowLeft", "ArrowUp", "ArrowDown")])

    # the zoom: a click on another image starts with the whole image, the arrow keys keep it
    def zoomed():
        b = page.query_selector(".lightbox .stage").bounding_box()
        page.mouse.move(b["x"] + b["width"] * 0.6, b["y"] + b["height"] * 0.4)
        page.mouse.wheel(0, -500)
        page.wait_for_timeout(150)
        return zoom()

    def keeps(what):
        was = zoomed()
        what()
        page.wait_for_timeout(200)
        return [was[0] > 1, zoom() == was, zoom(), page.inner_text("#lbzoomed"), page.evaluate("document.querySelector('.lightbox .stage img').style.transform")]
    step("zoom arrow", lambda: keeps(lambda: page.keyboard.press("ArrowRight"))[:2])
    step("zoom map", lambda: keeps(lambda: page.click(".map i:not(.sep) >> nth=1", timeout=2000))[1:])
    step("zoom cell", lambda: keeps(lambda: page.click(cell(1, "A") + " .full", timeout=2000))[1:])
    step("zoom same", lambda: [keeps(lambda: page.click(cell(1, "A") + " .full", timeout=2000))[1], keeps(lambda: page.click(".map i.now", timeout=2000))[1]])
    page.keyboard.press("Escape")
    # picks and marks, the names, the other sheet
    for key, letter in zip(rows[:2], "AB"):
        sm.ui_gen_compare_pick({"row": key, "letter": letter})
    sm.ui_gen_compare_flaw({"row": rows[1], "letter": "A", "x": 0.5, "y": 0.5, "label": "hand"})
    step("one left", lambda: (page.wait_for_function("byId('reveal').textContent.includes('1 ')", timeout=6000), page.wait_for_timeout(200), texts())[-1])
    sm.ui_gen_compare_pick({"row": rows[2], "letter": "A"})
    page.wait_for_function("!byId('reveal').disabled", timeout=6000)
    page.once("dialog", lambda d: d.accept())
    page.click("#reveal")
    page.wait_for_selector("text=What was sent")
    step("tally", lambda: page.inner_text("#tally"))
    step("sheet judged", lambda: sheet("#savejudged", "seeds_sheet_judged.png"))
    shot("seeds_names_1920.png")
    step("open named", lambda: (click(cell(0, "A") + " img"), page.wait_for_timeout(200), keeps(lambda: page.click(cell(2, "B") + " img", timeout=2000))[1:])[-1])
    page.keyboard.press("Escape")
    # one row per encoder's block in a crossed comparison: that stays a row, over all blocks together
    step("crossed", lambda: (fresh(4, **dict(cross, checkpoints=ANIMA[:2], seeds=1)), click("#view-below"), len(tables()), texts())[-2:])
    # a stopped one, and many columns: the grid scrolls sideways, the page does not
    page.evaluate("byId('setup').open = false")
    step("many", lambda: fresh(56, checkpoints=ANIMA[:14], seeds=4))
    WIDE = """() => { const g = byId('grid'), i = [...g.querySelectorAll('img')].map(x => x.getBoundingClientRect()), b = g.getBoundingClientRect();
      return [document.documentElement.scrollWidth - document.documentElement.clientWidth, g.scrollWidth > g.clientWidth, i[0].left >= b.left, Math.min(...i.map(x => Math.round(x.width))), new Set(i.map(x => Math.round(x.top))).size]; }"""
    step("many side", lambda: page.evaluate(WIDE))
    shot("seeds_many_1920.png")
    step("many beside", lambda: (click("#grid .full"), page.keyboard.press("Control+ArrowRight"), page.wait_for_timeout(500), page.evaluate(WIDE)[:2], " ".join(cap().split()), page.evaluate("""() => {
      const h = document.querySelector('#grid .here').getBoundingClientRect(), g = byId('grid').getBoundingClientRect(), p = document.querySelector('.lightbox .panel').getBoundingClientRect(), m = byId('lbmap').getBoundingClientRect();
      return [h.left >= g.left - 1 && h.right <= g.right + 1, p.left >= g.right, m.right <= p.right && m.left >= p.left]; }"""))[-3:])
    shot("seeds_many_beside_1920.png")
    step("many sheet", lambda: (page.keyboard.press("Escape"), sheet(name="seeds_sheet_many.png")[2:])[-1])
    seen["errors"] = errors
    context.close()


# Changes every box, list and tick of the set-up once, in each of the three kinds of comparison, and puts it back. After each change
# the lines drawTexts() writes must be what drawTexts() would write now. Gives [how many were changed, those that left a line behind]
STALE = """() => {
  const ids = ['size-pick', 'scale-now', 'size-now', 'seed-now', 'sampler-name', 'sum-sampler', 'sum-loras', 'sum-more'];
  const lines = () => JSON.stringify([ids.map(i => [byId(i).value, byId(i).className, byId(i).textContent]),
    [...document.querySelectorAll('#hires .pass')].map(p => [p.style.display, ...[...p.querySelectorAll('output')].map(o => o.textContent)])]);
  const late = [], fire = e => ['input', 'change'].forEach(t => e.dispatchEvent(new Event(t, { bubbles: true })));
  const look = name => { const shown = lines(); drawTexts(); if (lines() !== shown) late.push(name); };
  const all = () => [...document.querySelectorAll('#setup input, #setup select, #setup textarea')].filter(e => !e.disabled);
  let count = 0;
  const kinds = ['cmp-what-enc', 'cmp-what-both', 'cmp-what-ck'];
  if (!pageSet.loras.length) addLora();
  setField('hires_passes', '2');
  for (const kind of kinds) {
    byId(kind).click(); look(kind);
    for (let i = 0; i < all().length; i++) {
      const e = all()[i], name = kind + ': ' + (e.id || e.title || e.dataset.k || e.dataset.set || e.dataset.cfg || e.type);
      if (!e || e.type === 'radio') continue;
      count++;
      drawTexts();                                        // so that a line left behind is counted for this control only
      if (e.type === 'checkbox') { e.click(); look(name); if (e.isConnected) e.click(); continue; }
      const was = e.value;
      if (e.tagName === 'SELECT') { if (e.options.length < 2) continue; e.selectedIndex = (e.selectedIndex + 1) % e.options.length; }
      else e.value = e.type === 'number' || e.type === 'range' ? String(Number(e.value) + Number(e.step || 1) * (Number(e.value) >= Number(e.max || 1e9) ? -1 : 1)) : e.id === 'set-seed' ? '78' : 'x';
      fire(e); look(name);
      const back = e.isConnected ? e : all()[i];
      if (back) { back.value = was; fire(back); }
    }
    document.querySelectorAll('#setup button').forEach(b => { if (/swapSize|setField|addLora/.test(b.getAttribute('onclick') || '')) { count++; b.click(); look(kind + ': ' + b.textContent); } });
  }
  return [count, late];
}"""


def own_steps(browser, root, seen):
    """In the browser (1.8.0): the page's own settings. Generate is open next to it all the time."""
    before = json.loads(json.dumps(sm.load_settings()))
    presets = {"types": {"Anima": {"values": {"sampler": "er_sde", "scheduler": "simple", "steps": "30", "cfg": "4", "clip_skip": 1, "width": "832", "height": "1216"}}}, "models": {}}
    sm.save_settings(dict({k: v for k, v in before.items() if k != "compare_page"}, checkpoint_presets=presets, generate=dict(O, width=1024, height=1024, positive="remembered prompt", loras=[])))
    context = browser.new_context(viewport={"width": 1920, "height": 1080})
    page, gen, errors = context.new_page(), context.new_page(), []
    for p in (page, gen):
        p.on("pageerror", lambda e: errors.append(str(e)))
    tick = lambda *names: [page.evaluate("n => [...document.querySelectorAll('#cmp-list input[data-kind]')].find(i => i.value === n).click()", n) for n in names]
    planned = lambda: (page.wait_for_function("plan && !plan.problem", timeout=9000), page.wait_for_timeout(50))
    kept = lambda: sm.load_settings().get("compare_page") or {}

    def opened():
        page.goto(root + "/compare")
        page.wait_for_function("boxes.groups && boxes.groups.Anima && pageSet && state")
        page.evaluate("byId('setup').open = true")

    def step(name, fn):
        try:
            seen[name] = fn()
        except Exception as err:
            seen[name] = "stopped: " + str(err).split("\n")[0]

    def start():
        run(checkpoints=[])
        sm._gen["results"].clear()
        planned()
        page.wait_for_function("!byId('cmp-go').disabled", timeout=9000)
        page.click("#cmp-go")
        page.wait_for_function("!starting && !byId('setup').open", timeout=9000)
        graphs = [g for _p, g in sent]
        run(checkpoints=[])
        page.wait_for_function("state && !state.running", timeout=9000)
        page.evaluate("byId('setup').open = true")
        return graphs

    page.bring_to_front()
    opened()
    step("untouched", lambda: "compare_page" in sm.load_settings())
    tick(ANIMA[1], ILL)
    page.select_option("#cmp-seeds", "1")
    planned()
    BLOCK = "() => [boxes.groups.Anima.size1.textContent, boxes.groups.Anima.sum.textContent, byId('size-now').textContent, byId('size-types').textContent]"
    step("square", lambda: page.evaluate(BLOCK) + [sorted(ks(g)[4:] for g in start())])
    CLOSE = page.is_visible(".grp button:text(\"Make this page's size\")") if page.evaluate("boxes.groups.Anima.box.open = true") else None
    seen["close button"] = CLOSE
    presets["types"]["Anima"]["values"].update(width="1024", height="1536", scale=1.25)
    sm.set_settings(checkpoint_presets=presets)
    page.evaluate("refreshTypes()")
    page.wait_for_function("(opts.compare_types.Anima.size || [])[1] === '1536' && plan && !plan.problem", timeout=4000)
    step("far", lambda: page.evaluate(BLOCK) + [page.evaluate("boxes.groups.Anima.sizeText.textContent"), page.evaluate("boxes.groups.Anima.sizeUse.textContent"), sorted(ks(g)[4:] for g in start())])
    step("far click", lambda: (page.evaluate("boxes.groups.Anima.sizeUse.click()"), planned(), page.evaluate(BLOCK) + [page.evaluate("[pageSet.width, pageSet.height, pageSet.scale].join()"), sorted(ks(g)[4:] for g in start())])[-1])
    # a test prompt in its own frame, alone: the turned size is not taken for another one
    page.evaluate("byId('cmp-screen').click(); byId('cmp-tests-box').open = true; [...document.querySelectorAll('#cmp-tests input')].find(i => i.value === 'Colours').click(); byId('cmp-own-frame').click()")
    planned()
    step("turned", lambda: page.evaluate(BLOCK))
    page.evaluate("byId('cmp-screen').click(); [...document.querySelectorAll('#cmp-tests input')].find(i => i.value === 'Colours').click(); byId('cmp-own-frame').click()")
    presets["types"]["Anima"]["values"].update(width="832", height="1216", scale=1)
    sm.set_settings(checkpoint_presets=presets)
    page.evaluate("refreshTypes()")
    page.wait_for_function("(opts.compare_types.Anima.size || [])[1] === '1216' && plan && !plan.problem", timeout=4000)
    step("one click", lambda: (page.evaluate("boxes.groups.Anima.sizeUse.click()"), planned(), page.evaluate(BLOCK) + [page.input_value("#size-pick"), sorted(ks(g)[4:] for g in start())])[-1])
    page.evaluate("setField('scale', 1)")
    page.select_option("#size-pick", "1216x832")
    page.fill("#set-seed", "555")
    step("picked", lambda: sorted(ks(g)[4:] + (g["6"]["inputs"]["seed"],) for g in start()))
    # Generate changes: nothing here does
    gen.goto(root + "/generate")
    gen.wait_for_function("document.getElementById('steps').value === '21'")
    FIELDS_NOW = "() => JSON.stringify([pageSet, byId('positive').value, byId('negative').value, setupBody().settings.width, byId('set-width').value])"
    was = page.evaluate(FIELDS_NOW)
    gen.evaluate("() => { const put = (k, v) => { document.getElementById(k).value = v; }; put('width', '768'); put('height', '1344'); put('seed', '9'); put('steps', '18'); put('positive', 'typed later in Generate'); addLora('generate-only.safetensors', 0.5); setHires(1, []); put('upscaler', '2x-soft.pth'); }")
    gen.dispatch_event("#steps", "change")
    page.wait_for_timeout(300)
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    page.wait_for_timeout(400)
    page.evaluate("loadOptions()")
    page.wait_for_timeout(400)
    step("left alone", lambda: page.evaluate(FIELDS_NOW) == was)
    # where the images go is Generate's, and said
    step("engine", lambda: page.inner_text("#engine-line"))
    gen.evaluate("document.getElementById('keep_meta').click()")
    step("engine off", lambda: (page.wait_for_function("byId('engine-line').textContent.includes('without settings')", timeout=4000), page.evaluate("setupBody().settings.keep_meta"))[-1])
    gen.evaluate("document.getElementById('keep_meta').click()")
    # the button
    page.click("#take-gen")
    page.wait_for_function("String(pageSet.width) === '768'", timeout=4000)
    step("copied", lambda: page.evaluate("() => { const s = pageSet; return [s.width, s.height, s.seed, s.steps, s.loras.map(l => l.name + l.weight).join(), String(s.hires_passes), s.upscaler, byId('positive').value, byId('fold-loras').open, byId('fold-more').open]; }"))
    step("copy said", lambda: page.inner_text("#copy-said"))
    # LoRA, upscaler and hires fix of the page reach the graph
    page.select_option("#set-upscaler", "4x-final.pth")
    page.fill("#loras input.num", "0.85")
    page.select_option("#set-hires_passes", "2")
    page.evaluate("() => { const e = document.querySelectorAll('#hires .pass')[1].querySelector('[data-k=steps]'); e.value = '7'; e.dispatchEvent(new Event('input')); }")

    def graph():
        g = next(x for x in start() if x["1"]["inputs"]["ckpt_name"] == ILL)
        nodes = list(g.values())
        of = lambda kind: [n["inputs"] for n in nodes if n["class_type"] == kind]
        return [[(l["lora_name"], l["strength_model"]) for l in of("LoraLoader")], [u["model_name"] for u in of("UpscaleModelLoader")], [k["steps"] for k in of("KSampler")]]
    step("graph", graph)
    page.wait_for_timeout(600)
    step("kept", lambda: [kept().get("width"), kept().get("seeds"), kept().get("loras"), "typed later" in json.dumps(kept()), "remembered" in json.dumps(kept()), sorted(kept())])
    # another browser, and a reload: the same settings, upscaler and hires fix off, the prompt filled in once
    other = browser.new_context()
    second = other.new_page()
    second.goto(root + "/compare")
    second.wait_for_function("boxes.groups && pageSet")
    step("reloaded", lambda: second.evaluate("() => [byId('set-width').value, byId('set-height').value, byId('set-seed').value, byId('cmp-seeds').value, pageSet.loras.map(l => l.name + l.weight).join(), byId('set-upscaler').value, byId('set-hires_passes').value, pageSet.hires[1].steps, byId('positive').value, groups.Anima.text_encoder, byId('fold-more').open]"))
    other.close()
    # a seed past 2^53, which JavaScript rounds as a number: kept, opened again, sent, and copied without a Generate tab
    big = "18446744073709551000"
    page.fill("#set-seed", big)
    page.wait_for_timeout(700)
    opened()
    step("big seed", lambda: [page.input_value("#set-seed"), (tick(ANIMA[1], ILL), page.select_option("#cmp-seeds", "1"), sorted({str(g["6"]["inputs"]["seed"]) for g in start()}))[-1]])
    gen.goto("about:blank")
    kept_page = sm.load_settings()["compare_page"]
    with sm.changing_settings() as now:
        now["generate"] = dict(now["generate"], seed=big)
        now.pop("compare_page")
    opened()
    step("big seed first", lambda: page.input_value("#set-seed"))
    page.fill("#set-seed", "5")
    page.click("#take-gen")
    page.wait_for_function("byId('copy-said').textContent.startsWith('Copied')", timeout=4000)
    step("big seed copied", lambda: [page.input_value("#set-seed"), page.evaluate("String(setupBody().settings.seed)")])
    sm.set_settings(compare_page=kept_page)
    opened()
    # a change right before leaving is not lost
    page.evaluate("byId('fold-sampler').open = true")
    page.fill("#set-steps", "29")
    opened()
    step("last change", lambda: (page.wait_for_timeout(300), kept().get("steps"))[-1])
    # the lines drawTexts() writes follow every control of the set-up, not only the image count (1.8.0: "Seeds" left the line under it as it was)
    step("seed line", lambda: page.evaluate("""() => { const seeds = byId('cmp-seeds'), was = seeds.value; setField('seed', '77');
      const out = ['4', '2', '1'].map(v => { seeds.value = v; seeds.dispatchEvent(new Event('change', { bubbles: true })); return byId('seed-now').textContent; });
      seeds.value = was; seeds.dispatchEvent(new Event('change', { bubbles: true })); return out; }"""))
    step("stale lines", lambda: page.evaluate(STALE))
    # text encoders: the page's own checkpoint and VAE; what is missing is said, not guessed
    page.evaluate("setField('hires_passes', '0'); pageSet.loras = []; drawLoras(); fieldChanged()")
    page.check("#cmp-what-enc")
    page.select_option("#cmp-seeds", "1")
    tick("qwen.safetensors", "qwen-b.safetensors")
    page.select_option("#set-model", ANIMA[4])
    page.select_option("#set-te_type", "flux")
    page.select_option("#set-vae", "ae.safetensors")
    page.fill("#set-steps", "13")
    step("encoder graph", lambda: [(g["1"]["inputs"]["ckpt_name"], g["11"]["inputs"]["clip_name"], g["11"]["inputs"]["type"], g["12"]["inputs"]["vae_name"], ks(g)[2]) for g in start()])
    page.evaluate("pageSet.model = 'elsewhere.safetensors'; drawFields(); fieldChanged()")
    page.wait_for_function("plan", timeout=4000)
    step("elsewhere", lambda: [page.inner_text("#cmp-estimate"), page.is_disabled("#cmp-go"), page.evaluate("byId('set-model').selectedOptions[0].textContent")])
    page.evaluate("pageSet.loras = [{ name: '<img src=x onerror=window.hacked=1>', weight: 1 }]; drawLoras(); fieldChanged()")
    step("odd lora", lambda: [page.evaluate("byId('loras').textContent.includes('Not on this instance')"), page.evaluate("pageSettings().loras.length"), page.evaluate("window.hacked || 0")])
    # crossed: the page's VAE and encoder type
    page.evaluate("pageSet.loras = []; pageSet.model = 'x'; drawFields(); fieldChanged()")
    page.check("#cmp-what-both")
    page.evaluate("cmpTicks.checkpoints.clear(); cmpTicks.checkpoints.add('%s'); cmpTicks.checkpoints.add('%s'); compareOpen()" % (ANIMA[4], ANIMA[5]))
    step("crossed graph", lambda: sorted({(g["1"]["inputs"]["ckpt_name"], g["11"]["inputs"]["clip_name"], g["11"]["inputs"]["type"], g["12"]["inputs"]["vae_name"]) for g in start()}))
    # a drop fills the boxes themselves
    page.evaluate(DROP, ["mine.png", "image/png", base64.b64encode(drop_png).decode(), ""])
    page.wait_for_function("!!picture", timeout=4000)
    step("drop boxes", lambda: page.evaluate("() => ['width', 'height', 'seed', 'sampler', 'scheduler', 'steps', 'cfg', 'vae'].map(k => byId('set-' + k).value).concat([document.querySelector('#loras select').value, document.querySelector('#loras input').value])"))
    seen["errors"] = errors
    context.close()
    sm.save_settings(before)


def once_steps(browser, root, seen):
    """In the browser (1.9.2): the lists are asked once when the comparison page opens. The status answering first (the
    tunnel ready while the lists are still on their way) must not make a second look that wipes a change made meanwhile."""
    before = json.loads(json.dumps(sm.load_settings()))
    sm.save_settings({k: v for k, v in before.items() if k != "compare_page"})
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.add_init_script("""
      const smacleFetch = window.fetch.bind(window);
      let smacleOptions = 0;
      window.fetch = (url, ...rest) => {
        if (String(url).includes("/api/gen/options")) {
          window.__optionsAsked = ++smacleOptions;
          // the first answer is held back after it came in: the page's status poll answers before it
          if (smacleOptions === 1) return smacleFetch(url, ...rest).then(res => new Promise(ok => setTimeout(() => ok(res), 1200)));
        }
        return smacleFetch(url, ...rest);
      };
    """)
    page, errors = context.new_page(), []
    page.on("pageerror", lambda e: errors.append(str(e)))
    try:
        page.goto(root + "/compare")
        page.wait_for_function("pageSet && boxes.groups && boxes.groups.Anima", timeout=8000)
        page.select_option("#cmp-seeds", "1")
        page.wait_for_timeout(1900)
        seen["asked"] = page.evaluate("window.__optionsAsked")
        seen["seeds"] = page.input_value("#cmp-seeds")
        seen["errors"] = errors
    finally:
        context.close()
        sm.save_settings(before)


def group_steps(browser, root, seen):
    """In the browser (1.5.0): a type's own settings in its block, the tips, the drop zone, and CFG in steps in the result."""
    with sm.changing_settings() as kept_before:           # 1.8.0: the page's fields as the drops before this left them
        kept_before.pop("compare_page", None)
    context = browser.new_context(viewport={"width": 1920, "height": 1080}, color_scheme="dark")
    context.add_init_script("window.hacked = window.hacked || 0")
    page, gen, errors = context.new_page(), context.new_page(), []
    page.on("pageerror", lambda e: errors.append(str(e)))
    gen.on("pageerror", lambda e: errors.append(str(e)))
    shot = lambda name, full=True: page.screenshot(path=os.path.join(SHOTS, name), full_page=full) if SHOTS else None
    gen.goto(root + "/generate")
    gen.wait_for_function("document.getElementById('steps').value === '21'")
    page.goto(root + "/compare")
    page.wait_for_function("boxes.groups && boxes.groups.Anima && pageSet")
    page.bring_to_front()
    BOX = "t => ['sampler', 'scheduler', 'steps', 'cfg', 'clip_skip'].map(k => boxes.groups[t].sets[k].value)"
    box = lambda t: page.evaluate(BOX, t)
    says = lambda t: page.evaluate("t => boxes.groups[t].source.textContent", t)
    ticked = lambda t: page.evaluate("t => ['own', 'turbo', 'size'].map(k => { const b = boxes.groups[t][k]; return b.closest('label').style.display === 'none' ? null : b.checked; })", t)
    change = lambda t, k, v: page.evaluate("([t, k, v]) => { const e = boxes.groups[t].sets[k]; e.value = v; e.dispatchEvent(new Event(e.tagName === 'SELECT' ? 'change' : 'input')); }", [t, k, v])
    press = lambda t, text: page.evaluate("([t, x]) => [...boxes.groups[t].box.querySelectorAll('button')].find(b => b.textContent === x).click()", [t, text])
    tick = lambda *names: [page.evaluate("n => [...document.querySelectorAll('#cmp-list input[data-kind]')].find(i => i.value === n).click()", n) for n in names]
    planned = lambda: page.wait_for_function("!!plan", timeout=9000)

    def step(name, fn):
        try:
            seen[name] = fn()
        except Exception as err:
            seen[name] = "stopped: " + str(err).split("\n")[0]

    step("prefill", lambda: {t: [box(t), says(t), ticked(t)] for t in ("Anima", "Illustrious", "Unknown")})
    tick(ANIMA[0], ANIMA[1], "anima-turbo.safetensors", ILL)
    page.evaluate("['Anima', 'Illustrious'].forEach(t => { boxes.groups[t].box.open = true; })")
    planned()
    page.wait_for_function("!!state")
    page.evaluate("byId('setup').open = true")
    step("tips", lambda: page.evaluate("[...document.querySelectorAll('.hint.tip')].map(x => x.id)"))
    shot("setup_tips_dark.png")
    page.emulate_media(color_scheme="light")
    page.wait_for_timeout(200)
    shot("setup_tips_light.png")
    page.emulate_media(color_scheme="dark")
    # what is shown is what goes along with Start
    step("same", lambda: page.evaluate("() => { const b = setupBody(); return Object.keys(b.groups).every(t => Object.entries(b.groups[t].settings).every(([k, v]) => boxes.groups[t].sets[k].value === v)); }"))
    # edited boxes stay, the others follow
    change("Unknown", "steps", "13")
    change("Illustrious", "cfg", "6.5")
    gen.fill("#steps", "19")
    gen.select_option("#sampler", "euler")
    gen.dispatch_event("#steps", "change")
    page.wait_for_timeout(300)
    step("not followed", lambda: [box("Unknown"), page.evaluate("[pageSet.steps, pageSet.sampler]")])
    page.click("#take-gen")
    page.wait_for_function("String(pageSet.steps) === '19' && pageSet.sampler === 'euler'")
    step("follow", lambda: [box("Unknown"), box("Illustrious"), box("Anima"), says("Unknown")])
    page.evaluate(DROP, ["mine.png", "image/png", base64.b64encode(drop_png).decode(), "#drop-zone"])
    page.wait_for_function("!!picture")
    planned()
    step("dropped", lambda: [box("Unknown"), box("Illustrious"), box("Anima"), page.inner_text("#drop-box"), page.inner_text("#give-image")])
    shot("setup_dropped.png")
    page.click("#give-image")
    planned()
    step("given", lambda: [box("Unknown"), box("Illustrious"), box("Anima"), ticked("Anima"), says("Anima"), page.evaluate("Object.values(boxes.lines).map(l => l.textContent).filter(x => x)")])
    page.click("#take-gen")
    page.wait_for_function("!picture")
    step("still given", lambda: box("Anima"))
    [press(t, "Back to the starting values") for t in ("Anima", "Illustrious", "Unknown")]
    step("back", lambda: [box("Anima"), box("Illustrious"), box("Unknown"), ticked("Anima"), page.evaluate("boxes.groups.Anima.undo.style.display")])
    # the negative prompt switched off for one type
    page.evaluate("boxes.groups.Illustrious.neg.click()")
    page.evaluate("byId('preview').open = true")
    page.wait_for_function("plan && !plan.problem")
    change("Anima", "cfg", "1")
    page.wait_for_function("plan && !plan.problem && boxes.groups.Anima.negCfg.textContent")
    NEGS = "() => [boxes.groups.Illustrious.box.textContent, boxes.groups.Illustrious.sum.textContent, boxes.lines['illustrious.safetensors'].textContent, byId('preview-text').textContent, byId('cmp-notes').textContent, boxes.groups.Anima.negCfg.textContent, boxes.groups.Anima.neg.checked, setupBody().groups.Illustrious.send_negative]"
    step("negative off", lambda: page.evaluate(NEGS))
    shot("negative_off.png")
    page.evaluate("byId('preview').open = false")
    page.click("#give-all")
    page.wait_for_function("boxes.groups.Illustrious.neg.checked", timeout=3000)
    step("negative given", lambda: page.evaluate("boxes.groups.Illustrious.neg.checked"))
    page.evaluate("boxes.groups.Illustrious.neg.click()")
    step("negative undo shown", lambda: page.evaluate("boxes.groups.Illustrious.undo.style.display"))
    [press(t, "Back to the starting values") for t in ("Anima", "Illustrious", "Unknown")]
    step("negative back", lambda: page.evaluate("[boxes.groups.Illustrious.neg.checked, boxes.groups.Illustrious.undo.style.display]"))
    # Save for this type, and Generate hears it; Forget there comes back here
    change("Illustrious", "steps", "27")
    press("Illustrious", "Save for this type")
    page.wait_for_function("boxes.groups.Illustrious.said.textContent.startsWith('Saved')")
    step("saved", lambda: [box("Illustrious"), says("Illustrious"), page.evaluate("boxes.groups.Illustrious.said.textContent"), sm.checkpoint_presets()["types"]["Illustrious"]["values"],
                           (gen.wait_for_function("opts.checkpoint_presets.types.Illustrious"), True)[-1]])
    gen.evaluate("n => { document.getElementById('model').value = n; cpForget('type'); }", ILL)
    page.wait_for_function("boxes.groups.Illustrious.source.textContent.includes('starting settings')")
    step("forgotten", lambda: box("Illustrious"))
    # one-time tips, and a browser that refuses to remember them
    page.click("#types-tip .gotit")
    step("tip read", lambda: [page.evaluate("[...document.querySelectorAll('.hint.tip')].map(x => x.id)"), page.is_visible("#types-tip")])
    page.reload()
    page.wait_for_function("boxes.groups && boxes.groups.Anima && pageSet")
    step("tip kept", lambda: page.evaluate("[...document.querySelectorAll('.hint.tip')].map(x => x.id)"))
    page.wait_for_function("!!state")
    page.evaluate("byId('setup').open = true")
    page.evaluate("Object.defineProperty(window, 'localStorage', { get() { throw new Error('refused'); } })")
    page.click("#drop-zone .gotit")
    step("tip refused", lambda: page.evaluate("document.querySelectorAll('.hint.tip').length"))
    # a file over the page lights the drop zone
    OVER = """() => { const dt = new DataTransfer(); dt.items.add(new File(['x'], 'x.png', { type: 'image/png' })); document.querySelector('h1').dispatchEvent(new DragEvent('dragover', { dataTransfer: dt, bubbles: true, cancelable: true }));
      return [document.body.className.includes('dragging'), getComputedStyle(byId('drop-zone')).borderTopStyle]; }"""
    step("lit", lambda: [page.evaluate(OVER), (page.wait_for_timeout(900), page.evaluate("document.body.className.includes('dragging')"))[-1]])
    # CFG in steps with unequal numbers, blind
    tick(ANIMA[1], ANIMA[2], ILL)
    page.select_option("#cmp-seeds", "1")
    page.evaluate("pageSet.loras = [{ name: 'detail.safetensors', weight: 1 }]; drawLoras(); fieldChanged()")
    page.evaluate("['Anima', 'Illustrious'].forEach(t => { boxes.groups[t].box.open = true; })")
    page.evaluate("boxes.groups.Anima.cfgOn.click()")
    planned()
    step("steps ticked", lambda: page.evaluate("[boxes.groups.Anima.cfgSaid.textContent, boxes.groups.Anima.sets.cfg.disabled, byId('cmp-estimate').textContent, byId('cmp-warnings').textContent]"))
    page.evaluate("boxes.groups.Anima.cfgOn.click()")
    steps_on(page, "Anima", 3.1, 4.3, 0.6)
    steps_on(page, "Illustrious", 6.2, 7.2, 1)
    page.wait_for_function("plan && plan.total === 8")
    shot("setup_cfg_steps.png")
    sm._gen["results"].clear()
    page.click("#cmp-go")
    page.wait_for_function("document.querySelectorAll('#grid .wait').length === 9")
    deliver()
    page.wait_for_function("document.querySelectorAll('#grid img').length === 8", timeout=9000)
    page.wait_for_timeout(300)
    PARTS_OF = "['#grid-card', '#tally', '#steps', '#progress', '#key', '#mode', '#ticker', '#reveal'].map(x => document.querySelector(x).outerHTML).join('') + (document.querySelector('.lightbox') || { outerHTML: '' }).outerHTML"
    page.evaluate("() => { window.drawn = []; const f = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (t, ...r) { window.drawn.push(String(t)); return f.call(this, t, ...r); }; }")

    def sheet_words(name):
        page.evaluate("window.drawn.length = 0")
        with page.expect_download() as dl:
            page.click("#save")
        if SHOTS:
            dl.value.save_as(os.path.join(SHOTS, name))
        else:
            dl.value.path()
        return page.evaluate("window.drawn.join(' | ')")

    page.evaluate("window.scrollTo(0, 0)")
    shot("blind_steps.png")
    page.click("#grid .full >> nth=0")
    page.wait_for_timeout(300)
    step("blind", lambda: page.evaluate(PARTS_OF))
    page.keyboard.press("Escape")
    step("blind sheet", lambda: sheet_words("sheet_blind_steps.png"))
    step("empty", lambda: page.eval_on_selector_all("#grid .wait.none", "e => e.map(x => x.textContent)"))
    step("rows", lambda: page.eval_on_selector_all("#grid td.seed", "e => e.map(x => x.innerText.replace(/\\n/g, ' '))"))
    rows = [x["key"] for x in sm._compare["rows"]]
    sm.ui_gen_compare_pick({"row": rows[0], "letter": "A"})
    sm.ui_gen_compare_pick({"row": rows[1], "letter": "A"})
    anima = next(l for l, n in sm._compare["names"].items() if n == ANIMA[1])
    sm.ui_gen_compare_pick({"row": rows[2], "letter": anima})
    page.wait_for_function("!byId('reveal').disabled", timeout=6000)
    page.once("dialog", lambda d: d.accept())
    page.click("#reveal")
    page.wait_for_selector("#grid .cfgval")
    step("shown", lambda: page.eval_on_selector_all("#grid .cfgval", "e => e.map(x => x.textContent)"))
    page.evaluate("window.scrollTo(0, 0)")
    shot("revealed_steps.png")
    page.emulate_media(color_scheme="light")
    page.wait_for_timeout(200)
    shot("revealed_steps_light.png")
    page.click("#grid img >> nth=0")
    page.wait_for_timeout(300)
    step("full caption", lambda: page.inner_text(".lightbox .cap"))
    shot("fullsize_steps_light.png", False)
    page.keyboard.press("Escape")
    step("shown sheet", lambda: sheet_words("sheet_shown_steps.png"))
    # a row that only one checkpoint reaches does not hold up the names
    run(checkpoints=[ANIMA[1], ILL], groups=typed(type_box(cfg=three)))
    sm._gen["results"].clear()
    deliver()
    page.reload()
    page.wait_for_function("document.querySelectorAll('#grid img').length === 4", timeout=9000)
    step("one row", lambda: page.inner_text("#reveal"))
    page.click("#grid img >> nth=0")
    step("one row picked", lambda: (page.wait_for_function("!byId('reveal').disabled", timeout=6000), page.inner_text("#tally"))[-1])
    seen["errors"] = errors + ([] if not page.evaluate("window.hacked") else ["hacked"])
    context.close()


if sync_playwright and script:
    run(checkpoints=[])
    sm._gen["results"].clear()
    sent.clear()
    evil = "<img src=x onerror=window.hacked=1>.safetensors"
    ALL.append(evil)
    sm.set_settings(generate=dict(O, positive="remembered prompt"))
    kept_settings = json.dumps(sm.load_settings(), sort_keys=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), sm.UiHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root, browser, out = "http://127.0.0.1:%d" % server.server_port, None, io.StringIO()
    with sync_playwright() as pw, contextlib.redirect_stdout(out):
        try:
            browser = pw.chromium.launch()
        except Exception as err:
            why = str(err).split("\n")[0]
        if browser:
            context = browser.new_context(viewport={"width": 1920, "height": 1080})
            page, errors, urls = context.new_page(), [], []
            context.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
            page.on("pageerror", lambda e: errors.append(str(e)))
            context.on("request", lambda r: urls.append(r.url))
            page.goto(root + "/compare")
            page.wait_for_selector(".grp")
            alone = page.input_value("#positive")
            gen = context.new_page()
            gen.goto(root + "/generate")
            gen.wait_for_function("document.getElementById('steps').value === '21'")
            gen.fill("#positive", "typed in Generate, not saved")
            gen.dispatch_event("#positive", "change")
            page.wait_for_timeout(400)
            unasked = page.input_value("#positive")            # 1.8.0: nothing comes over by itself any more, the button copies it
            page.click("#take-gen")
            page.wait_for_function("document.getElementById('positive').value === 'typed in Generate, not saved'")
            page.bring_to_front()
            page.check("#cmp-all")
            page.select_option("#cmp-seeds", "1")
            page.wait_for_function("plan && !plan.problem && plan.total === 17")
            heads = page.eval_on_selector_all(".grp > summary", "els => els.map(e => e.innerText.trim())")
            opened = page.eval_on_selector_all(".grp", "els => els.map(e => [e.querySelector('b').textContent, e.open])")
            for box in page.query_selector_all(".grp"):
                box.evaluate("b => { b.open = true; }")
            for name in ("Anima", "Illustrious", "Flux.1 D", "Unknown"):
                steps_on(page, name, 3, 6, 1)
            page.wait_for_function("plan && plan.total === 68")
            page.click("#cmp-go")
            asked = page.inner_text("#confirm")
            none_yet = len(sent)
            page.click("#confirm >> text=Not now")
            page.evaluate("Object.values(boxes.groups).forEach(b => { if (b.cfgOn.checked) b.cfgOn.click(); })")
            page.wait_for_function("plan && plan.total === 17")
            page.click("#cmp-go")
            page.wait_for_function("document.querySelectorAll('#grid .wait').length === 17")
            deliver()
            page.wait_for_function("document.querySelectorAll('#grid img').length === 17", timeout=9000)
            blind = page.evaluate("document.getElementById('grid').outerHTML + document.getElementById('mode').textContent + document.getElementById('key').textContent")
            page.click("#grid img >> nth=3")
            page.wait_for_function("document.querySelector('#grid .picked')")
            page.once("dialog", lambda d: d.accept())
            page.click("#reveal")
            page.wait_for_selector("text=What was sent")
            page.click("#grid button >> nth=0")
            page.wait_for_selector("#sent pre")
            shown = page.inner_text("#sent")
            page.evaluate("clearTimeout(pollTimer)")
            page.set_viewport_size({"width": 1900, "height": 1000})
            page.wait_for_timeout(400)
            resized = page.is_visible("#sent pre") and ILL in page.inner_text("#grid")
            page.set_viewport_size({"width": 1920, "height": 1080})
            with page.expect_download() as dl:
                page.click("#save")
            sheet = dl.value.path()
            head = open(sheet, "rb").read(24)
            page.click("#hide")
            page.wait_for_function("document.getElementById('sent').style.display === 'none'")
            left = page.inner_text("#sent") + page.inner_text("#grid")
            hacked = page.evaluate("window.hacked")
            wide = page.evaluate("document.querySelector('main').getBoundingClientRect().width")
            over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            seen = {}
            try:
                drop_steps(page, gen, seen, root)
            except Exception as err:
                seen["stopped"] = str(err).split("\n")[0]
            view = {}
            try:
                view_steps(context, root, view)
            except Exception as err:
                view["stopped early"] = str(err).split("\n")[0]
            anyway = {}
            try:
                anyway_steps(context, root, anyway)
            except Exception as err:
                anyway["stopped early"] = str(err).split("\n")[0]
            zooms = {}
            for size in ((1920, 1080), (1100, 800)):
                zooms[size[0]] = {}
                try:
                    zoom_steps(context, root, zooms[size[0]], *size)
                except Exception as err:
                    zooms[size[0]]["stopped early"] = str(err).split("\n")[0]
            seedy = {}
            try:
                seed_steps(browser, root, seedy)
            except Exception as err:
                seedy["stopped early"] = str(err).split("\n")[0]
            group = {}
            try:
                group_steps(browser, root, group)
            except Exception as err:
                group["stopped early"] = str(err).split("\n")[0]
            mine = {}
            try:
                own_steps(browser, root, mine)
            except Exception as err:
                mine["stopped early"] = str(err).split("\n")[0]
            once = {}
            try:
                once_steps(browser, root, once)
            except Exception as err:
                once["stopped early"] = str(err).split("\n")[0]
            browser.close()
    server.shutdown()
    if browser is None:
        browser_skipped("no browser could be started here: %s" % why)
    else:
        check(alone == unasked == "remembered prompt" and "typed in Generate, not saved" not in kept_settings
              and "typed in Generate" not in json.dumps(sm.load_settings()), "browser: the prompt is what is remembered, and the button copies it from the open Generate tab, nothing before that; nothing is stored for it")
        check(heads and heads[0].startswith("Anima") and "14 of 14 ticked" in heads[0] and any("Flux" in h and "not made" in h for h in heads)
              and dict(opened)["Flux.1 D"] is True and dict(opened)["Anima"] is False,
              "browser: a group per type; its closed header says how many are ticked; the one with a problem is open: %r" % heads)
        check("68 images" in asked and none_yet == 0, "browser: above 64 images it asks once more, with the number, and sends nothing before that")
        leaks = [x for x in ANIMA + [ILL, "er_sde", "1264", "saved"] if x in blind]
        check(not leaks and FLUX in blind and "N/A" in blind, "browser: the blind grid gives nothing away, and the N/A column says why: %r" % leaks)
        check("Sampler and scheduler" in shown and "typed in Generate, not saved" in shown and not any(x in left for x in ("Sampler", ILL)),
              "browser: what was sent is there after Show which is which, and gone when the names are hidden again")
        check(resized, "browser: another window size does not hide the names again")
        check(head[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", head[16:24])[0] > 2000, "browser: the sheet is a real picture: %r" % (struct.unpack(">II", head[16:24]),))
        check(hacked is None and not errors and wide == 1920 and over <= 0, "browser: a hostile file name stays text, no script errors, the full width without a sideways scroll bar: %r" % errors)
        got, want = seen.get, [DROPPED, DROPPED_NEG, "er_sde", "33", "4.5", "1024", "1536", "4242", "detail.safetensors"]
        check("stopped" not in seen, "browser: the drops ran to their end: %s" % got("stopped"))
        check(got("not a png") == [True, True] and got("file") == [True, True] and got("still here") is True and got("link") == [True, True],
              "browser: a dropped file or link never opens in place of the page, also not on a text box")
        check(got("unchanged") is True, "browser: no PNG, a PNG without settings and a link from elsewhere change nothing")
        check(got("values") == want, "browser: a dropped picture fills the prompts and the settings, with its own LoRA and not Generate's: %r" % (got("values"),))
        check("Filled in from <img src=x onerror=window.hacked=1>.png." in got("text", "") and "1024 \u00d7 1536" in got("text", "") and "er_sde, simple \u00b7 33 steps \u00b7 CFG 4.5" in got("text", "") and "Generate" not in got("text", ""),
              "browser: the page says that the prompt is the image's, with its file name as text, and shows its settings: %r" % got("text"))
        check("gone.safetensors" in got("box", "") and "not-here" not in got("box", "") + got("text", "") and "settings of this page" in got("odd", ""),
              "browser: what could not be taken over is said; nothing about its checkpoint")
        check(got("after") == want and got("after text") == got("text") and got("sent") == [False, DROPPED, 33, 1],
              "browser: a change in Generate, its broadcast, the focus and the lists loaded again change nothing: %r" % (got("after"),))
        check(got("encoders") == [ANIMA[1], "cosmos", "qwen_vae.safetensors", 33], "browser: for text encoders the picture's settings with the page's own checkpoint, encoder type and VAE: %r" % (got("encoders"),))
        check((got("back") or [""])[0] == "typed later in Generate" and got("back", ["", "", "", ""])[3] == "17" and got("back", [""])[-1] == "generate-only.safetensors"
              and "Filled in from your open SMACLE Generate tab." in got("back text", ""),
              "browser: the button copies Generate's prompts and settings, and its LoRA")
        check("still blind" in got("blind", "") and "a picture from this comparison." in got("blind", "") and not any(x in got("blind", "") for x in ANIMA + ["44", "Filled in:", "beta57", "euler,"]),
              "browser: a picture of a blind comparison, dragged from the grid, does not say who made it: %r" % got("blind", "")[:200])
        check((got("blind values") or [""])[0] == "typed in Generate, not saved" and got("blind values")[3] == "21", "browser: it gives the prompt and settings of the comparison: %r" % (got("blind values"),))
        check(got("slip") is True, "browser: a click on a picture with a small move of the mouse is not a drop")
        check((got("open") or [""] * 4)[2:4] == ["euler", "44"] and "euler, " in got("open text", ""), "browser: with the names shown, the picture's own settings")
        check("attention:" in got("idle", "") and "step" not in got("idle", "x step"), "browser: the ticker shows its idle line: %r" % got("idle"))
        check(all(x in got("busy", "") for x in ("RTX <b>", "VRAM 12.0/24 GB", "3.00 it/s", "step 11/44", "ETA 11s", "elapsed", "sage")) and got("below") is True,
              "browser: and under the comparison the running image's numbers: %r" % got("busy"))
        check("25%" in got("busy blind", "") and "44" not in got("busy blind", "44"), "browser: blind, the number of steps is left out: it could give a column away")
        check(2 <= got("polls", 0) <= 5, "browser: one loop, also after changes of the window's size: %r polls in 3 s" % got("polls"))
        check(urls and all(u.startswith((root, "blob:")) and "typed" not in u and "remembered" not in u for u in urls), "browser: nothing goes elsewhere, no prompt in an address")
        got = view.get
        flat = lambda key: got(key) if isinstance(got(key), list) else []
        same = lambda key: len({w for _x, _y, w, _h in flat(key)}) == 1
        check("stopped early" not in view, "browser, the result's view: it ran to its end: %s" % got("stopped early"))
        check(same("side") and same("below") and same("small widths"), "browser: every image of a crossed comparison is as wide as the others, also the first of a block: %r"
              % (sorted({w for _x, _y, w, _h in flat("side")}),))
        check(all(got(k) is True for k in ("fits side", "fits below", "fits names", "cfg fits")), "browser: a whole row with its letters fits in the window: %r"
              % ([got(k) for k in ("fits side", "fits below", "fits names", "cfg fits")],))
        check(isinstance(got("three"), int) and 700 < got("three") <= 0.78 * 1200, "browser: with three columns an image takes at most about three quarters of the window's height: %r of 1200" % got("three"))
        frames = got("frames") if isinstance(got("frames"), tuple) else (False, [])
        check(frames[0] is True and any(w > h for _x, _y, w, h in frames[1]) and any(h > w for _x, _y, w, h in frames[1]), "browser: also with standing and lying rows together, each in its own shape: %r" % (frames,))
        tops = sorted({y for _x, y, _w, _h in flat("below")})
        check(len({y for _x, y, _w, _h in flat("side")}) == 2 and len(tops) == 4 and max([w for _x, _y, w, _h in flat("below")] or [0]) > max([w for _x, _y, w, _h in flat("side")] or [0]) and got("kept") == "true",
              "browser: the blocks below each other make the images larger, and the choice is kept")
        side, below = got("sheet side"), got("sheet below")
        check(isinstance(side, list) and len(side[0]) == 5 and side[0][2] > 2.5 * max(side[0][:2] + side[0][3:]), "browser: a gap between the blocks in the saved sheet: %r" % (side,))
        check(isinstance(below, list) and len(below[0]) == 2 and len(below[1]) == 3 and below[1][1] > 1.5 * max(below[1][0], below[1][2]) and below[3] > side[3], "browser: and as they are on the screen, below each other: %r" % (below,))
        near, corner = got("beside"), [str(got(k)) for k in ("cap", "left", "block", "up", "map click")]
        check(isinstance(near, list) and near[0] >= 0 and min(near[1:]) >= 0, "browser: on a wide window the full-size view stands beside the grid, inside the window: %r" % (near,))
        check("column 2 of 3, row 2 of 2, block 2 of 2" in corner[0] and "checkpoint B with text encoder 2" in corner[0] and "column 1 of 3, row 2 of 2, block 2 of 2" in corner[1]
              and "column 1 of 3, row 2 of 2, block 1 of 2" in corner[2] and "column 1 of 3, row 1 of 2, block 1 of 2" in corner[3] and got("map") == [12, 10] and str(got("here")).endswith("|B2']"),
              "browser: it says where the image is, on the map too, and the keys go on: %r" % (corner,))
        check("column 3 of 3, row 2 of 2, block 2 of 2" in corner[4], "browser: a click on the map goes there")
        check(got("blind") and not any(x in got("blind") for x in [n[:-12] for n in ANIMA[:3]] + ["qwen"]), "browser: while blind, the grid, the view and the map hold no name")
        check(got("typed") == ["fx", {}], "browser: typing on the page beside the view picks nothing: %r" % (got("typed"),))
        check("2 rows still to pick" in str(got("button")) and "not one per block" in str(got("button")) and "best of all its 6 images" in str(got("button")) and "You judge on: looks <b>best</b>." in str(got("button")),
              "browser: a pick is per row, in plain words, with what you judge on: %r" % got("button"))
        check("1 row still to pick" in str(got("one pick")) and "Your picks so far: 1 of 2 rows, judged on: looks <b>best</b> \u00b7 A1 1" in str(got("one pick")) and "Per " not in str(got("one pick")) and got("mark") == 1, "browser: and it counts along: %r" % got("one pick"))
        over = got("over")
        check(isinstance(over, list) and over[:2] == [900, 900] and over[2] >= 0 and over[3] <= 900 and got("small") == [0, True, True], "browser: on a small window it stands over the page, whole: %r, %r" % (over, got("small")))
        tally, axes, letter, marked = str(got("tally")), got("names", {}), got("picked", "  "), got("marked", "  ")
        check(axes and all(tally.count(name) == (1 if key in letter + marked else 0) for key, name in axes.items() if "qwen" not in name) and tally.count("Per checkpoint") == 1
              and tally.index("Per checkpoint") < tally.index("Per text encoder") < tally.index("Per pair") and len(tally) < 420 and "judged on" in tally,
              "browser: the tally is short: only what got picks or marks, each name once: %r" % tally)
        plain, judged = got("sheet side"), got("judged sheet")
        check(isinstance(judged, list) and judged[0] == plain[2] and judged[1] > plain[3], "browser: the sheet with picks and marks has room for the reasons, and the same gap: %r" % (judged,))
        check(got("stopped") == ["not made"], "browser: after Stop a place without an image says \"not made\": %r" % (got("stopped"),))
        check(got("stopped reveal") is True and got("little left") == "Show which is which (1 row still to pick)", "browser: a row that Stop left without a choice needs no pick: %r, %r" % (got("stopped reveal"), got("little left")))
        beside = flat("cfg side")
        check(isinstance(got("cfg below"), list) and got("cfg below")[0] == 1 and "The seeds:" in got("cfg below")[1] and len(beside) == 2 and beside[0][1] == beside[1][1] and beside[0][0] < beside[1][0]
              and got("cfg one") is False, "browser: with CFG in steps the seeds can stand side by side; with one group there is nothing to choose: %r" % (got("cfg below"),))
        check(isinstance(got("columns"), int) and got("columns") >= 2 and got("columns small") == 0, "browser: a type's list uses more columns when there is room: %r" % got("columns"))
        check(not errors, "browser: no script errors in any of it: %r" % errors)
        got = anyway.get
        check([got(k) for k in ("busy", "done", "not blind", "stopped", "hidden", "all picked")] == [[False, True], [False, True], [False, False], [True, True], [True, True], [False, False]],
              "browser: \"Show the names anyway\" is only there after a stop, blind, with rows still to pick; the other button stays locked as it was: %s %r"
              % (got("stopped early"), [got(k) for k in ("busy", "done", "not blind", "stopped", "hidden", "all picked")]))
        check(got("refused") == [True, True, False] and got("shown") == [False, False, True, True, True] and "without a pick in every row" in str(got("asked")) and "picks and marks stay as they are" in str(got("asked"))
              and "hide the names again" in str(got("asked")), "browser: it asks first; No changes nothing, Yes shows the names: %r %r %r" % (got("refused"), got("shown"), got("asked")))
        check("Your blind picks: 1 of 3 rows" in str(got("tally")) and got("tally right") == [True, True, False] and "No picks or marks: C." in str(got("tally")) and got("sheet", [0])[0] is True
              and got("nothing") == ["No picks were made before the names were shown.", False], "browser: the tally says how many rows have a pick, the judged sheet is made: %r %r %r" % (got("tally"), got("sheet"), got("nothing")))
        for size, view in zooms.items():
            got, where = view.get, "browser, zoom, %s the grid: " % ("beside" if size >= 1400 else "over")
            check("stopped early" not in view and not [v for v in view.values() if str(v).startswith("stopped:")], where + "it ran to its end: %s %r"
                  % (got("stopped early"), [(k, v) for k, v in view.items() if str(v).startswith("stopped:")]))
            check(got("fit") == [1, "crosshair", "100%", "100"] and got("whole") is True and got("mark at fit") is True, where + "it opens with the whole image, and the panel fits: %r" % (got("fit"),))
            check(got("wheel") == [2, "200%", "200", "grab", True, True, True, True, True], where + "the wheel zooms towards the pointer; the box stays, the page does not scroll, the mark stays on its spot at its own size: %r" % (got("wheel"),))
            check(got("pan") == ["grabbing", "grab", 60, 40, True, 0] and got("drag at fit") == [0, True, True], where + "a drag moves the picture and its mark along, and sets none; at the whole image it does nothing: %r %r" % (got("pan"), got("drag at fit")))
            check(got("mark zoomed") == [True, True, True, "0", 3], where + "a click zoomed in and moved marks the right spot, also with an unsteady hand; a click on a mark selects it: %r" % (got("mark zoomed"),))
            check(got("edges") == [True, True, True, 0, True] and got("let go outside") == [True, 0], where + "the picture cannot leave its box, marks out of sight are hidden, letting go outside sets no mark and closes nothing: %r %r"
                  % (got("edges"), got("let go outside")))
            check(got("keys") == [1, 1.1, 1.2, 1.1, 1.2, 1.3, 1.2, [False, True, True], 1.3, 4], where + "[ and ], also with Ctrl or AltGr, and 0; Cmd+[ and Ctrl+0 stay the browser's: %r" % (got("keys"),))
            check(got("slider") == [[2.5, "250%", True, True], [1, "100%", True, True], [4, "400%", True, True], [1, ""], [True, ""], 1],
                  where + "the slider, a double click on it, and the keys go to the images again after the mouse: %r" % (got("slider"),))
            others = got("others") if isinstance(got("others"), list) else [0] * 4
            check([o and o[:3] for o in others[1:]] == [["B", 3, True]] * 3 and others[1][3] == others[0] == others[3][3] and max(abs(p - q) for p, q in zip(others[2][3], others[0])) < 0.05,
                  where + "another image shows the same spot at the same zoom, also in another shape: %r" % (others,))
            check(got("wheel elsewhere") == [True, True], where + "the wheel elsewhere scrolls the page: %r" % (got("wheel elsewhere"),))
            check(got("typing") == ["[0]", "lbword", 0.1], where + "in the word field [ and 0 are typed, Ctrl+[ zooms, and moving the picture keeps the word: %r" % (got("typing"),))
            check(got("names shown") == [0.2, -40, -30, 0], where + "with the names shown it still zooms and moves, and nothing is marked: %r" % (got("names shown"),))
            check(got("opened again") == [1, 0], where + "opened again it starts with the whole image; nothing is stored: %r" % (got("opened again"),))
        got, where = seedy.get, "browser, seeds as blocks: "
        text = lambda key: str(got(key))
        listed = lambda key, n: got(key) if isinstance(got(key), (list, tuple)) and len(got(key)) >= n else [None] * n
        check("stopped early" not in seedy and got("errors") == [] and not [k for k, v in seedy.items() if str(v).startswith("stopped:")],
              where + "it ran to its end: %s %r %r" % (got("stopped early"), got("errors"), [(k, v) for k, v in seedy.items() if str(v).startswith("stopped:")]))
        check(got("below") == [True, "The seeds:", "true", 1, True, True], where + "one prompt with several seeds has the choice, below each other at first, without lines between the seeds: %r" % (got("below"),))
        tops = sorted({y for _x, y, _w, _h in got("below widths") or []})
        high = (got("below widths") or [[0] * 4])[0][3]
        check(len(tops) == 3 and all(abs(b - a - high - 8) <= 1 for a, b in zip(tops, tops[1:])) and "3 rows still to pick" in text("below texts") and "block" not in text("below texts"),
              where + "below each other it is as it was: %r %r" % (tops, text("below texts")))
        side = got("side") if isinstance(got("side"), list) else []
        small, large = ([w for _x, _y, w, _h in got(k)] if isinstance(got(k), list) else [0] for k in ("side widths", "below widths"))
        check(len(side) == 3 and len({t for _l, t in side}) == 1 and sorted(l for l, _t in side) == [l for l, _t in side] and got("titles") == got("seeds") and 100 < min(small) == max(small) < min(large),
              where + "side by side every seed is a block with its number, the images smaller: %r %r %r" % (side, got("titles"), small[:1]))
        check("(3 blocks still to pick)" in text("side texts") and "best image of each block" in text("side texts") and "A block is one prompt with one seed: pick the best of all its 2 images." in text("side texts")
              and "best of its block" in text("side texts") and "row" not in text("side texts").replace("arrow", ""), where + "then a pick is per block, and the texts say so: %r" % text("side texts"))
        check("1 block still to pick" in text("one left") and "Your picks so far: 2 of 3 blocks" in text("one left") and "Your blind picks: 3 of 3 blocks" in text("tally"), where + "the tally too: %r %r" % (text("one left"), text("tally")))
        a, b, j = listed("sheet side", 4), listed("sheet below", 4), listed("sheet judged", 4)
        check(a[0] is not None and len(a[0]) == 5 and min(a[0][1], a[0][3]) > 10 * max(a[0][0], a[0][2], a[0][4]) and a[1] == [] and len(b[0]) == 1 and len(b[1]) == 2 and abs(b[1][0] - b[1][1]) <= 1 and b[1][0] < 30
              and a[2] > 2 * b[2] and j[2] == a[2] and j[3] > a[3], where + "the saved sheets are as the screen, the one below without wider gaps: %r %r %r" % (a, b, j))
        check("column 2 of 2, block 1 of 3" in text("open") and got("map") == ["map", 3, 1], where + "the view says which block, the map has the blocks: %r %r" % (got("open"), got("map")))
        check([x[0] + x[x.find("column"):] for x in listed("keys", 5) if x] == [l + "column %d of 2, block %d of 3" % (c, n) for l, c, n in (("B", 2, 2), ("A", 1, 3), ("A", 1, 2), ("A", 1, 1), ("A", 1, 2))],
              where + "Shift and an arrow key jump to the same place in the next block: %r" % (got("keys"),))
        whole = [False, [1, 0.5, 0.5], "100%", ""]
        check(got("zoom map") == whole and got("zoom cell") == whole and got("open named") == whole, "browser, zoom: another image clicked in the map or the grid starts whole: %r %r %r" % (got("zoom map"), got("zoom cell"), got("open named")))
        check(got("zoom arrow") == [True, True] and got("zoom same") == [True, True], "browser, zoom: the arrow keys keep zoom and spot, and so does a click on the image already shown: %r %r" % (got("zoom arrow"), got("zoom same")))
        crossed = listed("crossed", 2)
        check(crossed[0] == 2 and "1 row still to pick" in str(crossed[1]) and "from all blocks together" in str(crossed[1]), where + "a crossed comparison with one seed keeps its row over all blocks: %r" % (crossed,))
        many = listed("many side", 5)
        check(many[:3] == [0, True, True] and (many[3] or 0) >= 90 and many[4] == 1, where + "14 checkpoints and 4 seeds: the grid scrolls sideways from its first image, the page does not: %r" % (many,))
        many = listed("many beside", 3)
        check(many[0] == [0, True] and "column 14 of 14, block 4 of 4" in str(many[1]) and many[2] == [True, True, True] and listed("many sheet", 2)[0] is not None, where + "beside the view too, scrolled to the image shown, and it can be saved: %r %r" % (many, got("many sheet")))
        got = group.get
        check("stopped early" not in group and not got("errors") and not [k for k, v in group.items() if str(v).startswith("stopped:")],
              "browser, settings per type: it ran to its end: %s %r %r" % (got("stopped early"), got("errors"), [(k, v) for k, v in group.items() if str(v).startswith("stopped:")]))
        ANI, ILLU = ["er_sde", "simple", "30", "4", "1"], ["euler_ancestral", "normal", "25", "5.5", "2"]
        first = got("prefill") if isinstance(got("prefill"), dict) else {"Anima": [0, "", 0], "Illustrious": [0, "", 0], "Unknown": [0, "", 0]}
        check(first["Anima"] == [ANI, "From what you saved for Anima.", [True, False, True]] and first["Illustrious"][0] == ILLU and "starting settings for Illustrious" in first["Illustrious"][1]
              and first["Unknown"][0] == ["dpmpp_2m", "karras", "21", "6", "2"] and "From this page's shared sampler settings" in first["Unknown"][1],
              "browser: the boxes start with what is saved, else SMACLE's starting settings, else the page's shared ones: %r" % (first,))
        check(got("same") is True, "browser: what stands in the boxes is what goes along")
        follow, dropped_now, given = (got(k) if isinstance(got(k), list) else [[]] * 6 for k in ("follow", "dropped", "given"))
        check(follow[0] == ["euler", "karras", "13", "6", "2"] and follow[1] == ILLU[:3] + ["6.5", "2"] and follow[2] == ANI and "Changed by you: steps." in follow[3],
              "browser: the page's own settings, copied from Generate, reach only untouched boxes that come from them: %r" % (follow,))
        check(got("not followed") == [["dpmpp_2m", "karras", "13", "6", "2"], [21, "dpmpp_2m"]], "browser: before the button a change in Generate reaches no block: %r" % (got("not followed"),))
        check(dropped_now[0] == ["er_sde", "simple", "13", "4.5", "2"] and dropped_now[1:3] == [follow[1], ANI] and "not put in the types' blocks by themselves" in dropped_now[3]
              and "Its sampler, scheduler, steps and CFG (er_sde, simple" in dropped_now[3] and "CLIP skip 2" not in dropped_now[3] and dropped_now[4] == "Give every type the picture's settings", "browser: a dropped picture leaves edited boxes and those of a type with its own settings alone: %r" % (dropped_now,))
        PIC = ["er_sde", "simple", "33", "4.5", "2"]         # a picture made with a text encoder of its own has no CLIP skip in it
        check(given[:3] == [PIC] * 3 and given[3] == [False, False, False] and "From the picture" in given[4] and len(given[5]) == 4 and all("33 steps" in x and "1024 x 1536" in x for x in given[5]),
              "browser: the button puts the picture's settings in every type's boxes, visibly, for every checkpoint: %r" % (given,))
        check(got("still given") == PIC, "browser: Generate again does not overwrite what the button filled in")
        check(got("back") == [ANI, ILLU, ["euler", "karras", "19", "6", "2"], [True, False, True], "none"], "browser: Back to the starting values undoes it: %r" % (got("back"),))
        kept_now = got("saved") if isinstance(got("saved"), list) else [0, "", "", {}, 0]
        check(kept_now[0] == ["euler_ancestral", "normal", "27", "5.5", "2"] and kept_now[1] == "From what you saved for Illustrious." and "27 steps" in kept_now[2]
              and kept_now[3] == dict(zip(KEYS, kept_now[0])) and kept_now[4] is True and got("forgotten") == ILLU, "browser: Save for this type keeps it, Generate knows it at once, and Forget there comes back here: %r" % (kept_now,))
        off = got("negative off") if isinstance(got("negative off"), list) else [""] * 8
        check("Send the negative prompt Neither model card (v0.1, v1.0) gives one." in off[0] and "no negative prompt" in off[1] and "no negative prompt" in off[2] and "(not sent: switched off for this type)" in off[3]
              and "Without a negative prompt: Illustrious." in off[4] and off[7] is False, "browser: the negative prompt switched off for a type shows in its block, its lines and the exact text: %r" % (off[1:5],))
        check(off[6] is True and "ComfyUI does not use the negative prompt at CFG 1" in off[5] and "ComfyUI does not use the negative prompt at CFG 1: anima-02.safetensors" in off[3], "browser: CFG 1 is said next to the tick, and with the exact text")
        check(got("negative given") is True and got("negative undo shown") == "" and got("negative back") == [True, "none"], "browser: the button for every type and Back to the starting values switch it on again")
        check(got("tips") == ["types-tip", "drop-zone"] and got("tip read") == [["drop-zone"], True] and got("tip kept") == ["drop-zone"] and got("tip refused") == 0,
              "browser: two tips are framed until Got it, also after a reload; a browser that remembers nothing is no problem")
        check(got("lit") == [[True, "solid"], False], "browser: a file over the page lights the drop zone, and it goes out again: %r" % (got("lit"),))
        ticked_now = got("steps ticked") if isinstance(got("steps ticked"), list) else ["", 0, "", ""]
        check(ticked_now[0] == "3 values: 3, 4, 5" and ticked_now[1] is True and "7 images = (2 Anima \u00d7 3 CFG + 1 Illustrious) \u00d7 1 prompt \u00d7 1 seed(s)" in ticked_now[2]
              and "LoRA" in ticked_now[3] and "not fully blind" in ticked_now[3], "browser: CFG in steps starts around the type's CFG, and the sum is told per type: %r" % (ticked_now,))
        told = [str(got(k)) for k in ("blind", "blind sheet")]
        leaks = [x for x in ANIMA[1:3] + [ILL, "Illustrious", "Anima", "er_sde", "euler", "3.1", "3.7", "4.3", "6.2", "7.2"] for t in told if x in t]
        check(got("blind") and "CFG step 3" in told[0] and "CFG step 3" in told[1] and not leaks, "browser: blind, the grid, the view, the ticker and the saved sheet only say which step it is: %r" % leaks)
        check(got("empty") == ["No image: fewer CFG steps here"] and [x.split("CFG ")[-1] for x in got("rows") or []] == ["step 1", "step 2", "step 3"], "browser: an empty place is marked as such: %r %r" % (got("empty"), got("rows")))
        check(sorted(got("shown") or []) == sorted(["CFG 3.1", "CFG 3.7", "CFG 4.3"] * 2 + ["CFG 6.2", "CFG 7.2"]) and "CFG step 1 \u00b7 CFG " in str(got("full caption")) and "CFG 6.2" in str(got("shown sheet")),
              "browser: with the names shown every image says its own CFG, in the sheet and the view too: %r" % (got("shown"),))
        check(got("one row") == "Show which is which (1 row still to pick)" and "1 of 1 rows" in str(got("one row picked")), "browser: rows with one image need no pick: %r, %r" % (got("one row"), got("one row picked")))
        got = mine.get
        where = "browser, the page's own settings: "
        check("stopped early" not in mine and got("errors") == [] and not [k for k, v in mine.items() if str(v).startswith("stopped:")],
              where + "it ran to its end: %s %r %r" % (got("stopped early"), got("errors"), [(k, v) for k, v in mine.items() if str(v).startswith("stopped:")]))
        at = lambda key, n: (list(got(key)) + [None] * n)[:n] if isinstance(got(key), (list, tuple)) else [None] * n
        a, b = at("square", 5), at("one click", 6)
        check(a[0] == "Size: 1024 \u00d7 1024 \u2014 this page's size (the 832 \u00d7 1216 you saved for this type has about as many pixels). " and "1024 \u00d7 1024" in str(a[1]) and a[3] == "" and a[4] == [(1024, 1024)] * 2 and got("close button") is True,
              where + "a saved size with about as many pixels: the page's size, said so, and the button to take the saved one: %r" % (a,))
        c, d, e = at("far", 7), at("far click", 6), at("turned", 4)
        check("Size: 1568 \u00d7 1568 \u2014 not 1024 \u00d7 1024: about as many pixels as the 1024 \u00d7 1536 (Scale \u00d71.25) you saved" in str(c[0]) and "Anima: 1568 \u00d7 1568" in str(c[3]) and "clearly more or fewer pixels" in str(c[4])
              and c[6] == [(1024, 1024), (1568, 1568)], where + "a clearly larger one: the block says the size that is sent, and why: %r" % (c,))
        check(d[4] == "1024,1536,1.25" and d[5] == [(1280, 1920)] * 2 and d[3] == "" and "the size saved for this type" in str(d[0]), where + "the button takes the saved Scale along: %r" % (d,))
        check("Size: 1920 \u00d7 1280 (the test prompts' own frame) \u2014 this page's size" in str(e[0]) and " not " not in str(e[0]) and e[3] == "", where + "only a test prompt in its own frame: that size, not called another one: %r" % (e,))
        check("832 \u00d7 1216 \u2014 this page's size, and the size saved for this type." in str(b[0]) and b[3] == "" and b[4] == "832x1216" and b[5] == [(832, 1216)] * 2, where + "one click gives 832 x 1216, for every type: %r" % (b,))
        check(got("picked") == [(1216, 832, 555)] * 2, where + "a size from the list and a seed are what is sent: %r" % (got("picked"),))
        check(got("left alone") is True, where + "a change in Generate, the focus and the lists loaded again change no field")
        check("straight to this PC, with the settings and prompt" in str(got("engine")) and got("engine off") is False, where + "where the images go stays Generate's, is said, and follows it: %r" % (got("engine"),))
        check(got("copied") == ["768", "1344", "9", "18", "generate-only.safetensors0.5", "1", "2x-soft.pth", "typed later in Generate", True, True] and "Copied from your open SMACLE Generate tab" in str(got("copy said")), where + "the button copies all of it: %r" % (got("copied"),))
        check(got("graph") == [[("generate-only.safetensors", 0.85)], ["4x-final.pth"], [25, 25, 7]], where + "its LoRA, upscaler and hires passes reach the workflow: %r" % (got("graph"),))
        check(at("kept", 6)[:5] == [768, 1, [{"name": "generate-only.safetensors", "weight": 0.85}], False, False] and got("untouched") is False and not {"positive", "negative", "judge", "own", "ws_save"} & set(at("kept", 6)[5] or ["positive"]),
              where + "SMACLE keeps them after a change, without any prompt: %r" % (got("kept"),))
        check(got("reloaded") == ["768", "1344", "9", "1", "generate-only.safetensors0.85", "", "0", 7, "remembered prompt", "qwen.safetensors", False], where + "another browser opens with the same; upscaler and hires fix off, their numbers kept: %r" % (got("reloaded"),))
        check(got("seed line") == ["Every column gets seed 77, and the 3 after it.", "Every column gets seed 77, and the one after it.", "Every column gets seed 77."],
              where + "the line under Seeds follows the number of seeds: %r" % (got("seed line"),))
        check(at("stale lines", 2)[0] > 60 and at("stale lines", 2)[1] == [], where + "no control of the set-up leaves a line under 3 as it was: %r" % (got("stale lines"),))
        check(got("big seed") == ["18446744073709551000", ["18446744073709551000"]] and got("big seed first") == "18446744073709551000" and got("big seed copied") == ["18446744073709551000"] * 2,
              where + "a seed past 2^53 keeps its digits when kept, opened again, sent and copied: %r %r %r" % (got("big seed"), got("big seed first"), got("big seed copied")))
        check(got("last change") == 29, where + "a change right before leaving the page is kept: %r" % (got("last change"),))
        check(got("encoder graph") and sorted(got("encoder graph")) == [(ANIMA[4], x, "flux", "ae.safetensors", 13) for x in ("qwen-b.safetensors", "qwen.safetensors")], where + "text encoders are compared with the page's checkpoint, encoder type, VAE and steps: %r" % (got("encoder graph"),))
        check("elsewhere.safetensors is not on this instance" in str(at("elsewhere", 3)[0]) and at("elsewhere", 3)[1] is True and "(not on this instance)" in str(at("elsewhere", 3)[2]), where + "a kept file this instance lacks is said, never swapped for another: %r" % (got("elsewhere"),))
        check(got("odd lora") == [True, 0, 0], where + "a LoRA that is not there is named as text and not sent: %r" % (got("odd lora"),))
        check(got("crossed graph") == sorted((c, t, "flux", "ae.safetensors") for c in ANIMA[4:6] for t in ("qwen.safetensors", "qwen-b.safetensors")), where + "crossed too: %r" % (got("crossed graph"),))
        check(got("drop boxes") == ["1024", "1536", "4242", "er_sde", "simple", "33", "4.5", "ae.safetensors", "detail.safetensors", "0.7"], where + "a dropped picture fills the boxes themselves; the VAE stays: %r" % (got("drop boxes"),))
        got = once.get
        check("stopped early" not in once and got("errors") == [] and got("asked") == 1 and got("seeds") == "1",
              "browser: the comparison page looks at its lists once when it opens, even when the status answers first; a change made meanwhile stays: %r" % (once,))
finish()
