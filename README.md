# SMACLE

**Make images with ComfyUI on a rented Vast.ai GPU, from your own Windows PC.** You rent a graphics card by the hour;
SMACLE connects to it through a private SSH tunnel, puts your models on it, makes and compares images from its own
screens in your browser, and brings the results home.

- **Free and open source** (GNU AGPL v3). A Python program with no account and no server of its own. Your keys
  and tokens are kept on your PC; a Civitai or Hugging Face token goes to your rented instance for the downloads that
  need it, and SMACLE aims to remove it there afterwards.
- **For** people who already use ComfyUI or Stability Matrix. Tested on Windows 11; Linux is for advanced users.
- **Work in progress**, tested mostly by one person:
  [what works, and how sure that is](#what-works-and-how-sure-that-is).
- **Start here:** [GETTING_STARTED.md](GETTING_STARTED.md), from nothing to a first image. Download:
  [the newest release](https://github.com/Tekkni/SMACLE/releases/latest).
- **A rented instance costs money while it runs.** SMACLE never rents one for you; you do that on Vast.ai's website.

**What you get:** text to image with LoRAs, hires fix and upscaling; a blind comparison (XYZ) of checkpoints, text
encoders and CFG values; a model list that downloads from Civitai and Hugging Face to the instance; settings read back
from an image; and a chat with a language model (KoboldCpp) on the same GPU.

**SMACLE is an independent project by TheTekknician. It is not made, endorsed or supported by the Stability Matrix
team.** It is built to sit behind Stability Matrix's Inference as well (through a Stability Matrix package that does not
exist yet, see below), but it is not part of Stability Matrix. Version 1.0.0 (18 December 2026) was the author's decision
and does not mean everything is finished: development goes on.

**Author:** TheTekknician (on Stability Matrix's Discord: TheTekk). Licence: GNU AGPL v3 (`LICENSE`).

**Made with AI, and open about it.** SMACLE is written with AI assistants under the direction of its author, who is not
a programmer: Claude (by Anthropic) until 31 December 2026, and since 1 January 2027 DeepSeek V4.1 Flash, in OpenCode.
What that means, and what you can check yourself, is under "How this is written, and how far to trust it" at the end of
this file.

**Support:** SMACLE is free. If it is useful to you, a coffee on [Ko-fi](https://ko-fi.com/thetekknician) helps pay
for the rented GPUs it is tested on. Entirely optional; SMACLE works the same either way.

New to Vast.ai? [Signing up through this link](https://cloud.vast.ai/?ref_id=668527) gives the author 3% of what you spend there, as Vast.ai credit, for as long as your account lasts. Vast.ai's page names no bonus for you; it is just as optional.

SMACLE stands for "Surely Making Artificially Created Legends Exciting". This repository holds the program and its
documents only: no settings, no keys, no personal data, no working notes. The current version is `VERSION` in
`smacle.py`; `CHANGELOG.md` has every version.

## What SMACLE does

**In short.** Many people want to make images with ComfyUI but have no GPU strong enough, or want one only now and then.
Vast.ai rents GPUs by the hour. SMACLE is the program on your own PC that makes such a rented GPU feel like your own: you
rent an instance by hand on the Vast.ai website, and SMACLE opens a private connection to the ComfyUI on it, starts and
restarts ComfyUI, puts your models on it (from Civitai and Hugging Face links), shows what it costs and stops an idle
instance, and lets you generate images from a screen of its own. Your images come to your PC and are not kept on
the rented machine. It is a Python program (three files side by side), it needs no terminal, and it keeps no account and no server of its
own: your keys and settings stay on your PC.

**Where SMACLE stands (December 2026).**
- It works, and it has been tested on real rented instances since 11 November 2026, but so far almost only by its
  author, mostly with Anima models, also with an Illustrious checkpoint and MOSS-Image. Other image models are
  expected to work and have not been tried one by one. Windows 11 is what was tested; Linux is for advanced users.
  The table "What works, and how sure that is" says what was seen on a real instance and what was only tested with a
  simulated one.
- It started as a way to use Stability Matrix's Inference with a rented GPU. For now SMACLE is used on its own screen
  (SMACLE Generate). Inference can use SMACLE through its package mode (a launcher starts `smacle.py --port <port>`,
  contract in `docs/DEVELOPER_BRIEF.md`), but a Stability Matrix package that does so does not exist yet. The temporary
  stand-in that did this until SMACLE 0.97.0 is no longer shipped.
- **Development goes on.** New versions come in small steps (every one is in `CHANGELOG.md`, with what was and was not
  tested), and what is thought of but not decided is kept in `docs/IDEAS.md`. SMACLE reached 1.0.0 on
  18 December 2026, the author's decision: from now on the launch contract for a Stability Matrix package does not change
  within 1.x. It does not mean every open point is solved (Inference, the developers' items and a real launcher are still
  open or not seen: see `AGENTS.md`, "Open puzzles", and the brief).
- **KoboldCpp on the rented instance (new in 1.0.0).** SMACLE can also start KoboldCpp, a program for talking to a
  language model, on the instance next to ComfyUI, and open its chat page (KoboldAI Lite) on your PC through a private
  tunnel of its own. You can use it with character cards, for example to brainstorm and design prompts on the instance's
  GPU. Choose a model (four ready-made ones, or a direct link to one `.gguf` file that downloads without signing in), press
  Start, and SMACLE downloads KoboldCpp (one fixed version, checked by its SHA256) and the model. An optional story file
  (a KoboldAI Lite save, `.json`) is put on the instance only for the start and removed again. What you type in the chat
  goes from your browser straight to KoboldCpp through the tunnel, SMACLE never writes it to its log, and KoboldCpp is
  started in its quiet mode (in the author's own log of 18 December only time and token lines appeared, no text). It comes from the author's own side track and was tried by him on a real instance
  before 1.0.0; since then the fixed download with its check, Start and Stop, a story file and the chat column in
  Generate were seen with a real instance, but not yet that the story file is removed afterwards; see the table below.
  Downloaded models stay on the instance; **Show downloaded models** lists them and deletes the ones you choose (1.7.0).
  KoboldCpp and ComfyUI share the GPU's memory. KoboldCpp is a separate
  program under the GNU AGPL v3 (`docs/SOURCE_REFERENCES.md`, row 99); SMACLE does not include it, it downloads it onto the instance.

**What helps.** The author tests alone, on rented GPUs that cost money, so what you see is worth more than what he
guesses. Tell him what works, what does not, and what is unclear, also if it is small:
- A bug or a question: open an *Issue* on this repository's GitHub page. Say which SMACLE version (it is under the title
  on the main screen), which model, what you did and what happened; the relevant lines of `terminal.txt` help (read
  them first: prompts and keys are never written there, but the log can contain instance numbers, addresses and
  model names).
- An experience or an idea: start a *Discussion* there: which models you tried and how they went, what you would
  like SMACLE to do. A model that works (or does not) is useful to know.
- You can also find the author on Stability Matrix's Discord (TheTekk).
Changing code or documents: see `CONTRIBUTING.md`. A security problem goes through the private route in `SECURITY.md`,
not into an Issue.
SMACLE is free. A few people helping to test is how it gets better.

**How it works.** You rent an instance by hand on the Vast.ai website; SMACLE does the rest from screens in your browser, only
on your own PC (`127.0.0.1`). `GETTING_STARTED.md` takes you from nothing to a first image.

**The main screen**
- **Your instances**: start, stop and delete them, open and close the tunnel, restart ComfyUI and read its log. SMACLE
  puts its own SSH key on your Vast.ai account once; for an instance made before that, one button attaches it.
- **Costs**: what was spent since SMACLE started, the price per hour, your balance and about how long it lasts. **Automatic stop**
  stops an idle instance after a time you choose (only while SMACLE runs; a generation or a download counts as work;
  an instance where ComfyUI has not answered yet gets at least 30 minutes).
- **Models**: paste a Civitai or Hugging Face link and the model joins your list; tick models and download them into
  ComfyUI's own folders, with progress and speed. The list shows what is on the instance and what is not
  (**Show**, **From**, **Sort**, and a search box), where each model comes from, and how much room is left. A model
  with a newer version on Civitai can be added next to the old one or **replace** it (you see both first; deleting the
  old file from the instance is your own tick), or you **skip** that version, or all of them at once. A **Type** filter shows only
  checkpoints, LoRAs, text encoders and so on. Before a download SMACLE compares Civitai's fingerprint of the file
  with what is already there, so the same file is never downloaded twice; afterwards it can check the downloaded file
  against that fingerprint too (opt-in). A download that pauses and picks up again, or goes on in one go, says so in
  the log. Checkpoints SMACLE does not know are identified at Civitai by their fingerprint (can be switched off).
  **Sets**: save a selection under a name and tick it again with one click; one **default set** is ticked by itself on
  a new instance (downloading stays your click).
- **ComfyUI extras**: RES4LYF's samplers and schedulers (opt-in, one fixed version), ComfyUI-GGUF for text encoders
  in the .gguf format (opt-in, one fixed version), the attention to use, and
  removing the template's sample models (opt-in; frees about 7 GB).
- **Advanced**: a logs page with every log on one page (SMACLE's own and the instance's), kept apart and refreshed
  by itself.

**SMACLE Generate** (text to image)
- Model, LoRAs (with sliders for slider LoRAs), sampler, size (with a **Scale** to make it bigger in the same ratio),
  **Hires fix** (one or two passes that enlarge the image and paint it again), seed and batch, and **Upscale with** an
  upscale model.
- **Maker's notes**: what the maker wrote on the model's Civitai page, read-only (on a page with versions for several
  base models, only the block for your version's base model, and it says so), and **Use these settings** for the
  values of the maker's example images.
- **Compare (XYZ)**, on a page of its own at full width: checkpoints (listed by type, each type with its own text
  encoder and VAE), two to six text encoders, or both crossed (up to 4 x 4), over up to six prompts (yours, ten
  ready-made test prompts, and your own), up to four seeds and, if you like, CFG in steps; at most 200 images, with the
  number shown before you start. **Settings per type**, in the type's own block (yours for that checkpoint or type, else
  SMACLE's starting settings), or Generate's for every type with one button. The page has its own size, seed, LoRAs,
  upscaler and hires fix; a button copies Generate's, and nothing follows by itself. Drop a picture on the page to use its prompt and settings; the ticker with
  speed and time left stands under the results. Blind by default (A, B, C… in a random order until you ask), with a pick per row and their tally, and
  afterwards per column what was sent. A full-size view where the arrow keys go through the images, F picks, and a click
  puts a numbered red ring around what looks off (several per image, each with an optional word why, listed under the
  image), counted per model, with how many images came out without a mark. Blocks stand side by side or below each
  other, on a wide window the full-size view stands beside the grid and says where the image is, and you can write down
  what you judge on. In the full-size view you can zoom up to 4x and drag; with one prompt the seeds can stand side by
  side; after stopping a blind comparison early you can still ask for the names. Tips and test prompts follow the base model
  (six are covered, a neutral block for others). Test prompts can be made in the frame they were written for (standing
  or lying). Saved as one sheet without names, or with your picks and marks drawn on and the reasons under each image.
- **Settings from an image**: drop a PNG on the screen (or press the button at the top) and its settings are filled in:
  from SMACLE's own images, ComfyUI's, Stability Matrix's, A1111's, Forge's and Civitai's. Read on your PC only; a box
  says what was filled in and what was not (a model that is not on the instance, for example).
- A **calm live preview** (at most one picture a second, soft fade; can be switched off).
- **Where your images go**: **Straight to this PC** (SMACLE aims to save nothing on the instance) or **Via the instance**
  (removed there once they are home), with or without the settings saved inside the image. SMACLE Generate removes
  its own finished jobs from ComfyUI's job history, and a tick box keeps your prompts out of SMACLE's settings (an
  image still carries its prompt when the settings are saved inside it). With the settings saved inside, an image
  also carries the A1111-style text that Stability Matrix's Inference reads when an image is dropped on it (see
  "SMACLE's images in Stability Matrix's Inference" in the table below).
- **Discord post** under the shown image: a ready-made text with the models (and a link to their page where SMACLE
  knows one), seed and settings, to copy into your own message; you add the image yourself. Your prompt is in it only
  if you tick **Include the prompt**. SMACLE sends nothing. Started with `smacle-tnet.bat`, there is also a **Tweakers
  post** button, in that forum's codes.

**Stability Matrix's Inference** (package mode; a Stability Matrix package that starts it does not exist yet, so there
is no ready-made route in this repository): you start the instance in
SMACLE's main screen, then a launcher starts `smacle.py --port <port>`; SMACLE finds the running instance, opens the tunnel and
waits for ComfyUI, and Inference works with the ComfyUI on the instance. In the
launcher's console every line says who wrote it (`>> [SMACLE]` or `<< [instance]`), with a cost line at the bottom.

## What is in this folder

| File | What it is |
| --- | --- |
| `smacle.bat` | Double-click to start SMACLE (Windows). |
| `smacle-tnet.bat` | The same as `smacle.bat`, with the extra button "Tweakers post" in SMACLE Generate. |
| `smacle.sh` | The same for Linux: double-click it (mark it as executable first); its first start also puts SMACLE in the applications menu. |
| `smacle.py` | SMACLE itself, standard library only. Its version is `VERSION` near the top, and each release is a git tag (`0.48.0`, ...). |
| `smacle_pages.py` | The five pages of SMACLE's screen (main screen, SMACLE Generate, the comparison, the logs page and the easter egg) as text, split off from `smacle.py` in 0.98.3. No logic. It must stay next to `smacle.py`. |
| `smacle_kobold.py` | KoboldCpp next to ComfyUI (1.0.0): the main screen's KoboldCpp card, the start on the instance, the private tunnel and the optional story file. It must stay next to `smacle.py`; without it SMACLE runs without the KoboldCpp section. |
| `GETTING_STARTED.md` | From nothing to a first image. |
| `docs/DEVELOPER_BRIEF.md` | The idea, architecture, findings (Vast.ai, Civitai, Stability Matrix source), security review, open questions. |
| `CHANGELOG.md`, `CHANGELOG_SM.md` | Every version, with what was and was not tested. `CHANGELOG_SM.md` is the closed changelog of the stand-in "SMACLE for Stability Matrix" (0.1.0 to 0.16.1), which was removed in SMACLE 0.98.0; its files are in the git history. |
| `docs/SOURCE_REFERENCES.md` | Every statement about Stability Matrix's and Vast.ai's source code, with file, line, commit, how it was checked, and what was corrected. |
| `docs/STATE.md`, `docs/IDEAS.md` | The full state of 31 December 2026, and the parked ideas. |
| `AGENTS.md` | Project context for an AI assistant; it is read before any change in the repository. (It was called `CLAUDE.md` until 1 January 2027.) |
| `DISCLAIMER.md` | The disclaimer SMACLE shows at first start and at the bottom of every page. |
| `tests/` | Automated checks with a simulated instance; GitHub runs them on every push (`tests/README.md`). |
| `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md` | How to help and what to keep in mind, how to behave, and how to report a security problem privately. |
| `ACCESSIBILITY.md` | What SMACLE does for people who are sensitive to flashing images (the calm live preview), and what has not been checked. |
| `.github/` | The forms for Issues and the template for pull requests (`ISSUE_TEMPLATE/`, `PULL_REQUEST_TEMPLATE.md`), the automatic tests (`workflows/`) and the support link. |
| `LICENSE` | GNU AGPL v3. |

SMACLE creates these while running; none of them is in this folder: `%USERPROFILE%\.smacle\` (your API key, SSH
key, tokens and settings), and next to the program `disclaimer_accepted.txt` and `terminal.txt` (a troubleshooting
log; read it before you share it).

**Platforms:** Windows (tested on Windows 11, with its built-in OpenSSH client) for everyone; **Linux for advanced
users**: it works without a terminal since 0.62.0 (seen the whole way on Ubuntu 24.04 on 19 November 2026: `smacle.sh`
by a double-click, set-up, attaching the key to an existing instance, SMACLE Generate). Python 3 and the OpenSSH
client come from the distribution. macOS was never tried.

## What works, and how sure that is

SMACLE works with one kind of instance: **Vast.ai's own "ComfyUI" template** (image `vastai/comfy`). Vast.ai maintains
it; SMACLE only follows its folders. Tested by the author on real instances since 11 November 2026. This table is a
summary: the entry of each version in `CHANGELOG.md` says what was seen on a real instance, when, and what was not.

| | Vast.ai's "ComfyUI" template |
| --- | --- |
| Tunnel, start / restart ComfyUI, ComfyUI log | yes, verified (ComfyUI is a service there, port 18188) |
| One lasting SSH connection per instance (0.68.0) | yes, seen (no SSH time-out in the author's log from 22 November to 6 December 2026; the cause of the earlier ones was never proven) |
| SMACLE Generate | yes, verified (Anima with a separate text encoder; calm live preview; Upscale with, 19 November; an Illustrious checkpoint, 0.96.1, 9 December, later also with hires fix, Upscale with and maker's notes (the author); Illustrious XL 1.0 with the checkpoint's own text encoder and VAE, 13 December; a Z-Image Turbo all-in-one file, 13 December, read in the log). Civitai's upload page named the checkpoint of an image by itself (26 December, one MOSS checkpoint, the author; LoRAs not seen). Stop ends only Generate's own job, running or waiting (26 December, against a job sent straight to ComfyUI; not against Inference itself) |
| Generate removes its own jobs from ComfyUI's job history | yes, verified (28 November: ComfyUI's history empty afterwards) |
| Model downloads to the instance, model list | yes, verified (into ComfyUI's own `models` folders; a model of the wrong kind is moved to the right folder). The token files are gone from the instance after the downloads, also after a second Download click while one ran (1.0.3, 22 December). Since 1.1.4 they are also removed when the tunnel opens, before Stop and when SMACLE closes (simulated, not yet seen; closing the window with the X on Windows probably leaves them until the next connect) |
| Fingerprints: no double downloads, unknown checkpoints identified at Civitai | yes, verified (22 and 24 November) |
| Fingerprint check after a download (opt-in), notes in the log when a download pauses (0.83.0) | the check: yes, seen (0.83.0, 3 December; again on 13 December: seven Civitai downloads matched their fingerprint). The note for a download that pauses: not yet (tests only) |
| Replace a model with its newer version (the old file deleted only on your tick) or skip that version or all of them, Type filter (1.1.0) | partly seen (25 December: the update line with the new version's base model, "Skip this version" and "Skip all" with the real Civitai, on the author's own list; "Show again" by his word; the Type filter and the number on "Skip all" by the assistant on the author's screen); Replace with the delete of the old file, once, on one LoRA (25 December, 1.1.2: the dialog on screen, the delete in the log); a refusal, Early Access and "Keep the old file": tested with a simulated instance and a stand-in for Civitai only |
| Sets of models, the default set for a new instance | yes, verified (28 November on a real instance; the wording of 0.77.4 seen by the author on 29 November) |
| Removing the template's sample models | yes, verified (29 November: 6.9 GB freed) |
| Bring images home, delete them on the instance | yes, verified: both "Straight to this PC" and "Via the instance" aim to leave nothing on the instance (in the check, ComfyUI's own file list showed nothing left; not a guarantee). Since 0.68.1 only what ComfyUI makes (images, video, sound, 3D, workflow and text files) comes home; other files stay there. Since 1.1.4 an image is removed only when the PC holds the same content, and "deleted" is said after a count (both seen 26 December with 1.2.0, one case each). Since 1.9.1 nothing comes home while ComfyUI is working, never an empty file, and only after a minute (a video being saved was lost with 1.9.0; the fix is not yet seen on a real instance) |
| RES4LYF (opt-in, one fixed version), attention choice | yes, verified (RES4LYF's schedulers available; SageAttention, which the image ships). On a new instance, one restart so the chosen attention takes effect (0.96.2): not yet |
| Compare text encoders and checkpoints in Generate (0.87.0 to 0.96.1) | yes, seen (0.87.0 to 0.96.1, 3 to 9 December; what was seen per version: `CHANGELOG.md`) |
| Package mode: restart for any node pack that was installed or moved, and for the launcher's preview method on a new instance (0.98.1) | not yet seen (tested with a simulated instance only) |
| Tips and test prompts per base model in Compare, starting settings for Krea 2 and MOSS Image (0.97.0) | partly seen (13 December: "Tips for:" and the test prompts for Illustrious and "Other / not sure", following the model on the screen, and the starting settings listed for Illustrious, NoobAI, Pony and MOSS Image; not yet: Anima, Krea 2, the rest of the list; tested with a simulated instance; Illustrious, Anima, Pony, NoobAI, Krea 2 and MOSS Image; where a value is from the model's card and where from the community is said in the screen and in `docs/SOURCE_REFERENCES.md`) |
| Opt-in advised quality prompts per base model (fills in on ticking and at a change of base model), all-in-one files without suggested parts (0.99.0) | partly seen (13 December, screen recording by the author: the ticks and the line, the fill-in at a change of checkpoint for Illustrious, NoobAI, MOSS Image and Pony, no stacking when going back, the messages incl. why a box was left alone, the all-in-one note for a Z-Image file; the fill-in at the moment of ticking on was seen in a test with page-level clicks in the desktop app's browser pane; the fill-in at a change of checkpoint for Anima was seen later that day (a recording and a screenshot); not yet: Krea 2, real mouse input; tested with a simulated instance and in node; Illustrious, Anima, Pony and NoobAI get text from their cards, Krea 2 and MOSS Image none; what is from a card and what is not is said under the ticks and in `docs/SOURCE_REFERENCES.md`) |
| A late live preview no longer replaces the finished image on Generate's stage (0.99.1) | yes, seen (13 December, by the author's word: enlarging works again after the fix; no recording; tested in node with the order of events set by hand; the cause is a reading of the code and an earlier recording, not proven in a browser) |
| A model that advises nothing takes SMACLE's own advised block of the previous model out of the prompt boxes, with the tick on (0.99.2) | seen (25 December, the author's screenshot: from a NoobAI to a MOSS Image checkpoint both boxes were emptied, with SMACLE's blocks only in them); that own text stays was tested in node only, an edited block counts as own text |
| KoboldCpp next to ComfyUI: the card, a model by preset or own link, the optional story file, the private tunnel, KoboldAI Lite (1.0.0) | partly seen: the author's side track (a copy of 0.99.2 plus this code, before 1.0.0's pin, hash check and story file) ran KoboldCpp with a Gemma-4 E4B Q8 model on an RTX 3090 next to ComfyUI, per his status note of 18 December (the assistant did not see it run); seen in the log with 1.0.3 and later (read 25 December): the pinned download, KoboldCpp ready with its tunnel, Start and Stop; a story file of 1.9 MB shown whole by KoboldAI Lite (25 December, 1.1.2, by the assistant on the author's screen) and the chat column beside Generate (the author, his screenshot); not yet seen: that the file is removed afterwards, whether Lite takes its sampler settings, the automatic stop with KoboldCpp, and 1.1.3's fixes for a failed start and for Stop (tested with a simulated instance: 60 checks); 1.1.3's `?download=true` link seen on 25 December (accepted, downloaded, ready, stopped) |
| KoboldCpp: list the downloaded models on the instance and delete them (1.7.0) | partly seen: the list, with one model marked in use, and deleting a model (31 December); a refused delete only with a simulated instance |
| 1.0.0's small changes: the quality-prompt status line, "Forget (this model)", the Scale note and warning from x1.5, the package-mode sentence without an exit code, versioned Custom checkpoint settings | seen in part: the Scale warning at x1.50, the quality-prompt status line and both "Forget (...)" buttons (25 December, the author's screenshots); the rest not yet seen on the screen (tested in node with a made-up page, and package mode with a local stand-in) |
| ComfyUI-GGUF (opt-in, one fixed version, a newer one only on purpose), .gguf text encoders in Generate (0.85.0, 0.86.0) | yes, seen (0.85.0, 3 December: installed, and an image with a .gguf text encoder). "Look for a newer" (0.86.0): not yet tried against GitHub itself |
| Stability Matrix Inference (package mode; seen through the stand-in that was removed in 0.98.0, a real package: not yet) | yes, verified through the stand-in (Anima, HiresFix, live preview, live log, maker's notes, attention in use, cost line, temp-folder clean-up; the console's `>> [SMACLE]` / `<< [instance]` marks on 29 November; images made in Inference brought home and removed on the instance, 7 December). 13 December: package mode started by hand on a real instance, not by a launcher (start, marked lines, tunnel on the given port, the ready line, the cost line, "Tunnel closed" after Ctrl+C; not seen: Inference connecting, a real launcher) |
| Logs page (main screen, Advanced) | not yet: tested with sample logs only |
| Evidence in the log (0.96.3): the longer speed line, and one line when ComfyUI is up (its version, attention and preview flags, GPU; SMACLE's version and file fingerprint) | yes, seen (0.96.3, 10 December: the line once ComfyUI is up, and the speed line with encoder type, VAE, upscaler and hires). Scale in the speed line: seen 13 December. LoRAs in the speed line and the line after "Restart ComfyUI": seen in the log, read 25 December |
| The comparison page "XYZ": all checkpoints by type, each with its own settings or the same for all, CFG in steps, up to 200 images, Stop, a dropped picture, the ticker (1.3.0) | in part, 27 December 2026: one prompt through 15 checkpoints of two types, blind; CFG in steps with "Each with its own settings"; Stop; a dropped picture (dropped by a script, not from Explorer); the ticker. Text encoder comparisons not yet seen |
| Comparison page round 2: blocks side by side or below each other, the full-size view beside the grid, a short tally, "You judge on", no upscaler tiles in the speed line (1.4.0) | in part, 27 December 2026: a crossed comparison of 8 upscaled images, both block layouts, the full-size view beside the grid, the tally, the speed line, Stop. The saved sheet and narrow windows not yet seen |
| Comparison page: sampler, scheduler, steps, CFG and CLIP skip per type, CFG in steps per type, a drop zone, one-time hints (1.5.0) | in part, 27 December (per-type runs, CFG in steps, the negative prompt off); Save for this type and the rest only simulated |
| Comparison page: zoom and drag in the full-size view, "Show the names anyway" after Stop (1.6.0) | yes, 27 December |
| Comparison page: seeds side by side with one prompt, zoom reset on clicking another image (1.6.0) | side by side: yes, 27 December; the reset: not yet |
| Comparison page with settings of its own: size, seed, LoRAs, upscaler, hires fix; the size per type said on the page (1.8.0) | partly seen (31 December): own size against Generate's, the copy button, a blind run at 832 x 1216; LoRAs, upscaler, hires fix and saved sizes only with a simulated instance |
| A wrong Vast.ai key leaves the old one; the Civitai card waits for a click; "Your instances" on top (1.9.0) | the card and the order seen on a real instance; the wrong key only with a simulated Vast.ai |
| "Discord post" and "Tweakers post" under an image (1.2.0) | seen on 26 December 2026, both posts pasted into the real Discord and Tweakers (one checkpoint, no LoRAs) |
| "SMACLE aims to save nothing on the instance" wording (0.98.4) | yes, seen (13 December: the text under "Straight to this PC", the line under the prompt and the log line per batch, and, later that day, the note on "Got an image you did not want?") |
| Settings from an image (0.81.0) | yes, seen (2 December: an image from Stability Matrix's Inference, with HiresFix, read from the workflow inside it) |
| Hires fix in SMACLE Generate (0.82.0) | yes, seen (3 December: 1 pass and 2 passes) |
| SMACLE's images in Stability Matrix's Inference (0.81.0) | yes, seen (2 December: a SMACLE image dropped on Inference's Text to Image tab; only with the settings saved inside the image) |
| Stability Matrix's image-to-video (Wan) | needs Stability Matrix 2.17.1 or newer, whose release notes say the fault is fixed (an input image named with a Windows path that ComfyUI on the instance cannot find; `docs/DEVELOPER_BRIEF.md`, B12; the same for ControlNet, IP-Adapter and image-to-image). Seen working on 7 and 8 December in a test build from Stability Matrix's developers (Wan 2.2 image-to-video and inpaint); **not tried with 2.17.1**. The CLIP Vision model it asks for can be downloaded since 0.78.0 |

An instance with another image is named as such when the tunnel opens, and nothing else is done there.

**Which models were tried:** testing so far was done mostly with Anima models (a diffusion model with a separate text
encoder). Also seen working in SMACLE Generate: an Illustrious checkpoint (9 and 13 December 2026), a Z-Image Turbo all-in-one file (13 December 2026, read in the log) and MOSS-Image with its
own text encoder set to the encoder type "moss" (10 December 2026; see `AGENTS.md`). The expectation is that other
image models work too, both in SMACLE Generate and through Stability Matrix's Inference; that has not been checked
model by model yet. Reports are welcome.

Until 0.64.0 SMACLE also worked with a Stability Matrix image with an SSH server (with the instance's own desktop).
That route is gone since 0.65.0 (the author's decision, 21 November 2026): Vast.ai's template on the rented machine,
and Stability Matrix on your own PC (which will see SMACLE as an Inference backend), make it unnecessary. Such an image
would also have had to be rebuilt for every Stability Matrix release.

`CHANGELOG.md` says per version what was verified on a real instance, what was only tested with a simulated one,
and what was not seen yet. Not yet seen at all: Stability Matrix starting `smacle.py --port <port>` itself (no package for it
exists yet; it was only seen through the stand-in that was removed in 0.98.0); the logs page with a real instance's logs.

## Rules this project keeps

- SMACLE never rents. Renting is done by hand on the Vast.ai website.
- ComfyUI on the instance is never opened to the internet; everything goes through the SSH tunnel.
- Keys and tokens are never printed or logged, and are sent only to the site they belong to.
- What a user types as a prompt is never logged or exported; the one exception is the text of a post about an image,
  and only when you tick "Include the prompt". Nothing is injected into a prompt, and a workflow
  is never changed silently on its way to ComfyUI. SMACLE Generate removes its own finished jobs from ComfyUI's job
  history on the instance, and a tick box ("Forget my prompts when this screen closes") keeps the prompt out of
  SMACLE's settings.
- End users never need a terminal.
- What SMACLE tells another site about you is kept to what a feature needs. Checkpoints it does not know are looked
  up at Civitai by a fingerprint of the file, without your Civitai token (only when Civitai does not know a file
  that way is it asked again with the token); this can be switched off in the main screen, under Models. It is on by default because
  it is part of how SMACLE works: without a checkpoint's type it cannot offer the right starting settings. A LoRA you use
  that it does not know is looked up the same way, without a switch of its own yet. The "Get models from Civitai" card in
  SMACLE Generate asks Civitai only after a click (1.9.0).
- Assume good will: a model takes text literally and people make mistakes; an unwanted result is simply deleted.
- **An aim, not a guarantee:** SMACLE aims to leave none of your prompts, stories or generated images on the rented
  machine (only the models and programs stay there), and to keep as few copies as possible on your own PC. That is what SMACLE is built for, and what it does in the author's tests, but a mistake in the code,
  something we missed or a leftover temporary file can break it. There is a known case: the input images that
  Stability Matrix's Inference uploads stay on the instance (`docs/DEVELOPER_BRIEF.md`, B13). If it matters to you, look
  at the instance's folders yourself.

## For developers: where to start

**Changes are welcome** (the author, 15 November 2026). SMACLE stays its own program with its own author.
Everything in this repository is meant to be picked up without asking the author first; he can be asked, but nothing should wait for him.

- Patches and minor versions (anything that is not a new MAJOR version): go ahead. New `VERSION`, a changelog entry
  saying what was and was not tested, the tests green, and the tag `<version>` (see "Layout and conventions").
- A new MAJOR version (x.0.0) is the author's decision.
- SMACLE and Stability Matrix are developed independently of each other. Neither needs a matching release of the
  other: the only thing they share is the launch contract in `docs/DEVELOPER_BRIEF.md` ("Package mode"), which
  stays stable within a MAJOR version. Either side can ship without the other.

1. `docs/DEVELOPER_BRIEF.md`, sections "Package mode", "SMACLE for Stability Matrix" and "Open questions": what the stand-in (removed in 0.98.0, in
   the git history) did to make Inference work against a remote ComfyUI, and what a real package or a small change
   in Stability Matrix would make unnecessary.
2. `docs/SOURCE_REFERENCES.md`: check the references. They were read in the **public** repository, each at the
   commit its section or row names (87dced7, 54c66e2, 3e85ca6 for `main`; d497418 for the release v2.17.0). The
   author runs a development build: 2.17.0-dev.3+812b9d8 until it updated itself on 13 November 2026. Commit 812b9d8
   itself is public (it is in v2.17.0); whether that build was exactly that commit is not known. Test builds from
   Stability Matrix's developers are not public. If a reference is wrong for your code, that is useful to know;
   please say so.
3. To see SMACLE run: `GETTING_STARTED.md`; for Inference, its section "Optional: Stability Matrix's Inference on the
   instance" says what exists today.

## How this is written, and how far to trust it

**Yes, SMACLE is written with AI.** The code and the documents are written by AI assistants working in this repository
under the direction of the author, who is an advanced computer user and not a programmer: Claude (made by Anthropic)
until 31 December 2026, and since 1 January 2027 DeepSeek V4.1 Flash, in OpenCode.
The author decides what SMACLE should do, tests it on real rented instances (the GPU time is paid for by him), and
reports what breaks or is unclear; the assistants write the code and the documents and say, in every changelog entry,
what was and was not checked. `AGENTS.md` (called `CLAUDE.md` until 1 January 2027) is the standing instruction file
the assistants read before they change anything, and it is public like everything else here.

"Written by AI" is neither a reason to trust code nor a reason to distrust it, so this is what is there to check it with:

- **Tests.** Over 1200 automatic checks in `tests/`, which run on GitHub on every push (`.github/workflows/tests.yml`).
  The rule is that a bug is reproduced with a check before it is fixed; a changelog entry says when a check was seen
  failing first.
- **Three kinds of evidence, kept apart.** Every report and every "Seen" line says whether something was *verified on a
  real instance*, *tested with a simulated instance*, or *read in the source and not run*. The table "What works, and how
  sure that is" above is built on that, and what is not known is said to be not known.
- **No claims about other people's code from memory.** A statement about Stability Matrix, ComfyUI, Vast.ai or Civitai
  names file, line and commit and goes in `docs/SOURCE_REFERENCES.md`. The assistants have been wrong there before; the
  corrections are listed in that file, and it also says which rows were read against the source again and which were not.
- **Reviews.** Two security read-throughs, each finding being reproduced by a test before it was fixed
  (`docs/DEVELOPER_BRIEF.md`, "Security"), and one outside review by a person who read the code and ran the tests; its
  five points were fixed in 0.98.1 (`CHANGELOG.md`). GitHub's CodeQL code scanning has been on since 13 December 2026: its
  first six alerts were read against the code and dismissed with a reason (four are false positives in SMACLE's code, two
  are in a throwaway server in the tests); reading them turned up one real rough edge, fixed in 0.98.5.
- **Everything is open**, including the history of how decisions were made, so you can read the code, run the tests,
  and judge for yourself.

AI-written code can contain mistakes that look convincing. If you find one in the code or in what the documents say,
please open an *Issue*: that is exactly the feedback this project asks for.

## Layout and conventions

- A fixed file name (`smacle.py`, with `smacle_pages.py` and `smacle_kobold.py` next to it); the version is the `VERSION` constant in it, and each
  SMACLE release is a git tag `<version>`, without a v (since 0.48.0; before that the version was in the file name and
  `smacle.bat` removed older copies). `smacle.bat` only starts `smacle.py`, for people who start it by double-click.
- `tests/` runs on GitHub on every push; see `tests/README.md`.
- Three Python files, `smacle.py`, `smacle_pages.py` (the screen's pages, split off in 0.98.3) and `smacle_kobold.py` (KoboldCpp, 1.0.0), standard library only, on purpose: nothing to install besides Python and Windows' OpenSSH client. Keep the three together: a git clone or the release's zip has all three; `smacle.py` alone stops at start with an import error.
- Code and documents are in British English.
- Licence: GNU Affero General Public License v3.0 (AGPL-3.0), the same licence as Stability Matrix; see `LICENSE`. The text was taken unchanged from Stability Matrix's repository.
