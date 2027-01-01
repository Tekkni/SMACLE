# SMACLE - developer brief

SMACLE ("Surely Making Artificially Created Legends Exciting"; it used to stand for "Stability Matrix Cloud Edition", dropped on request of the Stability Matrix developers because it read like their own product) lets you use a ComfyUI that runs on a rented cloud GPU (currently Vast.ai) from your own PC, through a private SSH tunnel. The long-term aim is a Stability Matrix (SM) package, so SM Inference works against the remote GPU as if it were a local ComfyUI. Until then SMACLE is a standalone tool with its own small screen.

This brief is self-contained: the idea, what works today, what was learned, and the proposed SM integration. **Since SMACLE 0.98.0 the repository no longer ships the stand-in `smacle_sm`** (see "SMACLE for Stability Matrix" below, now history; its files are in the git history up to 0.97.0): where this brief says the stand-in does something, that was true up to 0.97.0, and it is what a real package would have to do instead. The current versions are in AGENTS.md ("State on ...") and at the top of CHANGELOG.md and CHANGELOG_SM.md. All 0.x versions are work in progress; the repository goes public with a 0.98.x version (12 December 2026), and 1.0.0 followed on 18 December 2026.

SMACLE is written with AI assistants under the direction of its author, who tests on real instances: Claude (by Anthropic) until 31 December 2026, and since 1 January 2027 DeepSeek V4.1 Flash, in OpenCode. Every claim below says where it comes from; what was only tested with simulated instances is marked as such.

## Goal and requirements

- In SM's package list, SMACLE sits next to ComfyUI. Want cloud computing in Inference? Launch SMACLE instead of a local ComfyUI.
- Two firm user requirements: (1) the Inference feature set, at least multiple LoRAs with their own strength and embeddings; (2) generations end up on the user's PC and are deleted on the cloud instance, with a live preview and a way to stop a generation.
- ComfyUI on the instance is never exposed to the internet (it has no authentication). All traffic goes through a private SSH tunnel; ComfyUI listens on 127.0.0.1 there.
- Design rule: end users never need cmd or a terminal. The `smacle` CLI is a development and testing harness only; everything a user needs is in a GUI.
- Renting is done by hand on the Vast.ai website. SMACLE never rents; if renting is ever added, it must never be automatic.
- Assume good will. There is intent and there is human error: a model takes text literally, and negative prompts, LoRAs and embeddings never give full control. So:
  - what users type is never logged or exported;
  - images stay on the user's own PC only (as few copies as possible, nothing left on the rented host), and an unwanted result is simply deleted with nothing kept elsewhere. That is an aim, not a guarantee (the author, 13 December 2026): a mistake in the code, something missed or a leftover temporary file can break it.
- Transparency rather than perfection: costs and risks are shown (GPU while running, storage always, bandwidth per GB), the user stays responsible. A disclaimer is accepted once at first start and stays at the bottom of every page.

## Architecture

1. **Python core** (`smacle.py` plus `smacle_pages.py` for the screen's pages since 0.98.3 and `smacle_kobold.py` for KoboldCpp since 1.0.0, standard library only, nothing to install), started by double-clicking a small `.bat`. It serves its own screen on `http://127.0.0.1:8190` (stdlib `http.server`; every POST needs a random per-session token header, the Host header is checked).
2. **C# package in SM** (not built yet): installs and launches the Python core, so Inference connects to it like any running ComfyUI. Stability Matrix's developers confirmed this has to be C#. Until then SMACLE is used on its own screen; a stand-in without any C# proved the route until 0.97.0 (history: see "SMACLE for Stability Matrix" below).
3. **SMACLE Generate** (built, a stopgap): a basic text-to-image page inside SMACLE, so the tool is useful on its own. The package route must work with SM Inference itself, including its future versions, not re-implement it.

Local ports: 8188 = a local ComfyUI (left free), 8189 = ComfyUI tunnel, 8190 = SMACLE's screen, 5001 = the tunnel to KoboldCpp (1.0.0, only while KoboldCpp is used; 127.0.0.1 on both sides, KoboldCpp itself started with `--host 127.0.0.1`). (8191 was the tunnel to the desktop of the Stability Matrix image, gone since 0.65.0.)

Files on the user's PC: `%USERPROFILE%\.smacle\` holds the Vast.ai API key, SMACLE's own SSH key pair, optional Civitai / Hugging Face tokens and `settings.json` (settings and the model list; written atomically, one change at a time). These are never printed or logged. `terminal.txt` next to the script is a troubleshooting log (the home folder is shown as `~`); it can contain instance numbers, addresses and model names, so read it before sharing it.

## What works (verified on a real Vast.ai instance unless noted)

- **Instances**: list, start, stop, delete (typed confirmation). Costs: balance, spending this session, cost per hour, hours of balance left, auto top-up state, and a pop-up when the balance would last less than N hours.
- **Automatic stop** (opt-in): an instance with no ComfyUI work and no model download for N minutes is stopped (since 1.1.2 at least 30 minutes while ComfyUI has not answered yet; tested with a simulated instance only). Verified; downloads counting as activity is new in 0.40.0 and tested locally.
- **Tunnel and ComfyUI**: SMACLE opens the tunnel and makes sure ComfyUI runs on the instance (on Vast.ai's template a service: `supervisorctl start/restart comfyui`), with an attention flag (e.g. `--use-sage-attention`) only when that Python package can be imported. Optional: installs the RES4LYF custom nodes before the start. "Restart ComfyUI", a live log and the attention in use are shown.
- **Requirement 2**: finished images are copied home (tar over `ssh -T`, size check per file) and only then deleted on the instance.
- **Later additions** (0.41 - 0.46, see CHANGELOG.md): a model-page link and Civitai look-up for LoRAs that are not in the list; "Maker's notes" (the settings lines of a model's Civitai page, read only); "Send images straight here" (websocket save); prompts scrubbed from the log; Vast.ai's template as a second kind of instance (the only one since 0.65.0); the security fixes.
- **SMACLE Generate**: model, prompt, negative prompt, several LoRAs (trigger words from Civitai, slider LoRAs), embeddings, optional separate text encoder and VAE (Anima-type checkpoints have none inside), sampler settings, batches, live preview over ComfyUI's websocket, stop. The workflow is built in code per generation, as SM does. Suggested settings per base model say where they come from (model cards are linked).
- **Models**: a model list (Civitai, Hugging Face or direct links; import of a `models.conf` list or of links in text) that is downloaded straight onto the instance into ComfyUI's own `models/<folder>` folders. A small downloader runs on the instance (4 range connections, resume, a silent connection is dropped after 30 s and resumed with a fresh signed link). A test download from Civitai reached 17.6 MB/s. Cancel, "Stop all downloads", checks for free disk space, and a check before deleting an instance that can identify unknown model files by SHA256 on Civitai.
- **Civitai panel** in Generate: search and browse (with the API key: your favourites), filter by base model and type, "Get" adds and downloads.
- **Since then**: README.md ("What SMACLE does", and "What works, and how sure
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

Verified on real instances since 11 November 2026 (what and when: CHANGELOG.md, summed up in AGENTS.md). Known gaps: `/workspace` and port 18188 are fixed values in SMACLE although the image lets both be changed (`WORKSPACE`, `COMFYUI_ARGS`). Whether the template leaves a large download cache on the instance (as Stability Matrix's install did, about 23 GB of uv cache) was not looked at.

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

**Read this first.** Everything below was read in the public repository at that commit. The author runs a development build of Stability Matrix (2.17.0-dev.3+812b9d8 until it updated itself on 13 November 2026; the newer version was not recorded). Commit 812b9d8 is public (in tag v2.17.0), but whether the build was exactly that commit is not known, so the code that actually ran may differ. Each statement was re-checked on 11 November 2026 by searching the cloned source; exact files and line numbers, what was observed on the real build, and what was corrected are in `SOURCE_REFERENCES.md`. Where that file and this text disagree, that file wins.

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

- **No `main.py` swap, no stand-in files in the Models folder: ticked = done on SMACLE's side.** SMACLE now starts as a package by itself (`python smacle.py --port <port>`, see "Package mode" below), with nothing written into Stability Matrix's folders. Verified on a real instance of Vast.ai's template, launched from Stability Matrix (so far through the stand-in, which only called package mode and was removed in 0.98.0): tunnel, ready line, Inference with the Anima workflow and HiresFix, live preview, live log, maker's notes, temp-folder clean-up. Two things remain, and both are on Stability Matrix's side:
  1. A Stability Matrix package that starts `smacle.py --port <port>` itself. (The `main.py` swap and `smacle_sm_main.py` went with the stand-in in 0.98.0; until the package exists this repository has no route into Inference.)
  2. Inference filling its model, VAE, text encoder, upscaler, LoRA and embedding lists and its custom-node check from the connected ComfyUI (`/object_info`) instead of local folders only. The stand-in files (`smacle_sm`'s mirror) went with the stand-in in 0.98.0; with this, a real package would not need them. Details under "SM source findings" and "Open questions".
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
| Start | `python smacle.py --port <port>` (the same: `python smacle.py package --port <port>`). Standard library only. Since 0.98.3 `smacle.py` imports `smacle_pages.py` from its own folder (it puts that folder on the import path itself, also with `python -I` or another working folder): a package must install all of SMACLE's files together (`smacle_pages.py` since 0.98.3, `smacle_kobold.py` since 1.0.0; without the last one SMACLE runs without its KoboldCpp section), as a git checkout of a tag does. Other `--` options are accepted and listed as not used. |
| Ready | SMACLE prints `To see the GUI go to: http://127.0.0.1:<port>` on standard output once ComfyUI on the instance answers through the tunnel (`/system_stats`). The same words ComfyUI prints itself, so SM's ComfyUI ready check needs no change. ComfyUI's own ready line from the instance's log is reworded before it is shown. |
| While running | Since SMACLE 0.77.1 every line carries a mark at its start, so the two sources can be told apart without colours (Stability Matrix's console shows none, SOURCE_REFERENCES 48): `<< [instance] ` for ComfyUI's log on the instance, `>> [SMACLE]   ` for everything SMACLE itself prints; the ready line, empty lines and the new-launch banner (which explains the marks) are not marked. Until 0.77.0 the lines started with the bare words. `[instance]` lines: ComfyUI's log on the instance, live. `[SMACLE]` lines: maker's notes when a model loads (read only), the attention in use, the temp-folder clean-up, and (since 0.58.0) a cost line at the bottom, rewritten in place once a minute with a leading carriage return (GPU and price, spent since the launch, balance, auto top-up, automatic stop). |
| Stop | End the process (SM's `Process.Kill(true)` is fine). The tunnel closes; ComfyUI keeps running on the instance. |
| Failure | Exit code 1 and one sentence on standard error (since 0.77.2 starting with the `>> [SMACLE]   ` mark) (no API key yet, no running instance, ComfyUI missing, port in use). |
| Needs | SMACLE's API key and SSH key in `%USERPROFILE%\.smacle\` (set up once on SMACLE's own screen), and a running instance. SMACLE never rents one. |

Which instance: the first running one with SSH (with several, the console says which). Port: any; Inference connects to the package's `--port` launch argument (see "More findings" below). Tested with a simulated instance (`tests/test_package.py`). Seen from SM on a real instance only through the stand-in, which calls package mode (CHANGELOG.md, CHANGELOG_SM.md); not yet started directly by a launcher. Started by hand on a real instance on 13 December 2026 (`python smacle.py --port 8200` from a `.bat`): the marked lines, the tunnel on the given port, the ready line and, after Ctrl+C, the line "Tunnel closed ... ComfyUI keeps running on the instance" were seen in the log (CHANGELOG.md, 0.98.5).

**Which files ran (0.96.3, 0.98.3).** Once ComfyUI answers after a start or restart (SMACLE's own tunnel, "Restart ComfyUI", and package mode right before the ready line), the log gets one line: `ComfyUI on instance ... is up: version ..., attention ..., live preview ..., GPU ...; SMACLE <version> (file XXXXXXXX, pages YYYYYYYY, kobold ZZZZZZZZ)`. The three codes are the first 8 hex digits of the SHA256 of `smacle.py`, of `smacle_pages.py` and (1.0.0) of `smacle_kobold.py` ("kobold missing" without it). They exist because a version number alone cannot say which copy ran: on 17 November 2026 a file copy was reported as written while the old file stayed, and an old version was tested without anyone knowing. The codes change with any change to one of the files. They are only logged (nothing is sent anywhere, no behaviour depends on them), they say which files ran and not that those work, and no release lists the expected codes: to compare, work out the SHA256 of your own copy. A test report, an issue and a "Seen" line should therefore carry this line (`comfy_up_report`, `OWN_FILE_HASH`, `PAGES_FILE_HASH`, `KOBOLD_FILE_HASH` in `smacle.py`).

**Live preview (temporary, SMACLE 0.55.0).** Inference does not ask ComfyUI for a preview with each job; it relies on ComfyUI having been started with `--preview-method`. Vast.ai's image starts ComfyUI without it, so package mode passes the launcher's `--preview-method` on through a marked line in the image's `/workspace/.env` and restarts ComfyUI once when it is idle (`vast_package_preview` in `smacle.py`). Since 0.98.1 the check once ComfyUI answers (`settle_attention`) also looks at the preview flag on ComfyUI's own start arguments, because on a new instance the service can read `.env` before the line is there (read in the source, not yet seen on a real instance); one restart covers it and the attention flag. **To pick up, by the developers or an AI assistant, without waiting for the author:** once Stability Matrix sends `extra_data.preview_method` with each job (as SMACLE Generate's `_prompt_request` does; read by ComfyUI in `execution.py`), remove `vast_package_preview` and its call in `run_package`, and leave the `.env` clean-up (`vast_preview_env_script(None)`) in for one release so existing instances lose the line. Neither side has to wait for the other: with both in place nothing breaks, the per-job request simply wins.

**Images, and what is asked of Stability Matrix here.** Inference ends its workflow with a `PreviewImage` node (named "SaveImage"; `ComfyNodeBuilderExtensions.cs` 265-269 at 54c66e2), so every image is first written to ComfyUI's temp folder on the rented machine. Package mode removes it there a minute later (three until SMACLE 0.68.1; never while ComfyUI still has a job): the three-minute version was seen on a real instance of Vast.ai's template on 15 November 2026 ("Removed 1 image(s) older than 3 minutes from the instance's temp folder"). That is a stopgap. The route the author wants for Stability Matrix is the one Stability Matrix's developers suggested and SMACLE Generate uses by default since 0.53.0: end the workflow with `SaveImageWebsocket`, so the image comes back over the websocket and nothing is written on the instance at all. SMACLE cannot do this for Inference: Inference builds the workflow, and SMACLE never changes a workflow in transit (rule 5). It needs a change in Stability Matrix for remote backends; see "Open questions".

What a package still cannot get from this alone, and the stand-in below (removed in 0.98.0) worked around: Inference's model, VAE, text encoder, upscaler, LoRA and embedding lists and the custom-node check come from local folders only (see "More findings" and "Open questions"). In Stability Matrix 2.17.0 (d497418; read on 28 November 2026, not run), change 1 is in for every list except the VAE list: models that only the instance has stay in the lists while Inference is connected (SOURCE_REFERENCES 45). Still missing: the VAE list from the server, and "Auto" for a model without a local file, which always gets the checkpoint loader and "Default / Checkpoint" (46). The model's family can be read neither from the PC nor through ComfyUI's own API (43, 44, 47). Until that changes, the stand-in's mirror and its `.cm-info.json` files are what make Anima work with "Auto". `IsInferenceCompatible` (change 2) is still true only for ComfyUI (42).

## SMACLE for Stability Matrix: a stand-in without C# (`smacle_sm`), removed in 0.98.0

*History. The stand-in was removed from the repository in SMACLE 0.98.0 (12 December 2026, the author's decision, before the repository went public); its last version was 0.16.1 and its files are in the git history up to 0.97.0. It was a thin layer over package mode (since smacle_sm 0.11.0): it only added running from a swapped `main.py`, the mirror's stand-in files and the Anima links. This section is kept because it says what a real Stability Matrix package, or a small change in Stability Matrix, has to do instead.*

Purpose: learn what a real package must do, by making SM's Inference work against the instance today without changing SM.

- In a ComfyUI package installed in SM, ComfyUI's `main.py` is renamed to `main_comfyui.py` and `smacle_sm_main.py` takes its place. SM "launches ComfyUI"; the stand-in runs `smacle_sm.py` from the first folder above the package that has it, which imports `smacle.py` from the same folder as a module (keys, SSH, starting ComfyUI).
- It takes SM's `--port` (default 8188), starts ComfyUI on the instance, opens the tunnel on that port and prints ComfyUI's own "To see the GUI go to: ..." line. Inference connects. **Verified on a real instance**: text to image, HiresFix, LoRAs, embeddings, upscalers.
- **Mirror**, because of the local-only lists and the list resets described above: at every launch it creates an empty stand-in file in SM's `Data\Models` for each VAE, LoRA, embedding, diffusion model (since smacle_sm 0.9.0; with a `.cm-info.json` since 0.16.0), text encoder and upscaler (since 0.9.1) on the instance (SM only sends the name; ComfyUI on the instance uses its real file), and per custom node a folder holding only `.git/config`. It records what it made in `.smacle_mirror.json` and only ever removes those. Verified. Switched off per launch with `--smacle-no-mirror` in the package's Extra Launch Arguments (smacle_sm 0.14.0): its stand-ins are then removed and none are made, so you see what SM finds by itself; the Anima links on the instance stay. Stability Matrix passes Extra Launch Arguments on to the stand-in (seen on 22 November 2026: an extra `--log ...` appeared in its "Launch options not used by SMACLE" line). Verified from SM the same day: off and on again.
- **Anima**: SM's Anima workflow uses `UNETLoader`, which only looks in ComfyUI's `diffusion_models`; known Anima checkpoints in `checkpoints` get a symbolic link there on the instance. Verified.
- **Live log**: ComfyUI's log on the instance appears in SM's console with an `[instance]` prefix. Verified.
- **Clean-up** (requirement 2): every minute, files older than a minute (3 until SMACLE 0.68.1) in ComfyUI's temp folder on the instance are deleted, but not while ComfyUI still has a job in its queue; SM has fetched its copy by then. Verified when it also covered the output folders; temp-only since 0.8.0 (see the finding above), and seen working that way on real instances since (CHANGELOG.md).
- **Maker's notes**: when a checkpoint loads for the first time in a session, the settings lines from its Civitai page are printed in the console, read only. Verified on 10 November 2026.

**Removing the stand-in** (once Stability Matrix starts SMACLE as a package and uses the remote ComfyUI's lists): first
launch it once with `--smacle-no-mirror` in Extra Launch Arguments. The mirror then removes everything it put in
Stability Matrix's folders itself (empty stand-in files, `.cm-info.json` files since 0.16.0, custom node stand-ins;
it keeps a record in the package's `.smacle_mirror.json`). Then put ComfyUI's own `main.py` back (`main_comfyui.py`).

What the stand-in cannot do, and a C# package could: show the cost line and the disclaimer inside SM, a first-launch setup, auto-filling model lists without stand-in files, cleaning up on stop.

A cleaner alternative to the PreviewImage route, suggested by Stability Matrix's developers and built into SMACLE Generate (0.43.0; the default since 0.53.0; verified on a real instance): end the workflow with ComfyUI's built-in `SaveImageWebsocket` node. The finished image arrives over the websocket like a preview and nothing is written on the instance at all. SMACLE recognises final frames by the node that is currently "executing" and writes the workflow into the PNG itself (a "prompt" text chunk, as ComfyUI's SaveImage does).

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

- A SMACLE package class: installs the Python core (git repo + venv, like other packages) and on Launch starts it; SMACLE opens the tunnel, starts ComfyUI on the instance and prints the "ready" line, so `OnStartupComplete` fires and Inference connects to `127.0.0.1:8189`. The stand-in (removed in 0.98.0, history below) showed that this sequence works with SM as it was in 2026.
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
   and run the automatic stop (today it stops and points to `smacle.bat`, in `_run_package` in `smacle.py`, and the automatic stop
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
   **Released as fixed in Stability Matrix 2.17.1** (its CHANGELOG at tag v2.17.1: generations that stopped right after
   an earlier failed one; SOURCE_REFERENCES 122). Not tried by SMACLE's author or assistant.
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
   **Seen on 8 December 2026** (the author, a test build from Stability Matrix's developers, through the stand-in;
   "Stop" and "Launch" are the package's buttons in Stability Matrix; `--smacle-no-mirror` is the stand-in's launch
   argument that makes no stand-in files and removes its own):
   - *Text encoders and upscaler.* With the mirror on, the stand-in's 0-byte files were in `Data\Models\TextEncoders`
     and Inference listed those two text encoders. With `--smacle-no-mirror`, after a full restart of Stability
     Matrix, `Data\Models\TextEncoders` and `Data\Models\ESRGAN` empty: Inference still listed the instance's two
     text encoders and its upscaler as present (no download icon), the upscaler in both HiresFix and Upscaler. So in
     that build these two lists keep what only the connected ComfyUI has, and the stand-in's files for them are not
     needed there.
   - *VAE.* With `--smacle-no-mirror`, after a full restart, `Data\Models\VAE` empty: the instance's `qwen_image_vae`
     was not in Inference's VAE list, which showed only "Default" and two MiniMax VAEs from Stability Matrix's own
     built-in download list (`RemoteModels.cs` 389-410, `VaeModelFiles` at 413, public `main` at 3e85ca6; SOURCE_REFERENCES 81). That fits
     public `main`, where the VAE list is the local index plus that built-in list (`InferenceClientManager.cs`
     703-712), so the stand-in's VAE files are still needed. Checked again without a restart: Stop and Launch, closing
     Inference's project tab and opening a new one, and `qwen_image_vae` was again missing; with the mirror back on
     (Stop and Launch, its 0-byte stand-in in `Data\Models\VAE`, again a new tab) it was in the list.
   - *"Auto" workflow.* It did not work with `--smacle-no-mirror` and did with the mirror on (checked again twice
     on another instance). The mirror was the only difference between the runs; the stand-in's `.cm-info.json` is the
     likely reason (it is how "Auto" knows an Anima model, read in Stability Matrix 2.17.0, B4), not isolated further.
   - Not checked: diffusion models, LoRAs, embeddings.
   - For the question above: in that test build the text encoder and upscaler lists kept the instance's models and
     the VAE list did not, which fits our reading of public `main` (3e85ca6) rather than "not kept". Whether the
     test build's code is the same as `main` here is not known, and diffusion models were not checked.
8. `SaveImageWebsocket` in Inference, so nothing is left on the instance (what it takes: "Open questions" below).
9. More lists from the connected ComfyUI (VAEs, LoRA / embedding suggestions, custom nodes); with these a real package
   needs no stand-in files at all (the stand-in itself is gone since 0.98.0).
10. Stability Matrix's model browser downloading to the instance when SMACLE is the backend ("Open questions").
11. The SMACLE package class in C# (installs the repository, starts `smacle.py --port`, waits for the ready line):
    it needs B7. (The `main.py` swap and `smacle_sm` are already gone since 0.98.0.) The developers offered to take a pull request; the
    author leaves the class to them (29 November 2026). Their order, as they gave it on 29 November: B7 first (both
    halves), then the package class, B9 and B8 later. A package needs the repository to be public, since Stability
    Matrix installs packages from GitHub; the author decided on 12 December 2026 that it goes public with a 0.98.x version.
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
    **Seen fixed on 7 and 8 December 2026 in a test build from Stability Matrix's developers** (the author, through
    the stand-in): an inpaint and Wan 2.2 image-to-video from Inference both worked on Vast.ai's template.
    **Released as fixed in Stability Matrix 2.17.1** (its CHANGELOG at tag v2.17.1 names image-to-image,
    image-to-video, ControlNet and IP-Adapter; SOURCE_REFERENCES 122). Not tried with the released version.
13. **Input images left on the instance.** What Inference uploads stays in the instance's `input/Inference/` after
    the job; SMACLE's clean-up only covers `temp`. That goes against the aim "nothing left on the rented machine" (README,
    rules). ComfyUI has no call to delete an input file (SOURCE_REFERENCES 52), so Stability Matrix cannot remove its
    uploads through ComfyUI; SMACLE's package-mode clean-up could take `input/Inference/` too. To be decided
    with the developers (the author, 29 November 2026).
    **Seen on 8 December 2026** (the author, in a test build from Stability Matrix's developers, through the
    stand-in): after an image-to-image job from Inference, its input image was still in
    `/workspace/ComfyUI/input/Inference/` on the instance; deleting the instance removed it.
14. **The number format of the `parameters` text** (read in the source at 3e85ca6, not run; SOURCE_REFERENCES 54-55).
    Stability Matrix writes its A1111-style text with string interpolation and reads CFG back with `double.Parse`,
    both in the thread's number format, which by default follows the language chosen in Stability Matrix
    (`Cultures.cs` 110-133, `Settings.cs` 20). Suspicion: with a decimal-comma language, CFG 4.5 is written
    `CFG scale: 4,5`; the fields line is split at commas, so A1111, Forge, Civitai, SMACLE, and Stability Matrix in
    another language would read it wrongly. To check: set Stability Matrix to such a language, make an image with CFG
    4.5, and look at its `parameters` text. If confirmed, `CultureInfo.InvariantCulture` in both places would fix it.
    SMACLE reads `parameters-json` first for this reason (0.81.0).
    **Released as fixed in Stability Matrix 2.17.1** (its CHANGELOG at tag v2.17.1: CFG read wrong with a decimal
    comma, and such images now store CFG readably; SOURCE_REFERENCES 122). Not tried.
    **Checked on 8 December 2026, not confirmed** (the author, in a test build from Stability Matrix's developers):
    language German, number format "Locale Specific" (its example number read `12.345,67`), the CFG field showed
    `4,50`; the saved PNG's `parameters` text said `CFG scale: 4.5`, with a point. Whether that build differs from
    public `main` here was not looked up; the suspicion from the source stands for public `main` until it is.
    A possible reason, read in public `main` (3e85ca6) and not run: choosing a language sets the culture only on the
    current thread (`Cultures.cs` 129-130), and `DefaultThreadCurrentCulture` is set nowhere, so text written on
    another thread would not follow the chosen language (SOURCE_REFERENCES 83). A suspicion only.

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

- Inference reads the VAE list, the LoRA / embedding prompt completion and custom nodes from local folders only, and resets several other lists to local-only on every index refresh. For a remote backend, would the SM developers rather have Inference ask the connected ComfyUI (`/object_info`), or is a package-provided list the better fit? The stand-in's empty files (the stand-in is gone since 0.98.0) were a workaround, not a proposal.
- Would Inference send `extra_data.preview_method` with each job? Then the live preview works on any remote ComfyUI however it was started, and SMACLE's temporary `.env` route (see "Package mode") can go.
- What `SaveImageWebsocket` would take in Inference (read in the source, not run; SOURCE_REFERENCES 33, 34, C7): the node sends the final image exactly like a preview, leaves nothing in ComfyUI's history and adds no metadata, while `ComfyClient` treats every binary message as a preview and takes final images only from the history. So Inference today would show the final image as a passing preview and then report "No output". Needed: (1) recognise the final frame, for example by the node that is executing when it arrives (the `SaveImageWebsocket` node), as SMACLE Generate does; (2) keep that image as the result instead of looking in the history; (3) write the workflow into the image itself. SMACLE Generate does all three (verified on real instances); its code can serve as the example.
- **Important to the author:** would Inference end its workflow with `SaveImageWebsocket` for a remote backend, so nothing is left on the rented machine? Today SMACLE cleans ComfyUI's temp folder a minute after the last job instead (`PACKAGE_CLEAN_MINUTES`; see "Package mode"); SMACLE Generate already works this way.
- In the SM route the cost line, the disclaimer and the one-time first-start notice must stay visible; today they only exist on SMACLE's own screen.

- Maker's recommended settings (from the model's Civitai page): SMACLE shows them read-only. The C# package could fill Inference's fields with them, but unannounced that can feel invasive. Proposal: an opt-in flag, off by default, with a clear notice whenever it applies. Is this wanted in Inference at all?

- Moving SM's Inference checks to `IsInferenceCompatible`: how would the SM developers like that change?
- A live cost line while generating in Inference (cost per hour, spent this session, hours of balance left, auto-stop countdown, auto top-up state), subtle until something needs attention: where could it live in SM's Inference UI?
- How SM should handle a package whose "install" is mainly configuration (API key, SSH key) rather than a large download.
- How SMACLE's extras (models on the instance, costs, automatic stop) should surface inside SM, or stay in SMACLE's own screen.

**To trace (for an assistant, in Stability Matrix's source; 8 December 2026): when does Inference refresh its model
lists?** Testing the stand-in with `--smacle-no-mirror` needed a full restart of Stability Matrix to be sure, because
it was not known whether Inference still remembered a stand-in file removed at the package's launch. Wanted: when the
local model index is read again (at app start only, when the Inference page is shown, after a package's Stop and
Launch?) and when the lists from the connected ComfyUI are filled again (on connect only?). Partly answered on
8 December 2026 (B7): after Stop and Launch, a new Inference project tab showed the VAE list as it was on disk (the
stand-in's file gone, then back), without restarting Stability Matrix. Starting point, read in
public `main` at 3e85ca6 and not run: `InferenceViewModel.cs` 259-264, `OnLoaded()` calls
`modelIndexService.BackgroundRefreshIndex()`, which suggests the local index is refreshed each time the Inference
page is shown (SOURCE_REFERENCES 16); the remote side starts at `InferenceClientManager.cs` (`ResetToLocal` 635,
`ResetSharedProperties` 654-811; SOURCE_REFERENCES 45). The author's test build may differ from public `main`. The
related open puzzle in AGENTS.md ("What refreshes Stability Matrix's model index after a generation") is the same
question after a generation. If it holds, a test after a
Stop and Launch needs only a switch to another page and back to Inference instead of a restart.
**Suggestion for Stability Matrix (the author, 8 December 2026):** a way to refresh Inference's model lists by
hand, and a refresh interval the user sets, so models that appear on or disappear from a remote backend show up
without a restart.

## History (moved from CLAUDE.md on 6 December 2026)

CLAUDE.md was made shorter on 6 December 2026. What stood there from "State on 1 December 2026" up to the layout
list is kept here word for word: open puzzles in full, decisions with their dates, parked ideas as first written.
Newer state: AGENTS.md (called CLAUDE.md until 1 January 2027) and CHANGELOG.md.

### State on 1 December 2026

SMACLE 0.93.0 (crosses on the spot of a flaw, several per image, set with a click in the full-size view; "last image" and the comparison's estimate go by the whole job; a tenth test prompt, Overlap; in the comparison's full-size view arrow keys go through the images, a click puts a red cross on a flaw, X takes the last away, F picks, with a tally of crosses; a speed line in the log per finished image: steps per second per sampling pass, GPU, size, sampler, attention and models, never the prompt; Compare text encoders (up to 6), checkpoints (up to 12) or both crossed (up to 4 x 4) in SMACLE Generate: the same settings and seeds for each over up to six prompts (the screen's, ten shipped test prompts in `COMPARE_TESTS`, own ones), in one grid on a screen of its own (`/compare`) that says plainly when it is done, blind by default with a pick per row and their tally (the names can be hidden again), saved as one contact sheet at the images' own size without names or picks; ComfyUI-GGUF as an opt-in like RES4LYF, pinned to one commit, with the same "Look for a newer" button, so SMACLE Generate can use .gguf text encoders through its CLIPLoaderGGUF; maker's notes on a page with versions for several base models show only the block for the chosen version's base model, with community short forms such as ILL and ANM counted only for the page's own base models; a download notes in the log when a part stops and is picked up again, or goes on in one go; an opt-in fingerprint check after a download from Civitai, a damaged file removed; a From filter over the model list; the Civitai search on civitai.red also finds models Civitai marks as NSFW (pictures blurred); a small label under each model's size says where it comes from: Civitai, Hugging Face or a link's website; the known-hosts path in quotes, every tunnel on 127.0.0.1 only, a download in parts that falls back to one go; the row under the image follows past 60 images; hires fix in SMACLE Generate, off / 1 / 2 passes, as Inference builds it; on Linux and macOS `~/.smacle` and its secret files for their owner only, ended ssh processes waited for; settings from an image in SMACLE Generate, and SMACLE's images readable by Inference; a Scale under Size in SMACLE Generate, x1 to x2, the ratio kept; a search box over the model list, cleared when a link is added, which also sets Show to all; CLIP Vision as a type in the model list; in the launcher's console every line marked `>> [SMACLE]` or `<< [instance]`, explained in the banner; a logs page with every log on one page, opened from a new Advanced card in the main screen; sets of models in the main screen's model list, with the models on the instance and changeable afterwards, one of them the default set, ticked by itself on a new instance; Generate removes its own finished jobs from ComfyUI's job history; a tick box keeps the prompt out of the settings file; a new instance switches the model list's Show filter to "not on the instance" once), SMACLE for Stability Matrix 0.16.1 (it writes `.cm-info.json` next to DiffusionModels stand-ins, so the "Auto" workflow of Inference knows the base model) (`--smacle-no-mirror` launch argument switches the mirror off per launch).

History: until 0.64.0 most features were first verified on the Stability Matrix image (last on 10 Nov); that route is
gone. What counts now is the template:

Verified on real instances of Vast.ai's own ComfyUI template (image `vastai/comfy`, 11 and 15 Nov 2026): kind detected,
tunnel, downloads into ComfyUI's folders, Generate (Anima + text encoder), live preview (asked per job, calm), "Straight
to this PC" and "Via the instance" (0.52.1: Generate removes its own images there), both with ComfyUI's own output
folder empty afterwards (`/internal/files/output`). 21 Nov (0.64.0, by the author): no desktop button on the
template, and auto-start opening SMACLE Generate by itself (about a minute after SMACLE started). 21 Nov (0.65.0 /
0.12.0, from Stability Matrix through the stand-in): package mode, the preview restart, the Anima links, the mirror
now finding the template's custom nodes (3; before 0.12.0 it looked in Stability Matrix's folders), the ready line
and the live log. 21 Nov (0.66.0): delete on instance and the same model downloaded again, no tick on models
there, the Show filter, a large download with percentage and speed.

Models tried (the author, 22 Nov): mostly Anima models; other image models (text to image and the like) are
expected to work but were not checked model by model; say so in reports.

Not yet seen on a real instance: bringing home images made outside Generate on the Vast template; stand-ins for text encoders and upscalers (0.9.1); package
mode started directly by a launcher (only seen through the stand-in so far). Package mode through the stand-in
verified on the Vast template from Stability Matrix (15 Nov, 0.54.5 / 0.11.1): tunnel, ready line, Inference with the
Anima workflow (UNETLoader through the Anima link), live log with the new-launch banner, mirror, maker's notes, and
the temp-folder clean-up ("Removed 1 image(s) older than 3 minutes"; Inference's image goes to temp, not to output;
a minute since 0.68.1, never while ComfyUI has a job),
and (0.55.0) the live preview in Inference, also with HiresFix.

Open puzzles:
- 10 Nov: a download was started on the instance (the file arrived) but the SSH answer never reached SMACLE, and the
  queue waited. Same evening: an SSH time-out in the stand-in while SMACLE's own tunnel was open. Suspicion, unproven:
  that host limits simultaneous SSH connections. SMACLE opens a new connection per command. 0.46.2 / 0.46.3 only make
  it visible and survivable. 15 Nov, on a real instance of Vast.ai's template (another host): the same again (Cancel
  hung, the queue stayed on "waiting"). 0.49.1: a time limit on every command, progress looked at every 10 s instead
  of 3. Not proven to be the cause; a single SSH connection for everything would be the real fix. 19 Nov (a third
  host): launching from Stability Matrix timed out while SMACLE's own window had its tunnel open; after "Close tunnel"
  the launch worked at once. One observation, still not proof; since 0.62.0 the time-out message says to close it.
  After that launch, SMACLE's own tunnel could be opened again next to it, and both kept working. New suspicion,
  unproven: not the number of open connections but the number being set up at the same moment (sshd's MaxStartups
  limits connections still logging in); a launch opens many in a short time. Possible remedy: SMACLE's SSH commands
  one after another instead of side by side (sharing one connection with ControlMaster is, as far as known, not in
  Windows' OpenSSH; not checked). Low priority (the author, 19 Nov): two tunnels to one instance are rare. 20 Nov
  (same host): right after SMACLE started, the desktop tunnel, auto-start and a download start all timed out at the
  SSH connection, yet the download did run (the file arrived); a moment later everything worked. Since 0.63.0 a download
  start that timed out is looked for first, followed when it runs, and started again only when it does not.
  21 Nov (a fourth host): right after SMACLE started, the very first SSH call (which kind of instance) timed out
  after 60 s, and every download then failed on that same question before it was started. Since 0.64.0 a moment
  without an answer never fails a download: it waits and tries again (15, 30, then every 60 s, at most ten minutes),
  and a running download whose progress look gets no answer goes on, with a note in the list. Still unproven what the
  cause is (too many logins at once, or a full line during a download); the next step is planned work A below.
  21 Nov, 20:07 (0.65.0, same host): again the very first SSH call after SMACLE started (the template check of
  auto-start) timed out after 60 s; a few minutes later a launch from Stability Matrix went through without trouble.
  Fourth time at SMACLE's start. At that moment SMACLE also asks the instance for its model list and, when automatic
  stop is on, for its activity: several logins at once. 21 Nov, 20:40 (0.66.1): pressing Open tunnel, the template check
  timed out after a minute (no other SSH work then, as far as the log shows). Since 0.66.2 the log says so.
  21 Nov, about 21:00 (0.66.3, same host): Open tunnel timed out three times in a row over several minutes, while the
  instance answered over plain HTTP at once (Vast.ai's Instance Portal, and ComfyUI through Vast.ai's own port
  mapping). Then, without any change, it worked at the next try. So the machine and its network were fine; only SSH
  hung. Planned work A cuts the number of logins, but cannot make a single hanging login quicker. Ideas:
  log a time with these lines; after a time-out, one `ssh -v` look whose last stage (connect, key exchange, login) is
  logged, to see where it hangs; try Vast.ai's other SSH route (its proxy, `ssh_host` / `ssh_port`) when the direct
  port does not answer. The first two are in 0.67.0 (the author, 21 Nov); the third is for the next day: first read
  what the SSH look says.
- What refreshes Stability Matrix's model index after a generation was not traced.
- 29 Nov: Wan 2.2 image-to-video from Inference through the stand-in failed: Stability Matrix names the uploaded
  input image `Inference\<name>` (Windows path), which ComfyUI on Linux cannot find, and it needed a CLIP Vision model
  (a type in SMACLE's list since 0.78.0). Stability Matrix's side: docs/DEVELOPER_BRIEF.md B12; the input images left
  on the instance: B13, to be decided with the developers. The author waits for the developers (B7, B12, B13 and the
  question under B7) before going on with SMACLE's side of these (29 Nov).
- 22 Nov, solved: Inference offered Anima models the instance no longer had, because the stand-in's mirror had
  forgotten two empty stand-ins from 18 Nov (not in `.smacle_mirror.json`); since 0.13.4 empty model files are
  cleaned up anyway (seen working). After downloading the Anima checkpoint to the instance, Inference made images
  with both its versions through the stand-in (0.13.4 / 0.68.0, 22 Nov; maker's notes shown too). Earlier reading of the same day, kept for the record: an Anima checkpoint SMACLE did not know (Animaika) got Inference's plain workflow (CheckpointLoaderSimple,
  "clip input is invalid: None"), while known ones (Nova) work. Parked by the author: Stability Matrix's developers
  have updates coming in 2.17 ("hoping to get it out tomorrow"); re-test with that version first. The stand-in's
  0.13.x diagnostics stay; the explanation for the developers is in docs/DEVELOPER_BRIEF.md (22 November).

Before a public release (the author, 21 Nov 2026), in this order:
- Done in 0.64.0: downloads ride out a moment without an answer; the desktop button only where there is one;
  README and GETTING_STARTED in line with the program; Stability Matrix's developers named as such, not by name.
- Done in 0.65.0: the Stability Matrix image route removed (desktop, uv-cache clean-up, SMACLE's own ComfyUI start,
  SM folders, the kind look, `smacle templates` and `smacle pubkey`); one look per instance before the tunnel opens
  checks the template and catches a refused key.
- Done in 0.68.0, seen on a real instance on 22 Nov (no slow login and no time-out in the log that day; one quiet day,
  not proof yet): A. One lasting SSH connection per instance for all commands, instead of a new login per command (until then: about
  6 to 12 logins a minute in the background, several at once at start-up). Opened one at a time; the log says how long
  the login took and how long the command. Works the same on Windows, Linux and macOS (no ControlMaster needed).
  Tunnels, bringing images home (binary) and the token hand-over stay separate short connections. Larger change.
- Done in 0.68.1 / 0.14.1 (22 Nov): a new security read-through of everything since the review of 10 Nov (0.46.0),
  five findings and two hardenings fixed, and the 0.46.0 fixes as automated checks (`tests/test_security.py`);
  details in docs/DEVELOPER_BRIEF.md, "Security".
- Five points from an outside review of 2 Dec (docs/DEVELOPER_BRIEF.md, A5), all done: file permissions on
  Linux/macOS and waiting for ended ssh processes (0.81.1); known_hosts path in quotes, `127.0.0.1` on both sides of
  every `-L`, and a download that falls back to one go when a server ignores parts (0.82.2). Its
  suggestions for the package (self-sufficient package mode, `SMACLE_HOME`, a `package` subcommand): parked by the
  author on 3 Dec, as they only make sense once the real package exists.
  The number format of Stability Matrix's `parameters` text (SOURCE_REFERENCES 55) is now B14 in the brief.
- Dropped as a condition (the author, 13 December 2026): the whole of GETTING_STARTED once on a clean Windows PC. The repository is public, and feedback from first users weighs more. It is still a known gap: GETTING_STARTED was never followed end to end on a clean Windows PC, so say so when asked. Seen on 13 December 2026, by the author in Windows Sandbox (a clean Windows; screenshots, the assistant did not run it): steps 1 and 2 up to the screen opening (Python from python.org's classic installer with the PATH tick, the 0.99.2 source zip, `smacle.bat`, the disclaimer window); OpenSSH Client needed no action there. Not seen: steps 3 to 5 (renting, tunnel, a first image), and which Windows version the sandbox ran.
- The repository went public with 0.98.x (the author, 12 December 2026); 1.0.0 followed on 18 December 2026, his decision, with KoboldCpp and everything that waited. It does not close the open points in this brief.

Downloads (0.72.0): before a download, Civitai's SHA256 of the file is compared with the fingerprint of what is on
the instance (remembered per instance, path and size in the settings, `fingerprints`): the same file is not downloaded
again (under another name: a link), another file under the same name is left alone and the download refused with a
message. Without a SHA256 (Hugging Face, other links) the file name decides, as before.

An easter egg (0.70.0, the author's wish): `smacle.bat -tekk` opens a snake game next to the screen (`TEKK_PAGE`,
route `/tekk`). Keep it calm (rule 10) and keep it.

Temporary, to be removed by the developers or an assistant when Stability Matrix asks per job for a preview:
package mode's `.env` line for the live preview on Vast.ai's image (0.55.0; `docs/DEVELOPER_BRIEF.md`, "Package mode").

Known gaps: `/workspace` and port 18188 are fixed; the stand-in's mirror is a workaround for SM's local-only lists. `known_hosts_<id>` files are never removed. Helper code exists twice in the two
pages. Maker's notes flatten a table from the model page into one line (since 0.60.0 a cell with only a setting's name takes the next cell's value). A line drawn (the author, 17 Nov): makers write
their pages freely, in several languages and sometimes playfully, so the notes stay a read-only aid with the model
page as the fallback; no more rules for edge cases. "Use these settings" uses only Civitai's data of the example
images, never the maker's free text. RES4LYF is opt-in and pinned to one commit
(`RES4LYF_COMMIT`, 0.56.0); moving that pin is a deliberate change, tried on a real instance first. Since 0.62.0 a
user can choose GitHub's newest commit on purpose ("Look for a newer RES4LYF"), and go back. ComfyUI-GGUF is opt-in
and pinned the same way (`GGUF_COMMIT`, 0.85.0), with the same choice since 0.86.0.

Settings in and out of images (0.81.0; dropped on 20 Nov, taken up again by the author on 1 Dec): SMACLE Generate fills
in its fields from a PNG (button "Settings from an image", or drop it on the screen): the workflow inside first, then
Stability Matrix's `parameters-json`, then A1111-style `parameters`. The author's choices: the image's own seed, read
on this PC only (the browser sends only the text chunks to 127.0.0.1; a fingerprint or Civitai version is matched only
against the model list and the fingerprints already on this PC, never online), a model that is not on the instance is
named, not looked for. And SMACLE's images carry `parameters` next to the workflow, so Inference can open them (it
ignores ComfyUI's `prompt`; SOURCE_REFERENCES 53-57). Seen by the author on 2 Dec: an Inference image (HiresFix) in
SMACLE Generate, read from the workflow inside it (Stability Matrix's images carry ComfyUI's `prompt` too), and a
SMACLE image (settings saved inside) dropped on Inference, which took it. With the tick box off an image carries no
text, and Inference says "File does not contain SMProject or Parameters Metadata".

Next idea (the author, 20 Nov; after the metadata tick box is checked): text to video in SMACLE Generate, kept
simple. 1. Find out what the community uses: the simplest set-up with good quality (the median, not the newest
extreme). 2. A switch between text to image and text to video (image to video later). 3. A ready-made list based on
point 1, "download these for a good start".

Built in 0.69.0 / 0.15.0, seen working on a real instance on 22 Nov; changed in 0.71.0 after a review (24 Nov): look-ups
by fingerprint go without the Civitai token (only after "not found" once more with it), and the automatic look-up is
on by default with a one-time notice and a switch in the main screen (the author chose this middle way). Originally
(the author decided it on 22 Nov): after SMACLE starts (and in package mode), identify every checkpoint on
the instance that SMACLE does not know yet, by its SHA256 at Civitai, in the background after the tunnel is open,
once per file (the answer is remembered). No tick box: the author finds the privacy cost negligible (Civitai only
learns which models someone has). Together with: the stand-in's mirror following its every-minute link look, so
Stability Matrix sees a new link without a new launch (seen on 22 Nov: Animaika, an Anima checkpoint unknown to
SMACLE, got the plain workflow in Inference and failed with "clip input is invalid: None").

Parked ideas: Civarchive (civarchive.com; the author, 3 Dec: parked): an index of Civitai's models, also ones deleted there. Read on one of its pages, not run: a page link `civarchive.com/models/<id>?modelVersionId=<v>`, a "Download (Beta)" button to `civarchive.com/api/download/models/<v>`, and a "CivitAI mirror" `civitai.com/api/download/models/<v>` with the same version number. SMACLE takes that mirror link, or the bare version number, as a Civitai download (`resolve_model`); a pasted page link would, by the source, be added as an "other link" and download the web page itself. Possible later: recognise a Civarchive page link and use its version number; for a model deleted from Civitai only Download (Beta) is left (untried; no fingerprint check then). Bombadil (github.com/antithesishq/bombadil, a tip the author got, parked on 2 Dec): property-based testing of web screens, a browser that clicks and types at random while checking rules such as "never a JavaScript error", "the disclaimer always at the bottom" (rule 9), "no sideways scrolling at phone width". Read in its README and manual, not run. Only ever against a SMACLE without keys and with made-up answers from Vast.ai and ComfyUI: it would also click Stop, Delete instance, Download and Generate. macOS and Linux only (so CI or the assistant's machine, not the author's PC); early (no version number, GitHub Action "coming soon"); file drops are not among its actions. A clearer model management (the author, 28 Nov, after testing sets in 0.76.x): today one list is the library, the instance's status and the download selection at once, so a tick means different things per row. Two ways out were named: the set is the only selection (one meaning for a tick, no greyed-out boxes, "Download what's missing"), or a page of its own for models. Only when users ask for it structurally; the hope is that this moves to Stability Matrix one day. SMACLE on its own must keep working, kept basic. An advanced UI/UX configurator for SMACLE's main screen (the author, 28 Nov): change elements yourself, such as sizes (like the model section's tick boxes, 0.76.3) and leaving parts out. Off the beaten path, under an "advanced" heading; that heading exists since 0.77.0 (the main screen's Advanced card, with the logs page). A heads-up before generating (talked over with the author on 6 Dec: in favour, but only after hearing what users say about it): some checkpoints, often heavy NSFW merges, drift into adult content from an innocent prompt (the author saw it with a summer scene in a park), and in some countries just having such an image of minors is an offence, whatever the intent. Ideas: show Civitai's NSFW flag of a model in the model list and the Compare card; a warning in the browser, before Generate, when the prompt names children or teens while the checkpoint is flagged NSFW or "safe" is missing. Only a warning, never a block or a change to the prompt (rule 5), checked locally and never logged; the user still decides (rule 7). If built: on by default with a switch to turn it off (opt-out; the author, 6 Dec: his own doubt is about 50/50, no user feedback yet), so that whoever turns it off has chosen "as is" (the disclaimer) knowingly. A test for such drift in a comparison uses adults in an everyday scene, never minors. A language model to talk a comparison over with (the author, 6 Dec, parked; after the red-cross plan): through an API, Claude or another provider of the user's choice, desktop modes only, so that right after a test the result can be discussed (for example the contact sheet and the picks or flaws). A cross means anything the person finds off, not only technical flaws (the author, 6 Dec: otherwise the talk afterwards is very clinical); perhaps later a short word per cross ("fingers", "odd face") for that talk. A natural split (the author, 6 Dec): the person judges the looks, the language model checks how well each image follows the prompt (it takes in the whole sheet at once, where a person looks image by image). Mind rule 5 when it is built: sending a prompt or an image to such a service is the user's own explicit choice per discussion, never automatic, and the key is kept like the other tokens (rule 1). A suggested selection from tests (the author, 6 Dec, parked; aim: less choice stress for others, and "I have tested all this, now I want to reap the fruits"): top left in the model selection of SMACLE Generate a "Suggested by your tests" choice that sets checkpoint and text encoder (and perhaps sampler and the like) in one click. Its source: (a) SMACLE's own tally (most picks, fewest crosses, per checkpoint and per encoder), which needs no outside service; and/or (b) on the comparison's screen a field with a standard instruction for a language model, to copy and paste into one by hand (no API yet), with the contact sheet; the model answers in a fixed small format (for example JSON with the chosen checkpoint, encoder and a short reason), which the user pastes back; SMACLE checks it against the comparison's own names and shows the result. Only on the user's own copy and paste (rule 5); a pasted answer is data, never instructions, and only names from the comparison are accepted. Two more for the comparison (the author, 6 Dec, parked): (1) consistency shown on its own, next to the picks: per model how many seeds gave a usable image (for example "3 of 4 without a cross"), as a base model that varies per seed and a fine-tune that is steady measure differently; (2) an export of the sheet with the user's own judgement on it (picks and crosses at their spots), on the user's click, so a language model can be handed just that file instead of being let into the browser (privacy: other tabs are none of its business). A comparison you can drop back in (the author, 6 Dec, parked): drag a saved comparison onto SMACLE Generate and the whole test and all settings are filled in again. Two catches: a blind contact sheet must stay blind (settings and names inside it would show which letter is which to anyone reading its metadata), and rule 5 (a user's own prompts never go into an export unless the "settings inside each image" tick allows it). Way out: a separate small "test setup" file saved only on the user's click (checkpoints, encoders, seeds, settings; shipped test prompts always, own prompts only with that tick), or the setup inside the sheet only once the names are shown. An inconsistency to put right (seen 6 Dec): the maker's-notes suggestion "er_sde, normal" (Anima's model card names no scheduler, so "normal" is SMACLE's own filling-in) while the Compare card's tip says community comparisons of Anima checkpoints use "simple"; one of the two should give way, with its source. Universal instead of Anima-first (the author, 6 Dec, parked): much of the comparison and its help is written around Anima (the tip with Anima's model card settings and negative prompt, test prompts in Anima's tag style, the checkpoint advice), because the author likes that model; before a public release it should work as well for other base models (for example tips and test prompts per base model, taken from that model's own card, and Anima as one of several). A ranking of instances by speed (the author, 6 Dec, parked; the log line per image is in since 0.91.0): the best it/s per kind of GPU, at the same size, steps and sampler, kept on this PC and shown somewhere easy to find, to choose the next rental by. Worked out the same day: so a user can choose by purpose (quick images, large batches, testing). Speed depends on the settings, so a fair figure needs one fixed benchmark (the same model, size, steps and sampler, for example one image from a Compare-like button). Per rental, kept on this PC only (a CSV that Excel opens): from Vast.ai the GPU, VRAM, TFLOPS, PCIe GB/s, disk MB/s, internet speed, price per hour, country; measured: it/s, seconds per image, loading time. The figure people choose by is the cost per image (price per hour x seconds per image), next to the seconds per image; shown as a sorted bar chart and a price-against-speed scatter (a radar chart compares badly). Sharing such figures with other users would need a server: out of scope, and privacy first. Other GPU providers besides Vast.ai (the author, 28 Nov): only when users ask for it, and then the author wants some sponsorship for that work first; until then SMACLE stays Vast.ai only. Run one prompt through several models in SMACLE Generate (the author, 24 Nov; comparing text
encoders blind is in since 0.87.0, checkpoints since 0.89.0, `ui_gen_compare`; still open: samplers, CFG and the like; red crosses with their tally are in since 0.92.0, on the spot of the flaw and several per image since 0.93.0 (they stay on the screen, not on the contact sheet); still parked: exporting that result; the Overlap test prompt is in since 0.92.2); what to judge on, said before picking (the author, 6 Dec: with small images he judged the looks, the assistant at full size how well the prompt was followed; both fair, but they measure different things), for example "pick on: follows the prompt / looks best" shown with the tally; both crossed since 0.90.0 (at most 4 x 4, "C2" = checkpoint C with encoder 2, one block per encoder, picks also tallied per checkpoint and per encoder): a chosen selection, or
all models of one kind (for example 12 Anima checkpoints), with one fixed seed for a fair comparison or a random seed
each; to grow later into something like an X/Y/Z plot (comparing models, samplers, CFG and the like side by side).
Mind the cost: show the estimate first (see the parked batch estimate), and rule 5 (the prompt is never logged).
An "Instance Portal" button per running instance in the main screen (the author, 24 Nov: cloud.vast.ai
asks to sign in again with 2FA every few hours, which is no use to ordinary users). Open Vast.ai's Instance Portal
through the SSH tunnel to its internal port, where, per Vast.ai's documentation, no sign-in is needed: no token, no
password shown anywhere, private like ComfyUI (rule 4). Per docs.vast.ai (instance portal) and the vast-ai/base-image
README: external port 1111, internal 11111 ("localhost:1111:11111:/:Instance Portal"), sign-in otherwise with user
`vastai` and the instance's `OPEN_BUTTON_TOKEN` (only readable over SSH), "requests to localhost:11111 bypass the auth
edge". Not checked on an instance; the portal's links to other apps (Jupyter) may still point at the public address.
An estimated cost for a batch (the author, 24 Nov): before a batch starts (SMACLE Generate's batch, and
perhaps a console line in package mode), show roughly what it will cost, from the instance's price per hour and how
long an image took so far on that instance (a guess until there is one image to go by; say that it is a guess).
After "Stop instance" in SMACLE's main screen, the instance list refreshes by itself until Vast.ai
reports the instance as stopped, so the user sees the confirmation without pressing Refresh (the author, 22 Nov).
When SMACLE runs as a package, models downloaded with Stability Matrix's own model browser should land
on the instance (the author, 22 Nov): a user who works through Stability Matrix must never have to do things outside
it. How is open: something on top of SMACLE's process that catches the browser's downloads, or simpler; needs
Stability Matrix's side too (B10 in docs/DEVELOPER_BRIEF.md). The clean-up's console line says "(the launcher keeps its own copy)"; clearer wording wanted (the
author, 22 Nov; suggested: "(already copied to your PC by the launcher)"; package mode is meant for any launcher, so
not Stability Matrix's own words). A clean-up time people can set (the author, 22 Nov), in whole minutes only (no seconds): for SMACLE
through Stability Matrix a launch argument (Extra Launch Arguments, like `--smacle-no-mirror`; today
`PACKAGE_CLEAN_MINUTES` = 1, and nothing is removed while ComfyUI still has a job); in SMACLE's own screen a default of
1 minute with a field for a custom time, shown when "Via the instance" is on. From the maker's notes of a model version, offer a recommended negative prompt (when the page has one)
with a button to put it into the negative prompt (the author, 22 Nov). Only on the user's own click (rule 5: nothing is
injected by itself); note that "Use these settings" so far takes only Civitai's data of the example images, never the
maker's free text (17 Nov), so this is a deliberate exception, shown before it is used. An "I understand, don't show this again" for the red "CAREFUL: you can lose your instance for the time
being!" box in the stop question (the author, 21 Nov), like the other one-time notices (`notice-seen`). A stop that does not depend on SMACLE being open (the author, 21 Nov): tell Vast.ai itself to stop the
instance after x minutes or hours, whether a tunnel is open or not, so it also stops when SMACLE was closed or the
PC is off (today's automatic stop only works while SMACLE runs). Whether Vast.ai's API can schedule a stop was not
checked yet: look it up first (docs.vast.ai, vast-cli's source). An opt-in flag for filling Inference's fields from the maker's notes (developers to decide); the
disclaimer and first-start notice visible in the Stability Matrix route (the cost line is there since 0.58.0); a "copy volume to another machine"
button; a walk-through for a first-time user; text-to-video in SMACLE Generate (the author, 20 Nov, after the
metadata option): (1) first look up what the community uses as the simplest setup that still gives good quality (the
median choice of video model, VAE, text encoder and so on; the author knows "H3" is very good, but ease of use and
disk space come first), (2) a switch between text-to-image and text-to-video (image-to-video later; keep it simple),
(3) a ready-made list from (1), "download these for a good start"; community recommendations (well-liked models on Civitai) that fit
the instance: within its GPU memory, and within the free disk space next to what is already there, not only from
Civitai (the author, 17 Nov). Parked deep, no priority: a language model that reads web pages to make those
recommendations, or to point out a trend; one of SMACLE's own features. It would never see what the user types as
a prompt (rule 5). Also parked deep: several instances at once (one tunnel and
one SMACLE Generate tab per instance); today there is one tunnel at a time, and every Generate tab works on that
instance (the author, 17 Nov: not expected soon, if ever). Upscaling: SMACLE Generate enlarges the finished image with an upscale model
(0.62.0); hires fix, one or two passes, is in since 0.82.0 (the author, 2 Dec: "tiled VAE is clearly not needed";
steps and CFG taken over from above unless a pass has its own; starts off every time; seen working by the author on
a real instance on 3 Dec, 1 and 2 passes). Upscaling an image
afterwards is parked. Some techniques simply have
to happen on the rented machine itself (an image must be there to work on); for those, "as few copies as possible,
nothing left behind" means: put it there for the job, remove it after (the author, 19 Nov: with Stability Matrix
too).
