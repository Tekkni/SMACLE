# The full state on 31 December 2026

Kept word for word from `CLAUDE.md` (called `AGENTS.md` since 1 January 2027), which now holds a short version. A
record of that day: it is not updated; newer versions are in the changelog and in `AGENTS.md`. Its "Parked ideas" are
now in `docs/IDEAS.md`.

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
