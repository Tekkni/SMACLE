#!/usr/bin/env python3
"""
SMACLE for Stability Matrix - experiment (separate from SMACLE itself)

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
the diffusion_models folder (Data/Models/DiffusionModels). Anima checkpoints SMACLE knows (base model
"Anima..." from your model list or an earlier look-up) that sit in StableDiffusion get a symbolic link
there on the instance: same file, no extra disk space.

Log (0.5.0): ComfyUI's log on the instance is shown live in Stability Matrix's console for this
package, as with a local ComfyUI (only for a ComfyUI that SMACLE started; it writes that log).

Clean-up (0.6.0, temp only since 0.8.0): Stability Matrix fetches each image over the tunnel as soon as it
is done and keeps its own copy, but leaves the original on the instance, in ComfyUI's temp folder (Inference
ends its workflow with a PreviewImage node). Every minute, files there older than 3 minutes are deleted
(requirement 2: images end up on your PC, not on the instance). ComfyUI's output folders are left alone.

Instance kinds (0.8.1): the tunnel and the live log follow SMACLE's instance kind (Stability Matrix image, or
Vast.ai's own ComfyUI image: port 18188 and its own log there). The mirror, the Anima links and the clean-up
still only know the Stability Matrix image's folders; on Vast.ai's image they find nothing and do nothing.

Maker's notes (0.7.0): when ComfyUI on the instance loads a model for the first time this session, the
maker's notes from its Civitai page (the lines about settings, and what the example images used) are shown
in the console as [SMACLE] lines. Read only: nothing is filled in and the prompt is never touched.
Needs SMACLE to know the model's Civitai page (model list, or "Identify via Civitai" in SMACLE Generate).

It uses SMACLE's own code: the newest smacle_v*.py in this folder. Standard library only.
This is a stand-in for the real SMACLE package for Stability Matrix (C#), to learn what works.
"""
import importlib.util
import json
import re
import urllib.request
import subprocess
import sys
import threading
import time
from pathlib import Path

VERSION = "0.9.1"
HERE = Path(__file__).resolve().parent


def _version_key(path):
    return tuple(int(n) for n in re.findall(r"\d+", path.stem.split("_v")[-1]))


def load_smacle():
    """SMACLE itself (newest smacle_v*.py next to this file), as a module; its main() does not run."""
    found = sorted(HERE.glob("smacle_v*.py"), key=_version_key)
    if not found:
        sys.exit("SMACLE for Stability Matrix: no smacle_v*.py found in %s." % HERE)
    spec = importlib.util.spec_from_file_location("smacle", found[-1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def launch_port(argv):
    """The port Stability Matrix connects to: its --port launch option, else ComfyUI's default."""
    for i, arg in enumerate(argv):
        if arg == "--port" and i + 1 < len(argv) and argv[i + 1].isdigit():
            return int(argv[i + 1])
        if arg.startswith("--port=") and arg[7:].isdigit():
            return int(arg[7:])
    return 8188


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


def link_anima_checkpoints(sm, instance_id, port):
    """Anima checkpoints in StableDiffusion: a symbolic link in DiffusionModels, for UNETLoader."""
    try:
        checkpoints = node_options(port, "CheckpointLoaderSimple", "ckpt_name")
        unets = set(node_options(port, "UNETLoader", "unet_name"))
    except Exception as err:
        print("Anima: could not ask ComfyUI for its model lists (%s)." % err, flush=True)
        return
    known = sm.known_checkpoints()
    wanted = [c for c in checkpoints if c not in unets and ".." not in c
              and str((known.get(c) or {}).get("base") or "").lower().startswith("anima")]
    if not wanted:
        return
    script = "".join('s="%s/Models/StableDiffusion"/%s; t="%s/Models/DiffusionModels"/%s; '
                     '[ -f "$s" ] && [ ! -e "$t" ] && mkdir -p "$(dirname "$t")" && ln -s "$s" "$t" && echo LINKED %s; '
                     % (sm.SM_DATA, sm.shlex.quote(c), sm.SM_DATA, sm.shlex.quote(c), sm.shlex.quote(c))
                     for c in wanted)
    code, out = sm.run_remote(instance_id, script + "true", timeout=60)
    linked = [line[7:] for line in out.splitlines() if line.startswith("LINKED ")]
    if linked:
        print("Anima: %d checkpoint(s) also offered to UNETLoader (for Stability Matrix's Anima workflow): %s"
              % (len(linked), ", ".join(linked)), flush=True)


def remote_vaes(port):
    """The VAE names ComfyUI on the instance accepts, asked through the tunnel."""
    names = node_options(port, "VAELoader", "vae_name")
    # ComfyUI also lists built-in choices without a file (pixel_space, taesd, ...): only real files
    return [n for n in names if "." in n.rsplit("/", 1)[-1]]


def remote_embeddings(sm, instance_id):
    """Embedding files on the instance (ComfyUI's /embeddings gives names without extension)."""
    script = ('cd %s/Models/Embeddings 2>/dev/null && find . -type f \\( -iname "*.safetensors" -o -iname "*.pt" '
              '-o -iname "*.bin" -o -iname "*.pth" \\) -printf "EMB %%P\\n"; true' % sm.SM_DATA)
    code, out = sm.run_remote(instance_id, script, timeout=60)
    if code != 0:
        raise RuntimeError(out.strip()[-200:] or "ssh exit code %s" % code)
    return [line[4:].strip() for line in out.splitlines() if line.startswith("EMB ")]


def remote_custom_nodes(sm, instance_id):
    """(folder name, git address) for each custom node of ComfyUI on the instance."""
    script = ('for p in %s/Packages/*/; do [ -f "$p/main.py" ] && [ -d "$p/custom_nodes" ] || continue; '
              'for d in "$p"custom_nodes/*/; do [ -d "$d" ] || continue; n=$(basename "$d"); '
              'u=$(sed -n "s/^[[:space:]]*url[[:space:]]*=[[:space:]]*//p" "$d.git/config" 2>/dev/null | head -n1); '
              'echo "NODE $n|$u"; done; break; done' % sm.SM_DATA)
    code, out = sm.run_remote(instance_id, script, timeout=60)
    found = []
    for line in out.splitlines():
        if line.startswith("NODE "):
            name, _, url = line[5:].partition("|")
            if name and not name.startswith(".") and name != "__pycache__":
                found.append((name.strip(), url.strip()))
    return found


def _mirror_files(folder, made_before, names):
    """Empty stand-in files in folder for names; returns the stand-ins made by us that exist now.
    Ours that are gone from the instance are removed, only while still empty; real files are never touched."""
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


def mirror(sm, instance_id, port, package):
    """Put stand-ins for the instance's VAEs and custom nodes in the local Stability Matrix folders."""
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
        nodes = remote_custom_nodes(sm, instance_id)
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
                folder.mkdir(parents=True)
                if url:                                  # installed from a registry: no git address, no .git
                    (folder / ".git").mkdir()
                    (folder / ".git" / "config").write_text('[remote "origin"]\n\turl = %s\n' % url, encoding="utf-8")
                (folder / MIRROR_MARK).write_text("Stand-in made by SMACLE for Stability Matrix: the real custom node "
                                                  "is on the Vast.ai instance.\n", encoding="utf-8")
                made_nodes.add(name)
    record["nodes"] = sorted(made_nodes)
    record_file.write_text(json.dumps(record, indent=1), encoding="utf-8")
    if nodes is not None:
        counts["custom node"] = len(nodes)
    print("Mirror: visible to Stability Matrix from the instance: %s."
          % ", ".join("%d %s(s)" % (n, label) for label, n in counts.items()), flush=True)


READY_WORDS = "To see the GUI go to"
# ComfyUI logs the file of every model it loads, e.g. "... paths=['/workspace/.../StableDiffusion/x.safetensors']"
MODEL_LOADED = re.compile(r"paths=\['[^']*/Models/(?:StableDiffusion|DiffusionModels)/([^']+)'\]")
_announced = set()


def announce_notes(sm, name):
    """Print the maker's notes for a model that was just loaded (once per model per session)."""
    try:
        notes = sm.ui_maker_notes({"model": name})
    except sm.UiError as err:
        if "identify" in str(err):
            print("[SMACLE] No Civitai page known for %s yet: open SMACLE Generate, choose it under Model and press "
                  "\"Identify via Civitai\" once; from then on its notes show here." % name, flush=True)
        else:
            print("[SMACLE] Maker's notes for %s: %s" % (name, err), flush=True)
        return
    except Exception as err:
        print("[SMACLE] Maker's notes for %s could not be read (%s)." % (name, err), flush=True)
        return
    print("[SMACLE] Maker's notes for %s (%s), shown only:" % (notes["name"], notes["page"]), flush=True)
    for line in notes["lines"] or ["(the description does not seem to mention settings)"]:
        print("[SMACLE]   " + line, flush=True)
    ex = notes["examples"]
    if ex["settings"]:
        print("[SMACLE]   Example images (%d): %s" % (ex["count"], "; ".join("%s %s" % (k, v) for k, v in ex["settings"])),
              flush=True)


def follow_log(sm, instance_id):
    """Pass ComfyUI's log on the instance on to this console, line by line, as it grows.
    Its own "To see the GUI go to" line is reworded: Stability Matrix must only see ours."""
    options, target = sm.ssh_target(instance_id)
    cmd = ["ssh"] + options + ["-T", "-o", "BatchMode=yes", target,
                               "tail -n 15 -F %s 2>/dev/null" % sm.shlex.quote(sm.comfy_log_path(instance_id))]
    while True:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        pending = b""
        # progress bars rewrite their line with \r; show each update as its own line
        for chunk in iter(lambda: proc.stdout.read1(4096), b""):
            parts = re.split(rb"[\r\n]", pending + chunk)
            pending = parts.pop()
            for raw in parts:
                line = raw.decode("utf-8", "replace").rstrip()
                if not line:
                    continue
                if READY_WORDS in line:
                    line = line.replace(READY_WORDS, "ComfyUI on the instance is ready at")
                print("[instance] " + line, flush=True)
                loaded = MODEL_LOADED.search(line)
                if loaded and loaded.group(1) not in _announced:
                    _announced.add(loaded.group(1))
                    threading.Thread(target=announce_notes, args=(sm, loaded.group(1)), daemon=True).start()
        proc.wait()
        time.sleep(5)                     # connection dropped: follow again


CLEAN_AFTER_MINUTES = 3


def clean_outputs(sm, instance_id):
    """Every minute: delete generated images on the instance that are older than CLEAN_AFTER_MINUTES."""
    # Only ComfyUI's temp folder: Stability Matrix's Inference ends its workflow with a PreviewImage node, which
    # writes there. The output folders are left alone, so images made another way are never deleted from here.
    dirs = " ".join(sm.shlex.quote(d) for d in sm.OUTPUT_DIRS if d.rstrip("/").endswith("/temp"))
    script = ("for d in %s; do [ -d \"$d\" ] && find \"$d\" -type f ! -name '_output_images_will_be_put_here' "
              "-mmin +%d -print -delete; done 2>/dev/null | wc -l" % (dirs, CLEAN_AFTER_MINUTES))
    while True:
        time.sleep(60)
        try:
            code, out = sm.run_remote(instance_id, script, timeout=60)
            count = out.strip().splitlines()[-1] if out.strip() else ""
            if code == 0 and count.isdigit() and int(count):
                print("[SMACLE] Removed %s image(s) older than %d minutes from the instance "
                      "(Stability Matrix keeps its own copy)." % (count, CLEAN_AFTER_MINUTES), flush=True)
        except (Exception, SystemExit):
            pass                                  # instance busy or unreachable: try again next minute


def tunnel_command(sm, instance_id, port):
    options, target = sm.ssh_target(instance_id)
    return ["ssh"] + options + ["-N", "-L", "%d:localhost:%d" % (port, sm.remote_comfy_port(instance_id)),
                                "-o", "ExitOnForwardFailure=yes", "-o", "BatchMode=yes",
                                # quiet: otherwise every knock while ComfyUI is still starting
                                # prints "channel N: open failed: connect failed: Connection refused"
                                "-o", "LogLevel=QUIET", target]


def main(argv):
    print("SMACLE for Stability Matrix %s" % VERSION, flush=True)
    port = launch_port(argv)
    sm = load_smacle()
    print("Using SMACLE %s." % sm.VERSION, flush=True)
    try:
        running = [i for i in sm.get_instances() if sm.is_running(i) and sm.ssh_address(i)]
    except SystemExit as err:
        sys.exit("Could not ask Vast.ai for your instances: %s" % err)
    if not running:
        sys.exit("No running Vast.ai instance with SSH. Start one in SMACLE first, then launch again.")
    iid = str(running[0]["id"])
    if len(running) > 1:
        print("Several instances are running; using instance %s." % iid, flush=True)
    print("Starting ComfyUI on instance %s if needed ..." % iid, flush=True)
    try:
        state = sm.start_comfy(iid)
    except SystemExit as err:
        sys.exit("Could not reach instance %s over SSH: %s" % (iid, err))
    if state == "missing":
        sys.exit("ComfyUI was not found on instance %s. If it has only just started, wait a minute and launch again; "
                 "on a Stability Matrix image, install ComfyUI once with Stability Matrix there." % iid)
    if state == "failed":
        sys.exit("ComfyUI could not be started on instance %s (see above)." % iid)
    proc = subprocess.Popen(tunnel_command(sm, iid, port), stdin=subprocess.DEVNULL)
    print("Private tunnel to instance %s opening on port %d ..." % (iid, port), flush=True)
    if state == "started":
        print("ComfyUI is starting on the instance; this usually takes about a minute. Please wait.", flush=True)
    if state == "provisioning":
        print("The instance is still setting itself up (first start: installing and downloading). ComfyUI starts "
              "there by itself when that is done; this can take several minutes. Please wait.", flush=True)
    waited = 0
    while proc.poll() is None and not sm.comfy_answers(port):
        time.sleep(1)
        waited += 1
        if waited % 15 == 0:
            print("Still waiting for ComfyUI on the instance (%d s) ..." % waited, flush=True)
    if proc.poll() is not None:
        sys.exit("The tunnel stopped (ssh exit code %s). Is port %d already in use, for example by "
                 "SMACLE's own tunnel?" % (proc.returncode, port))
    link_anima_checkpoints(sm, iid, port)          # first: the mirror below then sees the new links too
    package = package_folder()
    if package is None:
        print("Mirror: the ComfyUI package folder was not found; VAEs and custom nodes are not mirrored.", flush=True)
    else:
        mirror(sm, iid, port, package)
    # The same words ComfyUI uses: Stability Matrix waits for this line, then connects Inference.
    print("To see the GUI go to: http://127.0.0.1:%d" % port, flush=True)
    print("ComfyUI's log on the instance follows below (lines start with [instance]).", flush=True)
    threading.Thread(target=follow_log, args=(sm, iid), daemon=True).start()
    threading.Thread(target=clean_outputs, args=(sm, iid), daemon=True).start()
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
    print("Tunnel closed (ssh exit code %s). ComfyUI keeps running on the instance." % proc.returncode, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
