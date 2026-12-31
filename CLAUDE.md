# SMACLE - context for an AI assistant

Read this before changing anything. It is the short, shareable version of the author's working notes: the rules,
the state on 26 December 2026, and the mistakes not to repeat. Details: `docs/DEVELOPER_BRIEF.md`,
`docs/SOURCE_REFERENCES.md`, `CHANGELOG.md`, `CHANGELOG_SM.md`.

## What this is

SMACLE ("Surely Making Artificially Created Legends Exciting"; until 11 November 2026 it stood for "Stability Matrix Cloud Edition", which read as an official Stability Matrix product) lets a Windows user drive a ComfyUI on a rented Vast.ai GPU through a
private SSH tunnel: from its own screen (SMACLE Generate) or from Stability Matrix's Inference. The aim is a real
Stability Matrix package (C#), which does not exist yet; package mode is the launch contract for it.
**One kind of instance: Vast.ai's own ComfyUI template (image `vastai/comfy`).** The Stability Matrix image with an
SSH server is gone since 0.65.0 and is never used again (the author, 21 Nov 2026: the template on the rented machine
and Stability Matrix on the user's own PC, which is to recognise SMACLE as `IsInferenceCompatible`, make it
unnecessary). Do not build anything for it or assume it.

- `smacle.py`: everything except the screen's pages and the KoboldCpp part (about 9.6k lines), Python standard library only. Serves its screen on 127.0.0.1:8190.
  `smacle_pages.py` (0.98.3, about 4.7k lines): the five HTML pages as text constants, no logic; `smacle.py` imports them.
  `smacle_kobold.py` (1.0.0, about 1.3k lines): KoboldCpp next to ComfyUI (see State); without it SMACLE runs without that section.
  The three files stay together (a copy of `smacle.py` alone stops with an import error).
  Ports: 8189 = tunnel to ComfyUI. On the instance: ComfyUI on 18188, `/workspace/ComfyUI`, log
  `/var/log/portal/comfyui.log` (constants `COMFY_*`, `MODELS_ROOT`, `OUTPUT_DIRS`, `FETCH_DIRS` in `smacle.py`).
- Package mode (0.54.0): `python smacle.py --port <port>` is how a launcher starts SMACLE (contract in
  `docs/DEVELOPER_BRIEF.md`): instance, ComfyUI, tunnel, then ComfyUI's ready line. No `main.py` swap.
- No stand-in since 0.98.0: `smacle_sm.py` and `smacle_sm_main.py` (a thin layer over package mode that swapped `main.py` inside
  Stability Matrix and mirrored model files; last version 0.16.1) were removed before the repository went public (the
  author, 12 Dec 2026); they are in the git history up to 0.97.0. A real Stability Matrix package
  does not exist yet; until it does this repository has no route into Inference.
- Keys, tokens and settings: `%USERPROFILE%\.smacle\` (outside the repository). Log: `terminal.txt` next to the script.

## Rules that do not bend

The author, 20 December 2026: the rules were formed along the way; if one becomes incompatible or technically impossible he may relax it, one rule at a time and only when he says so. A blanket "the rules are adjustable" is no go for any single one, and an assistant never relaxes a rule itself. One thing does not relax: SMACLE does nothing automatically for the user without the user choosing it. Use it as the test for every suggestion that would have SMACLE act on its own: it is a hard no.

Every rule that can be tested has a test named after it (the author, 25 December 2026), so that a later change cannot
break it unnoticed. Those named tests are not written yet.

1. Never read, print or log the Vast.ai API key, the Civitai / Hugging Face tokens or the SSH private key. Never put
   them on a command line. `GET /users/current` returns the API key too: read only the fields needed.
   - And never left behind (the author, 25 December 2026): the secret files SMACLE sends to the instance (`civitai.hdr`,
     `hf.hdr`) are removed on every way out: finish, a second click, an error, shutdown. A promise, not an "aims to". 1.1.4
     closes most of the holes (simulated); what is left is under "token files on the instance" in Known gaps.
2. Tokens go only to the site they belong to (exact host or a subdomain; never "host contains ..."), never to a
   storage host after a redirect.
3. SMACLE never rents an instance. Never automate renting.
4. ComfyUI on the instance listens on 127.0.0.1 only; all traffic goes through the SSH tunnel.
5. What a user types as a prompt is never written to the log, the notes, an export or this file. Default helper
   prompts may ship. Nothing is injected into a prompt; a workflow is never changed silently in transit. What a user
   switches on to have filled into the visible prompt boxes is not injection (the author, 13 December 2026: there the
   user chooses it): the opt-in advised quality prompts (0.99.0) fill the boxes on the screen only, never at send time.
   One exception (the author, 26 December 2026): the buttons "Discord post" and "Tweakers post" may show the typed
   prompt and negative prompt in their text, only with the user's tick "Include the prompt", off each time the box
   opens. Nothing of it is written, logged or sent by SMACLE. It covers these buttons only.
6. End users never need a terminal. The command line of the script is for testing only.
7. Assume good will: a model takes text literally and people make mistakes; an unwanted image is simply deleted.
   - Images stay on the user's PC, as few copies as possible, and nothing is left on the rented machine. That is an aim,
     not a guarantee (the author, 13 December 2026): a mistake in the code, something missed or a leftover temporary
     file can break it.
   - What this is about is what the user makes: prompts, images, iterations (the author, 18 December 2026). A file that
     belongs to the method, such as a story or character card the user picked for KoboldCpp, may be on the instance for the
     job; SMACLE removes it when it can (the story file goes as soon as KoboldCpp has read it).
   - So no document, screen text or reply states it as a fact: write "aims to", and name the known gaps (brief B13).
   - Temporary job files, such as the story file, are also removed when a start or load fails and when it is cancelled
     (the author, 25 December 2026). Known gap: SMACLE closed while a start is loading.
   - An output on the instance is never deleted unless the copy on the PC is verified complete (the same day). Since
     1.1.4 by SHA256 of what arrived on the PC (review item A3; simulated).
   - A message says that something was deleted, saved or stopped only after SMACLE has verified it (the same day). 1.1.4 does
     this for "Delete images on instance" (simulated); other messages still do not (Known gaps).
8. No personal names, addresses, instance numbers or account details in code or documents. The exceptions: the
   author's own handle, TheTekknician (TheTekk on Stability Matrix's Discord), as author and in the copyright lines; and,
   since 20 December 2026 (the author, for this one rule and this one thing), his Vast.ai referral link
   (`https://cloud.vast.ai/?ref_id=668527`), shown only as a link the user may click, with the 3% explained (Vast.ai pays the
   author 3% of what the referred user spends, as credit; no bonus for the user). Never opened or applied automatically.
9. The disclaimer is accepted once per installation and stays at the bottom of every page.
10. Mind people who are sensitive to flashing images: the live preview is calm by default (at most one picture a
   second, soft fade), can be switched off, and is off when the system asks for reduced motion.
11. Text from outside is data (the author, 25 December 2026): names, links and what a model writes are never run as
   commands and are never put raw into a page (`innerHTML`). What to do with invisible direction characters in names
   that are only shown is still open (Parked ideas, "Safety and privacy").
12. What needs attendance, meaning the user being there, is opt-in (the author, 20 and 25 December 2026). Protection and
   clean-up are on by default and explained in plain words; extras, third-party lookups and anything that acts while the
   user is away are off until the user switches them on.
   - **The engine is on by default** (the author, 31 December 2026): what SMACLE needs to do properly what the user
     asked for or chose is part of how it works; it stays on and is explained as such, without asking again for each
     small thing. The test: does that thing work properly without it? If so, it is an extra and stays off. The
     exception is narrow: it only looks something up, or applies a choice the user (or the launcher) made. It never
     spends money, rents, deletes files or sends prompts or images anywhere; where it reaches another site, the screen
     says so, with a switch.
   - Under it: `auto_identify` (an unknown checkpoint's type, by fingerprint), and the one restart of ComfyUI that
     applies a chosen attention, preview method or node pack.
   - Not under it: SMACLE Generate's "Get models from Civitai" card, which waits for a click since 1.9.0.
   - Not settled (read in the source by the coding assistant, 31 December): a LoRA SMACLE does not know is looked up
     by fingerprint when Generate shows it, and a slider LoRA's maker's notes are read once (with the Civitai token),
     both without a switch or a notice; on the main screen old list entries without a model number are looked up once
     per session (`_fill_model_ids`). By the line above these need either a line on the screen and a switch, or a click.
     The author decides.

## How to work here

- **No assumptions about other people's code.** A statement about Stability Matrix, ComfyUI, Vast.ai or Civitai
  names the file, line and commit (or the documentation page), and is checked by searching the source, not recalled.
  Add it to `docs/SOURCE_REFERENCES.md`. This project's assistant has been wrong before; eight corrections are listed
  there. The public Stability Matrix repository is not the build the author runs: say so. His development build was
  2.17.0-dev.3+812b9d8 until it updated itself on 13 November 2026; commit 812b9d8 is public (the merge of pull
  request #1368, 23 August 2026, in tag v2.17.0), but whether his build was exactly that commit is not known. Test
  builds from Stability Matrix's developers (B7, B12 to B14 in the brief) are not public; public `main` stood at
  3e85ca6 (23 November 2026) when last read.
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
- While the author tests, an assistant linked to his PC reads `terminal.txt` (next to the script, never the `.smacle`
  folder) itself right away, without being asked and without minding the cost in tokens (the author, 13 December 2026);
  it says in the report which lines it read.
- When a live test makes pictures, ask the author for a subject first, or take the picture he gives: then the rented GPU
  time also gives him something he wants (the author, 27 December 2026). The subject and prompt are not written down here
  (rule 5).
- Reproduce a bug with a test before fixing it, and run the test again after.
- **Before asking the author for a test** (22 December 2026): check first, in the code and in `terminal.txt`, that the
  test can prove what it is meant to prove (what is still queued, the order, which version is running can all hide the
  result), then give all the steps at once. On 22 December he was given several rounds of steps that could not prove the
  1.0.3 fix; rented GPU time and his patience are the cost.
- **Before moving to a new chat or session**, get what is finished pushed (8 December 2026: six unpushed commits were
  lost when the cloud workspace was replaced) and leave a handover file in the author's folder on his PC
  (`OVERDRACHT.md`, not in the repository).
- A test that needs a temporary setting (a launch argument such as `--preview-method none`,
  a tick box switched on or off for the test): when the test is done, remind the author to switch it back, and name
  it (the author, 29 November 2026: a `--preview-method none` from an earlier test stayed on and hid the live preview).
- Every change to the program (`smacle.py`, `smacle_pages.py`, `smacle_kobold.py`): new version (SemVer) in the
  `VERSION` constant, an entry in the changelog saying what was and was not tested, and for SMACLE a git tag
  `<version>` (no v, e.g. `0.48.0`) on the release commit (Stability Matrix installs and updates from tags). A change
  to documents or tests only gets no new version (as in the git history so far); a "Seen" line goes under the version
  it is about. File names stay fixed; no version in a file name (that was the rule until 0.47.1).
  The assistant's session cannot create tags (pushing a tag and the refs API are refused); the author makes them
  on GitHub under Releases, "Draft a new release", new tag `<version>` on `main`.
  The release form only offers `main` and a short list of recent commits as the target, so tag when a version is pushed,
  one version per push where you can. When several versions were pushed together (13 December 2026: 0.98.5 to 0.99.2,
  where the older commits were not offered), the coding assistant pushes a temporary branch `release-<version>` at each
  release commit (the commit that holds the version's code and its changelog entry), the author picks that branch as the
  target, and the branch is deleted once the release exists (the author, 13 December 2026).
  With every new tag the assistant gives the author release notes to paste into the release's description (English,
  short: New / Changed, the number of checks, a pointer to CHANGELOG.md); otherwise the release only shows the
  commit's first line (the author, 17 November 2026). Together with the release notes, without being asked, the
  assistant writes a short Discord post in English for the same release (the author, 25 December 2026).
- Checklist with every change (what `tests/test_docs.py` cannot judge):
  1. A "Seen" line in a changelog updates, in the same commit, the README's "What works" cell and CLAUDE.md's
     "Seen on a real instance".
  2. A new statement about someone else's code gets a row in `docs/SOURCE_REFERENCES.md` with its commit, and says
     whether it is the public repository or the author's (or the developers') build.
  3. What the author has to test: exact steps, and the temporary settings he must switch back afterwards, by name.
  4. Release notes and a Discord post with every tag (see above).
  5. Before every tag the author releases, a read-only read-through: the documents against each other, against the
     code and against the sources; before 1.0.0 a complete one.
- **The developers work without the author** (the author, 15 November 2026). Whatever is pushed must be usable by
  the Stability Matrix developers without asking him (they are invited to the repository; SMACLE is not made, endorsed
  or supported by their team): complete documents, no knowledge that lives only in a conversation. They are encouraged
  to change things; patches and minor versions are
  theirs to make, a new MAJOR version is the author's. SMACLE and Stability Matrix must stay independent: never
  require a matching release of the other; the launch contract (`docs/DEVELOPER_BRIEF.md`, "Package mode") is the
  only shared surface and does not change within a MAJOR version.
- Commit messages and pull requests: no `Claude-Session: <link>` line (the author, 15 November 2026: the link is
  useless to anyone but him). A `Co-Authored-By` line is fine.
- British English in code and documents. Texts in the screen are for people who are not programmers.
- Present larger changes before making them; the author decides.
- **Problems first** (the author, 25 December 2026): say what is wrong before what went well, with the file and line as
  evidence, and do not make it sound better than it is.
- **Pinky and Brain** (the author, 20 December 2026): for every feature, ask how two users see it. Pinky follows how it works
  and is scared by what goes wrong; Brain wants the advanced option or the missing information. Answer both: calm, plain and
  said where the user already looks for Pinky; the setting, the reason and the status inspectable for Brain, out of Pinky's
  way. Not enough that it works technically: a surprise (a Windows toast out of nowhere) scares Pinky and leaves Brain asking
  why. Reasoning in the room (`REVIEW_2026-12-18.md`, 13d to 14, not in the repository), not tried with a user.
- **The way of working since 10 December 2026** (the author's revised approach, for developers and assistants alike):
  open points are done one at a time and tested live on a real instance, without extra layers of process or large
  plan documents; what stays guarded is that the author and the assistant have *seen* it together (the three kinds of
  evidence above). With every new version, when more than one assistant works on the repository, the work is split by
  file, not by kind of work: **code** (the three program files, `tests/`, the `VERSION`
  constant, pushing) is written by a coding assistant, which reports what it changed, which tests went from red to
  green (with the numbers), what was simulated, read in the source or not checked, and for a statement about someone
  else's code the file, line and commit; the **documents** (`CHANGELOG.md`, `CHANGELOG_SM.md`, `README.md`, this
  file, `docs/`, the release notes) are written by the conversation assistant from that report, and it reads the
  code diff itself before it writes. The read-through before every tag (checklist point 5) is the conversation
  assistant's job; the author reads the release notes and the "Seen" lines he gave the evidence for. A change to
  documents only gets no new version.
- Shell commands sent to the instance: quote every name with `shlex.quote`; file names from websites, links and
  imported lists go through `_safe_filename`. `pkill -f` patterns must not match their own shell (`_not_self`).
- Settings are changed only through `changing_settings()` / `set_settings()` / `_change_models()` (lock, atomic write).
- Every command to the instance has a time limit (`run_remote` default `REMOTE_TIMEOUT`); a download is started
  detached and followed by polling.

## State on 31 December 2026

SMACLE 1.9.0 (1.9.0, 31 Dec: a wrong API key leaves the working one (A6), the Civitai card waits for a click,
"Your instances" above the set-up cards, not yet seen; 1.8.0, 31 Dec: the comparison page has settings of its own, seen in part the same day; 1.7.1, 31 Dec: every request to ComfyUI goes to its `/api` routes, seen in part the same day (see below);
1.7.0, 30 Dec: the KoboldCpp card lists the downloaded models on the instance and deletes the ones the user
chooses, not yet seen on a real instance; 1.6.0, 27 Dec: zoom and drag in the comparison's full-size view, "Show the names anyway" after Stop, seeds side by side with one prompt, and a fix for Generate's quality prompts that stood twice; 1.5.0, 27 Dec: on the comparison page the settings and CFG in steps are per type, a drop zone and one-time hints; 1.4.0, 27 Dec: the comparison page: blocks side by side or below each other, the full-size view beside the grid, a short tally, "You judge on", and fixes for the speed line, the ticker and Stop; 1.3.0, 27 Dec: the comparison has a page of its own with all checkpoints by type, CFG in steps, a dropped picture and the ticker; 1.2.0, 26 Dec: "Discord post" and, with `smacle-tnet.bat`, "Tweakers post" under the shown image in
Generate, a text to copy; 1.1.4, 26 Dec: five fixes: images removed from the instance only after a content check, token files also removed on connect, Stop and closing, "deleted" only after a count, installations count as activity for the automatic stop, Stop in Generate only for its own job; 1.1.3, 25 Dec: eight small fixes, among them the KoboldCpp story file and tunnel after a failed start, "Stop KoboldCpp" to the chosen instance, and one log line instead of hundreds for images that cannot be fetched; 1.1.2, 25 Dec: the automatic stop gives an instance on which ComfyUI has not answered yet at least 30 minutes, A2's starting case; 1.1.1, 25 Dec: a network or full path, from a web request or a file name from the instance, is refused before anything on this PC is looked at; 1.1.0, 25 Dec: Replace, "Skip this version" and "Skip all" beside "Add newer version", a Type filter for the model list, "Visit this link" on the KoboldCpp card; 1.0.3, 21 Dec: the token files no longer stay on the instance after a second Download click with only tokenless downloads, A1; 1.0.2, 20 Dec: names from outside lose invisible direction and zero-width characters in `_safe_filename`; 1.0.1, 20 Dec: the author's Vast.ai referral link beside the Ko-fi link, rule 8's exception; 1.0.0 was the author's decision of 18 December 2026; the stand-in is no longer shipped, see the top). What is in, by part; what each version did and how it was tested
is in `CHANGELOG.md` and `CHANGELOG_SM.md`. The longer account that stood here until 6 December 2026 (the open
puzzles in full, decisions with their dates, the parked ideas as first written) is kept word for word in
`docs/DEVELOPER_BRIEF.md`, "History".

- **Instance and connection.** One kind of instance (Vast.ai's ComfyUI template). One lasting SSH connection per
  instance for all commands (0.68.0); tunnels, bringing images home and the token hand-over stay short connections of
  their own. Every tunnel on 127.0.0.1 only, the known-hosts path in quotes; on Linux and macOS `~/.smacle` and its
  secret files for their owner only. Automatic stop after idle minutes (since 1.1.2 at least 30 while ComfyUI has not answered yet, and the clock starts at its first answer; since 1.1.4 an installation SMACLE runs counts as activity, for at most 30 minutes; only while SMACLE's own screen is running: `auto_stop_loop` starts in the screen server, not in package mode; read in the code on 20 Dec, not run). RES4LYF and
  ComfyUI-GGUF are opt-ins, each pinned to one commit, with a "Look for a newer" button; moving a pin is a deliberate
  change, tried on a real instance first. A choice of attention, applied when SMACLE starts ComfyUI; on a new
  instance, whose service reads its `.env` before SMACLE's line is there, ComfyUI is restarted once when it first
  answers without the chosen flag and is idle (0.96.2, `settle_attention`; since 0.98.1 it also checks the launcher's
  preview method in package mode, one restart for both, and package mode restarts for any node pack that was installed
  or moved: one word `NODESCHANGED` from the prepare script). Not yet seen on a real instance.
- **Models.** A model with a newer version can be added next to the old one or take its place (**Replace**, 1.1.0: a dialog
  first; a tick box, off each time, to delete the old file, only after the new one is completely on an instance, there only;
  an entry that looks like an extra file such as a VAE is refused). **Skip this version** hides one version for one entry,
  and the next one above the entry's own in Civitai's order shows instead; "Skip all" (with their number) hides that whole
  row in one click; "Show again" takes it back. "Newer" means listed above the entry's own by Civitai, so another kind of
  the same model can show as newer (seen with NoobAI's V-Pred versions on an Epsilon-pred entry). A **Type** filter sits next to Show and From.
  The model list lives on this PC: sets (one default set, ticked by itself on a new instance), a search
  box, Show and From filters, a label for where each model comes from, CLIP Vision as a type. Downloads go in parts
  and fall back to one go when a server ignores parts; the log notes when a part stops and is picked up again.
  Before a Civitai download its SHA256 is compared with what is on the instance (0.72.0): the same file is not
  downloaded again (under another name: a link), another file under the same name is refused with a message;
  without a SHA256 the file name decides. An opt-in fingerprint check after a download removes a damaged file.
  Checkpoints SMACLE does not know are looked up at Civitai by fingerprint, once per file, without the Civitai token
  first (on by default, with a one-time notice and a switch; the author finds the privacy cost negligible). The
  Civitai search on civitai.red also finds models Civitai marks as NSFW (pictures blurred). Maker's notes show the
  block for the chosen version's base model; they stay a read-only aid with the model page as the fallback (the
  author, 17 Nov: no more rules for edge cases), and "Use these settings" uses only Civitai's data of the example
  images, never the maker's free text.
- **SMACLE Generate.** Text to image with LoRAs, embeddings, an upscale model, hires fix (off, 1 or 2 passes), and a
  Scale x1 to x2. Images go "Straight to this PC" (SMACLE aims to save nothing on the instance, since 0.98.4 said so in the screen and the log) or "Via the instance" (removed
  there right away). Settings from an image (PNG: the workflow inside, then `parameters-json`, then A1111
  `parameters`); the image's own seed, read on this PC only; a fingerprint or Civitai version is matched only against
  the model list and the fingerprints already on this PC, never online; a model not on the instance is named, not
  looked for. SMACLE's images carry `parameters` so Inference can open them; with the tick box off an image carries no
  text. A tick box keeps the prompt out of the settings file. Generate removes its own finished jobs from ComfyUI's
  job history. An opt-in tick (0.99.0, off by default) fills the advised quality prompts of the base model into the prompt
  boxes when it is ticked on and when the model type changes (`QUALITY_PROMPTS`; a sub-tick puts them before the user's own
  text with an empty line, and with it off a box that has own text is left alone and the status line says why; own text is
  never lost; since 0.99.2 a model that advises nothing, or has no entry, takes SMACLE's own recognised block of the model
  before out of the box, never the user's text). An all-in-one file (`AIO_PATTERN`) gets no suggested text encoder or VAE.
  The live preview is calm by default (rule 10). Per finished image the log has a speed line (it/s per
  sampling pass, GPU, size, sampler, attention, models; since 0.96.3 also encoder type, VAE, how many LoRAs, upscaler,
  Scale and hires, from a fixed list of settings, `SPEED_KEYS`; never the prompt), and "last image" counts the whole job.
- **Posts about an image** (1.2.0, in Generate). "Discord post" (Markdown, parts of at most 2000 characters) and, only
  when started with `smacle-tnet.bat` (`-tnet`), "Tweakers post" (the forum's RML codes) under the shown image. SMACLE
  sends nothing; the user copies the text and adds the image. The prompt only with the tick (rule 5's exception).
  Names and links come from the model list and what this PC already identified, never from an online lookup; a link is
  rebuilt by `post_link`, only a Civitai model page or a Hugging Face repository, never a stored address (rule 1).
  Settings come from the job in memory (last 200), else from the workflow inside the PNG. Both posts are seen (below).
  Known, not fixed (the author, 28 December: not needed): Tweakers' visual editor cannot convert `[norml]`, which the
  Tweakers post puts around a prompt (seen 27 December); in the source view ("broncode") the text stands as written.
- **Compare (XYZ)** (set-up and results on `/compare` since 1.3.0; Generate has a button and a progress line).
  Checkpoints (listed by base type, no limit of their own), text encoders (up to 6) or both crossed (up to 4 x 4,
  "C2" = checkpoint C with encoder 2; checkpoints of one type when one needs its own encoder); up to 6 prompts (the
  screen's, ten shipped test prompts in `COMPARE_TESTS`, own ones), up to 4 seeds, CFG in steps (at most 10 values,
  rows of the grid), at most 200 images (`COMPARE_MAX_IMAGES`; above 64 the page asks again). A comparison is columns
  times row axes (`_compare_axes`, `_compare_job`): a new axis is one more entry there. `_compare_plan` works out what
  will be made; the page shows it before Start and `ui_gen_compare` runs it again to send. SMACLE looks up each
  checkpoint's type itself, so a type's encoder and VAE only reach that type; a missing part gives N/A, the rest runs.
  Without settings in the request (mode "best"): saved for the model, else for the type, else `BASE_PRESETS`, else the
  page's. Quality tags per type stand in visible boxes, empty until ticked (rule 5: only what is in the boxes is added).
  Stop removes only that comparison's jobs.
  **Since 1.8.0** (the author, 31 Dec: Generate is the engine, not the source; seen in part the same day, see below) the page has its own size,
  Scale, seed, LoRAs, upscaler, hires fix and, for text encoders, checkpoint, encoder type, VAE and sampler settings,
  kept in the settings file under `compare_page` (`COMPARE_KEEPS`, each field checked, never a prompt; the seed as text).
  Nothing follows a Generate tab after the page has loaded; "Copy Generate's settings and prompts" takes it over on a
  click, and the prompt boxes are filled once at load. Where images go and what is inside stays Generate's
  (`COMPARE_ENGINE`). A saved size within 10% of the page's pixels (`COMPARE_SAME_PIXELS`) leaves the page's size alone;
  each type block says the size sent (`_type_sizes`).
  A PNG dropped on the page fills prompts, settings and LoRAs, never checkpoint, text encoder or VAE
  (`gen-compare-import`). A picture of a still blind comparison gives only what its row shares
  (`_hidden_picture`, `_compare_shared`). The ticker is a copy of Generate's (`tests/test_xyz.py` keeps the copies
  the same). Seen in part on 27 Dec (see below).
  Blind by default; a pick per row, tallied (per
  checkpoint and per encoder when crossed); names can be hidden again. A full-size view with keys (arrows, Shift,
  Ctrl, F to pick); a click puts a numbered open ring (a "mark"; crosses until 0.95.0, which covered the flaw) around
  what is off, several per image, the cursor then in a field for an optional word why; the reasons stand under the
  image; a click on a ring selects it, Delete removes it. A "Without a mark" count per model. "Save as one image"
  makes a neutral sheet (no names, picks or settings); "Save with my picks and marks" draws your judgement on it, with
  the reasons under each image, on your click. In the code a mark is still a "flaw" (`ui_gen_compare_flaw`). Each
  test prompt has the frame it was written for (`COMPARE_TEST_FRAME`, standing or lying); a warning when it does not
  fit the size, and an opt-in "own frame" that swaps width and height for those tests (0.96.0; the note's "the other
  prompts at ..." only when there are others since 0.96.1). Since 0.97.0 the tips and the ready-made prompts follow the
  base model (Illustrious, Anima, Pony, NoobAI, Krea 2, MOSS Image; "Tips for:" at the top, offering the bases of the
  ticked checkpoints (else those on the instance), by default the screen's model, "Other / not sure" gives a neutral block): Anima's head on the test prompts is swapped for
  the chosen model's prefix or left off (`COMPARE_TEST_PREFIX`, `COMPARE_TIPS`), and Generate's starting settings
  have entries for the same six; each says what is from the model's card and what is the community's. Seen in part on 13 Dec (see below).
  **Since 1.5.0** (seen in part on 27 Dec, see below; the author's idea of 27 Dec) each type block holds sampler, scheduler, steps,
  CFG, CLIP skip and its own CFG in steps; this takes the place of the two modes and of the one CFG range above for
  checkpoint comparisons (text encoders and crossed keep one range). What the boxes show is what is sent
  (`_group_settings`); only two things go before them, each with a tick: a checkpoint's own saved settings and SMACLE's
  turbo starting settings. An untouched box follows its source, an edited one stays; a drop changes no box by itself
  ("Give every type ... settings" does). "Save for this type" writes to the store of Generate's custom settings
  (`preset-save` with `merge`, a saved size stays). Rows carry only the step number; CFG values are sent to the page once
  the names are shown; places without an image are listed in `empty`. While names are hidden the ticker gets a percentage
  only (`/api/gen/compare-ticker`). Unequal step counts are not fully blind, and the page says so. No LoRA per type yet.
  Per type "Send the negative prompt" (on; off = empty negative, card wording in `NEGATIVE_SAYS`, CFG 1 note from
  `_negative_unused`, SOURCE_REFERENCES 121).
  Since 1.4.0 (seen in part on 27 Dec, see below): blocks side by side or below each other (kept in localStorage),
  the full-size view beside the grid from 1400 px (`BESIDE`) with a position map, a short tally table (one line while
  picking), "You judge on" (`COMPARE_MAX_JUDGE`, memory only), an image at most 76% of the window high, names put in as
  text only. The speed line counts progress from SMACLE's own KSampler nodes only, as ComfyUI sends the same message for
  an upscale model's tiles (SOURCE_REFERENCES 120).
- **Zoom in the comparison's full-size view** (1.6.0, seen in part on 27 Dec, see below): 1x to 4x by slider, wheel, `[` `]`, `0` for the whole
  image; drag to move; a drag of more than 4 px places no mark; zoom and spot stay with the arrow keys; an image
  clicked in the grid or the map starts whole (`openAt`'s `keep`; `zoomRect`, `zoomSpot`, `lbView`, `lbZoomEvents`).
  Seeds are blocks with one prompt too (`blocksOf`), so "Side by side" shows them next to each other; `rowWord` then says
  "block". "Show the names anyway" (`revealAnyway`) shows only when a blind comparison was
  stopped or ended early with rows still to pick; the lock on "Show which is which" stays otherwise (0.88.4).
  Known limits of the quality prompts after 1.6.0: a block of another model that was not filled in this session stays
  when a model advises its own block; weighted tags such as `(masterpiece:1.2)` are not recognised.
- **Custom checkpoint settings** (in Generate; built 13 Dec, versioned in 1.0.0). A click on Save keeps sampler, scheduler,
  steps, CFG, CLIP skip, width and height per model type and per model on this PC; a click on Apply fills them in; a change
  of model only updates the card's line ("we change nothing, we notify"). The buttons say what they forget ("Forget (this
  model)"). A Scale that is not x1.00 is said plainly under the size and in the Model card, with the real size; the warning
  about repeated figures starts at x1.5; nothing is reset when the model changes (1.0.0). Seen only in the assistant's own
  browser-pane test on 13 Dec; of the 1.0.0 wordings the Scale warning, the status line and the Forget buttons are seen on the screen (25 Dec, the
  author's screenshots).
- **KoboldCpp** (1.0.0, `smacle_kobold.py`; from the author's side track of 14 to 18 Dec, tried by him in a separate copy).
  A card in the main screen ("KoboldCpp: chat with a language model"): an instance, a model (four in `PRESETS` or a direct
  https link to one .gguf, remembered on this PC), a context size, an optional story file, Start and Stop. On the instance
  everything is in `/workspace/kobold`; KoboldCpp listens on 127.0.0.1:5001 with `--host 127.0.0.1 --quiet --skiplauncher`
  (never `--remotetunnel`, never `--savedatafile`); the PC reaches KoboldAI Lite through a tunnel of its own (127.0.0.1:5001
  on both sides). The program is pinned to release 1.126.2 with its size and SHA256 (`KOBOLD_VERSION`, `KOBOLD_BIN_SIZE`,
  `KOBOLD_BIN_SHA256`) and checked on the instance after the download, else deleted and nothing started (SOURCE_REFERENCES
  104); moving it is a deliberate change, tried on a real instance first. The story file (`--preloadstory`, SOURCE_REFERENCES
  105): a Lite save, 2 MB at most, checked on this PC, put on the instance over the lasting SSH connection (never on a command
  line), owner only, removed as soon as KoboldCpp answers; only its path is kept here, and what is left on the instance is a
  mark with its SHA256, no text. The automatic stop also asks KoboldCpp (SOURCE_REFERENCES 106). The prompt and the card
  are the user's: only names and sizes in messages and logs, rule 5. Tokens are not used for its downloads. In Generate, on a
  window at least 1700 px wide, KoboldAI Lite shows in a column on the right. Not seen in 1.0.0's build, see below.
  Since 1.7.0 "Show downloaded models" (`kobold-models`, on a click) and "Delete on instance" (`kobold-delete`, after a
  confirm): only names a download could have given a file (`_model_name_ok`), never a path; the in-use and download
  check, the delete and the look after it are one command (`delete_cmd`); "Deleted" only on the instance's answer.
- **Logs and console.** A logs page (Advanced card in the main screen) with every log on one page. In a launcher's
  console every line is marked `>> [SMACLE]` or `<< [instance]`. Once ComfyUI answers after a (re)start, one line
  with what `/system_stats` says (version, attention and preview flags, GPU) and SMACLE's version with the first 8 hex
  digits of the SHA256 of its file, of `smacle_pages.py` (0.98.3) and of `smacle_kobold.py` (1.0.0, "kobold missing" without it):
  "(file XXXXXXXX, pages YYYYYYYY, kobold ZZZZZZZZ)" (0.96.3, `comfy_up_report`, `OWN_FILE_HASH`, `PAGES_FILE_HASH`,
  `KOBOLD_FILE_HASH`); only logged.
- **No stand-in** (0.98.0): `smacle_sm` (last version 0.16.1) is removed; what it did is described in the brief
  ("SMACLE for Stability Matrix", now history). `run_package`'s `before_ready` hook, only used by it, was removed in 0.98.5 (the author, 13 Dec). An old `--smacle-no-mirror` left in Stability Matrix's Extra Launch
  Arguments is only listed in the console as an unused launch option (read in `unused_launch_options`, not run).

**Seen on a real instance** (a summary; the source is the entry of each version in `CHANGELOG.md` and
`CHANGELOG_SM.md`, and what was seen of Stability Matrix itself is in the brief's B items). Until 0.64.0 most
features were first verified on the Stability Matrix image (last on 10 Nov); that route is gone, and what counts now is Vast.ai's template. Verified there (11 and 15 Nov 2026): kind
detected, tunnel, downloads into ComfyUI's folders, Generate (Anima + text encoder), live preview, "Straight to this
PC" and "Via the instance", both with ComfyUI's own output folder empty afterwards. 21 Nov: package mode through the
stand-in, since removed (preview restart, Anima links, the mirror finding the template's custom nodes, the ready line, the live
log), delete on instance, the Show filter, a large download with percentage and speed. 5 and 6 Dec, by the author:
the Civitai search fix (0.89.5), the full-size view on the comparison's screen (0.89.4), the crossed comparison
(0.90.0), the speed line (0.91.0), "last image" (0.92.3), crosses on the spot (0.93.0), and 0.94.0's word per cross,
"Without a cross" and the sheet saved with picks and crosses. 8 Dec: 0.95.0's numbered rings and 0.96.0's test
prompts in their own frame. 9 Dec: 0.96.1's frame note (other prompts named only when there are any), and an
Illustrious checkpoint in Generate (0.96.1, its Civitai fingerprint recognised; hires fix, "Upscale with" and its
maker's notes block seen later, the author, told 25 Dec; date and version not recorded). 10 Dec: 0.96.3's line once ComfyUI is up (ComfyUI's version and GPU matched its own
log, the file part matched smacle.py on his PC) and the speed line's encoder type and VAE (the assistant read his
screenshot and `terminal.txt`), later its "upscaled with" and hires fields with the hires pass's speed. 7 Dec: images made in Inference (the author) brought home from Vast.ai's template and
removed there ("Brought ... home ... removed them there" in his log). 8 Dec, in the developers' test build: the text
encoder stand-ins listed in Inference; without stand-ins (`--smacle-no-mirror`) Inference still lists the instance's
text encoders and upscaler, not its VAE (brief B7).
13 Dec, by the author (screenshots; the assistant read his `terminal.txt`): SMACLE 0.98.5 running there, the "is up:" line
with "(file d6b3500b, pages bde192c5)", the "aims to" texts of 0.98.4 (the card under "Straight to this PC", the line under
the prompt, the log line per batch; the note on "Got an image you did not want?" followed later on 13 Dec in a screenshot, with 0.99.2 running), the speed line's Scale (0.96.3),
and 0.97.0's "Tips for:" in Compare for Illustrious and "Other / not sure" (following the model on the screen, test
prompts with and without the quality head) and the starting settings listed for Illustrious, NoobAI, Pony and MOSS
Image (a Z-Image file got the neutral block and its maker's notes); seven Civitai downloads matched their fingerprint,
and a Hugging Face Illustrious file was identified by its fingerprint. 13 Dec, later, by the author on a screen recording with 0.99.1
running (the assistant read the video and `terminal.txt`): 0.99.0's two ticks, the line with the advice and its source, and the fill-in at
a change of checkpoint for Illustrious, NoobAI, MOSS Image and Pony (no stacking when going back; the messages, also why a box with the
user's own text was left alone; the calm note for a Z-Image all-in-one file); not the fill-in at the moment of ticking on, Anima, Krea 2. 13 Dec, later, by the assistant in the desktop app's browser pane on the real screen (the author allowed it; page-level clicks from a script, not real mouse input; jobs ran on the instance): the fill-in at the moment of ticking on, no stacking on off and on, the sub-tick-off messages, and after a finished job the image from `/api/gen/image` with magnifier cursor and tooltip, still so four seconds later, a click opening the full-size view (four jobs). 13 Dec, the author's word after testing 0.99.1: "enlarging works now"
(0.99.1's late-preview fix; no recording, the race itself not shown to be gone, only that it did not come back). 13 Dec, later still, by the author (a screen recording and a screenshot, SMACLE 0.99.2 running; the assistant read the frames and `terminal.txt`): 0.99.0's fill-in at a change of checkpoint for Anima (from the Illustrious Realism file to Diving-Anima; Animalka_v51 in the screenshot), the block ahead of his own text; not Krea 2. 13 Dec, later still, by the author: package mode started by hand on a real instance (a small `.bat` on his PC that runs `python smacle.py --port 8200`, not a launcher; the assistant read his `terminal.txt` and a screenshot): the start line, every SMACLE line marked, the tunnel on the given port, the ready line after the "is up:" line, the cost line, and after Ctrl+C "Tunnel closed ... ComfyUI keeps running on the instance" with the port refusing connections afterwards (not seen: a real launcher, Inference connecting, SMACLE's own exit code, that ComfyUI really kept running).
18 Dec, the author's side track (his status note of 18 Dec, which the assistant read; the assistant did not see it run, and it was the side track's copy of the code, not 1.0.0's build): KoboldCpp with Gemma-4 E4B Q8 (about 9 GB) on an RTX 3090 next to ComfyUI (VRAM about 11.4 of 24 GB in use), a character card and the Lite settings he likes (chat mode, context 8192); his start line in the log showed quiet, host 127.0.0.1, no remote tunnel, no save file, and the log held only time and token lines, no prompt or card text. Strong: small ideas turned into a prompt; weak: scenes with several figures each in their own pose, and "make it more detailed" gives nearly the same prompt back.
22 Dec, by the author with 1.0.3 (screenshots of a terminal on the instance; the assistant read `terminal.txt`): the token
files in `/root/.smacle/` during downloads, and the folder empty after a second Download click while a Civitai download ran
with nothing behind it (the case 1.0.3 fixes; the click itself is not in the log).
25 Dec, by the author with 1.1.0 on an RTX PRO 4000 (the assistant read `terminal.txt` and looked at the screen): "Check
for updates" on his own list (111 Civitai models, 16 newer), the update line with the new version's base model, the Type
filter's choices, KoboldCpp ready with its tunnel on that card, and the "another base model" warning (his screenshot).
Later that day, with the real Civitai (his screenshots): "Skip this version" on a NoobAI-XL Epsilon-pred entry, which
showed the V-Pred versions one by one, with the "Skipped:" line. Then "Skip all" (his word that it works; his
screenshots show the shortened "Skipped: ... and 3 more" line on a Wan 2.2 LoRA entry).
25 Dec, by the author with 1.1.2 on an RTX 5080 (his screenshots; the assistant read `terminal.txt`): Replace with the
delete tick on a small LoRA (the dialog with its "another base model" warning and set names, the new entry, the download,
and the log line that the old file was deleted). Also "Show again" on his skipped versions (his word; the assistant
saw the list afterwards without "Skipped:" lines).
25 Dec, 1.1.1 on an RTX PRO 4000 (the assistant read `terminal.txt`): the "is up:" line with the released file
(3b13b509), KoboldCpp ready, seven Generate jobs with images straight to this PC. Not in that log: an image from
ComfyUI's own screen coming home. The refusal of a network path was not tried on Windows.
Models tried (the author, 22 Nov): mostly Anima models. Since then, by the author: an Illustrious checkpoint in
Generate (9 Dec, 0.96.1, above; Illustrious XL 1.0 on 13 Dec; a Z-Image Turbo all-in-one file ran on 13 Dec, read in the
log only); and on 10 Dec, SMACLE version not recorded, MOSS-Image in Generate ("works as it
should") with MOSS Image_2.5D_sft_pruned_int8_mix, text encoder qwen3.5_9b_int8_convrot and VAE flux2-vae, with
"Encoder type" set to moss, not cosmos as for Anima (Generate offers the types ComfyUI's own CLIPLoader lists on the
instance, `te_types`). Other image models are expected to work but were not checked model by model; say so in
reports.

Read by the assistant in `terminal.txt` on 25 Dec (the lines carry no date): with 1.0.3 and later, KoboldCpp's pinned
download finishing and KoboldCpp ready (which in the code means the SHA256 check passed), Start and Stop; with 1.0.3,
"ComfyUI restarted" followed by a new "is up:" line; and speed lines that name the number of LoRAs (0.96.3).
25 Dec, by the assistant on the author's screen with his permission (SMACLE 1.1.2 on an RTX 5080): the Type filter in use,
"Check for updates", the number on "Skip all" and "Skip all" itself, and a story file of 1.9 MB that KoboldAI Lite showed
to its last line. The chat
column beside Generate with that text in it: the author, his own browser, wide window (his screenshot).

25 Dec, later, by the assistant on the author's screen with his permission (SMACLE 1.1.3 on an RTX 5080, Windows): the
"is up:" line with the released files; Generate in an emulated window of 940 x 700 scrolls to the bottom; "Saved for
this model." goes away at a change of checkpoint; a PromptGacha link ending in `?download=true` accepted without a
second saved entry, downloaded, KoboldCpp ready and stopped.

26 Dec, by the author (his screenshot of Civitai's upload page; SMACLE 1.1.3 or 1.1.4, not recorded which): for an image
from SMACLE Generate with a MOSS checkpoint, Civitai listed the checkpoint under Resources by itself, with the prompt,
guidance, steps, sampler and seed (the author confirmed both). No LoRA in that list. Read by the assistant in
`terminal.txt` the same day: SMACLE 1.1.4 up with the released files and Generate jobs running; none of its five fixes
was tried then.

26 Dec, later, by the author with 1.2.0 on an RTX 5080, Windows (his screenshot; the assistant read `terminal.txt`):
started with `smacle-tnet.bat`, the "is up:" line with the released files; a Discord post with the prompt ticked,
pasted into the real Discord, showed the checkpoint and its link, the settings, text encoder, VAE and the prompt. The
Tweakers post of the same image, posted on the forum, showed as meant (bold, link, list, quote).

26 Dec, later still, by the assistant with the author's permission (SMACLE 1.2.0 on an RTX 5080, Windows), three of 1.1.4's
fixes: a test picture with the same name and size as one already on the PC and other content came home as "(3)" and was
removed from the instance only then; "Delete images on instance" took 19 temporary files to 0 and said "deleted";
and Stop in Generate left a job sent straight to ComfyUI alone, both when that job was running and when it was waiting
behind Generate's (clicks made by a script on the page).

27 Dec, by the assistant with the author's permission (first build of 1.3.0, RTX 3080 Ti, Windows): one prompt through
all 15 checkpoints (14 Anima, 1 Illustrious), "Same for all", blind; the parts per group right, no errors and no prompt
in `terminal.txt`; the Illustrious image a flat grey with gradient_estimation / bong_tangent (cause not established).
27 Dec, later, the same way, with the final build of 1.3.0: a dropped picture (a drop made by a script with the
picture's workflow text, not from Explorer; both prompts identical by SHA256, settings, seed and upscaler taken) and
"Take Generate's prompts and settings again"; CFG 4, 4.5 and 5 over 3 checkpoints with "Each with its own settings";
Stop at 7 of 9 (2 jobs removed); the ticker; the Illustrious image normal with its own starting settings.

27 Dec, with 1.4.0, the same way (1920 x 1080 in the browser pane): 2 checkpoints x 2 encoders, upscaled: blocks side by
side and below, the full-size view beside the grid with keys, "You judge on", the tally, no "hires pass" in the speed
lines, a fresh ticker at the start, "not made" after Stop.

27 Dec, later, with 1.5.0, the same way (the author gave the picture used as subject): a scripted drop, the settings per
type in a blind run of Anima and Illustrious checkpoints, CFG in steps for Anima only (blind, and with names shown), and
the negative prompt switched off for one type ("What was sent" agrees).

27 Dec, later, with 1.6.0 (RTX 3080 Ti, built-in browser and the author's own): by the author, zooming with his mouse works
as it should and the arrow keys keep the zoom; by the assistant, "Show the names anyway" appears after Stop (a scripted drop,
"safe" added to the prompt on his request). Later that evening: the author clicked "Show the names anyway" (names and
tally appeared), and the assistant saw the seeds side by side (images under 100 px wide with 4 seeds and 3 checkpoints at
1920 px, as each block repeats the label column; not changed, the author has not decided).

31 Dec, with 1.7.1 (RTX PRO 4500 Blackwell, ComfyUI 0.46.0; by the author and by the assistant; the assistant read
`terminal.txt`): the "is up:" line with the released files, Generate straight to this PC (one with a hires pass), one image
via the instance ("not found" there afterwards), Stop on a batch of six (ComfyUI's queue empty), KoboldCpp ready, and 1.7.0's
"Show downloaded models" (one file, marked in use). Later that day, by the assistant with the author's permission: the
automatic stop (on at 720 minutes for the test, off again) counted the instance as idle with ComfyUI answering, not as idle
while images were being made, and started the idle time again at 0 afterwards.

31 Dec, with 1.8.0, the same day: by the author, a KoboldCpp model deleted from the instance after Stop (1.7.0; the
assistant read `terminal.txt`); by the assistant with the author's permission, a size changed in Generate leaving the
comparison page alone, the copy button with and without an open Generate tab (without one it gives what SMACLE remembers,
which is saved at a Generate, not at typing), and a blind run of 4 Anima checkpoints x 2 seeds at 832 x 1216.

31 Dec, with 1.9.0, later the same day, by the assistant with the author's permission (Windows; it read `terminal.txt`):
"Your instances" above Set-up, the new words at the look-up switch, the Civitai card in Generate waiting with its
explanation, and 20 results after one click on Search.

**Not yet seen on a real instance:** of 1.9.0 a wrong or missing API key, "My favourites" and Go on the card, the look-up
notice; of 1.8.0 a saved size, LoRAs, upscaler or hires fix on the comparison page, the
text encoder comparisons, the "Give every type" buttons and a dropped picture; of 1.7.1 an actual automatic stop, "Restart ComfyUI", an attention restart, package mode and ComfyUI 0.50.0 or newer; of 1.7.0 a refused delete of a KoboldCpp model; of 1.6.0 the zoom reset on clicking another image (the quality prompt fix was seen by the author on his PC on 27 Dec); of 1.5.0 Save for this type, a saved size, the turbo tick, the CFG 1 note, the LoRA
warning, the drop zone lighting up and a picture dragged in from Explorer; of 1.4.0 the saved sheet, a window narrower than 1400 px, the blocks per prompt;
of 1.3.0 the text encoder comparisons, a picture dragged in from Explorer, a
dropped picture of a blind comparison, the ticker's percentage during a blind "Each with its own settings" run; of 1.2.0 a post with LoRAs or other extras, a post in parts, the refusal for a blind comparison, the new sentence on the screen; 1.1.4 (the token clean-up, the installation that counts as activity, Stop against a job from Inference itself, a copy that fails the check, the "still there" message); 1.1.3 (the clean-up and closed tunnel after a failed KoboldCpp start, Stop with two instances, the refused instance number, the one log line for unfetchable images); 1.1.2 (the automatic stop's longer patience and its new log line and texts); 1.1.0 (the hover list of skipped versions; "Keep the old file" after a Replace, a refusal, and how long the look before the delete
takes on the instance; "Visit this link"); 1.0.0's KoboldCpp build (whether Lite takes sampler settings out of a story file or accepts a loose card, that the file is gone once KoboldCpp answers, the card in a real browser, the automatic stop with KoboldCpp); 0.99.0 in part (the opt-in quality prompts and the all-in-one note are seen, see above; not yet seen: Krea 2 (Anima was seen later on 13 Dec, see above); the fill-in at the moment of ticking on is seen in the assistant's own browser-pane test, page-level events only); 0.98.5's refusal of an odd image path (tested with a local handler only; package mode without the hook is seen, started by hand, on 13 Dec); how the author starts SMACLE on Windows (`smacle.bat`, read not run; 0.98.3's "is up:" line with its "pages" part is seen); 0.98.1's restarts (a GGUF switch with ComfyUI running; the preview flag on a new
instance with attention on "auto"); 0.97.0 for Anima and Krea 2, the other bases in "Tips for:", NoobAI, Pony and MOSS Image settings applied (listed, seen), and whether Generate can choose a model that sits only in `diffusion_models/` (read in the
code: it probably cannot); 0.96.2's one restart for the attention on a new instance (on 10 Dec ComfyUI went from
pytorch to sage after RES4LYF and ComfyUI-GGUF were installed, with no log line about an attention restart, so the
cause was not established); the upscaler stand-in (0.9.1) listed with the mirror on; package mode started by a real launcher (seen started by hand on 13 Dec, and through the stand-in, removed in 0.98.0).

## Open puzzles

- **SSH time-outs (10 to 21 Nov, four hosts): not seen since 0.68.0.** The author's `terminal.txt` holds 88 starts
  of SMACLE from 22 Nov (the first with 0.68.0, the lasting SSH connection) to 6 Dec, and every SSH time-out in it is
  from 20 or 21 Nov (checked on 6 Dec). The cause was never proven. If it comes back: the log shows how long a login
  took, and after a time-out one `ssh -v` look logs where it hung (0.67.0); Vast.ai's other SSH route (its proxy,
  `ssh_host` / `ssh_port`) was never tried. The full account is in the History.
- **Wan 2.2 image-to-video from Inference (29 Nov) failed.** Stability Matrix names the uploaded input image
  `Inference\<name>` (a Windows path) that ComfyUI on Linux cannot find (docs/DEVELOPER_BRIEF.md B12); seen fixed
  on 7 and 8 Dec in a test build from the developers (inpaint and Wan 2.2); released as fixed in SM 2.17.1 by its
  CHANGELOG (SOURCE_REFERENCES 122), as are B3 and B14, none of it tried with the released version. The input images left
  on the instance are B13 (seen on 8 Dec), to be decided with the developers. The author waits for the developers (B7,
  B12, B13 and the question under B7) before going on with SMACLE's side of these.
- **Anima checkpoints and Inference's workflow choice** (22 Nov): an Anima checkpoint SMACLE did not know got
  Inference's plain workflow ("clip input is invalid: None"). Parked by the author until Stability Matrix's next
  version; re-test with that first. The explanation for the developers is in the brief (B4).
- **What refreshes Stability Matrix's model index after a generation** was not traced. The same question for a
  package's Stop and Launch is in the brief ("To trace ... when does Inference refresh its model lists?", partly
  answered on 8 Dec).

## Before a public release

Done (0.64.0 to 0.82.2; see the History): downloads that ride out a moment without an answer, the Stability Matrix
image route removed, one lasting SSH connection, two security read-throughs with automated checks
(`tests/test_security.py`), the five points of an outside review. Still to do:
- Work for other base models as well as for Anima: 0.97.0 has tips, starting settings and test-prompt heads for six
  (Illustrious, Anima, Pony, NoobAI, Krea 2, MOSS Image), seen in part on a real instance (13 Dec); SDXL 1.0, SD 1.5, Z-Image,
  Flux and Qwen show a neutral block (`tests/test_bases.py` lists them). The rest is for the community to report.
- Dropped as a condition (the author, 13 December 2026): the whole of GETTING_STARTED once on a clean Windows PC. The repository is public, and feedback from first users weighs more. It is still a known gap: GETTING_STARTED was never followed end to end on a clean Windows PC, so say so when asked. Seen on 13 December 2026, by the author in Windows Sandbox (a clean Windows; screenshots, the assistant did not run it): steps 1 and 2 up to the screen opening (Python from python.org's classic installer with the PATH tick, the 0.99.2 source zip, `smacle.bat`, the disclaimer window); OpenSSH Client needed no action there. Not seen: steps 3 to 5 (renting, tunnel, a first image), and which Windows version the sandbox ran.
- The repository went public with 0.98.x (the author, 12 Dec 2026); 1.0.0 followed on 18 Dec 2026, his decision, with KoboldCpp and everything that waited. It does not close the open puzzles above.

## Standing notes

- An easter egg (0.70.0, the author's wish): `smacle.bat -tekk` opens a snake game (`TEKK_PAGE`, route `/tekk`).
  Keep it calm (rule 10) and keep it.
- Temporary, to be removed by the developers or an assistant when Stability Matrix asks per job for a preview:
  package mode's `.env` line for the live preview on Vast.ai's image (0.55.0; `docs/DEVELOPER_BRIEF.md`, "Package mode").
- Some techniques have to happen on the rented machine itself (an image must be there to work on); for those, "as few
  copies as possible, nothing left behind" means: put it there for the job, remove it after (the author, 19 Nov: with
  Stability Matrix too).
- Removing leftover token files when SMACLE connects to an instance (the author's idea of 22 December) is built in 1.1.4,
  as part of rule 1; the assistant named this choice to him on 26 December.
- Blind comparisons (1.3.0, read by the coding assistant, not seen): SMACLE Generate's status line and ticker show the
  step number while one runs (`/api/gen/status` sends it), and it/s and ETA on the comparison's ticker can hint; a blind
  picture moved out of the outputs folder and then dropped shows its own settings. CLIP skip is not in SMACLE's images
  made with a separate text encoder, so a drop leaves it as before.
- Seen 27 Dec with 1.3.0 and fixed in 1.4.0 (the speed line and Stop seen the same day): the "hires pass" in the speed line where there
  was only an upscale model (cause read in ComfyUI's source, SOURCE_REFERENCES 120), "…" in cells not made after Stop,
  and an old "elapsed" time on the ticker at a start.
- Known, older, not fixed (read in the code by the coding assistant for 1.4.0, not tried): with "Each with its own
  settings" a checkpoint whose saved size differs by a few pixels shows its own shape in the full-size view of a blind
  comparison (the grid and the saved sheet hide it). Fixing it changes how mark positions are calculated. Since 1.8.0 a saved size within 10% no longer
  changes the size, so this needs a clearly different saved size.
- KoboldCpp delete (1.7.0, read by the coding assistant, not seen): two SMACLE windows can delete a model just as the
  other starts it (that start fails); a delete over 100 s may still finish afterwards; `dl.pid` and `kobold.pid` are
  trusted as numbers, so after an instance restart another program with that number would block deletes and be ended by
  Stop (older, not changed).
- No way on the screen to replace a Vast.ai key once one is set, also not a revoked one (`renderSetup`; read in the
  code, 31 December).
- Known gaps: the log line "N image(s) ... could not be copied yet" can repeat every 30 s (read in the code 25 Dec, not tried). Also **the automatic stop does not run in package mode** (20 Dec, read in `smacle.py`, not run: `auto_stop_loop` is started only at the screen server's start, line 6987; package mode starts `follow_log`, `package_clean`, `cost_ticker` and `auto_identify`, lines 7703 to 7706; the cost line says "works while SMACLE's own window is open", line 7304), so someone who generates only from Inference gets no automatic stop; it costs money, so it is the first thing to settle before a launcher uses package mode for real, and if it moves into package mode that sentence of the cost line must change with it (the author decided on 20 Dec, said in the room, review section 13: **opt-in**, off unless the user switched it on, and he chose a launch option (`--auto-stop MINUTES`, name not final; limits as on the screen, 5 to 720, checked in `smacle.py` line 2444), one console line at every start saying on or off, and a warning some minutes before the stop that is not only in the log; he also wishes to set it from inside Inference without launch options, which is Stability Matrix work and not answered. Stability Matrix's side read in its code (said, not run here) that a package cannot show a message today and that launch options are typed per-package settings; the code-review assistant's idea is a best-effort desktop notification from SMACLE itself, text fixed, no outside data, never blocking the stop. Proposed, not decided: a fixed marker line `[SMACLE] auto-stop in N min` as part of the stable contract, a way to postpone within the warning time, and fix A2 first (its starting case is handled in 1.1.2). Nothing built; how it would fit, worked out in the developers' room on 20 Dec and checked here in the code, read not run: the stop stays the user's own opt-in, `auto_stop_enabled` is off unless the user switched it on, behind the "CAREFUL" box and the "ARE YOU SURE?" question, with no new default; the screen's loop stops every running instance (`auto_stop_loop`), package mode would only watch the one instance it took itself, `iid = str(running[0]["id"])` in `_run_package`, line 7634; SMACLE never rents, so that is always an instance the user rented); token files on the instance, what is left after 1.1.4 (read and simulated by the coding assistant, not run on an instance): closing SMACLE's window with the X on Windows probably skips the clean-up, as does a crash, until the next tunnel, package-mode start or Stop; with two SMACLE windows, one connecting just as the other starts a download can leave that download without its token; removing the files as soon as the last waiting download has read them would close the first gap (proposed, not built). Messages that still report success without checking (noticed 26 Dec, not changed): `ui_fetch_outputs` ("removed them there"), `cmd_clean_outputs`, `ui_models_delete_remote`, `ui_models_stop_all`, `ui_models_cancel`. Stop in Generate: with ComfyUI older than 0.3.57 a tiny gap remains between reading the queue and the interrupt; if SMACLE is closed while a start with a story file is loading, the story file stays on the instance until the next Stop or Start; `PRESETS` has one model with "Uncensored" in its name (`gemma4-12b-q4`) in a public repository (the author, 18 Dec: it stays, the user's own choice of model); from an outside review of `smacle_kobold.py` on 18 Dec (read in the code, not run, parked for a 1.0.1 because KoboldCpp updates are backburner): (the story file after a failed start, the tunnel left open and the refused `?download=true` from that review are fixed in 1.1.3, simulated); a story file near 2 MB was never tried on a real instance; KoboldCpp's downloads send no token, so a model that needs signing in cannot be fetched; `/workspace` and port 18188 are fixed; `known_hosts_<id>` files are never removed; in the "is up:" line (0.96.3) "(from its start
  arguments)" stands after the GPU, which comes from ComfyUI's list of devices (wording, for a later version); helper code exists twice in the two pages; maker's
  notes flatten a table from the model page into one line.

## Parked ideas

Nothing here is decided unless it says so; the author picks what comes next.

**Compare**
- Variants in a prompt, for tests like poses (13 Dec, the author; he had lost the name): `{standing|bowing|laying|jumping}` is
  called "variants" in the templating language of the Dynamic Prompts extension for Automatic1111 (the same name for the whole
  technique; `__name__` is its "wildcards", a text file of options; SOURCE_REFERENCES 98). Idea: in Compare, one prompt with
  variants becomes one row per option, so poses can be tried next to each other. Catches to think over first: the frame (a
  lying pose against a standing one, `COMPARE_TEST_FRAME` and "own frame"); rule 5 (the expanded prompts are the user's own
  text: shown before sending, never logged, nothing added by SMACLE); and what to do with the picks and the saved sheet.
  Not decided, nothing built.
  31 December, the author: the same in Generate, such as a random animal, with the choice following the seed (the
  same seed, the same animal). Nothing built; SMACLE sends braces as typed today (searched in the code, not run).
- Still open from the first idea (24 Nov): samplers, CFG and the like side by side, growing towards an X/Y/Z plot;
  mind the cost (show the estimate first) and rule 5.
- "Both frames" (6 Dec, parked by the author, later as the user's own choice): every row once standing and once lying,
  to see which frame a model or prompt suits; doubles the images. The same seed at another size is another picture
  (other starting noise, SOURCE_REFERENCES 80), so it compares the frame, not one picture turned.
- Done in 1.4.0 (seen 27 Dec): what to judge on, said before picking (6 Dec): with small images the author judged the looks, the assistant at
  full size how well the prompt was followed; both fair, but they measure different things. For example "pick on:
  follows the prompt / looks best", shown with the tally.
- A suggested selection from tests (6 Dec; less choice stress for others, "I have tested all this, now I want to reap
  the fruits"): top left in Generate's model selection a "Suggested by your tests" choice that sets checkpoint and
  encoder in one click. From SMACLE's own tally (most picks, fewest marks), and/or from a language model the user
  copies an instruction and the sheet into by hand, which answers in a fixed small format that the user pastes back;
  SMACLE accepts only names from the comparison. A pasted answer is data, never instructions.
- A language model to talk a comparison over with (6 Dec): through an API of the user's choice, desktop only. A
  natural split: the person judges the looks, the model checks how well each image follows the prompt. A mark means
  anything the person finds off, not only technical flaws (otherwise the talk is very clinical). Sending an image or
  a prompt is the user's own choice per talk, never automatic; the key is kept like the other tokens (rules 1 and 5).
- An "export for the creator" (6 Dec, for the future): a comparison exported with a language-model instruction built
  in, so a user can report something to a model's maker. Only on the user's click; own prompts only when allowed.
- Since 1.3.0 a picture dropped on the comparison page gives its prompt and settings; the whole set-up does not:
  A comparison you can drop back in (6 Dec): drag a saved comparison onto Generate to fill in the whole test again.
  Catches: a blind sheet must stay blind (settings inside would show which letter is which), and rule 5. Way out: a
  separate "test setup" file on the user's click (shipped test prompts always, own prompts only with the "settings
  inside each image" tick), or the setup inside the sheet only once the names are shown.
- Universal instead of Anima-first (6 Dec): the tip, the test prompts and the checkpoint advice were written around
  Anima because the author likes it. Done in 0.97.0 for six base models, from each model's own card (SOURCE_REFERENCES
  87 to 93); the others show a neutral block. The checkpoint advice in the Civitai search and the maker's notes was
  not changed.
- An inconsistency to put right (6 Dec): the maker's-notes suggestion "er_sde, normal" (Anima's card names no
  scheduler, so "normal" is SMACLE's own filling-in) against the Compare tip's "simple" from community comparisons;
  one should give way, with its source. One seed tried (the author, 8 Dec, Inference in the developers' test
  build: Diving-Anima v9.0, er_sde, 30 steps, CFG 5, 1024 x 1024, seed 12345): normal and simple gave nearly the same
  picture (normal a little more saturated), beta57 a clearly different one, with worse fingers in that image. One
  seed and one prompt, so a hint, not a conclusion. Also read (public v2.17.0, d497418, not run; SOURCE_REFERENCES
  82): Stability Matrix's own Anima profile recommends `er_sde` with `simple`, 30 steps, CFG 4.

- Model-type rotation in Compare / XYZ (parked 20 Dec, asked for by the author on 27 December, built in 1.3.0: two
  named modes, the same prompts for all, a type's quality tags only when ticked, N/A for what is missing). From the
  parked ideas not built: the same native pixel count per type when no size was saved, and a warning that it becomes a
  benchmark people over-trust.
- XYZ, the assistant's suggestion of 27 December, not decided: a warning when "Same for all" spans several types (the
  grey Illustrious image above).
- XYZ, round 2 (the plan of 27 December): built in 1.4.0, seen in part the same day.
- XYZ, small things seen with 1.4.0 on 27 December: reword "No picks: 2." (it means text encoder 2); the ticker showed
  "step 0/1" during an upscale (cause not established); column headings with names of one and two lines are not level.
- **LoRA strength as a row axis** (the author, 27 December: see how a LoRA behaves in one model and in several). Not
  built. The assistant's sketch: one LoRA, a range of weights including 0 and negative ones (sliders), columns stay the
  checkpoints, other LoRAs fixed; one checkpoint must then be enough; a LoRA that does not fit a type is said.
- Compared with the grids of AUTOMATIC1111 and SwarmUI (the assistant, 27 December, a suggestion, not decided): in
  this order LoRA strength; sampler, scheduler and steps as rows; keeping a comparison (with picks and marks) after a
  new Start or a restart; swapping a word per row (see "variants" above).

**Generate**
- File names (27 December, the author, parked): what a file name should look like. Which files he means and the
  form he wants are not said yet; ask when it comes up.
- Image to video in SMACLE Generate (22 December, the author: "a very basic" one, Wan 2.2; the assistant reads that as
  Wan 2.2 only for now, not confirmed). SMACLE has to stand on its own: that Inference can do image to video is no reason
  to leave it out. Nothing built. Read in the code, not run: Generate makes still images only and has no way to send a
  start image to the instance; `.mp4` and `.webm` are already among the kinds brought home; ComfyUI's `input/` folder is
  not cleaned, so a start image would need its own clean-up (rule 7). Proposed first step, not yet answered: find the
  simplest common Wan 2.2 image-to-video workflow and what the chosen model's page asks for (as in "Text to video in
  Generate" below), then a proposal, then code. How deep (quick try, tested, complete) is his to choose.
  22 December, later: the assistant proposed a small page of its own (a new `smacle_video.py`: start image, prompts, one
  high and one low Wan 2.2 14B model, text encoder, VAE, length, size from the image, steps and CFG, default 4 and 1; no
  LoRAs, preview or Compare in the first version; the start image over the SSH connection, removed afterwards; size L).
  **Postponed by the author** (the running instance is too expensive); plan and depth not yet agreed. Read, not run:
  SOURCE_REFERENCES 107 to 109.
- Longer videos, clip by clip (22 December, the author; "stitching"): choose x3 or x4; each clip waits for the user's OK
  before "next", with the prompt open to change. Semi-automatic, never by itself. The assistant's idea, not tried: the
  last frame of an accepted clip is the next start image, and the clips are joined at the end (SOURCE_REFERENCES 109).
  To think over: colour and quality drifting from clip to clip, motion jumping at a seam (only one frame is passed on),
  the doubled frame there, redoing a clip, and keeping as little as possible on the instance (rule 7).
- Post straight to a Discord channel (26 December, "step B" after the copy buttons of 1.2.0; not built, not decided):
  through webhooks the user adds, one per channel. A webhook address is a secret (rules 1 and 2), and making one needs
  the right to manage webhooks on that server.
- Upscaling an image afterwards (hires fix is in since 0.82.0; "tiled VAE is clearly not needed", the author, 2 Dec).

**Models and Civitai**
- Civarchive (3 Dec): an index of Civitai's models, also deleted ones; recognise its page link and use the version
  number (details in the History).
- A clearer model management (28 Nov): today one list is library, instance status and download selection at once.
  Only when users ask for it; the hope is that this moves to Stability Matrix one day.
- Community recommendations that fit the instance (17 Nov): within its GPU memory and free disk space.
- From the maker's notes, offer a recommended negative prompt with a button (22 Nov); only on the user's click
  (rule 5), a deliberate exception to "never the maker's free text", shown before it is used.
- Text to video in Generate (20 Nov), kept simple: first find what the community uses as the simplest set-up with
  good quality (the median, not the newest extreme), then a switch between text to image and text to video (image to
  video later), then a ready-made "download these for a good start" list.
- Parked deep: a language model that reads web pages for recommendations or trends; it would never see a prompt.
- UX/UI: Civitai and the resources of a SMACLE image (parked 25 December, when it showed none). Checkpoint: seen working
  on 26 December (see "Seen on a real instance"). The metadata code did not change in between (git history), so why it
  was not found before is not established. Still open: LoRAs. Read in `a1111_parameters`, not run: the "parameters" text
  names the checkpoint by file name, with no model hash (deliberate, see the comment above `SM_SAMPLER_NAMES`) and no
  list of the LoRAs from the LoRAs card. Not tried: what Civitai shows for an image made with a LoRA.
- Left over after Replace and the Type filter (1.1.0, built 25 December): "Add newer version" on an entry that is an extra
  file (a VAE, say) still adds the checkpoint under that type; after Replace without the tick the old file has no list entry,
  so no "Delete on instance" button; "the newest version" is the first in Civitai's list, the maker's order, not surely the
  most recent (SOURCE_REFERENCES 113). None decided.
**Instance and costs**
- A pop-up when the instance suddenly goes offline (31 December, the author; **parked by him the same day**: it does not
  happen often). Seen that morning in his log: one line, "Bringing images home failed: Instance ... not found", and
  nothing that asks for attention. The assistant's sketch: a calm pop-up on every SMACLE page and a mark in the tab
  title, only with what was checked (Vast.ai no longer lists it / the status it reports / it does not answer), not on
  one hiccup, not when the user stops it, nothing restarted or rented. Size M.
- A ranking of instances by speed (6 Dec; the log line per image is in since 0.91.0): one fixed benchmark, kept on
  this PC only (a CSV), with from Vast.ai the GPU, VRAM, TFLOPS, PCIe GB/s, disk MB/s, internet, price and country,
  and measured it/s, seconds per image and loading time. People choose by cost per image (price per hour x seconds per
  image), shown as a sorted bar chart and a price-against-speed scatter. Sharing with other users would need a server:
  out of scope, privacy first.
- An estimated cost for a batch (24 Nov), from the price per hour and the last image's time; say it is a guess.
- An "Instance Portal" button per running instance (24 Nov), through the SSH tunnel to its internal port; not
  checked on an instance (details in the History).
- After "Stop instance", refresh the list until Vast.ai reports it stopped (22 Nov).
- A stop that does not depend on SMACLE being open (21 Nov); first look up whether Vast.ai's API can schedule one.
- "I understand, don't show this again" for the red "CAREFUL" box in the stop question (21 Nov).
- A clean-up time people can set, in whole minutes (22 Nov): a launch argument for Stability Matrix, a field in
  SMACLE's own screen; and clearer wording for the clean-up's console line, for example "(already copied to your PC
  by the launcher)".
- A "copy volume to another machine" button.
- Other GPU providers (28 Nov): only when users ask, and then with some sponsorship first; until then Vast.ai only.
- Parked deep: several instances at once (17 Nov: not expected soon, if ever).

**Other backends**
- KoboldCpp is in since 1.0.0 (see State). Still open from the idea (13 Dec): whether SMACLE should ever send a prompt through
  KoboldCpp's API itself (only ever the user's own choice, rule 5; today the user types in KoboldAI Lite), whether its CUDA
  build runs on other GPUs than the author's, and a model choice beyond `PRESETS` and own links. Today there is one kind of
  instance (Vast.ai's ComfyUI template).

**Stability Matrix**
- Models from Stability Matrix's own model browser landing on the instance when SMACLE is the backend (22 Nov; B10).
- The disclaimer and first-start notice visible in the Stability Matrix route; an opt-in flag for filling
  Inference's fields from the maker's notes (developers to decide).

- Working well with Inference once Stability Matrix has a package for SMACLE (20 Dec, from the developers' room; each point
  read in `smacle.py`, not run). The cost and time left that SMACLE Generate shows have no place in Inference: it sees no package
  console and has no way yet for a package to show a status (said by Stability Matrix's side, not checked here). In order:
  (1) the automatic stop in package mode (see Known gaps); (2) a small status endpoint (`/api/costs`, `ui_costs()`, exists only
  in the screen server); additive, so the launch contract stays the same within 1.x, but it touches the local-only rules
  (127.0.0.1, host check, button token): the launcher could hand over a token at launch; needs a security read-through first;
  (3) keep the ready line and the cost line as they are, their wording is part of the launch contract; (4) B13: package mode's
  clean-up could also take `input/Inference/` if JT and Ionite agree; (5) Stability Matrix's wish, no promise, for a small
  always-visible status in Inference for a backend that costs money while it runs, fed by (2). 2.17.1 brings no SMACLE package;
  that needs B7's second half first. Nothing decided, nothing built.

**Safety and privacy**
- Package mode waiting for the disclaimer, with the acceptance stored outside the program folder (review 14, proposed
  for rule 9): **not taken for now** (the author, 25 December 2026); a launcher has nothing to click. Decide when a real
  package exists. Today package mode does not ask for it (read in `smacle.py`).
- A heads-up before generating (6 Dec; the author in favour, but only after hearing users): some checkpoints drift
  into adult content from an innocent prompt, and in some countries just having such an image of minors is an
  offence, whatever the intent. Show Civitai's NSFW flag of a model; warn in the browser before Generate when the
  prompt names children or teens while the checkpoint is flagged NSFW or "safe" is missing. Only a warning, never a
  block or a change to the prompt (rule 5), checked locally, never logged. If built: on by default with a switch to
  turn it off (the author's own doubt is about 50/50, no user feedback yet). A test for such drift uses adults in an
  everyday scene, never minors. 13 Dec: the author met the drift himself with Illustrious XL 1.0, from an everyday prompt
  with one word that has a second, slang meaning ("so you see again"); a model takes text literally (rule 7). One case, no
  conclusion about the checkpoint; the prompt is not written down here (rule 5).
- Invisible text-direction characters in names from outside (20 Dec). **Done in 1.0.2 for `_safe_filename`** (saved names; every `Cf` and C1 character dropped, one log line per run, tested with 4 checks, not seen on a screen; the author let it go in without his live test). **Still open:** names that are only shown (Civitai display names `m.name`, `k.name`, search results; the file lists ComfyUI returns for Generate's choices and Compare's tick lists and result pages) pass `esc()` only (read by the coding assistant: smacle_pages.py 3412-3414, 1821, 2409, 1563/1604/1682-1684, 2150-2155, 330-460; not run, not seen). Choice still to make: remove or show visibly, and say so once. The text below is the original account of 20 Dec, before 1.0.2 (raised by the author, worked out in the developers' room;
  checked here: `_safe_filename` run with U+202E and U+200B in a name returned both unchanged; not run on a screen). Direction
  marks and overrides (U+200E/F, U+202A to U+202E, U+2066 to U+2069) and zero-width characters (U+200B, U+2060 to U+2064,
  U+FEFF) change how a name is shown, not what is stored; U+202E is the classic case of a file shown as one extension that is
  another. `_safe_filename` only drops characters below a space and DEL, and `esc()` in the pages only escapes HTML, so they pass
  (a C1 control in the middle of a name passes too; at the end `strip()` takes it away). The shell stays safe by design
  (`shlex.quote`), not re-tested for these characters; the open risk is how a model or file name from Civitai, Hugging Face,
  an imported list or a pasted link looks in the model list, the Generate model choice and the Compare labels (suspicion, not
  seen). Suggestion, not decided: when SMACLE shows or saves such a name, remove these characters or show them visibly, and say
  so once, because the name the user sees changes; nothing renamed without telling the user. First step: find every place an
  outside name is shown, then choose remove or show. A check is simple: a name with U+202E must come out the same everywhere.
  A suggestion from the room (the review of 20 Dec, section 10, said by Stability Matrix's side; the categories checked here with
  `unicodedata`): instead of a list of code points, drop every character of category `Cf` and the C1 controls (`Cc`, U+0080 to
  U+009F) in `_safe_filename`; it matters most there, since those names are saved as files on the user's PC. Caveat: `Cf` also
  holds U+200C and U+200D (zero-width non-joiner and joiner, needed in some languages and in emoji sequences) and U+00AD (soft
  hyphen), so removing them changes such a name, which is why the user is told once. (Built in 1.0.2, see above.)
  Later the same day (review sections 10 points 7 to 9, said in the room, not run here): Stability Matrix's side corrected its own rule to a
  tighter one: drop the direction controls (U+202A to U+202E, U+2066 to U+2069, U+200E, U+200F), the `Cc` range and the Unicode tag range
  (U+E0000 to U+E007F, invisible characters that can hide text a language model still reads), but keep U+200C and U+200D (Persian words,
  emoji sequences). 1.0.2 was built from the first version of the idea (drop all `Cf`), so it also drops the joiners and U+00AD, and it
  already covers the tag range (category `Cf`); the tighter rule would keep a name with a joiner as it was, and would leave U+200B and
  other zero-width characters in (a look-alike problem, not a reordering one). The author said untested protection is better than none
  and that he sees this as an unlikely entry point; whether 1.0.2 stays as it is or becomes the tighter rule is still his to say. Also
  parked, from the same review (point 8): a count of invisible characters in a KoboldCpp story file or an imported prompt, shown to the
  user and never changing anything silently. Nothing built.
- Read-through of the 1.0.2 files (20 Dec, review section 12, by helper agents and Stability Matrix's side and the code-review assistant; nothing
  fixed, nothing run by them except that the review assistant ran the 726 checks, `node --check` on the page scripts and some mocks;
  every fix would go through the coding assistant on the author's word). Checked here in `smacle.py` (read, not run): **A1** (fixed in 1.0.3, see below) was real as
  described: each Download click does `_hdr["on"].discard(iid)` (line 6517 in 1.0.3) and the clean-up `_remove_token_headers` (5880) only removes
  `civitai.hdr` and `hf.hdr` on instances still in that set, so after a click with only tokenless downloads the token files stay on the
  instance (rule 1, the instance is the user's own rented machine, but it is still a leftover; 1.0.3 adds a second set, `_hdr["placed"]`, that only the clean-up empties, so the clean-up no longer skips an instance that got token files; tested with 2 new checks in `tests/test_core.py`, red 25/2 then green 27/0, simulated; seen on a real instance on 22 Dec, see CHANGELOG 1.0.3; I read the diff of `e453da7`); **A2** is real: `instance_activity` returns
  "idle" when ComfyUI does not answer, so with the automatic stop on, an instance that is still starting could be stopped after the
  chosen minutes. The same review also says package mode starts no `follow_log` thread; that is wrong (7703). Open, not checked here:
  A3 (an image is deleted on the instance after a name-and-size match only), A4 (Stop sends `/interrupt` without a `prompt_id`), A5
  ("images deleted" said although ssh failed), A6 to A8 (API key check, package-mode ready line and exit code, GET requests without the
  button token), the hardening list B1 to B9, and the Kobold items G1 to G3 (the first two are the story-file and tunnel gaps listed
  under Known gaps; G3: "Stop KoboldCpp" can ask about the previously used instance). Smaller: Generate's two breakpoints (980 and
  901 px) may leave the lower part unreachable at 901 to 980 px, and the Compare page's resize handler starts another `poll()` loop each
  time. The priority order of the room: A1 and G1 together first, then A2, A3, A4. Stability Matrix's side proposed a 1.0.3 of five fixes only (A1, G1, A2, A3, G5; the code-review assistant agreed with the first four), and on 20 Dec (said in the room, 20:13 and 20:56) both said A1 should not wait for Stability Matrix 2.17.1 and that G1 and the 901 to 980 px fix could also be fixed and unit-tested without any GPU rent, with everything else free to wait until after 2.17.1. The author chose on 21 Dec: A1 alone as 1.0.3, now done; G1, A2, A3, G5 and the rest stayed open then. 25 Dec: G1, G2, G3 and G5 (the 901 to 980 px fault) are fixed in 1.1.3, simulated. 25 Dec: A2's starting case is handled in 1.1.2 (he had met it himself); `instance_activity` still answers "idle" when ComfyUI is silent. Package-mode auto-stop is not in it. 26 Dec: A3, A4 and A5 are fixed in 1.1.4, simulated. 31 Dec: A6 is fixed in 1.9.0, simulated.
- Everything that comes in from outside, listed (20 Dec, said by Stability Matrix's side, a read-only job, not started): every
  place where outside data enters (model names and files from Civitai and Hugging Face, Vast.ai's replies, what ComfyUI and
  KoboldCpp send back through the tunnel, story files, pasted links), each with its size limit and its time limit. Already
  guarded and not to be redone: the story size limit, the download stop on a whole-file reply, the pinned SHA256 for KoboldCpp.
  Three questions for any new input: what comes in, what could it do if hostile (huge, slow, looking like something else, taken
  for instructions), and where does it land. Prefer guards that act the same whoever asks (a size cap, a pinned hash,
  `shlex.quote`, a permission rule) over judgement.
- A line in the README or GETTING_STARTED (20 Dec, suggested in the room; written in GETTING_STARTED on 25 Dec with the
  author's yes): do not paste commands from a model into a
  terminal unless you can read every character. The KoboldCpp chat runs in KoboldAI Lite's own page; SMACLE neither runs nor saves
  what the model writes (read, not run). Rule 6 already says end users never need a terminal.

**Code**
- Splitting the rest of `smacle.py` (about 7.6k lines) into a few standard-library modules once it becomes a package in a
  Stability Matrix git repository (12 Dec, the author: "stdlib later, perhaps"; suggested by an outside reviewer). Done
  on 13 Dec 2026 (0.98.3, the author's choice, "variant A") for the five HTML pages only: they moved word for word to
  `smacle_pages.py`. The code stays in one file for now: the tests replace 60 module-level names of `smacle.py` (219
  assignments), which a split of the code would make behave differently, so that is the real work of a full split.
  No dependencies besides the standard library, as before.

**Screens and testing**
- UX/UI: warn when KoboldCpp starts on a full GPU (23 December, the author: "park it"). KoboldCpp fits its layers to the
  GPU memory that is free at the moment it starts (`--gpulayers` default -1, autofit; read in its source, see
  `smacle_kobold.py`). Seen once on an RTX 3090: started while a BF16 MOSS job was running, the chat was very slow;
  restarting ComfyUI alone did not help; after Stop and Start of KoboldCpp it was fast (the author's word; the log has
  the stop and the new start). That the layers ran on the CPU is the assistant's reading, not checked in KoboldCpp's
  own log. Idea: say it on the KoboldCpp card before or after Start (ComfyUI is holding memory; Stop and Start again if
  the chat crawls), in plain words, and perhaps show how many layers went to the GPU. Only tell: SMACLE stops or
  restarts nothing by itself. Nothing built.
- A long list of models (12 Dec, the author, "we'll see later"): with thousands of models on the instance, the Compare
  lists (and "Tips for:") could filter on the most used or the most recent; not needed with a normal number.
- An advanced UI/UX configurator for the main screen (28 Nov), under the Advanced heading.
- Who SMACLE is for (18 Dec, the author; Stability Matrix's side and an outside reviewer agreed in the developers' room): the intermediate user, not the beginner; a little "knowing what's what" is required (renting a GPU, an API key, a separate text encoder and VAE, checkpoints). The screens are written for that user: no dumbing down, real visibility (disk checks, flags, hashes, logs) next to plain-English guardrails. Two things stay beginner-proof anyway, because they cost people money or trust rather than time: everything that spends money (an instance left running, the hourly cost, the automatic stop, the stop question), and saying who it is for before anyone sets it up. That line is near the top of the README since 25 Dec (the author's yes). Phones are not an audience (the author, 18 Dec): SMACLE runs on 127.0.0.1 next to a desktop launcher.
- A walk-through for a first-time user. Parked behind the point above: it is not the target user.
- Bombadil (2 Dec): property-based testing of web screens; only ever against a SMACLE without keys and with made-up
  answers (details in the History).

## Layout (and related), parked

The author, 6 December 2026: every layout point he mentions from now on is parked here, small cosmetic flaws
included; none needs picking up at once.
- Widescreen and ultrawide layouts (6 Dec): an opt-in near the top of the screen, easy to find, to use the width that
  is there; on an ultrawide perhaps no separate tabs at all (Generate, the comparison and the main screen side by
  side), and the live preview in a fixed place of its own instead of one that keeps adjusting.
- Widescreen and ultrawide, refined (18 Dec, with Stability Matrix's and the review assistant's input in the room; read
  in the code, not tried in a browser): go by the window's width, not the screen's resolution or aspect ratio, so a
  snapped window, a 4:3 monitor, a laptop at 1366 x 768 and an ultrawide are all handled by width breakpoints (as
  Kobold's column at 1700 px). Today's caps are `main { max-width }` in `smacle_pages.py`: main screen 860 px (`:2541`),
  Models 1200 px (`:30`), Generate 1400 px (`:843`), Compare 1800 px (`:176`); lifting them at wider breakpoints (for
  example a 2-column main screen from about 1400 px, wider Generate and Compare from about 1800 px, more from about
  2400 px) would do most of it. Open: whether a "Wide / Centered" switch earns its place (Stability Matrix doubts a
  "go ultrawide" button is needed in a window that is not wide), and where the breakpoints sit. Phones are not an
  audience (the author, 18 Dec): SMACLE runs on 127.0.0.1 next to a desktop launcher.
- Done in 1.4.0 (simulated, not yet seen): the comparison's contact sheet has no gap between the blocks of a crossed comparison, as the screen has (0.90.0).
- Done in 1.4.0 (seen 27 Dec): in a crossed comparison the first column of a block is a little narrower than the others (the author, 6 Dec, seen
  on a real instance). Suspicion from SMACLE's own code, not checked: the gap before a block is padding inside that
  column's fixed width (`box-sizing:border-box`), so its image gets about 22 px less; a margin or a spacer column of
  its own would keep all images the same size.
- Done in 1.4.0 (seen 27 Dec): in a crossed comparison "pick N more first" was read as one pick per block (the author, 6 Dec); a pick is per row
  (prompt and seed), the best of all its images. Clearer wording there, for example "Click the best of the 16 in
  each row (2 rows still to pick)".
- Done in 1.4.0 (seen 27 Dec): wide and ultrawide, with the comparison (the author, 6 Dec): show where in the grid the full-size image is, or
  better, on an ultrawide show the enlarged image to the left or right of the grid instead of over it, so it is easy
  to see where you are (on a widescreen probably too).
- Done in 1.4.0 (seen 27 Dec): the tally after "Show which is which" is a wall of text (the author, 6 Dec: "extremely unclear, perhaps useless"):
  every pair with both full file names, the ones with 0 too. Better: only what got picks or marks, the names once
  in a small key (A = ..., 1 = ...), and for a crossed comparison the lines per checkpoint and per text encoder first,
  as those say the most; perhaps as a small table.
- "Get models from Civitai" in SMACLE Generate gets very long (the author, 6 Dec): make it foldable, like the other
  folded sections.
- When ComfyUI hands back an earlier result for exactly the same job (same prompt, settings and seed, for example
  after dropping an image on Generate; seen 6 Dec: "Prompt executed in 0.02 seconds", no steps, so no speed line and
  no "last image"), say so under the image ("the same as before: ComfyUI gave the earlier result back"), so it does
  not look like a fault. ComfyUI's caching inferred from its log, not read in its source.
- With "Make those in their own frame" ticked and no other prompt chosen, the card still ended with "the other prompts
  at 1216 x 832" (seen 8 Dec on a real instance). Fixed in 0.96.1, seen working by the author on a real instance on
  9 Dec.
- The CLIP skip line in SMACLE Generate's Model card ("Pony's model card asks for 2; check your model's page") is one
  fixed text for every checkpoint (the author, 10 Dec, seen with an Illustrious checkpoint; read in the code, not
  changed). Better: follow the base model: Pony "the card asks for 2"; Illustrious and NoobAI "the cards name none, the
  community mostly uses 2" (their lists of starting settings already say so); others "check your model's page".
- A model list entry takes its display name from the Civitai model and version it comes from (`resolve_model`: "model - version"), also
  when the file is a universal extra of that version (13 Dec, the author, seen with `flux2-vae.safetensors`, listed as "MOSS-Image 2.5D
  Anime - SFT INT8" because it is a second file of that version). No way to rename an entry was found in the code. Better: for a
  file that is not the version's main file, lead with its file name, or let the user change the name.
- Done in 1.4.0 (seen 27 Dec): the comparison's grid puts everything side by side, so with 16 columns every image gets small (the author, 6 Dec).
  Wanted, on desktop and on a phone: the blocks below each other (for a crossed comparison one block per encoder,
  stacked), so the images can be larger; perhaps a choice between side by side and stacked.
- The text encoder and VAE stay as they were when the checkpoint is changed (13 Dec, the author, seen in screenshots of an
  Illustrious, a NoobAI and a Pony checkpoint, all still with a Qwen text encoder, encoder type `lumina2` or `moss_image` and
  `flux2-vae` left over from an earlier choice). Read in the code, not run: `suggestParts` in `smacle_pages.py` only fills
  empty fields and only for base models with their own flow, nothing resets them, and `smacle.py` builds a `CLIPLoader` as
  soon as a text encoder is chosen (about line 3017). Suspicion, not tried: such a checkpoint then gets the wrong encoder. Seen again on the 13 Dec recording (Pony and a Z-Image all-in-one file still with the MOSS encoder type and the Qwen and flux2-vae files; with the all-in-one note saying to leave both on "From the checkpoint"). Possibly related, not checked: the first job of 13 Dec with 0.99.1, a Pony file (v6), ended with ComfyUI's "KSampler: 'NoneType' object has no attribute 'shape'"; the next jobs with the same file ran, and what the encoder fields held in that first job is not known. It happened again in the assistant's browser-pane test the same day (first job after the start, Illustrious, encoder and VAE empty; ComfyUI's traceback ends in `encode_adm`, `clip_pooled` is None; the next four jobs ran), so leftover encoder fields are not the whole explanation; cause not established. The author, 13 Dec: left for the public version, to see whether it happens more often for others; not investigated further for now (if reports come in, ask for the log lines around the first job after a start).
  The one-line note under the fields ("From the checkpoint" works for most SD 1.5 / SDXL / Illustrious / Pony models ...)
  is too quiet for this (the author: it should be clearer and more striking, and guide more). Better: when the base model
  is one that carries its own text encoder, say so next to the fields and offer a one-click "use the checkpoint's own";
  perhaps a warning when the chosen encoder does not fit the base model. Only on the user's click, nothing changed silently.
- Done in 1.0.0 (the warning seen at x1.50, 25 Dec): a Scale left over from an earlier session goes unnoticed (13 Dec, the author, seen with Illustrious XL 1.0: Scale x1.50 on
  1024 x 1024, so one pass at 1536 x 1536, and a picture of evenly scattered, repeated blobs instead of the prompt; the
  author called the remembered Scale "a bug"). Read in the code, not changed: Scale is remembered like every other field
  (the default is x1.00, `gen-remember`), the size shown above it is the typed 1024 x 1024 and the real size is only in the
  small text beside the slider, and the warning about repeating things shows only above x1.5 (`s > 1.5` in `scaleText`), not
  at exactly x1.50. Whether the scale caused the picture was not yet tried (the test: Scale back to x1.00, same prompt).
  Better: make the real size and a leftover Scale (not x1.00) more visible, and warn at x1.5 as well. A warning per base
  model needs care: the card of Illustrious XL 1.0 claims a native 1536 x 1536 (SOURCE_REFERENCES 96, a claim of the
  makers, not tried), so "SDXL-type models repeat things above 1024" is not established for that checkpoint; the
  author's before and after was one picture each, and what else changed between them was not checked. The author, 13 Dec, afterwards: it was the Scale
  (he tried it at x1.00 and says so; the assistant did not see the second picture). Decided: when the model is
  changed, do not reset the Scale; only notify, visibly ("we change nothing, we notify").
- The amber note "This type needs its own text encoder (and often VAE): choose them below." shows for a Z-Image all-in-one
  checkpoint too (13 Dec, the author, a Z-Image Turbo AIO file whose base shows as "ZImageTurbo"), but the speed lines of
  his jobs with it name no text encoder and say "the checkpoint's own VAE": they ran with "From the checkpoint" for both
  (read in his `terminal.txt`; the images were not seen by the assistant). An all-in-one file carries them itself. Better:
  say "unless this is an all-in-one file" in the note, or leave the note off when the file name or the model page says
  all-in-one. Read in the code (`NEEDS_OWN_FLOW`, `modelInfo`). Done in 0.99.0 (`AIO_PATTERN`: a file or Civitai name
  with "aio" or "all in one"), not yet seen on the screen.
- The newest image sometimes did not enlarge (13 Dec, the author: "or am I impatient?", a screenshot, then a screen recording).
  Done in 0.99.1, seen working by the author's word on 13 Dec ("enlarging works now"; no recording). Cause, read in the code and reproduced in node (not in a browser): `showPreview`
  loads a preview picture asynchronously, and when its `onload` fired after the finished image was put on the stage (`show`),
  the stale preview took its place, which `fullSize` ignores (it only opens pictures from `/api/gen/image`). On the recording
  the finished-looking image had an arrow cursor and a click did nothing; after a click on another thumbnail and back it had
  the magnifier and opened. Fix: a counter `stageGen` that `show()` raises; a preview asked for earlier is dropped. A rule of
  "leave the stage alone while a finished image is shown" is wrong: at the start of a job the first preview must replace the
  previous finished image. Left as it was: a thumbnail click during a running job is replaced again by the job's next preview.
- The green status message of Generate should stay (13 Dec, the author, after the recording of 0.99.x): `say()` hides it after
  9 seconds (`say.t`, 9000 ms in `smacle_pages.py`), and while it is there it pushes the rest of the page down about one line,
  then back up. Wanted: let it stay, with an opt-in time (how long it may stay) and/or a small "OK, go away" to close it. Not per
  section: one way for the whole screen (the same `say()` serves the other cards). A quiet place for it that does not move the
  page would be better still. Not decided how.
- The message after a fill-in said "emptied the negative prompt (the card advises none)" when only SMACLE's own block left the box
  (13 Dec recording, MOSS Image after NoobAI; seen again in the assistant's browser-pane test). Done in 0.99.2: "Took the advised block
  out of the negative prompt (your own text stays)." Seen on the screen on 25 Dec (the author's screenshot, in 1.1.2's
  wording: "Took the advised block out of the negative prompt.").
- Was an open question (13 Dec recording): a model that advises nothing (MOSS Image's prompt, Krea 2's both boxes) or has no entry
  (Z-Image, SDXL and others) left the previous model's advised block in the box (NoobAI tags on a MOSS Image prompt, Pony score
  tags on a Z-Image one; seen again in the browser-pane test). Decided by the author on 13 Dec after the assistant's
  recommendation (the tick is his opt-in, only SMACLE's own recognised block goes, never his text) and done in 0.99.2 (`qpFill`'s
  `known`); seen on the screen on 25 Dec (MOSS Image after NoobAI; own text staying was tested in node only). Known side effect, from the code, not tried: text typed letter for
  letter like a shipped block, followed by an empty line, is also taken for SMACLE's block.
- Done in 1.0.0 (seen in the author's screenshot, 25 Dec): the status line contradicts itself when a model without advice only takes a block out (13 Dec, the author, seen with 0.99.2 on
  his screen, MOSS Image after NoobAI, both boxes then empty): "Advised quality prompts for MOSS Image: nothing to fill in. Took the
  advised block of NoobAI out of the prompt (your own text stays). Took ...". The first sentence is `qpApply`'s fallback when `done`
  is empty; with `took` filled it should be left out (an "advised ... for <model>:" lead-in only where something was filled in or
  there is nothing to do at all). "(your own text stays)" also reads oddly when the box ended up empty. A small wording fix for
  the next version, not made yet.
- Done in 1.0.0 (the Forget buttons seen in the author's screenshot, 25 Dec), and versioned: Custom checkpoint settings (13 Dec, the assistant's own test in the browser pane, built in `096fca9` and `045b138`, not yet
  documented as a version): when a model has a saved entry and its type has one too, the card shows "Apply (this model)  Forget
  Apply (Anima)  Forget", two buttons that both say only "Forget". Better: "Forget (this model)" and "Forget (Anima)", like Apply.
  The same for the long grey note under the buttons, which repeats what the line above says.
- Done in 1.0.0 (not yet seen on a real screen): the line after Ctrl+C in package mode says "Tunnel closed (ssh exit code 4294967295)" (13 Dec, the author, seen on a real instance on Windows, `smacle.py` line 7636 prints `proc.returncode`). Suspicion, not checked: it is -1 shown as a 32-bit number. For people who are not programmers a plain sentence without the number would do (the number could stay in the log).
- "Saved for this model." stays under the Custom checkpoint settings card after a change of checkpoint (25 Dec, the
  author's screenshot: MOSS-FET's card said "Nothing saved for this model or its type yet" with "Saved for this
  model." under it). Read in the code: `cpRender` does not clear `cp-msg`. Better: clear it when the checkpoint changes.
  Fixed in 1.1.3, seen on 25 Dec by the assistant on the author's screen.
- Built in 1.5.0 for the drop zone and the "settings are per type" hint (seen in part 27 Dec; other hints only when asked): easy to read past (the author, 27 December): small grey hints get missed, for example the line that a picture can be
  dropped on the comparison page. His idea: frame such a line once in a bright colour that stands out in dark and light.
  The assistant's suggestion, not decided: only the few hints that cost something when missed, blue (amber, red and
  green already mean warning, error and done), once, with "Got it", remembered on this PC, calm; and a clear drop zone.
- Built in 1.5.0 except LoRAs per type (seen in part 27 Dec): the comparison page's settings per type (the author, 27 December): sampler, scheduler, steps, CFG and the
  optional CFG in steps inside each type's group instead of under "3. Settings", which might then hold LoRA/LyCORIS
  settings. The assistant's sketch: boxes filled in beforehand (what is shown is what is sent), "Save for this type"
  there, one button for Generate's settings in every type instead of "Same for all"; LoRAs per type as well (today
  Generate's LoRAs go to every checkpoint, read in `_compare_job`, not tried). Catch: CFG values per type no longer line
  up in one row, and a value under a blind picture would give its type away.

## Tests

`tests/` (see `tests/README.md`): `test_core.py`, `test_template.py`, `test_vast_folders.py`, `test_timeouts.py`, `test_lasting.py`, `test_package.py`, `test_security.py`, `test_fingerprints.py`, `test_forget.py`, `test_model_sets.py`, `test_logs.py`, `test_image_settings.py`, `test_download_checks.py`, `test_notes_bases.py`, `test_gguf.py`, `test_compare.py`, `test_xyz.py`, `test_speed.py`, `test_attention_start.py`, `test_bases.py`, `test_preview.py`, `test_checkpoint_settings.py`, `test_kobold.py`, `test_updates.py`, `test_posts.py`, `test_page_load.py` and `test_docs.py` (mechanical checks on the documents; what it does not check
is at its top). Each file prints its own number of checks; the total is in the changelog entry of each version.
They load `smacle.py`, use a temporary HOME, and simulate the instance with a local bash or a fake.
GitHub runs them on every push (`.github/workflows/tests.yml`). Add a check for every bug fixed, and run them all
before every push. Not covered yet: package mode started by a real launcher.
