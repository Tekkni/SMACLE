"""Model and image folders per instance kind (since 0.49.0). The instance is a temporary folder here: its
commands run in a local bash, with Vast.ai's /workspace/ComfyUI and Stability Matrix's Data folder moved
into that temporary folder."""
import hashlib
import json
import subprocess

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
VAST = HOME / "workspace" / "ComfyUI"
SMD = HOME / "workspace" / "StabilityMatrix" / "Data"
sm.VAST_COMFY_DIR = str(VAST)
sm.MODELS_ROOT, sm.SM_DATA = str(SMD / "Models"), str(SMD)
sm.FETCH_DIRS = {"Text2Img": str(SMD / "Images" / "Text2Img")}
sm._kinds.update({"v": "vast", "s": "sm"})


def local(iid, cmd, timeout=None):
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


sm.run_remote = local
lora = {"id": "a", "category": "Lora", "filename": "x.safetensors"}
check(sm._remote_path(lora, "v") == "%s/models/loras/x.safetensors" % VAST, "vast: a LoRA goes to ComfyUI's models/loras")
check(sm._remote_path(lora, "s") == "%s/Models/Lora/x.safetensors" % SMD, "SM image: unchanged (Models/Lora)")
expected = {"StableDiffusion": "checkpoints", "Lora": "loras", "LyCORIS": "loras", "Embeddings": "embeddings",
            "VAE": "vae", "ESRGAN": "upscale_models", "ControlNet": "controlnet", "TextEncoders": "text_encoders",
            "DiffusionModels": "diffusion_models"}
check(all(sm.model_folder(c, "v") == f for c, f in expected.items()) and set(expected) == set(sm.MODEL_CATEGORIES),
      "vast: every category has ComfyUI's folder name")
check(sm._remote_path({"category": "../x", "filename": "../../y.pt"}, "v").startswith(str(VAST) + "/models/")
      and ".." not in sm._remote_path({"category": "../x", "filename": "../../y.pt"}, "v"),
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
code, out = local("v", sm._outputs_count_cmd("v"))
check(out.split()[0] == "2", "vast: two generated files counted in output and temp: %r" % out.strip())
subprocess.run(["touch", "-d", "1 minute ago", str(VAST / "output" / "img_00001_.png")])
sm.set_settings(outputs_folder=str(HOME / "home-pictures"))
count, size, problems = sm.fetch_outputs("v", command_for=lambda cmd: ["bash", "-c", cmd])
home = HOME / "home-pictures" / "Text2Img" / "img_00001_.png"
check(count == 1 and home.is_file() and home.stat().st_size == 2000 and not (VAST / "output" / "img_00001_.png").exists(),
      "vast: image brought home into Text2Img and removed on the instance")
local("v", sm._outputs_delete_cmd("v"))
check(not (VAST / "temp" / "preview.png").exists() and (VAST / "output" / "_output_images_will_be_put_here").exists(),
      "vast: delete empties output and temp, keeps ComfyUI's marker file")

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
finish()
