# Source references, checked

Checked on 11 November 2026 by searching local clones of the repositories below. A line number is where the quoted
text was found at that commit; it will drift in later commits, so search for the quoted name.

Read again on 12 December 2026, before the repository went public, against public clones at the commits named in each row or section (read, not run). **By hand** (the cited lines read and compared with what the row says): rows 1, 3, 8, 9, 13, 23 to 25, 27 to 30, 32 to 34, 44, 45, 47, 48, 51, 52, 57, 59 to 62, 64, 65, 68, 80, 82, 83, 85, 86, 94, 95, C3, C5, S1, V1, V2, V3, V7, V8, V10 to V15 (V10 by searching every file of vast-ai/base-image at 99db19e for "kasm": no match) and corrections 1 and 7. Row 45: `ResetToLocal` and the VAE list edited from local files only. Row V12 was reworded: the workflow file names the repository `comfy`, the namespace is a repository secret. **Mechanically only** (the cited file exists at the commit, the cited line lies inside it, and a name from the statement stands within about ten lines of it; this does not show that the row's sentence is right): rows 2, 4 to 7, 10 to 12, 14 to 21, 31, 35, 36, 38 to 43, 46, 49, 50, 53 to 56, 58, 66, 72 to 76, 81, 84, C1, C2, C4, C6, C7, V4 to V6, V9. **Not re-read against their sources:** rows 22 and 26 (conclusions drawn from other rows), R1 (the state of a GitHub repository on 15 November), and the rows that rest on web pages: 37, 63, 67, 69 to 71, 77 to 79 and 87 to 93 (pages as read on the dates in their sections; the one page fetched again on 12 December, OpenMOSS's `comfyui/README.md` for row 91, was returned as a stored copy of 16 October that did not show the `moss_image` loader type or the shift default the row names, so that part of row 91 is unconfirmed). A complete read-through is due before 1.0.0 (CLAUDE.md, checklist point 5).

| Repository | Commit read | Note |
| --- | --- | --- |
| `github.com/LykosAI/StabilityMatrix` | `87dced77c1980e73c467dfac67009a94a9aa3d90` (public `main`, 20 Oct 2026; still the head of public `main` on 11 Nov 2026) | **Not the code that ran.** The author ran 2.17.0-dev.3+812b9d8 until 13 November 2026. Commit 812b9d8 is public (the merge of pull request #1368, 23 August 2026; in tag v2.17.0 and in public `main` 3e85ca6; checked 9 December 2026), but whether that build was exactly that commit is not known. Later sections name the commit they read (54c66e2, 3a04b7f, d497418 = v2.17.0, 3e85ca6). |
| `github.com/vast-ai/base-image` | `99db19e9f9c564e42526a2aa300ba4beda476f65` (2 Nov 2026) | SMACLE has run on instances of this image since 11 November 2026 (CHANGELOG.md). |
| `github.com/Comfy-Org/ComfyUI` | `74eb0c4b8a1a894e7210326882a8d9a016e37ccb` (11 Nov 2026) | First only `folder_paths.py`, for the model and output folder names; later rows name the other files read at this commit (C3-C7, 51, 52, 57, ...). |

Status words: **source** = the text is in the source at that commit. **observed** = seen on a real instance with the
build named above. **A/B** = seen to fail, then seen to work after one change. **inferred** = a conclusion drawn from
the two, not shown directly.

## Corrections (statements made earlier that were wrong)

1. "Ultralytics, SAM and CLIP vision lists are filled from the local model index only." Wrong: they are asked from
   ComfyUI (`InferenceClientManager.cs` 428-450, 568-577). Local only are the VAE list, prompt expansion and prompt
   completion.
2. "Nothing reads `IsInferenceCompatible`." Incomplete: `OneClickInstallDialog.axaml` 291 binds to it. No C# code reads it.
3. "Stability Matrix's Inference saves its images in ComfyUI's output folder." Wrong: its output node is a
   `PreviewImage`, which writes to ComfyUI's temp folder (reference 9). The stand-in's clean-up was changed for it.
4. "Vast.ai's image copies the account's SSH keys to the instance (`46-user-propagate-ssh-keys.sh`)." Wrong reference:
   that script only passes keys on to the image's `user` account. The account keys come from Vast.ai's platform.
5. "The production template launches with SSH." Imprecise: what was read is the image's QA template, which says it
   mirrors the production one.
6. "An interrupted prompt ends with `executing` / `node = null`, which Inference shows as 'No output'." Not shown.
   What the source says is in reference 11.

7. "The image is `vastai/comfyui`." The image the template uses is `vastai/comfy` on Docker Hub: the build
   workflow `.github/workflows/build-comfyui.yml` (lines 47 and 175 at commit `99db19e`) pushes to the Docker Hub
   repository `comfy`. The image's own `README.md` (line 9) still links to `vastai/comfyui`. Same source folder, so
   nothing changes for SMACLE. Seen in the template on Vast.ai's website on 11 November 2026.
8. "Inference names the image-to-video input in `ComfyNodeBuilderExtensions.cs` 129" (first version of reference 50
   and of B12 in the brief, 29 November 2026). Incomplete: image-to-video goes through
   `ImageSource.GetHashGuidFileNameCached("Inference")` (`Models/ImageSource.cs` 309-312, called in
   `InferenceImageToVideoViewModel.cs` 73), which ControlNet, IP-Adapter and SVD use too. Same backslash, more places.

## Stability Matrix

Paths are relative to the repository root. `ICM` = `StabilityMatrix.Avalonia/Services/InferenceClientManager.cs`.
Rows 1-36 were read in public `main` at 87dced7 unless the row names another commit; the source was read, not run (what was observed is in the Status column), and the
author's own build may differ (see the table at the top).

| # | Statement | Where | Status |
| --- | --- | --- | --- |
| 1 | Packages are classes in `StabilityMatrix.Core/Models/Packages/`; `BasePackage.cs`, `BaseGitPackage.cs`, `ComfyUI.cs`; `DankDiffusion.cs` (102 lines) is a small one. | directory listing | source |
| 2 | Inference decides by type: `RunningPackage?.BasePackage is ComfyUI`. | `StabilityMatrix.Avalonia/ViewModels/InferenceViewModel.cs` 97, 181, 184; `ViewModels/Base/InferenceGenerationViewModelBase.cs` 684; `ViewModels/BananaVisionPageViewModel.cs` 494, 613, 663 | source |
| 3 | `IsInferenceCompatible`: `false` in `BasePackage.cs` 56, `true` in `ComfyUI.cs` 56; one XAML binding, no C# reader. | plus `Views/Dialogs/OneClickInstallDialog.axaml` 291 | source (search of `*.cs`, `*.axaml`) |
| 4 | Inference connects to `--host` (empty: 127.0.0.1; "localhost" replaced) and `--port` (empty: 8188) of the installed package. | `ICM` 954-964; `StabilityMatrix.Core/Models/InstalledPackage.cs` 63, 76. At 3e85ca6: `ICM` 1037-1052. The URL in the ready line only completes the start (`ComfyUI.cs` 662-669 at 3e85ca6, `WebUrl`); it is not the address Inference connects to. | source; observed (the stand-in's tunnel on that port is what Inference connected to) |
| 5 | Start-up is detected by the console text "To see the GUI go to", then `OnStartupComplete(WebUrl)`. | `StabilityMatrix.Core/Models/Packages/ComfyUI.cs` 633, 642; `BasePackage.cs` 306 | source; observed (Inference connects when the stand-in prints that line) |
| 6 | Checkpoints come from `CheckpointLoaderSimple.ckpt_name`, samplers from `KSampler.sampler_name`. | `StabilityMatrix.Core/Inference/ComfyClient.cs` 435-445 | source |
| 7 | The VAE list has one source: the local index. | `ICM` 636 (`vaeModelsSource.EditDiff(... FindByModelType(SharedFolderType.VAE) ...)`); no other writer of `vaeModelsSource` in the file | source; A/B (VAE list empty with models only on the instance; filled after local stand-in files) |
| 8 | Prompt completion for `<lora:` / `<embedding:` uses the local index. | `StabilityMatrix.Avalonia/Models/TagCompletion/CompletionProvider.cs` 345 | source; A/B (no suggestions, then suggestions after stand-in files) |
| 9 | Inference's output node is a `PreviewImage` whose node name is "SaveImage". | `StabilityMatrix.Avalonia/Extensions/ComfyNodeBuilderExtensions.cs` 249 (`SetupOutputImage`), 266, 268 | source; observed only indirectly (not yet confirmed that cleaning temp alone removes the images) |
| 10 | Stability Matrix writes its own metadata into the image it saves. | `ViewModels/Base/InferenceGenerationViewModelBase.cs` 511, 581; `Helpers/PngDataHelper.cs` 31, 42 | source |
| 11 | Stop sends `POST /interrupt`; no images back gives the notice "No output". | `StabilityMatrix.Core/Api/IComfyApi.cs` 15; `InferenceGenerationViewModelBase.cs` 315, 386-392 | source. That this explains the one "No output" seen is inferred, not shown |
| 12 | Processes are stopped with `Process.Kill(true)`. | `StabilityMatrix.Core/Python/PyVenvRunner.cs` 660, 675; `UvVenvRunner.cs` 770, 785 | source. Which runner a ComfyUI package uses was not traced |
| 13 | Custom nodes are recognised by `[remote "origin"] ... url` in `.git/config`. | `StabilityMatrix.Core/Models/Packages/Extensions/GitPackageExtensionManager.cs` 381 | source; A/B (a folder with only that file made Inference accept the node) |
| 14 | A dropped image's model is matched by hash / version id through `m.Local?.ConnectedModelInfo`, else (only when the image has neither a hash nor a version id) by file name; the diffusion-model loader is chosen from `model.Local?.SharedFolderType`. | `ViewModels/Inference/ModelCardViewModel.cs` 1040, 1054, 1061, 1067-1068, 1091 | source; observed (dragging an image in did not restore a remote-only model) |

### The model picker that goes blank (the one that matters most)

| # | Statement | Where | Status |
| --- | --- | --- | --- |
| 15 | Each time a view is loaded, its view model's `OnLoaded()` runs. | `StabilityMatrix.Avalonia/Controls/UserControlBase.cs` 14-27 | source |
| 16 | `InferenceViewModel.OnLoaded()` calls `modelIndexService.BackgroundRefreshIndex()`. | `ViewModels/InferenceViewModel.cs` 242-247 (87dced7); 259-264 (3e85ca6) | source |
| 17 | That runs `RefreshIndex()`, which raises `ModelIndexChanged`. | `StabilityMatrix.Core/Services/ModelIndexService.cs` 658-665, 212, 436 and 654; `Helper/EventManager.cs` 97 | source |
| 18 | On that event the Inference client manager calls `ResetSharedProperties()` and then, when connected, `LoadSharedPropertiesAsync()`. | `ICM` 339-371 | source |
| 19 | `ResetSharedProperties()` sets these lists to local files only: diffusion models (`unetModelsSource`, 669-674), text encoders (`clipModelsSource`, 676-681), CLIP vision (688-691), upscalers (`modelUpscalersSource`, 711-718), also ControlNet, LoRA, VAE, Ultralytics, SAM. | `ICM` 583-727 | source |
| 20 | The checkpoint list and samplers / schedulers are skipped there when connected, with comments giving two related reasons: for checkpoints a transient removal of remote-only models resets the scroll position of an open model list; for samplers / schedulers it clears the selection. | `ICM` 585-596, 698-705 | source |
| 21 | Anima's model picker uses the diffusion-model list. | `Controls/Inference/UnetModelCard.axaml` 40 (`ItemsSource="{Binding ClientManager.UnetModels}"`); `ViewModels/Dialogs/ModelPickerDialogViewModel.cs` 247, 330 (the picker dialog adds `UnetModels` to the checkpoints). *Corrected 9 December 2026:* this row first named `ModelCardViewModel.cs` 74 and 534, which do not show the picker's list. | source |
| 22 | Conclusion: a model that exists only on the remote ComfyUI drops out of the list between 19 and the reload, and the picker loses its selection. | - | inferred from 15-21; **A/B for diffusion models**: selection went blank on returning to Inference and after generating; with an empty local stand-in file of the same name it stays (11 Nov 2026, build 2.17.0-dev.3). Text encoder: seen to go blank, fix not yet confirmed. Upscaler: went blank now and then, fix not yet confirmed. What refreshes the index "after generating" was not traced |

Suggested change, for the developers to judge: give `unetModelsSource`, `clipModelsSource` and `modelUpscalersSource`
the same `if (!IsConnected)` treatment in `ResetSharedProperties()` that `modelsSource` already has.

The Text Encoder section and the Anima workflow (seen 15 Nov 2026 on the author's build, updated on 13 Nov, version not recorded; read in public
`main` at 54c66e2, which is not that build). Seen: with Workflow on "Anima" and a remote Anima model, the Text Encoder
section only appeared after switching Workflow to "Default / Checkpoint" and back to "Anima".

| # | Statement | Where (`StabilityMatrix.Avalonia/ViewModels/Inference/ModelCardViewModel.cs`, 54c66e2) |
|---|---|---|
| 23 | Choosing a model sets the model loader from the file's local folder: `DiffusionModels` gives the UNet loader, anything else (also no local file) the checkpoint loader. | 72-97 (`SelectedUnifiedModel` setter); the same in the model picker, 626-640 |
| 24 | The encoder section shows only with the UNet loader. | 278 (`ShowEncoderSection`), 272 |
| 25 | The Workflow choice moves the loader to UNet for Anima, but only when that choice changes (and not while a saved state is loading). | 1185-1193 (`OnSelectedWorkflowProfileChanged`), `SyncModelLoaderToProfile` 1196 ff. |
| 26 | Conclusion: a model without a local file in `DiffusionModels` (a remote one, or one in `StableDiffusion`) sets the checkpoint loader while Workflow still says Anima; choosing Anima again changes nothing, so the section stays hidden until Workflow is changed away and back. |  |

After one failed generation, every next one is interrupted (seen 15 Nov 2026 on a real instance: "got prompt",
"Global interrupt (no prompt_id specified)", "Processing interrupted" within a second, then SM's "No output / Did not
receive any output images", with Generate pressed once and nothing stopped by hand). Read in public `main` at 54c66e2
and not run; the author's SM was updated on 13 Nov 2026 and its exact build is not known here.

| # | Statement | Where |
|---|---|---|
| 27 | `RunGeneration` registers an interrupt on the command's cancellation token, and removes that registration only on the success path. | `ViewModels/Base/InferenceGenerationViewModelBase.cs` 311-320 (register), 400 (`DisposeAsync`) |
| 28 | Three ways out skip that removal: an API error when queuing (e.g. the 400 "value not in list"), a node error, and "No output". | same file 332-337, 376-383, 388-396 |
| 29 | The Generate button is a cancellable `RelayCommand`; each new run first cancels the previous run's token. | same file 620-621; CommunityToolkit.Mvvm 8.4.0 (`Directory.Packages.props` 13), `AsyncRelayCommand{T}.cs` 314 "Cancel the previous operation, if one is pending" (CommunityToolkit/dotnet tag v8.4.0; first read at b135626, 98 commits later) |
| 30 | Suspicion, from 27-29: after a run that left by one of the ways in 28, the next press of Generate cancels the old token and the left-over registration sends `/interrupt`. Seen three times on a real instance (15 Nov 2026): a "Global interrupt" line between a failed run and the next "got prompt". What it does depends on which arrives first: once the interrupt came after "got prompt" and the new run was stopped ("No output"); once it came before, and the run finished normally (ComfyUI clears the flag when a run starts, `execution.py` 741 at 74eb0c4). So it does not repeat for certain, as an earlier wording here said. Not confirmed by running SM's code; the log has no times, so "sent at the next press" is not proven either. Not SMACLE: its only `/interrupt` is the Stop button of SMACLE Generate, which logs "Generate: stopped." (absent from the log that day). Seen again on 29 November 2026 after runs that failed with a node error ("clip input is invalid: None"): Stop and Launch of the package did not clear it, a full restart of Stability Matrix did, at once; that fits a registration in Inference's own view model (still not confirmed by running SM's code). |  |
| 31 | A line that starts with a carriage return replaces the current line in the package console (used for progress bars). | `StabilityMatrix.Core/Processes/ProcessOutput.cs` 85; `StabilityMatrix.Avalonia/ViewModels/ConsoleViewModel.cs` 255 ff. (54c66e2) |
| 32 | A Git-based package is installed with `git clone --branch <tag or branch> <repository>`, not from a zip; before that, at least 5 GB free disk space is required. So the repository must be reachable for that clone (public, or with credentials). | `StabilityMatrix.Core/Models/Packages/BaseGitPackage.cs` 296-330, 305-312 (54c66e2) |
| 33 | Every binary websocket message is treated as a preview image: the first 8 bytes are skipped and `PreviewImageReceived` is raised; the message type in those bytes is not read (that code is commented out). | `StabilityMatrix.Core/Inference/ComfyClient.cs` 135-141, 307-331 (public `main` 3a04b7f, 16 Nov 2026) |
| 34 | Final images are taken only from ComfyUI's history (`/history/<prompt id>`, node outputs) and then fetched as files. | same file 442-459 (3a04b7f) |
| 35 | Inference writes three PNG text chunks into its images: `smproj` (the project), `parameters` (A1111-style text) and `parameters-json`; iTXt is used for text that is not Latin-1. It can also save WebP with metadata. | `StabilityMatrix.Avalonia/Helpers/PngDataHelper.cs` 108-124, 197-219; `ViewModels/Base/InferenceGenerationViewModelBase.cs` 511, 539 (54c66e2) |
| 36 | ComfyUI's upscale nodes: `UpscaleModelLoader` takes `model_name`; `ImageUpscaleWithModel` takes `upscale_model` and `image`. Used by SMACLE Generate's "Upscale with" (0.62.0). | `comfy_extras/nodes_upscale_model.py` 20-28, 52-62 (master, read 19 November 2026; no commit noted) |

Suggested change, for the developers to judge: `await using` for the registration, or dispose it in the `finally`.

Possible ways out, for the developers to judge: let the model setter keep the loader the explicit Workflow choice asks
for, or run `SyncModelLoaderToProfile` after a model is chosen too. On SMACLE's side, an Anima model in the instance's
diffusion-model folder gets a local stand-in in `DiffusionModels` (smacle_sm 0.9.0 mirror), which avoids it.

## Vast.ai base image

Paths are relative to the repository root; `C` = `derivatives/pytorch/derivatives/comfyui`. All **source** only: none
of this has been seen on a running instance by SMACLE yet.

| # | Statement | Where |
| --- | --- | --- |
| V1 | "SSH forward to internal port 18188 to access ComfyUI directly without authentication." | `C/README.md` 51 |
| V2 | ComfyUI is a supervisor program `comfyui`, auto-started. | `C/ROOT/etc/supervisor/conf.d/comfyui.conf` |
| V3 | It runs from `${WORKSPACE}/ComfyUI` with `/venv/main`, waits while `/.provisioning` exists, default arguments `--disable-auto-launch --port 18188 --enable-cors-header`, overridable with `COMFYUI_ARGS`. | `C/ROOT/opt/supervisor-scripts/comfyui.sh` 13, 16, 25-30 |
| V13 | The start script reads `/etc/environment` and then `${WORKSPACE}/.env` (with `set -a`) at every start, so a line there can change `COMFYUI_ARGS`. | `C/ROOT/opt/supervisor-scripts/comfyui.sh` 6; `ROOT/opt/supervisor-scripts/utils/environment.sh` 1-4 (99db19e) |
| V14 | SageAttention 1.0.6 (and xformers) is installed into the image on amd64 machines (skipped on other architectures). | `C/Dockerfile` 41-49 (99db19e) |
| V15 | `uv` is installed at `/usr/local/bin/uv`. | base `Dockerfile` 269-271 (99db19e) |
| V4 | Its log is `/var/log/portal/comfyui.log`. | `ROOT/opt/supervisor-scripts/utils/logging.sh` 4 (`/var/log/portal/${PROC_NAME}.log`) with `PROC_NAME` set in `comfyui.conf` |
| V5 | The service may skip itself depending on the portal configuration. | `C/ROOT/opt/supervisor-scripts/comfyui.sh` 10; `ROOT/opt/supervisor-scripts/utils/exit_portal.sh` |
| V6 | `/opt/workspace-internal` is copied into `${WORKSPACE:-/workspace}` at boot. | `ROOT/etc/vast_boot.d/36-sync-workspace.sh` 5-10 |
| V7 | Launch mode in the QA template: `runtype: jupyter`, `ssh_direct: true`, `use_ssh: true`; it says it mirrors production. | `C/templates/comfyui-qa/template.yml` 4, 19-22 |
| V8 | `xformers` and `sageattention==1.0.6` are installed (CUDA, amd64); ComfyUI-Manager is cloned. | `C/Dockerfile` 41-49, 87 |
| V9 | The Instance Portal listens on 127.0.0.1:11111. | `portal-aio/launch.sh` 44; `portal-aio/README.md` 14, 21 |
| V10 | No KasmVNC in this image. | search for "kasm" in the whole repository: no match (the separate `linux-desktop` derivative uses other software) |

| V11 | Models live under `${WORKSPACE}/ComfyUI/models/<type>`; the image itself does not move ComfyUI's model or output folders. | `C/ROOT/etc/vast_agents/comfyui.md` 27, 67; `C/README.template.md` 140; no `--output-directory` or `extra_model_paths` in `comfyui.sh` or the default `COMFYUI_ARGS` (V3) |
| V12 | The template's image has the repository name `comfy`; the Docker Hub namespace comes from a repository secret (`DOCKERHUB_NAMESPACE`, lines 5, 91, 177), so the full name `vastai/comfy` is not in this file (it is the name Vast.ai's template uses; the workflow's own base images are `vastai/pytorch:...`, lines 134-135). | `.github/workflows/build-comfyui.yml` 47, 175 (99db19e) |

## ComfyUI

| # | Statement | Where |
| --- | --- | --- |
| C1 | Model folder names: `checkpoints`, `loras`, `vae`, `text_encoders` (also `clip`), `diffusion_models` (also `unet`), `embeddings`, `controlnet`, `upscale_models`, under `<base>/models`. | `folder_paths.py` 23-41 |
| C2 | Output and temp folders: `<base>/output`, `<base>/temp`. | `folder_paths.py` 69-70 |
| C3 | Previews are off by default (`--preview-method` default `none`), and a job can ask for one: `extra_data.preview_method` (`none`, `auto`, `latent2rgb`, `taesd`). | `comfy/cli_args.py` 123-136; `execution.py` 739; `latent_preview.py` 142-148. Observed: no preview on a real instance of Vast.ai's template, whose ComfyUI 0.43.0 logged "per-queue preview override detected" (that line is ComfyUI-Manager's, not ComfyUI's: `glob/manager_server.py` 229, ComfyUI-Manager at 13da9f7, read 9 December 2026) |
| C4 | A job without `extra_data.preview_method` uses the method ComfyUI was started with; `/system_stats` reports ComfyUI's start arguments (`system.argv`). | `latent_preview.py` 142-148; `server.py` 821 (74eb0c4) |
| C5 | Stability Matrix sends only the workflow and its client id with a job, no `extra_data`. | Stability Matrix `StabilityMatrix.Core/Inference/ComfyClient.cs` 374 (public `main` 54c66e2) |
| C6 | ComfyUI logs the attention it uses once at start ("Using sage attention", "Using Flash Attention", "Using xformers attention", "Using pytorch attention"), and when sage / SageAttention3 / flash fails for a call it falls back and logs an error (for flash attention a warning). | `comfy/ldm/modules/attention.py` 924-939 (start), 747, 835, 909 (fall-backs) (74eb0c4) |
| C7 | `SaveImageWebsocket` sends the finished image "in exactly the same format as the image previews", returns nothing (so no history output), and puts no metadata in the image. | `custom_nodes/websocket_image_save.py` 7-11, 36 (74eb0c4) |
| R1 | RES4LYF: newest commit `cb2c312` ("Bump version to 1.2.2", 12 Nov 2026), after `f7d7755` "Fix the crash on current ComfyUI after DirectML support was removed"; newest tag v1.2.1. Requirements: opencv-python, matplotlib, pywavelets, numpy>=1.26.4. Fetching exactly that commit with `git fetch --depth 1 <url> <sha>` works (tried 15 Nov 2026). | github.com/ClownsharkBatwing/RES4LYF, `requirements.txt` |
| S1 | The SSH client prints the server's welcome text (banner) on stderr, only when its LogLevel is INFO or higher. | openssh-portable `sshconnect2.c` 580 (`input_userauth_banner`), commit 268bdcb. Observed: Vast.ai's text after the command's answer, 15 Nov 2026 |

Fixed in SMACLE although the image lets them vary: `/workspace` (V3, V6) and port 18188 (V3).

## Vast.ai billing (read 21 November 2026)

| # | Statement | Where |
| --- | --- | --- |
| 37 | When the balance reaches zero or below, instances are stopped automatically; storage of stopped instances is still billed, also with a negative balance. After a short grace period (based on the account's average daily spend, no fixed length given) instances and stored data are destroyed, unless a saved card is charged to cover the negative balance. Used in the stop question's warning (0.66.3). | docs.vast.ai/guides/reference/billing and /guides/reference/faq/billing (pages as served on 21 November 2026). On 9 December 2026 the two pages disagreed: the billing page says the above; the billing FAQ says instances are stopped "but not destroyed" and names no grace period. Which one Vast.ai applies is not known. |

## ComfyUI's folders (read 22 November 2026)

| # | Statement | Where |
| --- | --- | --- |
| 38 | `GET /internal/folder_paths` answers, per kind of model, the list of folders ComfyUI searches (`folder_names_and_paths[key][0]`), including those from `extra_model_paths.yaml`. Used by the stand-in (0.13.3) to find every checkpoint folder. Marked "for ComfyUI frontend use only", so it may change. | `api_server/routes/internal/internal_routes.py`, `get_folder_paths` (master, read 22 November 2026; no commit noted) |

## Stability Matrix 2.17.0 (public release, tag v2.17.0, commit d497418; read 28 November 2026)

| # | Statement | Where |
| --- | --- | --- |
| 39 | Inference's "Auto" workflow decides the family of a model from the model's local `.cm-info.json` first (`ConnectedModelInfo.BaseModel`, e.g. "Anima"), and only without it from the file name. For a file in DiffusionModels, an Anima name must contain "anima" as a word of its own (`(?<![\p{L}])anima(?![\p{L}])`): "AnimaIka_v51" or "...FusedAnimaV2" do not match, "DaSiWa-ANIMA-..." does. No match: "Default / Checkpoint". | `StabilityMatrix.Avalonia/Models/Inference/InferenceWorkflowProfile.Profiles.cs` 391-480 (`Detect`), 506-509 (`AnimaNameRegex`); `ViewModels/Inference/ModelCardViewModel.cs` 906-910 (`InferWorkflowProfile`: a DiffusionModels file counts as UNet) |
| 40 | The clip type is set when the resolved workflow profile changes (Anima: "stable_diffusion"); Generate fails with "No Clip Type Selected" when none is set. So an Anima file that "Auto" takes for a plain checkpoint gets no clip type, and choosing "Anima" by hand sets it. Suspicion from reading, matching what the author saw (B4); not run. | `ModelCardViewModel.cs` 1118-1126 (`OnSelectedWorkflowProfileChanged`), 1240-1258 (`ApplyDefaultClipTypeForResolvedProfile`), 1776 / 1960 / 1989 (the error); Anima profile `InferenceWorkflowProfile.Profiles.cs` 191-214 |
| 41 | The model index reads `<file name without extension>.cm-info.json` next to every model file in Stability Matrix's model folders, also for an empty file; the JSON is `ConnectedModelInfo` (BaseModel, ModelName, VersionName, Hashes, ...). | `StabilityMatrix.Core/Services/ModelIndexService.cs` 307-372; `StabilityMatrix.Core/Models/ConnectedModelInfo.cs` 8-48 |
| 42 | Still not in 2.17.0: a preview method per job (`preview_method` appears nowhere), `SaveImageWebsocket` in Inference (nowhere), `IsInferenceCompatible` for anything but ComfyUI. | searched the whole tree at d497418; `StabilityMatrix.Core/Models/Packages/BasePackage.cs` 56, `ComfyUI.cs` 56 |
| 43 | Stability Matrix already reads a safetensors file's header (the 8-byte length and the JSON with the weight names, at most 100 MB; no weights loaded) in `SafetensorClassifier.ClassifyAsync`, but only to tell UNet-only from all-in-one by name prefixes; it does not name the model family. Its UNet prefixes do not include `net.`, so a file whose weights all start with `net.` would come out "Unknown" (suspicion from reading; not run). Used to move a Civitai download that is UNet-only from StableDiffusion to DiffusionModels, and in a classify dialog in the settings. `InferenceWorkflowProfile.Detect` is synchronous and does not read the file. SMACLE's stand-ins are empty files, so a header look on the PC finds nothing for them; the `.cm-info.json` next to them (stand-in 0.16.0) covers that. | `StabilityMatrix.Core/Helper/SafetensorClassifier.cs` 9-57, 74-145; `ViewModels/CheckpointBrowser/CivitDetailsPageViewModel.cs` 1215 (`TryMoveDownloadedCheckpointToDiffusionModelsIfNeededAsync`), 1272; `ViewModels/Settings/MainSettingsViewModel.cs` 1740; `Models/Inference/InferenceWorkflowProfile.Profiles.cs` 390 |
| 45 | While Inference is connected, refreshing its lists no longer replaces them with local files only: local files are added and models only the server reports stay (`ResetToLocal`). This covers checkpoints, diffusion models, text encoders, LoRA, ControlNet and the other lists that go through it, but not the VAE list: that is still replaced by local files only and is never filled from the server. So the blank picker of #22 should no longer happen for diffusion models (read, not run). | `StabilityMatrix.Avalonia/Services/InferenceClientManager.cs` 635-649 (`ResetToLocal`), 654-811 (`ResetSharedProperties`), 704-707 (VAE); no `"VAELoader"` in the list code |
| 46 | A model only the server has (no local file) always gets the checkpoint loader when it is chosen. "Auto" then gives "Default / Checkpoint" at once, without looking at the name or base model, because only a model on the UNet loader or a local DiffusionModels file is looked at. Choosing a workflow such as "Anima" by hand moves such a model to the UNet loader. Choosing a model again afterwards puts it back on the checkpoint loader while the workflow stays, as in #26 (read, not run). | `ViewModels/Inference/ModelCardViewModel.cs` 74-98 (`SelectedUnifiedModel`), 600-622 (picker), 906-910 (`InferWorkflowProfile`), 1118-1126, 1137-1205 (`SyncModelLoaderToProfile`, `canSwitchLoader`); `Models/Inference/InferenceWorkflowProfile.Profiles.cs` 390-394 |
| 48 | The package console does not draw colours: it handles cursor-up (`ESC[nA`), erase-line (`ESC[nK`) and a few private modes, and removes every other escape sequence, colour codes included (`AnsiParser.AnsiEscapeSequenceRegex`). So a colour SMACLE gives its `[SMACLE]` / `[instance]` lines would not show there (read, not run; the author's build may differ). | `StabilityMatrix.Core/Processes/ProcessOutput.cs` 91-142; `StabilityMatrix.Core/Processes/AnsiParser.cs` 5-14 |

## ComfyUI's model detection (commit 5f0d863; read 28 November 2026)

| # | Statement | Where |
| --- | --- | --- |
| 44 | ComfyUI decides that a model is Anima from the names of its weights alone, not from its file name or metadata: a Cosmos Predict2 block (`blocks.0.mlp.layer1.weight`) together with `llm_adapter.blocks.0.cross_attn.q_proj.weight`, both after the file's prefix (`model.diffusion_model.`, `model.model.` or `net.`, whichever more than five weights start with; otherwise `model.`). The `llm_adapter` is part of the Anima model itself. Read in the source, not run against a real Anima file; which prefix real Anima files use was not checked. | `comfy/model_detection.py` 879-883, 1412-1432 (`unet_prefix_from_state_dict`); `comfy/ldm/anima/model.py` 196; `comfy/supported_models.py` 1169-1171 |
| 47 | ComfyUI's `GET /view_metadata/<folder>?filename=<name>` returns only the `__metadata__` part of a safetensors header (at most 1 MB), not the weight names. So through ComfyUI's own API a remote client cannot tell Anima by its weights (#44), only when a file's metadata says so. | `server.py` 751-772 |

## Image-to-video through a remote ComfyUI (Stability Matrix main, commit 3e85ca6 of 23 November 2026; ComfyUI commit 74eb0c4; read 29 November 2026)

Read in the public repositories, not in the author's development build. Seen by the author on 29 November 2026 (Wan 2.2
image-to-video from Inference through the stand-in, on a real instance): ComfyUI refused the job with both errors
below. Only the backslash itself was tried here (#50, a file found by `/` and not by `\` on Linux).

| # | Statement | Where |
| --- | --- | --- |
| 49 | Inference's image-to-video tab always switches the CLIP Vision row on, and the Wan workflow profile uses it, so a Wan image-to-video job always gets a `CLIPVisionLoader`. Its list comes from the server's `CLIPVisionLoader` options (ComfyUI's `models/clip_vision`) with "None" in front; "None" is `HybridModelFile.None`, whose name is `@none`. With nothing in that folder on the instance, the job goes out with `clip_name: "@none"` and ComfyUI refuses it ("Value not in list"). Only a missing choice (null) is caught by Stability Matrix itself. While connected the list keeps what the server reports (`ResetToLocal`, as #45), and it also offers CLIP Vision models to download, which go to the local Models folder, not to the instance. | `StabilityMatrix.Avalonia/ViewModels/Inference/InferenceImageToVideoViewModel.cs` 47; `ViewModels/Inference/VideoModelCardViewModel.cs` 139, 917-929; `Models/Inference/VideoWorkflowProfile.cs` 116-125; `Services/InferenceClientManager.cs` 616-625, 763-772; `StabilityMatrix.Core/Models/HybridModelFile.cs` 25; a download from that list goes to `<Models folder>/<SharedFolderType>` on the PC: `ViewModels/Dialogs/DownloadResourceViewModel.cs` 67-85 |
| 50 | Inference uploads an input image through ComfyUI's own `POST /upload/image` (type `input`, subfolder `Inference`), so it does reach a remote ComfyUI. But the `LoadImage` node then names it with `Path.Combine("Inference", <name>)`, which on Windows is `Inference\<name>`. ComfyUI on Linux takes the backslash as part of a file name and looks for one file called `Inference\<name>` in `input`, which does not exist: "Invalid image file". A `/` works on both (Windows accepts it too). Two helpers build the name: `ImageSource.GetHashGuidFileNameCached("Inference")`, used by image-to-video, SVD image-to-video, ControlNet and IP-Adapter, and `ComfyNodeBuilderExtensions` for image-to-image and its mask. | `StabilityMatrix.Core/Inference/ComfyClient.cs` 447-455; `StabilityMatrix.Avalonia/Services/InferenceClientManager.cs` 814-856; `Models/ImageSource.cs` 309-312; `ViewModels/Inference/InferenceImageToVideoViewModel.cs` 73; `InferenceSvdImageToVideoViewModel.cs` 142; `ControlNetCardViewModel.cs` 113; `Modules/ControlNetModule.cs` 51; `Modules/IPAdapterModule.cs` 48; `Extensions/ComfyNodeBuilderExtensions.cs` 129, 185-186, called from `ViewModels/Inference/SelectImageCardViewModel.cs` 160, 173 |
| 51 | ComfyUI checks a `LoadImage` input with `os.path.join(<input folder>, <name>)` and `os.path.exists`; nothing turns a backslash into a folder separator. | ComfyUI `nodes.py` 1817-1819 (`LoadImage.VALIDATE_INPUTS`); `folder_paths.py` 369-379 (`exists_annotated_filepath`) |
| 52 | ComfyUI's server has no call to delete a file from `input`: it takes uploads (`/upload/image`, `/upload/mask`) and deletes only user data (`/userdata/{file}`), queue entries and history entries. | ComfyUI `server.py` 536-553, 1248-1260, 1305-1315; `app/user_manager.py` 427. Not counted: the optional assets system (off unless ComfyUI is started with `--enable-assets`) has `DELETE /api/assets/{id}` (`app/assets/api/routes.py` 818-839), which removes a database record (`app/assets/services/asset_management.py` 199-215), not a file in `input` (read, not run). |

## Settings in and out of images (Stability Matrix main, commit 3e85ca6; ComfyUI commit 74eb0c4; read 1 December 2026)

Read in the public repositories for SMACLE 0.81.0, not in the author's development build, and not run: Stability
Matrix's way of reading (#53, #54) is copied in Python into `tests/test_image_settings.py`, which shows what it would
read, not that it does.

| # | Statement | Where |
| --- | --- | --- |
| 53 | An image dropped on an Inference tab (from Explorer or from Stability Matrix's own image list) is read by `LoadImageMetadata`. It uses `smproj` (Stability Matrix's own project, only when its type matches the tab), else the A1111-style `parameters` text, else Civitai's `user_comment`, and otherwise says "File does not contain SMProject or Parameters Metadata". It reads ComfyUI's `prompt` (the workflow) but never uses it there. In a PNG it reads tEXt chunks as UTF-8 and iTXt chunks uncompressed, and stops at the first image data (IDAT). | `StabilityMatrix.Avalonia/ViewModels/Base/InferenceTabViewModelBase.cs` 181-327 (`LoadImageMetadata`), 331-410 (`DragOver`, `Drop`); `StabilityMatrix.Core/Helper/ImageMetadata.cs` 84-130 (`GetAllFileMetadata`), 174-244 (`ReadTextChunk`) |
| 54 | The `parameters` text is read by `GenerationParameters.Parse`: the last line must start with `Steps:`, and the text before it is split at `Negative prompt: `. The fields line is `key: value` pairs separated by commas; a comma inside quotes or brackets belongs to the value (`ParseLine`). It reads Steps, Sampler, CFG scale, Seed, Size, Model hash, Model and Civitai resources (a checkpoint's and LoRAs' Civitai version numbers). CFG scale is read with `double.Parse`, in the number format of the thread. | `StabilityMatrix.Core/Models/GenerationParameters.cs` 64-155 (`Parse`; CFG 107), 157-295 (`ParseLine`) |
| 55 | Stability Matrix writes its own images with three text chunks of its own before the image data (observed on 2 December 2026: an Inference image made through the stand-in also carried ComfyUI's `prompt`, the workflow): `parameters` (`<prompt>\nNegative prompt: <negative>\nSteps: …, Sampler: …, CFG scale: …, Seed: …, Size: <w>x<h>, Model hash: …, Model: …`), `parameters-json` (the same values as JSON, property names as in C#: `PositivePrompt`, `CfgScale`, …) and `smproj`. The size it writes is the finished image's own (from its header), not the size it was generated at. The text is built with C# string interpolation, so numbers follow the thread's number format, which by default is that of the language chosen in Stability Matrix (a suspicion that a language with a decimal comma gives `CFG scale: 4,5`; not run). | `StabilityMatrix.Avalonia/Helpers/PngDataHelper.cs` 97-103 (size from the header), 106-127 (the three chunks; the text 111-116); `StabilityMatrix.Avalonia/Languages/Cultures.cs` 110-133; `StabilityMatrix.Core/Models/Settings/Settings.cs` 20 (`NumberFormatMode.CurrentCulture`) |
| 56 | From such text Inference fills in the prompt and negative prompt, steps, CFG, size, seed, sampler and scheduler, and the model. The sampler only when its name is one of 28 in a fixed table ("Euler a" is euler_ancestral with normal, "DPM++ 2M Karras", …). For other combinations Stability Matrix writes `<sampler's display name> <scheduler's display name>` ("ER SDE simple"), which its own table cannot read back. The model is found by `Model hash` first (the start of a local file's SHA256 from its `.cm-info.json`). Only without a hash does it look by name (a file path ending in `Model`, or a display name starting with it): a hash it cannot find gives no model at all. A model in the DiffusionModels folder gets the UNet loader. LoRAs only come from Civitai version numbers; text encoder, VAE, CLIP skip and upscaler are not read. | `StabilityMatrix.Avalonia/ViewModels/Inference/InferenceTextToImageViewModel.cs` 439-451; `ViewModels/Inference/PromptCardViewModel.cs` 792-796; `ViewModels/Inference/SamplerCardViewModel.cs` 736-754, 768 (the fallback name); `StabilityMatrix.Core/Helper/GenerationParametersConverter.cs` 9-40 (the table), 48-51; `ViewModels/Inference/ModelCardViewModel.cs` 973-1032 (hash 983-997, name 999-1003, UNet 1024-1031) |
| 57 | ComfyUI's `SaveImage` writes the workflow it was sent as a `prompt` text chunk, and a `workflow` chunk only when the job's `extra_pnginfo` has one (SMACLE sends none), unless ComfyUI was started with `--disable-metadata`. | ComfyUI `nodes.py` 1702-1716 |

## Hires fix (Stability Matrix main, commit 3e85ca6; ComfyUI commit 74eb0c4; read 2 December 2026)

Read in the public repositories for SMACLE 0.82.0, not run.

| # | Statement | Where |
| --- | --- | --- |
| 58 | Inference's HiresFix: the new size is the size so far times "Upscale by". With an upscale model, the latent is decoded, enlarged with `UpscaleModelLoader` + `ImageUpscaleWithModel`, scaled to the new size with `ImageScale` (`bilinear`, crop disabled), encoded, and sampled again by a `KSampler` with the same seed, its own steps, CFG and denoise, and the sampler and scheduler of the pass (or the primary ones). With a latent upscaler it is `LatentUpscale` instead. | `StabilityMatrix.Avalonia/ViewModels/Inference/Modules/HiresFixModule.cs` 55-167; `StabilityMatrix.Core/Models/Api/Comfy/Nodes/ComfyNodeBuilder.cs` 1480-1554 (`Group_UpscaleWithModel`, `Group_Upscale`) |
| 59 | Stability Matrix rounds a scaled size down to whole pixels, not to a multiple of 8 or 16. ComfyUI's VAE then cuts an image whose side is not a multiple of its compression (8 for most) down to one, from the middle. SMACLE rounds to a multiple of 16 instead, so nothing is cut. | `StabilityMatrix.Core/Extensions/SizeExtensions.cs` 7-10; ComfyUI `comfy/sd.py` 1245-1254 (`vae_encode_crop_pixels`) |
| 60 | With a denoise below 1, ComfyUI's `KSampler` works out the sigmas for `steps / denoise` steps and runs the last `steps` of them: a pass runs exactly the number of steps it is given, at its own (bigger) size. | ComfyUI `comfy/samplers.py` 1432-1442 (`set_steps`) |
| 61 | ComfyUI's VAE decode falls back to tiled decoding by itself when memory runs out ("Ran out of memory when regular VAE decoding, retrying with tiled VAE decoding"). | ComfyUI `comfy/sd.py` 1403-1410 |
| 62 | `ImageScale` takes `image`, `upscale_method` (nearest-exact, bilinear, area, bicubic, lanczos), `width`, `height` and `crop` (disabled, center); `VAEEncode` takes `pixels` and `vae`. | ComfyUI `nodes.py` 1892-1901, 385-388 |

## Short forms of base models on Civitai (model pages; read 3 December 2026)

Seen on the pages named, for SMACLE 0.84.0 (maker's notes on a page with versions for several base models). Usage by
makers, not a standard: where a page does not spell a short form out, that is said.

| # | Statement | Where |
| --- | --- | --- |
| 63 | "ILL" and "ANM" pair Illustrious and Anima in titles ("Vetehine ┃ Moonlace ILL & ANM", version "v.0.1 3.8B ANM" with base model Anima; the description has a "# Illustrious" block and a "### ANIMA" block with different settings). Not spelled out on the page. "IL" for Illustrious: Nova Anime XL's version "IL v19.0" (base model Illustrious), whose description also has separate "(Pony)" and "(Illustrious)" settings. "ANM" also means *Anime*: "Dot ANM - Dot Anime", base model Illustrious (July 2025). "NAI-XL" is NoobAI-XL's own short name ("NoobAI-XL (NAI-XL)"), while "NAI" also stands for NovelAI (pixlstash). "ZIT" for Z-Image Turbo ("Z image turbo (ZIT)"). From pixlstash's list of labels: ILXL Illustrious, PDXL Pony V6, QIE Qwen-Image-Edit, SD15, SDXL; ZIB and F1D / F1S named there without being spelled out (not used by SMACLE). No fixed short form found for Animagine. | civitai.com models 2220234, 2170933, 376130, 1805420, 833294, 2523771, 2874772; github.com/Pikselkroken/pixlstash issue 1951 |

## GGUF text encoders (ComfyUI commit 8211077 of 3 December 2026; ComfyUI-GGUF commit 6ea2651 of 12 January 2026; read 3 December 2026)

Read in the public repositories for SMACLE 0.85.0, not run on an instance.

| # | Statement | Where |
| --- | --- | --- |
| 64 | ComfyUI itself reads no `.gguf` model files: its model folders take `.ckpt`, `.pt`, `.pt2`, `.bin`, `.pth`, `.safetensors`, `.pkl` and `.sft`. When started with `--disable-dynamic-vram`, its start-up even advises, for people who use GGUF, "using native ComfyUI model formats instead". | ComfyUI `folder_paths.py` 10, `main.py` 682-689 (8211077) |
| 65 | ComfyUI-GGUF adds `.gguf` to the text encoder folders ("clip_gguf" on `text_encoders` and `clip`) and a `CLIPLoaderGGUF` whose `clip_name` lists the ordinary text encoders and the `.gguf` ones, and whose `type` is CLIPLoader's own list. It reads GGUF text encoders of the architectures t5, llama, qwen2vl, qwen3, qwen3vl and gemma3; for qwen3 it maps the names to ComfyUI's and loads no tokenizer from the file. Requirements: `gguf>=0.13.0`, sentencepiece, protobuf. Licence Apache-2.0. | ComfyUI-GGUF `nodes.py` 27-33, 202-220, 321-323; `loader.py` 13, 470-505; `requirements.txt` |
| 66 | ComfyUI's `CLIPLoader` has no "anima" type (its list: stable_diffusion, stable_cascade, sd3, stable_audio, mochi, ltxv, pixart, cosmos, lumina2, wan, ...). A Qwen3 0.6B text encoder is recognised by its weights and always loaded as Anima's (`comfy.text_encoders.anima.te`, `AnimaTokenizer`), whatever the type; ComfyUI's log then says "Requested to load AnimaTEModel_" (seen 3 December 2026). | ComfyUI `nodes.py` 1021, `comfy/sd.py` 1769, 1873, 2156-2158 |

## What a fair comparison has (read 3 December 2026, for SMACLE 0.88.0)

Read in the sources named, not run. AUTOMATIC1111's web UI is not one of SMACLE's partners; it is named here as the
best-known example of how people compare images.

| # | Statement | Where |
| --- | --- | --- |
| 67 | Anima's model card: tag order "[quality/meta/year/safety tags] [1girl/1boy/1other etc] [character] [series] [artist] [general tags]"; tags lowercase with spaces; plain language and tags can be mixed; for plain language "at least 2 sentences" ("Extremely short prompts can give unexpected results"); suggested start of a prompt "masterpiece, best quality, score_7, safe, "; recommended negative "worst quality, low quality, score_1, score_2, score_3, artist name, blurry, jpeg artifacts, chromatic aberration" (read word for word in its README.md on 5 December 2026). | huggingface.co/circlestone-labs/Anima (model card) |
| 68 | AUTOMATIC1111's X/Y/Z plot keeps the seeds fixed unless "Keep -1 for seeds" is ticked, draws a legend by default, and has "Prompt S/R" as an axis; its "Prompts from file or textbox" takes one prompt per line. | stable-diffusion-webui commit 82a973c, `scripts/xyz_grid.py` 247, 444-449; `scripts/prompts_from_file.py` 131 |
| 69 | Diffusers' guide to evaluating models fixes the seed so that every checkpoint starts from the same noise, and compares models by showing people several images per prompt (PartiPrompts) and letting them pick the one that fits best ("For 10 parti prompts, 4 generated images are shown and the user selects the image that suits the prompt best"). | huggingface.co/docs/diffusers/main/en/conceptual/evaluation. *Checked 9 December 2026:* the English page is no longer in diffusers' `main` (1b352f6); the Korean copy `docs/source/ko/conceptual/evaluation.md` has the same text. It seeds once (`torch.manual_seed`, line 165) and passes that generator to both checkpoints (167, 176) without seeding again, so "the same noise" is our reading, not its words; the PartiPrompts sentence is line 54 there. |
| 70 | What benchmarks of prompt following test: T2I-CompBench colour, shape and texture binding, spatial and non-spatial relationships, complex compositions; GenEval object co-occurrence, position, count and colour. | arXiv 2307.06350 and 2310.11513 (abstracts on huggingface.co/papers) |
| 71 | On Anima's own page, the maker of an abliterated Qwen3 0.6B encoder called its changes to the images "very subtle"; a reply argued the model expects embeddings from the encoder it was trained with. | huggingface.co/circlestone-labs/Anima/discussions/183 |

## Images in Stability Matrix's output browser (read 4 December 2026, public repository at 3e85ca6, not run)

The author runs a development build; the public repository may differ from it.

| # | Statement | Where |
| --- | --- | --- |
| 72 | The output browser lists .png, .jpg, .jpeg, .gif and .webp; "Send to Inference" is shown only when generation parameters were read from the file. | `StabilityMatrix.Core/Models/Database/LocalImageFile.cs` 211-218 (images; video 220-227); `StabilityMatrix.Avalonia/Views/OutputsPage.axaml` 299-304 |
| 73 | Parameters are read for .webp from the EXIF tag ImageDescription (IFD0), as Stability Matrix's own JSON (parameters-json), and for .png from the text chunks `parameters-json`, then `parameters` (A1111 text), then `user_comment`; for .jpg/.jpeg/.gif none are read there. Inference itself writes a WebP with ImageDescription = parameters-json and Software = the project (smproj). | `LocalImageFile.cs` 107-167; `StabilityMatrix.Avalonia/ViewModels/Base/InferenceGenerationViewModelBase.cs` 541-548 |
| 74 | A file dropped on Inference goes through `GetAllFileMetadata`: for .jpg/.jpeg it reads the EXIF UserComment (the first 8 bytes skipped, the rest as UTF-16 big-endian). | `StabilityMatrix.Core/Helper/ImageMetadata.cs` 84-105; `StabilityMatrix.Avalonia/ViewModels/Base/InferenceTabViewModelBase.cs` 182-192 |

## Vast.ai's ComfyUI image: the example workflow (read 4 December 2026, vast-ai/base-image at 41c7542, not run)

| # | Statement | Where |
| --- | --- | --- |
| 75 | The provisioner fetches every workflow named in `PROVISIONING_COMFYUI_WORKFLOWS` and downloads the models its nodes list (`properties.models`: url, name, directory) into `ComfyUI/models/<directory>/`; with the variable empty it logs "No workflows configured, nothing to do". The workflow is otherwise used only to make the serverless worker's benchmark (`convert-workflows.sh`, which exits 0 without workflows; run with `|| true`). So removing the variable from a template only stops that download. | `derivatives/pytorch/derivatives/comfyui/ROOT/opt/instance-tools/lib/provisioner_comfyui/__init__.py` 34-75, 171-195; `.../comfyui/Dockerfile` 138-145; `.../ROOT/opt/instance-tools/bin/convert-workflows.sh` 37-39; `.../ROOT/opt/supervisor-scripts/api-wrapper.sh` 20 |
| 76 | Each service of the image (ComfyUI, Instance Portal, Jupyter, Syncthing, API Wrapper) starts only when its name is in `PORTAL_CONFIG` (`/etc/portal.yaml`, a case-insensitive grep); otherwise it logs "Skipping ... startup (not in /etc/portal.yaml)". So the entry `...:18188:/:ComfyUI` must stay in a template SMACLE uses, even with its public port left out. The QA template mirrors the production ComfyUI template: ports 1111, 8080, 8188, 8288, 8384, 3000; env COMFYUI_ARGS (with `--port 18188`), COMFYUI_API_BASE (only for the API Wrapper), PORTAL_CONFIG, OPEN_BUTTON_PORT/TOKEN, JUPYTER_DIR, DATA_DIRECTORY, PROVISIONING_COMFYUI_WORKFLOWS. | `ROOT/opt/supervisor-scripts/utils/exit_portal.sh` 30-50; `derivatives/.../comfyui/ROOT/opt/supervisor-scripts/comfyui.sh` 8-11, `api-wrapper.sh` 10; `ROOT/opt/supervisor-scripts/syncthing.sh` 8; `derivatives/.../comfyui/templates/comfyui-qa/template.yml` |

## How people compare Anima checkpoints (read 5 December 2026, for SMACLE 0.89.0)

| # | Statement | Where |
| --- | --- | --- |
| 77 | A comparison of Anima derivative checkpoints keeps sampler `er_sde` with scheduler `simple` for every model ("so they stay comparable"), seed 42, 30 steps at CFG 4.5, and only for turbo/distilled checkpoints their makers' steps and CFG (8 or 16 steps at CFG 1). Test prompts: one figure full body on a white background, one running outdoors with a castle behind, two figures side by side, a cafe scene; judged on features carrying over, colours staying put, the number of figures, style, background detail and speed. One image per model per prompt, which the author calls a small sample. | lilting.ch/en/articles/anima-2b-derivatives-latest-compare |
| 78 | A ComfyUI workflow comparing Anima with other anime models (a copy kept on Hugging Face) uses er_sde, scheduler simple, 30 steps, CFG 4 and one fixed seed for every model. | huggingface.co/UdonJP/Anima, `anima_comparison.json` |
| 79 | An evaluation of anime models over 1000 Danbooru prompts kept every model on the same settings ("for simplicity"), and warns that fine-tunes or merges "may produce nicer images but at the cost of controllability". | huggingface.co/gustproof/sd-models, `posts/eval_basics.md` |
| 80 | ComfyUI makes a job's starting noise with `torch.randn(latent_image.size(), ..., generator=generator)` after `torch.manual_seed(seed)`: the noise has the shape of the latent, so the same seed at another width and height gives other starting noise, not the same picture turned or cropped (0.96.0, "each test in its own frame"). Read in the source on 6 December 2026, not run. | ComfyUI `comfy/sample.py` 9-11 and 22-27, master 237920d |

## Inference's lists, the Anima profile and number format (Stability Matrix; read 9 December 2026, not run)

| # | Statement | Where |
| --- | --- | --- |
| 81 | Inference's VAE list is the local model index plus Stability Matrix's own built-in download list (two MiniMax VAEs); it is never filled from the connected ComfyUI. | `StabilityMatrix.Avalonia/Services/InferenceClientManager.cs` 703-712; `StabilityMatrix.Core/Helper/RemoteModels.cs` 387-414 (`VaeModels`, `VaeModelFiles`) (public `main` 3e85ca6) |
| 82 | Stability Matrix's own Anima workflow profile recommends sampler `er_sde`, scheduler `simple`, 30 steps, CFG 4. | `StabilityMatrix.Avalonia/Models/Inference/InferenceWorkflowProfile.Profiles.cs` 200 (`RecommendedDefaults`) (v2.17.0, d497418) |
| 83 | Choosing a language sets the culture only on the current thread (`Thread.CurrentThread.CurrentCulture` / `CurrentUICulture`); `DefaultThreadCurrentCulture` is not set anywhere in the repository. Suspicion, not run: text written on another thread would then use the default culture instead of the chosen one, which might explain why the author's test build wrote `CFG scale: 4.5` with German chosen (brief B14). Which thread writes the `parameters` text was not traced. | `StabilityMatrix.Avalonia/Languages/Cultures.cs` 129-130; search of the whole tree (public `main` 3e85ca6) |

## Vast.ai's ComfyUI service and the first start (public repository vast-ai/base-image; read 9 December 2026, not run)

| # | Statement | Where |
| --- | --- | --- |
| 84 | The service script reads `${WORKSPACE}/.env` once, near its top (line 6, through `utils/environment.sh` 1-4), then waits while `/.provisioning` exists (25-28), and only then sets `COMFYUI_ARGS` to its default (30) and starts ComfyUI (34-36). So a line SMACLE writes to `.env` while the script waits on a new instance does not reach that first start; a restart reads `.env` again. Seen to fit on a real instance on 9 Dec 2026 (sage chosen, the first start used pytorch, a restart used sage); whether the image on the instance is exactly this commit is not known. | `derivatives/pytorch/derivatives/comfyui/ROOT/opt/supervisor-scripts/comfyui.sh` 6, 25-36; `ROOT/opt/supervisor-scripts/utils/environment.sh` 1-4 (99db19e; unchanged at 8e7cd4b, 8 Dec 2026) |

## ComfyUI's answer about itself (public repository Comfy-Org/ComfyUI; read 9 December 2026, not run)

| # | Statement | Where |
| --- | --- | --- |
| 86 | ComfyUI's `ImageUpscaleWithModel` works in tiles of 512 with an overlap of 32 (halved after running out of memory) and makes a progress bar of its own with one step per tile (`get_tiled_scale_steps`); `tiled_scale` updates it once per tile, and the progress bar sends ComfyUI's websocket "progress" message. So an upscale after sampling shows as one more progress series. Read in the public repository, not the ComfyUI on the author's instances; not run. | `comfy_extras/nodes_upscale_model.py` 85-95 (also at 74eb0c4: 85, 86, 94); `comfy/utils.py` 1174-1177, 1245, 1291, 1296-1297; `main.py` 515-531 (master at 9088485, 10 Dec 2026) |
| 85 | ComfyUI's `GET /system_stats` answers with `system.comfyui_version`, `system.argv` (its start arguments) and `devices`, each with a `name`, the primary device first. Read in the public repository; the ComfyUI on the author's instances is Vast.ai's, whose version is not known. Used by the line once ComfyUI is up (SMACLE 0.96.3). | ComfyUI `server.py` 775-823 (74eb0c4) |

## Model cards and popularity (public web pages; read 10 December 2026 as stored copies of the pages, not run)

Hugging Face model cards are the makers' own words; the pages of other people (community) are named as such where SMACLE uses them. Civitai figures are from community articles about Civitai's public statistics, not from Civitai itself.

| # | Statement | Where |
| --- | --- | --- |
| 87 | Pony Diffusion V6 XL's card: Euler a with 25 steps, CLIP skip 2, 1024 px; prompts start with the score tags `score_9, score_8_up, score_7_up, score_6_up, score_5_up, score_4_up`; special tags such as `rating_safe`; no negative prompt needed in most cases; trained on plain sentences and tags. Not on the card: CFG and scheduler. | https://huggingface.co/LyliaEngine/Pony_Diffusion_V6_XL |
| 88 | Illustrious XL v0.1's card (the makers' own page): Euler a, 20 to 28 steps, CFG 5 to 7.5, composition tags such as "upper body" or "full body", quality tags `masterpiece, best quality, good quality`. Not on the card: CLIP skip. Version 1.0 mixes plain sentences with tags (read on a copy of its card). Public repository, not run. | https://huggingface.co/OnomaAIResearch/Illustrious-xl-early-release-v0 |
| 89 | NoobAI-XL 1.0's card: based on Illustrious, trained on Danbooru and e621 tags; Euler a, 25 to 30 steps, CFG 5 to 6; a prompt starts with `masterpiece, best quality, newest, absurdres, highres, safe,` and a negative prompt is given (SMACLE does not copy it). Not on the card: CLIP skip, a scheduler. The 0.77 page, which SMACLE used before 0.97.0, gave no card text when read. | https://huggingface.co/Laxhar/noobai-XL-1.0 |
| 90 | Krea 2 Turbo's card: 8 steps, guidance 0.0 (not explained), no sampler or scheduler named, plain sentences, no mention of negative or JSON prompts, no text encoder or VAE named. Community, not the card (SMACLE says so): text encoder Qwen3-VL 4B through CLIPLoader type `krea2` and the VAE `qwen_image_vae` (also Anima's); Turbo with `er_sde` and `simple`, CFG 1 (a ComfyUI package); Raw with 52 steps and CFG 3.5 (a community upload of quantised files). Sources disagree on when ComfyUI got native support (0.25.0 or 0.26.0); the ComfyUI on the author's instances was 0.46.0 on 10 December. | https://huggingface.co/krea/Krea-2-Turbo; community: https://comfyui-mcp.artokun.io/docs/blog/krea2-comfyui, https://huggingface.co/Winnougan/Krea-2-Base-Turbo-NVFP4-FP8-INT8 |
| 91 | MOSS Image's SFT card: flow-matching Euler, 50 steps, CFG 3, shift 5, 1024 x 1024, sizes in multiples of 16; plain sentences, tag sequences and JSON layouts; negative prompt empty by default; the VAE is the FLUX.2 small decoder. Not on the card: a scheduler, quality tags, the text encoder. OpenMOSS's ComfyUI notes: native loaders, CLIPLoader type `moss_image`, the built-in model's shift defaults to 5. (Not confirmed when read again on 12 December 2026: see the note at the top of this file.) Community: the text encoder is Qwen3.5 9B. The type list of the author's instance showed "moss", so SMACLE matches on "moss". | https://huggingface.co/OpenMOSS-Team/MOSS-Image-SFT; https://github.com/OpenMOSS/MOSS-Image/blob/main/comfyui/README.md |
| 92 | Civitai refused the assistant's own lookups on 10 December 2026 (HTTP 403 from the coding assistant's machine; the web-reading tool was stopped by Civitai's robots rules), so the exact `baseModel` spelling Civitai uses for Krea 2 and MOSS Image is not established; SMACLE recognises them by the start of the name. Civitai's public ecosystems page lists "Krea 2" and "MOSS Image" as ecosystems. | https://civitai.com/ecosystems |
| 93 | Why these six base models (figures of late 2026, from community articles about Civitai's public statistics, not run): generations per day on Civitai's own generator, Illustrious about 1.7 million, Pony about 0.37 million, then Krea 2, Anima and SDXL about 0.15 million each (Anima and Krea 2 are said to be more popular for local use than on the site); downloads per day Illustrious about 0.25 million, Pony rarely above 50,000; new LoRAs in one month: Anima 9,239, Illustrious 7,695, Krea 2 3,813. NoobAI is its own ecosystem on Civitai and ranks high in downloads (a September weekly ranking, one week); the author chose it as the fifth. | https://civitai.com/articles/37734 (31 October 2026); https://civitai.com/articles/37827; https://www.creativeainews.com/articles/best-open-source-ai-image-models-2026/ |
| 96 | Illustrious XL v1.0's card (`OnomaAIResearch/Illustrious-XL-v1.0`, the makers' own page): a native resolution of 1536 x 1536 within SDXL, resolutions from 512 x 512 up to 1536 x 1536 (1248 x 1824 named as one that works), and no word on 1024 against 1536. It gives no quality tags for the prompt, no negative prompt and no sampler, steps or CFG. Read on 13 December 2026 through WebFetch, which answers with a small model's reading of a stored copy of the page (12 December, 13:28 UTC): the sentences were not compared word for word with the page. A claim of the makers; whether the checkpoint holds up at 1536 x 1536 in practice was not tested. | https://huggingface.co/OnomaAIResearch/Illustrious-XL-v1.0 |
| 97 | NoobAI-XL 1.0's card: prompt start `masterpiece, best quality, newest, absurdres, highres, safe,` and a negative prompt of 17 terms: nsfw, worst quality, old, early, low quality, lowres, signature, username, logo, bad hands, mutated hands, mammal, anthro, furry, ambiguous form, feral, semi-anthro. Also Euler a, 25 to 30 steps, CFG 5 to 6, around 1024 x 1024 in total area (832 x 1216 preferred). Read on 13 December 2026 through WebFetch (a small model's reading of a stored copy from 04:07 UTC; the first answer cut the negative prompt short, the second listed the 17 terms): compared on the same day by the coding assistant with the model's README (`raw/main/README.md`, a copy dated 26 September 2026; read in two quoted pieces through a web summary): the same 17 terms in the same order. Nobody saw the page itself word for word; the list is shipped in SMACLE 0.99.0 (`NOOBAI_NEGATIVE`). | https://huggingface.co/Laxhar/noobai-XL-1.0 |

## Vast.ai's command line tool (public repository vast-ai/vast-cli at 50c16ea; read 12 December 2026, not run)

Added during the read-through before the repository went public: both statements were made earlier (CHANGELOG.md
0.74.1, `docs/DEVELOPER_BRIEF.md` "Vast.ai findings") without a row here. Paths are relative to the repository root.

| # | Statement | Where |
| --- | --- | --- |
| 94 | The command line tool judges an instance by what was asked of it first, `intended_status`, and by the status it reports (`actual_status`) only when there is none: `status = instance_info.get('intended_status') or instance_info.get('actual_status')`. SMACLE shows "starting (now: exited)" from the same two fields (0.74.1). | `vast.py` 8238, 8727 (50c16ea) |
| 95 | The tool's ssh address (`_ssh_url`): when the instance has a port mapping for `22/tcp`, the address is `public_ipaddr` and that mapping's `HostPort`; otherwise it falls back to `ssh_host` and `ssh_port`, plus one when the instance's `image_runtype` contains "jupyter". | `vast.py` 4529-4570 (50c16ea) |

## Dynamic Prompts, a templating language for prompts (public repository adieyal/sd-dynamic-prompts; read 13 December 2026, not run)

(Same table columns as above.)

| 98 | The Dynamic Prompts extension for Automatic1111 (public repository `adieyal/sd-dynamic-prompts`, `docs/SYNTAX.md`; read 13 December 2026 as a search result and stored copies of the page, not run): the templating language has variants (`{summer|autumn|winter|spring}` makes one of the four per prompt; `{2$$ and $$A|B|C}` chooses several) and wildcards (`__season__` takes a line from a text file `season.txt`). The names "variants" and "wildcards" are the extension's own. Not checked: how ComfyUI users get the same (custom nodes), and whether Stability Matrix's Inference has anything like it. | the extension's `docs/SYNTAX.md` (public, no commit read) |

## KoboldCpp (public repository LostRuins/koboldcpp at bc74893 of 6 December 2026, version 1.126.2; read 13 December 2026, not run)

Read for KoboldCpp on the instance (first as a parked idea, 13 December 2026; built in `smacle_kobold.py` since 1.0.0). Public repository, not a build the author runs. Paths are relative to the repository root; `koboldcpp.py` line numbers are those of this commit.

| # | Statement | Where |
| --- | --- | --- |
| 99 | Version and licence: `KcppVersion = "1.126.2"`; KoboldCpp and its web UI "KoboldAI Lite" are licensed under the GNU AGPL v3.0, unless a file states otherwise (bundled parts keep their own licences). | `koboldcpp.py` 136; `LICENSE.md`; `README.md` 290-291 (bc74893) |
| 100 | Linux: the README offers one executable, `koboldcpp-linux-x64` (also `-nocuda` and `-oldpc`), from the project's GitHub releases, made executable with `chmod +x` and started from a terminal; it says no installation and no external dependencies are needed. Not tried: whether the CUDA build runs on Vast.ai's ComfyUI template. | `README.md` 29, 56-63 (bc74893) |
| 101 | Start options, from their help texts: `--host` "Host IP to listen on. If this flag is not set, all routable interfaces are accepted." (so SMACLE would have to pass `--host 127.0.0.1`, rule 4); `--port` (5001 by default, `defaultport = 5001`); `--model` accepts a file or, for several values, URLs, and a URL is downloaded only when it starts with http(s) and ends in .gguf, .safetensors, .ggml or .bin; `--usecuda` for NVIDIA; `--gpulayers` -1 means autofit (the default); `--skiplauncher` skips the window; `--quiet` hides generation inputs and outputs in the terminal; `--remotetunnel` opens a Cloudflare tunnel to the internet (never to be used here); `--password` requires a Bearer key for generation; `--savedatafile` creates a persistent database file on the server only when given. The server binds an IPv4 socket (and an IPv6 one, which simply fails for an IPv4 address) to `(args.host, port)`; an empty host is Python's all-interfaces address, so without `--host` it is open to the network (read in `RunServerMultiThreaded`, not run). | `koboldcpp.py` 190, 15988-16177, 13988-14009, 9819-9850 (bc74893); `README.md` 128 |
| 102 | Interfaces on the default port: KoboldCpp's own API, an OpenAI-compatible API under `/v1`, interactive API documentation under `/api`, and the KoboldAI Lite web UI at the root. The README says the Lite UI can import Tavern character cards from a file or external sites; the import itself was not run. | `README.md` 27, 133-146 (bc74893) |
| 103 | Not checked: GPU memory use next to ComfyUI on one card, what "autofit" does when another program holds memory, where `--model` URL downloads are saved (`"auto"` in `downloader_internal`), the generate calls of the API in detail, where the Lite UI keeps saves when `--savedatafile` is not given, and how well any model handles character cards. | (not read) |
| 104 | The release SMACLE 1.0.0 pins: the tag `v1.126.2` points at commit bc74893ef2ea394273bdc0a43bb4368a85d13151, the commit read above (seen with `git ls-remote --tags` by the coding assistant on 18 December 2026). The release asset `koboldcpp-linux-x64` is 668218528 bytes with SHA256 13c5fc9b…d654d, from GitHub's release data; on 18 December 2026 the coding assistant downloaded that asset and hashed it, and size and SHA256 matched. The file was not run. SMACLE checks the SHA256 on the instance after the download (`KOBOLD_BIN_SHA256` in `smacle_kobold.py`). | GitHub, LostRuins/koboldcpp: tag `v1.126.2`, release asset (not a file of the repository) |
| 105 | `--preloadstory`: "a prepared story json save file to be hosted on the server, which frontends (such as KoboldAI Lite) can access over the API" (help text). With the option given, the file is read once at start-up into memory (`open(..., 'rb').read()`) and answered from memory at `/api/extra/preloadstory` (an empty object when none was loaded); a file that is invalid or not found only prints a warning. So it is not needed once KoboldCpp answers. Not run. Whether KoboldAI Lite takes sampler settings out of such a file, or accepts a loose Tavern card, was not checked. | `koboldcpp.py` 16073, 14923-14950, 8301-8305 (bc74893) |
| 106 | Activity, for SMACLE's automatic stop: `GET /api/extra/perf` answers `queue` (requests waiting), `idle` (0 while a generation runs: `modelbusy` locked or a batch running) and `idletime` (seconds since `last_req_time`, which is set at start-up and when a generation request is accepted). Not run. The other options SMACLE passes: `--quiet` (16077), `--remotetunnel` (16080, never used), `--savedatafile` (16082, never used), `--skiplauncher` (16101), `--contextsize` (15995), `--usecuda` (15988), `--host` (15997). | `koboldcpp.py` 7973-8017, 250, 9039, and the lines named (bc74893) |

## ComfyUI's video nodes (public repository comfyanonymous/ComfyUI at 87b827b; read 22 December 2026, not run)

The version on Vast.ai's template was not looked at and may be older.

| # | Statement | Where |
| --- | --- | --- |
| 107 | `WanImageToVideo` scales the start image to the asked width and height with a centre crop (`common_upscale(..., "bilinear", "center")`). | `comfy_extras/nodes_wan.py`, class `WanImageToVideo` |
| 108 | `SaveVideo` writes the prompt and the workflow into the video file unless ComfyUI runs with `--disable-metadata`, and reports the file under `images` (with `animated`), as image nodes do. | `comfy_extras/nodes_video.py`, class `SaveVideo`; `comfy_api/latest/_ui.py`, class `PreviewVideo` |
| 109 | Core nodes exist to take frames out of a video or batch (`GetVideoComponents`; `ImageFromBatch`, where index -1 is the last frame) and to join videos in order (`ConcatenateVideo`, "without decoding compatible encoded inputs"). | `comfy_extras/nodes_video.py`; `comfy_extras/nodes_images.py` |

## Civitai's model files and versions (public repository civitai/civitai, main at 5991a4e084c444962d7e2483fd8cf7d92ddecd22; read 25 December 2026, not run)

The live site may run other code.

| # | Statement | Where |
| --- | --- | --- |
| 110 | The file types Civitai knows for a model version include `Model`, `Pruned Model`, `Diffusion Model` and `UNet` (the model's own weights) next to extras such as `VAE` and `Text Encoder`. | `src/server/common/constants.ts`, `modelFileTypes` (lines 135-153); `src/utils/file-display-helpers.ts`, lines 291-296 |
| 111 | A version's main file is chosen by `getPrimaryFile`, and the API marks it `primary`. | `src/server/utils/model-helpers.ts`; `src/pages/api/v1/model-versions/[id].ts` |
| 112 | The public API reference shows `baseModel` per version and `type` and `primary` per file, and says nothing about the order of versions. | developer.civitai.com/site/reference/models (documentation page, read the same day) |
| 113 | `model.service.ts` orders versions by `index` ascending, so the first is the maker's order and not surely the newest. Not traced: that this is the query that serves the public API. | `src/server/services/model.service.ts` |

## CodeQL's path check (public repository github/codeql, main at 6afd16cfdb1dc09ad37c1da20e5490c6b6b08f2b; read by the coding assistant 25 December 2026, not run)

GitHub's scan may run another version.

| # | Statement | Where |
| --- | --- | --- |
| 114 | For Python path injection, `os.path.realpath` counts as normalising and not as a file access, and `str.startswith` as the check after it; `Path.resolve` and `is_file` count as file accesses; `Path.parents` is not recognised as a check. | `python/ql/lib/semmle/python/frameworks/Stdlib.qll` (lines 1005-1069, 1125-1132, 2793-2812, 5273-5284); `security/dataflow/PathInjectionQuery.qll` |

## Hugging Face's download link (the website, read by the assistant 25 December 2026)

| # | Statement | Where |
| --- | --- | --- |
| 115 | The download link on a model file's page is the file's `/resolve/` address with `?download=true` after it. | huggingface.co, one file page (`hvgfgh/PromptGacha`, the Q8_0 `.gguf`); not the site's code |

## ComfyUI's interrupt (public repository comfyanonymous/ComfyUI; read by the coding assistant 26 December 2026, not run)

| # | Finding | File and line |
|---|---|---|
| 116 | `POST /interrupt` accepts a `prompt_id` since commit `464ba1d6140eda6a0173703ac00c69f7fddab6ba` (#9607), first tag v0.3.57 (`b0338e9`); it then interrupts only when that job is running. Without an id, and in v0.3.56 (`4449e14`) with any body, it stops whatever runs. Same contract at `42fcf29`. | `server.py` 730 (v0.3.57), 730-733 (v0.3.56), 1274-1302 (`42fcf29`) |
| 117 | In a `GET /queue` item, element `[1]` is the prompt_id. | `server.py` 1168-1174 and the `/interrupt` handler (`42fcf29`) |

## Post formats (read 26 December 2026)

| # | Finding | Where |
|---|---|---|
| 118 | Gathering of Tweakers codes: `[b]`, `[list]` with `[li]` or `[*]`, `[url=...]` (quoted when the value holds spaces, commas or quotes), `[quote]`, `[norml]` (alias `[plain]`: codes inside are not processed; no short close), `[nosmilies]`, a backslash before a tag stops it, `[~"name"]` notifies a user. `[b]`, `[url=...]`, `[list]` with `[li]` and `[quote]` seen rendered in the author's post of 26 December; the others not tried. | gathering.tweakers.net/forum/faq/ubb, the help page (read by the assistant in the built-in browser); not the forum's code |
| 119 | A Discord message's content is at most 2000 characters. That the app allows 4000 with Nitro was not looked up. | docs.discord.com/developers/resources/message (a stored copy of 25 December) |

## ComfyUI's progress messages (public repository comfyanonymous/ComfyUI at `42fcf29`; read 27 December 2026, not run)

| # | Finding | File and line |
|---|---|---|
| 120 | Every progress bar, not only the sampler's, is sent as a "progress" message with `value`, `max`, `prompt_id` and `node`. An upscale model makes one with a step per tile (512, overlap 32): 832 x 1216 gives 2 x 3 = 6. | `main.py` 513-517; `comfy_extras/nodes_upscale_model.py` 93-94; `comfy/utils.py` 1177-1180 |

## The negative prompt at CFG 1 (public repository comfyanonymous/ComfyUI at `798b234`; read 27 December 2026, not run)

| # | Finding | File and line |
|---|---|---|
| 121 | At CFG 1 the negative prompt is not worked out (`uncond_ = None`) unless `disable_cfg1_optimization` is set. The `_cfg_pp` samplers set it themselves, so they do use it. SMACLE's workflow sets no such option. RES4LYF at SMACLE's pinned commit sets it in some places; only one was read (only when its `cfg_cw` is not 1), the others and their effect with a plain KSampler were not traced. | `comfy/samplers.py` 621-624 (`sampling_function`); `comfy/k_diffusion/sampling.py` 1394, 1440, 1485, 1525, 1601; `comfy/model_patcher.py` 116-119 |

## Stability Matrix 2.17.1 (public repository LykosAI/StabilityMatrix, tag `v2.17.1`; read 31 December 2026, not run)

| # | Finding | File and line |
|---|---|---|
| 122 | The release notes of 2.17.1 list as fixed: Inference's image-to-image, image-to-video, ControlNet and IP-Adapter failing with "Invalid image file" against ComfyUI on Linux or macOS from Windows (brief B12); new generations stopping right after an earlier one failed (B3); CFG scale read wrong with a decimal comma (B14). This is what the notes say; the code of the fixes was not read and nothing was tried. | `CHANGELOG.md`, section v2.17.1 |

## ComfyUI's /api routes (public repository comfyanonymous/ComfyUI, tags `v0.46.0` and `v0.50.0`; read 31 December 2026, not run)

| # | Finding | File and line |
|---|---|---|
| 123 | Every ordinary route is also registered as `/api` plus its path, with the same handler, among them `/system_stats`, `/queue`, `/prompt`, `/interrupt`, `/history`, `/object_info`, `/view` and `/embeddings`; the `/internal` sub-app is not, and SMACLE uses nothing there. In 0.50.0 a route called without `/api` (except `/` and `/ws`) is logged once as deprecated, with the words that such routes will be removed and no date. 0.46.0 warns about old script paths only. | `server.py`: copies 1336-1347 (v0.46.0), 1352-1369 (v0.50.0); warning 144-152 (v0.50.0) |

## ComfyUI's job queue (public repository comfyanonymous/ComfyUI, tag `v0.46.0`; read 31 December 2026, not run)

| # | Finding | File and line |
|---|---|---|
| 124 | `GET /queue` answers with JSON holding `queue_running` and `queue_pending`, each a list of the jobs (the sensitive data removed). SMACLE counts both lists to know whether ComfyUI has a job running or waiting; an empty or non-JSON answer counts as "does not answer", which for the automatic stop is idle and since 1.9.1 means nothing comes home or is removed. | `server.py` 1156-1162 (`get_queue`); `execution.py` 1400 (`get_current_queue_volatile`) |

## Not re-checked on 11 November

The Vast.ai API and Civitai API findings in `DEVELOPER_BRIEF.md` come from the author's sessions against the live
services between late October and 10 November 2026. They were true when seen and were not repeated for this check.
Statements attributed to Stability Matrix's developers are from conversations relayed by the author, not quotations.
