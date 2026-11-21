# SMACLE for Stability Matrix - changelog

A separate experiment next to SMACLE: Stability Matrix's Inference using ComfyUI on a Vast.ai instance,
without changing Stability Matrix. Its own version numbers (`VERSION` in smacle_sm.py; until 0.9.1 in the file name); it uses SMACLE's
code (smacle.py in the same folder).

## 0.12.0 - 21 November 2026
- Vast.ai's ComfyUI template only, as SMACLE 0.65.0: the Stability Matrix image with an SSH server is no longer
  supported (the author: Vast.ai's template plus Stability Matrix on your own PC make it unnecessary). Needs SMACLE
  0.65.0 or newer (it says so otherwise).
- The mirror's embeddings and custom nodes are read from ComfyUI's own folders on the template
  (`models/embeddings`, `custom_nodes`). Until 0.11.2 they were looked for only in Stability Matrix's folders, which
  the template does not have (read in the source; not noticed on a real instance).
- Tested: the Anima link and the embeddings and custom-node look-ups in a local bash with the template's folders
  (tests/test_package.py). Seen in Stability Matrix on a real instance of the template (21 November 2026, with SMACLE
  0.65.0): launch, the preview restart, two Anima links, the mirror with 3 custom nodes, the ready line, the live log.

## 0.11.2 - 15 November 2026
- A copyright line with the author's handle at the top (also in `smacle_sm_main.py`). Nothing else changed.

## 0.11.1 - 15 November 2026
- The Anima link now also works on Vast.ai's image (`models/checkpoints` -> `models/diffusion_models`); before, it only knew the Stability Matrix image's folders. Seen on a real instance of the template: with Workflow "Anima", Inference sends `UNETLoader`, which answered "WAI-ANIMA1.safetensors not in []". With the link, the mirror also puts a stand-in in `Data\Models\DiffusionModels`, so Stability Matrix picks the Anima loader for that model by itself. Tested: 2 new checks (both kinds, run in a local bash); not yet on the real instance.

## 0.11.0 - 15 November 2026
- Now a thin, temporary layer over SMACLE 0.54.0's package mode (`run_package` in smacle.py): finding the instance, starting ComfyUI, the tunnel, the ready line, the live log, the maker's notes and the clean-up are SMACLE's now, so a real Stability Matrix package can start `smacle.py --port <port>` directly. What stays here is only what such a package would not need: running from a swapped `main.py`, the mirror's stand-in files and the Anima links. Needs SMACLE 0.54.0 or newer (it says so otherwise).
- Changed on the way: the clean-up now also works on Vast.ai's image (its temp folder), and the `[instance]` log lines are shown but not kept in `terminal.txt`.
- Tested: the chain from a fake Stability Matrix folder up to the first question to Vast.ai, and SMACLE's package mode with a simulated instance (tests/test_package.py). Not yet run in Stability Matrix.

## 0.10.0 - 11 November 2026
- Fixed file names, as SMACLE 0.48.0: the stand-in is `smacle_sm.py` and loads `smacle.py` from the same folder (no
  longer the newest numbered copy). `smacle_sm_main.py` (the stand-in for ComfyUI's `main.py` in Stability Matrix)
  looks for `smacle_sm.py`, so it has to be copied into the package folder again once. Not yet run in Stability Matrix.

## 0.9.1 - 10 November 2026
- 0.9.0 confirmed in Stability Matrix: the chosen model now stays (user feedback). The text encoder did the same, and the
  HiresFix upscaler now and then. Same cause in the same function (clipModelsSource and modelUpscalersSource are
  rebuilt from local files only), so the mirror now also makes stand-ins in Data\Models\TextEncoders (what
  DualCLIPLoader offers) and Data\Models\ESRGAN (what UpscaleModelLoader offers). Tested with a simulated instance.

## 0.9.0 - 10 November 2026
- In Inference the chosen Anima model went blank every time the Inference page was shown again, for example after a
  look at the console, and after generating (user feedback). Cause, from Stability Matrix's source (commit 87dced7):
  showing the Inference page refreshes the model index (InferenceViewModel.OnLoaded), and on that event
  InferenceClientManager.ResetSharedProperties rebuilds the diffusion-model list from local files only, before the
  instance's models are added again; a model that only exists on the instance drops out for a moment and the picker
  loses its choice. (The checkpoint list already has a guard for exactly this; the diffusion-model list has not.)
  The mirror now also makes empty stand-ins in Data\Models\DiffusionModels for what UNETLoader offers on the
  instance, so those models count as local and stay. The Anima links are made before the mirror, so new ones are
  included at the same launch. Tested with a simulated instance; not yet confirmed in Stability Matrix itself.

## 0.8.1 - 10 November 2026
- The tunnel and the live log follow SMACLE's instance kind (needs SMACLE 0.45.0 or newer): on Vast.ai's own ComfyUI
  image the tunnel goes to port 18188 and the log is that image's own ComfyUI log. Not yet on that image: the mirror
  (VAE, LoRA, embedding and custom-node stand-ins), the Anima links and the clean-up; they only know the Stability
  Matrix image's folders and do nothing elsewhere. Tested with a simulated instance only.

## 0.8.0 - 10 November 2026
- Security: a checkpoint file name containing $(...) was run as a command on the instance while making the Anima
  link (found in review, reproduced with a test). The name is now quoted everywhere.
- Clean-up only empties ComfyUI's temp folder. Stability Matrix's Inference ends its workflow with a PreviewImage
  node (Stability Matrix source, ComfyNodeBuilderExtensions.SetupOutputImage), which writes to temp, so that is where
  its images are. The output folders are left alone: images made another way and not yet brought home are safe.
  (Correction: 0.6.0 assumed Inference saved to the output folder.)

## 0.7.0 - 9 November 2026
- Maker's notes in Stability Matrix's console (user feedback: the "cook's instructions" next to the model). When ComfyUI on the
  instance loads a checkpoint for the first time this session (seen in its log), the lines about settings from the
  model's Civitai page and what the maker's example images used are shown as [SMACLE] lines. Read only: Stability
  Matrix's fields are not filled in and the prompt is never touched. Needs SMACLE 0.44.0 or newer and a known Civitai
  page; otherwise the console says how to identify the model once. Shows up during the first generation with that model.

## 0.6.1 - 9 November 2026
- After a fresh start of the instance, ComfyUI takes about a minute to answer; meanwhile every knock through the tunnel
  printed "channel 2: open failed: connect failed: Connection refused", which looked like an error. The tunnel is
  quiet now, as SMACLE's own tunnel already was, and the console says ComfyUI is starting and to wait.

## 0.6.0 - 8 November 2026
- Requirement 2 for this route (user feedback: simple, 3 minutes): Stability Matrix fetches each image as soon as it is done and
  keeps its own copy, but left the original on the instance. Every minute, generated images on the instance older than
  3 minutes are now deleted there (same folders as SMACLE: Images/Text2Img, Images/Inference, ComfyUI's temp), and the
  console says how many.

## 0.5.0 - 8 November 2026
- The user's wish: ComfyUI's log in Stability Matrix's console. After the ready line, the log of the ComfyUI on the instance
  (the one SMACLE started) follows live, lines marked [instance], progress bars as one line per update. ComfyUI's own
  "To see the GUI go to" line is reworded, so Stability Matrix does not take it for a new start. If the connection
  drops, following starts again after 5 seconds.

## 0.4.0 - 8 November 2026
- User feedback: LoRAs work when typed in the prompt (a Turbo LoRA), RES4LYF's beta57 shows up, but the <lora:...> suggestions
  stay empty and embeddings are not seen. Stability Matrix's source: those suggestions come only from its own local
  Lora, LyCORIS and Embeddings folders.
- The mirror now also puts empty stand-ins in the local Lora folder (names from ComfyUI's LoraLoader list) and
  Embeddings folder (files listed on the instance). Same rules as for VAEs: only empty files it made itself are removed.

## 0.3.0 - 8 November 2026
- The user's first generation through Inference reached ComfyUI on the instance, which refused it: Stability Matrix's
  Anima workflow loads the model with UNETLoader ("unet_name: 'Animaika_v50.safetensors' not in []"), and that only
  looks in diffusion_models (Data/Models/DiffusionModels), while the file sits in StableDiffusion.
- At launch, Anima checkpoints SMACLE knows (base model "Anima..." from the model list or an earlier look-up) get a
  symbolic link in DiffusionModels on the instance: same file, no extra disk space. Unknown checkpoints are left alone.
- Verified the same day: Stability Matrix's Inference made an Anima image on the instance and showed it. UNETLoader loads the linked checkpoint file.

## 0.2.0 - 8 November 2026
- First real test: Stability Matrix connected Inference and showed the checkpoints and text encoder from the
  instance, but no VAEs, and no custom nodes. Cause, from Stability Matrix's source: its VAE list comes only from
  its own local Models/VAE folder, and installed custom nodes are only looked for in the local custom_nodes folder.
- Mirror at every launch: an empty stand-in file per VAE on the instance (names asked from ComfyUI there), and per
  custom node a stand-in folder (with .git/config holding the same git address, when there is one). A list of what
  was made is kept in .smacle_mirror.json; only those empty files and marked folders are ever removed again.
- The neat fix belongs in Stability Matrix itself (ask the server for VAEs, as it does for LoRAs): a point for the
  Stability Matrix developers.

## 0.1.0 - 8 November 2026
- First try. smacle_sm_main.py takes the place of main.py in a ComfyUI package installed in Stability Matrix
  (ComfyUI's own main.py is kept as main_comfyui.py). Launching that package in Stability Matrix then:
  finds your running instance, starts ComfyUI there if needed, opens a private tunnel on the port Stability
  Matrix expects (its --port launch option, else 8188) and prints ComfyUI's "To see the GUI go to" line,
  so Stability Matrix connects Inference. Stopping the package closes the tunnel.
- Why this can work (Stability Matrix source, commit 87dced7): Inference connects to the running ComfyUI
  package at the host/port of its launch options; results come back over HTTP (/view), not from the folder.
- Tested here with a fake ComfyUI and a local stand-in for ssh; not yet in Stability Matrix itself.
