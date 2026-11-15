# Source references, checked

Checked on 11 November 2026 by searching local clones of the repositories below. A line number is where the quoted
text was found at that commit; it will drift in later commits, so search for the quoted name.

| Repository | Commit read | Note |
| --- | --- | --- |
| `github.com/LykosAI/StabilityMatrix` | `87dced77c1980e73c467dfac67009a94a9aa3d90` (public `main`, 20 Oct 2026; still the head of public `main` on 11 Nov 2026) | **Not the code that ran.** The author runs 2.17.0-dev.3+812b9d8; that commit is not in the public repository. |
| `github.com/vast-ai/base-image` | `99db19e9f9c564e42526a2aa300ba4beda476f65` (2 Nov 2026) | SMACLE has not yet run on an instance of this image. |
| `github.com/Comfy-Org/ComfyUI` | `74eb0c4b8a1a894e7210326882a8d9a016e37ccb` (11 Nov 2026) | Only `folder_paths.py` was read, for the model and output folder names. |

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

## Stability Matrix

Paths are relative to the repository root. `ICM` = `StabilityMatrix.Avalonia/Services/InferenceClientManager.cs`.

| # | Statement | Where | Status |
| --- | --- | --- | --- |
| 1 | Packages are classes in `StabilityMatrix.Core/Models/Packages/`; `BasePackage.cs`, `BaseGitPackage.cs`, `ComfyUI.cs`; `DankDiffusion.cs` (102 lines) is a small one. | directory listing | source |
| 2 | Inference decides by type: `RunningPackage?.BasePackage is ComfyUI`. | `StabilityMatrix.Avalonia/ViewModels/InferenceViewModel.cs` 97, 181, 184; `ViewModels/Base/InferenceGenerationViewModelBase.cs` 684; `ViewModels/BananaVisionPageViewModel.cs` 494, 613, 663 | source |
| 3 | `IsInferenceCompatible`: `false` in `BasePackage.cs` 56, `true` in `ComfyUI.cs` 56; one XAML binding, no C# reader. | plus `Views/Dialogs/OneClickInstallDialog.axaml` 291 | source (search of `*.cs`, `*.axaml`) |
| 4 | Inference connects to `--host` (empty: 127.0.0.1; "localhost" replaced) and `--port` (empty: 8188) of the installed package. | `ICM` 954-964; `StabilityMatrix.Core/Models/InstalledPackage.cs` 63, 76 | source; observed (the stand-in's tunnel on that port is what Inference connected to) |
| 5 | Start-up is detected by the console text "To see the GUI go to", then `OnStartupComplete(WebUrl)`. | `StabilityMatrix.Core/Models/Packages/ComfyUI.cs` 633, 642; `BasePackage.cs` 306 | source; observed (Inference connects when the stand-in prints that line) |
| 6 | Checkpoints come from `CheckpointLoaderSimple.ckpt_name`, samplers from `KSampler.sampler_name`. | `StabilityMatrix.Core/Inference/ComfyClient.cs` 435-445 | source |
| 7 | The VAE list has one source: the local index. | `ICM` 636 (`vaeModelsSource.EditDiff(... FindByModelType(SharedFolderType.VAE) ...)`); no other writer of `vaeModelsSource` in the file | source; A/B (VAE list empty with models only on the instance; filled after local stand-in files) |
| 8 | Prompt completion for `<lora:` / `<embedding:` uses the local index. | `StabilityMatrix.Avalonia/Models/TagCompletion/CompletionProvider.cs` 345 | source; A/B (no suggestions, then suggestions after stand-in files) |
| 9 | Inference's output node is a `PreviewImage` whose node name is "SaveImage". | `StabilityMatrix.Avalonia/Extensions/ComfyNodeBuilderExtensions.cs` 249 (`SetupOutputImage`), 266, 268 | source; observed only indirectly (not yet confirmed that cleaning temp alone removes the images) |
| 10 | Stability Matrix writes its own metadata into the image it saves. | `ViewModels/Base/InferenceGenerationViewModelBase.cs` 511, 581; `Helpers/PngDataHelper.cs` 31, 42 | source |
| 11 | Stop sends `POST /interrupt`; no images back gives the notice "No output". | `StabilityMatrix.Core/Api/IComfyApi.cs` 15; `InferenceGenerationViewModelBase.cs` 315, 386-392 | source. That this explains the one "No output" seen is inferred, not shown |
| 12 | Processes are stopped with `Process.Kill(true)`. | `StabilityMatrix.Core/Python/PyVenvRunner.cs` 660, 675; `UvVenvRunner.cs` 770, 785 | source. Which runner a ComfyUI package uses was not traced |
| 13 | Custom nodes are recognised by `[remote "origin"] ... url` in `.git/config`. | `StabilityMatrix.Core/Models/Packages/Extensions/GitPackageExtensionManager.cs` 381 | source; A/B (a folder with only that file made Inference accept the node) |
| 14 | A dropped image's model is matched by hash / version id through `m.Local?.ConnectedModelInfo`, else by file name; the diffusion-model loader is chosen from `model.Local?.SharedFolderType`. | `ViewModels/Inference/ModelCardViewModel.cs` 1040, 1054, 1061, 1067-1068, 1091 | source; observed (dragging an image in did not restore a remote-only model) |

### The model picker that goes blank (the one that matters most)

| # | Statement | Where | Status |
| --- | --- | --- | --- |
| 15 | Each time a view is loaded, its view model's `OnLoaded()` runs. | `StabilityMatrix.Avalonia/Controls/UserControlBase.cs` 14-27 | source |
| 16 | `InferenceViewModel.OnLoaded()` calls `modelIndexService.BackgroundRefreshIndex()`. | `ViewModels/InferenceViewModel.cs` 242-247 | source |
| 17 | That runs `RefreshIndex()`, which raises `ModelIndexChanged`. | `StabilityMatrix.Core/Services/ModelIndexService.cs` 658-665, 212, 436 and 654; `Helper/EventManager.cs` 97 | source |
| 18 | On that event the Inference client manager calls `ResetSharedProperties()` and then, when connected, `LoadSharedPropertiesAsync()`. | `ICM` 339-371 | source |
| 19 | `ResetSharedProperties()` sets these lists to local files only: diffusion models (`unetModelsSource`, 669-674), text encoders (`clipModelsSource`, 676-681), CLIP vision (688-691), upscalers (`modelUpscalersSource`, 711-718), also ControlNet, LoRA, VAE, Ultralytics, SAM. | `ICM` 583-727 | source |
| 20 | The checkpoint list and samplers / schedulers are skipped there when connected, with comments giving this exact reason (a transient removal clears the selection). | `ICM` 585-596, 698-705 | source |
| 21 | Anima's model picker uses the diffusion-model list. | `ModelCardViewModel.cs` 74, 534 (`ClientManager.UnetModels`) | source |
| 22 | Conclusion: a model that exists only on the remote ComfyUI drops out of the list between 19 and the reload, and the picker loses its selection. | - | inferred from 15-21; **A/B for diffusion models**: selection went blank on returning to Inference and after generating; with an empty local stand-in file of the same name it stays (11 Nov 2026, build 2.17.0-dev.3). Text encoder: seen to go blank, fix not yet confirmed. Upscaler: went blank now and then, fix not yet confirmed. What refreshes the index "after generating" was not traced |

Suggested change, for the developers to judge: give `unetModelsSource`, `clipModelsSource` and `modelUpscalersSource`
the same `if (!IsConnected)` treatment in `ResetSharedProperties()` that `modelsSource` already has.

## Vast.ai base image

Paths are relative to the repository root; `C` = `derivatives/pytorch/derivatives/comfyui`. All **source** only: none
of this has been seen on a running instance by SMACLE yet.

| # | Statement | Where |
| --- | --- | --- |
| V1 | "SSH forward to internal port 18188 to access ComfyUI directly without authentication." | `C/README.md` 51 |
| V2 | ComfyUI is a supervisor program `comfyui`, auto-started. | `C/ROOT/etc/supervisor/conf.d/comfyui.conf` |
| V3 | It runs from `${WORKSPACE}/ComfyUI` with `/venv/main`, waits while `/.provisioning` exists, default arguments `--disable-auto-launch --port 18188 --enable-cors-header`, overridable with `COMFYUI_ARGS`. | `C/ROOT/opt/supervisor-scripts/comfyui.sh` 13, 16, 25-30 |
| V4 | Its log is `/var/log/portal/comfyui.log`. | `ROOT/opt/supervisor-scripts/utils/logging.sh` 4 (`/var/log/portal/${PROC_NAME}.log`) with `PROC_NAME` set in `comfyui.conf` |
| V5 | The service may skip itself depending on the portal configuration. | `C/ROOT/opt/supervisor-scripts/comfyui.sh` 10; `ROOT/opt/supervisor-scripts/utils/exit_portal.sh` |
| V6 | `/opt/workspace-internal` is copied into `${WORKSPACE:-/workspace}` at boot. | `ROOT/etc/vast_boot.d/36-sync-workspace.sh` 5-10 |
| V7 | Launch mode in the QA template: `runtype: jupyter`, `ssh_direct: true`, `use_ssh: true`; it says it mirrors production. | `C/templates/comfyui-qa/template.yml` 4, 19-22 |
| V8 | `xformers` and `sageattention==1.0.6` are installed (CUDA, amd64); ComfyUI-Manager is cloned. | `C/Dockerfile` 41-49, 87 |
| V9 | The Instance Portal listens on 127.0.0.1:11111. | `portal-aio/launch.sh` 44; `portal-aio/README.md` 14, 21 |
| V10 | No KasmVNC in this image. | search for "kasm" in the whole repository: no match (the separate `linux-desktop` derivative uses other software) |

| V11 | Models live under `${WORKSPACE}/ComfyUI/models/<type>`; the image itself does not move ComfyUI's model or output folders. | `C/ROOT/etc/vast_agents/comfyui.md` 27, 67; `C/README.template.md` 140; no `--output-directory` or `extra_model_paths` in `comfyui.sh` or the default `COMFYUI_ARGS` (V3) |
| V12 | The template's image is published as `vastai/comfy`. | `.github/workflows/build-comfyui.yml` 47, 175 |

## ComfyUI

| # | Statement | Where |
| --- | --- | --- |
| C1 | Model folder names: `checkpoints`, `loras`, `vae`, `text_encoders` (also `clip`), `diffusion_models` (also `unet`), `embeddings`, `controlnet`, `upscale_models`, under `<base>/models`. | `folder_paths.py` 23-41 |
| C2 | Output and temp folders: `<base>/output`, `<base>/temp`. | `folder_paths.py` 69-70 |
| C3 | Previews are off by default (`--preview-method` default `none`), and a job can ask for one: `extra_data.preview_method` (`none`, `auto`, `latent2rgb`, `taesd`). | `comfy/cli_args.py` 123-136; `execution.py` 739; `latent_preview.py` 142-148. Observed: no preview on a real instance of Vast.ai's template, whose ComfyUI 0.43.0 logged "per-queue preview override detected" |

Fixed in SMACLE although the image lets them vary: `/workspace` (V3, V6) and port 18188 (V3).

## Not re-checked on 11 November

The Vast.ai API and Civitai API findings in `DEVELOPER_BRIEF.md` come from the author's sessions against the live
services between late October and 10 November 2026. They were true when seen and were not repeated for this check.
Statements attributed to Mohnjiles are from conversations relayed by the author, not quotations.
