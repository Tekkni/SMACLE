"""The comparison over all checkpoints (1.3.0): types with their own text encoder and VAE, "Each with its own settings" and
"Same for all", CFG in steps, quality tags per type (rule 5), blind, the number of images, Stop, a picture dropped on the
page, the ticker, and the view of the result (1.4.0). ComfyUI is a fake here; no instance,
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
import struct
import threading
import zlib

from _helpers import check, finish, fresh_home, load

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
                                   "width": "1024", "height": "1024"}}},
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
                 "LoraLoader": {"lora_name": [["detail.safetensors", "generate-only.safetensors"]]}}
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
check(got.get(ANIMA[1]) == ("er_sde", "simple", 30, 4.0, 848, 1232),
      "then saved for the type, its 1024 x 1024 pixels in the screen's frame, sides a multiple of 16: %r" % (got.get(ANIMA[1]),))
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
check(sent and not any(x in state for x in ANIMA + [ILL, "er_sde", "Illustrious", "848", "saved settings", "qwen"]) and '"names": null' in state,
      "what the pages are told while it is blind holds no name, setting or size of a column")
check("blind" in str(action("gen-compare-sent", {"letter": "A"})), "asking what was sent is refused while the names are hidden")
G, a = run(checkpoints=[ANIMA[0], ANIMA[1], ILL], mode="best", groups=boxes, cfg={"from": 3, "to": 4, "step": 1})
sm.ui_gen_compare_reveal()
names = sm._compare["names"]
facts = {names[letter]: action("gen-compare-sent", {"letter": letter}) for letter in names}
ok = all(isinstance(f, dict) for f in facts.values())
check(ok and dict(facts[ANIMA[1]]["lines"])["Size"] == "848 x 1232" and dict(facts[ANIMA[1]]["lines"])["CFG"] == "3, 4"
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
check(script and [m for m in re.findall(r"(\w+)\.innerHTML", script)] == ["d", "d"] and "localStorage" not in script and "sessionStorage" not in script,
      "rule 11: setting up puts outside names on the page as text only, and remembers nothing")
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
IMG = dict(O, **{k: v for k, v in D.items() if k not in ("model", "text_encoder", "te_type", "vae", "loras")}, loras=[])
plan = action("gen-compare-plan", {"settings": IMG, "from_image": True, "what": "checkpoints", "checkpoints": [ANIMA[0], ANIMA[1], ILL, ODD], "groups": PARTS, "mode": "best", "seeds": 1})
cols = {c["name"]: c for c in plan["columns"]} if isinstance(plan, dict) else {}
check(cols and "from the image" in cols[ODD]["source"] and "from the image is used" in " ".join(cols[ANIMA[0]]["notes"]) and "SMACLE Generate" not in json.dumps(plan),
      "with a picture's settings the page is told \"the image\", not Generate")
G, a = run(IMG, checkpoints=[ANIMA[0], ANIMA[1], ILL, ODD], mode="best", from_image=True)
got = {n: ks(g[0]) for n, g in G.items()}
check(got == {ANIMA[0]: got.get(ANIMA[0]), ANIMA[1]: ("er_sde", "simple", 30, 4.0, 832, 1248),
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
check("Each at its best" not in C + GP + json.dumps(sm.COMPARE_MODES) and "<b>Each with its own settings.</b> Your saved ones first" in C,
      "the name says what it does: \"Each with its own settings\"")
check(C.count("setTimeout(tick,") == 1 and len(re.findall(r"(?<!function )\btick\(\);", C)) == 1 and C.count('id="ticker"') == 1,
      "the ticker has one loop, started once")

def function(page, name):
    found = re.search(r"\nfunction %s\(.*?(?:\n}|}(?=\n))\n" % name, page, re.S) if "function %s(" % name in page else None
    return found.group(0) if found else None


ticker = (function(C, "drawTicker") or "").replace("st, hideSteps", "st").replace('hideSteps ? Math.round(100 * st.value / st.max) + "%" : ', "")
check(all(function(C, n) and function(C, n) == function(GP, n) for n in ("pngTexts", "dropKind", "fmtTime")) and ticker == function(GP, "drawTicker"),
      "the ticker and the reading of a PNG are the same code on both pages")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
    print("     (skipped: Playwright is not installed here, so the page was not tried in a browser)")
FIELDS = """() => [document.getElementById('positive').value, document.getElementById('negative').value, screenSet.sampler, String(screenSet.steps),
  String(screenSet.cfg), String(screenSet.width), String(screenSet.height), String(screenSet.seed), (screenSet.loras || []).map(l => l.name).join()]"""
DROP = """([name, type, data, target]) => { const dt = new DataTransfer();
  if (type === 'link') dt.setData('text/uri-list', data); else dt.items.add(new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], name, { type }));
  const over = new DragEvent('dragover', { dataTransfer: dt, bubbles: true, cancelable: true }), drop = new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true });
  const at = document.querySelector(target || 'main'); at.dispatchEvent(over); at.dispatchEvent(drop); return [over.defaultPrevented, drop.defaultPrevented]; }"""
SHOTS = os.environ.get("XYZ_SHOTS")           # a folder for screenshots, to look at the page


def drop_steps(page, gen, seen, root):
    """In the browser: a picture dropped on the page, and what Generate can and cannot do to it. The comparison of the checks
    before this one is there, blind again."""
    shot = lambda name: page.screenshot(path=os.path.join(SHOTS, name), full_page=True) if SHOTS else None
    b64 = lambda data: base64.b64encode(data).decode()
    text = lambda: page.inner_text("#from-gen") + "\n" + page.inner_text("#gen-line") + "\n" + page.inner_text("#mode-box") + "\n" + page.inner_text("#take-gen")
    gen.evaluate("addLora('generate-only.safetensors', 1)")
    gen.dispatch_event("#steps", "change")
    page.evaluate("byId('setup').open = true")
    page.wait_for_function("(screenSet.loras || []).length === 1")
    before = page.evaluate(FIELDS)
    seen["not a png"] = page.evaluate(DROP, ["notes.txt", "text/plain", b64(b"hello"), "#positive"])
    page.wait_for_selector("text=PNG images only")
    page.evaluate(DROP, ["bare.png", "image/png", b64(png(16, 16, 5)), ""])
    page.wait_for_selector("text=carries no settings")
    seen["link"] = page.evaluate(DROP, ["", "link", "https://example.com/api/gen/image?path=x.png", ""])
    seen["unchanged"] = page.evaluate(FIELDS) == before and page.evaluate("fromImage") is None
    evil_name = "<img src=x onerror=window.hacked=1>.png"
    seen["file"] = page.evaluate(DROP, [evil_name, "image/png", b64(drop_png), "#positive"])
    page.wait_for_function("!!fromImage")
    seen["values"], seen["text"], seen["box"] = page.evaluate(FIELDS), text(), page.inner_text("#drop-box")
    page.wait_for_function("plan && !plan.problem")
    seen["odd"] = page.evaluate("boxes.lines['mystery.safetensors'].textContent")
    shot("drop_setup.png")
    # the flag: Generate's fields change, its tab broadcasts, the window gets the focus, the lists are loaded again
    gen.fill("#steps", "17")
    gen.fill("#positive", "typed later in Generate")
    gen.dispatch_event("#steps", "change")
    page.wait_for_function("String(genSet.steps) === '17'")
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    page.wait_for_timeout(300)
    page.evaluate("loadOptions()")
    page.wait_for_timeout(500)
    page.check("#cmp-what-enc")
    seen["encoders"] = page.inner_text("#cmp-intro") + page.inner_text("#gen-line")
    page.check("#cmp-what-ck")
    page.evaluate("screenLive = false; loadOptions()")
    page.wait_for_timeout(500)
    seen["after"], seen["after text"] = page.evaluate(FIELDS), text()
    seen["sent"] = page.evaluate("(() => { const b = setupBody(); return [b.from_image, b.settings.positive, b.settings.steps, b.settings.loras.length]; })()")
    page.click("#take-gen")
    page.wait_for_function("String(screenSet.steps) === '17' && byId('positive').value === 'typed later in Generate'")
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
    seen["slip"] = page.evaluate("fromImage") is None and not got
    mine.drag_to(page.locator("h1"))
    page.wait_for_function("!!fromImage")
    seen["blind"] = page.inner_text("#drop-box") + text() + "".join(got) + json.dumps(page.evaluate("fromImage"))
    seen["blind values"] = page.evaluate(FIELDS)
    shot("drop_blind.png")
    page.once("dialog", lambda d: d.accept())
    page.evaluate("reveal()")
    page.wait_for_selector("text=What was sent")
    page.evaluate("byId('setup').open = false")
    mine.drag_to(page.locator("h1"))
    page.wait_for_function("fromImage && !fromImage.blind")
    seen["open"], seen["open text"] = page.evaluate(FIELDS), text()
    seen["still here"] = page.url == root + "/compare" and page.evaluate("typeof fromImage") == "object"
    # the ticker, on the same page
    page.wait_for_selector("#ticker b", state="attached")
    seen["idle"] = page.inner_text("#ticker")
    polls = []
    page.on("request", lambda r: polls.append(r.url) if r.url.endswith("/api/gen/status") else None)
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
check(all(x in C for x in ('try { kept = localStorage.getItem(key); } catch (e) {}', 'try { localStorage.setItem(key, view); } catch (e) {}')) and C.count("localStorage") == 2,
      "only the choice of view is remembered, and a browser that refuses that is no problem")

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
    page.close()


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
            page.wait_for_function("document.getElementById('positive').value === 'typed in Generate, not saved'")
            page.bring_to_front()
            page.check("#cmp-all")
            page.select_option("#cmp-seeds", "1")
            page.wait_for_function("plan && !plan.problem && plan.total === 17")
            heads = page.eval_on_selector_all(".grp > summary", "els => els.map(e => e.innerText.trim())")
            opened = page.eval_on_selector_all(".grp", "els => els.map(e => [e.querySelector('b').textContent, e.open])")
            page.check("#cfg-on")
            page.wait_for_function("plan && plan.total === 68")
            page.click("#cmp-go")
            asked = page.inner_text("#confirm")
            none_yet = len(sent)
            page.click("#confirm >> text=Not now")
            page.uncheck("#cfg-on")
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
            browser.close()
    server.shutdown()
    if browser is None:
        print("     (skipped: no browser could be started here: %s)" % why)
    else:
        check(alone == "remembered prompt" and "typed in Generate, not saved" not in kept_settings
              and "typed in Generate" not in json.dumps(sm.load_settings()), "browser: the prompt comes from the open Generate tab, else from what is remembered; nothing is stored for it")
        check(heads and heads[0].startswith("Anima") and "14 of 14 ticked" in heads[0] and any("Flux" in h and "not made" in h for h in heads)
              and dict(opened)["Flux.1 D"] is True and dict(opened)["Anima"] is False,
              "browser: a group per type; its closed header says how many are ticked; the one with a problem is open: %r" % heads)
        check("68 images" in asked and none_yet == 0, "browser: above 64 images it asks once more, with the number, and sends nothing before that")
        leaks = [x for x in ANIMA + [ILL, "er_sde", "848", "saved"] if x in blind]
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
        check("Filled in from <img src=x onerror=window.hacked=1>.png." in got("text", "") and "The image has: er_sde" in got("text", "") and "settings of the image" in got("text", "")
              and "those of the image" in got("text", "") and "Generate now has" not in got("text", "") and "prompts and settings again" in got("text", ""),
              "browser: the page says that it is the image's, with its file name as text")
        check("gone.safetensors" in got("box", "") and "not-here" not in got("box", "") + got("text", "") and "from the image" in got("odd", ""),
              "browser: what could not be taken over is said; nothing about its checkpoint")
        check(got("after") == want and got("after text") == got("text") and got("sent") == [True, DROPPED, 33, 1],
              "browser: the flag holds: a change in Generate, its broadcast, the focus and the lists loaded again change nothing: %r" % (got("after"),))
        check("settings come from the image" in got("encoders", "") and "From SMACLE Generate: model " in got("encoders", ""), "browser: for text encoders too, where the model stays Generate's")
        check((got("back") or [""])[0] == "typed later in Generate" and got("back", ["", "", "", ""])[3] == "17" and got("back", [""])[-1] == "generate-only.safetensors"
              and "Filled in from your open SMACLE Generate tab." in got("back text", "") and "Generate now has" in got("back text", "") and "of the image" not in got("back text", ""),
              "browser: the button ends it: Generate's prompts and settings, and its LoRA, are back")
        check("still blind" in got("blind", "") and "a picture from this comparison." in got("blind", "") and not any(x in got("blind", "") for x in ANIMA + ["44", "Filled in:", "beta57", "euler,"]),
              "browser: a picture of a blind comparison, dragged from the grid, does not say who made it: %r" % got("blind", "")[:200])
        check((got("blind values") or [""])[0] == "typed in Generate, not saved" and got("blind values")[3] == "21", "browser: it gives the prompt and settings of the comparison")
        check(got("slip") is True, "browser: a click on a picture with a small move of the mouse is not a drop")
        check((got("open") or [""] * 4)[2:4] == ["euler", "44"] and "The image has: euler" in got("open text", ""), "browser: with the names shown, the picture's own settings")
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
finish()
