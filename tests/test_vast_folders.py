"""Model and image folders on Vast.ai's ComfyUI template (since 0.49.0; the only kind of instance since 0.65.0).
The instance is a temporary folder here: its commands run in a local bash, with /workspace/ComfyUI moved into that
temporary folder."""
import contextlib
import hashlib
import io
import os
import subprocess
import sys
import time

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
VAST = HOME / "workspace" / "ComfyUI"
sm.COMFY_DIR, sm.MODELS_ROOT = str(VAST), str(VAST / "models")
sm.OUTPUT_DIRS = [str(VAST / "output"), str(VAST / "temp")]
sm.FETCH_DIRS = {"Text2Img": str(VAST / "output")}

# 1.9.1: bringing images home asks ComfyUI's queue first (a stand-in for curl, as in test_package): idle unless
# SMACLE_TEST_QUEUE says what the queue returns.
_fake = HOME / "fakecurl"
_fake.mkdir()
(_fake / "curl").write_text("""#!/bin/bash
case "$*" in
  */api/queue*) if [ -n "$SMACLE_TEST_QUEUE" ]; then printf '%s\\n' "$SMACLE_TEST_QUEUE"; else printf '%s\\n' '{"queue_running": [], "queue_pending": []}'; fi ;;
  *) echo "404: Not Found" ;;
esac
""")
(_fake / "curl").chmod(0o755)
(_fake / "python3").write_text("#!/bin/sh\nexec '%s' \"$@\"\n" % sys.executable)
(_fake / "python3").chmod(0o755)
os.environ["PATH"] = str(_fake) + os.pathsep + os.environ["PATH"]


def local(iid, cmd, timeout=None):
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


sm.run_remote = local
lora = {"id": "a", "category": "Lora", "filename": "x.safetensors"}
check(sm._remote_path(lora) == "%s/models/loras/x.safetensors" % VAST, "a LoRA goes to ComfyUI's models/loras")
expected = {"StableDiffusion": "checkpoints", "Lora": "loras", "LyCORIS": "loras", "Embeddings": "embeddings",
            "VAE": "vae", "ESRGAN": "upscale_models", "ControlNet": "controlnet", "TextEncoders": "text_encoders",
            "DiffusionModels": "diffusion_models", "ClipVision": "clip_vision"}
check(all(sm.model_folder(c) == f for c, f in expected.items()) and set(expected) == set(sm.MODEL_CATEGORIES),
      "vast: every category has ComfyUI's folder name (CLIP Vision since 0.78.0)")
check(sm._remote_path({"category": "../x", "filename": "../../y.pt"}).startswith(str(VAST) + "/models/")
      and ".." not in sm._remote_path({"category": "../x", "filename": "../../y.pt"}),
      "vast: odd categories and file names stay inside the models folder")

# the model list check sees a file in the vast folder
(VAST / "models" / "loras").mkdir(parents=True)
(VAST / "models" / "loras" / "x.safetensors").write_bytes(b"lora")
(VAST / "models" / "checkpoints").mkdir(parents=True)
(VAST / "models" / "checkpoints" / "stray.safetensors").write_bytes(b"ckpt")
sm.set_settings(models=[dict(lora, source="web", url="https://e.example/x.safetensors", name="x")])
sm._model_target = lambda: "v"
sm.ui_models_check()
check(sm._dl["present"].get("v") == {"a"}, "vast: the model list check finds the LoRA")
inv = sm.ui_models_inventory({"id": "v"})
check([f["filename"] for f in inv["known"]] == ["x.safetensors"]
      and [(f["category"], f["filename"]) for f in inv["unknown"]] == [("StableDiffusion", "stray.safetensors")],
      "vast: inventory matches the list and names the stray checkpoint's category")

# identify a LoRA: the right file is fingerprinted
seen = {}
sm._tunnel["instance"] = "v"
sm._web = lambda url, token=None, **k: (seen.setdefault("url", url), (404, {}, b"{}"))[1]
sm.ui_identify_lora({"lora": "x.safetensors"})
check(seen.get("url", "").endswith(hashlib.sha256(b"lora").hexdigest()), "vast: LoRA look-up reads models/loras")

# images: count, bring home (into Text2Img on this PC), delete
(VAST / "output").mkdir(parents=True)
(VAST / "temp").mkdir(parents=True)
(VAST / "output" / "_output_images_will_be_put_here").write_bytes(b"")
(VAST / "output" / "img_00001_.png").write_bytes(b"P" * 2000)
(VAST / "temp" / "preview.png").write_bytes(b"T" * 10)
code, out = local("v", sm._outputs_count_cmd())
check(out.split()[0] == "2", "vast: two generated files counted in output and temp: %r" % out.strip())
subprocess.run(["touch", "-d", "2 minutes ago", str(VAST / "output" / "img_00001_.png")])
sm.set_settings(outputs_folder=str(HOME / "home-pictures"))
count, size, problems, still = sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd])
home = HOME / "home-pictures" / "Text2Img" / "img_00001_.png"
check(count == 1 and still == 0 and home.is_file() and home.stat().st_size == 2000
      and not (VAST / "output" / "img_00001_.png").exists(),
      "vast: image brought home into Text2Img and removed on the instance")
local("v", sm._outputs_delete_cmd())
check(not (VAST / "temp" / "preview.png").exists() and (VAST / "output" / "_output_images_will_be_put_here").exists(),
      "vast: delete empties output and temp, keeps ComfyUI's marker file")

# 1.9.1: a file comes home only while ComfyUI has no job and answers, only when it is not empty, and only after a minute.
# (A video that ComfyUI was still saving came home empty and was removed from the instance.)
_pics = HOME / "home-pictures" / "Text2Img"


def _old(name, data):
    path = VAST / "output" / name
    path.write_bytes(data)
    os.utime(path, (time.time() - 120, time.time() - 120))
    return path


_busy = _old("busy.png", b"B" * 200)
os.environ["SMACLE_TEST_QUEUE"] = '{"queue_running": [[1, "job"]], "queue_pending": []}'
try:
    sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd])
    _refused = ""
except sm.FetchNotNow as _err:
    _refused = str(_err)
os.environ.pop("SMACLE_TEST_QUEUE", None)
check("still working" in _refused and _busy.exists() and not (_pics / "busy.png").exists(),
      "1.9.1: nothing is brought home while ComfyUI has a running job, and nothing is removed there: %r" % _refused[:80])
os.environ["SMACLE_TEST_QUEUE"] = "not json"
try:
    sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd])
    _refused = ""
except sm.FetchNotNow as _err:
    _refused = str(_err)
os.environ.pop("SMACLE_TEST_QUEUE", None)
check("did not answer" in _refused and _busy.exists() and not (_pics / "busy.png").exists(),
      "1.9.1: ComfyUI that does not answer its queue: nothing is brought home or removed: %r" % _refused[:80])
_busy.unlink(missing_ok=True)
_empty = _old("empty.png", b"")
check(sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd]) == (0, 0, 0, 0) and _empty.exists()
      and not (_pics / "empty.png").exists(), "1.9.1: an empty file is never brought home or removed")
_young = VAST / "output" / "young.png"
_young.write_bytes(b"Y" * 200)
check(sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd]) == (0, 0, 0, 0) and _young.exists()
      and not (_pics / "young.png").exists(), "1.9.1: a file younger than a minute stays on the instance for now")
_held = _old("held.png", b"H" * 200)
_count, _size, _problems, _still = sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd if "xargs" not in cmd
                                                                               else "cat > /dev/null; echo STILL; echo DONE"])
check(_count == 1 and _problems == 0 and _still == 1 and _held.exists() and (_pics / "held.png").is_file(),
      "1.9.1: a file that was not removed there is counted as still there, not as removed: %r" % (_still,))
for _p in (_empty, _young, _held):
    _p.unlink(missing_ok=True)
(_pics / "held.png").unlink(missing_ok=True)

# live preview: asked for with every job, because Vast.ai's image starts ComfyUI without a preview method
req = sm._prompt_request({"1": {}}, "cid")
check(req["extra_data"].get("preview_method") == "auto" and req["prompt"] == {"1": {}} and req["client_id"] == "cid",
      "every job asks ComfyUI for a live preview")

# Generate's own images ("via the instance"): copied to this PC, then removed from the instance at once,
# also when the main screen's automatic bringing-home is off
(VAST / "output" / "SMACLE_1_00001_.png").write_bytes(b"IMG" * 100)
sm.set_settings(auto_fetch=False, outputs_folder=str(HOME / "home-pictures"))
sm._tunnel["instance"] = "v"
sm._gen["ours"].append("p1")
def fake_comfy(path, payload=None, timeout=15, raw=False):
    if path.startswith("/history/"):
        return {"p1": {"outputs": {"8": {"images": [{"filename": "SMACLE_1_00001_.png", "subfolder": "", "type": "output"}]}}}}
    if path.startswith("/view"):
        return (VAST / "output" / "SMACLE_1_00001_.png").read_bytes()
    return {}
sm.comfy_request = fake_comfy
sm._collect("p1")
here = HOME / "home-pictures" / "Text2Img" / "SMACLE_1_00001_.png"
check(here.is_file() and here.stat().st_size == 300 and not (VAST / "output" / "SMACLE_1_00001_.png").exists(),
      "Generate's image is on this PC and removed from the instance, with automatic bringing-home off")

# 1.1.4: the same for Generate's own images: another picture with that name and size on this PC does not count as this one
(VAST / "output" / "SMACLE_1_00001_.png").write_bytes(b"NEW" * 100)
sm._gen["ours"].append("p1")
sm._collect("p1")
second = here.with_name("SMACLE_1_00001_ (2).png")
check(here.read_bytes() == b"IMG" * 100 and second.is_file() and second.read_bytes() == b"NEW" * 100
      and sm._gen["results"][-1]["path"].endswith("(2).png") and not (VAST / "output" / "SMACLE_1_00001_.png").exists(),
      "Generate, via the instance: another picture with the same name and size gets a free name, then goes there")

# 1.9.1: an image that arrives empty in Generate is not saved or removed, and the screen says so
(VAST / "output" / "SMACLE_E_00001_.png").write_bytes(b"E" * 50)


def fake_empty_comfy(path, payload=None, timeout=15, raw=False):
    if path.startswith("/history/"):
        return {"pe": {"outputs": {"8": {"images": [{"filename": "SMACLE_E_00001_.png", "subfolder": "", "type": "output"}]}}}}
    return b"" if path.startswith("/view") else {}


sm.comfy_request = fake_empty_comfy
sm._gen["ours"].append("pe")
sm._gen["error"] = None
_log = io.StringIO()
with contextlib.redirect_stdout(_log):
    sm._collect("pe")
check(sm._gen["error"] and "empty" in sm._gen["error"] and "arrived empty" in _log.getvalue()
      and (VAST / "output" / "SMACLE_E_00001_.png").exists()
      and not (HOME / "home-pictures" / "Text2Img" / "SMACLE_E_00001_.png").exists(),
      "1.9.1: an empty image in Generate is not saved or removed, and the screen says so")
(VAST / "output" / "SMACLE_E_00001_.png").unlink(missing_ok=True)
sm.comfy_request = fake_comfy
sm._gen["error"] = None

# 1.1.4 (review item A5): "deleted" is said only after a look that nothing is left
real_run = sm.run_remote


def delete_said(run):
    sm.run_remote = run
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            return sm.ui_delete_outputs("v"), None, log.getvalue()
    except sm.UiError as err:
        return None, str(err), log.getvalue()
    finally:
        sm.run_remote = real_run


(VAST / "output" / "x.png").write_bytes(b"X")
done, error, log = delete_said(lambda iid, cmd, timeout=None: (255, "ssh: connect to host h port 2: Connection refused"))
check(done is None and "not known" in error and "deleted on" not in log and (VAST / "output" / "x.png").exists(),
      "no answer over SSH: not called deleted (%r, %r)" % (done or error, log))
done, error, log = delete_said(lambda iid, cmd, timeout=None: real_run(iid, cmd.replace(" -delete", "")))
check(done is None and "1 generated file" in error and "deleted on" not in log, "a file that stays: said, with the number (%r)" % (done or error))
done, error, log = delete_said(lambda iid, cmd, timeout=None: (lambda r: (r[0], r[1] + "Have fun!\n"))(real_run(iid, cmd)))
check(done and "have been deleted" in done and "deleted on" in log and not (VAST / "output" / "x.png").exists(),
      "really gone: said so, also with a welcome text after the answer (%r)" % (done or error))

# 0.53.0: bringing home is not a setting any more; straight to this PC is the default; the folder is chosen in Generate
check(sm.fetch_settings() is True and sm.GEN_DEFAULTS["ws_save"] is True,
      "bringing home is always on, and images go straight to this PC by default")
new = HOME / "chosen folder"
msg = sm.ui_save_outputs_folder({"folder": str(new)})
check(new.is_dir() and sm.outputs_folder() == new, "a chosen save folder is created and used: %s" % msg)
try:
    sm.ui_save_outputs_folder({"folder": "relative/folder"}); refused = False
except sm.UiError:
    refused = True
sm.ui_save_outputs_folder({"folder": ""})
check(refused and sm.outputs_folder() == HOME / "Pictures" / "SMACLE",
      "a relative path is refused, and an empty one means the default folder again")

# 0.78.0 (the author, 29 November 2026): Stability Matrix's image-to-video tab asks for a CLIP Vision model with Wan
# (InferenceImageToVideoViewModel.cs 47 at 3e85ca6) and takes the list from ComfyUI's clip_vision folder on the
# instance, which SMACLE could not fill: no such type in the list, so a CLIP Vision file landed among the checkpoints.
import json
import struct

sm._head_size = lambda url, token="": (1260000000, None)
hf = sm.resolve_model("https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/blob/main/split_files/clip_vision/"
                      "clip_vision_h.safetensors")
check(hf["category"] == "ClipVision" and sm._remote_path(hf) == "%s/models/clip_vision/clip_vision_h.safetensors" % VAST,
      "a CLIP Vision link gets the type CLIP Vision and goes to ComfyUI's models/clip_vision: %s" % hf["category"])
check(sm.resolve_model("https://huggingface.co/x/y/blob/main/split_files/clip_vision/open_clip_h.safetensors")["category"]
      == "ClipVision", "also when only the folder in the link says clip_vision")
(VAST / "models" / "clip_vision").mkdir(parents=True)
head = json.dumps({"text_model.encoder.layers.0.mlp.fc1.weight": {"dtype": "F16", "shape": [1], "data_offsets": [0, 2]},
                   "vision_model.encoder.layers.0.mlp.fc1.weight": {"dtype": "F16", "shape": [1],
                                                                    "data_offsets": [0, 2]}}).encode()
(VAST / "models" / "clip_vision" / "full_clip.safetensors").write_bytes(struct.pack("<Q", len(head)) + head + b"\0\0")
cv = {"id": "cv", "category": "ClipVision", "filename": "full_clip.safetensors"}
sm.set_settings(models=[dict(cv, source="web", url="https://e.example/full_clip.safetensors", name="full_clip")])
check(sm.place_model(cv, "v") is None and (VAST / "models" / "clip_vision" / "full_clip.safetensors").is_file()
      and sm._models()[0]["category"] == "ClipVision",
      "a model listed as CLIP Vision is never moved, also when its header has a text encoder's names in it")
check(("ClipVision", "full_clip.safetensors") in [(f["category"], f["filename"]) for f in
                                                  sm.ui_models_inventory({"id": "v"})["known"]],
      "a file in models/clip_vision on the instance counts as CLIP Vision")
finish()
