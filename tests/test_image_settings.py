"""Settings in and out of images (0.81.0; the author, 1 December 2026: "make images importable, perhaps compatible with
Stability Matrix's Inference"). Out: an image from SMACLE Generate carries "parameters", the A1111-style text that
Stability Matrix's Inference reads, next to its workflow. In: SMACLE Generate fills in its fields from an image's text.
No instance, no network and no Stability Matrix: Stability Matrix's way of reading (ImageMetadata.ReadTextChunk and
GenerationParameters.Parse at 3e85ca6) is copied here in Python, so these checks show what it would read, not that it
does (that is checked by hand, in Stability Matrix itself)."""
import base64
import contextlib
import io
import json
import tempfile
import zlib
from pathlib import Path

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()


def chunk(kind, body):
    return len(body).to_bytes(4, "big") + kind + body + zlib.crc32(kind + body).to_bytes(4, "big")


PNG = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", (1).to_bytes(4, "big") * 2 + b"\x08\x02\x00\x00\x00")
       + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))


def chunks_of(data):
    """What the screen sends: every text chunk as {type, data (base64)}, like pngTexts in GEN_PAGE."""
    out, pos = [], 8
    while pos + 12 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        if kind in (b"tEXt", b"iTXt", b"zTXt"):
            out.append({"type": kind.decode(), "data": base64.b64encode(data[pos + 8:pos + 8 + length]).decode()})
        if kind == b"IEND":
            break
        pos += 12 + length
    return out


def sm_read_text_chunk(data, key):
    """Stability Matrix's ImageMetadata.ReadTextChunk (ImageMetadata.cs 174-244 at 3e85ca6), in Python: it stops at the
    first IDAT, reads tEXt as UTF-8 and iTXt without looking at its compression flag."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return ""
    pos = 8
    while pos < len(data) - 4:
        size = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8].decode("utf-8", "replace")
        pos += 8
        if kind == "IDAT":
            return ""
        body = data[pos:pos + size]
        if kind == "tEXt":
            text = body.decode("utf-8", "replace")
            if text.startswith(key + "\0"):
                return text[len(key) + 1:]
        elif kind == "iTXt":
            null = body.find(b"\0")
            if null >= 0 and body[:null].decode("latin-1") == key and null + 3 < len(body):
                lang_end = body.find(b"\0", null + 3)
                if lang_end >= 0:
                    trans_end = body.find(b"\0", lang_end + 1)
                    if trans_end >= 0:
                        return body[trans_end + 1:].decode("utf-8", "replace")
        pos += size + 4
    return ""


def sm_parse(text):
    """GenerationParameters.Parse (GenerationParameters.cs 64-155 at 3e85ca6), the parts Inference uses: the last line
    must start with "Steps:", the rest is split at "Negative prompt: "."""
    lines = text.split("\n")
    if not lines[-1].startswith("Steps:"):
        return None
    joined = "\n".join(lines[:-1]).strip()
    if joined.endswith("Negative prompt:"):
        joined += " "
    parts = joined.split("Negative prompt: ", 1)
    fields = sm._a1111_fields(lines[-1])
    size = fields.get("Size", "").split("x", 1)
    return {"positive": parts[0].strip(), "negative": parts[1].strip() if len(parts) > 1 else None,
            "steps": int(fields.get("Steps", "0")), "sampler": fields.get("Sampler"),
            "cfg": float(fields.get("CFG scale", "0")), "seed": int(fields.get("Seed", "0")),
            "model": fields.get("Model"), "hash": fields.get("Model hash"),
            "size": (int(size[0]), int(size[1])) if len(size) == 2 else None}


CHOICES = {"checkpoints": ["sdxl/pony.safetensors", "anima-preview.safetensors", "other.safetensors"],
           "loras": ["style/ink.safetensors", "detail.safetensors"], "samplers": ["euler", "euler_ancestral",
           "dpmpp_2m", "er_sde", "res_multistep"], "schedulers": ["normal", "karras", "simple", "beta"],
           "text_encoders": ["qwen_3_06b_base.safetensors"], "te_types": ["stable_diffusion", "qwen_image"],
           "vaes": ["qwen_image_vae.safetensors"], "upscalers": ["4x-UltraSharp.pth"]}

# 1. Out: the "parameters" text, from Generate's own workflow
o = dict(sm.GEN_DEFAULTS, model="sdxl/pony.safetensors", positive="score_9, a café at night", negative="blurry",
         loras=[{"name": "style/ink.safetensors", "weight": 0.7}], clip_skip=2, cfg=5.5, scale=1.25,
         upscaler="4x-UltraSharp.pth")
graph = sm.build_graph(o, 123456789, "SMACLE_test")
text = sm.a1111_parameters(graph)
check(text == "score_9, a café at night\nNegative prompt: blurry\nSteps: 25, Sampler: Euler a, CFG scale: 5.5, "
              "Seed: 123456789, Size: 1040x1520, Model: pony.safetensors, Clip skip: 2",
      "the parameters text is Stability Matrix's own form: prompt, negative, then Steps, Sampler, CFG scale, Seed, Size "
      "(the size it was generated at, scale included) and Model (the file name, no folder, no hash): %r" % text)
parsed = sm_parse(text)
check(parsed and parsed["positive"] == o["positive"] and parsed["negative"] == "blurry" and parsed["steps"] == 25
      and parsed["sampler"] in sm.SM_SAMPLER_NAMES and parsed["cfg"] == 5.5 and parsed["seed"] == 123456789
      and parsed["size"] == (1040, 1520) and parsed["model"] == "pony.safetensors" and parsed["hash"] is None,
      "read the way Stability Matrix reads it, every field comes back, and the sampler is one of its own names")
o2 = dict(o, model="anima-preview.safetensors", sampler="er_sde", scheduler="simple", text_encoder="qwen_3_06b_base.safetensors",
          te_type="qwen_image", vae="qwen_image_vae.safetensors", loras=[], upscaler="", scale=1)
text2 = sm.a1111_parameters(sm.build_graph(o2, 7, "p"))
check(text2.endswith("Steps: 25, Sampler: er_sde simple, CFG scale: 5.5, Seed: 7, Size: 832x1216, "
                     "Model: anima-preview.safetensors"),
      "a sampler Stability Matrix's table does not have is written in ComfyUI's names; no Clip skip with its own text "
      "encoder (Generate does not use CLIP skip then): %r" % text2.splitlines()[-1])
check(sm.SM_SAMPLER_NAMES["Euler a"] == ("euler_ancestral", "normal") and len(sm.SM_SAMPLER_NAMES) == 28
      and sm.SM_SAMPLER_NAMES["DPM++ 2M Karras"] == ("dpmpp_2m", "karras"),
      "Stability Matrix's table of sampler names is copied whole (28 entries, GenerationParametersConverter.cs 9-40)")
check(sm.a1111_parameters({"x": 1}) is None and sm.a1111_parameters("nonsense") is None,
      "a workflow SMACLE cannot read gives no parameters text, and no error")

# 2. Text chunks: plain ASCII in tEXt, anything else in iTXt, both readable the way Stability Matrix reads them
with_text = sm._png_text(PNG, [("prompt", json.dumps(graph)), ("parameters", text)])
kinds = [c["type"] for c in chunks_of(with_text)]
check(kinds == ["tEXt", "iTXt"], "the workflow (plain ASCII) goes in tEXt, the text with an é in iTXt: %r" % kinds)
check(sm_read_text_chunk(with_text, "parameters") == text and json.loads(sm_read_text_chunk(with_text, "prompt")) == graph,
      "Stability Matrix's way of reading finds both, before the image data, the é intact")
check(sm.png_texts(with_text) == {"prompt": json.dumps(graph), "parameters": text} and sm.png_texts(b"not a png") == {},
      "SMACLE reads them back the same")
packed = (PNG[:33] + chunk(b"zTXt", b"parameters\0\0" + zlib.compress("z é".encode("utf-8")))
          + chunk(b"iTXt", b"prompt\0\1\0\0\0" + zlib.compress("{\"a\": \"ü\"}".encode("utf-8"))) + PNG[33:])
check(sm.png_texts(packed) == {"parameters": "z é", "prompt": "{\"a\": \"ü\"}"},
      "compressed text chunks (zTXt, packed iTXt) are read too, as other programs write them")
bomb = PNG[:33] + chunk(b"zTXt", b"parameters\0\0" + zlib.compress(b"x" * (17 << 20))) + PNG[33:]
check(sm.png_texts(bomb) == {}, "a chunk that unpacks to more than 16 MB is skipped")

# 3. Out, both routes: straight to this PC (the websocket) and via the instance
out_dir = Path(tempfile.mkdtemp())
sm.outputs_folder = lambda: out_dir
job = {"prefix": "SMACLE_t", "graph": graph, "n": 0, "meta": True}
sm._save_ws_image("p1", job, PNG)
saved = sm.png_texts(sorted(out_dir.rglob("*.png"))[-1].read_bytes())
check(saved.get("parameters") == text and json.loads(saved["prompt"]) == graph,
      "straight to this PC: the image carries the workflow and the parameters text")
sm._save_ws_image("p2", dict(job, meta=False), PNG)
check(sorted(out_dir.rglob("*.png"))[-1].read_bytes() == PNG, "with the tick box off: neither, the picture as it came")
comfy_png = sm._png_text(PNG, [("prompt", json.dumps(graph))])        # as ComfyUI's SaveImage writes it
added = sm.with_parameters(comfy_png)
check(sm.png_texts(added).get("parameters") == text and sm.with_parameters(added) == added
      and sm.with_parameters(PNG) == PNG and sm.with_parameters(b"jpeg") == b"jpeg",
      "via the instance: the parameters text is added from the image's own workflow, once; nothing to add, nothing changes")
fake = {"/history/p3": {"p3": {"outputs": {"8": {"images": [{"filename": "SMACLE_x_00001_.png", "subfolder": "",
                                                              "type": "output"}]}}}}}
sm.comfy_request = lambda path, *a, **k: comfy_png if path.startswith("/view?") else fake[path]
sm._tunnel["instance"] = None
sm._collect("p3")
fetched = out_dir / "Text2Img" / "SMACLE_x_00001_.png"
check(fetched.is_file() and sm.png_texts(fetched.read_bytes()).get("parameters") == text,
      "a job via the instance comes home with the parameters text added")
sm._gen["plain"].add("p3")
fetched.unlink()
sm._collect("p3")
check(fetched.read_bytes() == PNG, "and with the tick box off, without any text, as before")


def imported(data, choices=CHOICES, instance=None):
    return sm.import_settings(chunks_of(data), choices, instance)


# 4. In: an image from SMACLE Generate gives back exactly its settings
r = imported(with_text)
f = r["fields"]
check(f == {"model": "sdxl/pony.safetensors", "positive": o["positive"], "negative": "blurry", "sampler": "euler_ancestral",
            "scheduler": "normal", "steps": 25, "cfg": 5.5, "seed": 123456789, "width": 1040, "height": 1520,
            "batch_size": 1, "clip_skip": 2, "text_encoder": "", "vae": "", "upscaler": "4x-UltraSharp.pth",
            "hires_passes": 0, "hires": []}
      and r["loras"] == [{"name": "style/ink.safetensors", "weight": 0.7}] and r["notes"] == [] and r["kept"] == []
      and r["source"] == "the workflow inside the image",
      "SMACLE's own image: every field back from its workflow, LoRA and weight included, nothing missing: %r" % r)
r = imported(sm._png_text(PNG, [("prompt", json.dumps(sm.build_graph(o2, 7, "p")))]))
check(r["fields"]["text_encoder"] == "qwen_3_06b_base.safetensors" and r["fields"]["te_type"] == "qwen_image"
      and r["fields"]["vae"] == "qwen_image_vae.safetensors" and r["fields"]["sampler"] == "er_sde"
      and r["fields"]["scheduler"] == "simple" and r["loras"] == [] and r["fields"]["upscaler"] == "",
      "an Anima image: its own text encoder, encoder type and VAE, no LoRAs, no upscaler")
r = imported(with_text, dict(CHOICES, checkpoints=["other.safetensors"], loras=[], upscalers=[]))
check("model" not in r["fields"] and "model" in r["kept"] and r["loras"] == []
      and any('"sdxl/pony.safetensors" is not on the instance' in n for n in r["notes"])
      and any("A LoRA of this image" in n for n in r["notes"]) and any('upscaler "4x-UltraSharp.pth"' in n for n in r["notes"]),
      "what is not on the instance is left as it was, and the notes say which: %r" % r["notes"])
r = imported(with_text, dict(CHOICES, checkpoints=["pony.safetensors"], samplers=["euler"]))
check(r["fields"].get("model") == "pony.safetensors" and "sampler" not in r["fields"]
      and any('sampler "euler_ancestral" is not on this ComfyUI' in n for n in r["notes"]),
      "the same file name in another folder counts as the same model; a sampler this ComfyUI lacks is named")

# 5. In: Stability Matrix's images (parameters-json first: its numbers do not depend on Stability Matrix's language)
digest = "ab" * 32
sm._remember_fingerprint("inst-1", "/workspace/ComfyUI/models/checkpoints/anima-preview.safetensors", digest, 100)
sm.set_settings(models=[{"id": "x", "filename": "detail.safetensors", "category": "Lora", "version_id": 555,
                         "sha256": "cd" * 32}])
sm_text = ("1girl, ink\nNegative prompt: lowres\nSteps: 30, Sampler: ER SDE simple, CFG scale: 4,5, Seed: 42, "
           "Size: 832x1216, Model hash: %s, Model: renamed.safetensors" % digest.upper())
sm_json = json.dumps({"PositivePrompt": "1girl, ink", "NegativePrompt": "lowres", "Steps": 30, "Sampler": "ER SDE simple",
                      "CfgScale": 4.5, "Seed": 42, "Height": 1216, "Width": 832, "ModelHash": digest.upper(),
                      "ModelName": "renamed.safetensors", "ExtraNetworkModelVersionIds": [555, 999]})
sm_png = sm._png_text(PNG, [("parameters", sm_text), ("parameters-json", sm_json), ("smproj", "{}")])
r = imported(sm_png, instance="inst-1")
f = r["fields"]
check(r["source"] == "Stability Matrix's settings in the image" and f.get("cfg") == 4.5 and f.get("steps") == 30
      and f.get("seed") == 42 and (f.get("width"), f.get("height")) == (832, 1216) and f.get("positive") == "1girl, ink",
      "a Stability Matrix image: its JSON counts, so a CFG written as 4,5 (a language with a decimal comma) is 4.5")
check(f.get("model") == "anima-preview.safetensors",
      "the model is found by its fingerprint, under another name, from what SMACLE read on this instance (nothing online)")
check(f.get("sampler") == "er_sde" and f.get("scheduler") == "simple",
      "Stability Matrix's own spelling of a sampler outside its table (\"ER SDE simple\") is understood")
check(r["loras"] == [{"name": "detail.safetensors", "weight": 1.0}]
      and any("weight of detail.safetensors" in n for n in r["notes"])
      and any("Civitai version 999" in n for n in r["notes"]),
      "its LoRAs by Civitai version from your model list; the weight is not in the image (set to 1, said so); an unknown "
      "one is named: %r" % r["notes"])
check(set(r["kept"]) >= {"text encoder", "VAE", "upscaler", "CLIP skip", "batch size"},
      "what Stability Matrix does not write is left as it was, and listed")

# 6. In: A1111, Forge and Civitai text
forge = ("masterpiece, <lora:ink:0.8> a cat\nNegative prompt: \nSteps: 28, Sampler: Euler a, Schedule type: Karras, "
         "CFG scale: 6, Seed: 99, Size: 1024x1024, Model hash: abababab12, Model: pony, Clip skip: 2, "
         "Denoising strength: 0.4, Hires upscale: 1.5, Hires steps: 12, Hires upscaler: 4x-UltraSharp, Lora hashes: \"ink: 123abc, x: 4\", Civitai resources: [{\"type\":\"lora\",\"weight\":0.8,"
         "\"modelVersionId\":555}]")
sm.set_settings(models=[{"id": "x", "filename": "detail.safetensors", "category": "Lora", "version_id": 555},
                        {"id": "y", "filename": "other.safetensors", "category": "StableDiffusion",
                         "sha256": "abababab12" + "0" * 54}])
r = imported(sm._png_text(PNG, [("parameters", forge)]))
f = r["fields"]
check(f.get("sampler") == "euler_ancestral" and f.get("scheduler") == "karras" and f.get("cfg") == 6.0
      and f.get("clip_skip") == 2 and f.get("negative") == "" and f.get("positive") == "masterpiece, <lora:ink:0.8> a cat",
      "Forge's Schedule type is used; an empty negative prompt is empty; the prompt stays exactly as it was")
check(f.get("model") == "other.safetensors",
      "A1111's short Model hash (10 characters of the SHA256) finds the model in your list before the name does")
check(r["loras"] == [{"name": "detail.safetensors", "weight": 0.8}] and any("<lora:" in n for n in r["notes"]),
      "Civitai's resources give the LoRA and its weight; <lora:> tags in the prompt are explained, not used")
check(f.get("hires_passes") == 1 and f.get("hires") == [{"upscaler": "4x-UltraSharp.pth", "factor": 1.5, "denoise": 0.4,
                                                         "steps": 12, "cfg": ""}],
      "0.82.0: A1111's hires fix (Hires upscale, Denoising strength, Hires steps, Hires upscaler without its extension) "
      "becomes one pass of Generate's: %r" % f.get("hires"))
r = imported(sm._png_text(PNG, [("parameters", "a dog\nSteps: 20, Sampler: DPM++ 2M Karras, CFG scale: 7, Seed: 1, "
                                               "Size: 5000x1000, Model: pony")]))
check(r["fields"].get("model") == "sdxl/pony.safetensors" and r["fields"].get("scheduler") == "karras"
      and "width" not in r["fields"] and any("5000 x 1000" in n for n in r["notes"]) and "negative" not in r["fields"],
      "a model named without extension is found; a size Generate cannot make is named, not filled; no negative line, "
      "no change to the negative prompt")

# 7. Workflows from elsewhere
other = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "anima-preview.safetensors"}},
         "2": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3}},
         "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_06b_base.safetensors", "type": "qwen_image"}},
         "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": "a fox"}},
         "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": "ugly"}},
         "6": {"class_type": "EmptySD3LatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 2}},
         "7": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "positive": ["4", 0], "negative": ["5", 0],
                                                   "latent_image": ["6", 0], "seed": 5, "steps": 30, "cfg": 4.0,
                                                   "sampler_name": "er_sde", "scheduler": "beta", "denoise": 1}},
         "8": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "positive": ["4", 0], "negative": ["5", 0],
                                                   "latent_image": ["7", 0], "seed": 5, "steps": 10, "cfg": 4.0,
                                                   "sampler_name": "euler", "scheduler": "normal", "denoise": 0.4}},
         "9": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
         "10": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["9", 0]}}}
r = imported(sm._png_text(PNG, [("prompt", json.dumps(other))]))
f = r["fields"]
check(f.get("model") == "anima-preview.safetensors" and f.get("steps") == 30 and f.get("scheduler") == "beta"
      and f.get("batch_size") == 2 and f.get("positive") == "a fox" and f.get("vae") == "qwen_image_vae.safetensors"
      and f.get("te_type") == "qwen_image",
      "a ComfyUI workflow from elsewhere: its first pass is read (UNETLoader, its own latent node, its VAE)")
check(f.get("hires_passes") == 1 and f.get("hires") == [{"upscaler": "", "factor": 1.0, "denoise": 0.4, "steps": 10, "cfg": ""}]
      and any("EmptySD3LatentImage" in n and "ModelSamplingAuraFlow" in n for n in r["notes"])
      and not any("more often" in n for n in r["notes"]),
      "0.82.0: its second sampling of the same latent is read as a hires pass at the same size (own steps, CFG the "
      "same), and the notes still name the nodes Generate does not have: %r %r" % (f.get("hires"), r["notes"]))

# 8. Nothing usable, broken input, and rule 5 (nothing of the image printed)
for data, why in ((PNG, "no text at all"), (sm._png_text(PNG, [("comment", "hello")]), "only other text"),
                  (sm._png_text(PNG, [("prompt", "{not json")]), "a broken workflow")):
    try:
        imported(data)
        msg = None
    except sm.UiError as err:
        msg = str(err)
    check(msg and "carries no settings SMACLE can read" in msg, "an image with %s: a plain message: %r" % (why, msg))
try:
    sm.import_settings([{"type": "tEXt", "data": "%%%"}, {"type": 5}], "nonsense")
    bad = None
except sm.UiError as err:
    bad = str(err)
check(bad and "no settings" in bad, "rubbish from the screen gives the same plain message, not a crash")
secret = "SECRET-PROMPT-TEXT"
secret_png = sm._png_text(PNG, [("prompt", json.dumps(sm.build_graph(dict(o, positive=secret), 1, "p")))])
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    result = sm.ui_gen_import({"chunks": chunks_of(secret_png), "choices": CHOICES})
    real = sm._graph_settings
    sm._graph_settings = lambda g: (_ for _ in ()).throw(RuntimeError("boom " + secret))
    try:
        sm.ui_gen_import({"chunks": chunks_of(secret_png), "choices": CHOICES})
        err_text = ""
    except sm.UiError as err:
        err_text = str(err)
    sm._graph_settings = real
check(result["fields"]["positive"] == secret and secret not in buf.getvalue() and secret not in err_text
      and err_text == "SMACLE could not read the settings in this image.",
      "the prompt goes only back to the screen: nothing is printed, and an unexpected error never quotes it (rule 5)")
check(secret not in json.dumps(sm.load_settings()), "and nothing of the image is saved in the settings")

# 8b. 0.82.0: hires fix in and out
oh = dict(o, steps=30, cfg=5.0, upscaler="", loras=[], hires_passes=2,
          hires=[{"upscaler": "4x-UltraSharp.pth", "factor": 1.25, "denoise": 0.28, "steps": "", "cfg": "4.5"},
                 {"upscaler": "", "factor": 1.2, "denoise": 0.24, "steps": "20", "cfg": ""}])
gh = sm.build_graph(oh, 77, "p")
th = sm.a1111_parameters(gh)
check(th.splitlines()[-1].endswith("Denoising strength: 0.28, Hires upscale: 1.25, Hires steps: 30, "
                                   "Hires upscaler: 4x-UltraSharp") and "Size: 1040x1520" in th,
      "the parameters text names the first hires pass in A1111's words (the upscaler without its extension); Size "
      "stays the size it was generated at: %r" % th.splitlines()[-1])
r = imported(sm._png_text(PNG, [("prompt", json.dumps(gh))]))
check(r["fields"].get("hires_passes") == 2
      and r["fields"].get("hires") == [{"upscaler": "4x-UltraSharp.pth", "factor": 1.25, "denoise": 0.28, "steps": "",
                                        "cfg": 4.5},
                                       {"upscaler": "", "factor": 1.2, "denoise": 0.24, "steps": 20, "cfg": ""}]
      and r["fields"].get("upscaler") == "" and "hires fix" in r["filled"] and not r["notes"],
      "SMACLE's own image with two passes gives both back exactly: empty steps and CFG stay empty (the same as above), "
      "the pass's upscale model is not taken for the final one: %r" % (r["fields"].get("hires"),))
sm_hires = {"1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "other.safetensors"}},
            "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": "x"}},
            "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": "y"}},
            "4": {"class_type": "EmptyLatentImage", "inputs": {"width": 832, "height": 1216, "batch_size": 1}},
            "5": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0],
                                                      "latent_image": ["4", 0], "seed": 3, "steps": 30, "cfg": 4.5,
                                                      "sampler_name": "res_multistep", "scheduler": "beta", "denoise": 1}},
            "HiresFix_ModelUpscale_VAEDecode": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
            "HiresFix_ModelUpscale_UpscaleModelLoader": {"class_type": "UpscaleModelLoader",
                                                         "inputs": {"model_name": "4x-UltraSharp.pth"}},
            "HiresFix_ModelUpscale_ImageUpscaleWithModel": {"class_type": "ImageUpscaleWithModel", "inputs": {
                "upscale_model": ["HiresFix_ModelUpscale_UpscaleModelLoader", 0],
                "image": ["HiresFix_ModelUpscale_VAEDecode", 0]}},
            "HiresFix_ImageScale": {"class_type": "ImageScale", "inputs": {
                "image": ["HiresFix_ModelUpscale_ImageUpscaleWithModel", 0], "upscale_method": "bilinear",
                "width": 1040, "height": 1520, "crop": "disabled"}},
            "VAEEncode_1": {"class_type": "VAEEncode", "inputs": {"pixels": ["HiresFix_ImageScale", 0], "vae": ["1", 2]}},
            "HiresFix_Sampler": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["2", 0],
                                                                     "negative": ["3", 0], "latent_image": ["VAEEncode_1", 0],
                                                                     "seed": 3, "steps": 25, "cfg": 4.5, "denoise": 0.28,
                                                                     "sampler_name": "res_multistep", "scheduler": "beta"}},
            "8": {"class_type": "VAEDecode", "inputs": {"samples": ["HiresFix_Sampler", 0], "vae": ["1", 2]}},
            "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "Inference"}}}
r = imported(sm._png_text(PNG, [("prompt", json.dumps(sm_hires))]))
check(r["fields"].get("hires") == [{"upscaler": "4x-UltraSharp.pth", "factor": 1.25, "denoise": 0.28, "steps": 25, "cfg": ""}]
      and r["fields"].get("upscaler") == "" and not any("nodes that SMACLE Generate does not have" in n for n in r["notes"])
      and not any("more often" in n for n in r["notes"]),
      "Stability Matrix's HiresFix (its node names, decode, model upscale, bilinear scale, encode, sampler; "
      "ComfyNodeBuilder.cs 1498-1554) is read as one pass, and its ImageScale and VAEEncode are no longer called "
      "unknown: %r %r" % (r["fields"].get("hires"), r["notes"]))
big = json.loads(json.dumps(sm_hires))
big["HiresFix_ImageScale"]["inputs"].update(width=2496, height=3648)
r = imported(sm._png_text(PNG, [("prompt", json.dumps(big))]))
check("hires_passes" not in r["fields"] and any("upscale by 3.0" in n for n in r["notes"]),
      "a hires fix Generate cannot do (x3) is named and left as it was: %r" % r["notes"])

# 9. The screen
page = sm.GEN_PAGE
check("if (\"hires_passes\" in f) setHires(f.hires_passes, f.hires);" in page,
      "an imported hires fix is put in the Hires fix card")
check(">Settings from an image</button>" in page and 'id="import-file" accept="image/png"' in page
      and 'id="import-box"' in page and "function pngTexts(" in page and 'act("gen-import"' in page
      and "gen-import" in sm.UI_ACTIONS,
      "SMACLE Generate has the button, the file choice (PNG), the result box and the action")
check('document.addEventListener("drop"' in page and 'url.pathname !== "/api/gen/image"' in page
      and "if (\"width\" in f) document.getElementById(\"scale\").value = 1;" in page,
      "an image can be dropped anywhere on the screen, also one of the pictures made there; the scale goes back to 1")
check("btoa(s)" in page and "arrayBuffer()" in page and "readAsDataURL" not in page,
      "the screen sends only the text chunks it read, never the picture")
check(".warn { color:var(--warn); }" in page, "warnings in SMACLE Generate have their colour")
# 0.88.2 (the author: a dropped image filled the fields, but after a restart they were gone): kept at once
sm.save_settings({"generate": {"steps": 25, "positive": "old"}})
sm.ui_gen_remember({"positive": "a fox in the snow", "steps": "33", "loras": "not a list", "cfg": {"x": 1}, "unknown": 1,
                    "forget_prompt": False})
g = sm.load_settings()["generate"]
check(g["positive"] == "a fox in the snow" and g["steps"] == "33" and g["loras"] == [] and g["cfg"] == sm.GEN_DEFAULTS["cfg"]
      and "unknown" not in g, "the fields are kept without generating; odd values and unknown keys are left out")
sm.ui_gen_remember({"positive": "private", "negative": "also private", "forget_prompt": True})
g = sm.load_settings()["generate"]
check(g["positive"] == sm.GEN_DEFAULTS["positive"] and g["negative"] == sm.GEN_DEFAULTS["negative"],
      "with \"Forget my prompts\" ticked the prompts are not kept, as with Generate")
G = sm.GEN_PAGE
# (0.99.0: the advised-prompt ticks call it too, so the two places are named instead of counted)
def _body(name):
    k = G.index("function " + name + "(")
    return G[k:G.index("\nfunction ", k + 1)]
check("gen-remember" in sm.UI_ACTIONS and "rememberFields();" in _body("applyImport")
      and "if (filled.length) rememberFields();" in _body("useExampleSettings"),
      "the screen keeps the fields after an image filled them and after Use these settings")
finish()
