# Parked ideas

Moved word for word out of `CLAUDE.md` on 31 December 2026, so that an assistant does not load it at every start.
Read it when picking what comes next, and add new ideas here. Where a text below says "this file", `AGENTS.md` is
meant (`CLAUDE.md` before 1 January 2027).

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
