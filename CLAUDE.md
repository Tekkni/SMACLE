# SMACLE - context for an AI assistant

Read this before changing anything. It is the short, shareable version of the author's working notes: the rules,
the state on 1 December 2026, and the mistakes not to repeat. Details: `docs/DEVELOPER_BRIEF.md`,
`docs/SOURCE_REFERENCES.md`, `CHANGELOG.md`, `CHANGELOG_SM.md`.

## What this is

SMACLE ("Surely Making Artificially Created Legends Exciting"; until 11 November 2026 it stood for "Stability Matrix Cloud Edition", which read as an official Stability Matrix product) lets a Windows user drive a ComfyUI on a rented Vast.ai GPU through a
private SSH tunnel: from its own screen (SMACLE Generate) or from Stability Matrix's Inference. The aim is a real
Stability Matrix package (C#); until then `smacle_sm` is a stand-in that needs no change to Stability Matrix.
**One kind of instance: Vast.ai's own ComfyUI template (image `vastai/comfy`).** The Stability Matrix image with an
SSH server is gone since 0.65.0 and is never used again (the author, 21 Nov 2026: the template on the rented machine
and Stability Matrix on the user's own PC, which is to recognise SMACLE as `IsInferenceCompatible`, make it
unnecessary). Do not build anything for it or assume it.

- `smacle.py`: everything. One file, Python standard library only. Serves its screen on 127.0.0.1:8190.
  Ports: 8189 = tunnel to ComfyUI. On the instance: ComfyUI on 18188, `/workspace/ComfyUI`, log
  `/var/log/portal/comfyui.log` (constants `COMFY_*`, `MODELS_ROOT`, `OUTPUT_DIRS`, `FETCH_DIRS` in `smacle.py`).
- Package mode (0.54.0): `python smacle.py --port <port>` is how a launcher starts SMACLE (contract in
  `docs/DEVELOPER_BRIEF.md`): instance, ComfyUI, tunnel, then ComfyUI's ready line. No `main.py` swap.
- `smacle_sm.py` + `smacle_sm_main.py`: the stand-in, temporary: a thin layer over package mode that only adds the
  `main.py` swap, the mirror's stand-in files and the links for UNETLoader (0.13.0: decided from each checkpoint's
  own header on the instance, every minute; it should depend as little as possible on SMACLE's model list). `smacle_sm_main.py` replaces `main.py` of a ComfyUI package
  inside Stability Matrix and runs `smacle_sm.py` from the first folder above it that has it, which imports
  `smacle.py` from the same folder as a module.
- Keys, tokens and settings: `%USERPROFILE%\.smacle\` (outside the repository). Log: `terminal.txt` next to the script.

## Rules that do not bend

1. Never read, print or log the Vast.ai API key, the Civitai / Hugging Face tokens or the SSH private key. Never put
   them on a command line. `GET /users/current` returns the API key too: read only the fields needed.
2. Tokens go only to the site they belong to (exact host or a subdomain; never "host contains ..."), never to a
   storage host after a redirect.
3. SMACLE never rents an instance. Never automate renting.
4. ComfyUI on the instance listens on 127.0.0.1 only; all traffic goes through the SSH tunnel.
5. What a user types as a prompt is never written to the log, the notes, an export or this file. Default helper
   prompts may ship. Nothing is injected into a prompt; a workflow is never changed silently in transit.
6. End users never need a terminal. The command line of the script is for testing only.
7. Assume good will. A model takes text literally and people make mistakes; an unwanted image is simply deleted.
   Images stay on the user's PC, as few copies as possible, nothing left on the rented machine.
8. No personal names, addresses, instance numbers or account details in code or documents. The one exception: the
   author's own handle, TheTekknician (TheTekk on Stability Matrix's Discord), as author and in the copyright lines.
9. The disclaimer is accepted once per installation and stays at the bottom of every page.
10. Mind people who are sensitive to flashing images: the live preview is calm by default (at most one picture a
   second, soft fade), can be switched off, and is off when the system asks for reduced motion.

## How to work here

- **No assumptions about other people's code.** A statement about Stability Matrix, ComfyUI, Vast.ai or Civitai
  names the file, line and commit (or the documentation page), and is checked by searching the source, not recalled.
  Add it to `docs/SOURCE_REFERENCES.md`. This project's assistant has been wrong before; eight corrections are listed
  there. The public Stability Matrix repository is not the build the author runs (a development build; 2.17.0-dev.3+812b9d8
  until it updated itself on 13 November 2026): say so.
- Keep three things apart in every report: verified on a real instance / tested with a simulated instance / read in
  the source and not run. Say plainly what is not known.
- **No claim without a successful check** (the author, 15 November 2026: wrong guesses cost rented GPU time and
  money). A cause, a fix or "this works" is stated only after a check that succeeded; reading the source gives a
  suspicion, named as one. What the assistant cannot check itself (Stability Matrix, a real instance), the author
  checks: give the exact steps and what to look for, and wait for the result before building on it.
- An assistant that copies files to the author's PC through the desktop app's bridge checks each copy afterwards
  (md5 of the file on the PC against its own): on 17 November 2026 the bridge reported "written" twice while the old
  file stayed, and the author tested an old version without knowing it. A fresh source file name per copy avoided it.
- An assistant linked to the author's PC may look at SMACLE's own screens there (127.0.0.1:8190 and its pages) in the
  desktop app's browser pane, to check what the screen shows instead of asking him for screenshots (the author,
  3 December 2026: explicitly allowed, because it is quicker and so cheaper). Looking only: reading, scrolling,
  opening a folded section. Say in the chat when it looks. Nothing that costs money or changes anything (Generate,
  Download, Start, Stop, Delete, a tick box or setting) without his word for that action. Stability Matrix is a
  desktop program, not a page: what it does, he still checks.
- Reproduce a bug with a test before fixing it, and run the test again after.
- A test that needs a temporary setting (a launch argument such as `--smacle-no-mirror` or `--preview-method none`,
  a tick box switched on or off for the test): when the test is done, remind the author to switch it back, and name
  it (the author, 29 November 2026: a `--preview-method none` from an earlier test stayed on and hid the live preview).
- Every change: new version (SemVer) in the `VERSION` constant, an entry in the changelog saying what was and was
  not tested, and for SMACLE a git tag `<version>` (no v, e.g. `0.48.0`) on the release commit (Stability Matrix installs and updates
  from tags). File names stay fixed; no version in a file name (that was the rule until 0.47.1).
  The assistant's session cannot create tags (pushing a tag and the refs API are refused); the author makes them
  on GitHub under Releases, "Draft a new release", new tag `<version>` on `main`.
  With every new tag the assistant gives the author release notes to paste into the release's description (English,
  short: New / Changed, the number of checks, a pointer to CHANGELOG.md); otherwise the release only shows the
  commit's first line (the author, 17 November 2026).
- **The developers work without the author** (the author, 15 November 2026). Whatever is pushed must be usable by
  the Stability Matrix developers (collaborators on the repository) without asking him: complete documents, no
  knowledge that lives only in a conversation. They are encouraged to change things; patches and minor versions are
  theirs to make, a new MAJOR version is the author's. SMACLE and Stability Matrix must stay independent: never
  require a matching release of the other; the launch contract (`docs/DEVELOPER_BRIEF.md`, "Package mode") is the
  only shared surface and does not change within a MAJOR version.
- Commit messages and pull requests: no `Claude-Session: <link>` line (the author, 15 November 2026: the link is
  useless to anyone but him). A `Co-Authored-By` line is fine.
- British English in code and documents. Texts in the screen are for people who are not programmers.
- Present larger changes before making them; the author decides.
- Shell commands sent to the instance: quote every name with `shlex.quote`; file names from websites, links and
  imported lists go through `_safe_filename`. `pkill -f` patterns must not match their own shell (`_not_self`).
- Settings are changed only through `changing_settings()` / `set_settings()` / `_change_models()` (lock, atomic write).
- Every command to the instance has a time limit (`run_remote` default `REMOTE_TIMEOUT`); a download is started
  detached and followed by polling.

## State on 1 December 2026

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
- Last: the whole of GETTING_STARTED once on a clean Windows PC, by the author.
- The version number of the public release is the author's decision (CHANGELOG.md's header says 1.0.0).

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

## Layout (and related), parked

The author, 6 December 2026: every layout point he mentions from now on is parked here, small cosmetic flaws
included; none needs picking up at once.
- Widescreen and ultrawide layouts (6 Dec): an opt-in near the top of the screen, easy to find, to use the width that
  is there; on an ultrawide perhaps no separate tabs at all (Generate, the comparison and the main screen side by
  side), and the live preview in a fixed place of its own instead of one that keeps adjusting.
- The comparison's contact sheet has no gap between the blocks of a crossed comparison, as the screen has (0.90.0).
- In a crossed comparison the first column of a block is a little narrower than the others (the author, 6 Dec, seen
  on a real instance). Suspicion from SMACLE's own code, not checked: the gap before a block is padding inside that
  column's fixed width (`box-sizing:border-box`), so its image gets about 22 px less; a margin or a spacer column of
  its own would keep all images the same size.
- In a crossed comparison "pick N more first" was read as one pick per block (the author, 6 Dec); a pick is per row
  (prompt and seed), the best of all its images. Clearer wording there, for example "Click the best of the 16 in
  each row (2 rows still to pick)".
- Wide and ultrawide, with the comparison (the author, 6 Dec): show where in the grid the full-size image is, or
  better, on an ultrawide show the enlarged image to the left or right of the grid instead of over it, so it is easy
  to see where you are (on a widescreen probably too).
- The tally after "Show which is which" is a wall of text (the author, 6 Dec: "extremely unclear, perhaps useless"):
  every pair with both full file names, the ones with 0 too. Better: only what got picks or crosses, the names once
  in a small key (A = ..., 1 = ...), and for a crossed comparison the lines per checkpoint and per text encoder first,
  as those say the most; perhaps as a small table.
- "Get models from Civitai" in SMACLE Generate gets very long (the author, 6 Dec): make it foldable, like the other
  folded sections.
- When ComfyUI hands back an earlier result for exactly the same job (same prompt, settings and seed, for example
  after dropping an image on Generate; seen 6 Dec: "Prompt executed in 0.02 seconds", no steps, so no speed line and
  no "last image"), say so under the image ("the same as before: ComfyUI gave the earlier result back"), so it does
  not look like a fault. ComfyUI's caching inferred from its log, not read in its source.
- The comparison's grid puts everything side by side, so with 16 columns every image gets small (the author, 6 Dec).
  Wanted, on desktop and on a phone: the blocks below each other (for a crossed comparison one block per encoder,
  stacked), so the images can be larger; perhaps a choice between side by side and stacked.

## Tests

`tests/` (see `tests/README.md`): `test_core.py`, `test_template.py`, `test_vast_folders.py`, `test_timeouts.py`, `test_lasting.py`, `test_package.py`, `test_security.py`, `test_fingerprints.py`, `test_forget.py`, `test_model_sets.py`, `test_logs.py`, `test_image_settings.py`, `test_download_checks.py`, `test_notes_bases.py`, `test_gguf.py`, `test_compare.py` and `test_speed.py`, 550 checks.
They load `smacle.py`, use a temporary HOME, and simulate the instance with a local bash or a fake.
GitHub runs them on every push (`.github/workflows/tests.yml`). Add a check for every bug fixed, and run them all
before every push. Not covered yet: most of `smacle_sm`'s mirror (its switch, clean-up and git addresses are).
