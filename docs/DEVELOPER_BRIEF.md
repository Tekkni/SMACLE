# SMACLE - developer brief

SMACLE ("Surely Making Artificially Created Legends Exciting"; it used to stand for "Stability Matrix Cloud Edition", dropped on request of the Stability Matrix developers because it read like their own product) lets you use a ComfyUI that runs on a rented cloud GPU (currently Vast.ai) from your own PC, through a private SSH tunnel. The long-term aim is a Stability Matrix (SM) package, so SM Inference works against the remote GPU as if it were a local ComfyUI. Until then SMACLE is a standalone tool with its own small screen.

This brief is self-contained: the idea, what works today, what was learned, and the proposed SM integration. State: SMACLE 0.49.0 and SMACLE for Stability Matrix 0.10.0, 10 November 2026. All 0.x versions are work in progress; the first public release will be 1.0.0.

SMACLE is written with an AI assistant (Claude) under the direction of its author, who tests on real instances. Every claim below says where it comes from; what was only tested with simulated instances is marked as such.

## Goal and requirements

- In SM's package list, SMACLE sits next to ComfyUI. Want cloud computing in Inference? Launch SMACLE instead of a local ComfyUI.
- Two firm user requirements: (1) the Inference feature set, at least multiple LoRAs with their own strength and embeddings; (2) generations end up on the user's PC and are deleted on the cloud instance, with a live preview and a way to stop a generation.
- ComfyUI on the instance is never exposed to the internet (it has no authentication). All traffic goes through a private SSH tunnel; ComfyUI listens on 127.0.0.1 there.
- Design rule: end users never need cmd or a terminal. The `smacle` CLI is a development and testing harness only; everything a user needs is in a GUI.
- Renting is done by hand on the Vast.ai website. SMACLE never rents; if renting is ever added, it must never be automatic.
- Assume good will. There is intent and there is human error: a model takes text literally, and negative prompts, LoRAs and embeddings never give full control. So what users type is never logged or exported, images stay on the user's own PC only (as few copies as possible, nothing left on the rented host), and an unwanted result is simply deleted with nothing kept elsewhere.
- Transparency rather than perfection: costs and risks are shown (GPU while running, storage always, bandwidth per GB), the user stays responsible. A disclaimer is accepted once at first start and stays at the bottom of every page.

## Architecture

1. **Python core** (one file, standard library only, nothing to install), started by double-clicking a small `.bat`. It serves its own screen on `http://127.0.0.1:8190` (stdlib `http.server`; every POST needs a random per-session token header, the Host header is checked).
2. **C# package in SM** (not built yet): installs and launches the Python core, so Inference connects to it like any running ComfyUI. Stability Matrix's developers confirmed this has to be C#. Until then a stand-in without any C# proves the route: see "SMACLE for Stability Matrix" below.
3. **SMACLE Generate** (built, a stopgap): a basic text-to-image page inside SMACLE, so the tool is useful on its own. The package route must work with SM Inference itself, including its future versions, not re-implement it.

Local ports: 8188 = a local ComfyUI (left free), 8189 = ComfyUI tunnel, 8190 = SMACLE's screen. (8191 was the tunnel to the desktop of the Stability Matrix image, gone since 0.65.0.)

Files on the user's PC: `%USERPROFILE%\.smacle\` holds the Vast.ai API key, SMACLE's own SSH key pair, optional Civitai / Hugging Face tokens and `settings.json` (settings and the model list; written atomically, one change at a time). These are never printed or logged. `terminal.txt` next to the script is a troubleshooting log (the home folder is shown as `~`); it can contain instance numbers, addresses and model names, so read it before sharing it.

## What works (verified on a real Vast.ai instance unless noted)

- **Instances**: list, start, stop, delete (typed confirmation). Costs: balance, spending this session, cost per hour, hours of balance left, auto top-up state, and a pop-up when the balance would last less than N hours.
- **Automatic stop** (opt-in): an instance with no ComfyUI work and no model download for N minutes is stopped. Verified; downloads counting as activity is new in 0.40.0 and tested locally.
- **Tunnel and ComfyUI**: SMACLE opens the tunnel and makes sure ComfyUI runs on the instance (on Vast.ai's template a service: `supervisorctl start/restart comfyui`), with an attention flag (e.g. `--use-sage-attention`) only when that Python package can be imported. Optional: installs the RES4LYF custom nodes before the start. "Restart ComfyUI", a live log and the attention in use are shown.
- **Requirement 2**: finished images are copied home (tar over `ssh -T`, size check per file) and only then deleted on the instance.
- **Later additions** (0.41 - 0.46, see CHANGELOG.md): a model-page link and Civitai look-up for LoRAs that are not in the list; "Maker's notes" (the settings lines of a model's Civitai page, read only); "Send images straight here" (websocket save); prompts scrubbed from the log; Vast.ai's template as a second kind of instance (the only one since 0.65.0); the security fixes.
- **SMACLE Generate**: model, prompt, negative prompt, several LoRAs (trigger words from Civitai, slider LoRAs), embeddings, optional separate text encoder and VAE (Anima-type checkpoints have none inside), sampler settings, batches, live preview over ComfyUI's websocket, stop. The workflow is built in code per generation, as SM does. Suggested settings per base model say where they come from (model cards are linked).
- **Models**: a model list (Civitai, Hugging Face or direct links; import of a `models.conf` list or of links in text) that is downloaded straight onto the instance into ComfyUI's own `models/<folder>` folders. A small downloader runs on the instance (4 range connections, resume, a silent connection is dropped after 30 s and resumed with a fresh signed link). A test download from Civitai reached 17.6 MB/s. Cancel, "Stop all downloads", checks for free disk space, and a check before deleting an instance that can identify unknown model files by SHA256 on Civitai.
- **Civitai panel** in Generate: search and browse (with the API key: your favourites), filter by base model and type, "Get" adds and downloads.
- **Since then** (up to 0.79.0, 29 November 2026): README.md ("What SMACLE does", and "What works, and how sure
  that is" with what was verified on real instances) and CHANGELOG.md keep the up-to-date list; this list is not
  repeated here.

## The instance: Vast.ai's ComfyUI template (the only kind since 0.65.0)

From 0.45.0 to 0.64.0 SMACLE also worked with a Stability Matrix image with an SSH server (ComfyUI started by
SMACLE from SM's `Data/Packages`, models in SM's `Data/Models`, a KasmVNC desktop through its own tunnel, a uv-cache
clean-up). That route is gone since 0.65.0 (the author, 21 November 2026): Vast.ai's template on the rented machine,
and Stability Matrix on the user's own PC (which is to recognise SMACLE as an Inference backend), make it
unnecessary; such an image would also have to be rebuilt for every Stability Matrix release, for three kinds of
release (public, preview for supporters, development builds). Its history is in CHANGELOG.md.

| | Vast.ai's own ComfyUI template (`vastai/comfy`) |
| --- | --- |
| Recognised by | `/etc/supervisor/conf.d/comfyui.conf` exists: looked at once per instance before the tunnel opens (`check_template`), and again at the start of every start or restart script (`TEMPLATE_CHECK`, no extra SSH call). Another image is named as such and nothing else is done there. |
| ComfyUI | a supervisor service on 127.0.0.1:18188; SMACLE only runs `supervisorctl start/restart comfyui` |
| Log | `/var/log/portal/comfyui.log` |
| First boot | while `/.provisioning` exists SMACLE reports "provisioning" and keeps checking (up to 20 minutes) |
| Models (since 0.49.0) | `/workspace/ComfyUI/models/<ComfyUI folder>`: StableDiffusion -> checkpoints, Lora and LyCORIS -> loras, Embeddings -> embeddings, VAE -> vae, ESRGAN -> upscale_models, ControlNet -> controlnet, TextEncoders -> text_encoders, DiffusionModels -> diffusion_models (folder names from ComfyUI's `folder_paths.py`; the list keeps Stability Matrix's category names) |
| Images (since 0.49.0) | brought home from `ComfyUI/output` (into `Text2Img` on the PC); deleted in `output` and `temp` |

Facts used, from Vast.ai's open source image (`github.com/vast-ai/base-image`, folder `derivatives/pytorch/derivatives/comfyui`, read at commit `99db19e`, 2 November 2026):

- README: "SSH forward to internal port 18188 to access ComfyUI directly without authentication."
- The image's QA template (`templates/comfyui-qa/template.yml`, which says it mirrors the production template) launches with `runtype: jupyter`, `use_ssh: true`, `ssh_direct: true`. In Vast.ai's SSH launch modes the platform puts the account's SSH keys on new instances (docs.vast.ai). *Correction of 11 November: this was earlier attributed to the image's boot script `46-user-propagate-ssh-keys.sh`; that script only passes the keys on to the image's `user` account.*
- The service script (`ROOT/opt/supervisor-scripts/comfyui.sh`) sources `utils/exit_portal.sh "ComfyUI"`, which can make the service skip itself when ComfyUI is not in the instance's portal configuration; `supervisorctl start comfyui` would not help then. Not seen in practice.
- ComfyUI in `${WORKSPACE}/ComfyUI` (copied there at first boot by `vast_boot.d/36-sync-workspace.sh`, which is why the check does not ask for that folder), Python in `/venv/main`, models in `${WORKSPACE}/ComfyUI/models/<type>`, start options in `COMFYUI_ARGS` (`/workspace/.env`).
- SageAttention 1.0.6, xformers and ComfyUI-Manager are pre-installed. No desktop (KasmVNC); an "Instance Portal" on port 11111.
- `/workspace` only survives deleting the instance when a volume is attached.

Verified on real instances (11 to 21 November 2026; see CLAUDE.md and CHANGELOG.md). Known gaps: `/workspace` and port 18188 are fixed values in SMACLE although the image lets both be changed (`WORKSPACE`, `COMFYUI_ARGS`). Whether the template leaves a large download cache on the instance (as Stability Matrix's install did, about 23 GB of uv cache) was not looked at.

## Vast.ai findings

- `GET /api/v0/instances/` is deprecated (HTTP 410). Use `GET /api/v1/instances/`: paginated, max 25 per page, `next_token` / `after_token`.
- Rate limit: HTTP 429 with a body like `{"error":"HTTPTooManyRequests","retry_after":2,"limit":10.0,"remaining":0}`. SMACLE caches the instance list for 5 s and retries 429s.
- `GET /api/v0/users/current` gives the balance (`credit`) and billing settings, and ALSO the account's API key: read only the fields you need, never print the rest.
- A stopped instance reports `actual_status` "exited" and keeps reporting `dph_total`; storage keeps costing while stopped. Starting it again can return `resources_unavailable` ("state change queued"): someone else rented the GPU meanwhile, and the instance starts by itself once it is free.
- `GET /api/v0/volumes` returns an empty list unless called as `?owner=me&type=all_volume` (what the official vast-cli sends; not in the docs).
- Account SSH keys: `GET /api/v0/ssh/` and `POST /api/v0/ssh/` with body `{"ssh_key": "<public key>"}`. A new account key only reaches instances created afterwards; existing ones need `POST /api/v0/instances/{id}/ssh/` with the same body.
- **Templates in Entrypoint/args launch mode get no SSH from Vast.ai** ("your docker image is responsible for setting up any such connections as needed"). Switching to SSH launch mode replaces the image's entrypoint (`/init` in linuxserver/s6-overlay images), so the image itself must run sshd.
- With a port mapping for 22, the SSH address is `public_ipaddr` + `ports["22/tcp"][0]["HostPort"]`; otherwise fall back to `ssh_host` / `ssh_port` (+1 for jupyter runtypes), the same logic as vast-cli's `_ssh_url`.
- Template environment values containing spaces must be wrapped in quotes in the Vast.ai web UI; the image script below strips such quotes.
- A volume created together with an instance is removed when that instance is destroyed.
- Disk: on the Stability Matrix image a fresh ComfyUI install left a uv cache of about 23 GB (paid storage), and a 30 GB disk left too little room for a typical model set; 40 GB or more is advisable.
- When the docs fall short, the vast-cli source (`github.com/vast-ai/vast-cli`, `vast.py`) is the most reliable reference.

## Civitai findings

- No download-history endpoint in the public API. `favorites=true` and `hidden=true` on `/api/v1/models` need the API key.
- `/api/v1/enums` lists Civitai's own `BaseModel` and `ModelType` names.
- `period` (e.g. Month) means "only models from that period", so popular older models disappear from a "most downloaded" list with a period set.
- Identify a file: `/api/v1/model-versions/by-hash/<sha256>`. Trigger words are in a version's `trainedWords`.
- A 403 on a download is not documented. Early Access versions are not always flagged in the version data, so SMACLE asks the download address of other versions (HEAD, no redirect) to find ones the user may download, same base model first.
- Signed storage links expire; a long download that stalls needs a fresh link from the original URL. Send the API key only to Civitai / Hugging Face itself, never to the storage host it redirects to.
- How SMACLE's downloader on the instance copes with erratic Civitai downloads (`FETCH_PY` in `smacle.py`; downloads verified on real instances): it splits the file into ranges over several connections; a connection that is silent for 30 seconds is dropped and resumed from the same byte, up to 8 times per range, each time with a fresh signed link asked from the original URL; a file without a known size is fetched in one stream; on an instance without Python it falls back to `curl` with retries and resume. The token is read from a header file on the instance (`curl -H @file`, or by the Python downloader), never put on a command line. Several connections worked well from a data-centre instance; whether that holds on a home connection was not tested. Advice that sometimes circulates, to copy browser cookies into a download tool, is not followed: a session cookie gives access to the account.

## SM source findings (LykosAI/StabilityMatrix, public `main` at commit 87dced7, 20 Oct 2026)

**Read this first.** Everything below was read in the public repository at that commit. The author runs a development build of Stability Matrix whose commit is not in the public repository (2.17.0-dev.3+812b9d8 until it updated itself on 13 November 2026; the newer version was not recorded), so the code that actually ran may differ. Each statement was re-checked on 11 November 2026 by searching the cloned source; exact files and line numbers, what was observed on the real build, and what was corrected are in `SOURCE_REFERENCES.md`. Where that file and this text disagree, that file wins.

- A package is a C# class deriving from `BasePackage` / `BaseGitPackage` in `StabilityMatrix.Core/Models/Packages/` (Name, GithubUrl, LaunchCommand, LaunchOptions, InstallPackage, RunPackage, ...). `DankDiffusion.cs` is a minimal skeleton.
- Inference picks its backend with `RunningPackage.BasePackage is ComfyUI` (`InferenceViewModel.cs` 97, 181, 184; `InferenceGenerationViewModelBase.cs` 684; `BananaVisionPageViewModel.cs` 494, 613, 663). `BasePackage.IsInferenceCompatible` exists (`BasePackage.cs` 56, overridden in `ComfyUI.cs` 56); no C# code reads it, the only use found is a visibility binding in `OneClickInstallDialog.axaml` 291.
- Inference connects to the host from launch arg `--host` (empty -> 127.0.0.1) and the port from `--port` (empty -> 8188) (`InstalledPackage.GetLaunchArgsHost/Port`, used in `InferenceClientManager.cs` 954-964). A `--port` launch option on the SMACLE package is therefore enough.
- Startup detection: `ComfyUI.RunPackage` watches the console for "To see the GUI go to" and then calls `OnStartupComplete(WebUrl)`; Inference waits for that. SMACLE's CLI tunnel already prints such a line once the tunnel answers.
- SM Inference has no static workflow file: it builds the workflow in code per generation (`ComfyNodeBuilder`).

More findings (same commit), from building the stand-in below:

- Local only (SM's own model index, the connected ComfyUI is not asked): the **VAE** list (`InferenceClientManager.cs` 636 is its only source), prompt expansion ("Prompt Expansion indexing is local only", same file), and the `<lora:...>` / `<embedding:...>` completion in the prompt box (`CompletionProvider.cs` 345). Asked from ComfyUI in `LoadSharedPropertiesAsync`: checkpoints, LoRAs, ControlNets, Ultralytics, SAM, diffusion models, text encoders, CLIP vision, samplers, schedulers and upscalers. *Correction of 11 November: an earlier version of this brief wrongly listed Ultralytics, SAM and CLIP vision as local only.*
- Custom nodes are detected from the local package's `custom_nodes/<name>/.git/config` (the `[remote "origin"] url` line; regex in `GitPackageExtensionManager.cs` 381).
- `ModelCardViewModel.LoadStateFromParameters` (`ModelCardViewModel.cs` 1040) matches a dropped image's model by hash or version id only through `m.Local?.ConnectedModelInfo` (1054, 1061), then falls back to the file name (1067-1068), and chooses the diffusion-model loader from `model.Local?.SharedFolderType` (1091). So a remote-only model can only be found by name, and its loader type is not known.
- Inference's output node is a `PreviewImage` that is only *named* "SaveImage" (`ComfyNodeBuilderExtensions.SetupOutputImage`), so on the ComfyUI side its images are in ComfyUI's **temp** folder, not in output. SM adds its own metadata afterwards (`PngDataHelper.AddMetadata`).
- The chosen model in Inference goes blank for remote-only diffusion models (Anima's picker uses `UnetModels`): `InferenceViewModel.OnLoaded` calls `BackgroundRefreshIndex()` each time the page is shown; on `ModelIndexChanged`, `InferenceClientManager.ResetSharedProperties` does `unetModelsSource.EditDiff(<local DiffusionModels only>)`, removing remote-only entries until `LoadSharedPropertiesAsync` adds them again, and the ComboBox has lost its selection by then. `modelsSource` is guarded with `if (!IsConnected)` for this very reason (see the comment there) and samplers / schedulers likewise; `unetModelsSource` (and the CLIP / VAE lists) are not. Seen on a real instance for the model, the text encoder and (now and then) the HiresFix upscaler (`modelUpscalersSource` is reset the same way); the stand-in works around it with local stand-in files (smacle_sm 0.9.0 for models, confirmed to help; 0.9.1 for text encoders and upscalers). A guard like the one for checkpoints would fix it in SM.
- Inference stops a generation with `POST /interrupt` (`IComfyApi.cs` 15), which in ComfyUI is not tied to one client. When a prompt yields no images Inference shows "No output" (`InferenceGenerationViewModelBase.cs` 386-392). On the real build this appeared once after the package was restarted during a generation; the cause was not established.
- Packages are stopped with `Process.Kill(true)`, so a stand-in gets no chance to clean up on stop.

## Your checklist: what a tick means (15 November 2026)

The checklist itself can only be ticked by the author, not annotated, so the meaning of each tick is written here.

- **No `main.py` swap, no stand-in files in the Models folder: ticked = done on SMACLE's side.** SMACLE now starts as a package by itself (`python smacle.py --port <port>`, see "Package mode" below), with nothing written into Stability Matrix's folders. Verified on a real instance of Vast.ai's template, launched from Stability Matrix (so far through the stand-in, which now only calls package mode): tunnel, ready line, Inference with the Anima workflow and HiresFix, live preview, live log, maker's notes, temp-folder clean-up. Two things remain, and both are on Stability Matrix's side:
  1. A Stability Matrix package that starts `smacle.py --port <port>` itself. Then the `main.py` swap and `smacle_sm_main.py` go.
  2. Inference filling its model, VAE, text encoder, upscaler, LoRA and embedding lists and its custom-node check from the connected ComfyUI (`/object_info`) instead of local folders only. Then the stand-in files (`smacle_sm`'s mirror) go. Details under "SM source findings" and "Open questions".
- **Done:** licence (AGPL-3.0), name (no longer reads as an official Stability Matrix product), fixed file names with version tags, a public image route (Vast.ai's own ComfyUI template), tests in CI.
- **RES4LYF: ticked = done.** Off unless switched on, pinned to one commit; verified on a real instance (0.56.0).
- **Cost line in the console: ticked = done on SMACLE's side** (0.58.0, package mode). Whether it should also live in Stability Matrix's own interface is in "Open questions".
- **Platforms: ticked = Windows for everyone, Linux for advanced users** (the author's decision, 15 November 2026). Windows is what end users get and what is tested most on real instances. Linux works (first run below) but still needs a terminal here and there; research continues. macOS was never tried.
- **Linux, first run (15 November 2026; Bazzite live ISO, Firefox, the release ZIP of 0.58.3, a fresh user folder):** the screen, API key, costs, SSH key, tunnel and SMACLE Generate with images saved on the PC all worked. Found on the way, for whoever takes Linux further:
  1. No button to attach SMACLE's SSH key to an instance that already existed (Vast.ai puts account keys only on new instances); it needed `smacle.py ssh-attach` in a terminal. This applies to a second Windows PC too.
  2. No double-click starter on Linux (`smacle.bat` is Windows only); end users must not need a terminal.
  3. The default image folder ignored the desktop's own pictures folder: fixed in 0.59.0.
  4. The message when `ssh-keygen` is missing speaks of Windows' OpenSSH Client.
  5. Firefox: the RES4LYF checkbox label wraps oddly.
  6. The first press of "Create and register" said the key was "already on your Vast.ai account", although it was new (the account then had exactly one new key). Not explained, not reproduced. On Ubuntu (19 November 2026) a fresh install gave the normal message.

## Package mode: the launch contract (SMACLE 0.54.0)

What a Stability Matrix package (or any launcher) does to use SMACLE, with no `main.py` swap and nothing written into SM's folders:

| | |
|---|---|
| Start | `python smacle.py --port <port>` (the same: `python smacle.py package --port <port>`). Standard library only. Other `--` options are accepted and listed as not used. |
| Ready | SMACLE prints `To see the GUI go to: http://127.0.0.1:<port>` on standard output once ComfyUI on the instance answers through the tunnel (`/system_stats`). The same words ComfyUI prints itself, so SM's ComfyUI ready check needs no change. ComfyUI's own ready line from the instance's log is reworded before it is shown. |
| While running | Since SMACLE 0.77.1 every line carries a mark at its start, so the two sources can be told apart without colours (Stability Matrix's console shows none, SOURCE_REFERENCES 48): `<< [instance] ` for ComfyUI's log on the instance, `>> [SMACLE]   ` for everything SMACLE itself prints; the ready line, empty lines and the new-launch banner (which explains the marks) are not marked. Until 0.77.0 the lines started with the bare words. `[instance]` lines: ComfyUI's log on the instance, live. `[SMACLE]` lines: maker's notes when a model loads (read only), the attention in use, the temp-folder clean-up, and (since 0.58.0) a cost line at the bottom, rewritten in place once a minute with a leading carriage return (GPU and price, spent since the launch, balance, auto top-up, automatic stop). |
| Stop | End the process (SM's `Process.Kill(true)` is fine). The tunnel closes; ComfyUI keeps running on the instance. |
| Failure | Exit code 1 and one sentence on standard error (since 0.77.2 starting with the `>> [SMACLE]   ` mark) (no API key yet, no running instance, ComfyUI missing, port in use). |
| Needs | SMACLE's API key and SSH key in `%USERPROFILE%\.smacle\` (set up once on SMACLE's own screen), and a running instance. SMACLE never rents one. |

Which instance: the first running one with SSH (with several, the console says which). Port: any; Inference connects to the package's `--port` launch argument (see "More findings" below). Tested with a simulated instance (`tests/test_package.py`); not yet launched from SM or against a real instance.

**Live preview (temporary, SMACLE 0.55.0).** Inference does not ask ComfyUI for a preview with each job; it relies on ComfyUI having been started with `--preview-method`. Vast.ai's image starts ComfyUI without it, so package mode passes the launcher's `--preview-method` on through a marked line in the image's `/workspace/.env` and restarts ComfyUI once when it is idle (`vast_package_preview` in `smacle.py`). **To pick up, by the developers or an AI assistant, without waiting for the author:** once Stability Matrix sends `extra_data.preview_method` with each job (as SMACLE Generate's `_prompt_request` does; read by ComfyUI in `execution.py`), remove `vast_package_preview` and its call in `run_package`, and leave the `.env` clean-up (`vast_preview_env_script(None)`) in for one release so existing instances lose the line. Neither side has to wait for the other: with both in place nothing breaks, the per-job request simply wins.

**Images, and what is asked of Stability Matrix here.** Inference ends its workflow with a `PreviewImage` node (named "SaveImage"; `ComfyNodeBuilderExtensions.cs` 265-269 at 54c66e2), so every image is first written to ComfyUI's temp folder on the rented machine. Package mode removes it there a minute later (three until SMACLE 0.68.1; never while ComfyUI still has a job): the three-minute version was seen on a real instance of Vast.ai's template on 15 November 2026 ("Removed 1 image(s) older than 3 minutes from the instance's temp folder"). That is a stopgap. The route the author wants for Stability Matrix is the one Stability Matrix's developers suggested and SMACLE Generate uses by default since 0.53.0: end the workflow with `SaveImageWebsocket`, so the image comes back over the websocket and nothing is written on the instance at all. SMACLE cannot do this for Inference: Inference builds the workflow, and SMACLE never changes a workflow in transit (rule 5). It needs a change in Stability Matrix for remote backends; see "Open questions".

What a package still cannot get from this alone, and the stand-in below works around: Inference's model, VAE, text encoder, upscaler, LoRA and embedding lists and the custom-node check come from local folders only (see "More findings" and "Open questions"). In Stability Matrix 2.17.0 (d497418; read on 28 November 2026, not run), change 1 is in for every list except the VAE list: models that only the instance has stay in the lists while Inference is connected (SOURCE_REFERENCES 45). Still missing: the VAE list from the server, and "Auto" for a model without a local file, which always gets the checkpoint loader and "Default / Checkpoint" (46). The model's family can be read neither from the PC nor through ComfyUI's own API (43, 44, 47). Until that changes, the stand-in's mirror and its `.cm-info.json` files are what make Anima work with "Auto". `IsInferenceCompatible` (change 2) is still true only for ComfyUI (42).

## SMACLE for Stability Matrix: a stand-in without C# (`smacle_sm`)

*Temporary, since smacle_sm 0.11.0 a thin layer over package mode: it only adds running from a swapped `main.py`, the mirror's stand-in files and the Anima links. It goes once SM can start SMACLE as a package.*

Purpose: learn what a real package must do, by making SM's Inference work against the instance today without changing SM.

- In a ComfyUI package installed in SM, ComfyUI's `main.py` is renamed to `main_comfyui.py` and `smacle_sm_main.py` takes its place. SM "launches ComfyUI"; the stand-in runs `smacle_sm.py` from the first folder above the package that has it, which imports `smacle.py` from the same folder as a module (keys, SSH, starting ComfyUI).
- It takes SM's `--port` (default 8188), starts ComfyUI on the instance, opens the tunnel on that port and prints ComfyUI's own "To see the GUI go to: ..." line. Inference connects. **Verified on a real instance**: text to image, HiresFix, LoRAs, embeddings, upscalers.
- **Mirror**, because of the local-only lists and the list resets described above: at every launch it creates an empty stand-in file in SM's `Data\Models` for each VAE, LoRA and embedding on the instance (SM only sends the name; ComfyUI on the instance uses its real file), and per custom node a folder holding only `.git/config`. It records what it made in `.smacle_mirror.json` and only ever removes those. Verified. Switched off per launch with `--smacle-no-mirror` in the package's Extra Launch Arguments (smacle_sm 0.14.0): its stand-ins are then removed and none are made, so you see what SM finds by itself; the Anima links on the instance stay. Stability Matrix passes Extra Launch Arguments on to the stand-in (seen on 22 November 2026: an extra `--log ...` appeared in its "Launch options not used by SMACLE" line). Verified from SM the same day: off and on again.
- **Anima**: SM's Anima workflow uses `UNETLoader`, which only looks in ComfyUI's `diffusion_models`; known Anima checkpoints in `checkpoints` get a symbolic link there on the instance. Verified.
- **Live log**: ComfyUI's log on the instance appears in SM's console with an `[instance]` prefix. Verified.
- **Clean-up** (requirement 2): every minute, files older than a minute (3 until SMACLE 0.68.1) in ComfyUI's temp folder on the instance are deleted, but not while ComfyUI still has a job in its queue; SM has fetched its copy by then. Verified when it also covered the output folders; temp-only since 0.8.0 (see the finding above), not yet re-run on a real instance.
- **Maker's notes**: when a checkpoint loads for the first time in a session, the settings lines from its Civitai page are printed in the console, read only. Verified on 10 November 2026.

**Removing the stand-in** (once Stability Matrix starts SMACLE as a package and uses the remote ComfyUI's lists): first
launch it once with `--smacle-no-mirror` in Extra Launch Arguments. The mirror then removes everything it put in
Stability Matrix's folders itself (empty stand-in files, `.cm-info.json` files since 0.16.0, custom node stand-ins;
it keeps a record in the package's `.smacle_mirror.json`). Then put ComfyUI's own `main.py` back (`main_comfyui.py`).

What the stand-in cannot do, and a C# package could: show the cost line and the disclaimer inside SM, a first-launch setup, auto-filling model lists without stand-in files, cleaning up on stop.

A cleaner alternative to the PreviewImage route, suggested by Stability Matrix's developers and built into SMACLE Generate (0.43.0, opt-in, verified on a real instance): end the workflow with ComfyUI's built-in `SaveImageWebsocket` node. The finished image arrives over the websocket like a preview and nothing is written on the instance at all. SMACLE recognises final frames by the node that is currently "executing" and writes the workflow into the PNG itself (a "prompt" text chunk, as ComfyUI's SaveImage does).

## Security: design and the reviews of 10 and 22 November 2026

Design: the screen listens on 127.0.0.1 only, checks the Host header, and every POST needs a random per-session token header; ComfyUI on the instance listens on 127.0.0.1 and is reached only through the SSH tunnel; keys and tokens live in `%USERPROFILE%\.smacle\`, are never printed or logged, and are passed to the instance in a short-lived header file, never on a command line; prompts are never logged.

A full read-through found these, each reproduced with a test and fixed in 0.46.0 / smacle_sm 0.8.0:

- API key / token sent to look-alike hosts: the check was "host contains civitai / huggingface.co". Now an exact list (or a subdomain of it), on `urlparse().hostname`.
- File names from Civitai, a `Content-Disposition` header, a URL or an imported list were used unchecked in the remote path ("../"). Now `_safe_filename` everywhere, also as a last check in `_remote_path`.
- A checkpoint file name containing `$(...)` was executed on the instance by smacle_sm's Anima link (an `echo` with the name inside double quotes). Now `shlex.quote`.
- Any URL scheme was accepted for direct links. Now https only.
- No `X-Frame-Options` / `frame-ancestors` on the local pages (click-jacking). Added, with `nosniff`.
- Not security: a 503 from Civitai was remembered as "not found"; hiding prompts in the log replaced a short prompt inside other words.

Checked and found in order: path checks when bringing images home, the token being dropped on a redirect to a storage host, the local-only check on every GET, HTML escaping (sampled).

**Review of 22 November 2026 (SMACLE 0.68.1, smacle_sm 0.14.1)**, of everything since 0.46.0, with these threats in
mind: the Vast.ai machine is a stranger's (whatever comes from the instance is untrusted), other websites open in
the same browser, text from Civitai pages, odd file names. Each finding was reproduced by a check that failed before
the fix; all are in `tests/test_security.py` (with the 0.46.0 fixes, until then hand scripts) or `test_package.py`:

- Python's urllib copies an `Authorization` header to wherever a redirect points (checked with Python 3.13).
  SMACLE's requests to Civitai, Hugging Face and Vast.ai's API followed redirects that way; now the header is
  dropped when scheme, host or port change (`_SameHostAuth`). Whether these sites ever redirect elsewhere: not known.
- Maker's notes for a checkpoint added as a direct link whose address looked like a Civitai page were asked from that
  link's host, with the Civitai token. Now only a Civitai site (`_is_site`).
- Bringing images home wrote any file from the instance's output folder into the user's pictures folder (a program,
  a shortcut, a web page). Now only what ComfyUI makes (`FETCH_KINDS`); the rest stays on the instance.
- ComfyUI's log and Civitai text reached the console with escape sequences (window title, clipboard via OSC 52,
  clearing the screen). Now only colour codes, tabs and line ends (`console_safe`, in every console writer).
- The stand-in wrote a custom node's git address from the instance as is into `.git/config` on the PC (where
  Stability Matrix may run git). Now only a plain https address.
- Hardening: the SSH address from Vast.ai's API must be a plain host name or IP and a real port; both pages' `esc()`
  escapes single quotes too (no unsafe use found).

Checked and found in order: the local screen (host check, button token, frames, image route); quoting in every remote
command added since 0.46.0; tokens only through SSH's input and removed after the queue; https-only links; file
names through `_safe_filename`; the Civitai site from a fixed list. Not covered by a check: Windows' own console with
the cleaned text, and a real redirect from Civitai or Vast.ai.

**After a review of 24 November 2026 (SMACLE 0.71.0):** the automatic look-up of unknown checkpoints (0.69.0) sent
the Civitai token with every look-up by fingerprint, so Civitai could tie a user's model collection to their account,
and it could not be switched off. Now every look-up by fingerprint (`_by_hash`) asks Civitai without the token first
(the endpoint is public), and only after "not found" once more with it; the automatic look-up is on by default with
a one-time notice and a switch in the main screen (`auto_identify` setting).

Known and left open: `known_hosts_<id>` files are never removed; some helper code exists twice (the two pages, the two identify functions). Settled since: every command to the instance has a time limit (0.49.1); RES4LYF is opt-in and pinned to one commit (0.56.0).

## Proposed SM integration

- A SMACLE package class: installs the Python core (git repo + venv, like other packages) and on Launch starts it; SMACLE opens the tunnel, starts ComfyUI on the instance and prints the "ready" line, so `OnStartupComplete` fires and Inference connects to `127.0.0.1:8189`. The stand-in above shows this sequence works with SM as it is today.
- Inference then works unchanged against the remote GPU. SMACLE keeps doing what SM cannot do from the user's PC: instance control and costs, starting ComfyUI on the instance, models on the instance, bringing images home and deleting them there.

Answers from Stability Matrix's developers (7 Nov 2026): do not subclass `ComfyUI` unless the package really is ComfyUI-derived, so the Inference check should move to something like `IsInferenceCompatible` (to be agreed); a small first-launch setup (API key, SSH key) is welcome, in SM or on the Python side; previews are wanted; any port is fine; SMACLE's own small UI is fine too.

## Planned work, by estimated effort (18 November 2026)

Smallest first, as estimated by the author and his assistant (an estimate, not a measurement); anyone may pick an
item up. A is SMACLE's own work and needs nothing from Stability Matrix. B needs a change in Stability Matrix first. The
numbers changed on 18 November 2026; CHANGELOG.md 0.60.0 still uses the old ones (A1-A8).

**Taken up again in 0.81.0 (the author, 1 December 2026; dropped on 20 November): dragging an image into SMACLE
Generate fills in its settings, and SMACLE's images carry Stability Matrix's A1111-style `parameters` text, so
Inference can open them (SOURCE_REFERENCES 53-57). For Stability Matrix's side, read in its source and not run (#55):
its `parameters` text writes CFG in the number format of the chosen language, which suggests `CFG scale: 4,5` with a
decimal-comma language, a value its own parser and other programs would split at the comma. Saving images without
generation data has been possible since 0.62.0 (the tick box under "Where your images go").**

**Dropped until someone complains (the author, 18 November 2026):** opening the tunnel on Vast.ai's image takes
about half a minute longer since 0.56.0 (suspicion: the attention check imports PyTorch every time; not checked).

**Done in 0.60.0:** the "Attach SMACLE's key" section, the one-time notices (unwanted image, first batch), no desktop
button on Vast.ai's image, the model list tools (select all, undo, sorting), "Use these settings" from the maker's
notes, the Ko-fi link.

**A. SMACLE, now**
1. ComfyUI's progress bars rewritten in place in the launcher's console, like the cost line. **Done in 0.61.0**;
   Vast.ai's image does not write them into its log, and Inference shows the steps itself, so it shows only on images
   that do.
2. Linux for advanced users: a double-click starter, the `ssh-keygen` message (it speaks of Windows), the RES4LYF
   label in Firefox. **Done in 0.61.0 / 0.62.0:** `smacle.sh` (it also adds a menu entry);
   the whole way verified on Ubuntu 24.04 on 19 November 2026.
3. Every model in its own folder on the instance, whatever its Civitai type says (text encoders arrive as
   "Checkpoint"). The Anima half of the old item moved to B (B6). **Done in 0.62.0.**
4. RES4LYF: say when a newer commit exists (never install it by itself), and an explicit opt-in for the newest one. **Done in 0.62.0.**
5. **Five points from an outside review (2 December 2026)**; each gets a test that shows it before any fix. (c) and
   (d) are **done in 0.81.1**, (a), (b) and (e) **in 0.82.2** (each reproduced first: OpenSSH 9.6 client and server,
   a local web server). (a) A space in the Windows user name splits the `UserKnownHostsFile=` path in two (the reviewer saw it
   with `ssh -G`; reproduced here with a real ssh and sshd before the fix). (b) Spell out `127.0.0.1` on both sides of the tunnels' `-L`, so the local
   side never binds wider and the remote side never tries `::1` first. (c) On Linux and macOS, `~/.smacle` as
   `0o700` and its key, token and lock files as `0o600`. (d) Wait for an ssh process after ending it (no zombies,
   no lingering handles). (e) A ranged download that gets `200` instead of `206` should stop at once instead of
   fetching the whole file. The same review suggested, for the package (B11): package mode that can set itself up
   and run the automatic stop (today it stops and points to `smacle.bat`, `smacle.py` 8595, and the automatic stop
   runs only with SMACLE's own screen); SMACLE's own files (`terminal.txt`, `disclaimer_accepted.txt`) out of the
   package folder, with an optional `SMACLE_HOME` for Stability Matrix's portable mode; an explicit `package`
   subcommand. Parked by the author (3 December 2026): they only make sense once the real package exists; the launch
   contract stays as it is.

Items 1 to 4 are done or dropped (20 November 2026); item 5's five points are done (0.81.1, 0.82.2); its suggestions for the package are parked until the real package exists.
On the author's Windows PC on 3 December 2026 (a real instance): (b) seen working, for SMACLE's own tunnel and for
package mode from Stability Matrix; (a) and (e) were not put to the test there (that needs a user name with a space,
and a server that ignores parts; Civitai and Hugging Face send parts), so they rest on the reproductions here.

**B. Needs Stability Matrix first**
1. The 5 GB free-space check for Git packages (SOURCE_REFERENCES 32): small, worth knowing for a package this size.
2. Inference asking for a live preview with each job (`extra_data.preview_method`); then SMACLE's temporary `.env`
   line goes. Checked on 22 November 2026 in a test build from Stability Matrix's developers: not yet. With
   `--preview-method none` in the launch options (ComfyUI on the instance restarted without a preview), Inference
   showed no image while sampling, only the finished one; so the build does not ask per job.
3. The interrupt registration left behind after a failed run (SOURCE_REFERENCES 27-30): a suspicion from reading the
   source that affects every Stability Matrix user; worth a look. Seen again on 29 November 2026 (Anima from
   Inference through the stand-in), after several runs that failed with "clip input is invalid: None" (B4, a node
   error, one of the ways out in SOURCE_REFERENCES 28): every press of Generate brought a "Global interrupt (no prompt_id specified)" in ComfyUI's log, and once it came right after
   "got prompt", the run was stopped ("Processing interrupted") and Stability Matrix said "did not receive output
   images". Stop and Launch of the package did not help; closing Stability Matrix entirely and starting it again did,
   at once. That fits a registration that lives in Inference itself, not in the package (still not confirmed in the
   code). SMACLE sends `/interrupt` only when someone presses Stop in SMACLE Generate (`ui_gen_stop`).
4. The Anima workflow choice and the model loader getting out of step (SOURCE_REFERENCES 23-26). Seen
   again on 18 November 2026: after loading an image into Inference, the checkpoint was detected wrongly and the job
   failed at once ("clip input is invalid: None"); switching the choice from Anima to Auto and back to Anima set
   everything right (the author). Still so on 22 November 2026 in a test build from Stability Matrix's developers:
   settings filled in from an image's metadata are incomplete until Anima -> auto -> Anima. Again on 22 November
   2026 with a newly downloaded Anima checkpoint that SMACLE had just identified (0.69.0): Inference answered
   "Validation Error: No Clip Type Selected" before sending anything; Anima -> Auto -> Anima, and the image was made.
   Read in 2.17.0 (SOURCE_REFERENCES 39-40): "Auto" takes an Anima file whose name lacks "anima" as a word of its own,
   and that has no `.cm-info.json` with BaseModel "Anima", for a plain checkpoint, so no clip type is set. The
   stand-in writes that file since 0.16.0; with a real package, Stability Matrix could ask the connected ComfyUI (or
   the package) for the base model instead. Passed on to the developers on 28 November 2026, with how ComfyUI
   tells Anima by its weight names and the remote side (SOURCE_REFERENCES 43-47); their answer: useful.
   Seen again on 29 November 2026, the same evening as B3's: an Anima checkpoint went out through
   CheckpointLoaderSimple ("no CLIP/text encoder weights in checkpoint", "clip input is invalid: None") while Workflow
   said Anima, and Anima -> Auto -> Anima did not help this time, several tries. Stop and Launch of the package did:
   after it, the text encoder was loaded on its own again (the Anima route). This stood on its own: the image-to-video
   runs of that day (B12) were much earlier, and Stability Matrix had been started again since. The runs that failed
   here are the kind that leave B3's interrupt behind, which fits B3 following. After the full restart of Stability
   Matrix, a long run of text-to-image images while switching between three Anima checkpoints went without trouble
   (the author, 29 November 2026; observations, not traced in the code).
   Also on 22 November 2026, an Anima "all-in-one" checkpoint (its own VAE and a slightly altered Qwen3-0.6b text
   encoder inside, per its maker): with Workflow "Auto", Inference detected "Default / Checkpoint", sent
   CheckpointLoaderSimple, and ComfyUI loaded model, text encoder (1136 MB, fp16, from the file itself) and VAE from
   the checkpoint; the image was made. With "Anima" it asks for a separate text encoder (UNETLoader through the
   stand-in's link), so the maker's own encoder is not used. Both routes work; the stand-in's link does not stand in
   the way of "Auto".
5. Cost information inside Inference, only if the console line is not enough.
6. Diffusion models on their own (Anima, Flux, Z-Image and the like: a model without its own text encoder and VAE)
   recognised and moved to the diffusion-model folder instead of linked, so Stability Matrix no longer lists them twice.
   Not limited to Anima (the author, 19 November 2026).
   Needs B7 and B9: today Inference finds Anima only through the stand-in's link (verified on a real instance on
   15 November 2026); moving the file before Stability Matrix lists the instance's own models would, by our reading
   (not tested), break Inference with Anima.
7. Inference keeps models that exist only on the remote ComfyUI, and works with packages that are not ComfyUI
   (`IsInferenceCompatible`). In progress on their side.
   **A question for the developers (29 November 2026).** Your list of 29 November says that on your current code
   the checkpoint list is kept while connected, but diffusion models, text encoders, VAEs and upscalers are not. In
   public `main` (3e85ca6) we read otherwise: `ResetToLocal` keeps server-only entries while connected for the UNet
   list (`InferenceClientManager.cs` 742-748), the text encoder list (750-756) and the upscaler list (793-801); only
   the VAE list is local-only (`vaeModelsSource.EditDiff`, 704-707). The same was passed on for 2.17.0 on
   28 November (SOURCE_REFERENCES 45). Do you mean another place, or does your current code differ? Read, not run;
   SOURCE_REFERENCES 45 waits for the answer.
8. `SaveImageWebsocket` in Inference, so nothing is left on the instance (what it takes: "Open questions" below).
9. More lists from the connected ComfyUI (VAEs, LoRA / embedding suggestions, custom nodes); then the stand-in files
   go entirely.
10. Stability Matrix's model browser downloading to the instance when SMACLE is the backend ("Open questions").
11. The SMACLE package class in C# (installs the repository, starts `smacle.py --port`, waits for the ready line):
    it needs B7. Then the `main.py` swap and `smacle_sm` go. The developers offered to take a pull request; the
    author leaves the class to them (29 November 2026). Their order, as they gave it on 29 November: B7 first (both
    halves), then the package class, B9 and B8 later. A package needs the repository to be public, since Stability
    Matrix installs packages from GitHub; that is the author's decision.
    On SMACLE's side, suggested in an outside review on 2 December 2026 and parked by the author until the real package exists (A5): package mode that
    sets itself up when there is no key or instance yet, SMACLE's own files out of the package folder, and an
    optional `SMACLE_HOME` the class could set for Stability Matrix's portable mode.
12. **Every input image against a ComfyUI on Linux: image-to-video, ControlNet, IP-Adapter, image-to-image**
    (seen by the author on 29 November 2026, Wan 2.2 image-to-video from Inference through the stand-in;
    SOURCE_REFERENCES 50-51). The upload works: the image reaches the instance's `input/Inference/` through
    ComfyUI's `/upload/image`. But `LoadImage` is then told `Inference\<name>.png`, and ComfyUI on Linux looks for one
    file with a backslash in its name: "Invalid image file: Inference\c97....png". The name is built with
    `Path.Combine` in two helpers: `ImageSource.GetHashGuidFileNameCached("Inference")` (`Models/ImageSource.cs`
    309-312), used by image-to-video (`InferenceImageToVideoViewModel.cs` 73, the job that failed), SVD
    image-to-video (`InferenceSvdImageToVideoViewModel.cs` 142), ControlNet (`ControlNetCardViewModel.cs` 113,
    `Modules/ControlNetModule.cs` 51) and IP-Adapter (`Modules/IPAdapterModule.cs` 48); and
    `ComfyNodeBuilderExtensions.cs` 129 and 185-186 (image-to-image and its mask). A `/` in those two places would
    fix all of them (Windows accepts it too). *Correction of 29 November 2026: this item first named only
    `ComfyNodeBuilderExtensions.cs`; the image-to-video job goes through `ImageSource.cs`.* SMACLE cannot fix this
    without changing the workflow on its way or patching ComfyUI on the instance, which it does not do (rule 5).
    The same job also needed a CLIP Vision model on the instance (SOURCE_REFERENCES 49); SMACLE can download one
    since 0.78.0. Inference's own download entries in that list would go to the local Models folder instead (B10).
13. **Input images left on the instance.** What Inference uploads stays in the instance's `input/Inference/` after
    the job; SMACLE's clean-up only covers `temp`. That goes against "nothing left on the rented machine" (README,
    rules). ComfyUI has no call to delete an input file (SOURCE_REFERENCES 52), so Stability Matrix cannot remove its
    uploads through ComfyUI; SMACLE's package-mode clean-up could take `input/Inference/` too. To be decided
    with the developers (the author, 29 November 2026).
14. **The number format of the `parameters` text** (read in the source at 3e85ca6, not run; SOURCE_REFERENCES 54-55).
    Stability Matrix writes its A1111-style text with string interpolation and reads CFG back with `double.Parse`,
    both in the thread's number format, which by default follows the language chosen in Stability Matrix
    (`Cultures.cs` 110-133, `Settings.cs` 20). Suspicion: with a decimal-comma language, CFG 4.5 is written
    `CFG scale: 4,5`; the fields line is split at commas, so A1111, Forge, Civitai, SMACLE, and Stability Matrix in
    another language would read it wrongly. To check: set Stability Matrix to such a language, make an image with CFG
    4.5, and look at its `parameters` text. If confirmed, `CultureInfo.InvariantCulture` in both places would fix it.
    SMACLE reads `parameters-json` first for this reason (0.81.0).

**Answered on 18 November 2026:** does Stability Matrix's console show the cost line as one updating line? Yes. In
package mode through the stand-in, after the last other line at 18:36 the console showed a single cost line reading
18:41, with no lines for the minutes between (the author's screenshot). The `\r` rewrite works there
(SOURCE_REFERENCES 31).

**Seen on 18 November 2026 (for the developers):** restarting ComfyUI in Stability Matrix after downloading LoRAs
to the instance through SMACLE gave Stability Matrix's "An unexpected error occurred": `ArgumentOutOfRangeException`
("Index was out of range") in `Avalonia.Controls.Selection.SelectedItems.GetEnumerator`, from
`InternalSelectionModel.OnSourceCollectionChangeFinished`. Stability Matrix offered "Continue". Not traced; a
suspicion only: a list that changes under a selection (for example the stand-in's mirror files for the new LoRAs
appearing at the restart). The author has the full details ("Copy Details" and the zipped logs).

**Seen again on 22 November 2026:** the same exception, from the same place
(`InternalSelectionModel.OnSourceCollectionChangeFinished` -> `SelectedItems.GetEnumerator` -> `List.get_Item`), this
time right after pressing Stop on the package in Stability Matrix (Stability Matrix's Sentry ID `3601d804`). At Stop
the stand-in changes nothing in Stability Matrix's folders: its mirror adds and removes stand-in files only while a
launch starts (`mirror` and `_mirror_files` in `smacle_sm.py`; read in the source). So the earlier suspicion (mirror
files appearing) does not fit this case. Not traced further; for the developers. Again on 22 November 2026 after Stop, in a test
build from Stability Matrix's developers (Sentry ID `2412de86`; the trace now also shows
`Avalonia.Controls.ItemsSourceView.GetAt` before `SelectedItems.GetEnumerator`).

**Seen on 22 November 2026, explained the same day:** an Anima checkpoint
(diffusion model only, no CLIP or VAE inside) on the instance that SMACLE did not know showed in Inference's model
picker with its file name under its name, and Inference sent CheckpointLoaderSimple; ComfyUI failed with "clip input
is invalid: None". Anima checkpoints SMACLE knows (base model from Civitai) work: the stand-in links them into
`diffusion_models` and mirrors a stand-in file in `Data\Models\DiffusionModels`, and Inference then uses the Anima
workflow with UNETLoader. Whether the picker's file-name line means "no metadata" was not checked in Stability
Matrix's source. Explained: the instance no longer had that checkpoint; two empty stand-ins from 18 November, which
the mirror's record had forgotten, made Stability Matrix offer it anyway (smacle_sm 0.13.4 cleans such files up; seen
working). After downloading it to the instance, Inference made images with it. Still true for a remote backend:
Inference deciding the loader from what the connected ComfyUI reports (`/object_info`) would make the stand-in files
unnecessary (B7, B9).

## Open questions

**Important to the author: Stability Matrix's model browser and a remote backend.** When SMACLE is the backend, everything runs in the cloud, so a model downloaded through Stability Matrix's own model browser (Civitai / Hugging Face) belongs on the instance, not in the local Models folder, where the instance cannot use it and it only takes disk space. It should then also appear in SMACLE's model list, so SMACLE can place it on the instance. The author considers this the right way of working for a remote backend, not an extra. Two ways seem possible; nothing has been looked into yet:
1. Stability Matrix lets the package provide a download target (or hands the download over to the package) when a remote backend is connected.
2. Stability Matrix lets SMACLE see such downloads (a hook, an event, or a file it can watch), and SMACLE catches them and offers them for the instance.

Which would the developers prefer, or is there a better way?

- `unetModelsSource` in `ResetSharedProperties`: would the SM developers take the same `if (!IsConnected)` guard there as for checkpoints? (Details under "More findings".)

- Inference reads the VAE list, the LoRA / embedding prompt completion and custom nodes from local folders only, and resets several other lists to local-only on every index refresh. For a remote backend, would the SM developers rather have Inference ask the connected ComfyUI (`/object_info`), or is a package-provided list the better fit? The stand-in's empty files are a workaround, not a proposal.
- Would Inference send `extra_data.preview_method` with each job? Then the live preview works on any remote ComfyUI however it was started, and SMACLE's temporary `.env` route (see "Package mode") can go.
- What `SaveImageWebsocket` would take in Inference (read in the source, not run; SOURCE_REFERENCES 33, 34, C7): the node sends the final image exactly like a preview, leaves nothing in ComfyUI's history and adds no metadata, while `ComfyClient` treats every binary message as a preview and takes final images only from the history. So Inference today would show the final image as a passing preview and then report "No output". Needed: (1) recognise the final frame, for example by the node that is executing when it arrives (the `SaveImageWebsocket` node), as SMACLE Generate does; (2) keep that image as the result instead of looking in the history; (3) write the workflow into the image itself. SMACLE Generate does all three (verified on real instances); its code can serve as the example.
- **Important to the author:** would Inference end its workflow with `SaveImageWebsocket` for a remote backend, so nothing is left on the rented machine? Today SMACLE cleans ComfyUI's temp folder after three minutes instead (see "Package mode"); SMACLE Generate already works this way.
- In the SM route the cost line, the disclaimer and the one-time first-start notice must stay visible; today they only exist on SMACLE's own screen.

- Maker's recommended settings (from the model's Civitai page): SMACLE shows them read-only. The C# package could fill Inference's fields with them, but unannounced that can feel invasive. Proposal: an opt-in flag, off by default, with a clear notice whenever it applies. Is this wanted in Inference at all?

- Moving SM's Inference checks to `IsInferenceCompatible`: how would the SM developers like that change?
- A live cost line while generating in Inference (cost per hour, spent this session, hours of balance left, auto-stop countdown, auto top-up state), subtle until something needs attention: where could it live in SM's Inference UI?
- How SM should handle a package whose "install" is mainly configuration (API key, SSH key) rather than a large download.
- How SMACLE's extras (models on the instance, costs, automatic stop) should surface inside SM, or stay in SMACLE's own screen.
