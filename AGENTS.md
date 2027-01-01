# SMACLE - context for an AI assistant

Read this before changing anything. It is the short, shareable version of the author's working notes: the rules,
the state on 31 December 2026, and the mistakes not to repeat. Details: `docs/DEVELOPER_BRIEF.md`,
`docs/STATE.md`, `docs/IDEAS.md`,
`docs/SOURCE_REFERENCES.md`, `CHANGELOG.md`, `CHANGELOG_SM.md`.

This file is called `AGENTS.md` since 1 January 2027 (`CLAUDE.md` before). Since that day the code and documents are
written with an AI assistant in OpenCode (DeepSeek V4.1 Flash), on the author's choice; before that, Claude (by
Anthropic) did the work (see `README.md`, "How this is written, and how far to trust it").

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
  assistant writes a short Discord post in English for the same release, always with a link to the release (the author,
  25 December 2026; the link: 1 January 2027).
- Checklist with every change (what `tests/test_docs.py` cannot judge):
  1. A "Seen" line in a changelog updates, in the same commit, the README's "What works" cell and AGENTS.md's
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
- **Second pair of eyes** (the author, 1 January 2027): the assistant that writes (since 1 January 2027 DeepSeek V4.1
  Flash in OpenCode) hands every change to Nemotron, an extra agent in OpenCode on a free NVIDIA Nemotron model, to
  check. Nemotron either confirms or makes a suggestion; the writing assistant then agrees or not. Only when both give
  green light does the author get an overview; he decides on the push, and both have confirmed before it.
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

## State on 1 January 2027

SMACLE 1.9.2. 1.0.0 was the author's decision of 18 December 2026. What each version did and how it was tested is in
`CHANGELOG.md` and `CHANGELOG_SM.md`. The full account of 31 December 2026, per part and per test on a real instance, is
kept word for word in `docs/STATE.md`: read the part you are about to change.

- **Instance and connection.** Vast.ai's ComfyUI template only. One lasting SSH connection per instance for commands;
  tunnels, bringing images home and the token hand-over are short connections of their own, on 127.0.0.1 only. Every
  request to ComfyUI goes to its `/api` routes. Automatic stop after idle minutes (opt-in; at least 30 while ComfyUI has
  not answered yet; not in package mode, see Standing notes). RES4LYF and ComfyUI-GGUF are opt-ins, each pinned to one
  commit; moving a pin is a deliberate change, tried on a real instance first.
  Files made outside Generate come home only while ComfyUI has no running or waiting job, never an empty one, and
  when a minute old (1.9.1: on 31 December a video still being saved was brought home empty and removed).
- **Models.** The list lives on this PC (sets, search, filters). A newer version can be added or take the old one's place
  (**Replace**), or be skipped. A download is compared by SHA256 with what is on the instance. Unknown checkpoints are
  looked up at Civitai by fingerprint (on by default, with a switch). Maker's notes are a read-only aid.
- **SMACLE Generate.** Text to image with LoRAs, embeddings, upscale model, hires fix and Scale; images straight to this
  PC or via the instance; settings read from an image; "Discord post" and, with `smacle-tnet.bat`, "Tweakers post";
  opt-in advised quality prompts; custom checkpoint settings that are applied only on a click ("we change nothing, we
  notify"). A speed line per image in the log, never the prompt.
- **Compare (XYZ)**, on `/compare`: checkpoints, text encoders or both, prompts, seeds and CFG in steps (at most 200
  images), settings per model type, blind by default with picks and marks, a saved sheet, zoom. The page has settings of
  its own and follows no Generate tab after loading.
- **KoboldCpp** (`smacle_kobold.py`): a language model next to ComfyUI, reached through its own tunnel on 127.0.0.1
  (never `--remotetunnel`, never `--savedatafile`). Its program is pinned by release, size and SHA256. Models can be
  listed and deleted on the instance.
- **Logs.** A logs page; once ComfyUI answers, one "is up:" line with ComfyUI's version and the first 8 hex digits of
  the SHA256 of SMACLE's three files.
- **No stand-in** since 0.98.0: `smacle_sm` is removed (in the git history).

**Seen on a real instance** (a short summary; per test in `docs/STATE.md`, per version in the changelog): from 11 November
to 13 December 2026 the tunnel, downloads, Generate, live preview, both image routes, the first comparison screen, an
Illustrious checkpoint, the quality prompts for most bases, and package mode started by hand; 18 to 25 December
KoboldCpp with a story file, the token clean-up of 1.0.3, the update check, Skip and Replace; 26 December the Discord and
Tweakers posts and three of 1.1.4's fixes; 27 December the comparison page of 1.3.0 to 1.6.0; 31 December 1.7.0's list and
delete, 1.7.1's routes, and 1.8.0 and 1.9.0 in part. Models tried are mostly Anima, also Illustrious, MOSS Image and one
Z-Image all-in-one file (that one read in the log only). Other image models are expected to work but were not checked one
by one; say so in reports.

**Not yet seen on a real instance:** 1.9.2 (the comparison page's one look at its lists; browser check only), 1.9.1 (the fix itself); of 1.9.0 a wrong or missing API key, "My favourites" and Go on the card, the look-up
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
- Known gaps: the log line "N image(s) ... could not be copied yet" can repeat every 30 s (read in the code 25 Dec, not tried). Also **the automatic stop does not run in package mode** (20 Dec, read in `smacle.py`, not run: `auto_stop_loop` is started only at the screen server's start, line 6987; package mode starts `follow_log`, `package_clean`, `cost_ticker` and `auto_identify`, lines 7703 to 7706; the cost line says "works while SMACLE's own window is open", line 7304), so someone who generates only from Inference gets no automatic stop; it costs money, so it is the first thing to settle before a launcher uses package mode for real, and if it moves into package mode that sentence of the cost line must change with it (the author decided on 20 Dec, said in the room, review section 13: **opt-in**, off unless the user switched it on, and he chose a launch option (`--auto-stop MINUTES`, name not final; limits as on the screen, 5 to 720, checked in `smacle.py` line 2444), one console line at every start saying on or off, and a warning some minutes before the stop that is not only in the log; he also wishes to set it from inside Inference without launch options, which is Stability Matrix work and not answered. Stability Matrix's side read in its code (said, not run here) that a package cannot show a message today and that launch options are typed per-package settings; the code-review assistant's idea is a best-effort desktop notification from SMACLE itself, text fixed, no outside data, never blocking the stop. Proposed, not decided: a fixed marker line `[SMACLE] auto-stop in N min` as part of the stable contract, a way to postpone within the warning time, and fix A2 first (its starting case is handled in 1.1.2). Nothing built; how it would fit, worked out in the developers' room on 20 Dec and checked here in the code, read not run: the stop stays the user's own opt-in, `auto_stop_enabled` is off unless the user switched it on, behind the "CAREFUL" box and the "ARE YOU SURE?" question, with no new default; the screen's loop stops every running instance (`auto_stop_loop`), package mode would only watch the one instance it took itself, `iid = str(running[0]["id"])` in `_run_package`, line 7634; SMACLE never rents, so that is always an instance the user rented); token files on the instance, what is left after 1.1.4 (read and simulated by the coding assistant, not run on an instance): closing SMACLE's window with the X on Windows probably skips the clean-up, as does a crash, until the next tunnel, package-mode start or Stop; with two SMACLE windows, one connecting just as the other starts a download can leave that download without its token; removing the files as soon as the last waiting download has read them would close the first gap (proposed, not built). Bringing home (1.9.1, read and simulated): a custom node writing on after its job is guarded only by the minute and the empty-file check; an empty file stays on the instance unmentioned; `package_clean` still removes from the temp folder by age when ComfyUI does not answer (deliberate since 0.68.1). Messages that still report success without checking (noticed 26 Dec, not changed): `cmd_clean_outputs`, `ui_models_delete_remote`, `ui_models_stop_all`, `ui_models_cancel`. Stop in Generate: with ComfyUI older than 0.3.57 a tiny gap remains between reading the queue and the interrupt; if SMACLE is closed while a start with a story file is loading, the story file stays on the instance until the next Stop or Start; `PRESETS` has one model with "Uncensored" in its name (`gemma4-12b-q4`) in a public repository (the author, 18 Dec: it stays, the user's own choice of model); from an outside review of `smacle_kobold.py` on 18 Dec (read in the code, not run, parked for a 1.0.1 because KoboldCpp updates are backburner): (the story file after a failed start, the tunnel left open and the refused `?download=true` from that review are fixed in 1.1.3, simulated); a story file near 2 MB was never tried on a real instance; KoboldCpp's downloads send no token, so a model that needs signing in cannot be fetched; `/workspace` and port 18188 are fixed; `known_hosts_<id>` files are never removed; in the "is up:" line (0.96.3) "(from its start
  arguments)" stands after the GPU, which comes from ComfyUI's list of devices (wording, for a later version); helper code exists twice in the two pages; maker's
  notes flatten a table from the model page into one line.

## Parked ideas

The parked ideas (by part, with "Safety and privacy") and the parked layout points are in `docs/IDEAS.md`, under the
same headings. Nothing there is decided unless it says so; the author picks what comes next. Add new ones there.

## Tests

`tests/` (see `tests/README.md`): `test_core.py`, `test_template.py`, `test_vast_folders.py`, `test_timeouts.py`, `test_lasting.py`, `test_package.py`, `test_security.py`, `test_fingerprints.py`, `test_forget.py`, `test_model_sets.py`, `test_logs.py`, `test_image_settings.py`, `test_download_checks.py`, `test_notes_bases.py`, `test_gguf.py`, `test_compare.py`, `test_xyz.py`, `test_speed.py`, `test_attention_start.py`, `test_bases.py`, `test_preview.py`, `test_checkpoint_settings.py`, `test_kobold.py`, `test_updates.py`, `test_posts.py`, `test_page_load.py` and `test_docs.py` (mechanical checks on the documents; what it does not check
is at its top). Each file prints its own number of checks; the total is in the changelog entry of each version.
They load `smacle.py`, use a temporary HOME, and simulate the instance with a local bash or a fake.
GitHub runs them on every push (`.github/workflows/tests.yml`). Add a check for every bug fixed, and run them all
before every push. Not covered yet: package mode started by a real launcher.
