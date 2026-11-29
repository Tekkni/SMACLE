#!/usr/bin/env python3
"""
SMACLE for Stability Matrix - experiment (separate from SMACLE itself). TEMPORARY.
Copyright (C) 2026 TheTekknician. Licensed under the GNU Affero General Public License v3 (see LICENSE).

Since 0.11.0 (with SMACLE 0.54.0) the work itself is done by SMACLE's package mode (python smacle.py
--port <port>), which a real Stability Matrix package can start directly, without swapping main.py and without
writing anything into Stability Matrix's Models folder. What is left here is only what such a package would
not need: running from a swapped main.py, the stand-in files of the mirror and the Anima links (both are
workarounds for lists that Stability Matrix fills from local folders only). This file goes once Stability
Matrix can start SMACLE as a package.

Lets Stability Matrix's Inference use ComfyUI on your Vast.ai instance, without any change to
Stability Matrix. The trick: in a ComfyUI package installed in Stability Matrix, ComfyUI's own
main.py is set aside and a small stand-in main.py starts this script instead. Stability Matrix
then "launches ComfyUI" as usual, and this script:
  1. finds your running Vast.ai instance (with SMACLE's API key and SSH key),
  2. starts ComfyUI there if needed (the same way SMACLE does),
  3. opens a private SSH tunnel from this PC to it, on the port Stability Matrix expects,
  4. prints the line ComfyUI prints when it is ready, so Stability Matrix connects Inference.
Stopping the package in Stability Matrix closes the tunnel (ComfyUI keeps running on the instance).

Mirror (0.2.0, LoRAs and embeddings since 0.4.0): Stability Matrix fills its VAE list and the
<lora:...> / <embedding:...> suggestions in the prompt only from its own local models folders, and
checks custom nodes only in the local package's custom_nodes folder. So at every launch this script
puts stand-ins there for what the instance has: an empty file per VAE, LoRA and embedding (Stability Matrix only sends
the name; ComfyUI on the instance uses its own real file) and per custom node a folder with only
.git/config (the same git address). It keeps a list of what it made (.smacle_mirror.json in the
package folder) and only ever removes those: empty stand-in files and folders it made itself.

Diffusion models (0.9.0): the mirror also makes stand-ins in Data\\Models\\DiffusionModels for what UNETLoader
offers on the instance. Without them the chosen Anima model in Inference went blank every time the Inference
page was shown again (Stability Matrix rebuilds that list from local files first). Since 0.9.1 the same for
text encoders (Data\\Models\\TextEncoders) and upscalers (Data\\Models\\ESRGAN).

Anima (0.3.0): Stability Matrix's Anima workflow loads the model with UNETLoader, which only looks in
ComfyUI's diffusion_models folder. Anima checkpoints SMACLE knows (base model "Anima..." from your model list or
an earlier look-up) that sit in checkpoints get a symbolic link there on the instance: same file, no extra disk
space.

Log (0.5.0): ComfyUI's log on the instance is shown live in Stability Matrix's console for this
package, as with a local ComfyUI.

Clean-up (0.6.0, temp only since 0.8.0): Stability Matrix fetches each image over the tunnel as soon as it
is done and keeps its own copy, but leaves the original on the instance, in ComfyUI's temp folder (Inference
ends its workflow with a PreviewImage node). Every minute, files there older than a minute are deleted (3 minutes
until SMACLE 0.68.1), never while ComfyUI is still working on a job
(requirement 2: images end up on your PC, not on the instance). ComfyUI's output folders are left alone.

Instance (0.12.0): Vast.ai's ComfyUI template only (port 18188, its own log and folders), as SMACLE since 0.65.0.
The Stability Matrix image with an SSH server is no longer supported. The embeddings and custom nodes of the
mirror are now read from ComfyUI's own folders there (until 0.11.2 they were looked for only in Stability
Matrix's folders, which Vast.ai's template does not have; read in the source, not noticed on a real instance).

Maker's notes (0.7.0): when ComfyUI on the instance loads a model for the first time this session, the
maker's notes from its Civitai page (the lines about settings, and what the example images used) are shown
in the console as [SMACLE] lines. Read only: nothing is filled in and the prompt is never touched.
Needs SMACLE to know the model's Civitai page (model list, or "Identify via Civitai" in SMACLE Generate).

It uses SMACLE's own code: smacle.py in this folder. Standard library only.
This is a stand-in for the real SMACLE package for Stability Matrix (C#), to learn what works.
"""
import importlib.util
import json
import re
import threading
import urllib.request
import sys
from pathlib import Path

VERSION = "0.16.1"
HERE = Path(__file__).resolve().parent


def _version_key(path):
    return tuple(int(n) for n in re.findall(r"\d+", path.stem.split("_v")[-1]))


def load_smacle():
    """SMACLE itself (smacle.py next to this file), as a module; its main() does not run."""
    path = HERE / "smacle.py"
    if not path.is_file():
        sys.exit("SMACLE for Stability Matrix: smacle.py was not found in %s." % HERE)
    spec = importlib.util.spec_from_file_location("smacle", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MIRROR_MARK = ".smacle-mirror"      # in every custom node stand-in folder


def package_folder():
    """The ComfyUI package folder in Stability Matrix that runs us (its main.py is our stand-in)."""
    for folder in [Path.cwd()] + list(HERE.glob("sm/Data/Packages/*")):
        if (folder / "main_comfyui.py").is_file():
            return folder.resolve()
    return None


def _safe(base, relative):
    """base/relative, only when it stays inside base (no '..', no absolute paths)."""
    target = (base / relative).resolve()
    return target if base.resolve() in target.parents else None


def node_options(port, node, field):
    """The choices ComfyUI on the instance offers for one input of a node, asked through the tunnel."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open("http://127.0.0.1:%d/object_info/%s" % (port, node), timeout=30) as resp:
        spec = json.loads(resp.read())[node]["input"]["required"][field]
    return spec[0] if isinstance(spec[0], list) else spec[1].get("options", [])


def anima_link_script(sm, instance_id, names):
    """Shell script: for each checkpoint name, a symbolic link in the diffusion-model folder on Vast.ai's template
    (models/checkpoints -> models/diffusion_models)."""
    root = sm.MODELS_ROOT
    source = "%s/%s" % (root, sm.model_folder("StableDiffusion"))
    target = "%s/%s" % (root, sm.model_folder("DiffusionModels"))
    q = sm.shlex.quote
    return "".join('s=%s/%s; t=%s/%s; [ -f "$s" ] && [ ! -e "$t" ] && mkdir -p "$(dirname "$t")" && ln -s "$s" "$t" '
                   '&& echo LINKED %s; ' % (q(source), q(c), q(target), q(c), q(c)) for c in names) + "true"


def link_anima_checkpoints(sm, instance_id, port, quiet=False):
    """Anima checkpoints in StableDiffusion: a symbolic link in DiffusionModels, for UNETLoader. Returns the new links."""
    try:
        checkpoints = node_options(port, "CheckpointLoaderSimple", "ckpt_name")
        unets = set(node_options(port, "UNETLoader", "unet_name"))
    except Exception as err:
        if not quiet:
            print("Anima: could not ask ComfyUI for its model lists (%s)." % err, flush=True)
        return []
    known = sm.known_checkpoints()
    wanted = [c for c in checkpoints if c not in unets and ".." not in c
              and str((known.get(c) or {}).get("base") or "").lower().startswith("anima")]
    if not wanted:
        return []
    code, out = sm.run_remote(instance_id, anima_link_script(sm, instance_id, wanted), timeout=60)
    linked = [line[7:] for line in out.splitlines() if line.startswith("LINKED ")]
    if linked:
        print("Anima: %d checkpoint(s) also offered to UNETLoader (for Stability Matrix's Anima workflow): %s"
              % (len(linked), ", ".join(linked)), flush=True)
    return linked


# 0.13.0: a checkpoint file that holds only the diffusion model (no VAE and no text encoder inside, as Anima's do)
# cannot be loaded by CheckpointLoaderSimple anyway, so offering it to UNETLoader as well is always right. This is
# decided on the instance from the file's own header, so it needs nothing that SMACLE knows (its model list), and it
# also catches files that arrive while Stability Matrix is running: it is looked at again every minute.
DIFFUSION_ONLY_PY = r"""
import json, os, struct, sys
dst, least = sys.argv[1], int(sys.argv[2])
FULL = ("first_stage_model.", "conditioner.", "cond_stage_model.", "text_encoders.")
ALSO = ("vae.", "clip_l.", "clip_g.", "t5xxl.")
LORA = ("lora_down", "lora_up", "lora_A", "lora_B", "lora_unet_", "lora_te")
for src in sys.argv[3:]:
  for root, _dirs, files in os.walk(src, followlinks=True):
    for name in files:
        path = os.path.join(root, name)
        rel = os.path.relpath(path, src)
        target = os.path.join(dst, rel)
        if not name.lower().endswith(".safetensors"):
            continue
        if os.path.islink(target) and not os.path.exists(target):
            os.remove(target)                     # a link to a file that is gone: made again below when it fits
            print("SKIP %s|an old link in diffusion_models pointed nowhere; it was removed" % rel)
        if os.path.lexists(target):
            if not os.path.samefile(path, target):
                print("SKIP %s|diffusion_models already has another file with this name" % rel)
            continue
        if os.path.getsize(path) < least:
            print("SKIP %s|smaller than %d MB (%d MB)" % (rel, least // 1048576, os.path.getsize(path) // 1048576))
            continue
        try:
            with open(path, "rb") as f:
                n = struct.unpack("<Q", f.read(8))[0]
                keys = [k for k in json.loads(f.read(min(n, 100000000))) if k != "__metadata__"]
        except Exception as err:
            print("SKIP %s|its header could not be read (%s)" % (rel, type(err).__name__))
            continue
        holds = [what for what, found in (
            ("a VAE", any(p in k for k in keys for p in FULL[:1]) or any(k.startswith("vae.") for k in keys)),
            ("a text encoder", any(p in k for k in keys for p in FULL[1:]) or any(k.startswith(ALSO[1:]) for k in keys)),
            ("LoRA weights", any(p in k for k in keys for p in LORA))) if found]
        if not keys or holds:
            prefixes = sorted({k.split(".", 1)[0] for k in keys})[:8]
            print("SKIP %s|it holds its own %s; top-level names: %s" % (rel, " and ".join(h.replace("a ", "") for h in holds) or "nothing", ", ".join(prefixes)))
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        os.symlink(path, target)
        print("LINKED " + rel)
"""
DIFFUSION_ONLY_LEAST = 500 * 1024 * 1024      # smaller files are something else (a LoRA, an embedding, a broken file)


def comfy_folders(port, kind):
    """Every folder ComfyUI itself searches for one kind of model (its own and those from extra_model_paths.yaml),
    asked through the tunnel: GET /internal/folder_paths (api_server/routes/internal/internal_routes.py,
    get_folder_paths: folder_names_and_paths[key][0], the list of folders). Seen on 22 November 2026: ComfyUI
    loaded a checkpoint that was not in /workspace/ComfyUI/models/checkpoints. [] when ComfyUI does not say."""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open("http://127.0.0.1:%d/internal/folder_paths" % port, timeout=15) as resp:
            found = json.loads(resp.read()).get(kind) or []
    except Exception:
        return []
    return [f for f in found if isinstance(f, str) and f.startswith("/")] if isinstance(found, list) else []


def diffusion_only_script(sm, least=DIFFUSION_ONLY_LEAST, sources=None):
    root = sm.MODELS_ROOT
    q = sm.shlex.quote
    sources = sources or ["%s/%s" % (root, sm.model_folder("StableDiffusion"))]
    return ('for p in python3 %s; do command -v "$p" >/dev/null 2>&1 && break; done; "$p" -c %s %s %d %s'
            % (q(sm.COMFY_PYTHON), q(DIFFUSION_ONLY_PY), q("%s/%s" % (root, sm.model_folder("DiffusionModels"))), least,
               " ".join(q(f) for f in sources)))


_told = set()                                 # each "left as a checkpoint" is said once per launch


def link_diffusion_only(sm, instance_id, port=None):
    """Link every diffusion-only checkpoint into diffusion_models (see DIFFUSION_ONLY_PY). Returns the names linked."""
    try:
        sources = comfy_folders(port, "checkpoints") if port else []
        if sources and tuple(sources) not in _told:
            _told.add(tuple(sources))
            print("Diffusion models: ComfyUI looks for checkpoints in: %s" % ", ".join(sources), flush=True)
        code, out = sm.run_remote(instance_id, diffusion_only_script(sm, sources=sources), timeout=120)
    except (Exception, SystemExit):
        return []
    linked = [line[7:] for line in out.splitlines() if line.startswith("LINKED ")]
    for line in out.splitlines():
        if line.startswith("SKIP ") and line[5:] not in _told:
            _told.add(line[5:])
            name, _, why = line[5:].partition("|")
            print("Diffusion models: %s: %s." % (name, why) if not why.startswith("it holds its own") else
                  "Diffusion models: %s is a complete checkpoint, no link needed (%s)." % (name, why), flush=True)
    if code != 0 and not linked:
        print("Diffusion models: the look on the instance did not work (%s)." % (out.strip()[-200:] or "code %s" % code),
              flush=True)
    if linked:
        print("Diffusion models: %d checkpoint(s) without VAE or text encoder also offered to UNETLoader (for "
              "Stability Matrix's Anima workflow and the like): %s" % (len(linked), ", ".join(linked)), flush=True)
    return linked


def keep_linking(sm, instance_id, port, every=60, package=None, mirror_off=False):
    """In the background, while Stability Matrix runs: new diffusion-only checkpoints get their link too, and since
    0.15.0 also Anima checkpoints SMACLE has just identified (SMACLE 0.69.0 looks up unknown checkpoints by itself);
    when a link was made, the mirror follows, so Stability Matrix sees the model without a new launch."""
    told = set()
    while True:
        sm.time.sleep(every)
        try:
            new = (link_diffusion_only(sm, instance_id, port) or []) + \
                  (link_anima_checkpoints(sm, instance_id, port, quiet=True) or [])
            if new and package is not None and not mirror_off:
                mirror(sm, instance_id, port, package, quiet=True)
                print("Mirror: updated for the new link(s); Stability Matrix shows them the next time its model "
                      "lists are refreshed.", flush=True)
            elif package is not None and not mirror_off:
                refresh_sidecars(sm, instance_id, package)    # a model identified after the start gets its file now
        except (Exception, SystemExit) as err:            # instance busy or unreachable: next minute
            said = "%s" % err
            if said not in told:                          # each kind of problem once, so it is seen but not repeated
                told.add(said)
                print("Links: the minute look did not get through (%s); trying again every minute." % said, flush=True)


def remote_vaes(port):
    """The VAE names ComfyUI on the instance accepts, asked through the tunnel."""
    names = node_options(port, "VAELoader", "vae_name")
    # ComfyUI also lists built-in choices without a file (pixel_space, taesd, ...): only real files
    return [n for n in names if "." in n.rsplit("/", 1)[-1]]


def remote_embeddings(sm, instance_id):
    """Embedding files on the instance (ComfyUI's /embeddings gives names without extension)."""
    script = ('cd %s/%s 2>/dev/null && find . -type f \\( -iname "*.safetensors" -o -iname "*.pt" '
              '-o -iname "*.bin" -o -iname "*.pth" \\) -printf "EMB %%P\\n"; true'
              % (sm.MODELS_ROOT, sm.model_folder("Embeddings")))
    code, out = sm.run_remote(instance_id, script, timeout=60)
    if code != 0:
        raise RuntimeError(out.strip()[-200:] or "ssh exit code %s" % code)
    return [line[4:].strip() for line in out.splitlines() if line.startswith("EMB ")]


def remote_custom_nodes(sm, instance_id):
    """(folder name, git address) for each custom node of ComfyUI on the instance."""
    script = ('for d in %s/custom_nodes/*/; do [ -d "$d" ] || continue; n=$(basename "$d"); '
              'u=$(sed -n "s/^[[:space:]]*url[[:space:]]*=[[:space:]]*//p" "$d.git/config" 2>/dev/null | head -n1); '
              'echo "NODE $n|$u"; done; true' % sm.COMFY_DIR)
    code, out = sm.run_remote(instance_id, script, timeout=60)
    found = []
    for line in out.splitlines():
        if line.startswith("NODE "):
            name, _, url = line[5:].partition("|")
            if name and not name.startswith(".") and name != "__pycache__":
                found.append((name.strip(), url.strip()))
    return found


MODEL_SUFFIXES = (".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf", ".sft")


def _empty_models(folder):
    """Model files of 0 bytes in folder (relative names). A real model is never empty, so these are stand-ins: also
    ones the record forgot (seen on 22 November 2026: two empty Anima files from 18 November, unknown to the record,
    made Stability Matrix offer models the instance no longer had)."""
    if not folder.is_dir():
        return set()
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*")
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in MODEL_SUFFIXES and p.stat().st_size == 0}


def _mirror_files(folder, made_before, names):
    """Empty stand-in files in folder for names; returns the stand-ins made by us that exist now.
    Ours that are gone from the instance are removed, only while still empty; real files are never touched. Empty model
    files the record does not know are treated as ours too (0.13.4)."""
    made_before = set(made_before) | _empty_models(folder)
    made = set(made_before)
    for rel in sorted(made_before - set(names)):
        target = _safe(folder, rel)
        if target and target.is_file() and target.stat().st_size == 0:
            target.unlink()
        made.discard(rel)
    for rel in names:
        target = _safe(folder, rel)
        if target and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"")
            made.add(rel)
    return made


# The git address of a custom node comes from the instance (a stranger's machine) and is written into a .git/config
# on this PC, where Stability Matrix may read it or run git: only a plain https address is copied (0.14.1).
GIT_URL_OK = re.compile(r"https://[A-Za-z0-9.-]+(?::[0-9]{1,5})?(?:/[A-Za-z0-9._~%+-]+)*/?")


NO_MIRROR = "--smacle-no-mirror"     # launch argument (Extra Launch Arguments in Stability Matrix): no stand-ins


# Model information next to the stand-ins (0.16.0). Stability Matrix's Inference decides a model's family ("Auto") from
# the `<name>.cm-info.json` next to the model file first, and only without it from the file name, where an Anima file
# must have "anima" as a word of its own: "AnimaIka_v51" is taken for a plain checkpoint, gets no clip type, and
# Generate says "No Clip Type Selected" (SOURCE_REFERENCES 39-41, Stability Matrix 2.17.0 at d497418). So for every
# stand-in in DiffusionModels whose base model SMACLE knows (from your list or from its look-up at Civitai), the
# mirror writes that file with the base model, the names and the SHA256. Only files the mirror made itself are ever
# rewritten or removed; a .cm-info.json that was already there is left alone. Hashes and Tags are always present:
# Inference reads `Hashes.SHA256` and the Checkpoint Manager `Tags` without checking for null.
SIDECAR = ".cm-info.json"


def _sidecar_info(sm, instance_id, name):
    """The .cm-info.json contents for a diffusion model on the instance, or None when SMACLE does not know it."""
    known = (sm.known_checkpoints().get(name) or {})
    base = known.get("base")
    if not base:
        return None
    ids = re.search(r"/models/(\d+)\?modelVersionId=(\d+)", known.get("page") or "")
    model_name, _, version_name = (known.get("name") or name).rpartition(" - ")
    sha = None
    for m in sm._models():
        if m.get("filename") == name and m.get("sha256"):
            sha = m["sha256"]
    if not sha:
        for path, (digest, _size) in sm._fingerprints(instance_id).items():
            if path.rsplit("/", 1)[-1] == name.rsplit("/", 1)[-1] and ("/checkpoints/" in path or "/diffusion_models/" in path):
                sha = digest
    return {"ModelId": int(ids.group(1)) if ids else None, "ModelName": model_name or version_name,
            "ModelDescription": "", "Nsfw": False, "Tags": [], "ModelType": "Checkpoint",
            "VersionId": int(ids.group(2)) if ids else None, "VersionName": version_name if model_name else "",
            "BaseModel": base, "ImportedAt": "2026-01-01T00:00:00+00:00",
            "Hashes": {"SHA256": sha.upper() if sha else None}, "TrainedWords": [],
            "SourceUrl": known.get("page") or None}


def _sidecars(sm, instance_id, folder, stand_ins, made_before, off=False):
    """Write (or refresh) our .cm-info.json next to each stand-in in folder whose base model is known; remove ours whose
    stand-in is gone. Returns the names (relative, without the suffix) of the files ours now."""
    made = set()
    for rel in sorted(made_before | stand_ins):
        target = _safe(folder, rel.rsplit(".", 1)[0] + SIDECAR) if "." in rel.rsplit("/", 1)[-1] else None
        if target is None:
            continue
        info = None if off or rel not in stand_ins else _sidecar_info(sm, instance_id, rel)
        ours = rel in made_before
        if info is None:
            if ours and target.is_file():
                target.unlink()
            continue
        if target.exists() and not ours:
            continue                                    # someone else's: never touched
        text = json.dumps(info, indent=2)
        try:
            if not target.is_file() or target.read_text(encoding="utf-8") != text:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
                if not ours:
                    print("Mirror: model information for %s written (base model %s), so Inference's \"Auto\" picks "
                          "the right workflow." % (rel, info["BaseModel"]), flush=True)
            made.add(rel)
        except OSError:
            continue
    return made


def refresh_sidecars(sm, instance_id, package):
    """Only the model information files, from the mirror's own record (no question to the instance)."""
    record_file = package / ".smacle_mirror.json"
    try:
        record = json.loads(record_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    data = package.parent.parent / "Models"
    made = sorted(_sidecars(sm, instance_id, data / "DiffusionModels", set(record.get("unet", [])),
                            set(record.get("sidecars", []))))
    if made != record.get("sidecars", []):
        record["sidecars"] = made
        record_file.write_text(json.dumps(record, indent=1), encoding="utf-8")


def mirror(sm, instance_id, port, package, off=False, quiet=False):
    """Put stand-ins for the instance's VAEs and custom nodes in the local Stability Matrix folders. With off=True
    (launch argument --smacle-no-mirror) it makes none and removes its own, so Stability Matrix shows only what it
    finds by itself: to see how far Stability Matrix gets without them."""
    nodes_dir = package / "custom_nodes"
    record_file = package / ".smacle_mirror.json"
    try:
        record = json.loads(record_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = {}
    old_nodes = set(record.get("nodes", []))
    data = package.parent.parent / "Models"
    sources = {"vae": ("VAE", "VAE", lambda: remote_vaes(port)),
               "lora": ("Lora", "LoRA", lambda: [n for n in node_options(port, "LoraLoader", "lora_name")
                                                  if "." in n.rsplit("/", 1)[-1]]),
               "embeddings": ("Embeddings", "embedding", lambda: remote_embeddings(sm, instance_id)),
               # Diffusion models (what UNETLoader offers; Anima's model picker in Inference uses this list).
               # Stability Matrix refreshes its model index every time the Inference page is shown and then
               # rebuilds this list from LOCAL files first (InferenceClientManager.ResetSharedProperties:
               # unetModelsSource.EditDiff), which drops models that only exist on the instance for a moment
               # and empties the chosen model. With a local stand-in the model stays in the list.
               "unet": ("DiffusionModels", "diffusion model",
                        lambda: [n for n in node_options(port, "UNETLoader", "unet_name")
                                 if "." in n.replace("\\", "/").rsplit("/", 1)[-1]]),
               # Text encoders and upscalers: the same story (clipModelsSource / modelUpscalersSource there).
               "clip": ("TextEncoders", "text encoder",
                        lambda: [n for n in node_options(port, "DualCLIPLoader", "clip_name1")
                                 if "." in n.replace("\\", "/").rsplit("/", 1)[-1]]),
               "upscaler": ("ESRGAN", "upscaler",
                            lambda: [n for n in node_options(port, "UpscaleModelLoader", "model_name")
                                     if "." in n.replace("\\", "/").rsplit("/", 1)[-1]])}
    if off:
        sources = {key: (folder, label, lambda: []) for key, (folder, label, _f) in sources.items()}
    counts = {}
    for key, (folder, label, fetch) in sources.items():
        try:
            names = [n.replace("\\", "/") for n in fetch()]
        except Exception as err:
            print("Mirror: could not get the %s list from the instance (%s); left as it was." % (label, err), flush=True)
            continue
        record[key] = sorted(_mirror_files(data / folder, set(record.get(key, [])), names))
        counts[label] = len(names)
    try:
        nodes = [] if off else remote_custom_nodes(sm, instance_id)
    except Exception as err:
        print("Mirror: could not list the custom nodes on the instance (%s); left as they were." % err, flush=True)
        nodes = None

    made_nodes = set(old_nodes)
    if nodes is not None:
        wanted = {name for name, _url in nodes}
        for name in sorted(old_nodes - wanted):
            folder = _safe(nodes_dir, name)
            if folder and (folder / MIRROR_MARK).is_file():
                for f in sorted(folder.rglob("*"), reverse=True):
                    f.unlink() if f.is_file() else f.rmdir()
                folder.rmdir()
            made_nodes.discard(name)
        for name, url in nodes:
            folder = _safe(nodes_dir, name)
            if folder and not folder.exists():
                try:
                    folder.mkdir(parents=True)
                except OSError:
                    continue                             # a name this PC cannot hold
                if url and GIT_URL_OK.fullmatch(url):    # installed from a registry: no git address, no .git
                    (folder / ".git").mkdir()
                    (folder / ".git" / "config").write_text('[remote "origin"]\n\turl = %s\n' % url, encoding="utf-8")
                (folder / MIRROR_MARK).write_text("Stand-in made by SMACLE for Stability Matrix: the real custom node "
                                                  "is on the Vast.ai instance.\n", encoding="utf-8")
                made_nodes.add(name)
    record["nodes"] = sorted(made_nodes)
    record["sidecars"] = sorted(_sidecars(sm, instance_id, data / "DiffusionModels", set(record.get("unet", [])),
                                          set(record.get("sidecars", [])), off))
    record_file.write_text(json.dumps(record, indent=1), encoding="utf-8")
    if nodes is not None:
        counts["custom node"] = len(nodes)
    if off or quiet:
        return
    print("Mirror: visible to Stability Matrix from the instance: %s."
          % ", ".join("%d %s(s)" % (n, label) for label, n in counts.items()), flush=True)


def main(argv):
    mirror_off = NO_MIRROR in argv
    argv = [a for a in argv if a != NO_MIRROR]
    sm = load_smacle()
    # marked like SMACLE's other lines in the launcher's console (SMACLE 0.77.1)
    print(getattr(sm, "MARK_SMACLE", "") + "SMACLE for Stability Matrix %s (temporary stand-in)" % VERSION, flush=True)
    if not hasattr(sm, "COMFY_DIR"):           # SMACLE 0.65.0: Vast.ai's template only, with these names
        sys.exit("This stand-in needs SMACLE 0.65.0 or newer (smacle.py in %s is %s)." % (HERE, sm.VERSION))

    def before_ready(instance_id, port):
        link_diffusion_only(sm, instance_id, port)       # from the files themselves: needs nothing SMACLE knows
        link_anima_checkpoints(sm, instance_id, port)   # Anima files SMACLE knows that also hold a text encoder
        # first the links: the mirror below then sees them too
        package = package_folder()
        threading.Thread(target=keep_linking, args=(sm, instance_id, port),
                         kwargs={"package": package, "mirror_off": mirror_off}, daemon=True).start()
        if package is None:
            print("Mirror: the ComfyUI package folder was not found; VAEs and custom nodes are not mirrored.",
                  flush=True)
        elif mirror_off:
            mirror(sm, instance_id, port, package, off=True)
            print("Mirror: off for this launch (%s): its stand-in files are removed, none are made; Stability Matrix "
                  "shows only what it finds by itself." % NO_MIRROR, flush=True)
        else:
            mirror(sm, instance_id, port, package)

    sm.run_package(argv, before_ready=before_ready)


if __name__ == "__main__":
    main(sys.argv[1:])
