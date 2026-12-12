# SMACLE for Stability Matrix - changelog

A separate experiment next to SMACLE: Stability Matrix's Inference using ComfyUI on a Vast.ai instance,
without changing Stability Matrix. Its own version numbers (`VERSION` in smacle_sm.py; until 0.9.1 in the file name); it uses SMACLE's
code (smacle.py in the same folder).

**Closed on 12 December 2026.** The stand-in was removed from the repository in SMACLE 0.98.0 (the author's decision,
before the repository went public); 0.16.1 was its last version. Its files are in the git history up to SMACLE 0.97.0.
This changelog stays as the record of what it did and how it was tested.

## 0.16.1 - 29 November 2026
- The stand-in's first line in the launcher's console ("SMACLE for Stability Matrix … (temporary stand-in)") carries
  SMACLE's mark `>> [SMACLE]   ` like SMACLE's own lines (SMACLE 0.77.1), and is printed after SMACLE is loaded.
- Tested: 1 new check (SMACLE's `tests/test_package.py`). Not yet seen in Stability Matrix.
- Seen in Stability Matrix on a real instance (29 November 2026, by the author): the marks in the
  console from the first line on (CHANGELOG.md 0.77.2).

## 0.16.0 - 28 November 2026
- **Model information next to the stand-ins, so Inference's "Auto" picks the right workflow.** Read in Stability
  Matrix 2.17.0 (public release, d497418; SOURCE_REFERENCES 39-41): "Auto" decides a model's family from the `.cm-info.json` next to the file
  first, and only without it from the name, where an Anima file needs "anima" as a word of its own. "AnimaIka_v51"
  or "...FusedAnimaV2" were taken for plain checkpoints, got no clip type, and Generate said "No Clip Type Selected"
  until Anima -> Auto -> Anima (B4). Now, for every stand-in in DiffusionModels whose base model SMACLE knows (your list,
  or its look-up at Civitai since 0.69.0), the mirror writes that file: base model, model and version name and ids,
  and the SHA256 when SMACLE has it. A model identified after the launch gets its file within a minute. Only files the
  mirror made are ever rewritten or removed; one that was already there is left alone; `--smacle-no-mirror` removes
  them with the stand-ins. Side effect, by Stability Matrix's own design: with the SHA256 in it, Stability Matrix's
  model browser counts the model as one you already have.
- Tested: 3 new checks with a simulated package folder; 257 in all. Not yet seen in Stability Matrix; whether "Auto"
  then picks Anima is read in its source, not run.
- Seen by the author on 8 December 2026 on a real instance, in a test build from Stability Matrix's developers:
  Inference's "Auto" workflow worked with the mirror on and did not with `--smacle-no-mirror` (no stand-ins, so no
  `.cm-info.json`); checked twice more the same evening, on another instance, with the same result.

## 0.15.0 - 22 November 2026
- The minute link look now also links Anima checkpoints SMACLE has just identified (SMACLE 0.69.0 looks up unknown
  checkpoints by itself), and when it made a link, the mirror follows straight away (quietly, one line), so
  Stability Matrix can show the model without a new launch. Not when the mirror is off (`--smacle-no-mirror`).
- A problem in the minute look (no answer from the instance or ComfyUI) is shown once in the console instead of
  being skipped silently; the same problem is not repeated every minute.
- Seen on a real instance on 22 November 2026: SMACLE 0.69.0 identified a new Anima checkpoint at launch; no new link
  was needed (the model already worked with UNETLoader). Inference first answered "No Clip Type Selected"; after
  switching Anima -> Auto -> Anima it made the image (B4 in docs/DEVELOPER_BRIEF.md, Stability Matrix's side).
- Seen on a real instance on 22 November 2026, the whole chain without a click or a new launch: an Anima
  all-in-one checkpoint unknown to SMACLE was identified at launch, got its link a minute later, and the mirror
  followed ("Mirror: updated for the new link(s)"). In Inference it works both ways: "Auto" uses the file's own
  text encoder and VAE, "Anima" a separate text encoder.
- Tested: two new checks (the mirror follows a new link, not when switched off; a problem is shown once). Not run from Stability Matrix; when
  Stability Matrix refreshes its model lists was not traced (a code comment says: when the Inference page is shown).

## 0.14.1 - 22 November 2026
- Security review: a custom node's git address comes from the instance (a stranger's machine) and was written as is
  into the stand-in's `.git/config` on this PC, where Stability Matrix may read it or run git. Now only a plain https
  address is copied (otherwise the stand-in folder is still made, without `.git`). A node name this PC cannot hold
  no longer stops the mirror. The stand-in's own console lines go through SMACLE's console clean-up (0.68.1).
- Tested: one new check (failed before the fix, passes after). Not run from Stability Matrix.

## 0.14.0 - 22 November 2026
- New launch argument `--smacle-no-mirror` (Stability Matrix: the package's "Extra Launch Arguments"). For that
  launch the mirror makes no stand-ins and removes the ones it made (also forgotten empty model files and its marked
  custom node folders), so Stability Matrix shows only what it finds by itself; the links on the instance stay. The
  argument is taken out before package mode sees the launch options. Next launch without it: the mirror is back.
- Seen on 22 November 2026: Stability Matrix passes Extra Launch Arguments on to the stand-in (an extra `--log ...`
  appeared in "Launch options not used by SMACLE", quotes removed, words split).
- Seen working from Stability Matrix on 22 November 2026: off, all stand-ins gone; next launch without it, the four
  diffusion-model stand-ins back. The line "visible ... 0 VAE(s), ..." is no longer printed when off (it read as
  if the instance had nothing).
- Tested: one new check (stand-ins gone, real files and unmarked folders kept, the instance not asked), 202 checks
  in all.

## 0.13.4 - 22 November 2026
- The mirror also cleans up empty model files it no longer has on its record. Found on 22 November 2026 (the
  author's screenshot of `Data\Models\DiffusionModels`): two empty Anima files from 18 November, not in
  `.smacle_mirror.json`, so never removed; Stability Matrix kept offering them, chose the Anima workflow, and ComfyUI
  answered "not in list" (the instance no longer had them). A model file of 0 bytes in a folder the mirror fills is
  now treated as a stand-in: removed when the instance does not have it. Real (non-empty) files and other files are
  never touched. Why the record forgot them is not known (suspicion: it was started afresh on 19 November).
- Tested: 1 new check (200 in total). Seen in Stability Matrix on a real instance (22 November 2026, the author): the
  two forgotten empty files disappeared at the launch.

## 0.13.3 - 22 November 2026
- Seen with 0.13.2 on a real instance: the look named the two checkpoints in `/workspace/ComfyUI/models/checkpoints`,
  but not Animaika, which ComfyUI's CheckpointLoaderSimple did find. So ComfyUI also searches another folder there
  (its `extra_model_paths.yaml`, as far as known; which one was not seen). The stand-in now asks ComfyUI itself which
  folders it searches for checkpoints (`GET /internal/folder_paths` through the tunnel; docs/SOURCE_REFERENCES.md
  #38), says them once in the console, and looks in all of them. When ComfyUI does not answer, it looks in the old
  folder only.
- Tested: 1 new check (199 in total): a checkpoint in a second folder gets its link. On a real instance (22 November
  2026) the result was the same as with 0.13.2 (the author; the console lines were not looked at further, left for later).

## 0.13.2 - 22 November 2026
- Seen on a real instance: Nova (an Anima checkpoint) works through UNETLoader, Animaika does not, and the console
  said nothing at all about Animaika, although ComfyUI's CheckpointLoader found it in `checkpoints` and it has no text
  encoder (ComfyUI: "clip input is invalid: None"). The look skipped some files without a word. Now it says why for
  every checkpoint it leaves alone: already linked to another file of the same name, smaller than 500 MB (with its
  size), or a complete checkpoint.
- A link in `diffusion_models` that points to a file that is gone is removed and made again when the file fits (only
  symbolic links are touched). Folders linked into `checkpoints` are looked in too.
- Tested in a local bash: a dangling link replaced, a model in a linked folder linked. 189 checks pass. Not yet seen
  in Stability Matrix; the cause for Animaika is not known yet.

## 0.13.1 - 22 November 2026
- Seen with 0.13.0 on a real instance: no link for the Anima checkpoint that Inference asked for, and no word why.
  Now the console says, once per launch, why a checkpoint of 500 MB or more was left alone ("it also holds a VAE and a
  text encoder", with the top-level names in its header, or "unreadable header"), and when the look on the instance
  did not work at all. Diagnosis first; what to do with such a file is decided after seeing the answer.
- Wording (the author: "left as a checkpoint" read as "not understood"): "… is a complete checkpoint, no link
  needed (it holds its own VAE and text encoder; …)". Seen on a real instance: an SD 1.5 and an SDXL checkpoint named
  that way, correctly; the Anima checkpoint Inference asked for was not in the instance's checkpoints at all.
- Tested in a local bash: an all-in-one file and a broken file each named once with their reason. 189 checks pass.

## 0.13.0 - 22 November 2026
- **Checkpoints without a VAE or text encoder inside (Anima's, for example) get their link for UNETLoader from the
  file itself**, no longer only when SMACLE knows the model (from its model list or a look-up). Seen on 22 November
  2026: Inference sent UNETLoader for an Anima checkpoint SMACLE had never looked up, and ComfyUI answered
  "value not in list". The stand-in now reads each checkpoint's header on the instance (one SSH call): a file of at
  least 500 MB with no VAE, no text encoder and no LoRA weights in it gets a symbolic link in `diffusion_models`
  (same file, no extra space). Such a file cannot be loaded as a full checkpoint anyway, so the link is always right.
  The author's wish: the Stability Matrix route should depend as little as possible on what SMACLE's own window knows.
- **Looked at again every minute while Stability Matrix runs**, so a checkpoint downloaded after the launch gets its
  link without launching again.
- The old link for Anima checkpoints SMACLE knows stays, for the ones that also hold a text encoder.
- Tested: 2 new checks (in tests/test_package.py; SMACLE has 189 in total): in a local bash, diffusion-only files
  linked (also in a sub-folder, odd names kept), a full checkpoint, an all-in-one with VAE and text encoder, and a
  LoRA not; a second run adds nothing. Not yet run in Stability Matrix.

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
- Later (8 December 2026, the author, in a test build from Stability Matrix's developers): the text encoder stand-ins
  seen listed in Inference; without any stand-ins that build already lists the instance's text encoders and upscaler,
  so these two stand-ins are not needed there (docs/DEVELOPER_BRIEF.md B7). Its VAE list still needs them.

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
