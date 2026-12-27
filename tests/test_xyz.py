"""The comparison over all checkpoints (1.3.0): types with their own text encoder and VAE, "Each at its best" and "Same for
all", CFG in steps, quality tags per type (rule 5), blind, the number of images, Stop. ComfyUI is a fake here; no instance,
no internet. With Playwright and Chromium installed the page is also opened in a headless browser."""
import builtins
import contextlib
import http.server
import io
import itertools
import json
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
                 "VAELoader": {"vae_name": [["qwen_vae.safetensors", "ae.safetensors"]]}, "SaveImageWebsocket": {}}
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

# 3. "Each at its best": this model's saved settings, its type's, SMACLE's starting settings, the screen's -----------------------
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


def deliver():
    """The fake instance makes every waiting image."""
    (OUT / "Text2Img").mkdir(exist_ok=True)
    for i, (pid, g) in enumerate(sent):
        name = g["8"]["inputs"].get("filename_prefix", "SMACLE") + "_%s.png" % pid
        size = g["5"]["inputs"]
        (OUT / "Text2Img" / name).write_bytes(png(size["width"], size["height"], 40 + i * 37 % 200))
        with sm._gen_lock:
            sm._gen["results"].append({"path": "Text2Img/" + name, "seed": 1, "cmp": sm._gen["cmp"].get(pid)})
            if pid in sm._gen["ours"]:
                sm._gen["ours"].remove(pid)


try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
    print("     (skipped: Playwright is not installed here, so the page was not tried in a browser)")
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
        check(urls and all(u.startswith((root, "blob:")) and "typed" not in u and "remembered" not in u for u in urls), "browser: nothing goes elsewhere, no prompt in an address")
finish()
