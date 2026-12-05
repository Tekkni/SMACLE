"""ComfyUI-GGUF as an opt-in (0.85.0): installed on the instance only when switched on, always one commit, and then
SMACLE Generate lists .gguf text encoders and loads them with "CLIPLoader (GGUF)". The install part of the script for
the instance runs here for real in a local bash, against a local git repository instead of GitHub."""
import os
import subprocess
import tempfile
from pathlib import Path

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()
PIN = sm.GGUF_COMMIT

# 1. Off by default; switched on and off from the main screen
check(sm.gguf_wanted() is False and "GG=0;" in sm.vast_prepare_script(), "ComfyUI-GGUF is off unless switched on")
sm.ui_save_gguf({"enabled": True})
script = sm.vast_prepare_script()
check(sm.gguf_wanted() and "GG=1; GG_SHA=%s" % sm.GGUF_COMMIT in script and sm.GGUF_URL in script
      and "custom_nodes/ComfyUI-GGUF/requirements.txt" in script and sm.nodes_wanted(),
      "switched on: the script fetches ComfyUI-GGUF at SMACLE's commit and installs its requirements")
check(len(sm.GGUF_COMMIT) == 40 and sm.GGUF_URL == "https://github.com/city96/ComfyUI-GGUF", "pinned to one full commit")
check('id="gguf-on"' in sm.UI_PAGE and "act('gguf'" in sm.UI_PAGE and "state.gguf" in sm.UI_PAGE and "gguf" in sm.UI_ACTIONS
      and "ComfyUI itself cannot read .gguf files" in sm.UI_PAGE, "the main screen has the tick box, with what it does")


# 2. The install part, for real: a local repository with two commits plays GitHub
def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


work = Path(tempfile.mkdtemp())
origin = work / "origin"
origin.mkdir()
git("init", "-q", cwd=origin)
git("config", "user.email", "t@t", cwd=origin)
git("config", "user.name", "t", cwd=origin)
(origin / "requirements.txt").write_text("gguf>=0.13.0\n")
git("add", "-A", cwd=origin)
git("commit", "-q", "-m", "one", cwd=origin)
first = git("rev-parse", "HEAD", cwd=origin)
(origin / "nodes.py").write_text("# two\n")
git("add", "-A", cwd=origin)
git("commit", "-q", "-m", "two", cwd=origin)
second = git("rev-parse", "HEAD", cwd=origin)
git("config", "uploadpack.allowReachableSHA1InWant", "true", cwd=origin)
comfy = work / "ComfyUI"
(comfy / "custom_nodes").mkdir(parents=True)
sm.GGUF_LOG = str(work / "smacle-gguf.log")    # /workspace exists on the instance, not on a test machine


def install_part(commit):
    """The ComfyUI-GGUF lines of the script, with uv (only on the instance) left out."""
    sm.GGUF_URL, sm.GGUF_COMMIT = "file://%s" % origin, commit
    lines = sm.vast_prepare_script().splitlines()
    part = lines[[i for i, l in enumerate(lines) if l.startswith("GG=")][0]:lines.index('ATTN_FLAG=""')]
    body = "\n".join(part).replace('/usr/local/bin/uv pip install -q --python "$P" -r', "true")
    run = subprocess.run(["bash", "-c", 'C=%s; P=python3; R4L_NEW=0\n%s\necho "NEW=$R4L_NEW"' % (comfy, body)],
                         capture_output=True, text=True, timeout=60)
    return run.stdout


node = comfy / "custom_nodes" / "ComfyUI-GGUF"
out = install_part(first)
check("GGUFINSTALLED" in out and "NEW=1" in out and git("rev-parse", "HEAD", cwd=node) == first,
      "missing: fetched at exactly SMACLE's commit, and ComfyUI restarts once to load it: %r" % out)
out = install_part(first)
check("GGUF" not in out.replace("NEW=", "") and "NEW=0" in out, "already there at that commit: nothing happens")
out = install_part(second)
check("GGUFSWITCHED" in out and git("rev-parse", "HEAD", cwd=node) == second,
      "a new pin in a later SMACLE moves an existing copy to it")
os.system("rm -rf %s" % node)
out = install_part("f" * 40)
check("GGUFFAILED" in out and not node.exists(), "a commit that cannot be fetched leaves nothing behind")
said = []
import builtins
orig = builtins.print
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    sm._vast_prepare_report("7", "GGUFINSTALLED\nGGUFFAILED\n")
finally:
    builtins.print = orig
check(any("ComfyUI-GGUF installed on instance 7" in s for s in said)
      and any("could not be installed" in s and sm.GGUF_LOG in s for s in said), "the log says what happened")

# 3. SMACLE Generate: .gguf text encoders appear (only with the pack) and are loaded with its loader
lists = {"CheckpointLoaderSimple": {"input": {"required": {"ckpt_name": [["anima.safetensors"]]}}},
         "KSampler": {"input": {"required": {"sampler_name": [["er_sde"]], "scheduler": [["normal"]]}}},
         "CLIPLoader": {"input": {"required": {"clip_name": [["qwen_3_06b_base.safetensors"]],
                                               "type": [["stable_diffusion", "cosmos"]]}}}}
gguf = {"CLIPLoaderGGUF": {"input": {"required": {"clip_name": [["qwen_3_06b_base.safetensors",
                                                                  "Qwen3-0.6B-heretic-Genesis-F16.gguf"]],
                                                  "type": [["stable_diffusion", "cosmos"]]}}}}


def options(with_pack):
    have = dict(lists, **(gguf if with_pack else {}))
    sm.comfy_request = lambda path, *a, **k: [] if path == "/embeddings" else {k: v for k, v in have.items()
                                                                               if path == "/object_info/" + k}
    return sm.ui_gen_options()


check(options(False)["text_encoders"] == ["qwen_3_06b_base.safetensors"], "without ComfyUI-GGUF: no .gguf in the list")
check(options(True)["text_encoders"] == ["qwen_3_06b_base.safetensors", "Qwen3-0.6B-heretic-Genesis-F16.gguf"],
      "with it: the .gguf text encoders are added, each once")
o = dict(sm.GEN_DEFAULTS, model="anima.safetensors", positive="a cat", negative="", text_encoder="Qwen3-0.6B-heretic-Genesis-F16.gguf",
         te_type="cosmos", sampler="er_sde", scheduler="normal")
g = sm.build_graph(o, 1, "p")
check(g["11"] == {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": "Qwen3-0.6B-heretic-Genesis-F16.gguf", "type": "cosmos"}},
      "a .gguf text encoder is loaded with CLIPLoaderGGUF, with the same type")
check(sm.build_graph(dict(o, text_encoder="qwen_3_06b_base.safetensors"), 1, "p")["11"]["class_type"] == "CLIPLoader",
      "any other text encoder with ComfyUI's own CLIPLoader, as before")
back = sm._graph_settings(g)
check(back["text_encoder"] == "Qwen3-0.6B-heretic-Genesis-F16.gguf" and back["te_type"] == "cosmos"
      and not any("CLIPLoaderGGUF" in n for n in back.get("notes", [])),
      "Settings from an image reads such a workflow back, without calling the loader unknown")

# 4. A text encoder from Hugging Face lands in text_encoders by its name (a .gguf is never sorted afterwards)
sm._head_size = lambda url, token="": (1198182944, None)
e = sm.resolve_model("https://huggingface.co/burningfeet/Qwen3-Uncensored-TextEncoders/resolve/main/Qwen3-0.6B-heretic-Genesis-F16.gguf")
check(e["category"] == "TextEncoders" and e["filename"] == "Qwen3-0.6B-heretic-Genesis-F16.gguf" and e["source"] == "hf",
      "a Qwen3 .gguf from Hugging Face is taken for a text encoder: %r" % e["category"])
e = sm.resolve_model("https://huggingface.co/x/y/resolve/main/flux1-dev-Q8_0.gguf")
check(e["category"] == "StableDiffusion", "other files are guessed as before")

# 5. 0.86.0 (the author): look for a newer ComfyUI-GGUF, use it only on purpose, and go back (as with RES4LYF)
sm.GGUF_COMMIT = PIN
sm.save_settings({"gguf": True})
check(sm.gguf_commit() == PIN, "SMACLE's own pin is used unless the user chose otherwise")
try:
    sm.ui_gguf_use({"newest": True}); refused = False
except sm.UiError:
    refused = True
check(refused and sm.gguf_commit() == PIN, "the newest can only be chosen after GitHub named it")
sm._github_newest = lambda api, label: ("b" * 40, "2026-12-01", "A newer one")
r = sm.ui_gguf_latest()
check(r["latest"] == "b" * 40 and r["pinned"] == PIN and r["using"] == PIN and r["page"].endswith("/commits/main"),
      "GitHub's newest is only shown: nothing changes by looking")
sm.ui_gguf_use({"newest": True})
check(sm.gguf_commit() == "b" * 40 and "GG_SHA=" + "b" * 40 in sm.vast_prepare_script(),
      "after choosing, the newest commit goes into the script for the instance")
sm.ui_gguf_use({"newest": False})
check(sm.gguf_commit() == PIN, "going back to SMACLE's version works")
sm.save_settings({"gguf_commit": "x; rm -rf /"})
check(sm.gguf_commit() == PIN, "anything but a plain commit id in the settings is ignored")
check("ggufLatest()" in sm.UI_PAGE and 'id="gguf-latest"' in sm.UI_PAGE and "gguf-latest" in sm.UI_ACTIONS
      and "gguf-use" in sm.UI_ACTIONS and sm.GGUF_API.endswith("/city96/ComfyUI-GGUF/commits/main"),
      "the main screen has the button, next to the tick box")

# 0.89.1 (the author pasted three links in one go and got "URL can't contain control characters"): each is added
sm.set_settings(models=[])
three = ("https://huggingface.co/x/y/resolve/main/split_files/diffusion_models/anima-base-v1.0.safetensors "
         "https://huggingface.co/x/y/resolve/main/split_files/text_encoders/qwen_3_06b_base.safetensors\n"
         "https://huggingface.co/x/y/resolve/main/split_files/vae/qwen_image_vae.safetensors")
said = sm.ui_models_add({"link": three})
names = [m["filename"] for m in sm.load_settings()["models"]]
check(names == ["anima-base-v1.0.safetensors", "qwen_3_06b_base.safetensors", "qwen_image_vae.safetensors"]
      and not any(" " in m["url"] for m in sm.load_settings()["models"]) and said.count("Added:") == 3,
      "three links pasted at once, with a space and a new line between them: three models, each with its own link: %r" % names)
check({m["filename"]: m["category"] for m in sm.load_settings()["models"]}
      == {"anima-base-v1.0.safetensors": "StableDiffusion", "qwen_3_06b_base.safetensors": "TextEncoders",
          "qwen_image_vae.safetensors": "VAE"}, "and each lands in the folder its link names")
try:
    sm.ui_models_add({"link": " ".join(["https://huggingface.co/x/y/resolve/main/m%d.safetensors" % i for i in range(21)])})
    too_many = False
except sm.UiError:
    too_many = True
check(too_many, "more than 20 links at once: refused")

# 0.89.2 (the author: qwen_3_06b_base twice in the list): the same Hugging Face file through another form of its link
sm.set_settings(models=[])
b = "https://huggingface.co/circlestone-labs/Anima/resolve/main/split_files/text_encoders/qwen_3_06b_base.safetensors"
first = sm.ui_models_add({"link": b + "?download=true"})
again = [sm.ui_models_add({"link": l}) for l in (b, b.replace("/resolve/", "/blob/"))]
check(len(sm.load_settings()["models"]) == 1 and all("already in your list" in x for x in again),
      "with ?download=true, without, or as a /blob/ page link: one model, the others are told it is already there")
sm.set_settings(models=[{"id": "a", "source": "hf", "url": b + "?download=true", "filename": "q.safetensors", "selected": False},
                        {"id": "b", "source": "hf", "url": b, "filename": "q.safetensors", "selected": True}])
sm._drop_twins()
left = sm.load_settings()["models"]
check(len(left) == 1 and left[0]["id"] == "a" and left[0].get("selected"),
      "a list that already has both is cleaned up at start: one stays, the tick kept")
check(sm._same_download({"source": "web", "url": "https://example.com/a.safetensors?x=1"})
      != sm._same_download({"source": "web", "url": "https://example.com/a.safetensors?x=2"}),
      "other websites keep their whole link: there a query can name another file")
finish()
