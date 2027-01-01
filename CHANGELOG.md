# SMACLE - changelog

Version numbers: MAJOR.MINOR.PATCH
- PATCH: a fix or small change
- MINOR: a new capability (PATCH starts again at 0)
- MAJOR: 0.x versions were work in progress; the repository went public with a 0.98.x version (the author, 12 December
  2026); 1.0.0 (18 December 2026) was the author's decision, and so is every later MAJOR version. Within a MAJOR version
  the launch contract (`docs/DEVELOPER_BRIEF.md`, "Package mode") does not change

## 1.9.2 - 1 January 2027
A race on the comparison page, found by the browser checks on GitHub (1 January 2027: `tests/test_xyz.py` failed there
with 4 seeds sent where the test had chosen 1).
- Fixed: when the comparison page opens, it asks for its lists once. The status polling answered first while the lists
  were still on their way, and the page asked a second time; both answers set the page's fields, so the second one put
  the kept settings back over a change made in between (Seeds, and any other field of the page). Now a call while the
  first look is still running joins it instead of asking again (`smacle_pages.py`, `loadOptions`).
- Also: two comments in `smacle.py` that still said CLAUDE.md and Claude now say AGENTS.md and the assistant.
- Tested: a new browser check in `tests/test_xyz.py` (`once_steps`) holds the first lists answer back, lets the status
  answer first, changes Seeds to 1, and checks that the page asked once and Seeds stayed 1. Before the fix it failed
  (`asked` 2, `seeds` 4); after the fix the browser checks pass locally (Playwright and Chromium on Windows); the
  suite runs on GitHub. **Not seen on a real instance**; nothing on the instance or on the server's side changed.

## 1.9.1 - 31 December 2026
A video made in Stability Matrix's Inference was lost (seen by the author on a real instance, the same day).
- What happened: SMACLE's own screen was open beside the launcher and brought home what was older than 10 seconds. A
  video that ComfyUI was still saving was an empty file (0 bytes). The empty copy "matched", so SMACLE said it had
  brought it home and removed it on the instance, and Inference got "404 Not Found". That broke the promise that an
  output goes only when the copy on the PC is complete. The fault was not new: since at least 0.67.0 files came home
  after 10 seconds without a look at ComfyUI's queue (read in the history).
- Fixed: nothing is brought home or removed while ComfyUI has a running or waiting job, or does not answer. It is asked
  after the files are listed and again before they are removed; a file written again in between is kept.
- Fixed: an empty file is never brought home or removed. In Generate, "Via the instance", an image that arrives empty is
  not saved, shown or removed, and the screen says so.
- Changed: a file comes home when it is at least a minute old (was 10 seconds), so that a launcher can fetch its own
  result first.
- Changed: "Bring images home" says why nothing was taken, and "removed" only after the instance confirmed it.
- What you may notice: images made outside SMACLE Generate come home only once ComfyUI has no work left, so with a long
  queue after the whole queue. With ComfyUI stopped or crashed the button takes nothing; start ComfyUI again first.
- Known: a custom node that keeps writing after its job is guarded only by the minute and the empty-file check; an
  empty file stays on the instance, unmentioned, until "Delete images on instance"; an instance stopped during a job or
  shortly after it can still hold images; "Delete images on instance" removes without looking at the queue (you confirm
  it first).
- Tested with a simulated instance (the shell commands really run, against a stand-in for ComfyUI's queue); the job
  queue is read in ComfyUI's source (SOURCE_REFERENCES 124). The matching checks went into the suite on 1 January 2027
  (`tests/test_vast_folders.py`, `tests/test_security.py`); the suite runs on GitHub. **Not yet run on a real
  instance.**

## 1.9.0 - 31 December 2026
Four things from the list of open points, the author's choice.
- Fixed (review item A6): saving a Vast.ai key that does not work no longer removes the key SMACLE had. The new key is
  checked by itself, past the key in use, `VAST_API_KEY` and the remembered instances, and takes the old one's place
  only when Vast.ai accepts it. "Did not accept" is said only for error 401 or 403; anything else is "could not
  check". Vast.ai's own error text is no longer shown here, as it could repeat the key. The screen shows the key box
  only while no key is set, so the old fault was hard to reach by ordinary clicking (a tab opened before the key was
  set); for the same reason there is still no way on the screen to replace a key.
- Changed: SMACLE Generate's "Get models from Civitai" card asks Civitai nothing until you click or change something in
  it. The card says what a click does, and that a saved Civitai key goes along. Go and Enter now search; of two quick
  clicks the last one counts.
- Changed: the notice and the switch for looking up unknown checkpoints say that it is part of how SMACLE works, and
  why. "Stability Matrix" is gone from that text.
- Changed: "Your instances" stands above Set-up, Automatic stop and ComfyUI extras. While the API key, the SSH key or
  the SSH tools are still missing, Set-up stays on top.
- Tested with a simulated Vast.ai and Civitai, the pages in a real browser there. 1342 checks in the whole suite.
  Not seen: what the real Vast.ai answers to a wrong key.
- **Seen** (31 December, on the author's Windows PC with a rented instance; by the assistant in the built-in browser with
  the author's permission; it read `terminal.txt`): the start line of 1.9.0 and the tunnel; "Your instances" above
  Set-up; the new words at the look-up switch; in Generate the Civitai card showing its explanation and no results, the
  page having asked only for what SMACLE already has; after one click on Search, 20 results and the full list of base
  models.
- **Not yet seen:** a wrong or missing key on a real account (the card order then, and the refused key), "My
  favourites" and Go, the look-up notice.

## 1.8.0 - 31 December 2026
The comparison page has settings of its own (the author: SMACLE Generate is the engine, not the source). He could not
get 832 x 1216 there: a size saved for a type gave only its number of pixels, in the shape of Generate's 1024 x 1024,
so 1008 x 1008 was made, and nothing on the page said what came out.
- New on the comparison page: size, Scale, first seed, LoRAs, upscaler and hires fix; for text encoders also the
  checkpoint, encoder type, VAE and sampler settings. SMACLE keeps them on this PC, never a prompt. The upscaler and
  hires fix start off each time, as in Generate.
- New: "Copy Generate's settings and prompts".
- Changed: nothing on the page follows Generate by itself any more. The two prompt boxes are still filled once when the
  page opens. Where the images go and what is saved inside them stays Generate's, and the page says which.
- Changed: each type's block says the size that is sent, with a button to give the page a saved size.
- Changed: a saved size within 10% of the page's number of pixels leaves the page's size alone. With 1024 x 1024 saved
  for a type and 832 x 1216 on the page, 1.7.1 made 848 x 1232; this makes 832 x 1216. So a set-up with saved sizes can
  give a slightly different size than before. A clearly different saved size (512 x 512, say) still counts, and the
  page's Scale does not count for it.
- Fixed before the release: the line under **Seeds** did not follow a change of their number (seen on the real
  instance with the first build; the fix is seen only with a simulated instance).
- Known: the seed of a dropped picture is rounded when it is above about 9 million billion, as before (seen in the
  tests, not on a real picture); SMACLE's own random seeds stay below that. With two comparison pages open, the last
  change is the one kept (read in the code, not tried).
- Tested with a simulated instance, the pages also in a real browser there. 1299 checks in the whole suite.
- **Seen** on a real instance on 31 December (RTX PRO 4500 Blackwell; by the assistant with the author's permission; it
  read `terminal.txt`): the "is up:" line with this version's files (77907619, pages 28f514b3); a size changed in
  Generate did not change the page; the copy button took that size from an open Generate tab, and without one what
  SMACLE remembers of Generate (updated at a Generate, not by typing), saying so; a blind run of 4 Anima checkpoints
  with 2 seeds at 832 x 1216 made all 8 images in that size, and the log held no prompt.
- **Not yet seen:** a saved size, LoRAs, upscaler or hires fix on this page, the text encoder comparisons, the "Give
  every type" buttons and a dropped picture.

## 1.7.1 - 31 December 2026
SMACLE now asks ComfyUI under `/api` (review item 16b).
- Changed: every request to ComfyUI, through the tunnel and in the commands on the instance, uses the `/api` form of
  the route. ComfyUI 0.50.0 logs a deprecation warning for the old form and says those routes will be removed; it names
  no date (SOURCE_REFERENCES 123). The `/api` form also exists in 0.46.0 and much older versions, so there is no
  fallback. Nothing changes on screen.
- This matters most for the automatic stop, which looks at ComfyUI's queue: an old route that is gone would read as
  "nothing to do", and a busy instance could be stopped.
- Tested: `tests/test_core.py` plays a ComfyUI that answers only under `/api` and runs SMACLE's real shell commands
  against it (13 new checks, 11 of the file's checks red with the 1.7.0 code), and a check on the source keeps an old
  route from coming back. 1260 checks in the whole suite.
- Not changed, noted while testing: a reply that is not a queue, such as "404", still counts as idle for the automatic
  stop.
- **Seen** (31 December, RTX PRO 4500 Blackwell, ComfyUI 0.46.0; by the author and by the assistant in the built-in
  browser; the assistant read `terminal.txt`): the "is up:" line with the released files; Generate with images straight
  to this PC, one with a hires pass; one image "Via the instance", which arrived on the PC and then answered "not found"
  on the instance; Stop on a batch of six, after which ComfyUI's queue was empty; KoboldCpp ready.
- **Seen** (the same day, by the assistant on the author's screen with his permission): the automatic stop reading the
  queue, switched on at 720 minutes for the test and off again afterwards. With nothing queued the instance counted as
  idle and ComfyUI had answered; during about three minutes of generating it did not count as idle; afterwards the idle
  time started again at 0.
- **Not yet seen:** an actual automatic stop with 1.7.1, "Restart ComfyUI", an attention restart, package mode,
  ComfyUI 0.50.0 or newer.

## 1.7.0 - 30 December 2026
KoboldCpp models can be deleted from the instance, without deleting the whole instance (the author asked for it).
- New: **Show downloaded models** on the KoboldCpp card lists the models in `/workspace/kobold/models` on the chosen
  instance with their sizes and the free disk space there. SMACLE looks only when you click, and after a delete.
- New: **Delete on instance** per file, after a question that names the file, its size and the instance and says that
  the next Start with that model downloads it again. Unfinished downloads (`.part`) can be deleted too.
- A file is not deleted while the running KoboldCpp uses it, while a start is under way on that instance, or while any
  KoboldCpp download runs there (then none can be deleted). The check and the delete are one command on the instance.
- "Deleted" is said only after the instance looked and the file was gone. Without a usable answer SMACLE says that the
  file may be gone or still be there.
- Only files with a name a download of SMACLE's could have given them are listed and can be deleted; other items in the
  folder are only counted, and the KoboldCpp program itself stays.
- Changed: the question of **Forget this link** points to the new list.
- Known: with two SMACLE windows, one can delete a model just as the other starts it; that start then fails. A delete
  that takes longer than 100 seconds may still finish afterwards. Older, not changed: the download and KoboldCpp
  process numbers kept on the instance are trusted as numbers, so after a restart of the instance another program with
  that number would make SMACLE refuse the delete, and Stop would end it (read in the code, not tried).
- Tested: `tests/test_kobold.py` (95 checks, 35 of them new), 1247 checks in the whole suite, with the instance as a
  local bash with real files; the card in a headless browser against made-up instances and made-up models.
- **Seen** on a real instance on 31 December, by the author with 1.8.0 running (the assistant read `terminal.txt`):
  Stop KoboldCpp, then one downloaded model deleted (4.48 GB; "deleted" is logged only on the instance's answer).
- **Not yet seen:** a refused delete (model in use, a download running) and deleting an unfinished download.

## 1.6.0 - 27 December 2026
The full-size view on the comparison page can zoom, to judge hands, eyes and other details (the author: it was too
static).
- New: **Zoom** from the whole image to 4x: a slider under the image, the mouse wheel over the image (towards the
  pointer), or `]` in and `[` out (with or without Ctrl). `0` or a double click on the slider shows the whole image.
- New: zoomed in, a hand cursor; drag to move the picture. A click without dragging still puts a mark, on the spot in
  the picture; marks move with the picture and keep their own size.
- New: going to another image with the arrow keys keeps zoom and position, so the same detail can be compared across
  models; another image you click (in the grid or the small position map) starts as a whole image again (the author).
- Changed: **Side by side / Below each other** is now also there with one prompt and several seeds without CFG steps,
  so the seeds can stand next to each other (the author, with a small comparison). Below is as it was. Side by side the
  texts say "block" where one row used to be meant. The choice is the same remembered one as for several prompts.
- New: **Show the names anyway**, only after **Stop this comparison** (or a run that ended early) on a blind comparison
  with rows still to pick. It asks first. The locked **Show which is which** button is unchanged.
- Changed: in the view over the grid the panel is a little wider and the image a little lower, so a standing image's
  panel fits the window.
- Fixed: Generate's opt-in quality prompts added the advised block in front of a prompt that already started with those
  tags (for example from a dropped picture), so they stood there twice. It now adds nothing, and says which advised
  tags are not in your text.
- Known: a block of another model that is already in the box after a reload or a drop stays when you change to a model
  that advises its own; a weighted tag such as `(masterpiece:1.2)` is not seen as that tag. In the "why" field of a
  mark, `[`, `]` and `0` are typed as text.
- Tested: `tests/test_xyz.py` (225 checks), `tests/test_bases.py` (46), 1212 checks in the whole suite; the page in a
  headless browser against a made-up instance with generated pictures.
- **Seen** (27 December, RTX 3080 Ti, Windows, before the release): by the author with a real mouse, zooming works as
  it should and the arrow keys keep the zoom; by the assistant in the built-in browser, **Show the names anyway**
  appears after **Stop this comparison**, next to the locked button. The quality prompt fix was tried by the author on
  his PC: a dropped picture's prompt was left as it was, with the missing tag named. Later that evening: the author
  clicked **Show the names anyway** and the names and tally appeared; the assistant saw the seeds side by side (4 seeds,
  3 checkpoints, 1920 px: the images are under 100 px wide, as each block repeats the prompt and seed column).
- **Not yet seen:** the reset at a click on another image, a trackpad, other browsers than the two named.

## 1.5.0 - 27 December 2026
The comparison page's settings stand with their type, where you choose the type's text encoder.
- Changed: each type's block has its own **Sampler, Scheduler, Steps, CFG and CLIP skip**, filled in beforehand (what you
  saved for the type, else SMACLE's starting settings, else Generate's), with a line saying where they come from. What
  stands there is what is sent. A box you changed stays; **Back to the starting values** undoes it.
- Changed: the choice "Each with its own settings / Same for all" is gone. One button, **Give every type Generate's
  settings** (or "the picture's" after a drop), fills every block.
- New: **Save for this type** keeps the five in the same place as Generate's custom checkpoint settings, on your click.
- New: ticks in a block for checkpoints with their own saved settings (on), SMACLE's turbo starting settings for turbo
  files, and the size saved for the type; each shown only where it applies.
- Changed: **CFG in steps** is chosen per type. Rows are "CFG step 1", "CFG step 2"; while the names are hidden no value
  is shown, and after "Show which is which" each image has its CFG under it. A type with fewer steps leaves places empty.
- Changed: a dropped picture still fills prompts, seed, LoRAs, size, hires fix and upscaler; it changes a type's boxes
  only when you press the button.
- New: a clearly framed **drop zone** that lights up while a file is over the page, and two hints framed in blue until you
  press **Got it** (remembered in this browser).
- New: a warning when the LoRAs would also go to checkpoints of another type.
- New: per type a tick **Send the negative prompt**, on by default; off means an empty negative prompt for that type. Next
  to it what the type's model card says, where it says something. At CFG 1 the page says that ComfyUI does not use the
  negative prompt (`docs/SOURCE_REFERENCES.md` 121; not for the `cfg_pp` samplers or a hires pass with another CFG). Not
  saved by "Save for this type".
- Changed: while the names are hidden the ticker shows the GPU, a percentage and the attention only.
- Known: when the types do not have the same number of CFG steps, the empty places show which letters belong together, so
  that comparison is not fully blind (the page says so before Start). Older and unchanged: SMACLE Generate's own screen
  shows the step number, the image files carry their settings, and arrival speed can be timed by eye.
- Tested: `tests/test_xyz.py` (179 checks), 1159 checks in the whole suite; against a made-up instance in a headless
  browser.
- **Seen on 27 December 2026** (RTX 3080 Ti, Windows; by the assistant with the author's permission, with a picture the
  author gave as the subject): a drop made by a script with the picture's metadata filled prompts, seed, size, hires fix
  and upscaler and left the type boxes; **Give every type the picture's settings** and **Back to the starting values**; a
  blind run of 2 Anima and 1 Illustrious checkpoint, each type with its own settings and parts (the speed lines agree),
  the ticker with a percentage only, a pick and the reveal; a blind run with CFG 3 and 4 for Anima ("CFG step 1 / 2", the
  empty place and the warning before Start); a run with the names shown with CFG under each image, and **What was sent**
  saying "not sent: switched off for this type" for Illustrious and "sent" for Anima. The second of these runs with an
  unreleased fix for Generate's quality prompts in `smacle_pages.py`, which does not touch this page.
- **Not yet seen:** **Save for this type**, a size saved for a type, the turbo tick at work, the CFG 1 note, the LoRA
  warning, the drop zone lighting up, a picture dragged in from Explorer on this version.

## 1.4.0 - 27 December 2026
The comparison page is easier to read and judge (round 2 of the XYZ plan).
- New: **Side by side** or **Below each other** above the grid, for the blocks of a crossed comparison, or for the
  prompts (or seeds). The choice is kept in this browser.
- New: on a window at least 1400 px wide the full-size view **stands beside the grid**. It says where the image is
  (column, row, block), shows a small map you can click, and outlines the image in the grid.
- New: **You judge on** (optional, 60 characters at most), shown while you pick, with the result and on the sheet with
  your picks. Held in memory only, never logged or saved.
- Changed: after "Show which is which" a short table (picks, marks, images without a mark) with only what got any, instead of
  a long list of every pair and file name. While you pick it is one line.
- Changed: it says that a row is one prompt with one seed (and one CFG) and that you pick the best of all its images.
- Changed: an image is at most about three quarters of the window high, so a whole row fits; the checkpoint lists use
  several columns; every column is equally wide, with a gap between blocks, in the saved sheet too.
- Fixed: an upscale model's tiles were counted as a hires pass in the speed line (ComfyUI sends the same progress
  message for them, `docs/SOURCE_REFERENCES.md` 120). SMACLE now counts only its own sampling nodes.
- Fixed: the ticker showed the last image's time and speed while the next one was still loading (SMACLE Generate too).
- Fixed: after **Stop this comparison** the places never made now say "not made", and rows without anything to choose
  no longer keep "Show which is which" locked.
- Changed: names in the grid, the tally and the caption are put in as text only.
- Known (there before, read in the code by the coding assistant, not tried): with "Each with its own settings", a
  checkpoint whose saved size differs by a few pixels shows its own shape at full size, which can give it away.
- Tested: `tests/test_xyz.py` (117 checks), `tests/test_speed.py` (19), 1097 checks in the whole suite; the page and the
  saved sheet in a headless browser against a made-up instance with plain-colour pictures.
- Seen on 27 December on a real instance (RTX 3080 Ti, Windows), by the assistant in the desktop app's browser pane
  with the author's permission, the window set to 1920 x 1080:
  - A blind "Same for all" comparison of 2 checkpoints crossed with 2 text encoders, 2 seeds, upscaled (8 images). Side
    by side and below each other, the choice remembered; all images equally wide; below each other 76% of the window high.
  - The full-size view beside the grid, with the outline, the position and the small map; arrows, Shift, Ctrl, F and
    Esc (key events made by a script); "You judge on"; one line while picking, the short table after the names.
  - `terminal.txt`: "upscaled with" in all 8 speed lines and no "hires pass"; no errors and no prompt.
  - The ticker began a new "elapsed" at the start. A comparison stopped at 1 of 4 showed "not made" in the other three.
- Seen then, not changed: "No picks: 2." in the tally means text encoder 2 and reads like two rows; during the upscale
  the ticker showed "step 0/1" for a moment; with names of one and two lines the column headings are not level.
- **Still not seen:** the saved sheet, the view over the grid in a window narrower than 1400 px, the blocks per prompt,
  and the author's own browser.

## 1.3.0 - 27 December 2026
The comparison has a page of its own, "XYZ" (the author's wish: one prompt through all checkpoints, with CFG in steps).
- New: the Compare card in Generate is now a button to the comparison page, which holds both the set-up and the results
  and uses the full width of the window.
- New: checkpoints are listed by type (Anima, Illustrious and so on), each group folding open, with its own tick box,
  text encoder, encoder type and VAE. **All checkpoints** ticks everything. A checkpoint whose type misses something is
  not made and shows as N/A with the reason; the rest runs.
- New: **Each with its own settings** (your saved settings for that model, else for its type, else SMACLE's starting
  settings, else Generate's) or **Same for all**. After "Show which is which", **What was sent** shows per column the settings and
  prompts that were used.
- New: **CFG in steps** (from, to, step; at most 10 values), as rows of the grid.
- New: per type a visible box for quality tags before your prompt and your negative prompt, empty until you tick it.
- New: **Stop this comparison**, which removes only that comparison's own jobs.
- New: **drop a picture (PNG) on the comparison page** and its prompt, negative prompt, settings, seed and LoRAs are
  filled in; never its checkpoint, text encoder or VAE. Until "Take Generate's prompts and settings again", nothing
  from SMACLE Generate changes them, and the page says the fields come from the image. A picture of a comparison that is
  still blind gives only what its whole row shares, so it does not say which checkpoint made it.
- New: the ticker of SMACLE Generate (GPU, VRAM, it/s, ETA) stands under the comparison. While an "Each with its own
  settings" comparison is blind it shows a percentage, not the number of steps.
- Changed: up to 200 images (was 64) and no limit of 12 checkpoints; above 64 the page asks again with the number.
- Fixed: the grid received only the last 60 images; a blind comparison could be guessed from the order in which columns
  filled and files were numbered (it is now made in the random order of the letters); the comparison page started an
  extra refresh loop at every window resize; a script error when an image arrived just after the full-size view closed.
- Known: blind holds on the page, not in the log: the speed lines in `terminal.txt` name the models in the order they
  were made. LoRAs from Generate go to every checkpoint, also of another type (the page says so). A checkpoint of
  unknown type runs with the parts inside the file. The speed and time left on the ticker can still hint in a blind
  comparison, and SMACLE Generate shows the step number while one runs. A blind picture moved out of the outputs folder
  and then dropped shows its own settings (no model name).
- Tested: `tests/test_xyz.py` (89 checks), 1062 checks in the whole suite; the page and the saved sheet in a headless
  browser against a made-up instance with plain-colour pictures.
- Seen later on 27 December, on a real instance (RTX 3080 Ti, Windows), by the assistant with the author's permission,
  with the first build of 1.3.0 (before the drop, the ticker and the new name): one prompt through all 15 checkpoints
  on the instance (14 Anima, 1 Illustrious), "Same for all", blind, 1248 x 1824. All 15 came in, and each image carries
  the parts of its group (the Illustrious one its checkpoint's own encoder and VAE); `terminal.txt` showed no errors
  and not the prompt. **The Illustrious image was a flat grey.** It was made with settings picked for Anima
  (gradient_estimation, bong_tangent); that this is the cause is not established.
  **Not seen then:** CFG in steps, Stop, "Each with its own settings", the text encoder comparisons, the drop, the ticker.
- Seen on 27 December with the final build of 1.3.0, on the same kind of instance, by the assistant in the desktop
  app's browser pane with the author's permission:
  - The drop, with a picture the author had made with SMACLE. The drop was made by a script on the page, with a file
    holding only the picture's workflow text, not dragged from Explorer. Both prompts arrived exactly as in the picture
    (compared by SHA256), with its sampler, scheduler, steps, CFG, seed, size and upscaler. "Take Generate's prompts
    and settings again" switched back.
  - A blind "Same for all" comparison of 2 checkpoints with those settings: both images came in, upscaled.
  - 3 checkpoints at CFG 4, 4.5 and 5, "Each with its own settings": each group showed the settings it would use (saved
    type settings for Anima, SMACLE's starting settings for Illustrious). **Stop this comparison** at 7 of 9 removed the
    other 2 jobs. The ticker followed the steps. The Illustrious image was a normal picture this time.
  - `terminal.txt`: no errors and no prompt.
- Known, seen then: the speed line in `terminal.txt` names a "hires pass" of 6 steps where there was only an upscale
  model (the workflow that was sent has one sampler; suspicion: the upscaler's tiles are counted). After Stop, the cells that were not made still show "…". At the start of a
  comparison the ticker showed an old "elapsed" time for a few seconds (seen once).
  **Still not seen:** the text encoder comparisons, a file dragged in from Explorer, a dropped picture of a blind
  comparison, the ticker's percentage during a blind "Each with its own settings" run.

## 1.2.0 - 26 December 2026
A ready-made text about an image, to copy into a Discord or Tweakers message (the author's wish).
- New: **Discord post** under the shown image in SMACLE Generate. A box shows the text (checkpoint and LoRAs with a
  link to their model page where this PC knows one, seed, steps, CFG, sampler, size, and what else was used) with a
  **Copy** button. SMACLE sends nothing and asks nothing online; you paste the text and add the image yourself. A text
  longer than Discord's 2000 characters comes in parts, each with its own Copy button.
- New: **Tweakers post**, in the forum's own codes, when SMACLE is started with `smacle-tnet.bat`.
- Your prompt is in the text only when you tick **Include the prompt**, which is off every time the box opens (the
  author's exception to rule 5, for these buttons only).
- Links are built new, only to a Civitai model page or a Hugging Face repository; a stored or pasted address never gets
  into a post (it can carry a token). An image of a blind comparison gives no post while the names are hidden.
- To do this, SMACLE keeps the settings and prompts of the last 200 jobs in memory, never on disk (before, only for
  "Straight to this PC").
- New text under "Where your images go": SMACLE aims to leave none of your prompts, stories or generated images on
  the rented machine.
- Tested: 47 new checks (`tests/test_posts.py`), 973 checks in the whole suite; the box and its Copy button in a
  headless browser with made-up data. **Never pasted into the real Discord or Tweakers, not run on a real instance or
  on Windows** (`smacle-tnet.bat` included).
- Seen later on 26 December, by the author on Windows with a real instance (RTX 5080; the assistant read
  `terminal.txt` and his screenshot): 1.2.0 started with `smacle-tnet.bat`, the released files in the "is up:" line;
  a **Discord post** with the prompt ticked, pasted into the real Discord, showed the checkpoint with its link, seed,
  steps, CFG, sampler, size, text encoder, VAE and the prompt as a code block; he added the image himself. Then the
  **Tweakers post** of the same image, posted on the Gathering of Tweakers (his screenshot): the bold "Model:", the
  checkpoint as a link under its name, the list and the prompt in a quote showed as meant. Not seen: LoRAs or the
  other extras in a post, a post in parts, the blind-comparison refusal.

## 1.1.4 - 26 December 2026
Five fixes from the review of 1.1.3 by Stability Matrix's side (26 December).
- Fixed, images: an image on the instance is removed only when this PC holds the same content (SHA256). Before, a file
  with the same name and size counted as already home and was removed without being copied. This could happen to images
  from ComfyUI's own screen or from Inference, rarely with PNG; SMACLE Generate's names carry the date and time. The
  hash is of what arrived on this PC, not compared with one made on the instance.
- Fixed, token files: `civitai.hdr` and `hf.hdr` are now also removed when the tunnel opens (and at a package-mode
  start), just before an instance is stopped, and when SMACLE closes during a download. A download already running keeps
  going (the downloader reads the file once, at its start). A removal that gets no answer is tried again at a later one.
  On an instance that does not answer, Stop can take about 20 s longer, sometimes more. **Still open:** closing SMACLE's
  window with the X on Windows probably leaves the files until the next tunnel, package-mode start or Stop (not tried);
  the same after a crash.
- Fixed: "Delete images on instance" says "deleted" only after counting that nothing is left.
- Fixed, automatic stop: an installation SMACLE runs on the instance (node packs, SageAttention) counts as activity, for
  at most 30 minutes; after that one line in the log says it may be stuck.
- Fixed: Stop in Generate interrupts only Generate's own job, not one from Inference or ComfyUI's own screen
  (SOURCE_REFERENCES 116 and 117). With ComfyUI older than 0.3.57 a very small gap remains.
- Tested: 29 new checks (21 of them failed on 1.1.3), 926 checks in the whole suite. Everything simulated. **Not tried
  on a real instance, on Windows or with a real ComfyUI.**
- Seen, 26 December, by the assistant in `terminal.txt` on the author's PC: 1.1.4 up with the released files (20087138,
  pages 9addb34f, kobold f1368be2) on an RTX 5080, Generate jobs running. None of the five fixes was tried.
- Seen, 26 December, by the author (his screenshot; the image was made with 1.1.3 or 1.1.4, whose metadata code is the
  same): Civitai's upload page listed a SMACLE Generate image's MOSS checkpoint under Resources by itself, with the
  prompt, guidance, steps, sampler and seed. Not seen: an image with a LoRA.
- Seen, 26 December, by the assistant with the author's permission (SMACLE 1.2.0, which holds these fixes; RTX 5080,
  Windows): the content check. Three test pictures were saved through ComfyUI itself; the third had the same name and
  the same size (377 bytes) as the first and other content. SMACLE brought it home as `ComfyUI_00001_ (3).png`,
  removed it from the instance, and the file read back from the PC had its SHA256. Not seen: a copy that fails the
  check.
- Seen, the same day, the same way: "Delete images on instance" (19 temporary files, then 0 by SMACLE's own count,
  the "deleted" message and the log line). The click was made by a script on the page. Not seen: the message for
  files that are still there.
- Seen, the same day, the same way: Stop in Generate, both ways round, against a job sent straight to ComfyUI (not
  through Generate). That job kept running while Stop removed Generate's waiting one; and Stop interrupted Generate's
  running job (at step 8 of 30) while the other, waiting behind it, started next. The instance's ComfyUI was newer than
  0.3.57; the clicks were made by a script on the page. Not tried with a job from Inference itself.

## 1.1.3 - 25 December 2026
Eight small fixes, most of them from the read-through of 20 December.
- Fixed, KoboldCpp story file: after a start that failed or was cancelled, the file and its mark are removed from the
  instance (before, they stayed there). When that removal gets no answer (two tries), the error says the file may still be
  there and that Stop KoboldCpp removes it. It still stays when SMACLE is closed, or the instance is stopped or deleted,
  while a start is loading.
- Fixed, KoboldCpp tunnel: a tunnel that KoboldCpp does not answer through is closed, so port 5001 on this PC is free
  again. The message no longer names a number of seconds (the wait can be about two minutes).
- Fixed: "Stop KoboldCpp" goes to the instance chosen in the list, not to the one used last, and leaves a tunnel to
  another instance open.
- Fixed: a Hugging Face link that ends in `?download=true` is accepted (SOURCE_REFERENCES 115). Other query strings are
  still refused.
- Fixed: an instance number that is not plain digits is refused before it becomes part of a file name.
- Fixed: "Saved for this model." under the Custom checkpoint settings goes away when you choose another checkpoint.
- Fixed: in a Generate window of 901 to 980 px wide the prompt and the image could not be reached.
- Fixed: "Bringing images home failed" is written to the log once, not every half minute (an instance removed on
  Vast.ai's website had filled the author's log with 406 such lines). SMACLE keeps trying, and says it again when the
  reason changes or after it worked in between. The line "... could not be copied yet" can still repeat.
- Tested: 22 new checks (run against 1.1.2, 17 of them failed), 897 checks in the whole suite. Simulated: a local shell,
  made-up ssh processes, the page scripts in node; the Generate width and the message under the settings in a headless
  browser with made-up data. **Not tried on a real instance, on Windows or over a real SSH tunnel.**
- Seen, 25 December, by the assistant in the desktop app's browser pane on the author's screen and instance (RTX 5080,
  Windows, with his permission): the "is up:" line with the released files (e6265272, pages 2fb4e273, kobold f1368be2);
  Generate in an emulated window of 940 x 700 scrolls to the bottom; "Saved for this model." goes away at a change of
  checkpoint; a PromptGacha link ending in `?download=true` was accepted without a second saved entry, downloaded,
  KoboldCpp became ready and was stopped (`terminal.txt`). **Not seen:** the clean-up and the closed tunnel after a
  failed start, Stop with two instances, the refused instance number, the log line written once.

## 1.1.2 - 25 December 2026
- Changed, the automatic stop: an instance on which ComfyUI has not answered yet now gets at least **30 minutes**. Before,
  an instance that was still starting counted as idle and was stopped after your own number of minutes. It is still
  stopped in the end, because a broken instance costs money too. Once ComfyUI has answered, your own minutes apply as
  before, and they count from that first answer. A setting of 30 minutes or more works as it did.
  - Start, Stop and Delete in SMACLE, an automatic stop, and an instance seen as not running forget that ComfyUI had
    answered, so it gets the patience again.
- Changed: the automatic stop's log line has a time, and says when ComfyUI never answered (the instance may be very slow
  or broken). The Automatic stop card, the line per instance and the strip in Generate show the limit that applies.
- Known limits: a stop and start on Vast.ai's website that falls between two checks (about a minute) is not noticed, and
  your own minutes then apply. After SMACLE is restarted, or the automatic stop is switched off and on, an instance whose
  ComfyUI had already crashed gets up to 30 minutes once. An instance that needs more than 30 minutes to start, with no
  download running, is still stopped. "Restart ComfyUI" gets no extra patience. Package mode has no automatic stop.
- Tested: 23 new checks in `tests/test_core.py` (on the old code 34 passed, 16 failed; now 50 passed), 877 checks in the
  whole suite. Simulated: the real loop with a made-up clock, Vast.ai and SSH answers. **Not tried on a real instance or
  in a browser**, and how long a slow instance really takes to come up was not measured.

## 1.1.1 - 25 December 2026
- Fixed (security): the request that shows a result image (`/api/gen/image`) joined the asked path to the outputs folder
  and looked it up before checking it. On Windows a network path such as `//server/share/a.png` takes the folder's place,
  so the lookup would probably go to that server, and any website could send the request to a running SMACLE. This is a
  suspicion from the code: that Windows then really connects was not tried. Network paths, full paths, drive letters and
  device prefixes are now refused from the text alone, before anything looks at the disk. The old check stays behind it.
  Found while looking at two CodeQL alerts on these lines; the other thing they warn about (getting out of the folder with
  `../`) was already refused. The code is older than 1.1.0.
- Fixed (security), the same for two places where the file name comes from the instance: an image of a Generate job, and
  bringing images home. A hostile or broken instance could have sent such a name. It is now refused before anything on this
  PC is looked at; the file is not counted as copied and not removed from the instance, and the other images still come
  home. Generate says so in one log line, without the name. The same suspicion applies: not tried on Windows.
  - On Linux and macOS a few odd names that came home before now stay on the instance (`a:b.png`, or one starting with a
    backslash), because Windows' rules are used everywhere.
  - Bringing home tries a refused file again each round, so its "could not be copied yet" line repeats.
- Tested: 16 new checks in `tests/test_security.py` (red 51/4 and 55/8 passed/failed, green 63 passed), 854 checks in the
  whole suite. Simulated on Linux, with Python's own Windows path rules; the refusal itself was **not tried on Windows or
  a real instance**.
- Seen (25 December): CodeQL's next scan closed both alerts (the author, on GitHub). On a real instance (the author's
  Windows PC, RTX PRO 4000; the assistant read `terminal.txt`): 1.1.1 replaced the running 1.1.0, the "is up:" line with
  the released file's fingerprint (3b13b509), KoboldCpp ready, and seven Generate jobs with images straight to this PC,
  with no error line; the author ticked off his own check of the screen. Not in the log: an image made in ComfyUI's own
  screen coming home (no "Brought" line in that run).

## 1.1.0 - 25 December 2026
- New: **Replace**, next to "Add newer version" on a model that has a newer version on Civitai. A dialog first shows the
  old and the new version side by side (version, file, size, base model), warns when the new one is for another base model
  or looks like another kind of file, and says which sets it takes over. **Replace** then puts the new version in the old
  one's place in your list and in every set, ticked. Nothing is downloaded by it.
  - A tick box in that dialog, **off each time**: "Also delete the old file from the instance". The old file is deleted
    only after the new one is completely there (the download ended well, or a file that was there already matches
    Civitai's fingerprint; where Civitai gives no fingerprint, its size must fit). It happens once, on the instance where
    the new file arrives. It stays when the download fails or is stopped, when another entry in the list uses it, when
    another file there is a link to it, when the new file turns out to be another kind, or, with the fingerprint check
    switched on, when that check could not be done. "Keep the old file" on the row takes the wish back.
  - An entry that looks like an extra file of a version (a VAE or text encoder next to a checkpoint) is not replaced,
    with a message: the newer version's link gives the checkpoint.
- New: **Skip this version**, for a "newer" version that is meant for something else (a Turbo, another file format or
  another base model). It hides that one version for that entry only. SMACLE then shows the next one above yours in
  Civitai's list, if there is one; a later new version still shows. A grey line "Skipped: ... Show again" takes it back.
  Skips go along to the new entry on Replace and "Add newer version". The exported list does not hold them, so on another
  PC the version shows again.
- New: **Skip all**, beside it, for a model with a row of versions you do not want: one click hides every version that
  "Skip this version" would show one after the other, with one look at Civitai. The button says how many, for example
  "Skip all (6)", and is not there when it is only one; "Show again" takes them all back. A version put on Civitai after
  your last check is hidden too if it stands in that row at the moment of the click. When Civitai does not answer, only
  the version on the screen is skipped, and SMACLE says so. A "Skipped" line with more than four names shows three and
  "and N more", with the whole list when you hover over it.
- New: a **Type** filter next to Show and From (only the types that are in your list; not remembered). Select all and
  Deselect all work on what is shown, as with the other filters.
- New: the update line names the new version's base model, with a warning when yours is another one.
- Fixed: a newer version whose file has the same name as the old one could not be told apart on the instance (the download
  was refused as another file under the same name, and the list showed the new entry as already there). "Add newer version"
  and Replace now add Civitai's version number to a name that is in use, and say so. "Add newer version" also no longer
  adds a version that is already in your list.
- New: **Visit this link** on the KoboldCpp card, for a saved Hugging Face link of your own: it opens the model's page in a
  new tab. Nothing is downloaded.
- Still open: "Add newer version" on an entry that is an extra file (a VAE, say) still adds the checkpoint under that type,
  as before. After Replace without the tick box the old file has no entry in the list any more, so there is no "Delete on
  instance" button for it.
- Tested: 104 checks in the new `tests/test_updates.py` (the unchanged 1.0.3 passed 1 and failed 7 of them before it
  stopped) and new checks in `tests/test_kobold.py` (46 in all); 838 checks in the whole suite. The screens were looked at
  in a headless browser with made-up models. The checks are simulated only: the instance was a local shell and Civitai a stand-in.
  **They do not cover a real instance, the real Civitai or Windows**; what the author has seen is below. That the old file
  is really deleted over the SSH connection, and how long the look through `models/` takes there, is for him to see.

- Seen on a real instance (25 December, the author, 1.1.0 running on an RTX PRO 4000; the assistant read `terminal.txt`
  and looked at the screen): the "is up:" line with "SMACLE 1.1.0" and the three file parts; "Check for updates" on his
  own list (111 Civitai models, 16 newer versions); the update line with the new version's base model ("Turbo v1 for
  Anima", after that check; a notice kept from 1.0.3 had no base model until it); the Type filter's choices; KoboldCpp
  ready, with its tunnel, on that card. Later the same
  evening (the author's screenshot): the "another base model" warning on an update line (a newer version for MiniMax H3
  on an entry for Wan Video 2.2 I2V-A14B). Then, with the real Civitai (the author's screenshots): **Skip this
  version** on NoobAI-XL Epsilon-pred 1.1, which showed the V-Pred versions one by one (after five skips "V-Pred-0.5"),
  with the grey "Skipped: ..." line and its "Show again" button. That row is why "Skip all" was added the same evening.
  After "Skip all" was built, the author: it works. His screenshots show a Wan 2.2 LoRA entry with six skipped versions
  on the short "Skipped: ... and 3 more" line, "Turbo v1" skipped on an Anima checkpoint, and a plain "Skip all" (no
  number) on a notice from before the number existed. Not seen: the number on the button, the hover list, "Show again"
  used, Replace itself, the delete of an old file, the filtering, "Visit this link" (Replace and the delete: seen later
  that day, below).
- Seen (25 December, the author, SMACLE 1.1.2 on an RTX 5080, his screenshots; the assistant read `terminal.txt`):
  **Replace** with the delete tick, on a small LoRA whose newer version is for another base model. The dialog showed both
  versions, sizes and base models, the "another base model" warning and the two sets the model was in; then the new
  entry with "Once this file is completely on an instance, SMACLE deletes the old file ..." and "Keep the old file";
  after the download the log had the fingerprint match, "is on instance" and "deleted the old file ... (you ticked that
  at Replace)". Not seen: "Keep the old file" used, a refusal, an Early Access version, how long the look through
  `models/` takes (the log lines carry no time). Also "Show again": the author clicked it on his skipped versions
  (his word; SMACLE does not log it); in the list afterwards, as the assistant read it on the screen, no "Skipped:"
  line was left and the notices were offered again.
- Seen (25 December, the assistant on the author's screen with his permission, SMACLE 1.1.2): the Type filter in use
  ("LoRA" showed 56 models, "VAE" only VAEs); "Check for updates" on 108 Civitai models ("nothing newer, apart from the
  versions you skipped"); on one Anima row "Show again", then the number on the button ("Skip all (3)") and "Skip all",
  which left the row as it was before. Not seen: the hover list.

## 1.0.3 - 21 December 2026
- Fixed: the token files could stay on the rented instance (A1 of the read-through of 20 December, rule 1). Before a
  download that needs a Civitai or Hugging Face token, SMACLE puts `civitai.hdr` and `hf.hdr` on the instance and takes
  them off again when the last download is done. But every Download click first took its instance out of the set
  (`_hdr["on"]`) that the clean-up works through, so a second click with only downloads that need no token, while the
  first was still running, left the clean-up with nothing to do and the files on the instance. Now `_hdr["placed"]`
  remembers every instance that got token files, or may have got them (it is filled before the upload, so an upload
  that fails half way counts too); only the clean-up empties it, and it takes both sets. The click still takes its
  instance out of `"on"`, so the next download that needs a token puts the current tokens up. Nothing else changed: the
  tokens still travel only over SSH's input, never on a command line, and the `rm` command is the same.
- Still open, found by the coding assistant when it read the code and not fixed here (nothing run; I confirmed that
  `_remove_token_headers` has a single call site, the end of the download worker): the clean-up's own `rm` can fail (no
  answer over SSH, the instance just stopped) and has no second try, and a stopped instance keeps its disk and so the
  files; closing SMACLE in the middle of a download leaves the files until another download ends; Stop and Delete of an
  instance do not remove them. Listed in `CLAUDE.md`, Known gaps.
- Tested: 2 new checks in `tests/test_core.py` (27 in all). Red without the fix (25 passed, 2 failed), green with it
  (27/0): a second click with only a tokenless download while the first, with a token, is still running now ends with
  exactly one `rm` of the token files (before: none); after a token upload that fails half way the clean-up still takes the
  instance in. The whole suite: 728 checks once this entry and `CLAUDE.md` carry 1.0.3 (`test_docs` was the one red
  before). Simulated: the download queue ran for real, with a stand-in for `_download_one` that, like the real one, only
  puts tokens up for Civitai and Hugging Face, and stand-ins for `remote_cmd` and `run_remote`. Not tested: a real
  instance, so that the files really are gone there is for the author to look at.
- Seen on a real instance (22 December, the author, 1.0.3 running; his screenshots of a terminal on the instance, and
  `terminal.txt`, which the assistant read): while downloads ran, `civitai.hdr` and `hf.hdr` were in `/root/.smacle/`,
  readable by root only. Then the case of the fix: one Civitai download running with nothing queued behind it, and
  "Download selected to instance" pressed a second time while the percentage counted up (the log does not record that
  click; it is the author's word). After the download the folder was empty. Not seen: the same with 1.0.2 on the
  instance (the failure was shown in the tests only).

## 1.0.2 - 20 December 2026
- Changed: `_safe_filename` (every file name from a website, a link or an imported list, and the model's place on the
  instance) now also drops every character of Unicode category `Cf` and the C1 controls U+0080 to U+009F. That takes
  away direction marks and overrides (U+202E, the classic way to make a file look like another type), zero-width
  characters and U+FEFF, so a saved name shows as what it is. Known side effect: `Cf` also holds U+200C, U+200D (needed
  in some languages and in emoji sequences) and the soft hyphen U+00AD, so a name with those changes too. Therefore, when
  a name really changed, one line in the log, once per run, without the name: "Note: invisible direction or zero-width
  characters were removed from a file name that came from outside ...". A name made only of such characters falls back
  as before. The author asked for this as prevention (20 December 2026: it may go in without his live test).
- Not changed: names that are only shown, never saved. The display names from Civitai and the file names that ComfyUI
  lists (Generate's model choice, the Compare lists and result pages) go through `esc()` only, so they can still show
  these characters; read in the code by the coding assistant, not seen on a screen (`CLAUDE.md`, the parked entry on
  invisible characters).
- Tested: 4 new checks in `tests/test_security.py` (47 in all): names with U+202E, U+200B, U+FEFF, a C1 control in the
  middle, direction isolates around a folder separator, U+200D and U+00AD come out clean; a name of only such characters
  falls back; exactly one log line, without the name; `_remote_path` is clean too; plain names (accents, Japanese) stay
  the same and log nothing. Red without the code (44 passed, 3 failed), green with it (47/0). The whole suite: 726
  checks once this entry and `CLAUDE.md` carry 1.0.2 (`test_docs` was the one red before). Not tested: on a real screen or
  a real instance.

## 1.0.1 - 20 December 2026
- Added: the author's Vast.ai referral link, next to the Ko-fi link, with the 3% said plainly (the author, 20 December
  2026, who allowed rule 8 one exception for this one link). Under the Ko-fi line at the bottom of the main screen and of
  SMACLE Generate (`KOFI_HTML`, the link in the constant `VAST_REF_URL`): "New to Vast.ai? Sign up through this link:
  Vast.ai then gives the author 3% of what you spend there as credit (optional; no bonus for you)." Also one sentence in
  the first-start window. The documents say the same (README, GETTING_STARTED step 1, the GitHub sponsor button in
  `.github/FUNDING.yml`). Vast.ai's referral page (read on 20 December 2026) says the referrer earns 3% of what the
  referred account spends, as referral credits, and names no bonus for the new user; it does not say what the link costs
  the user, so no text here claims that it costs nothing.
- It is a plain link the user may click. SMACLE opens nothing, applies nothing and sends nothing by itself (the rule
  that SMACLE does nothing automatic for the user without the user choosing it).
- Tested: 2 new checks in `tests/test_package.py` (the link and the 3% at the bottom of both pages and in the
  first-start window; the link written in two places only; no "costs you nothing" wording): red without the code
  (151 passed, 2 failed), green with it (153/0); the whole suite 722 checks once this entry and `CLAUDE.md` carry 1.0.1
  (`test_docs` was the one red before); one run of `test_compare.py` showed 1 failed check that did not come back in eight reruns (78/0 each), cause not found. Not tested: how the lines look in a real browser, and whether the link opens
  (page strings only).

## 1.0.0 - 18 December 2026
- The author's decision (18 December 2026): the version that brings KoboldCpp in, together with everything that was
  waiting, is 1.0.0. That does not say every open point is solved: Stability Matrix's Inference, the developers' items
  (B7, B12, B13), the Anima workflow choice and package mode started by a real launcher are still open or not seen
  (CLAUDE.md, "Open puzzles", and the brief). What 1.0.0 fixes is the launch contract: it does not change within 1.x.
- Added: KoboldCpp next to ComfyUI, in a third file that belongs with `smacle.py` and `smacle_pages.py`
  (`smacle_kobold.py`; without it SMACLE runs as before, without the KoboldCpp section). It comes from the author's own
  side track of 14 to 18 December, built in a separate copy of 0.99.2 and tried by him on a real instance. The main
  screen has a card "KoboldCpp: chat with a language model": choose a running instance, a model (four ready-made
  choices in `PRESETS`, or a direct https link to one .gguf file), a context size (8192 by default) and press Start.
  SMACLE looks at the instance over SSH, checks the free disk space, downloads KoboldCpp and the model there when they
  are not, starts KoboldCpp with `--host 127.0.0.1 --quiet --skiplauncher` (never `--remotetunnel`, never
  `--savedatafile`) on port 5001, and opens a private tunnel of its own, 127.0.0.1 on both sides, to KoboldAI Lite,
  KoboldCpp's chat page. In a window at least 1700 pixels wide Generate shows that page in a column on the right (a
  button hides it). No token is used for these downloads, so only models that can be fetched without signing in. Own
  links are checked (https, a host name, .gguf at the end, no query, no encoded slash), a Hugging Face `/blob/` link is
  turned into its `/resolve/` link, and at most 20 are remembered on this PC, each checked again when read; a link the
  user typed is never written to the log. A download is started detached and followed by polling; a file that does not
  start with the bytes GGUF (an HTML page saved under that name) is deleted, not loaded.
- Added, KoboldCpp is pinned (a program that is downloaded and run is not "the latest"): release v1.126.2, its
  URL, size and SHA256 are constants (`KOBOLD_VERSION`, `KOBOLD_BIN_SIZE`, `KOBOLD_BIN_SHA256`). After the download
  the instance runs `sha256sum -c`; a file that does not match is deleted, nothing is started, and the download log
  says why. A mark file with the SHA256 is left after a good check; a program without it counts as absent, and a
  KoboldCpp that runs without the mark is stopped and replaced. Moving to a newer release is a deliberate change (URL,
  size and SHA256 together, tried on a real instance first). Source: SOURCE_REFERENCES 104.
- Added, an optional story file (`--preloadstory`, option 3 of the author's choice): a "Story file" row in the card,
  the full path of a KoboldAI Lite save (.json, at most 2 MB, UTF-8, an object) on this PC. Only the path is kept in
  SMACLE's settings; the file is checked on this PC when it is chosen and again at Start (every message names only
  the file and its size, never anything from inside it), goes to the instance over the lasting SSH connection (the
  text travels base64-encoded through the shell's input, on no command line; owner-only permissions), and KoboldCpp
  starts with `--preloadstory`. KoboldCpp reads it once at start-up, so the file is removed as soon as KoboldCpp
  answers; what stays is a mark with its SHA256 and no text, so a next start with the same story can use the KoboldCpp
  that runs. A start without a story, and Stop, remove the folder and the mark. The author's decision on 18 December:
  such a file is the method, not content of the user's; what should not stay behind is what the user makes (Rule 7 in
  CLAUDE.md now says so). Source: SOURCE_REFERENCES 105.
- Changed, automatic stop: when ComfyUI is idle, SMACLE now also asks whether KoboldCpp is busy (a download or loading
  of its own, a generation running or waiting, or a request in the last 120 seconds), so a chat keeps the instance
  alive; when that cannot be read it does not stop on a guess. That is one more look over SSH per round.
  Source: SOURCE_REFERENCES 106.
- Changed, the "is up:" line: "(file XXXXXXXX, pages YYYYYYYY, kobold ZZZZZZZZ)", the third the first 8 hex digits of
  the SHA256 of `smacle_kobold.py` ("kobold missing" without it).
- Changed, four small points that waited in CLAUDE.md since 13 December: (1) the quality-prompt status line no longer
  says "nothing to fill in" next to "Took the advised block ... out", and "(your own text stays)" is left off when the
  box ended up empty; (2) the Custom checkpoint settings' two buttons say "Forget (this model)" and "Forget (<type>)",
  and the grey note under them is shorter; (3) package mode says "Tunnel closed. ComfyUI keeps running on the instance."
  without ssh's exit code (which showed as 4294967295 on Windows); the number goes only to `terminal.txt`, through a
  new `log_only()`; (4) a Scale that is not x1.00 is said plainly under the size ("the image is made at 1536 x 1536,
  not 1024 x 1024") and in the Model card, and the warning about repeated figures starts at x1.5 (it was above 1.5).
  Nothing is reset when the model changes: "we change nothing, we notify" (the author, 13 December).
- Changed, versioned now: the Custom checkpoint settings that were built on 13 December without a version (`096fca9`,
  `045b138`, `b228841`, `tests/test_checkpoint_settings.py`): a click on Save keeps sampler, scheduler, steps, CFG, CLIP
  skip, width and height per model type and per model on this PC; a click on Apply fills them in; a change of model
  only updates the card's line.
- Tested: the whole suite, 720 checks, all pass (the assistant that wrote this entry ran it itself, each file; before the
  documents said 1.0.0 `test_docs` had one failing check, the version line, as expected). New: `tests/test_kobold.py`,
  40 checks (stdlib, a temporary HOME, a simulated instance in a local bash with a fake `curl`): the command lines
  (host, port, `--quiet`, `--skiplauncher`, never `--remotetunnel` or `--savedatafile`), `pgrep` that does not find its
  own shell (run for real), the pin and the hash check (wrong, right, an old program without the mark, an HTML page
  instead of a .gguf), own links (3 good, 15 bad) and the two patterns, remembered links, the disk-space check, Stop and
  cancelling, the automatic stop's answers, no own link in the log, the story file (refusals, permissions 600 and 700
  checked in the simulation, removal after "up", reuse, change, none, a failed transfer starts nothing and says nothing
  of the text, a secret test string never in log, message or settings) and a start without `smacle_kobold.py`. Red
  first: for the pin, the hash check, the mark and "already running" 4 checks failed before the code (6 failed in all;
  two were errors in the test itself); for the story file the test stopped on the missing `STORY_MAX`; for the four small
  points a check failed first each time (2 for the Forget buttons, 1 for the tunnel sentence, 4 for the Scale; the number
  for the status line was not reported); `test_bases` is now 39, `test_checkpoint_settings` 32, `test_package` 151. `node --check` on the scripts of the pages is fine. The assistant that wrote this entry read the code diff.
- Seen on a real instance, before 1.0.0's changes: the author's side track ran KoboldCpp with a Gemma-4 E4B Q8 model
  (about 9 GB) on an RTX 3090 next to ComfyUI, VRAM about 11.4 of 24 GB while in use, with a character card and the Lite
  settings he likes; his start line in the log showed `quiet=True`, `host=127.0.0.1`, `remotetunnel=False`,
  `savedatafile=''`, and the log held time and token lines only, no prompt or card text (his status note of 18
  December, which the assistant read; the assistant did not see it run). That was the side-track copy of the code, not
  1.0.0's build.
- Seen later (the assistant read `terminal.txt` on 25 December; runs with 1.0.3 and later): the download of the program
  and a model finishing and KoboldCpp ready with its tunnel (in the code a failed SHA256 check deletes the program and
  stops), Start and Stop. Not seen there: the story file.
- Not seen, not checked at release: the pinned download and its SHA256 check on a real instance (the program was downloaded and
  hashed once by the coding assistant on 18 December, from the release page: size and SHA256 matched; it was not run);
  the story file on a real instance, and whether KoboldAI Lite takes the sampler settings out of such a file or accepts
  a loose Tavern card as a story (only a Lite save can be assumed; to be tried live); the KoboldCpp card and the chat
  column in a real browser (checked with `node --check` and as text only); the automatic stop with KoboldCpp; the 668 MB
  program on a GPU other than the author's; Windows paths for the story file with a space (the quotes of Windows' "Copy as
  path" are removed, nothing more was tried); whether a model that needs a Hugging Face token can be fetched (no: no token
  is sent). Known gap: if SMACLE is closed while a story-start is loading, the story file stays on the instance until the
  next Stop or Start.
- `PRESETS` offers four models, one with "Uncensored" in its name (`gemma4-12b-q4`), in a public repository. Decided by the author on
  18 December 2026: it stays (the user's own choice of model; what other users think of it is not the project's problem).
- Seen (25 December, the author's screenshot): the Scale warning in Generate at exactly x1.50.
- Seen (25 December, the author's screenshots, SMACLE 1.1.2 on an RTX 5080): the quality-prompt status line at the
  fill-in for a NoobAI checkpoint and at the change to a MOSS Image one ("Took the advised block of NoobAI out of the
  prompt. Took the advised block out of the negative prompt."), so 0.99.2's taking out of the block is seen too, and
  "Forget (this model)" beside "Forget (NoobAI)". Also seen there: "Saved for this model." stays under the card after a
  change of checkpoint (not fixed).
- Seen (25 December, the assistant on the author's screen with his permission, SMACLE 1.1.2 on an RTX 5080): a story file
  of 1.9 MB (made-up filler text) was put on the instance, KoboldCpp started, and KoboldAI Lite showed the text to its
  last line. Not seen: that the file is gone from the instance afterwards, or whether Lite takes sampler settings out of
  a story file. The chat column in
  Generate: seen by the author in his own browser on a wide window (his screenshot), with the story in it. In the desktop
  app's browser pane the column appeared but stayed empty inside; why is not established.

## 0.99.2 - 13 December 2026
- Changed (the author, 13 December, after his own recording and the assistant's test in the browser pane, where the
  NoobAI tags stayed on a MOSS Image prompt and the Pony score tags on a Z-Image one): with the opt-in tick on, a model
  that advises nothing for a box (MOSS Image's prompt, Krea 2's two boxes) or has no entry at all (Z-Image, SDXL,
  "Other / not sure") now takes SMACLE's own advised block of the model before out of that box. Only text that is
  exactly one of the shipped blocks, at the start of the box (with its empty line), goes, so also a block that was put
  there before the page was reloaded; the user's own text stays, and a block the user edited counts as the user's text.
  This is the removal that already happened where a card says "empty" (`qpFill`, new sixth parameter `known`), not a
  second one. With the tick off nothing happens, and nothing changes at send time (rule 5).
- Changed, the messages: "Took the advised block of NoobAI out of the prompt (your own text stays)." and "Took the
  advised block out of the negative prompt (your own text stays)." replace "emptied the negative prompt (the card
  advises none)", which read as if the user's text had gone too. "emptied" now only appears where the box held SMACLE's
  default prompt and the card says empty, and then ends "(the card advises an empty one)". A model without advice and
  nothing to take out gives no message, as before. Both parked items of 13 December in CLAUDE.md (the wording and the
  open question) are done.
- Tested: `tests/test_bases.py` 38 checks (was 35 with 3 failing on the new behaviour: NoobAI to MOSS Image, Pony to
  Z-Image, only a block in the box; seen failing first). The new section 8 runs the real functions in node with a
  made-up page: NoobAI to MOSS Image (both blocks go, own text and messages right), Pony to Z-Image also after a
  reload, a box holding only the block ends empty, an edited block stays, the tick off changes nothing, Illustrious
  again afterwards (also via Krea 2) fills without stacking, and with the sub-tick off the box with own text stays
  while the block that was put in goes. One existing check changed with the text: the label for taking out the own
  block is "removed", the label "cleared" stays for emptying the default prompt. The whole suite: 645 checks (the
  assistant ran it itself) and all pass once the documents say 0.99.2. `node --check` on the script of all five pages is
  fine. The assistant that wrote this entry read the code diff.
- Not seen: on the real screen or an instance (simulated in node, order of events set by hand). Not checked: Anima and
  Krea 2 on the screen. Known side effect, from the code, not tried: text that a user typed letter for letter the same as
  a shipped block, followed by an empty line, is also taken for SMACLE's block when a model without advice is chosen.

## 0.99.1 - 13 December 2026
- Fixed: on SMACLE Generate's stage a live preview that arrived late could take the place of the finished image. The
  picture then looked finished but was a preview: the cursor stayed an arrow, there was no "Click to see it full
  size", and a click did nothing until another thumbnail was clicked and the first one again (the author, 13 December:
  "the newest image does not always want to enlarge", then a screen recording). Cause, read in `smacle_pages.py` and
  reproduced in node: `showPreview` loads its picture asynchronously and, when its `onload` fired after `show()` had put
  the finished image on the stage, it found no live preview there and replaced the stage with the stale one. Now `show()`
  counts up `stageGen` and a preview asked for before that is dropped when it arrives. The first preview of a new job
  is asked for after the last `show()`, so it still replaces the previous finished image (a rule of "ignore previews
  while a finished image is shown" would have broken that, and was not used).
- Seen: the symptom, by the author on a screen recording on 13 December: right after a job the finished-looking image
  had an arrow cursor over it and a click did nothing; after clicking another thumbnail and the first one again the same
  picture had the magnifier cursor and opened full size; after the next job it worked at once. The cause itself was
  not seen in a browser: the order of events is set by hand in the test.
- Tested: new `tests/test_preview.py` (7 checks, seen failing first on 0.99.0 with 5 passed and 2 failed): the real
  `showPreview` and `show` in node, with a made-up stage, a made-up `Image` whose `onload` is fired by hand and timers
  that run on command. Failing first: a preview asked for before `show()` and loaded after it took the stage (a);
  a thumbnail click during a running job did not drop the preview already on its way (d). Already green and kept as
  guards: the first preview of a new job still replaces the previous finished image (b), the calm fade of two previews
  (c), the fade's timer after `show()` only removes the old preview and leaves the finished image (c2), nothing
  replaces the image while the preview is off, and the tooltip and the `/api/gen/image` limit in `fullSize` are still
  there. The workflow `.github/workflows/tests.yml` has a step for it. 641 checks in all, all passing once the
  documents say 0.99.1. `node --check` on the script of all five pages is fine. The assistant that wrote this entry
  read the code diff.
- Not changed, said in the agent's report: after a thumbnail click during a running job, the next preview of that job
  replaces the clicked image again (usually within a second), as it did before. For a live preview that is right, but
  someone who wants to look at an older image while a job runs will see it disappear.
- Seen (13 December, the author, in words after testing 0.99.1: "enlarging works now"; no recording of it, so no detail
  of which jobs or how many): the symptom did not come back. His `terminal.txt` shows seven jobs sent since the start of
  0.99.1 (file 379e2711, pages 73fe2fee), five finished with a speed line and one ended with a ComfyUI error that has
  nothing to do with the stage (see below). That the late preview was the cause is still the reading of the code and of
  the earlier recording; the fix was tried on a real screen, but a race that does not always happen is not proven gone
  by a few good runs.
- Not seen: the late-preview case itself after the fix (it did not have to happen), a real instance on Windows beyond this
  test.
- Noticed in the log, not part of this fix: the first job after the start (checkpoint v6, a Pony file) ended with "ComfyUI
  reported an error in KSampler: 'NoneType' object has no attribute 'shape'"; the next jobs with the same file ran. What the
  text encoder, encoder type and VAE fields held in that first job is not known (the screen recording before it showed those
  fields still on the MOSS Image choices when a Pony file was selected, see the parked item in CLAUDE.md); no cause is
  claimed. It happened a second time on 13 December, in the assistant's own test through the desktop app's browser pane
  (the first job after the start, an Illustrious checkpoint, text encoder and VAE empty, so "From the checkpoint"): ComfyUI's
  log, read on the logs page, ends in `comfy/model_base.py`, `encode_adm`, "'NoneType' object has no attribute 'shape'"
  (`clip_pooled` is None). The next job with the same settings ran, and so did three more (two of them gave the earlier
  result back at once, no speed line). So the encoder fields are not the whole explanation; the cause is not established.
- Seen on 13 December in that test (a real instance, but the clicks were page-level events from a script in the browser
  pane, not real mouse or keyboard input): 0.99.0's fill-in at the moment of ticking on (own text kept, the advised block
  put before it, the message "Advised quality prompts for Illustrious: filled in the prompt."), no stacking when the tick
  goes off and on again, the messages of the sub-tick being off ("... has your own text, so nothing was added. Switch on
  'Put them before my own text' ..."), and the finished image after a job: from `/api/gen/image`, magnifier cursor, "Click to
  see it full size", still so four seconds later, and a click opens the full-size view and Escape closes it (four finished
  jobs). Not seen: the late-preview case itself, real mouse events, Anima, Krea 2.

## 0.99.0 - 13 December 2026
- New: an opt-in tick in SMACLE Generate's Model card, "Fill in the advised quality prompts when I switch model type"
  (the author, 13 December 2026, with a sub-tick "Put them before my own text, with an empty line after them", on by
  default once the main tick is on). Both are off or on as the user leaves them and are kept with the other settings
  (`auto_prompts`, `auto_prompts_before`, a real true or false only).
  - When the base model of the chosen checkpoint changes (and the first time it is known after the page loads) the
    advised text goes into the Prompt and Negative prompt boxes on the screen, where the user sees it. Within one base
    model nothing happens, except that ticking the main tick on fills in at once for the checkpoint loaded now (added
    the same day, see "Changed the same day" below). The status line says in a sentence what was done ("filled in the
    prompt") and, when a box was left alone, why.
  - What goes in, from each model's own card where it gives one (`QUALITY_PROMPTS` in `smacle.py`; the line under the
    ticks says what is from the card and what is not): Illustrious `masterpiece, best quality, good quality,` (the v0.1
    card; v1.0's card gives none); Anima `best quality, score_7, newest, safe,` and the card's negative prompt; Pony
    the card's six score tags, negative empty; NoobAI the card's prefix and its 17-term negative prompt (SOURCE_REFERENCES
    97); Krea 2 nothing (plain sentences); MOSS Image no quality tags and an empty negative prompt. Other base models
    get no advice and the tick does nothing.
  - Your own text is never lost. With the sub-tick on the advised block goes before it with an empty line between; a box
    that is empty or still holds SMACLE's own default prompt is replaced instead. With the sub-tick off a box that has
    your text is left alone, and the status line says so and names the sub-tick. A block put in earlier is recognised at the start of the box and replaced, so switching
    back and forth never stacks. Where the card says "empty" the box is emptied only when it was empty, the default or
    our own block, never your text.
  - Nothing is added when a job is sent, nothing is in the workflow and nothing is logged: the prompt is not read by
    any code outside the page's fill-in (CLAUDE.md rule 5; the author's reading of it, 13 December: what the user
    switches on to have filled into the visible boxes is the user's own choice, not an injection).
- Changed: all-in-one checkpoints (a file or Civitai name with "aio" as a word, or "all in one" with spaces, dashes or
  underscores; `AIO_PATTERN`) no longer get a text encoder, encoder type and VAE filled in for them, and the amber note
  "This type needs its own text encoder" gives way to "This looks like an all-in-one file: it should carry its own text
  encoder and VAE, so leave both on 'From the checkpoint'." Other files that need their own parts keep the amber note,
  with one sentence added about all-in-one files. Nothing is reset: only the filling-in and the wording changed. Seen
  on 13 December in the author's log: a Z-Image Turbo all-in-one file ran in Generate with both on "From the
  checkpoint".
- Tested: 11 new checks in `tests/test_bases.py` (30 in all there), seen failing first on 0.98.5 (19 passed, 10
  failed): the pattern on file and Civitai names (true and false cases), both notes on the page, the shape and sources
  of the advice table, NoobAI's 17 terms, the value per base model, what the page is given, the two ticks' defaults,
  that only a true or false is kept, the ticks on the screen, the check that nothing at send time, in the workflow or in
  the speed line uses the advice or the ticks (it was already green on the old code and only guards), and the fill-in
  rule run in node without a page (14 cases: an empty box, the default box, own text with the sub-tick on and off,
  A to B to A without stacking, a block already there after a reload, no advice, "empty" with our block, with own
  text and with the default box, a block the user edited). One older check in `tests/test_image_settings.py` counted
  exactly two calls of `rememberFields()` in the page; it now names the two places that matter, because the ticks and
  the fill-in call it as well. `node --check` on the script of all five pages is fine. 630 checks in all, all passing
  once the documents say 0.99.0. NoobAI's list was compared by the coding assistant with the model's README (a copy
  dated 26 September 2026, read in two quoted pieces through a web summary, the same 17 terms in the same order);
  nobody saw the page itself word for word. The assistant that wrote this entry read the code diff.
- Changed the same day, after the first version (commit cfd0465, the author's decision of 13 December: "fill in at once"):
  - Ticking the main tick on fills in at once for the checkpoint that is loaded now, with the same rule and the
    sub-tick as it stands. Ticking it off, or changing the sub-tick, changes nothing in the boxes; on, off, on again
    does not stack (the block put in earlier is recognised at the start of the box). Before this the first version
    filled in only at the next change of base model, which the author thought would feel broken.
  - The status line says why a box was left alone: "Your prompt already has your own text, so nothing was added.
    Switch on 'Put them before my own text' to put the advice first." (and the same for the negative prompt). Where
    the card advises an empty box and the box holds your text: "... so it was left as it is (the card advises an
    empty one)". When both boxes were left alone the sub-tick sentence stands twice, once per box (not changed).
  - Tested: `tests/test_bases.py` went from 31 passed and 3 failed to 34 passed on the new code: ticking on with an
    empty box, with SMACLE's default prompt, with your own text and the sub-tick on; with your own text and the
    sub-tick off (both boxes untouched, the message names the sub-tick); on, off, on again without stacking;
    unticking and the sub-tick change nothing. Already green and kept as guards: no advice for the base model,
    `qpMaybe(null)`, and a change of base model still fills in. 634 checks in all with the documents at 0.99.0.
    All of it through the page's real functions run in node with a made-up document; not a real browser.
- Choices made while building, and what is not handled:
  - After a reload with the prompt kept (the "Forget my prompts" tick off), a box that still holds the advised block of
    an earlier, other base model is not recognised, so a new block can be put before it.
  - A block the user edited counts as the user's own text.
- Seen (13 December, by the author, on a screen recording of about 45 seconds; the assistant watched it frame by frame and
  read his `terminal.txt`, which shows 0.99.1 running with "file 379e2711, pages 73fe2fee", and the screen's header says
  version 0.99.1, so these are the 0.99.0 pieces as they stood in 0.99.1): the two ticks under the Model card, the line
  "Advised for ..." with its model card link, and the fill-in at a change of checkpoint, going Illustrious, NoobAI, MOSS
  Image, Pony, an all-in-one Z-Image, Illustrious and on. The advised block went before the author's own text with an
  empty line between, and going back to an earlier model replaced the block instead of stacking one on the other. The
  status line read: "filled in the prompt; filled in the negative prompt" (NoobAI), "emptied the negative prompt (the
  card advises none)" (MOSS Image), "filled in the prompt. Your negative prompt has your own text, so it was left as it
  is (the card advises an empty one)." (Pony), and with the sub-tick off "... Your negative prompt already has your own
  text, so nothing was added. Switch on 'Put them before my own text' to put the advice first." (NoobAI). The Z-Image
  all-in-one file got the calm note ("This looks like an all-in-one file ...") and the line "No advised quality prompts
  for this base model."; the MOSS Image file kept the amber note with the extra sentence about all-in-one files.
  Noticed on the recording, not changed (parked in CLAUDE.md): the green message goes away after about 9 seconds and moves
  the page down while it is there; "emptied the negative prompt" was said when only SMACLE's own earlier block left the
  box and the author's text stayed; the advised block of the previous model stays in a box when the new model advises
  nothing (the NoobAI tags stayed on a MOSS Image prompt, the Pony tags on the Z-Image one).
- Not seen: the fill-in at the moment the main tick is switched on (the recording starts with both ticks on), Anima and
  Krea 2, the effect of the advised text on a generated image, a real instance, Windows.
- Seen later the same day by the author (a screen recording and a screenshot, SMACLE 0.99.2 running; the assistant read
  the frames of the video and `terminal.txt`): the fill-in at a change of checkpoint for Anima (from the Illustrious
  Realism file to Diving-Anima, and again in the screenshot with Animalka_v51): "Advised quality prompts for Anima: filled
  in the prompt; filled in the negative prompt.", the card's block ahead of the author's own text with an empty line
  between, and the negative prompt as the card's block. Still not seen: Krea 2.

## 0.98.5 - 13 December 2026
- Fixed: an image path with a NUL character in it (for example `/api/gen/image?path=a.png%00` on the screen's own
  address, 127.0.0.1 only) made SMACLE drop the connection instead of answering "not found": `gen_image_file` raised a
  `ValueError` out of `Path.resolve()`. It now refuses any path the system cannot look up (a NUL character, a name that
  is too long) like any other path outside the outputs folder. The guard itself is unchanged (resolved path inside the
  outputs folder, image extension, a real file). Found while reading the first CodeQL alerts (GitHub's code scanning,
  switched on the same day): the three "uncontrolled data used in a path expression" alerts on this function and its
  caller were read against the code and tried with a temporary outputs folder (`../`, an absolute path, a link to
  outside, a backslash path) and are false positives; this NUL case was the one real rough edge, not a way out of the
  folder.
- Removed: the `before_ready` hook of `run_package`. Only the stand-in, removed in 0.98.0, ever passed it; the launch
  contract is the command line and does not mention it. `run_package(argv)` and `_run_package(argv)` take only the
  command line now.
- Tested: 4 new checks (3 in `tests/test_security.py`, one in `tests/test_package.py`); the two refusal checks
  (including the NUL case, through the screen's own handler on 127.0.0.1) were seen failing first on 0.98.4. The checks
  that used the hook as a measuring point (`tests/test_package.py` and `tests/test_attention_start.py`) now watch the
  "is up" look, which runs at the same place (once ComfyUI answers, right before the ready line), and check the same
  things; none was removed, and only the check of the hook itself was replaced by "no hook is left". 618 checks in
  all, all passing once the documents say 0.98.5. `smacle_pages.py` is unchanged. The assistant that wrote this entry
  read the code diff: the guard's `try`, the removed hook and the version, nothing else. Not seen: Windows (the
  backslash case was tried on Linux only), a real instance, a real launcher.
- Seen by the author on 13 December 2026 on a real instance of Vast.ai's template, on Windows (the assistant read his
  `terminal.txt`): SMACLE 0.98.5 runs there from both files. The line once ComfyUI is up ends with "(file d6b3500b,
  pages bde192c5)", the first 8 hex digits of the two files of this release (the copies on his PC and in the
  repository had the same MD5 before he started). Generate then made images (an Illustrious checkpoint and a Z-Image
  Turbo file) with no error in his log. Not seen: the refusal of an odd image path on 0.98.5 (on 0.98.4 his Windows
  answered `{}`, a "not found" body, for `a.png%00`, so there the fix shows no difference), and package mode with a
  real launcher.
- Seen later the same day by the author, 0.99.2 running: package mode started by hand on a real instance (a small `.bat` on his PC that runs `python smacle.py --port 8200`, not a launcher; the assistant read his `terminal.txt` and a screenshot). The start line "SMACLE 0.99.2, package mode, port
  8200"; every line of SMACLE marked `>> [SMACLE]`; the private tunnel opening on the given port (8200); the "is up:"
  line with the file codes of the files then on his PC; then the unmarked ready line "To see the GUI go to:
  http://127.0.0.1:8200", the note on ComfyUI's attention, the banner that explains the marks, and the note that ComfyUI's
  log is shown on the console and not kept in `terminal.txt`; no restart of ComfyUI in the log. After Ctrl+C: the cost line
  (GPU, price per hour, spent this launch, balance, auto top-up), "Tunnel closed (ssh exit code 4294967295). ComfyUI
  keeps running on the instance.", and the address on that port refused connections afterwards (screenshot). This is
  package mode without the removed hook on a real instance. Not seen: a real launcher (Stability Matrix), Inference
  connecting, SMACLE's own exit code (the window closed), that ComfyUI really kept running (only SMACLE's own line says
  so), a restart for a node pack or the preview method, the refusal of an odd image path.

## 0.98.4 - 13 December 2026
- Changed: four texts that stated "nothing is saved on the instance" as a fact now say that SMACLE aims for it (the
  author, 13 December 2026: it is an aim, not a guarantee; a mistake in the code, something missed or a leftover
  temporary file can break it; CLAUDE.md rule 7). The same wording is in the documents since the same day.
  - SMACLE Generate, "Where your images go", "Straight to this PC": "SMACLE aims to save nothing on the instance"
    (was "Nothing is saved on the instance").
  - The status line under the image once the tunnel is ready: "(SMACLE aims to save nothing on the instance)".
  - The note on "Got an image you did not want?" (with "Straight to this PC"): "Just delete it on this PC; SMACLE aimed
    to leave nothing of it on the rented machine." It said "The image is only on this PC: delete it and it is gone.
    Nothing of it was saved on the rented machine."
  - The log line per batch: "images straight to this PC (aim: nothing saved on the instance)".
  - Left as they were, on purpose, because they describe what SMACLE does and not that nothing can stay behind: "Via the
    instance" (SMACLE copies it here and removes it there right away; copied here, then removed there) and the same in
    the note for that way; the tokens being "stored only on this PC" is about keys, not images. What a user types as a
    prompt is untouched (rule 5).
- Tested: 2 new checks in `tests/test_forget.py` (the old sentences are gone from the screen and the log line, the new
  ones are there), seen failing first (13 passed, 2 failed, then 15 and 0); 614 checks in all, all passing once the
  documents say 0.98.4. `node --check` on the script of all five pages is fine. The assistant that wrote this entry read
  the code diff: four text changes and `VERSION`, nothing else. Not seen: how the texts look on the screen, the log
  line on a real instance, a start on Windows.
- Seen by the author on 13 December 2026 on a real instance, on Windows (screenshots; the assistant read his
  `terminal.txt`): "Where your images go" says "SMACLE aims to save nothing on the instance" under "Straight to this
  PC"; the line under the prompt says "Ready. Images go straight to this PC (SMACLE aims to save nothing on the
  instance)."; and every batch of that day in his log says "images straight to this PC (aim: nothing saved on the
  instance)" (the older sessions in the same file still have the old wording). Not seen then: the note on "Got an image
  you did not want?".
- Seen later the same day by the author (a screenshot, SMACLE 0.99.2 running; the assistant read his `terminal.txt`):
  the note on "Got an image you did not want?" under the finished image, headed "Only for images made in SMACLE Generate
  with \"Straight to this PC\".", with the new sentence ("Just delete it on this PC; SMACLE aimed to leave nothing of it on
  the rented machine.") and its "Got it" button. All four texts of this version are now seen.

## 0.98.3 - 13 December 2026
- Changed: the five HTML pages of SMACLE's screen (main screen, SMACLE Generate, the comparison, the logs page, the
  easter egg) moved out of `smacle.py` into a new file next to it, `smacle_pages.py` (3,314 lines, text only, no
  logic); `smacle.py` went from 10,861 to 7,578 lines. For developers and anyone reading the code: nothing else moved
  (the author's choice on 13 December 2026, "variant A"; splitting the code itself stays parked, see CLAUDE.md). No
  change in what SMACLE does or shows.
  - SMACLE is now two files that must stay together: `smacle.py` alone stops at start with an import error. A git
    checkout of a tag, or the release's zip, has both. `smacle.py` puts its own folder on the import path first, so a
    launcher that starts it from another folder, or with `python -I`, still finds the pages.
  - The "is up:" line in the log ends with "(file XXXXXXXX, pages YYYYYYYY)": the first 8 hex digits of the SHA256 of
    both files, so a log shows which copy of each was tested (0.96.3 had only the first).
- Tested: 6 new checks (3 in `tests/test_package.py`, 3 in `tests/test_attention_start.py`), the first of each kind
  seen failing; 612 in all, all passing once the documents say 0.98.3. The five pages are the same text as in 0.98.2
  (SHA256 compared per page, and again by the assistant that reads the diff, by loading both versions of `smacle.py`);
  from a running SMACLE with a temporary home folder, no keys and no instance, the five routes were fetched before and
  after and were byte for byte the same apart from the per-run token, session id and version number. The tests that read
  `smacle.py` as text (`test_docs`, `test_security`) now read `smacle_pages.py` too. Not seen: Windows (`smacle.bat`
  reads the same way, not run), a real launcher, a real instance (the "pages" part of the "is up:" line).
- Seen by the author on 13 December 2026 on a real instance, on Windows (the assistant read his `terminal.txt`): the
  line once ComfyUI is up carries the pages part ("pages bde192c5"), so SMACLE ran with both files. Not known: whether
  he started it with `smacle.bat` (read, not run).

## 0.98.2 - 13 December 2026
- Changed: the disclaimer's sentence about Stability Matrix. It said SMACLE was "made to work with Stability Matrix's
  Inference"; since 0.98.0 no stand-in is shipped and no Stability Matrix package exists yet, so that promised more than
  there is. It now says SMACLE is its own program, to be used by itself as a simple text-to-image tool (SMACLE
  Generate), and built so that Stability Matrix's Inference can use it through a package of its own, which does not
  exist yet. The same sentence stands in the first-start window, at the bottom of every page and in DISCLAIMER.md.
  Nobody has to accept the disclaimer again: acceptance is the presence of `disclaimer_accepted.txt`, whatever the text
  says (read in the code, `DISCLAIMER_FILE`).
- Tested: 1 new check in `tests/test_package.py` (both places carry the sentence, neither the old words), first seen
  failing; 606 checks in all, all passing. Not looked at on the screen (the first-start window and the page bottom were
  checked in the code only).

## 0.98.1 - 12 December 2026
- Fixed (five points from an outside review of 0.96.3, `d1d36c8`, by a reviewer who read the code and ran the tests; each
  checked against the code by the assistants before it was built; 1 and 2 are from reading the source, 3 was
  reproduced by running it):
  1. Package mode restarts ComfyUI once for any node pack that was installed or moved to another commit, not only for
     RES4LYF's first installation: ComfyUI-GGUF's installation and the moving of either pack to its pinned commit did
     not cause a restart, so a running ComfyUI loaded the pack only after a manual restart. The prepare script now
     says one word, `NODESCHANGED`, whichever pack it was (so a pack added later cannot be forgotten), and the console
     names the pack ("restarted once for: ComfyUI-GGUF"). Restart only when ComfyUI answers and nothing is queued, at
     most once, as before.
  2. The check once ComfyUI answers (0.96.2's `settle_attention`) also covers the launcher's `--preview-method`, with
     "none" too, together with the attention flag: on a new instance whose service reads `.env` before SMACLE's line is
     there, the preview flag could be missed the same way the attention flag was, and with attention on "auto" nothing
     was checked at all. Both together cause at most one restart, the console names the reasons, and arguments that
     cannot be read change nothing. The last value of an option counts (as `VAST_PREVIEW_CHECK` already did; that
     ComfyUI itself takes the last was not checked in its source). Generate's own start behaves as before.
  3. The speed line named the typed size times Scale, rounded; it now names the size really made (`gen_size`, a
     multiple of 16): width 832, height 1216, Scale 1.15 gave 957x1398 in the log and 960x1392 in the image. Only the
     log was wrong.
  4. The "is up:" line took the first `--preview-method` in ComfyUI's start arguments, now the last one.
  5. The downloader's late fall-back to one download asked for the storage link it was given at the start; it now asks
     for a fresh one like the parts do (a signed Civitai link may have expired by then). The token still goes only to
     the site itself, never to the storage host. A server that offers no parts from the start now gets one extra
     request for a link.
- Tested with a simulated instance: 13 new checks (592 to 605 in all; every one red before its fix, green after):
  `tests/test_package.py` (the prepare script in a local bash says `NODESCHANGED` for an installation, a move and both
  packs, and not when nothing changed; package mode asks for the restart after a GGUF move and names the pack),
  `tests/test_attention_start.py` (a new instance with attention on "auto" and a preview method: one restart and the
  reason named; attention and preview missing together: one restart naming both; a launcher asking for "none"; an
  unreadable argument list: no restart; the "is up:" line takes the last method), `tests/test_speed.py` (the sizes
  above) and `tests/test_core.py` (a local site that redirects to a storage link whose old signatures expire: the old
  code got HTTP 403, the new one the whole file; the token only goes to the site). The coding assistant ran
  `node --check` on the pages' scripts.
- Not seen: any of this on a real instance: a restart after switching ComfyUI-GGUF on with a running ComfyUI, the
  restart for the preview flag on a new instance, and a Civitai link that expires during the fall-back.

## 0.98.0 - 12 December 2026
- Changed: `smacle.py` in package mode is the only program in the repository. The stand-in "SMACLE for Stability
  Matrix" (`smacle_sm.py` and `smacle_sm_main.py`, last version 0.16.1) is no longer shipped (the author, 12 December
  2026, before the repository goes public). Its files stay in the git history up to 0.97.0, and its own changelog
  stays as `CHANGELOG_SM.md`, closed. A real Stability Matrix package is for Stability Matrix's developers to make;
  until it exists, this repository has no ready-made route into Inference. Package mode itself (the launch contract in
  `docs/DEVELOPER_BRIEF.md`) is unchanged.
- In `smacle.py` only version 0.98.0 and three comments changed (they named the stand-in). No code was removed:
  `run_package`'s `before_ready` hook was only used by the stand-in and is still there (and still tested); whether it
  goes is for the author to decide. An old `--smacle-no-mirror` left in Stability Matrix's Extra Launch Arguments is
  only listed in the console as an unused launch option (read in `unused_launch_options`, not run).
- Whoever still has the stand-in files from an earlier copy keeps a stand-in that works with that copy; updating the
  package from a tag of 0.98.0 or later no longer brings `smacle_sm.py` along, so that route stops there.
- Tested with a simulated instance: a new check in `tests/test_package.py` (the two stand-in files are gone and
  nothing in `smacle.py`, `smacle.bat`, `smacle.sh` or the workflow names them): red on 0.97.0 (157 passed, 1 failed),
  green now (142 passed). 16 checks went with the stand-in (everything in `tests/test_package.py` that tested
  `smacle_sm.py`: the Anima link, the minute look, `--smacle-no-mirror`, the mirror's files and `.cm-info.json`; none
  of them tested `smacle.py`; the checks about package mode and the console marks stayed). The fingerprint check in
  `tests/test_attention_start.py` now loads a changed copy of `smacle.py` as a module itself. `tests/test_docs.py`
  checks `smacle.py` against `CHANGELOG.md` and `CLAUDE.md` only. 592 checks in all (607 on 0.97.0 plus the new one,
  minus the 16). `node --check` on the three pages' scripts was run by the coding assistant (outside the repository).
- Not seen: package mode started directly by a launcher (only ever seen through the stand-in).

## 0.97.0 - 10 December 2026
- New: the Compare card's tips and its ready-made test prompts follow the base model, not only Anima (the author, 10
  December 2026; the six are the ones he chose after Civitai's own figures, SOURCE_REFERENCES 93: Illustrious, Anima,
  Pony, NoobAI, Krea 2 and MOSS Image):
  - At the top of the tips: "Tips for: <base model>", taken from the checkpoint on the screen or chosen by hand. The
    list offers only the base models that matter (the author, in his live test: it first listed all six): those of the
    checkpoints ticked in the list below it (it is drawn again at every tick), else those of the models on the
    instance, else all six; a choice made by hand always stays in it. If the checkpoint on the screen is not among
    the offered ones, the first offered one is taken, and "(from the model on this screen)" is only shown when it is
    the screen's. "Other / not sure" shows a neutral block that sends you to the model's own page. Each tip names its model card, and
    what is not on the card is called the community's or SMACLE's own. Anima's lines are those of 0.96.3.
  - The ready-made test prompts: Anima's own head ("best quality, score_7, newest, safe") is swapped for the chosen
    model's. Pony: `score_9, score_8_up, score_7_up, rating_safe`; Illustrious: `masterpiece, best quality, good
    quality`; NoobAI: the start its 1.0 card gives (`masterpiece, best quality, newest, absurdres, highres, safe`);
    none for Krea 2, MOSS Image and an unknown model (their cards name no quality tags). Anima's prompts are exactly as
    before. The card shows each prompt in full, head included. Shipped helper prompts only: nothing is read from or
    added to a prompt the user typed (rule 5), and a page that sends no base model (an older screen) keeps Anima's.
  - Generate's lists of starting settings: Krea 2 (Turbo and Raw) and MOSS Image are new; Illustrious, NoobAI and Pony
    now name their card and what is the community's. NoobAI's source is its 1.0 card (the 0.77 page gave no card text
    when read on 10 December). For Krea 2 and MOSS Image the text encoder, its type and the VAE are suggested, matched
    in the instance's own lists (the type list of the author's instance showed MOSS as "moss", its documentation says
    "moss_image").
  - Civitai's own spelling of the base names "Krea 2" and "MOSS Image" was not established (Civitai refused the
    assistant's lookups, SOURCE_REFERENCES 92), so they are recognised by the start of the name, also in the Civitai
    search's base-model filter.
- Values come from the models' public Hugging Face cards, read on 10 December 2026 (SOURCE_REFERENCES 87 to 91), not run.
  Not on any card, so the community's or SMACLE's own: CLIP skip 2 for Illustrious and NoobAI, the schedulers (normal
  for those two, simple for Krea 2 and MOSS Image), Krea 2's sampler, CFG 1 for its Turbo, Raw's 52 steps and CFG 3.5,
  and the text encoders and VAEs of Krea 2 and MOSS Image.
- Tested with a simulated instance and made-up answers: `tests/test_bases.py` (18 checks, new): each of the six has a
  tip with a source and its test-prompt head; Anima's ten prompts are byte for byte as before; the neutral block for an
  unknown model; the prefix per model; and a developers' check that lists the popular base models without a tip block
  of their own (SDXL 1.0, SD 1.5, ZImageTurbo, Flux.1 D and Qwen show the neutral block). Red on 0.96.3 (the first 13 of
  them all; two more, about NoobAI's prefix, were red until it was added; the last three, about the list of base
  models and the general tip, were red on the file without that change), green now. Two checks in
  `tests/test_compare.py` now look in the tips table instead of the page's text. 607 checks in all. The coding assistant
  also ran the page's JavaScript through `node --check` and ran the functions that choose the base model and the
  prompt text on a pretended page (outside the repository, not a test); the same for the list of base models
  (nothing ticked, only Illustrious ticked, an unknown checkpoint ticked, text encoders, a choice by hand, no base
  known at all). The three new checks only read the page's text; they do not run it.
- Not seen: the screen in a real browser, and any of this on a real instance. Krea 2 and MOSS Image have not been run
  with these settings (MOSS Image was seen working in Generate on 10 December with the author's own choices; SMACLE's
  version was not recorded then). Not built and not tried: models that sit only in ComfyUI's `diffusion_models`
  folder (the official Krea 2 and MOSS Image files). Generate lists and loads its models with `CheckpointLoaderSimple`
  (read in the code), so such a file probably does not show there; the Anima and MOSS Image models seen working so
  far were chosen from Generate's own model list.
- Seen by the author on 13 December 2026 on a real instance, in his browser (screenshots; Windows):
  - Compare, "Tips for:": with an Illustrious checkpoint on the screen the list stands on "Illustrious" with "(from the
    model on this screen)", the tip names the card (v0.1: Euler a, 20 to 28 steps, CFG 5 to 7.5, quality tags) and says
    what comes from the community, with the "model card" link. "Other / not sure" gives the neutral block ("SMACLE has
    no tips for this base model ..."). The tips follow the model on the screen: with a Z-Image file on the screen it
    stood on "Other / not sure", and after he chose the Illustrious checkpoint it went to "Illustrious" by itself.
  - The ready-made test prompts: with Illustrious each starts with "masterpiece, best quality, good quality"; with
    "Other / not sure" the same prompts have no quality prefix.
  - Generate's starting settings: lists for Illustrious ("Euler a, normal" and "DPM++ 2M, Karras"), NoobAI, Pony and
    MOSS Image, each saying what is from the card and what is "SMACLE's own choice" or the community's. His screen then
    held exactly the values of each Illustrious entry at different times (25 steps, CFG 5.5, CLIP skip 2; then 28
    steps, CFG 5, DPM++ 2M, Karras); the press on "Use this" itself was not seen. A Z-Image Turbo file got no list (as
    designed: a neutral block) and its maker's notes were shown ("Shown only; nothing is filled in").
  - Not seen: Anima and Krea 2 (tips, test prompts, starting settings), the other bases in the "Tips for:" list,
    "checkpoints" and "both, crossed" with these tips, and the NoobAI, Pony and MOSS Image settings applied.

## 0.96.3 - 10 December 2026
- New, so the log can stand as evidence instead of a screenshot (the author, 10 December 2026):
  - The speed line per finished image also names the encoder type (with a separate text encoder), the VAE (or "the
    checkpoint's own VAE"), how many LoRAs were chosen (never their names or weights), the upscale model, Scale (when
    not 1) and each hires pass (factor, denoise, steps, upscaler). Its beginning is unchanged.
  - Once ComfyUI answers after a start or restart (SMACLE's own tunnel, "Restart ComfyUI", and package mode before the
    ready line), one line: "ComfyUI on instance ... is up: version ..., attention ..., live preview ..., GPU ... (from
    its start arguments); SMACLE 0.96.3 (file 1a2b3c4d)". The attention and preview are the flags ComfyUI was started
    with, not proof that they work; the file part is the first 8 hex digits of the SHA256 of the smacle.py that runs
    (also when the stand-in loads it), worked out once at start, "unknown" when the file cannot be read. Only logged:
    no restart or other change of behaviour.
- Nothing near rule 5: the speed line is built from a fixed list of settings (`SPEED_KEYS`) and the line once ComfyUI
  is up only from ComfyUI's own answer; neither reads the prompt, not even to count something in it (the author).
- Read in ComfyUI's public repository at 74eb0c4 (not the ComfyUI on the instance, whose version is not known), not
  run: `/system_stats` answers with `system.comfyui_version`, `system.argv` and `devices[].name` (SOURCE_REFERENCES 85).
- Tested with a simulated instance and made-up ComfyUI answers (`tests/test_speed.py`, `tests/test_attention_start.py`,
  `tests/test_security.py`): the new fields with and without VAE, LoRAs, upscaler, Scale and hires; the same speed line
  whatever the prompt says; options that fail on any look at the prompt pass through the speed line's path; one line
  once ComfyUI is up, on the tunnel's route, after "Restart ComfyUI" and in package mode; the code of these lines
  names no prompt. The version and fingerprint: red on the 0.96.2 working copy (3 checks), green on 0.96.3, including
  a changed copy loaded by the stand-in from another folder (its own fingerprint) and an unreadable file ("unknown").
  `tests/test_template.py` now leaves out the background looks after a start (they could land in its list of remote
  commands; seen as an occasional failure). 589 checks in all. Not seen on a real instance or on Windows.
- Seen by the author on 10 December 2026 on a real instance of Vast.ai's ComfyUI template, on Windows (the assistant
  read his screenshot and his `terminal.txt`; his smacle.py had the same SHA256 start, 9d22e391, as the repository):
  - The line once ComfyUI is up, once in the log and on the screen: "ComfyUI on instance ... is up: version 0.46.0,
    attention SageAttention (--use-sage-attention), live preview ComfyUI's default, GPU NVIDIA GeForce RTX 4070 Ti
    SUPER (from its start arguments); SMACLE 0.96.3 (file 9d22e391)." The version and the GPU matched ComfyUI's own
    log of that instance; the file part matched the SHA256 of smacle.py on his PC.
  - The speed line with the new fields: "... 35 steps at 2.23 it/s; 16.0 s in all, on RTX 4070 Ti SUPER, 832x1216,
    er_sde/normal, attention sage, model ..., text encoder ..., encoder type cosmos, VAE qwen_image_vae.safetensors."
    No prompt in it.
  - Later the same day, with an Anima checkpoint, hires fix 1 pass and Scale x1.00: "upscaled with <model>" (a 2x
    upscale model), "hires 1 pass (x1.25, denoise 0.3, 35 steps)" and the speed of the hires pass in the speed line.
    The upscale model's progress per tile also showed as one more "hires pass N" (ComfyUI reports it as a progress
    bar of its own, SOURCE_REFERENCES 86); left as it is on purpose (the author, 10 December 2026): the whole time
    and the real passes are right.
  - Not seen: the number of LoRAs and the Scale field in the speed line (not used); whether "Restart ComfyUI" gives
    exactly one new "is up:" line; the logs page.
- Known, not fixed (wording, for a later version): "(from its start arguments)" stands after the GPU, but the GPU
  comes from ComfyUI's list of devices; only the attention and the preview come from its start arguments.
- Seen by the author on 13 December 2026 on a real instance (the assistant read his `terminal.txt`): the speed line
  names the Scale when it is not 1 ("1536x1536, ... the checkpoint's own VAE, scale x1.5") and leaves it out at 1; with
  an Illustrious checkpoint and with a Z-Image Turbo file it says "the checkpoint's own VAE" and names no text
  encoder. Not seen: LoRAs in the line, and the line once ComfyUI is up after "Restart ComfyUI".
- Seen later (the assistant read `terminal.txt` on 25 December): speed lines that name the number of LoRAs, and, with
  1.0.3, "ComfyUI restarted" followed by a new "is up:" line.

## 0.96.2 - 9 December 2026
- Fixed (seen by the author on 9 December 2026 on a real instance): with SageAttention chosen, the first start of
  ComfyUI on a new instance used PyTorch attention; after "Restart ComfyUI" his speed line said "attention sage"
  (that much was seen, with 0.96.0 and 0.96.1). The explanation was read in Vast.ai's service script (base-image
  99db19e, public repository; SOURCE_REFERENCES 84; not run) and reproduced with a simulated instance, not confirmed
  on a real one: the script reads its `.env` file once and then waits until the new instance has set itself up, so
  SMACLE's attention line, written during that wait, missed the first start. Whether the image on the instance is
  exactly that commit is not known.
- Now, once ComfyUI first answers (SMACLE's own tunnel, and package mode before the ready line), SMACLE reads the
  arguments ComfyUI was started with. When the chosen attention flag is missing and nothing is queued, ComfyUI is
  restarted once, with one line in the log ("ComfyUI on instance ... was restarted once so the chosen attention ...
  takes effect"). No restart when the flag is there, when no flag is chosen (ComfyUI's default), or when ComfyUI is
  busy (then a line in the log; "Restart ComfyUI" stays the way by hand). At most one attempt per start. The same
  happens when the attention was changed while ComfyUI ran and the tunnel is opened again (until now that needed
  "Restart ComfyUI" by hand; followed in the code, not in a test).
- When the instance does not confirm that the attention line was written (no `ENV_OK`), the log says so.
- Tested: `tests/test_attention_start.py` (new, 10 checks): a local bash plays the instance, with a stand-in service
  script in the same order as Vast.ai's (read `.env`, wait for provisioning, start), a fake `supervisorctl` and a fake
  ComfyUI answer. On 0.96.1, 8 of the 10 failed for the expected reason (ComfyUI ended up without the flag, nothing
  restarted); with the fix all pass: the tunnel's route and package mode each restart once and end with the flag;
  no restart when the flag is there, when busy or with "auto"; the `ENV_OK` line. 577 checks in all. Not tested on a
  real instance or on Windows.
- Not yet seen on its own (10 December 2026, with 0.96.3 on a real instance): ComfyUI first started with PyTorch
  attention and later with sage, after RES4LYF and ComfyUI-GGUF had been installed; the log has no line about a
  restart for the attention, so what caused that restart was not established.

## 0.96.1 - 9 December 2026
- Fixed, in the Compare card of SMACLE Generate (seen by the author on 8 December 2026 on a real instance): with "Make
  those in their own frame" ticked and only tests that get turned, the note still ended with "the other prompts at
  1216 x 832", although there were none. That half of the sentence now shows only when there are other prompts: the
  prompt from the Prompt box, own prompts, or ticked tests that keep the size (also "Tags only", which fits either).
- A code comment put right: `COMFY_PORT` is the default local port of a tunnel, not ComfyUI's port on the instance.
- Tested: 1 new check (562 in all), which failed before the fix. It is a text check of `compareFrames()` in the page
  source (the count of other prompts and the condition around the half sentence), not run in a browser. Outside the
  repository, the function was also run once with node against a made-up page: only Overlap gave no "other prompts";
  Overlap with the screen's prompt, with "Tags only", with an own prompt or with Colours gave it. Not tested on a real
  instance or on Windows: the author checks it on the screen.
- Seen by the author on 9 December 2026 on a real instance, on the screen (1216 x 832, only Overlap ticked, "Make
  those in their own frame" on): with "Your prompt from the Prompt box" off the note ends "(standing, its own
  frame)." without "the other prompts at ..."; with it on, "; the other prompts at 1216 x 832." follows. Only the
  note was looked at; nothing was generated.
- Seen by the author on 9 December 2026 on a real instance, in SMACLE Generate (from his `terminal.txt`): an image
  made with an Illustrious checkpoint (WAI-Mature-illustrious-3), whose Civitai fingerprint SMACLE recognised; the
  speed line read "35 steps at 4.75 it/s", sampler res_multistep with beta57, attention pytorch (the first start on
  a new instance, see 0.96.2). Not seen with this checkpoint: hires fix, "Upscale with", the maker's notes block for
  Illustrious.
- Seen later (the author, told on 25 December 2026 as "some time ago"; date and version not recorded): hires fix,
  "Upscale with" and the maker's notes block with an Illustrious checkpoint. The assistant did not see it.

## 0.96.0 - 6 December 2026
- New, in the Compare card of SMACLE Generate (the author: "sometimes composition has a big effect"; seen on a real
  instance: the Overlap test at 1216 x 832 cut off a head):
  - Every test prompt shows the frame it was written for, "standing" or "lying" (SMACLE's own judgement from what the
    prompt shows; Tags only fits either).
  - A ticked test written for the other frame than the size on the screen gets a quiet warning ("Full body and
    Overlap are written for a standing image; at 1216 x 832 a head or feet may fall off the edge"), and a tick box
    "Make those in their own frame": those tests are then made with width and height swapped (the same pixels, so the
    same time). The screen's prompt and own prompts always keep the size; a square size stays square. Off by default.
  - On the comparison's screen such a row says "832x1216, own frame" under its seed, also in the full-size view and
    on the saved sheets. The log says how many tests were turned, never a prompt.
- Changed: the saved sheets draw each image in its own shape, every row as high as its own images (until 0.95.0
  every image was drawn in the shape of the first one, which would have stretched a row of another frame). A waiting
  place in the grid has its row's shape.
- Tested: 9 new checks (561 in all): the frames, the sizes sent to ComfyUI with and without the tick, a square size,
  Scale, the log line without the prompt. In a headless browser: the warning and its wording for standing and lying,
  the tick, a swap and a square size on the card; a comparison with a test in its own frame: row labels, the grid in
  both shapes, the full-size view, a mark and a pick in each shape, both sheets (looked at: nothing stretched, the
  rings on their spots), no script errors. Not tested on a real instance or on Windows.
- Seen by the author on 8 December 2026 on a real instance (two Anima checkpoints, one seed): the warning appeared,
  and with "Make those in their own frame" ticked the Overlap test came out standing (832 x 1216, "own frame" under
  its seed) while the screen's prompt stayed lying (1216 x 832).
- Parked (the author): "Both frames", every row once standing and once lying, to compare the frame itself; for later,
  as the user's own choice. The same seed at another size gives other starting noise (SOURCE_REFERENCES 80).

## 0.95.0 - 6 December 2026
- Changed, on the comparison's screen (the author: "the crosses cover the problem, and the reason is nowhere"):
  - A mark is now an open red ring with a number, around the spot instead of on it, so what is off stays visible.
    The word "cross" became "mark" on the screen: "Without a mark", "Save with my picks and marks", the messages.
  - After a click on the image the cursor is in the word field at once: type why ("hands", "hair") and press Enter,
    or go on with the arrow keys (an empty field passes them on; with text in it they stay in the field, as in 0.94.0).
  - The reasons stand under the full-size image ("1 hands · 2 hair · 3 no word"). A click on a ring selects it (an
    outline in the accent colour) to change its word; Delete or "Remove this mark" takes the selected one away (until
    0.94.0 a click on a cross removed it); X still takes the last one away. The field keeps its room while there are
    no marks, so the image does not jump after the first one.
  - "Save with my picks and marks": numbered rings on the images and the reasons in words under each image, the row
    as tall as its longest list of reasons. "Save as one image" stays neutral as before.
- Tested: the screen check extended (552 checks in all, the same number); in a headless browser three marks clicked on,
  two with a word typed straight after the click and Enter, one without; mark 1 selected and its word changed, mark 2
  removed with Delete (stored as expected), arrow keys from an empty field go to the next images and stay in a field
  with text, the saved sheet with rings, numbers and reasons (looked at), no script errors. Not tested on a real
  instance or on Windows.
- Seen by the author on 8 December 2026 on a real instance: the numbered rings work.

## 0.94.0 - 6 December 2026
- New, on the comparison's screen (the author's wishes):
  - A short word per cross ("fingers", "odd face"): in the full-size view a field under the image takes a word for
    the last cross (Enter keeps it; an empty word takes it away). The word shows next to the cross there, and as a
    tooltip in the grid. While typing, arrow keys and X stay in the field.
  - "Without a cross": per model how many of its images got no cross ("A 3 of 4"), and in a crossed comparison per
    checkpoint and per text encoder; it shows how steady a model is over the seeds, apart from the picks.
  - "Save with my picks and crosses": the contact sheet with your picks (a frame and "★ pick") and your crosses with
    their words drawn on, on your click, to keep or to hand to someone or to a language model without letting it into
    your browser. Blind as long as the names are hidden; "Save as one image" stays neutral as before.
- Seen by the author on 6 December 2026 (0.93.0 on a real instance): crosses placed on the spot work.
- Tested: 4 new checks (552 in all); in a headless browser: a cross with a word, arrows while typing, a pick, the
  "Without a cross" line, and the saved sheet with frame, cross and word drawn on (looked at), no script errors.
  Not tested on a real instance or on Windows.
- Seen by the author on 6 December 2026 on a real instance: a word per cross, "Without a cross" and the sheet
  saved with picks and crosses.

## 0.93.0 - 6 December 2026
- Changed (the author: "not how I meant it; I would like to set several crosses"): a cross now goes on the spot of
  what is off, as many per image as wanted, instead of one big cross over the whole image. In the comparison's
  full-size view a click on the image puts a cross there; a click on a cross takes it away; X takes the last one of
  that image away. Under the image the number of crosses; in the grid the crosses small on the same spots; the tally
  counts crosses (per letter, and per checkpoint and per text encoder in a crossed comparison). Each cross is kept with
  its place (x and y from 0 to 1), for talking a comparison over later. The ✗ button in the grid is gone. Kept like the
  picks: fixed once the names of a blind comparison are shown; still not on the contact sheet. The caption and keys
  under the full-size image now wrap to its width instead of widening the panel.
- Tested: the checks for crosses rewritten (550 in all); in a headless browser three crosses clicked onto an image,
  stored at the clicked spots, one taken away by a click and one with X, the next image without crosses, the grid and
  the tally right, no script errors. Not tested on a real instance or on Windows.

## 0.92.3 - 6 December 2026
- Fixed (seen by the author on a real instance): under the image SMACLE Generate said "last image 0.8 s" for 35 steps
  that took about 15 s. A short progress after sampling started the clock again. "Last image" now counts the whole job
  from its first step; the comparison's estimate of time and cost, which goes by that figure, was far too low before.
- Seen by the author on 6 December 2026 (0.91.0's speed line, on a real instance): "Generate: speed: 35 steps at 2.39
  it/s; 15.5 s in all, on RTX PRO 4000 Blackwell, 832x1216, er_sde/simple, attention sage, model ..." in terminal.txt.
- Tested: reproduced first with a made-up ComfyUI and clock (0.8 s), then 2 new checks pass (549 in all). Not yet
  seen on a real instance after the fix.
- Seen by the author on 6 December 2026 after the fix: "last image 15.4 s" under a new image on a real instance.

## 0.92.2 - 6 December 2026
- New test prompt "Overlap" in the Compare card, among those for checkpoints (the author's wish): where things touch,
  models lose the borders, such as fingers that merge, long hair over thin straps, and a hand holding white cloth
  against white cloth. Two adults in an everyday scene, safe. Mark what goes wrong with X on the comparison's screen.
- Tested: the checks for the test prompts adjusted (547 in all). The prompt itself not yet tried on a real instance.

## 0.92.1 - 6 December 2026
- The Compare card's tip names the scheduler on a line of its own, in bold, next to the model card's settings
  (the author): "Scheduler: simple", with the note that Anima's card names none and that community comparisons of
  Anima checkpoints use simple.
- Tested: the existing checks (547); not looked at on Windows.

## 0.92.0 - 6 December 2026
- New (the author's wish, the start of his red-cross plan): on the comparison's screen the full-size view goes through
  the images with the keyboard: left and right to the previous / next image (on to the next row at the end), up and
  down to the row above / below, Shift with left or right to the previous / next block of a crossed comparison (in
  other comparisons the previous / next row), Ctrl with left or right to the first / last image. X marks a flaw with
  a red cross, on or off; F or Enter picks the image as the best of its row; Esc closes. Under the image: its code,
  row, seed, pick and cross. In the grid every image has a small ✗ button too, and a crossed image shows a red cross.
  Crosses are counted per letter (and per checkpoint and per text encoder in a crossed comparison), "fewer is
  better", and kept like the picks: fixed once the names of a blind comparison are shown. The contact sheet stays
  neutral, without crosses (the author: the crosses stay on the screen).
- Tested: 6 new checks (547 in all); in a headless browser against a made-up crossed comparison: every key above,
  a cross and a pick from the full-size view, the tally of crosses, no script errors. Not tested on a real instance
  or on Windows.

## 0.91.0 - 6 December 2026
- New (the author: "nowhere is it kept which instance was fastest"): after every image SMACLE Generate makes, the log
  has one line with how fast it went: the steps per second of each sampling pass (hires passes apart), the whole time
  including loading, and the GPU, size, sampler and scheduler, attention, model and text encoder. For example:
  "Generate: speed: 30 steps at 2.50 it/s; 13.0 s in all, on RTX PRO 4000 Blackwell, 832x1216, er_sde/simple,
  attention sage, model ...". Never the prompt (rule 5). It is in terminal.txt and on the logs page, so instances
  can be compared afterwards. The first step is not counted in the speed (its message comes when it is done).
- Tested: 5 new checks in tests/test_speed.py (541 in all), with a made-up ComfyUI and clock: the speed, a hires
  pass on its own, the GPU and settings named, no prompt. Not tested on a real instance.

## 0.90.1 - 6 December 2026
- The tip in the Compare card reads more easily (the author: "a bit of a wall of text"): short blocks with space
  between them, the settings from Anima's model card in bold, and the negative prompt on a line of its own, selected
  whole with one click. The words are the same.
- Tested: the check for the card's text adjusted (536 in all); looked at in a headless browser, light and dark, no
  script errors. Not tested on Windows.

## 0.90.0 - 6 December 2026
- New (the author's wish): compare checkpoints and text encoders crossed, in one go. Under Compare in SMACLE Generate
  a third choice, "both, crossed", shows both lists; tick 2 to 4 checkpoints and 2 to 4 text encoders, and every
  checkpoint is made with every encoder (each checkpoint loaded once), with the same prompts and seeds. In the grid a
  letter is a checkpoint and a digit an encoder, each in its own random order when blind: C2 is checkpoint C with
  encoder 2. One block per encoder, with a gap between the blocks. Your picks are added up per pair and also per
  checkpoint and per encoder, so you see whether the checkpoint or the encoder made the difference. "Show which is
  which" names every letter and digit. Ticks carry over between the three choices. At most 4 of each, and at most 64
  images, as before.
- Tested: 8 new checks (536 in all). In a headless browser against a made-up crossed comparison (3 x 3, 2 prompts,
  2 seeds): the card's two lists and its count, the grid's blocks (A1 B1 C1, A2 ...), picks, both tallies before and
  after Show which is which, no script errors. Not tested on a real instance or on Windows. The contact sheet is as
  before (columns side by side, without the gap between blocks).
- Seen by the author on 6 December 2026 on a real instance (4 checkpoints x 4 text encoders, 2 seeds, 32 images):
  the card, the grid in blocks, picks, both tallies and Show which is which worked. Layout points are parked in
  CLAUDE.md ("Layout (and related)").

## 0.89.5 - 5 December 2026
- Fixed (reported on Discord): searching Civitai from SMACLE did not find models that Civitai marks as NSFW, such as
  "Diving-Anima", even on civitai.red. Civitai's search leaves those out unless it is asked for them (checked against
  civitai.red's API on 5 December 2026: without `nsfw=true` only another model came back, with it both). On
  civitai.red SMACLE now asks for them; their pictures stay blurred until clicked, as before. civitai.com is left as
  it was: its API could not be tried.
- Tested: 3 new checks (528 in all), against a made-up Civitai that behaves as described. Not tried in SMACLE
  against the real site, nor on a real instance.
- Seen by the author on 5 December 2026: the search for "Diving" on civitai.red now finds Diving-Anima.

## 0.89.4 - 5 December 2026
- On the comparison's screen an image opens full size floating over the page, as in SMACLE Generate, instead of in a
  new tab (the author's wish): the ⤢ button while picking blind, and a click on the image otherwise. Esc, the ×, or a
  click outside closes it; opening it does not count as a pick.
- Tested: 1 new check (525 in all). In a headless browser against a made-up comparison: ⤢ opened the floating view,
  no new tab, no pick made, Esc closed it. Not tested on a real instance or on Windows.
- Seen by the author on 6 December 2026: ⤢ opens the floating view on the comparison's screen.

## 0.89.3 - 5 December 2026
- The tip in the Compare card (checkpoints) also gives Anima's recommended negative prompt, word for word from its
  model card, with the note that you put it in the Negative prompt box yourself: SMACLE adds nothing to a prompt
  (the author's wish, for a neutral test).
- Tested: the check for the card's text extended (524 in all). Not tested on a real instance.

## 0.89.2 - 5 December 2026
- Fixed (the author): the same Hugging Face file could be in the model list twice, once from Hugging Face's own
  download button (`...?download=true`) and once from a plain link. For Hugging Face, SMACLE now treats the link with
  or without its query, and a page link (`/blob/`) or a download link (`/resolve/`), as the same file: adding it again
  says "already in your list", and a list that has both is cleaned up at the next start (one stays, its tick kept).
  Other websites keep their whole link, since a query there can name another file.
- Tested: reproduced first (two entries), then fixed; 3 new checks in `tests/test_gguf.py` (524 in all). Seen on the
  author's list, read in the browser pane: the two entries differed only in `?download=true`. Seen by the author on
  5 December: at the next start "removed 1 double entry ... qwen_3_06b_base.safetensors", one entry left.

## 0.89.1 - 5 December 2026
- Fixed (the author): several links pasted into the model list's box at once gave "Unexpected problem: URL can't
  contain control characters". Now each link (separated by spaces or new lines, at most 20) is added in turn, and
  the message names each result.
- Tested: reproduced first with a made-up Hugging Face answer (two links became one model with a space in its link);
  3 new checks in `tests/test_gguf.py` (521 in all): three Anima base links at once become three models, each in the
  folder its link names. Seen by the author on 5 December: the three Anima base links pasted at once, each added
  (StableDiffusion, TextEncoders, VAE) with the right size.

## 0.89.0 - 5 December 2026
- **Compare checkpoints** as well as text encoders (the author: "one prompt through all checkpoints, against the base
  Anima"). The Compare card has a choice at the top, text encoders or checkpoints; with checkpoints everything else
  stays the same for each one (text encoder, VAE, sampler, scheduler, steps, CFG, size, prompts, seeds). Up to 12
  checkpoints (letters A to L), each loaded once. Blind, picks per row, the steps and the sheet work as before.
- A checkpoint whose name says turbo or distilled gets a small note ("usually wants its own steps and CFG, often CFG
  1"); a hint only, nothing is blocked. The tip in the card names Anima's base settings from its model card (er_sde,
  30 to 50 steps, CFG 4 to 5, qwen_3_06b_base, qwen_image_vae) and the scheduler simple that comparisons of Anima
  checkpoints use (SOURCE_REFERENCES 77-79).
- Three new test prompts for the look of a checkpoint, after a community comparison of Anima checkpoints: Full body
  (one figure on white), In motion (running outdoors, a castle behind) and Scenery (a cafe, no people). The card
  shows the test prompts that suit what is compared first.
- Tested: 6 new checks in `tests/test_compare.py` (518 in all), with a made-up ComfyUI: 7 checkpoints each loaded once
  with the screen's text encoder, letters past F, the limits, the log line. In a headless browser: the switch between
  encoders and checkpoints (ticks kept per kind), the turbo note, the grouped test prompts. Not tested on a real
  instance or on Windows.

## 0.88.4 - 5 December 2026
- The comparison's screen shows its steps in order (1. wait until all images are in, 2. pick the best image in each
  row, 3. show which is which), with the current step in bold and finished ones ticked. "Show which is which" stays
  grey until every row has a pick ("pick 3 more first"); the author pressed it too early once.
- Tested: 1 new check (512 in all). In a headless browser against a made-up comparison of 10 rows: the button grey
  with "pick 10 more first", the steps moving on as rows were picked, the button working once all were picked. Not
  tested on a real instance or on Windows.

## 0.88.3 - 3 December 2026
- The test prompts start with "best quality, score_7, newest, safe," instead of "masterpiece, best quality, safe,",
  after feedback from the community (3 December 2026): leave out "masterpiece", which pulls towards one style, and
  add a period tag. Score, period and safety tags are all in Anima's own model card (SOURCE_REFERENCES 67).
  Suggested tags that the card does not name ("amazing quality", "very awa") were left out.
- "Show which is which" asks first, and **Hide the names again** (the author pressed it by accident) makes the
  comparison blind again: the names go, picking works again, and the screen says the names were seen once.
- Tested: 3 new checks in `tests/test_compare.py` (511 in all). In a headless browser: cancelling the question
  leaves the names hidden; after showing and hiding again the grid is pickable and says so. Not tested on a real
  instance or on Windows.

## 0.88.2 - 3 December 2026
- Fixed (the author): settings filled in from a dropped image were gone after SMACLE restarted (or the page
  reloaded), with "Forget my prompts" unticked. Generate's fields were only saved when Generate was pressed. Now
  the fields are kept at once when an image fills them, and after "Use these settings" (new action `gen-remember`,
  through `changing_settings()`; odd values and unknown keys are left out). With "Forget my prompts" ticked the
  prompts are still not kept, as before.
- Tested: reproduced first in a headless browser against a made-up ComfyUI (a PNG with A1111 settings filled the
  prompt and steps; after a reload they were back to the defaults), then the same with the fix (kept). 3 new checks
  in `tests/test_image_settings.py` (508 in all). Not tested on a real instance or on Windows.

## 0.88.1 - 3 December 2026
- Wording (the author: "there is nothing above"): in the Compare card the tick box is now "Your prompt from the
  Prompt box", and the notes speak of the negative prompt "from the Prompt box"; the Prompt box is in the other
  column, or further down at phone width. Same in the message when that box is empty.
- Tested: the 505 checks (one adjusted to the new message). Not tested on a real instance.

## 0.88.0 - 3 December 2026
The author asked what the community expects of such a test, and chose four of the answers (sources in
docs/SOURCE_REFERENCES.md 67-71):
- **Prompts as rows.** Besides the prompt on the screen (a tick box, on by default), a comparison takes SMACLE's
  test prompts and your own (one per line, as in A1111's "Prompts from file or textbox"), up to 6 prompts and at most
  64 images in all. Every prompt gets the same seeds, as A1111's X/Y/Z plot does unless asked otherwise; the
  negative prompt above goes with every prompt. Your own prompts are not saved and are named only by number in the
  grid, the status and the sheet (rule 5); the log counts prompts, nothing more.
- **Six test prompts that ship with SMACLE**, each for one thing a text encoder must understand, after the
  categories of T2I-CompBench and GenEval: Colours (two people with swapped colours), Counting, Left and right, Two
  figures (one does something for the other), Tags only, and Long sentences (with a sign to read). Written for anime
  models such as Anima, as its model card advises (quality tags first, at least two sentences of plain language),
  safe for work. They go in only when ticked, and the card shows each in full. Under the grid, and on the sheet,
  the test prompts used are written out.
- **Blind picks.** On the comparison's screen you click the best image in each row (⤢ opens it full size), as
  people do in Hugging Face's PartiPrompts comparisons; the screen counts the picks per letter. After "Show which is
  which" the picks are fixed and the tally gets the names. The sheet leaves the picks off, so whoever looks at it
  later is not steered.
- **A tip in the card**: take the text encoder the model was made with along, as a reference; encoders of one kind
  often differ only a little (the maker of one called his changes "very subtle").
- Tested: 16 new checks in `tests/test_compare.py` (505 in all), with a made-up ComfyUI: the order of the jobs
  (encoder, prompt, seed), the prompts and negative prompt in each job, row names, the legend, own prompts in neither
  the status nor the log, every limit, and picking (change, take back, fixed after showing, none when not blind).
  In a headless browser against a made-up comparison of 4 encoders x 5 prompts x 2 seeds: the card (test prompts,
  the count and its limit), picking and the tally before and after showing, the legend, phone width, and the sheet
  (3666 x 12594 pixels; each image in its own row and column, checked by the text drawn on it).
- Not tested: on a real instance, and on Windows. Whether the test prompts tell encoders apart is for the author to
  see.

## 0.87.2 - 3 December 2026
- **Done, busy or stopped, plainly** (the author: "I can't see whether it is done"). The comparison's screen says
  "Done: all 16 images are in." in green, "13 of 16 done · making the rest…" while it runs, or "Stopped at 13 of 16"
  in amber when its jobs ended early; the tab's title says it too ("(13/16)", "✓"), so it shows from another tab.
  Generate's line in the Compare card says the same. The status counts only the comparison's own unfinished jobs
  (`waiting`), not other images Generate makes meanwhile. Without a comparison the screen says that SMACLE forgets
  one when it is restarted (the images stay in the folder).
- **Save as one image is a contact sheet at the images' own size** (the author: "a much higher resolution, to look
  more critically"). Letters and labels grow with the images; only a sheet over 50 million pixels is made smaller,
  and the screen then says by how much. Done in the browser, as before: Python's standard library cannot read PNG
  images, and SMACLE uses nothing else.
- Tested: 4 new checks in `tests/test_compare.py` (489 in all). In a headless browser against made-up comparisons:
  the three states on both screens and in the title; a sheet of 16 images of 832 x 1216 saved at 3587 x 4994 pixels
  (busy made-up images: about 32 MB, 1.6 seconds).
- Not tested: on a real instance and on Windows.

## 0.87.1 - 3 December 2026
- **The comparison has a screen of its own** (the author, 3 December 2026, after the first comparison on a real
  instance: in SMACLE Generate's right-hand column the grid ran over the row of images and the bottom of the page;
  "maybe a pop-up, or a screen of its own"). Pressing Compare opens it in a tab of its own (`/compare`); the grid
  uses the whole width there, with Show which is which and Save as one image as before. Click an image to see it full
  size. Generate's Compare card keeps one line, "N of M done · Open the comparison", also when the card is folded.
  A place still waiting has the shape of the images already there. Save as one image draws a cell 384 pixels wide
  (was 320).
- Tested: 3 new checks in `tests/test_compare.py` (485 in all), among them the page served at `/compare`. In a
  headless browser against a made-up comparison (13 of 16 images): the screen at 1400 and 390 pixels wide without
  sideways scrolling, Generate's line and link, Show which is which (names in the heads), and Save as one image
  before and after (PNG without text chunks, with names only after showing them).
- Not tested: on a real instance and on Windows; whether Windows' browser lets SMACLE open the tab by itself (if not,
  the link in the card does it).

## 0.87.0 - 3 December 2026
- **Compare text encoders** in SMACLE Generate (the author, 3 December 2026: four Qwen3 0.6B encoders for Anima,
  among them the .gguf one, "which is really least prudish?", to be judged blind). A folded card under Seed and
  batch: tick two to six text encoders and choose 1 to 4 seeds (4 by default). Everything else comes from the screen;
  every encoder makes one image per seed with the same seeds (the screen's seed and the next ones, or random ones
  with -1), one encoder after the other so each is loaded once. Before the start the card says how many images
  that is and a guess of the time and cost, from the last image's time and the instance's price, said to be a guess.
  The screen's saved settings are not changed.
- The result is a grid under the image: a row per seed, a column per encoder. **Blind by default**: the columns are
  A, B, C... in a random order, and the screen only learns the names when you press "Show which is which".
  "Save as one image" downloads the grid as one PNG with the letters and seeds only, no names and no settings, to
  judge it later or hand it on without bias. The images themselves are saved as always (with their settings inside
  when that is ticked, so those are not blind). The log names the comparison, never the prompt (rule 5).
- First step of the parked idea "run one prompt through several models"; checkpoints can follow the same way.
- Tested: 17 new checks in `tests/test_compare.py` (482 in all), with a made-up ComfyUI: the jobs and their order,
  seeds, one image per job, a .gguf encoder's own loader, blind letters and their names only after asking, the guess.
  In a headless browser against SMACLE Generate with a made-up comparison: the card, the guess, the grid, "Show which
  is which", and the saved PNG (letters and seeds, no text chunks).
- Not tested: on a real instance, and on Windows.

## 0.86.0 - 3 December 2026
- **Look for a newer ComfyUI-GGUF** (the author: "an update check would not be out of place"), a button under its tick
  box, as with RES4LYF: it asks GitHub for the newest commit and only shows it. Nothing newer means "That is the
  version SMACLE installs". When there is a newer one, "Use the newest instead" (after a question) makes SMACLE
  install that one from the next start of ComfyUI, and "Back to SMACLE's version" undoes it. A setting that is not
  a plain commit id is ignored. On 3 December 2026 SMACLE's pin (6ea2651, 12 January 2026) was GitHub's newest
  (`git ls-remote`).
- Tested: 7 new checks in `tests/test_gguf.py` (465 in all), GitHub's answer made up. In a headless browser the button
  showed a plain message when GitHub could not be asked (the assistant's machine may not reach GitHub's API); the
  real answer was not seen.
- Not tested: the button against GitHub itself, and on Windows.

## 0.85.0 - 3 December 2026
- **ComfyUI-GGUF as an opt-in** (the author: a Qwen3 0.6B text encoder for Anima that he wants exists only as
  .gguf; ComfyUI itself reads no .gguf, SOURCE_REFERENCES 64-65). A tick box in the main screen's ComfyUI extras,
  under RES4LYF and off by default, installs ComfyUI-GGUF (by city96) the next time ComfyUI starts, always the same
  commit (6ea2651, 12 January 2026), with its requirements; a newly installed pack makes an idle ComfyUI restart once,
  as with RES4LYF. A later SMACLE with another pin moves an existing copy to it; a commit that cannot be fetched
  leaves nothing behind. The log says what happened (`/workspace/smacle-gguf.log` on the instance).
- SMACLE Generate then lists the instance's .gguf text encoders next to the others and loads such a one with
  `CLIPLoaderGGUF`, with the encoder type Generate already chooses. For Anima that is "cosmos": ComfyUI's loader has
  no "anima" type and loads a Qwen3 0.6B encoder as Anima's by its weights (SOURCE_REFERENCES 66). "Settings from an image" reads such a workflow back.
  Stability Matrix's Inference does not use it.
- A link from Hugging Face whose file name says text encoder (qwen3, umt5, t5xxl, text_encoder) gets the type
  TextEncoders by itself. Before, a .gguf text encoder landed among the checkpoints and stayed there, because only a
  .safetensors is looked at again after the download.
- The ComfyUI-start message for a busy ComfyUI now says "a node pack" instead of RES4LYF, as it covers both.
- Tested: 16 new checks in `tests/test_gguf.py` (458 in all): the install part of the script run for real in a local
  bash against a local git repository with two commits (installed at the pin, nothing when already there, moved to
  a new pin, nothing left after a failed fetch), Generate's list with and without the pack, the workflow, the import,
  and the guess for Hugging Face links.
- Seen by the author on 3 December 2026 on a real instance of Vast.ai's template: ComfyUI-GGUF installed and loaded
  (ComfyUI's log: "ComfyUI-GGUF: Allowing full torch compile"), and SMACLE Generate listed the downloaded
  `Qwen3-0.6B-heretic-Genesis-F16.gguf` among the text encoders.
- Seen by the author the same evening: an image in SMACLE Generate with an Anima checkpoint, that .gguf text encoder
  (encoder type cosmos) and a separate VAE, in 35 s. ComfyUI's log: "gguf qtypes: F32 (113), F16 (197)",
  "Dequantizing token_embd.weight", "Requested to load AnimaTEModel_".

## 0.84.0 - 3 December 2026
- **Maker's notes on a page with versions for several base models** (the author: "ILL == Illustrious, ANM == Anima";
  a suggestion, not a rule). Many makers put one block of settings per base model on a page, for instance an
  Illustrious block with CFG 6-7 and clip skip 2 and an Anima block with CFG 4-6. The notes mixed both. They now
  show the general lines (those before the first block) and the block for the base model of the chosen version, with
  one line saying what was left out ("Only the settings for Anima; the page also has a part for Illustrious."), in
  SMACLE Generate and in the launcher's console. A block starts at a short line that only names a base model ("#
  Illustrious", "(Pony):", "ANIMA settings", "ILL"), or is one line that starts with one ("ANM: CFG 4.5"). The
  community's short forms count (ILL / IL / ILXL, ANM, NAI / Noob, PDXL, ZIT, SD15, SDXL; SOURCE_REFERENCES 63),
  but only for base models the page's own versions have on Civitai: on "Dot ANM" (Dot Anime), whose versions are
  all Illustrious, "ANM" means nothing and the page is shown as before. A page without such blocks, or a version
  with a base model SMACLE does not sort, is shown as before. The whole description stays on the model page.
- Tested: 13 new checks in `tests/test_notes_bases.py` (442 in all at the time), with made-up pages after real ones (Moonlace:
  an Illustrious and an ANIMA block; Nova Anime XL: general lines, then "(Pony):" and "(Illustrious):"). 0.83.0
  showed the Anima version of the Moonlace-like page all seven lines of both blocks; 0.84.0 shows its three.
- Not tested: against Civitai's real answers (Civitai refuses requests from the assistant's machine).

## 0.83.0 - 3 December 2026
The author, 3 December 2026, during a download from Civitai: "a short pause, then it went on, quickly up to speed
again". Whether that was a part picked up again or 0.82.2's fall-back to one go could not be told afterwards: neither
left a trace. His choice: both of the following, opt-in where possible so it costs as little as possible by default;
and a filter on where models come from.
- **Notes in the log while a download runs.** The downloader on the instance now writes down what happened on the
  way, and SMACLE copies each note into its log (`terminal.txt`, and the logs page) once, with the time:
  - a part that stopped, why ("no data for 30 s", "the server stopped sending", "the server answered 403"), and how
    far the whole download was then; and, once that part is complete, how often it was picked up again;
  - the fall-back of 0.82.2 ("the server sent the whole file instead of a part: downloading it in one go instead,
    from the start"), and a server that offers no parts at all.

  A note never holds a link: the storage links Civitai hands out are signed. These notes cost nothing extra: they
  come with the look at the download that SMACLE already takes every 10 seconds. So they are always on.
- **A fingerprint check after a download from Civitai, opt-in** (main screen, Models card: "After a download from
  Civitai, check the file against Civitai's fingerprint"; off by default). After the download the instance reads the
  file once more, at the lowest priority, and its SHA256 is compared with Civitai's. A match is written in the log
  and remembered, so the check before a later download does not read the file again. A file that does not match is
  damaged: it is removed from the instance (left there, it would make the next download refuse "a different file
  with this name") and the row says "failed" with the reason. While the file is read the row says "checking the
  file…", without a Cancel button. Hugging Face and other links give SMACLE no SHA256, so they are not checked; a
  Civitai file without one is named in the log as not checked.
- **From** next to **Show** above the model list: all sites, Civitai, Hugging Face or other links. Select all and
  Deselect all then work on the models it shows, as with the search box. Not remembered, like the search; adding a
  link sets it back to all sites, so the new model is in sight.
- Tested: 23 new checks in `tests/test_download_checks.py` (429 in all), with whole downloads end to end: the real
  downloader against a local web server that stops a part halfway, sends the whole file instead of a part, or
  offers no parts, and a local bash as the instance. On 0.82.3 the stopped part was picked up as well and the file
  came out whole, without a word in the log; the new checks failed there. In a headless browser against SMACLE's
  screen with six made-up models: From on Hugging Face showed the two Hugging Face models, Deselect all then unticked
  only those, and the tick box was off.
- Seen by the author on 3 December 2026 (Windows, his SMACLE screen): the From filter, on Civitai and the rest.
- Seen on a real instance of Vast.ai's template on 3 December 2026, with the check switched on: a LoRA from Civitai
  matched Civitai's fingerprint (read in under a second), and so did a 3.8B checkpoint (read in 24 s); two files
  from Hugging Face were not checked, as intended. Asked to download the same checkpoint once more, SMACLE called
  it "already on the instance" from the fingerprint the check had remembered, without reading the file again.
- Not seen yet: a note about a part that stopped (none of that day's downloads paused) and a file that does not
  match (only in the tests).

## 0.82.3 - 3 December 2026
- **Where a model comes from, in the model list** (the author: during a download the list did not show whether a
  model came from Civitai or Hugging Face). Under each model's size a small label says "Civitai", "Hugging Face", or,
  for any other link, its website (shortened, whole when you point at it). The search box above the list finds it
  too ("hugging" shows the Hugging Face models). A first try put the label before the file name; at the main
  screen's full width that pushed the end of long file names out of view, so it went under the size instead. To
  make room, the size column is 16 pixels wider and the gaps between columns a pixel narrower. File names keep their
  width (241 pixels instead of 251), enough for a 32-character name in capitals.
- Tested: 3 new checks (406 in all). In a headless browser against SMACLE's screen with six made-up models (Civitai,
  Hugging Face, two other websites), light and dark: every label fits its column and no file name is cut off.
  At phone width the model list was already wider than the screen before this change (576 pixels at 390); it is
  now 586.
- Seen on 3 December 2026 in the author's SMACLE screen on his Windows PC (looked at by the assistant through the
  desktop app's browser pane, with his permission): "Civitai" and "Hugging Face" under the sizes of his models.

## 0.82.2 - 3 December 2026
The last three points of the outside review of 2 December 2026 (docs/DEVELOPER_BRIEF.md, A5 (a), (b) and (e)), each
first reproduced here, with a real OpenSSH 9.6 client and server and a local web server.
- **A space in the Windows user name** (for example `C:\Users\First Last`) split the path of SMACLE's known-hosts file
  in two. ssh then kept the instance's host key in a file named after the part before the space (`C:\Users\First`).
  The path is now given to ssh in quotes. Reproduced: without quotes the key went to a file called `First`, with
  quotes to the right file.
- **Every tunnel listens on 127.0.0.1 only**, and reaches ComfyUI on the instance at 127.0.0.1: Open tunnel, package
  mode and the command line. Until now the address to listen on was left to ssh. With `GatewayPorts yes` in the
  user's own ssh settings, ssh then listened on every network interface, which made ComfyUI reachable from the local
  network. Reproduced: the old form listened on `0.0.0.0`, the new one on `127.0.0.1`. Stability Matrix's Inference
  connects to the package's `--host` launch option (empty: `127.0.0.1`) and `--port` (`InferenceClientManager.cs`
  1037-1052 at 3e85ca6; SOURCE_REFERENCES 4); the ready line only marks the start as complete (`ComfyUI.cs` 662-669).
  *Corrected on 9 December 2026:* this entry said Inference connects to the address in the ready line. SMACLE's own
  checks on the instance have always used `127.0.0.1:18188`.
- **A download in parts from a server that sends the whole file instead of a part**: until now every part downloaded
  the whole file and the download failed at the end ("size mismatch"), after costing several times the file's size.
  Now the first part notices it (no "206 Partial Content"), the other parts stop, and the file is downloaded once,
  in one go. Reproduced: the old script ended in "size mismatch", the new one has the whole file.
- Tested: 4 new checks (403 in all), each first seen failing on 0.82.1. The real OpenSSH runs were done once in the
  assistant's session; the checks themselves look at the command SMACLE builds.
- Seen by the author on 3 December 2026, with Windows' own OpenSSH on a real instance of Vast.ai's template:
  SMACLE's own tunnel opened (0.82.2 and 0.83.0); from Stability Matrix through the stand-in (0.16.1, with SMACLE
  0.83.0) the tunnel opened on 127.0.0.1:8188, Inference made an image (an Anima checkpoint, with an upscaler)
  and the temp-folder clean-up removed it from the instance afterwards. Downloads in parts from Civitai (a 3.9 GB
  checkpoint) and from Hugging Face (an upscaler) arrived. The fall-back to one go did not occur there (not
  expected: both sites send parts). A Windows user name with a space was not part of that test; that case was
  only reproduced here.

## 0.82.1 - 2 December 2026
- **Fixed: from the 61st image in one session, the row under the image stood still** (found by the author: "the
  newest image cannot be opened and the row no longer refreshes; max 60?"). The screen gets the last 60 images and
  redrew the row only when their number changed, and that number stays 60 from then on. So a new image did not
  appear in the row, and was not shown big either. The status now also says how many images there are in all, and
  the row follows that. The row still holds the last 60; older ones are in the folder (**Open folder**). The bug was
  there from the start; it only shows after 60 images without closing SMACLE.
- Tested: 2 new checks (399 in all), first seen failing on 0.82.0. In a headless browser against SMACLE's screen with
  59 to 62 made-up images: before the fix the row and the big image stayed on image 60; after it they showed 61 and 62.
- Not tested: on a real instance.

## 0.82.0 - 2 December 2026
- **Hires fix in SMACLE Generate** (the author, 2 December 2026; parked until now). A new card **Hires fix** under
  Size: **Off**, **1 pass** or **2 passes**. A pass makes the image, enlarges it (with an upscale model on the
  instance, or plainly), scales it to the size times **Upscale by** (1 to 2), and paints it again with the same seed
  and a **Denoise** (0.05 to 1). These are the nodes, in the same order, that Stability Matrix's Inference uses for
  its HiresFix (SOURCE_REFERENCES 58); only the rounding of the size differs (59).
- Sampler and scheduler are those above. Steps and CFG are too, unless a pass has its own: the empty fields show
  "same (25)". With a denoise, ComfyUI runs exactly that many steps at the bigger size (SOURCE_REFERENCES 60), so
  fewer steps in a pass save GPU time.
- Each size is rounded to a multiple of 16, like Scale; ComfyUI's VAE would otherwise cut the edge off. The card
  shows the size after each pass, and a size over 4096 per side is refused before anything is sent. The order is
  Scale, generate, the hires passes, then **Upscale with** at the end.
- No tiled VAE: ComfyUI decodes in tiles by itself when memory runs out (SOURCE_REFERENCES 61).
- Hires fix starts **Off** every time Generate opens, like "Upscale with"; the numbers of each pass are remembered.
  The defaults are x1.25 / denoise 0.30 and x1.20 / 0.25.
- Settings from an image read hires fix back: SMACLE's own passes exactly, Stability Matrix's HiresFix (its
  ImageScale and VAEEncode are no longer "nodes Generate does not have"), a second sampling at the same size, and
  A1111's "Hires upscale", "Denoising strength", "Hires steps" and "Hires upscaler". A hires fix Generate cannot do
  (say x3) is named and left as it was. SMACLE's own parameters text now carries A1111's words for its first pass.
- Tested: 12 new checks (397 in all): the workflow of 0, 1 and 2 passes (node by node, sizes 1040 x 1520 ->
  1296 x 1904 -> 1552 x 2288 with scale 1.25, the same seed, steps and CFG taken over or a pass's own), the refusals,
  the card, and reading hires fix back from SMACLE's own workflow, Stability Matrix's node chain (built after its
  source, not taken from a real image), A1111 text and an x3 one. In a headless browser against SMACLE's screen with
  made-up lists: the card switches between off, 1 and 2 passes, shows the sizes (in red over 4096) and "same (25)",
  sends both passes, and an imported two-pass image fills it; at 400 pixels wide it fits, and in dark mode too.
- Seen working by the author on a real instance (3 December 2026): hires fix with 1 pass and with 2 passes.
- Not tested: whether a pass's model upscale and bilinear scale look as good as Inference's (the same nodes, by its
  source).

## 0.81.1 - 2 December 2026
Two of the five points from an outside review of 2 December 2026 (docs/DEVELOPER_BRIEF.md, A5 (c) and (d)): the two
that can be checked completely without a rented machine.
- **On Linux and macOS, SMACLE's folder is its owner's only.** `~/.smacle` is now `0700`, and the Vast.ai key, the
  tokens, the settings (which can hold a prompt) and the lock file (which holds the screen's secret) are `0600`, also
  when an older SMACLE made them: the folder is closed at every start, a file when it is written again. Until now
  they had the default `0755` / `0644`, so other users of the same computer could read them. The SSH key was already
  `0600` (ssh-keygen). Windows is unchanged: the folder sits in the user's own profile.
- **An ssh process SMACLE ends is now waited for.** Close tunnel, closing a lasting connection, the `ssh -v` look
  after a time-out, and Ctrl+C on the command line or in package mode. Until now they were ended without waiting, so
  on Linux and macOS they could linger as zombies for a while, and package mode's last line said "ssh exit code
  None". One that ignores the request to stop is killed after two seconds.
- Tested: 7 new checks (385 in all), each first seen failing on 0.81.0: the folder and files as `0755` / `0644`
  became `0700` / `0600` (also an open file from an older SMACLE, and the folder at the start); a closed tunnel, a
  stubborn process and a closed lasting connection all ended with an exit code. Linux only: the checks run on Linux.
- Not tested: macOS (the same POSIX calls as on Linux; not run there), and Windows on a real PC. On Windows the
  permission code is skipped; the waiting is the same code as on Linux. The other three points (a space in the user
  name, `127.0.0.1` in the tunnel, HTTP 206 in downloads) change how SMACLE connects or downloads, so they wait until
  they can be checked on a real instance.

## 0.81.0 - 1 December 2026
- **Settings from an image, in SMACLE Generate** (the author, 1 December 2026: "make images importable, perhaps
  compatible with Stability Matrix's Inference"; dropped on 20 November, now taken up). A button **Settings from an
  image** at the top, next to "ComfyUI log", or drop a PNG anywhere on the screen (also one of the pictures in the row
  under the image). It reads, in this order: the workflow inside the image (SMACLE's own images, ComfyUI's), Stability
  Matrix's settings (`parameters-json`), and A1111-style text (Stability Matrix, A1111, Forge, Civitai); each fills in
  only what the ones before it did not have. A box under the title says what was filled in, what was left as it was,
  and why (a model, LoRA, sampler or upscaler that is not on the instance; hires fix; `<lora:…>` tags in the prompt;
  nodes Generate does not have). The prompt is filled in exactly as it is in the image. The seed is the image's own;
  Random under Seed gives a new one. The size is the size it was generated at, so the scale goes back to x1.00.
- Everything stays on this PC. The browser reads the image's text chunks and sends only those to SMACLE
  (127.0.0.1), never the picture; nothing of it is logged or saved (rule 5). Models are found by name in the
  instance's own lists, also in another folder or without the extension. With a fingerprint (Stability Matrix's
  SHA256, A1111's short "Model hash") or a Civitai version, only what this PC already knows is used: your model list
  and the fingerprints SMACLE read on the instance. Nothing is asked online.
- **SMACLE's images carry the text Stability Matrix's Inference reads.** With "Save the settings, prompt and workflow inside
  each image" ticked, an image also carries `parameters`: the A1111-style text that Inference reads when an image is
  dropped on it (it never uses ComfyUI's workflow), written exactly as Stability Matrix writes its own. Both ways home
  (straight to this PC and via the instance). By Stability Matrix's source (public `main` 3e85ca6, read, not run;
  SOURCE_REFERENCES 53-57), Inference then
  fills in the prompt, negative prompt, steps, CFG, seed, size and model (by file name). It fills in the sampler only
  for the 28 names in its own table ("Euler a", "DPM++ 2M Karras", ...); others are written in ComfyUI's names
  ("er_sde simple"), which SMACLE reads back. It does not take LoRAs, text encoder, VAE, CLIP skip or upscaler from
  such text. There is no "Model hash": with a hash it cannot find, Inference does not fall back to the name.
- Text inside images: plain ASCII as before; anything else (an é, Japanese) now as UTF-8 in an iTXt chunk.
  Stability Matrix reads the older Latin-1 form as UTF-8, so an é came out wrong there.
- SMACLE Generate: warnings ("This type needs its own text encoder", a suggested setting not on this ComfyUI) now
  have their amber colour; the style was missing on that page.
- Tested: 40 checks in a new `tests/test_image_settings.py`, 378 in all. They cover both ways home, SMACLE's own
  image back to exactly its settings, a Stability Matrix image (a CFG written "4,5" in its text, the model found by
  fingerprint under another name, LoRAs by Civitai version), Forge text, a workflow from elsewhere, compressed text
  chunks, rubbish, and the prompt never printed. Stability Matrix's way of reading (ReadTextChunk, Parse) is copied
  into the test in Python: that shows what it would read, not that it does. In a headless browser against SMACLE's
  screen with made-up lists: the button, a dropped file and a dropped picture from the row all filled in the fields
  and the box; only the text chunks were sent (about 2 KB, never the picture); a plain PNG gave the "carries no
  settings" message; at 400 pixels wide in dark mode the box fits.
- Seen by the author (2 December 2026, on a real instance): an image made with Stability Matrix's Inference through
  the stand-in (with HiresFix) dropped on SMACLE Generate. It was read from the workflow inside the image: Stability
  Matrix's images also carry ComfyUI's `prompt`, which was not known before. Prompt, negative prompt, sampler,
  scheduler, steps, CFG, seed, size, batch size, text encoder, VAE, upscaler and LoRAs were filled in. The box named
  the model that was not on the instance, the second pass (hires fix) and the nodes Generate does not have
  (ImageScale, VAEEncode).
- Seen by the author (2 December 2026): a new SMACLE image, made with "Save the settings, prompt and workflow inside
  each image" ticked, dropped on Inference's Text to Image tab: Inference took it ("works"). Before that, an image
  made with the tick box off gave Inference's "Could not parse image metadata ... File does not contain SMProject or
  Parameters Metadata", as expected: such an image carries no text at all.
- Not tested: a Stability Matrix set to a language with a decimal comma. By its source, Stability Matrix writes CFG in its text in the number format
  of its language and reads it back the same way (a suspicion, not run). That is why SMACLE reads Stability Matrix's
  JSON first.

## 0.80.0 - 1 December 2026
- **SMACLE Generate: a Scale under Size** (the author, 1 December 2026: "more pixel room to generate in"). A slider
  from x1.00 to x2.00 in steps of 0.05 makes the image bigger in the same ratio; next to it the size that gives and
  its megapixels ("x1.25: 1520 x 1040 (1.6 MP)"; 1216 x 832 at x2 is 2432 x 1664). A scaled side is rounded to a
  multiple of 16, a half upwards; at x1.00 the size stays exactly as typed. Above x1.5 a calm note says that many
  models can start to repeat things (a second figure, an extra head); above 4096 per side the size turns red and the
  job is refused before anything is sent. The scale is remembered with the other settings; "Use these settings" with
  the examples' size sets it back to x1.00. This is not a hires fix: the image is generated at the bigger size from
  the start (a hires fix stays parked). "Upscale with" works on top of it.
- Tested: 6 new checks in `test_package.py` (5 failed on 0.79.0; the sixth was added with the reset), 338 in all. In
  a headless browser: x1.00, x1.25 and x2.00 on 1216 x 832 showed 1216 x 832, 1520 x 1040 and 2432 x 1664, the note
  above x1.5, and 2560 x 1440 at x2 in red with "Too big".
- Seen working by the author on a real instance (1 December 2026).

## 0.79.0 - 29 November 2026
- **A search box over the model list** (the author, 29 November 2026: "with 2000 models you want to find a 'Cat
  Tower' easily"). Main screen, Models, on its own line above Select all: "Find in your list". Every word typed must
  occur in a model's name, file name, base model or type ("wan low" finds "Wan 2.2 low"). It works together with
  Show and Sort, folded in or not, and while a set is changed. Select all and Deselect all then work on the models
  it shows. The line under the list says how many match. Not remembered: after a reload the list is whole again.
- Adding a link clears the search and sets Show back to "all", so the new model is always in sight (a parked wish
  of the author's, 22 November 2026).
- Tested: 4 new checks in `test_model_sets.py` (they failed on 0.78.0), 332 in all. In a headless browser with 30
  made-up models: "cat" showed the two cat models with "2 models matching ...", "anima" also found a model by its
  base model, "zebra" said that nothing matches, and Select all / Deselect all sent only the two matches.
- Seen working by the author (29 November 2026): "rcan" with Show on "on the instance" found the one upscaler,
  with "1 model matching ..." under it.

## 0.78.0 - 29 November 2026
- **CLIP Vision as a type in the model list** (the author, 29 November 2026). Stability Matrix's image-to-video tab
  asks for a CLIP Vision model with Wan and takes its list from ComfyUI's `models/clip_vision` on the instance
  (SOURCE_REFERENCES 49); SMACLE had no such type, so a CLIP Vision file landed among the checkpoints. Now "ClipVision"
  (Stability Matrix's own name for it) goes to `models/clip_vision`, and a link whose file name or folder says
  clip_vision gets that type by itself, for example Wan's `clip_vision_h.safetensors` from Comfy-Org's
  "Wan_2.1_ComfyUI_repackaged" on Hugging Face (folder `split_files/clip_vision`). The check after a download never
  moves a model listed as CLIP Vision: a full CLIP model also holds a text encoder's names.
- Found on the way, for Stability Matrix's developers (docs/DEVELOPER_BRIEF.md B12 and B13, SOURCE_REFERENCES
  50-52): Inference names an uploaded input image `Inference\<name>` (a Windows path), which ComfyUI on the
  instance (Linux) cannot find ("Invalid image file"), so image-to-video does not work through SMACLE yet; and the
  uploaded images stay in the instance's `input/Inference/`.
- docs/SOURCE_REFERENCES.md: a doubled row (#47 glued to #44) removed.
- Tested: 4 new checks and 1 changed in `test_vast_folders.py`, 328 in all. 4 of the 5 failed on 0.77.4; the
  fifth (never moved) passed there only because the folder was wrong, and failed once the folder was right and
  before the guard was added.
- Seen by the author on a real instance (29 November 2026, Wan 2.2 image-to-video from Inference through the
  stand-in): with `clip_vision_h.safetensors` downloaded to the instance, the `CLIPVisionLoader` error was gone;
  only `LoadImage`'s "Invalid image file: Inference\..." was left (B12, Stability Matrix's side).

## 0.77.4 - 29 November 2026
- Main screen, model sets (the author's video, 29 November 2026: "tick it by itself on a new instance" seemed not to
  be kept). It was: only one set at a time has it, so ticking it for one set took it away from the other without a
  word. Still one set at a time (the author's choice: clearer, even if less intuitive), but now said plainly, with the
  word people know for it: the tick box reads "Default set for new instances", the list of sets marks that set
  "default", the text next to the tick box says which set is the default now when another set is chosen in the list
  ("(now "test456")"), and the message names the set that lost it ("... instead of "test456""). The sets row is two
  lines now: the set and its buttons, then the tick box and "Save as set", so the row no longer changes shape when
  another set is chosen.
- Tested: 3 new checks and 1 changed (3 of these 4 failed on 0.77.3), 324 in all. In a headless browser: both lines
  of the sets row stay one line each at the screen's usual width, also with the note and with a 40-character set
  name (the note shortens it).
- Seen working by the author (29 November 2026).

## 0.77.3 - 29 November 2026
- Main screen, model list (the author, 29 November 2026: "show fewer, but include selected"): folded in, the list
  shows the first 10 and every ticked model after them too, beyond the usual limit; while a set is changed, every
  model of that set. The line under the list says how many: "Showing the first 10 of 35 models, and the 2 ticked
  further down." "Show all" works as before.
- Tested: 1 new check (failed on 0.77.2), 321 in all. In a headless browser with 14 models, the 12th and 14th
  ticked: the first 10 and those two shown, with that line.
- Seen working by the author (29 November 2026).

## 0.77.2 - 29 November 2026
- Seen by the author on a real launch from Stability Matrix (0.77.1): only the stand-in's first line had its mark;
  SMACLE's own lines during the start ("SMACLE 0.77.1, package mode", "Starting ComfyUI …", the launch options, the
  tunnel, the mirror and the diffusion models, "ComfyUI uses: …") had none, because package mode switched the marks on
  only once ComfyUI's log followed. Now from SMACLE's first line on, and a failure's one sentence on standard error
  (exit code 1) starts with the mark too. The line before ComfyUI's log now says the lines start with "<< [instance]".
- Tested: 2 new checks (both failed on 0.77.1; the first in the simulated launch from start to ready line), 320 in
  all.
- Seen in Stability Matrix on a real instance (29 November 2026, by the author, through the stand-in 0.16.1): the
  marks in the console from SMACLE's first line on.

## 0.77.1 - 29 November 2026
- **Who says what in the launcher's console** (package mode; the author, 29 November 2026: SMACLE's lines should stand
  out). Colours are not possible there: Stability Matrix's console removes colour codes (read in its source,
  SOURCE_REFERENCES 48). So every line now starts with a mark of the same width: `>> [SMACLE]   ` for everything
  SMACLE itself prints (also lines that used to have no word in front, such as "Starting ComfyUI on instance …",
  the launch options, RES4LYF and the sample models), `<< [instance] ` for ComfyUI's log on the instance. Plain ASCII
  on purpose: the console gets Python's text in the Windows code page and reads it as UTF-8, so a symbol such as ▶
  could arrive garbled. The new-launch banner now explains the marks ("Who says what in this console"). Not marked:
  the ready line `To see the GUI go to: …` (Stability Matrix waits for it; the launch contract keeps it exactly),
  empty lines and the banner. The marks also land in terminal.txt and so on the logs page; ComfyUI's lines still do
  not (prompts).
- Tested: 5 new checks (the stand-in's marked first line, which first crashed the stand-in because SMACLE was not
  loaded yet at that point; fixed before it left this workspace), 6 updated, 318 in all. Not yet seen in Stability
  Matrix.

## 0.77.0 - 29 November 2026
- **A logs page** (the author's wish, 29 November 2026). Main screen, a new card at the bottom, **Advanced** (the first
  piece of the parked "advanced" idea): **Open the logs** opens a page in a new tab with every log on one page, each in
  its own box with a title and a line saying what it is:
  - **SMACLE on this PC**: the last 400 lines of `terminal.txt`;
  - **ComfyUI on the instance**: the last 200 lines of `/var/log/portal/comfyui.log`;
  - **Services on the instance** (`supervisorctl status`) and **Start of the instance**
    (`/var/log/portal/provisioning.log`);
  - every other log of Vast.ai's template in `/var/log/portal/` (its last 60 lines each).
  SMACLE's own log is read every 3 seconds; the instance's logs come in **one** SSH command on the lasting connection,
  every 15 seconds, and only while the page is in view ("Pause updates" stops both; "Refresh now" asks at once). Each
  box has "Copy" and "To the newest", keeps your place when you scroll up and follows the newest lines at the bottom.
  What is shown is cleaned: your own tokens and the Vast.ai key (exact), and anything that looks like a token
  (`token=`, `api_key:`, `password=`, `Bearer …`, `hf_…`, also the template's `OPEN_BUTTON_TOKEN=`), become
  `[hidden]`; your prompts of this session `<prompt>`; colour codes go, a progress bar shows its last state, a line of
  over 1,000 characters is cut. The page asks with the screen's button token and carries the disclaimer.
- Tested: 12 new checks (`tests/test_logs.py`: SMACLE's log from a temporary terminal.txt, the instance's logs from a
  local bash against a temporary log folder), 313 in all. The page looked at in a headless browser, light and dark,
  served by SMACLE's own screen server with sample logs. Not yet seen on a real instance; which logs Vast.ai's
  template really has besides comfyui.log was read in vast-ai/base-image (41c7542), not looked at on an instance.

## 0.76.6 - 28 November 2026
- Seen by the author (28 November 2026, no instance running, Show on "on the instance"): "Change this set" said
  "8 now", but the list was empty ("None of your models is on the instance"), so those 8 could not be seen or
  changed. While a set is being changed, the whole list is now shown, with the set's models first (in the order they
  had when changing began, so nothing jumps while you click). The Show filter is greyed out at "all" meanwhile and
  comes back as it was after Save or Cancel. A set can be changed with or without an instance (a check guards that
  now too).
- Tested: 2 new checks (the view check failed on 0.76.5), 301 in all. His situation rebuilt in a headless browser (no
  instance, filter on "on the instance", a set of 8 among 12): the 8 at the top, ticked; after Cancel the filter back
  on "on the instance". Not yet seen on a real instance.

## 0.76.5 - 28 November 2026
- Main screen, model list (the author, 28 November 2026: long names made rows tall and hard to scan):
  - a model's name is at most 60 characters (cut at a word where possible) on at most two lines, ending in "…";
  - a long file name is shortened in the middle, so its start and its end (such as `fp16.safetensors`) stay;
  - hovering over either shows it in full;
  - the name column has more room: the size, type, status and button columns are a little narrower (70, 122, 105
    and 150 pixels; "Delete on instance" measured at 140), the gaps 6 instead of 8 pixels, the names 14 pixels, and the
    tick-box column 26 pixels for the larger boxes of 0.76.3.
- Tested: 1 new check (failed on 0.76.4), 299 in all. Looked at in a headless browser with long names, at 1000 and
  700 pixels wide.
- Seen on a real instance (28 November 2026, by the author): the shortened names and file names, the list now easy
  to scan. Some names still take two lines; that is where the line is drawn (the author: not overdoing it). Seen
  earlier that day (0.76.2 / 0.76.3): a set of 8 models saved with the models on the instance, and their grey ticks.

## 0.76.4 - 28 November 2026
- Main screen, model list (the author, 28 November 2026, after trying 0.76.3 on a real instance): with **Show** on
  "all" the list is about your whole selection rather than this instance, so a model on the instance now has a normal
  (blue) tick box there that you can tick and untick; "Select all" then ticks those too. Nothing is downloaded twice:
  "Download selected to instance" still skips what is there. With **Show** on "on the instance" the boxes stay greyed
  out as before (0.66.0, with the grey tick of 0.76.2).
- Tested: 1 new check (failed on 0.76.3), and the check of 0.66.0 for the greyed-out box now follows the new rule;
  298 in all. Both views looked at in a headless browser. Not yet seen on a
  real instance.

## 0.76.3 - 28 November 2026
- Main screen, Models: the tick boxes are half as large again (20 instead of 13 pixels), only in that section (the
  author: clearer, also the grey tick of a model on the instance).
- Tested: 1 new check, 297 in all. Measured and looked at in a headless browser. Not yet seen on a real instance.

## 0.76.2 - 28 November 2026
- Seen on a real instance (the author, 28 November 2026, 0.76.1): a set saved with the models on the instance had
  them (8 of 8), but "Tick this set" seemed to do nothing for them: a greyed-out box never showed a tick. Now it shows
  one, greyed out, when the model is ticked: "in your selection for a next instance, nothing to download here". Its
  tooltip says that putting it in a set or taking it out goes through "Change this set". Seen on that instance too
  (0.76.1): "Save as set" took the 8 models on the instance.
- Tested: 1 new check (failed on 0.76.1), 296 in all. Looked at in a headless browser. Not yet seen on a real instance.

## 0.76.1 - 28 November 2026
- Found while testing 0.76.0 on a real instance (the author, 28 November 2026): the models already on the instance
  never got into a set. Their tick boxes are greyed out (0.66.0), so they could not be ticked, and "Select all"
  even removed their hidden ticks. Now (the author's choice):
  - **"Save as set"** (was "Save ticks as set") saves the ticked models and every model of your list that is on the
    instance now; the message says how many of each.
  - **"Change this set"**: the list's tick boxes then show the set, also for the models on the instance, and can all
    be ticked. "Save" replaces the set, "Save as new set" keeps it under another name, "Cancel" leaves it. Your
    download ticks stay as they are meanwhile.
  - **"Select all"** no longer removes the hidden tick of a model on the instance (as 0.66.0 meant it). "Deselect
    all" still unticks everything.
- Tested: 6 new checks (5 failed on 0.76.0), and the check of 0.60.0 that expected "Select all" to untick models on
  the instance now expects it to leave them; 295 in all. Changing a set looked at in a headless browser. Not yet seen
  on a real instance.

## 0.76.0 - 28 November 2026
- **Sets of models** (the author's wish, 28 November 2026). Main screen, model list, a new row under Select all /
  Deselect all: tick models, type a name and press "Save ticks as set"; "Tick this set" ticks exactly those models
  again. Several sets can be kept (saving under an existing name replaces that set). One set at a time can be ticked
  by itself on a new instance ("tick it by itself on a new instance"; the first set you save is that one until you
  choose another or none). It is only ticked: downloading stays your own click on "Download selected to instance"
  (the author chose this over downloading by itself). On a new instance the screen says so: the filter now shows only
  the models not on it yet, and which set was ticked. A model removed from your list is left out of its sets, and the
  screen says how many. Kept in the settings (`model_sets`, `standard_set`), on this PC.
- Tested: 15 new checks (`tests/test_model_sets.py`), 289 in all. The new row looked at in a headless browser, wide
  and narrow. Not yet seen on a real instance.

## 0.75.1 - 28 November 2026
- Main screen, model list: on a new instance the "Show" filter switches to "not on the instance" by itself (the
  author, 28 November 2026), so you see straight away what still has to go there. This happens once per instance, the
  first time the list is shown for an instance SMACLE has not worked with before (the instances SMACLE has seen are
  kept in the settings, the last 50). You can switch the filter back as always. Only the main screen does this; the
  Generate screen asking for the same list first changes nothing. The first time 0.75.1 runs, the instance at hand
  and every instance SMACLE has had an SSH connection to before count as known, so updating does not change your
  filter.
- Tested: 3 new checks (the first failed on 0.75.0), 274 in all. Not yet seen on a real instance.

## 0.75.0 - 28 November 2026
- **SMACLE Generate removes its own jobs from ComfyUI's job history** (the author, 28 November 2026). ComfyUI keeps
  every job, the prompt included, in its memory on the instance until it restarts (up to 10,000 jobs; `execution.py`,
  `PromptQueue`, ComfyUI 5f0d863). Generate now deletes its own job there (`POST /history` with `{"delete": [id]}`;
  `server.py` 1305-1316) as soon as ComfyUI has finished it and the images are on this PC; also a job that failed or
  was stopped. Not earlier, because "Via the instance" reads the history to find its images. Jobs of other programs
  on the same ComfyUI (Stability Matrix's Inference) are left alone: Inference takes its images from that history.
  If the connection to ComfyUI drops between the end of a job and this step, that job stays in the history until
  ComfyUI restarts or the instance stops.
- **A tick box: "Forget my prompts when this screen closes"** (Generate, under the negative prompt; off unless you
  tick it). Until now Generate kept the last prompt and negative prompt in the settings file
  (`%USERPROFILE%\.smacle\settings.json`) for next time. With the tick on, they are not saved there: the default
  prompts are saved in their place, ticking it removes a prompt saved earlier at once, and the other settings are kept
  as before. Images still carry their prompt when "Save the settings, prompt and workflow inside each image" is
  ticked; the text next to the tick box says so.
- Tested: 13 new checks (`tests/test_forget.py`; the history check failed on 0.74.1) with a fake ComfyUI, 271 in all.
  The tick box looked at in a headless browser.
- Seen on a real instance (28 November 2026, by the author, running 0.76.0): ComfyUI's job history (`/history`) empty
  after a job made in Generate, and with the tick on, the default prompts back after closing and opening Generate.

## 0.74.1 - 28 November 2026
- After "Start instance" the screen fell back to the Start button a few times, as if nothing had happened (the author,
  28 November 2026): Vast.ai keeps reporting the instance as stopped for a while after it was asked to start. The list
  now also looks at what was asked (`intended_status`, as Vast.ai's own CLI does: vast-cli `vast.py` 8238 and 8727,
  commit 50c16ea) and shows "starting (now: exited)" or "stopping", without a Start or Stop button meanwhile.
- Tested: 1 new check (failed on 0.74.0), 258 in all. Not yet seen on a real instance.

## 0.74.0 - 27 November 2026
- **Remove the template's sample models, if you want** (the author: needless space when they are not used). Main
  screen, "ComfyUI extras": a tick box, off unless you switch it on. When on, SMACLE removes SDXL Turbo
  (`sd_xl_turbo_1.0_fp16.safetensors`, a real file of about 6.9 GB in /workspace) and SD 1.5
  (`v1-5-pruned-emaonly-fp16.safetensors`, only a link into Vast.ai's image, so no space freed) from ComfyUI's
  checkpoints folder before it starts ComfyUI, in SMACLE's own screen and in package mode. A model with the same name
  in your own list is never removed. The log says what was removed and how much was freed. Whether the template puts
  them back at a later start was not checked; the removal then simply runs again.
- Tested: 3 new checks with a simulated instance (off by default; a sample in your own list stays; the SD 1.5 link
  goes without touching the file it points at; SDXL Turbo goes with a line in the log), 254 in all.
- Seen on a real instance (29 November 2026, by the author, package mode through the stand-in, SMACLE 0.76.6): "Removed
  the template's sample model(s) from instance …: sd_xl_turbo_1.0_fp16.safetensors, v1-5-pruned-emaonly-fp16.safetensors
  (6.9 GB freed)", together with RES4LYF's install and one restart of ComfyUI for it.

## 0.73.1 - 27 November 2026
- Main screen, model list: the file size has a column of its own, in bold, instead of after the file name (the
  author: it has to stand out more). Looked at in a headless browser; 251 checks still pass.

## 0.73.0 - 24 November 2026
- **SMACLE Generate: click the finished image to see it larger** (the author's wish: a tall image was small in its
  frame). It floats over SMACLE Generate in a panel as tall as the window allows; the page stays visible, dimmed,
  behind it (not full screen: that was too much, the author said). A click outside it, the x or Esc closes it. The
  live preview is not opened this way, and nothing animates (rule 10).
- Tested in a headless browser (screenshot looked at): the panel opens over the page, a click on the image keeps it
  open, the x and a click outside close it, a click on the live preview does nothing; 1 new check, 251 in all. Seen
  working on Windows by the author on 24 November 2026.

## 0.72.0 - 24 November 2026
- **Before a download, SMACLE compares fingerprints instead of only the file name** (the author's idea). Until now a
  file with the same name on the instance counted as "already there", even when it was another version, and the same
  file under another name was downloaded again. Now Civitai's own SHA256 of the file (from its version data, kept
  with the model in your list; for older entries asked once, without your token) is compared with the fingerprint of
  what is on the instance:
  - the same file under the same name: not downloaded again, and the log says it was checked;
  - another file under the same name: left alone, nothing downloaded, and the list says to remove the other one
    first ("Delete on instance");
  - the same file under another name: a link under the new name instead of a second download.
  Fingerprints SMACLE has read on an instance (also by the automatic look-up) are remembered per path and size, so a
  file is read only once, at the lowest priority, and the log says how long it took. Nothing extra goes to Civitai.
  Models without a SHA256 from Civitai (Hugging Face, other links) keep the name check, and the log now says so
  ("not compared by fingerprint"); until now "already there" was not logged at all.
- Tested: 9 new checks in `tests/test_fingerprints.py` (a simulated instance with real files, a fake Civitai), all
  checks also run with every connection outside this PC blocked; 250 in all.
- Seen on a real instance on 24 November 2026: a Civitai link to a file that was already there under the same name
  (5.9 GB): its fingerprint was read once (4 s), it matched, and nothing was downloaded; the second time it was not
  read again. Also seen that day (0.71.0): with the switch off, nothing was looked up; switched on, a new Anima
  checkpoint was identified ("fingerprint of 4.2 GB took 2 s"), and the one-time notice and the switch in the main
  screen work. The other two cases (another file under the same name, the same file under another name) were only
  tried with a simulated instance.

## 0.71.0 - 24 November 2026
After a review (24 November 2026) of the automatic look-up of 0.69.0, the author chose: no token, and on by default
with a notice and a switch.
- **Look-ups by fingerprint go without your Civitai token.** Civitai's look-up by file hash is public ("Auth:
  Public", developer.civitai.com/site/reference/model-versions); with the token, Civitai could tie your whole model
  collection to your account. Now it is asked without the token first, and only when Civitai does not know the file
  that way (and a token is set) once more with it. This covers every look-up by fingerprint: the automatic one,
  "Identify via Civitai", LoRAs, and "Adopt" before deleting an instance. Checked on 24 November 2026 without a
  token: a model with Civitai's highest mature level (nsfwLevel 31) was found on civitai.red; civitai.com and
  civitai.green could not be reached from the machine that checked.
- **The automatic look-up can be switched off**: main screen, under Models, a tick box (on by default), and a
  one-time notice there that says what it does. In package mode the first console line about it says where to
  switch it off.
- The log says how long each fingerprint took and how large the file was ("fingerprint of 4.2 GB took 21 s").
- Tested: 4 new checks (anonymous first, the token only after "not found", once without a token, the switch);
  they failed on 0.70.0 (the token went with the first question). 241 in all. Seen on a real instance on 24 November
  2026 (see 0.72.0).

## 0.70.0 - 22 November 2026
- `smacle.bat -tekk` :3
- Tested: 2 new checks, 237 in all.

## 0.69.0 - 22 November 2026
- **Unknown checkpoints are identified by themselves** (decided by the author on 22 November). After the tunnel
  opens (SMACLE's own screen and package mode), every checkpoint and diffusion model on the instance that SMACLE does
  not know yet is fingerprinted there (SHA256, at the lowest priority, one at a time, from 30 s after the tunnel
  opened) and looked up at Civitai. The answer is remembered per file name and size, "not on Civitai" too, so each
  file is asked once; a file that changed size is asked again; a passing problem at Civitai is not remembered. No
  tick box: Civitai only learns which models you have. One line in the log per file. Why: Stability Matrix's
  Inference chooses its workflow from what it knows about a model (an Anima checkpoint SMACLE did not know got the
  plain workflow and failed), and SMACLE Generate's settings and maker's notes need the base model.
  The "Identify via Civitai" button stays, for a file added while the tunnel is open.
  Links count when they point outside the models folder: Vast.ai's template links SD 1.5 from `/opt/model_store`
  (seen on a real instance on 22 November: the first version of this skipped every link, so only SDXL Turbo was
  looked up; it was found "not on Civitai"). Links to files inside it (the stand-in's) are skipped, as those files
  are listed already.
- Seen on a real instance on 22 November 2026 (0.68.1): Inference's images left the temp folder a minute after the
  last job, not while jobs were still running (5 and 6 images in a row).
- Tests: one check of 0.68.1 failed on GitHub ("Vast.ai out of reach is a NoAnswer"): it simulated Vast.ai being
  offline by replacing `urlopen`, which `call()` no longer uses since 0.68.1, so on GitHub it reached the real
  Vast.ai. Here it passed only because this machine cannot reach Vast.ai. The check now replaces the opener too; all
  checks were run once more with every connection outside this PC blocked, and none tried one. The program itself
  was not affected.
- Seen on a real instance (22 Nov, before the link fix): the one unknown file was found, looked up and remembered.
- Seen on a real instance (22 Nov, after the link fix): a newly downloaded Anima checkpoint and the template's SD 1.5
  link were both looked up at launch (the Anima one found, SD 1.5 "not on Civitai").
- Tested: 4 new checks with a simulated instance (which files count as unknown, the look-ups and what is
  remembered, asking again only after a passing problem, the fingerprint), 235 in all with the stand-in's. Not yet seen on a real
  instance; the time a fingerprint takes for a large file there was not measured.

## 0.68.1 - 22 November 2026
Security review of everything since the review of 10 November (0.46.0). Each finding was first reproduced by a
check that failed on 0.68.0, then fixed; the checks are in the new `tests/test_security.py`, together with the
0.46.0 fixes, which were tested by hand scripts until now. Nothing here was seen on a real instance.
- **A token or the Vast.ai key could follow a redirect to another host.** Python's urllib copies an `Authorization`
  header to wherever a redirect points (checked with Python 3.13). SMACLE's own requests to Civitai and Hugging Face
  (look-ups, maker's notes) and to Vast.ai's API followed redirects that way. Not known whether those sites ever
  redirect to another host; if they did, the token or key went along. Now the header is dropped when the scheme,
  host or port changes; a redirect within the same host keeps it. The downloader on the instance and the size look
  already did this.
- **The maker's notes could send the Civitai token to another site.** For a checkpoint added as a direct link whose
  address looked like a Civitai page (`.../models/12?modelVersionId=34`), the notes were asked from that link's host,
  with the token. Now only a Civitai site is asked; otherwise the notes say the page is not on Civitai.
- **Bringing images home takes only what ComfyUI makes**: images, video, sound, 3D files, and its workflow and text
  files. Anything else in the instance's output folder (a program, a shortcut, a web page, a saved checkpoint) stays
  there, with one line in the log per file; it never lands in your pictures folder. The instance is a stranger's
  machine. A file name this PC cannot hold no longer stops the others.
- **Escape sequences are kept out of the console.** ComfyUI's log from the instance and text from Civitai pages
  could carry sequences a console acts on (window title, clipboard, clearing the screen). Only colour codes, tabs
  and line ends pass now (window, Stability Matrix's console and `terminal.txt`).
- **The SSH address from Vast.ai's API is checked** before it goes to ssh's command line: a plain host name or IP
  address and a port from 1 to 65535.
- The two pages also escape single quotes (`esc()`); no unsafe use was found, this keeps it that way.
- **Package mode: Inference's images leave the instance's temp folder after a minute instead of three** (the
  author's wish, now that it all works). New: nothing is removed while ComfyUI still has a job in its queue, so an
  image from early in a long job cannot go before Stability Matrix has fetched it; when the queue cannot be read,
  the age alone decides, as before. Tested with a simulated instance (an image of 90 s goes, one of 30 s stays,
  nothing goes while a job runs); not yet seen on a real instance.
- Checked and found in order: the local screen (host check against DNS rebinding, button token, no frames, the image
  route only inside the outputs folder); every remote command built since 0.46.0 quotes its names (downloads and
  their restart, delete and move on the instance, package mode, the lasting connection sends commands base64-encoded);
  tokens reach the instance only through SSH's input and are removed when the download queue is empty; links only
  https; file names through `_safe_filename`; the Civitai site only from a fixed list.
- Tested: 25 new checks in `test_security.py` and two in `test_package.py` (229 in all). Not tested: Windows' own
  console with the cleaned text (the clean-up is plain text work), a real redirect from Civitai or Vast.ai.

## 0.68.0 - 22 November 2026
- **Lasting SSH connections (planned work A).** Until now every command to the instance was a new SSH connection with
  a full login: about 6 to 12 a minute in the background, several at once at start-up. Now short commands (time limit
  up to 2 minutes: progress looks, the template check, the model check, download starts, the idle check, bringing
  images home's listing) share at most two lasting connections per instance: one login, then each command is written
  to a shell on the instance and its answer read back. New logins happen one at a time. A login slower than 5 s is
  noted in the log with its time. A command allowed to take longer (installing RES4LYF, for example) gets its own
  connection, so it never holds up the short ones. Tunnels, the live log, bringing the images themselves home and the
  token hand-over keep their own connections. A command over its time limit closes its connection (the next one logs
  in afresh); an unused connection closes after 5 minutes, and stopping or deleting an instance closes them.
- How a command travels: base64-encoded, run in a subshell with its input closed (so `exit` in it ends only that
  command), between two random markers, so late output of a background job never ends up in the next answer. Binary
  pipes, because Windows would otherwise turn every line ending into "\r\n".
- Tested: a new test file, `tests/test_lasting.py` (9 checks, 198 in total), with a fake ssh that runs a local bash:
  one login for several commands, exact output and exit codes, `exit` in a command, a background job's late output,
  a time-out followed by a fresh login, four commands at once on at most two connections, a long command on its own
  connection, a refused key at login (the key hint still works), closing, a here-document, non-ASCII text, and a lot
  of output. Seen with Windows' OpenSSH on a real instance (22 November 2026, the author): the tunnel opened quickly
  (after closing everything and starting again: almost at once), Generate, two LoRA downloads with progress, about
  ten more minutes open; in the log no slow login, no "did not answer" and no SSH look, on the same host where
  logins hung for minutes the evening before. One quiet day is not proof yet.
- A refused key at the lasting connection's login could, now and then, come back as "timed out" instead of ssh's
  "Permission denied" (its words on stderr arrived after the end of its output), which hid the key hint. SMACLE now
  waits briefly for them. Found by a check that failed once in three runs; the check now makes ssh's words arrive
  late on purpose, failed every time before the fix and passes after.
- Package mode: with `--preview-method none` the console now says "restarted once for: live preview off" (it said
  "to switch on: live preview (none)"). Wording only; seen on a real instance in its old form on 22 November 2026.

## 0.67.0 - 21 November 2026
- **Lines about SSH in the log carry the time of day** ("[20:57:18] Tunnel: …"): the tunnel's check, downloads that
  wait for an answer, and auto-start (the author's wish, to line them up with what he saw).
- **When the instance does not answer over SSH before the tunnel opens, SMACLE takes one closer look**, in the
  background: a connection with `ssh -v`, and the log says how far it got and when ("connected after 0.1 s, greeting
  from the server after 0.3 s, key exchange started after 0.3 s; no further step within 60 s"). Only the names of the
  steps are logged, never ssh's own lines (they hold paths and addresses). At most once every 5 minutes per instance.
  Why: on 21 November SSH hung for minutes while the instance answered over plain HTTP at once; this shows where.
- Tested: 2 new checks (187 in total): the look with a fake ssh that stops after the key exchange started (the steps
  and times named, nothing of ssh's own lines, not repeated within 5 minutes), and the time on the lines. The step
  names follow OpenSSH's own debug messages; not yet seen with Windows' OpenSSH or on a real instance.

## 0.66.3 - 21 November 2026
- The stop question's warning no longer says only "nothing on it is lost" (the author: that could be read as "safe
  forever"). It now adds: while your balance lasts; a stopped instance still costs storage; when the balance runs out
  Vast.ai stops your instances and, after a short grace period, deletes them with everything on them, unless Vast.ai can
  charge a payment card saved on the account (Vast.ai's docs say "credit card"; the screen avoids that word, because
  many debit cards also carry a card network logo and are easily taken for credit cards, the author's remark) (Vast.ai's billing pages, docs/SOURCE_REFERENCES.md #37).
- Tested: all 185 checks; text only. Not yet seen on screen.

## 0.66.2 - 21 November 2026
- **Opening the tunnel says what it is doing.** The first time per instance SMACLE checks it over SSH before the
  tunnel opens, which usually takes seconds but can take up to a minute; until now the button just sat there. Now
  the button says "Opening…" and the message line says why it can take a while (the author, 21 November 2026, after
  waiting and getting "timed out"). When the instance does not answer in time the message says so in plain words
  ("running, but did not answer over SSH within a minute … try again in a moment"), and the log notes it, with how
  long it took; a slow answer (over 10 s) is logged too, for the open puzzle about SSH.
- Tested: 1 new check (185 in total); the button in a real browser with a simulated slow instance. Not yet seen on a
  real instance.

## 0.66.1 - 21 November 2026
- While a download runs, the line under the model list says that progress and speed are updated every 10 seconds,
  and why (each look is a separate connection to the instance). The author's wish.
- Seen on a real instance (21 November 2026, 0.66.0): "Delete on instance", the download of the same model again
  (an old pid file of the earlier download did not get in the way), "on instance" without a tick, the Show filter,
  and a large download showing percentage and speed.
- Tested: 1 new check (184 in total). Not yet seen in a browser.

## 0.66.0 - 21 November 2026
- **A model that is on the instance shows no tick in your model list** (the author's wish): there is nothing to
  download, so its box is greyed out ("Already on the instance"). Whether it belongs to your set is kept: when it is
  deleted from the instance it shows ticked again, and a fresh instance still gets your whole set back in one go.
- **Show: all / on the instance / not on the instance**, next to Sort above the list; remembered in this browser.
  "Show all" and the count follow the chosen filter.
- Tested: 1 new check (183 in total). In a real browser (Chromium, simulated SMACLE with three models, one on the
  instance): no tick on that one (greyed out), the others as stored, the summary counting only the ticked one; the
  filter showing one and two rows, and kept after a reload; Show and Sort on one line. Not yet seen on a real instance.

## 0.65.0 - 21 November 2026
- **One kind of instance: Vast.ai's own ComfyUI template** (image `vastai/comfy`). The Stability Matrix image with an
  SSH server is no longer supported (the author: it is never used again; Vast.ai's template on the rented machine and
  Stability Matrix on your own PC, which is to see SMACLE as an Inference backend, make it unnecessary). Gone with it:
  the instance's desktop (button, tunnel on port 8191), "Clean download cache" and its notice (Stability Matrix's uv
  cache), SMACLE starting ComfyUI itself from Stability Matrix's `Data/Packages`, Stability Matrix's model and image
  folders, the look at which kind an instance is (also the background one of 0.64.0), and the test commands
  `smacle templates` and `smacle pubkey` (both only for that image's own template).
- **Another image is named as such.** Before the tunnel opens, SMACLE looks once per instance whether it runs the
  template (one SSH call, as the kind look did); every start and restart script checks it again first, at no extra
  cost. On another image the screen, the log and package mode say: "This instance does not run Vast.ai's ComfyUI
  template … SMACLE works with that template only", and nothing else is done there. That first look still catches a
  refused key and opens the "Attach SMACLE's key" section by itself, as before; package mode now also points to that
  button when the key is refused.
- The instance's folders, port and log are plain constants now (`COMFY_DIR`, `COMFY_REMOTE_PORT`, `COMFY_LOG`,
  `MODELS_ROOT`, `OUTPUT_DIRS`, `FETCH_DIRS`); `model_folder`, `_remote_path` and the image-folder commands no longer
  take an instance. Downloads no longer need any SSH call to know where a file goes.
- SMACLE for Stability Matrix 0.12.0 (see CHANGELOG_SM.md): the same, and the mirror's embeddings and custom nodes
  are now read from ComfyUI's own folders on the template.
- Documents: README, GETTING_STARTED, the developer brief and CLAUDE.md describe the template only; the brief's
  section on building a Stability Matrix image with an SSH server is gone (it is in the history of this file and of
  git).
- Tested: 182 checks (`tests/test_instance_kinds.py` is `tests/test_template.py` now). New: the template check first
  in every start script, the tunnel after one look per instance, another image named at the start, the restart, the
  tunnel button and in package mode, a refused key in package mode, three looks at once making one SSH call, no SSH
  call in the instance list, no desktop or cache buttons left, and the stand-in's embeddings and custom nodes found
  in a local copy of the template's folders. Checks that were only about the Stability Matrix image are gone. In a
  real browser (Chromium, simulated SMACLE behind it): the instance row without the desktop and cache buttons and
  without errors; "Open tunnel" on a simulated instance that refuses the key shows the hint and opens the key
  section; on a simulated other image it shows the template sentence. Not yet seen on a real instance.

## 0.64.0 - 21 November 2026
- **A moment without an answer no longer makes a download "failed".** Seen on 21 November 2026: "Could not look at
  instance … over SSH: timed out" next to an upscaler that had not even been started; SMACLE had asked the instance
  which kind it is, got no answer, and gave up on the download. Now, when SSH does not get through (a time-out, or a
  dropped or refused connection) before a download runs, the download waits and tries again after 15, 30 and then
  every 60 seconds; the list says "no answer, again in … s" with the reason underneath. After a start without a clear
  answer, the next try first asks whether the download runs (its own process, not only its pid file: an older
  download of the same model leaves one behind) and follows it when it does. Only after ten minutes without any
  answer is it given up, with a message that says it may have started anyway. A refused key ("Permission denied")
  is not a moment without an answer: that still fails at once, with the reason.
- **A running download whose progress look gets no answer goes on.** The list says "No answer from the instance for
  … s; the download itself goes on there", and the note goes once the instance answers again (the log says so too).
  Before, the progress simply stood still. The same when Vast.ai itself cannot be reached for a moment (SMACLE asks it
  for the instance's address).
- **Your tokens are put on the instance by the first download that needs them**, not by pressing "Download selected
  to instance": the button no longer waits for the instance (up to a minute). The result is now checked: before, a
  failed hand-over went unnoticed and showed up later as "this model needs a token".
- **Cancel while the instance does not answer** cancels at once, and stops a start that may have got through.
- **The check after each download could stop the download queue** when the instance did not answer (the queue then
  stood still until SMACLE was restarted). It no longer can.
- **The desktop button only where there is a desktop.** SMACLE learns an instance's kind in the background as soon as
  it runs (one SSH call; again a minute later when it gets no answer), so on Vast.ai's image the button goes before
  anyone presses it; and the desktop is refused there. Seen on 21 November 2026: a desktop tunnel opened to Vast.ai's
  image, which has none, because the kind was not known yet. Several questions at the same moment about an
  instance's kind now share one SSH call.
- Vast.ai being out of reach or too busy is now a "no answer right now" (`NoAnswer`, still a `SystemExit`, so every
  other place behaves as before); only the download queue tells it apart and waits.
- Documents: README and GETTING_STARTED brought in line with the program (route A tried end to end and the one to
  start with; attaching the key to an existing instance from the screen; Linux without a terminal; "private for now"
  gone; what a download's "no answer" means). Stability Matrix's developers are named as such instead of by name.
- Tested: 13 new checks (186 in total), each failing on 0.63.2 first where it describes a fix: no answer to the kind
  question, then a start and a finished download; no answer to a progress look; a refused key; the ten-minute limit;
  Cancel while waiting; Vast.ai out of reach during a download; the token hand-over (no answer, other error); no SSH
  in the button; the list's note; the kind learned in the background and the desktop refused; three kind questions
  at once making one SSH call. Two older checks were adapted (they set Cancel before the start; a Cancel while
  waiting now cancels instead of starting first). The pages' scripts were syntax-checked; the notes in the list
  were not looked at in a browser. Not yet seen on a real instance.

## 0.63.2 - date not recorded (between 20 and 21 November 2026)

Fixed:
- SMACLE Generate: "Straight to this PC" / "Via the instance" and the tick box for generation data are remembered
  the moment they are clicked. Before, they were only saved when Generate was pressed, so closing the screen without
  generating brought back the old choice.

Tested: 173 checks pass (one new). Not yet seen on a real instance.

## 0.63.1 - date not recorded (between 20 and 21 November 2026)

Changed:
- While a download is being started on the instance, the model list shows "starting on the instance… N s" instead of
  "waiting", and the log window gets a line "Models: asking instance … to start …". Before, a start that hung on the
  SSH connection looked exactly like a queue that never moved.

Tested: all 172 checks pass. Not yet seen on a real instance.

## 0.63.0 - 20 November 2026
- **SMACLE Generate: save images with or without what made them.** Under "Where your images go" a tick box (on by default): "Save the settings, prompt and workflow inside each image". Untick it before sharing images: then they carry only the picture. With "Straight to this PC" SMACLE simply does not write the workflow into the image; with "Via the instance" it takes ComfyUI's text chunks (prompt, workflow) out of the PNG before saving it on this PC. The picture itself is untouched. Remembered like the other settings. Only for images made in SMACLE Generate; Stability Matrix's Inference saves its own images.
- **A download whose start "timed out" is no longer given up too early** (seen on 20 November 2026: "could not start the download …: timed out", the model was marked failed, yet the file arrived on the instance: the command had run and only its answer was lost, as on 10 November). SMACLE now waits 8 seconds, looks whether the download runs, and follows it when it does; only when it does not run is it started once more. Fits the open puzzle in CLAUDE.md (many SSH connections at once right after SMACLE started); not proven.
- SMACLE Generate's "Upscale with" starts at "none" every time Generate opens (the author's choice); it is no longer remembered from the last time. Refreshing the lists keeps the current choice.
- **SMACLE Generate no longer runs off the right edge of a narrower window** (the author's screenshot: the Generate button and the image cut off). The right column may now shrink, the left one is 320-420 px wide, and below 980 px the page uses one column. Checked in Chromium from 700 to 1300 px wide with a large (upscaled) image: nothing past the window's edge (before: about 20 px past it at 905 px).
- Documents: dragging an image into SMACLE Generate is dropped (the author: maybe on request later); list A in the brief is done.
- Tested: 5 new checks (172 in total): a start that timed out and did not run (started once more), and one that ran anyway (followed, not started twice); text chunks taken out with the picture byte for byte the same; the websocket save with the box ticked and unticked; the tick box on, sent, and off in a real browser (Chromium). Verified by the author on a real instance (20 November 2026): with the box ticked the image carries the workflow (a `tEXt` chunk "prompt"), and the option works.

## 0.62.0 - 19 November 2026
- **A crash of ComfyUI on start is recognised at once.** While the tunnel waits, SMACLE looks at ComfyUI's log every 10 seconds. When ComfyUI itself stopped with an error (a traceback through `main.py`, after its latest start, with no ready line after it), the instance says so straight away instead of "starting…" for 3 minutes. When the GPU is gone ("CUDA unknown error" and the like), it says that this is a problem of the rented machine: stop and start the instance, or report it to Vast.ai and rent another. Seen on 19 November 2026 on a real instance whose GPU had stopped answering (Vast.ai's own portal: "No GPU detected"). A custom node that fails to load is not taken for a crash.
- **A half-minute countdown after "Attach SMACLE's key"**, then "Ready: open the tunnel now." (the author's wish: half a minute feels long without one).
- **"Show ComfyUI log" no longer appears twice** while ComfyUI starts (the waiting message added its own next to the one in the row).
- **Linux: `smacle.sh` is the starter, and puts SMACLE in the applications menu** on its first start (`~/.local/share/applications/smacle.desktop`, with the folder it was started from; it says so in its window, and how to remove it; done again only when SMACLE moved). `SMACLE.desktop` is gone: GNOME's file manager ran it as a shell script.
- Seen on Ubuntu 24.04 (live USB with persistence, GNOME, 19 November 2026), the whole way: `smacle.sh` by a double-click; a fresh install (API key, SSH key with a normal message, so the odd "already on your account" of the Bazzite test did not come back); the "Permission denied" message pointing to the key section, the section opening by itself, "Attach SMACLE's key", the tunnel opening; the RES4LYF label; a new instance, SMACLE Generate with "working on instance", an image in `~/Afbeeldingen/SMACLE/Text2Img` ("Straight to this PC"), and "Via the instance" leaving ComfyUI's output folder empty.
- **RES4LYF: "Look for a newer RES4LYF"** under ComfyUI extras (planned work A4 in the list of 18 November). SMACLE asks GitHub's public API for RES4LYF's newest commit (no token) and shows it with its date, first line and a link to the changes. SMACLE never updates by itself: only after a confirmation ("code by other people that SMACLE has not checked") does it use that newest commit; "Back to the checked version (1.2.2)" undoes it. The choice applies the next time ComfyUI starts: a RES4LYF that is missing is installed at the chosen commit, and one that is there (a git folder) at another commit is moved to it, with its requirements. Only a plain commit id from the settings is used.
- **A launcher's SSH time-out points to SMACLE's own open tunnel**: "If SMACLE's own window has a tunnel open to this instance, close it there ("Close tunnel") and launch again." Seen on 19 November 2026: launching from Stability Matrix timed out while SMACLE's window had its tunnel open, and worked at once after "Close tunnel" (the open puzzle in CLAUDE.md; one observation, not proof). Also seen that day through the stand-in on a new Vast.ai instance: RES4LYF loaded and its schedulers (bong_tangent, beta57) appear in Inference; GitHub's real answer to "Look for a newer RES4LYF" named the checked commit, so there was nothing newer to switch to.
- **Every model in its own folder** (planned work A3). After a download, SMACLE reads the names inside the .safetensors file's header on the instance (only the header, not the file) and recognises the kinds that are unmistakable: a LoRA, a VAE and a text encoder (CLIP, T5 or an LLM-style encoder such as Qwen); and an upscaler, which has no tensor names of its own to go by, by its file name ("2x-…", "4x_…", ESRGAN, RCAN, SwinIR, SPAN), but only when the header says nothing else (the author's test: an upscaler listed as a LoRA stayed in loras). When the list says otherwise (Civitai calls text encoders "Checkpoint", for example), the file is moved to the right folder and the list is corrected, so the next instance gets it right too; the console says what was moved where. A full checkpoint, a diffusion model on its own (such as Anima or Flux) and anything unclear stay where they are; moving diffusion models on their own (Anima and every other such kind) is B6 in the brief. **Verified on a real instance of Vast.ai's image (19 November 2026):** a Qwen3 0.6B text encoder (fp32) listed on purpose as DiffusionModels was downloaded, recognised ("was listed as DiffusionModels, but it is a text encoder"), moved to text_encoders, and the list corrected.
- **Fixed: changing a model's type in the list now moves the file on the instance too** (the author's find: an upscaler set to ESRGAN in the list stayed in the LoRA folder, so SMACLE Generate still offered it as a LoRA). When the file is on the instance, it is moved to the new type's folder, the console says so, and the screen asks to press Refresh in SMACLE Generate. Nothing happens when the file is not there or no instance is running.
- **SMACLE Generate: "Upscale with"** under Size: none (the default), or one of the upscale models on the instance. When chosen, the finished image is enlarged with ComfyUI's own nodes before it is saved (`UpscaleModelLoader`, `ImageUpscaleWithModel`; SOURCE_REFERENCES 36): the same image, sharper and bigger (a 2x model doubles width and height), for a few seconds more GPU time. It goes the same way as every image ("Straight to this PC": nothing is written on the instance). The choice is remembered. Verified on a real instance by the author (19 November 2026, with 2x-AnimeSharpV4_RCAN). Not (yet) a second sampling pass (hires fix), and not upscaling an image afterwards: both would need the image on the instance (parked).
- Tested: 19 new checks (167 in total; the starter check and one RES4LYF check changed): the crash check on the real log of 19 November and on made-up ones (a failing custom node, a later start, another error); the countdown and the single log button in a real browser (Chromium); `smacle.sh` run twice from a folder with a space (the menu entry written once). The RES4LYF choice in a real browser with a simulated GitHub answer (newest shown, chosen, and back). GitHub's real answer could not be fetched from here (blocked); The file-kind check on made-up .safetensors headers (Qwen, T5 and CLIP text encoders, a LoRA, a VAE: recognised; a full checkpoint, a diffusion model and a broken file: left alone), and a text encoder listed as a checkpoint moved, with the list corrected, through a local shell; Not yet seen: the crash message and the countdown on a real instance; the menu entry on a real Linux desktop; RES4LYF moving to another commit on a real instance.

## 0.61.1 - 19 November 2026
- **The set-up card links to Vast.ai's Keys page** (https://cloud.vast.ai/manage-keys/, as Vast.ai's own documentation gives it: docs.vast.ai/guides/reference/api-keys): "Keys page" where it asks for the API key (sign in, "API Keys", "+New"), and "see it on Vast.ai" next to SMACLE's SSH key (the author's wish, during a fresh install on Ubuntu).
- Seen on Ubuntu 24.04 (live USB, GNOME, 19 November 2026): `smacle.sh` starts SMACLE by a double-click (once marked as executable); the suggested image folder was `~/Afbeeldingen/SMACLE` on a Dutch system. `SMACLE.desktop` did not work there: GNOME's file manager ran it as a shell script instead of a launcher.
- Tested: 1 new check (148 in total), and both links in a real browser (Chromium). Not yet seen on a real instance.

## 0.61.0 - 18 November 2026
- **Package mode: ComfyUI's progress bars are rewritten in place** in the launcher's console (planned work A1 in the list of 18 November), like the cost line, instead of one new line per step. A finished bar keeps its last state on its own line; every other line of ComfyUI's log is shown as before. A cost-line update during a generation takes over that line until the next step (both use the one line that is rewritten).
- Documents: the planned-work lists in `docs/DEVELOPER_BRIEF.md` are ordered by estimated effort; the old item A3 is split (the folder check stays in A, moving Anima models went to B, as it needs Stability Matrix to list the instance's own models first). CLAUDE.md: release notes come with every tag.
- Seen on a real instance of Vast.ai's image (18 November 2026): that image does not write ComfyUI's progress bars into the log SMACLE follows, so there is nothing to rewrite there; Stability Matrix's Inference shows the steps itself on the image ("7 / 25"). The change stays: it is harmless, and works where the bars do reach the log. The developers did not ask for it (their checklist asked for the cost line, done in 0.58.0).
- **Verified in Stability Matrix's console (18 November 2026, the developers' open question):** the cost line is rewritten in place. After the last other line at 18:36 the console showed one cost line that read 18:41 five minutes later, with no lines for 18:37 to 18:40 in between. A new cost line only starts when another line came first, as intended.
- **"Show ComfyUI log" on the main screen no longer shows colour codes** (`[32m[INFO][0m` became `[INFO]`; the author's screenshot).
- **Very long log lines are cut short in the launcher's console**: ComfyUI's "unet unexpected" warning lists every weight on one line of thousands of characters. The console now shows the first 300 characters and "... (and 12,345 more characters; the full line is in ComfyUI's log on the instance)". Normal lines keep their colours.
- **Linux for advanced users** (planned work A2 in the list of 18 November): `smacle.sh` (double-click it, or run `./smacle.sh`) and `SMACLE.desktop` (a desktop entry that opens SMACLE in a terminal window, from the folder it sits in; the desktop may ask once whether to trust it). When ssh or ssh-keygen is missing, the message now fits the system (Windows' optional feature, or the Linux distribution's OpenSSH package) instead of always speaking of Windows. The RES4LYF tick box's label is one piece of text now (it wrapped oddly in Firefox).
- Tested: 7 new checks (147 in total): the progress bar on one line in a simulated log; a long line cut short with the count; colour codes kept in normal console lines and taken out of the log viewer. Both Linux starters were run here from another folder with a space in its path, and started `smacle.py` in their own folder. Not yet tried on a Linux desktop or in Firefox. Not yet seen on a real instance.

## 0.60.0 - 17 November 2026
- **"Using SMACLE on another PC, or after reinstalling?"**: a folded section under Your instances (planned work A1). An instance made before SMACLE's SSH key existed (for example by SMACLE on another PC, or before a fresh installation) refuses the key, because Vast.ai puts the account's keys only on instances made after them. Until now only `smacle.py ssh-attach` in a terminal fixed that (found in the Linux test of 15 November). The section explains this in plain words and has an instance picker with an "Attach SMACLE's key" button; after it, wait about half a minute. Its own section rather than a button at every instance, so the list stays calm and the button comes with its reason (the author's choice).
- When SSH refuses the key ("Permission denied (publickey)"), the message now points to that section, and the section opens by itself.
- **Two calm one-time notices in SMACLE Generate** (planned work A2). After the first image ever: what happens to an unwanted image, with in bold what it covers (only images made in SMACLE Generate; the text follows the "Where your images go" choice: with "Straight to this PC" nothing was saved on the rented machine, with "Via the instance" Generate removes it there after bringing it home); afterwards a small "Unwanted image?" link under the images shows it again. The first time a batch size or count goes above 1: try a new prompt on a single image first. Each has a "Got it" button; seen notices are remembered per installation (`notices_seen` in the settings, through `changing_settings()`), and nothing of a prompt goes into them.
- **Model list: "Select all" and "Deselect all"** at the top of the opened list (Select all skips models that are already on the instance), and **an undo for the remove button** (planned work A5): after removing a model, a bar says which one and has an "Undo" button that puts it back in its old place. One step, kept until SMACLE stops.
- **Model list: a "Sort" choice** next to those buttons: on the instance and ticked first (as before), size (biggest first), type, or type then size. The choice is remembered in this browser.
- **Model list: what is left after the download.** Under the list, next to "free on the instance", SMACLE now also shows how much room is left once the ticked models are there, and the download question says it too (the author's wish).
- **Ticked models download smallest first** (unknown sizes last), so small files are ready while a big one is still coming (the author's choice).
- SMACLE Generate, "Get models from Civitai": the type filter next to the search field is labelled "Model type" (it only said "All").
- **Maker's notes for LoRAs** in SMACLE Generate: a "notes" link next to "model page" at each LoRA whose Civitai page SMACLE found. It opens the same read-only panel as the checkpoint's Maker's notes, under the LoRAs; nothing is filled in. Only the page's model and version numbers are used, and the request always goes to SMACLE's own Civitai site (rule 2). Lines about weight, strength and trigger words now count as settings lines too (for checkpoints as well). Adding, removing or changing a LoRA closes that panel. Both notes panels now show only the settings lines and the example images' settings; the full texts of the version and the model are gone (the author's choice), and when no settings line is found the panel says so and links to the model page. The button in the Sampler card is now called "Checkpoint maker's notes". The left column of SMACLE Generate is 80 px wider (420 instead of 340), so that button stays on one line next to "Suggested settings" (measured in Chromium: on two lines at 340 px, on one at 420 px). The hint under the LoRAs no longer says "0.5-0.8 is often nicer" (not true for turbo LoRAs, the author's remark): the right weight differs per LoRA, see its notes.
- **Slider LoRAs: the slider's range follows the LoRA.** It is -3..+3 unless the maker's notes mention a bigger weight (for example "-5 ~ 5"; SMACLE reads the notes once per LoRA file, quietly: when that fails, -3..+3 stays and nothing is shown), or the user types a bigger number in the weight box: then the slider widens to it and follows. Both are remembered per LoRA file in this browser (the author's wish).
- **No "Open instance desktop" on Vast.ai's own ComfyUI image** (planned work A4; that image has no desktop). The button disappears once SMACLE knows the instance's kind (after opening the tunnel or another first look); until then it is still shown. The instance list now carries the kind SMACLE found, without an extra SSH call. "Delete instance" now always has its own line, on the right, so it stays in the same place whichever buttons an instance has (without the desktop button it jumped to a line of its own; the author's remark). Checked in Chromium at 900 and 1300 px wide, for both kinds.
- **"Use these settings" in the checkpoint's maker's notes** (planned work A7). Under "Used for the example images" a button fills in only those values: sampler, scheduler, steps, CFG, CLIP skip, width and height, taken from Civitai's own data for the example images (most common value) and translated to ComfyUI's names ("DPM++ 2M Karras" becomes dpmpp_2m with karras; an unknown name fills nothing). Only on the user's click; the maker's free text is never used to fill anything, and the prompts are never touched. A message says what was filled in and what was kept (not in the examples, or not available on this instance). Not for LoRAs (their weight is the slider's).
- The disclaimer (every page, the first-start window and `DISCLAIMER.md`) and the README now also say SMACLE can be used by itself, as a simple text-to-image tool (SMACLE Generate), not only with Stability Matrix's Inference (the author's remark).
- **Opt-in auto-start with SMACLE Generate** (the author's wish). Each instance has a tick box "When SMACLE starts, go straight to SMACLE Generate with this instance" (one instance at a time; off by default). When SMACLE starts and that instance is running, SMACLE opens the tunnel and opens SMACLE Generate in a tab of its own, next to the main screen (which always opens; the author's choice, to be looked at again if people find it a nuisance); Generate waits until ComfyUI answers and then fills itself. A stopped instance is never started by itself (that costs money): the main screen opens and the choice stays. A deleted instance switches auto-start off. Each case is said in the console.
- **SMACLE Generate says which instance it works on**: "working on instance <number>" at the top, with a link to the instance overview on the Vast.ai website, and the number in the tab's title (the author's wish, for people with several tabs open). Note: SMACLE has one tunnel at a time, so every Generate tab works on that same instance.
- **Maker's notes: a settings line that stops before its value now gets the value.** "The recommended number of sampling steps is" with "30-50" in a list below, or a table with "Steps" in one cell and "35" in the next, now shows as one line (seen on a real model page by the author). Only lines that clearly stop early (ending in "is", ":", a setting's name and the like) are joined, with at most the three lines after them; a complete line such as "Sampler: er_sde" is left alone. Also in the console's maker's notes.
- **A small Ko-fi link** (planned work A8): at the bottom of the main screen and of SMACLE Generate, under the disclaimer ("Like SMACLE? Support its author on Ko-fi ↗ (entirely voluntary; SMACLE does everything without it)"), and one sentence in the first-start window. Nothing is locked behind it.
- Tested: 33 new checks (140 in total), and in a real browser (Chromium, simulated SMACLE behind it): no key button in the instance list, the section closed at first, opened by itself after a simulated "Permission denied" when opening the tunnel, the picker lists the running instance, and the button sends the attach request for it. Both notices in a real browser (Chromium, simulated SMACLE behind it): the image notice appears with the first image and not before, with the "Straight to this PC" text when that is chosen; the batch notice appears at batch size 4; after "Got it" neither comes back, also not after a reload; the link shows the image notice again. Select all, Deselect all, remove and Undo in a real browser (Chromium, simulated SMACLE behind it): Select all ticked only the model not on the instance, Deselect all unticked everything, the removed model gone with the bar naming it, back in its old place after Undo, the bar gone. The four sort orders in a real browser with four simulated models of two types and sizes: each order as intended, and the choice kept after a reload. The LoRA notes link in a real browser with a simulated LoRA and simulated Civitai answer: the link is there, the request carries only that page, the panel opens under the LoRAs and closes on a second click and when the LoRA is removed; with no settings lines it points to the model page; no full text is shown. The slider range in a real browser with simulated notes: -5..5 when the notes say "-5 ~ 5", -3..3 and no message when the look-up fails, -7..7 with the slider at 6.5 after typing 6.5, still -7..7 after a reload, and each LoRA file looked up only once. The desktop button in a real browser: shown for an unknown kind and for the Stability Matrix image, gone for Vast.ai's image. "Use these settings" in a real browser with simulated notes: the button is there, the fields take the example values, a scheduler this screen does not offer is kept and named in the message, and the prompt stays as typed. The auto-start tick box in a real browser: one per instance, ticking sends that instance, unticking switches it off. The header in a real browser with a simulated instance: the number, the link to the Vast.ai overview and the tab title. The room left in a real browser: 50 GB free and 6 GB ticked shows "left after the download: 44.00 GB", in the list and in the question. The Ko-fi link in a real browser: at the bottom of both pages and in the first-start window, each pointing to the author's Ko-fi page. Not yet seen on a real instance.

## 0.59.1 - 17 November 2026
- Documents only, the program is unchanged. What it would take for Stability Matrix's Inference to use `SaveImageWebsocket` (nothing left on the instance), read in both sources and not run: ComfyUI's node sends the final image exactly like a preview and leaves nothing in the history; Stability Matrix's `ComfyClient` treats every binary message as a preview and takes final images only from the history. The three missing steps, and that SMACLE Generate already does them, are in `docs/DEVELOPER_BRIEF.md`; the references in `docs/SOURCE_REFERENCES.md` (33, 34, C7).

## 0.59.0 - 15 November 2026
- **The first-start window asks where images go** (the author's request after the Linux test): a folder field, filled in with the suggested folder, under the disclaimer. Changing it there saves it (SMACLE checks it can write there, as in SMACLE Generate); a folder it cannot use is reported and the window stays open. It can still be changed later in SMACLE Generate.
- **On Linux the suggested folder follows the desktop's own pictures folder** (`xdg-user-dir PICTURES`; on a Dutch system for example `~/Afbeeldingen/SMACLE`) instead of always `~/Pictures/SMACLE`. Windows is unchanged (its pictures folder is `Pictures` on disk in every language).
- Background: SMACLE ran on Linux for the first time on 15 November 2026 (Bazzite live, Firefox, the release ZIP of 0.58.3, a fresh user folder): screen, API key, costs, SSH key, tunnel and SMACLE Generate with images saved on the PC all worked, after the SSH key was attached to an instance that already existed (only possible in a terminal so far). Platforms are now: Windows for everyone, Linux for advanced users (it works, but still needs a terminal here and there; research continues). The other Linux findings are in the developer brief.
- Tested: 3 new checks (107 in total), and the first-start window in a real browser (Chromium, with a simulated SMACLE behind it): the suggested folder is filled in, a changed folder is saved before the acceptance, and the window closes. Not yet seen on a real PC.

## 0.58.3 - 15 November 2026
- Clear about what SMACLE is (the author's request): the disclaimer (first-start window, the bottom of every page, `DISCLAIMER.md`) now also says "SMACLE is not an official Stability Matrix product; it is its own program, made to work with Stability Matrix's Inference." It only named Vast.ai before. The README opens with the same, and says Stability Matrix's developers take part as collaborators and advisers, not as SMACLE's authors; its out-of-date first lines ("zero point", 11 November, 0.48.0) are gone. An earlier acceptance of the disclaimer stays valid. The author is named, by his own choice of handle: TheTekknician (TheTekk on Stability Matrix's Discord), in the README and as a copyright line at the top of `smacle.py`, `smacle_sm.py` and `smacle_sm_main.py` (the licence text itself is unchanged). A Ko-fi link for those who want to support the development, the usual way: `.github/FUNDING.yml` (GitHub shows a "Sponsor" button at the top of the repository) and one line in the README; entirely optional, nothing in SMACLE itself asks for it. Tested: 1 new check (104 in total).

## 0.58.2 - 15 November 2026
- Package mode: after the connection that follows ComfyUI's log drops and comes back, the "NEW LAUNCH" banner no longer appears again (nothing was launched anew). Found by reading the code again; reproduced with a check first, fixed, check passes.
- Documents brought up to date: the README's table for Vast.ai's template (RES4LYF, attention and Stability Matrix's Inference are verified there now; it still said "not yet"), the developer brief's list of open points (time limits and RES4LYF were settled), and the Stability Matrix build the author runs (it updated itself on 13 November; the documents still named the old version as current).
- Checked with tools used widely in the developer community: `shellcheck` on every shell script SMACLE sends to the instance (one note, a loop over a single folder on Vast.ai's image, as intended), `ruff` for likely bugs (nothing real), and all tests on Python 3.12 as GitHub runs them, besides 3.13.

## 0.58.1 - 15 November 2026
- Main screen: the button **Stop** is now **Stop instance** (and **Start** is **Start instance**), and it asks first, saying what stopping means: GPU costs stop but storage keeps costing; everything on the instance stops, also a running generation or download; and someone else may rent the GPU meanwhile, so starting again can have to wait. Before, one click stopped the instance at once. Tested: 1 new check (103 in total); in a real browser (Chromium, with a simulated SMACLE behind the page): the button is there, Cancel sends nothing, OK stops the instance.

## 0.58.0 - 15 November 2026
- **Cost line in the launcher's console** (package mode; the developers' checklist, and the author's request: the strip of SMACLE Generate, as well as a console allows). One line at the bottom, rewritten in place once a minute: GPU and price per hour, spent since this launch, balance (and about how many hours that lasts at the current rate), auto top-up on/OFF, automatic stop on/off. Example: `[SMACLE] 1x RTX 5080 $0.312/h | this launch $0.054 | balance $12.35 (about 39.5 h) | auto top-up OFF | auto-stop off | 14:32`. Anything else printed first ends that line, so it is never written over. Not kept in `terminal.txt`. If Vast.ai does not answer, the line says so. Automatic stop itself only runs while SMACLE's own window is open; the line says that too.
- The in-place rewrite uses a leading carriage return, which Stability Matrix's console honours (`ConsoleViewModel.cs` 255 ff., `ProcessOutput.cs` 85, public `main` 54c66e2; read in the source, not yet seen there).
- Tested: 4 new checks (102 in total): the rewrite in place, ending it before other output, not in the log, the facts on the line, and the line when Vast.ai does not answer. Seen in Stability Matrix against a real instance (15 Nov 2026): the line appears after the ready line with the right facts, and when log lines come in between, the old line stays and the next minute's line starts again at the bottom.

## 0.57.0 - 15 November 2026
- Showing which attention ComfyUI really uses, without a speed test (the author's request), in three places, always from what ComfyUI itself writes in its log on the instance ("Using sage attention" at start; `comfy/ldm/modules/attention.py` 926 at 74eb0c4):
  - **Stability Matrix's console (package mode)**: right after the ready line, `[SMACLE] ComfyUI uses: sage (from ComfyUI's own log on the instance).`
  - **SMACLE's main screen**: next to "Restart ComfyUI", "Attention in use: …".
  - **SMACLE Generate**, as before.
- When the chosen attention fails for a step, ComfyUI quietly falls back to its normal attention and logs an error (747, 835, 909). Package mode now says so once per launch (`[SMACLE] SageAttention failed on the instance; ComfyUI used its normal attention instead (slower, same image)`), and the screens add "it failed for some steps". Only what comes after ComfyUI's last start counts, because its log on the instance grows across restarts.
- Package mode also lists the launch options it **does** use (`Launch options used by SMACLE: …`), next to the ones it does not.
- Tested: 5 new checks (98 in total), the look-up run in a local bash on a log with an earlier start, a VAE line and a fall-back; one of them caught an error line being read as a start line before release. Both pages' scripts pass a syntax check. Verified on a real instance of Vast.ai's template from Stability Matrix (15 Nov 2026): "Launch options used by SMACLE: --preview-method auto", "[SMACLE] ComfyUI uses: sage" after the ready line, and "Attention in use: sage" next to Restart ComfyUI on the main screen. A fall-back has not occurred, so that message has not been seen. The author's comparison on that instance (same image, same settings, Restart ComfyUI between): about 12 seconds slower per image with ComfyUI's default attention than with SageAttention.

## 0.56.0 - 15 November 2026
- **RES4LYF is off unless you switch it on** (until now it was on by default), and SMACLE always installs **one fixed version**: commit `cb2c312` (1.2.2, 12 November 2026; no tag on GitHub yet; the commit before it is called "Fix the crash on current ComfyUI after DirectML support was removed"). Never "whatever is newest" on GitHub. A failed install leaves nothing behind, so it is tried again next time. A RES4LYF that is already on an instance is left alone, also when switched off. The screen now says what it is: code by other people that runs on your instance.
- **RES4LYF and the attention choice on Vast.ai's image** (both did nothing there). RES4LYF is installed into `/workspace/ComfyUI/custom_nodes` with the image's own `uv` (`/usr/local/bin/uv`, Dockerfile 269-271); the attention choice goes to its own marked line in `/workspace/.env`, like the live preview (0.55.0), and is left out when its package cannot be imported. SageAttention 1.0.6 is part of that image (Dockerfile 49, 99db19e); "Check instance" and "Install SageAttention" now look in its Python (`/venv/main`). As on the Stability Matrix image, a changed attention choice takes effect with "Restart ComfyUI"; a freshly installed RES4LYF restarts ComfyUI once when it is idle.
- Package mode writes RES4LYF, the attention choice and the preview first, then restarts ComfyUI at most once.
- Tested: 8 new checks (93 in total): the default, the fixed commit in both start scripts, the Vast.ai steps run in a local bash with fake `git`, `uv` and Python (installed at the commit, left alone when present, nothing left after a failure, a missing attention package left out), the attention and preview lines together reaching ComfyUI's arguments, one restart in package mode, and the attention check in the right Python. Fetching RES4LYF at exactly that commit from GitHub was tried here and works. Verified on a real instance of Vast.ai's template (15 Nov 2026): after Restart ComfyUI, RES4LYF's beta57 scheduler can be chosen, and SMACLE Generate shows SageAttention, which it reads from ComfyUI's own start log ("Using sage attention", `comfy/ldm/modules/attention.py` 926 at 74eb0c4).

## 0.55.1 - 15 November 2026
- Package mode's console, two wordings seen to be wrong on a real instance: `--preview-method` was listed under "Launch options not used by SMACLE" although 0.55.0 uses it on Vast.ai's image (the list is now made per instance kind), and the new-launch banner said the lines above were "from BEFORE" the launch, while after 0.55.0 restarts ComfyUI they are from this launch. It now says they were already in ComfyUI's log when SMACLE started following it. 1 new check (85 in total).

## 0.55.0 - 15 November 2026
- Live preview in Stability Matrix's Inference on Vast.ai's image (seen missing on a real instance on 15 November 2026). Likely cause, read in the sources and not proven: Stability Matrix passes `--preview-method auto` to the package but does not ask ComfyUI for a preview with each job (`ComfyClient.QueuePromptAsync`, 54c66e2); ComfyUI then uses the method it was started with (`latent_preview.py` `set_preview_method`, 74eb0c4), and Vast.ai's image starts it without one (`comfyui.sh` 30, 99db19e).
- Package mode now honours the launcher's `--preview-method` on Vast.ai's image: one marked line in `/workspace/.env`, which the image's start script reads (`utils/environment.sh`, 99db19e), adds the option to ComfyUI's own arguments (a custom `COMFYUI_ARGS` is kept). If ComfyUI is running without it and idle, it is restarted once; if busy, the preview starts with its next restart. Without the option the line is removed again.
- **Temporary**: to be removed by the developers or an AI assistant once Stability Matrix asks per job (`extra_data.preview_method`, as SMACLE Generate does); see `docs/DEVELOPER_BRIEF.md`, "Package mode".
- Tested: 10 new checks (84 in total), among them the `.env` line run in a local bash (added once, other lines kept, custom arguments kept, removed again) and the check script against a fake ComfyUI. Verified on a real instance of Vast.ai's template, from Stability Matrix (15 Nov 2026): ComfyUI restarted once, and the live preview showed in Inference, also with HiresFix.

## 0.54.5 - 15 November 2026
- Automatic stop: the text no longer mentions the KasmVNC desktop (Vast.ai's ComfyUI image, the main route now, has none). It now says what counts: a generation running or waiting, or a model download; anything else on the instance counts as idle.
- The idle check read its answer as one piece; with Vast.ai's SSH welcome text after it (see 0.54.2) the answer could not be read at all, which counts as "could not check" and never as idle: automatic stop did not work on Vast.ai's image (it did not stop anything wrongly). 0.54.2 already leaves the welcome text out; the check now also reads line by line. *An earlier wording of this entry said a download could be missed and the instance stopped during it; that was wrong.* 3 new checks (74 in total). Not yet on a real instance.

## 0.54.4 - 15 November 2026
- The marker between old and new log lines is now a 6-line banner ("NEW LAUNCH. Everything ABOVE this banner is from BEFORE it"), plain ASCII, at the author's request: one thin line was easy to miss. 1 new check (71).

## 0.54.3 - 15 November 2026
- Package mode's live log: the last 15 lines from before the launch are now followed by a line "the lines above are from before this launch; new lines follow". Seen on a real instance: the errors of an earlier attempt showed up again after a relaunch and looked new. After a dropped connection the log no longer repeats old lines. Tested: 2 new checks (70 in total); not yet on the real instance.

## 0.54.2 - 15 November 2026
- Fixed: on a real instance of Vast.ai's template, started from Stability Matrix in package mode, "ComfyUI could not be started" although the instance answered "started". The instance's SSH welcome text ("If authentication fails ... Have fun!" and a line for AI agents) came on stderr after the answer, and SMACLE read only the last line. Two changes: commands to the instance ask ssh for `LogLevel=ERROR`, which leaves the welcome text out (OpenSSH shows it only at INFO: `sshconnect2.c` 580, openssh-portable 268bdcb); and every place that reads one answer line (ComfyUI start on both kinds, the file fingerprints for Civitai look-ups, the clean-up count) now takes the last line that fits instead of simply the last line.
- Tested: 3 new checks (66 in total). Seen working on a real instance of Vast.ai's template, from Stability Matrix through the stand-in (15 Nov 2026): tunnel, ready line, Inference generating Anima images, live log, mirror.
- *Corrected the same day:* this entry said the maker's notes did not appear because that ComfyUI logs no file path. Wrong: the model was already loaded then, so there was no load line. On a fresh load the line is there (`Model storage policy: ... paths=['/workspace/ComfyUI/models/checkpoints/...']`) and the maker's notes appeared in Stability Matrix's console: verified on a real instance of Vast.ai's template (0.54.5, smacle_sm 0.11.1), together with the Anima workflow through `UNETLoader` (the 0.11.1 link) producing an image, and the temp-folder clean-up ("Removed 1 image(s) older than 3 minutes from the instance's temp folder").

## 0.54.1 - 15 November 2026
- When starting ComfyUI on Vast.ai's image fails, SMACLE now prints what the instance answered (exit code and the last lines). Seen in package mode, launched from Stability Matrix against a real instance of the template: "ComfyUI could not be started ... (see above)" with nothing above it. Tested with one new check (63 in total); the cause of that failure is not known yet.

## 0.54.0 - 15 November 2026
- **Package mode** (for the Stability Matrix developers' checklist item "no main.py swap, no stand-in files in the Models folder"): `python smacle.py --port <port>` (or `smacle package --port <port>`) finds the running instance, starts ComfyUI there if needed, opens the private tunnel on that port and prints ComfyUI's own words for "ready", `To see the GUI go to: http://127.0.0.1:<port>`, once ComfyUI answers through the tunnel. ComfyUI's log on the instance follows in the console (`[instance]` lines, with its own ready line reworded), the maker's notes appear when a model loads, and ComfyUI's temp folder on the instance is cleaned every minute (files older than 3 minutes). Stopping the process closes the tunnel; ComfyUI keeps running. Nothing is written in Stability Matrix's folders. The launch contract is in `docs/DEVELOPER_BRIEF.md`.
- Moved from the stand-in into SMACLE, and now following the instance kind on both images: the clean-up (on Vast.ai's image it found nothing before) and recognising a loaded model for the maker's notes (Vast.ai's folder names added; read in ComfyUI's source, `comfy/storage.py`, not yet seen in a log of that image).
- The `[instance]` lines are shown in the console only, not kept in `terminal.txt`: ComfyUI's log can hold text from a workflow.
- `smacle --port 8189 tunnel` still opens SMACLE's own tunnel, as before: package mode starts only when no command follows.
- Tested: a new test file `tests/test_package.py` (15 checks: which command lines start package mode, the port, model names on both kinds, the clean-up run in a local bash, the whole launch against a simulated instance with the ready line, the log not kept, and the end) plus the 47 earlier checks; and the chain from a fake Stability Matrix folder (`main.py` stand-in -> `smacle_sm.py` -> `smacle.py`) up to the first question to Vast.ai. Not yet run in Stability Matrix or against a real instance.

## 0.53.1 - 15 November 2026
- SMACLE Generate: "Where your images go" (the route and the save folder) is its own block now, under "Seed and batch" instead of inside it (the author's request). Checked in a browser.

## 0.53.0 - 15 November 2026
- Everything about images is in one place, SMACLE Generate, and nothing can be set the wrong way (the author's request: as simple and universal as possible):
  - **Straight to this PC** is the default for new installations (nothing is saved on the instance); **Via the instance** stays as a fallback.
  - The save folder is shown and can be changed under **Where your images go** in Generate (a full folder path; empty = the default `Pictures\SMACLE`). SMACLE checks that it can write there.
  - Bringing images home is no longer a setting: while the tunnel is open, images made another way on the instance (for example in ComfyUI's own screen) are always brought here and removed there. The "Your images" block on the main screen is gone. The buttons **Bring images home** and **Delete images on instance** at the instance stay, as a manual backup.
- Tested: 3 new checks (always on, default, choosing a folder) plus the 44 earlier ones; the new block, the folder field and the main screen checked in a browser. Not yet on a real instance.

## 0.52.1 - 15 November 2026
- First-start window: the disclaimer and the notice about the live preview are clearly two things now (the author's request). The disclaimer has its own heading and the line "This disclaimer also stays at the bottom of every SMACLE screen" right under it; the preview notice stands apart in its own framed block with a warning heading ("LIVE PREVIEW: IMAGES THAT CHANGE"). Before, one line at the end said "this text stays at the bottom", which could be read as covering the preview notice too. Checked in a browser.

## 0.52.0 - 15 November 2026
- One rule, whatever the settings: images made in SMACLE Generate never stay on the instance. With "Via the instance", Generate copies each finished image to this PC, checks the copy, and removes it from the instance right away. Before, that removal was left to the main screen's automatic bringing-home; with that switched off, images stayed on the rented machine (paid storage) until "Bring images home" or "Delete images on instance" was pressed.
- The main screen's setting is renamed to what it is now for: "Also bring home images made outside SMACLE Generate, automatically" (for example images made in ComfyUI's own screen), with a text that says Generate's images do not need it.
- Tested: a new check (the image is on this PC and gone from the simulated instance, with automatic bringing-home off) plus the 43 earlier ones. Not yet on a real instance.

## 0.51.0 - 15 November 2026
- SMACLE Generate: "where your images go" is now a clear choice between two options, **Straight to this PC** (nothing saved on the instance) and **Via the instance** (saved there, copied here, removed there), in its own framed block under Seed and batch, with a sentence for each. Before, it was one small tick box on a line of its own above its text: on a real instance the box was on while the author (and the assistant) took it to be off, and a whole test round went the other way than intended. The status line under Generate now also says which way images go.
- Tested in a real browser (Chromium): both choices are shown, the stored choice is restored, and the page sends exactly what is chosen. The 43 checks still pass.

## 0.50.2 - 15 November 2026
- The log says for every job which way its images go ("images straight to this PC, nothing saved on the instance" or "saved on the instance, then copied to this PC"). On a real instance of Vast.ai's template ComfyUI's own history showed a job with the websocket save while the tick box looked off; in a browser test the page sends exactly what the box shows, so the cause is not found yet. This line makes it visible per job.

## 0.50.1 - 15 November 2026
- The "Live preview" choice under the image was squeezed to a fixed narrow width by the page's style for labels, so it read "cal" (seen on a real instance). It now takes the room it needs.

## 0.50.0 - 15 November 2026
- A calmer live preview in SMACLE Generate, for people who are sensitive to flashing images (the author's request after seeing the preview on a real instance). Fast-changing images with strong contrast can bother them; the usual guideline is no more than three flashes a second (WCAG 2.3.1). Now:
  - **calm** is the default: at most one preview picture a second, and each new one fades in softly instead of jumping;
  - a **Live preview: calm / fast / off** choice under the image; "fast" shows every picture that comes in (at most about 2.5 a second), "off" shows only the finished image; the choice is remembered in the browser;
  - when the system asks for less motion (Windows: Settings > Accessibility > Visual effects > Animation effects off), the preview starts **off**, and the fade is never used;
  - the first-start window says that the preview changes while an image is made, and where to switch it off.
- Tested in a real browser (Chromium) with a simulated running job: calm showed 4 pictures in 4 seconds with the fade, fast 10, off none and the text instead, and with "reduce motion" the preview started off. The 43 checks still pass. Not yet seen on a real instance.

## 0.49.2 - 15 November 2026
- Live preview on Vast.ai's ComfyUI template. There was none: ComfyUI's own default is no previews, and only a ComfyUI that SMACLE starts itself (Stability Matrix image) got `--preview-method auto`; on Vast.ai's image the image starts ComfyUI. SMACLE now asks for the preview with every job (`extra_data.preview_method`, which ComfyUI reads in `execution.py`), so it no longer depends on how ComfyUI was started. Seen missing on a real instance of the template; the fix is tested with one new check, not yet seen working on a real instance.

## 0.49.1 - 15 November 2026
- Commands to the instance that never get an answer no longer block SMACLE. On a real instance of Vast.ai's template (15 Nov) a download was started, then Cancel showed "stopping…" for a long time and the rest of the queue stayed on "waiting": SSH calls to the instance did not come back. Every command to the instance now has a time limit (2 minutes; installs and cleaning the uv cache 30 minutes); before, ten of them had none, Cancel and the check after each download among them. Cancel answers within a minute even when the instance does not, and the download stays marked to stop. Bringing images home gives up after 2 minutes too.
- Download progress is looked at every 10 seconds instead of every 3: each look is a new SSH connection, and the suspicion (not proven) is that many new connections in a row get held up. This was seen twice now, on two different hosts.
- Tested: 4 new checks (`tests/test_timeouts.py`, with a fake ssh that never answers; they fail on 0.49.0) plus the 38 earlier ones. Not yet run on a real instance.

## 0.49.0 - 11 November 2026
- Vast.ai's own ComfyUI template (image `vastai/comfy`): model downloads and bringing images home now work there too, the author's choice of route for a public release. On that image ComfyUI keeps everything in `/workspace/ComfyUI`: your list's categories are put in ComfyUI's own folders (StableDiffusion in `models/checkpoints`, Lora and LyCORIS in `models/loras`, Embeddings, VAE, ESRGAN in `models/upscale_models`, ControlNet, TextEncoders in `models/text_encoders`, DiffusionModels in `models/diffusion_models`; names from ComfyUI's `folder_paths.py`). The same goes for the model list check, the check before deleting an instance, "Identify via Civitai", cancelling and Stop all. Images are brought home from ComfyUI's `output` folder into the same `Text2Img` folder on your PC as before; "Delete images on instance" empties `output` and `temp`. Stability Matrix images work exactly as before.
- Still not for Vast.ai's image: RES4LYF, the attention choice, the desktop button.
- Tested: 10 new checks (`tests/test_vast_folders.py`) with a simulated instance, and the 28 earlier ones. Not yet run on a real instance of the template.
- Documents: the template's image is `vastai/comfy` (earlier written as `vastai/comfyui`, the name in the image's own README); see correction 7 in `docs/SOURCE_REFERENCES.md`.

## 0.48.0 - 11 November 2026
- Fixed file name: the program is now `smacle.py` (was `smacle_v<version>.py`), and each release is a git tag (`0.48.0`), because Stability Matrix installs and updates packages from tags (request from the Stability Matrix developers). The version stays visible on SMACLE's screen and in `VERSION`. `smacle.bat` only starts `smacle.py` now; it no longer looks for and removes older numbered copies. Older numbered copies next to it are no longer used and can be deleted by hand.
- Tested: the 28 checks in `tests/`, and starting the script. Not yet run on a real instance; nothing in how SMACLE works with an instance changed.

## 0.47.1 - 11 November 2026
- New meaning of the name: SMACLE now stands for "Surely Making Artificially Created Legends Exciting". The old "Stability Matrix Cloud Edition" read like an official Stability Matrix product (feedback from the Stability Matrix developers). Shown in the header of SMACLE's main screen and at the top of the script. Nothing else changed.

## 0.47.0 - 10 November 2026
- Model list: the same model added through two Civitai sites (civitai.com and civitai.red, for example) stood in the list twice (user feedback). civitai.com, .green and .red serve the same files, so the same version (and file) now counts as one entry whichever site the link came from. Double entries already in the list are removed once at start (the first stays and keeps a tick mark if either had one); the log says which.
- Verified on a real instance on 10 November (RTX 5080, Stability Matrix image), with 0.46.2 / 0.46.3 and SMACLE for Stability Matrix 0.8.1: generating, "Send images straight here" (nothing left on the instance), Cancel of a running download, the look-up of a LoRA that is not in the list, model downloads after the fixes of 0.46.0, and Stability Matrix Inference through the stand-in including the maker's notes in its console.

## 0.46.3 - 10 November 2026
- Follow-up to 0.46.2. The download that "hung" had in fact run: its file was complete on the instance afterwards (the user). So the download starts fine and only the answer to SMACLE went missing; why is not known yet. When starting gives no answer within 2 minutes, SMACLE now looks whether the download is running on the instance and, if so, follows it as usual instead of calling it failed and starting the next one on top of it.

## 0.46.2 - 10 November 2026
- Downloads that stayed on "waiting" (user feedback, on a fresh instance; cause not found: the log showed no download had started). Starting a download on the instance had no time limit, so an SSH call that never came back left the whole queue waiting without a word. Now it gives up after 2 minutes, marks that download as failed with the reason, says so in the log, and goes on with the next one. The two small commands that put the token files on the instance and remove them have a 1 minute limit as well. This shows what happens; it does not by itself cure a connection that hangs.

## 0.46.1 - 10 November 2026
- Comments only: a personal name removed from four comments in the code, for the clean copy in SMACLE_DEV. No change in behaviour.

## 0.46.0 - 10 November 2026
Review by Claude Fable 5.2 (asked for by the user); every fix below was first reproduced with a test, then tested again.
- Security: your Civitai API key and Hugging Face token are only sent to the real sites. Until now any host with "civitai" or "huggingface.co" somewhere in its name counted (for example civitai.example.org), so a crafted link could receive the key, also in the download on the instance. Now: exactly civitai.com / civitai.green / civitai.red and huggingface.co, or a subdomain of those.
- Security: file names from Civitai, from a link or from an imported list can no longer point outside the models folder on the instance ("..", absolute paths and control characters are removed; sub-folders still work).
- Security: links must be https (file://, http:// and others are refused with a clear message).
- Security: SMACLE's pages tell the browser that no other page may show them inside a frame (X-Frame-Options, frame-ancestors) and not to guess content types (nosniff).
- "Identify via Civitai" for a checkpoint: only a real "not found" (404) is remembered. A passing problem at Civitai (for example 503) was stored for good as "not found on Civitai"; now you get "try again in a moment", as LoRAs already did.
- terminal.txt: hiding prompts no longer changes other words. A short prompt such as "cat" turned "location" into "lo<prompt>ion"; now only the prompt as whole words is replaced.
- Vast.ai's ComfyUI image is recognised by its service file alone. The check also wanted /workspace/ComfyUI, which is only copied there during the first boot, so a very fresh instance was taken for a Stability Matrix image without ComfyUI. The "ComfyUI was not found" message now also says to wait a minute on a fresh instance.
- Small: two outdated texts corrected; the list of images sent over the websocket no longer grows without end.
- Not changed, noted in CLAUDE.md: no general time limit on commands to the instance; /workspace and port 18188 fixed for Vast.ai's image (to settle in the real test); double helper code in the two pages.

## 0.45.0 - 10 November 2026
- First step towards instances without Stability Matrix: SMACLE recognises Vast.ai's own ComfyUI image (the "ComfyUI" template, image vastai/comfyui) next to a Stability Matrix image, by looking once over SSH. On Vast.ai's image ComfyUI already runs as a service on the instance's port 18188: the tunnel goes there, SMACLE does not start ComfyUI itself, "Restart ComfyUI" restarts that service, the ComfyUI log and the attention in use come from its own log, and automatic stop looks at the right queue. While such an instance is still setting itself up on its first start, the screen says so and SMACLE keeps checking (up to 20 minutes). Stability Matrix images work exactly as before.
- Not yet for Vast.ai's image (next step): model downloads and the model list, bringing images home, RES4LYF, the attention setting, and the desktop button.
- Based on Vast.ai's open source image (github.com/vast-ai/base-image, ComfyUI derivative) and docs.vast.ai; tested here with simulated instances, not yet on a real one.

## 0.44.2 - 9 November 2026
- Generate: "Suggested settings" and "Maker's notes" are one panel at a time again; opening one closes the other.
- Maker's notes: the everyday words "simple" and "normal" no longer count as settings words on their own; they picked up an introduction line ("a simple merge") as if it were about settings. Lines that mention a scheduler, CFG, steps and so on still show.

## 0.44.1 - 9 November 2026
- Prompts never in terminal.txt (the user's rule). SMACLE already only logged "job(s) sent … (model …)"; as a safety net, the prompt and negative prompt of this session's generations are now replaced by <prompt> / <negative prompt> in anything written to terminal.txt, for example if an error message from ComfyUI ever quoted them. The screen itself still shows the full message.

## 0.44.0 - 9 November 2026
- Generate: "Maker's notes" button next to "Suggested settings" (the user's idea: many makers put their recommended settings on the model page). For the chosen checkpoint (exact version) SMACLE reads its Civitai page through the API and shows: the lines of the version notes and model description that are about settings (CFG, steps, sampler, scheduler, resolution, clip skip, hires …), what the maker's example images were made with (most common values), and both texts in full (folded). Shown only; nothing is filled in, because makers write this freely. Needs SMACLE to know the model's page (from your model list, or "Identify via Civitai"). Read once per version per session. The button opens and closes the panel.
- Fields used, as documented by Civitai (developer.civitai.com): description (model, HTML), modelVersions.description, modelVersions.images.meta.

## 0.43.0 - 8 November 2026
- Generate: new tick box under Seed and batch, "Send images straight here (nothing saved on the instance)". The workflow then ends with ComfyUI's own SaveImageWebsocket node (it ships with ComfyUI): the finished image comes back over the websocket the same way previews do, SMACLE saves it in your SMACLE folder, and nothing is written on the instance, so there is nothing to clean up there. SMACLE writes the workflow into the image ("prompt", as ComfyUI's own SaveImage does). Off by default for now; greyed out when the instance's ComfyUI lacks the node. Idea from Stability Matrix's developers. If the connection drops exactly while an image is sent, that image is lost: there is no copy on the instance.

## 0.42.2 - 8 November 2026
- "Delete images on instance" counted ComfyUI's empty marker file (_output_images_will_be_put_here) as an image, so it said "1 generated file, about 0 MB" when there were none, while bringing home rightly found nothing. The count, the delete and the testing command clean-outputs now leave that file out; the size is the size of the images themselves.

## 0.42.1 - 8 November 2026
- Generate: the ticker line under the image (GPU, VRAM, last image, attention) was squeezed and partly hidden once there were thumbnails (the user's screenshot). Only the image itself shrinks now; the lines under it keep their height. In a very low window the card scrolls instead of hiding things.
- "Suggested settings" opens and closes with the same button again, and closes by itself after "Use this".

## 0.42.0 - 8 November 2026
- Generate: a LoRA that is not in your model list (for example installed via Stability Matrix) is looked up on Civitai by its fingerprint (SHA256 on the instance), once per file. While that runs it says "finding page…"; then you get the "model page ↗" link and its trigger words, or "not on Civitai". The answer is remembered, so the file is not fingerprinted again. If the look-up fails (no tunnel yet, Civitai busy), it is tried again after the lists are reloaded.

## 0.41.0 - 8 November 2026
- Generate: a LoRA from your model list shows a "model page ↗" link next to its weight (the user's idea), so you can quickly check its page, for example for advice on the weight. LoRAs that are not in your list have no link.

## 0.40.2 - 8 November 2026
- Cancel did not stop a download (user feedback: pressed it several times, the green message came, the download kept going; Stop all did work). Two causes found and fixed:
  - Cancel only left a note for the download's own check, which runs between progress look-ups over SSH. On a slow connection such a look-up could take long, so the check did not come. Cancel now stops the download on the instance straight away itself.
  - Cancel on a download that was just starting (still shown as "waiting") took it off the list, but the download then started anyway.
- A download being stopped shows "stopping…" instead of its percentage, and the Cancel button goes away.
- A progress look-up over SSH gives up after 60 s, and SSH gives up connecting after 20 s, so one bad moment no longer holds up the downloads.

## 0.40.1 - 8 November 2026
- "Stop all downloads" pressed while a download was still starting (the user's first test of 0.40.0): the download started on the instance just after the stop, and was only stopped 3 seconds later. If SMACLE was closed within those seconds, it kept running on the instance. A download now checks for a stop straight after it has started.

## 0.40.0 - 8 November 2026
A review round: everything checked again, without assumptions (the user approved the whole list).
- Automatic stop counts a running model download as activity, so an instance no longer stops in the middle of a download (also downloads started before SMACLE was restarted).
- "Stop all downloads" and "Restart ComfyUI" no longer stop their own command halfway. The pattern they used to find processes on the instance also matched the command itself, so it was killed too: Stop all left the partial files behind, and Restart skipped its short wait for the old ComfyUI to end.
- settings.json (your settings and your model list) is written in one go (a temporary file, then swapped in), and changes are made one at a time. Before, two changes at the same moment (a background look-up and a click) could undo each other, and a crash while writing could leave a broken file. An unreadable settings.json is kept as settings.unreadable.json before anything overwrites it.
- Model pages and trigger words are looked up once per model per session: a model Civitai does not know (any more) is no longer asked about on every refresh.
- "Identify via Civitai" handles file names with special characters safely.
- Stopping an instance (by hand or by automatic stop) or deleting it also closes its desktop tunnel, not only the ComfyUI tunnel.
- Your Civitai / Hugging Face tokens are removed from the instance once the last download in the queue has finished (before, they stayed there until you cleared a token).
- terminal.txt writes your home folder as ~ (so your Windows user name is not in it), and a new terminal.txt starts with a note to read it before sharing it.
- Generate: errors and refusals from ComfyUI are also written to terminal.txt.
- Generate: the disclaimer is now at the bottom of the Generate page too.
- Generate: "Community settings" is now "Suggested settings", and every text says where it comes from. Pony, NoobAI and Anima follow their model cards (with a link); the others say they are a starting point, not an official recommendation. Anima: er_sde with 30-50 steps and CFG 4-5, beta57 (RES4LYF) as an option, and a Turbo preset (CFG 1, 8-12 steps), all from its model card; the res_multistep + beta57 preset stays, now labelled as a community combination that is not on the card; "an empty negative prompt is common" is gone (the card gives a negative prompt). Pony's card gives no CFG, and the text says so. The CLIP skip hint now says that Pony's card asks for 2 and to check your model's page.
- Removed a claim that was never measured: that Civitai limits the speed per connection (also in the 0.34.0 entry below). What was measured: 17.6 MB/s from Civitai with 4 connections.

## 0.39.0 - 8 November 2026
- Choice of Civitai site: civitai.com, civitai.green or civitai.red (user feedback: SMACLE must know which one to pull from). In Generate's Civitai panel ("Site") and on the main screen under Tokens; one setting for both. Browsing, base-model and type lists, look-ups by fingerprint, "Get" and adopted files use it. Links you paste keep their own site. A refused download still tries civitai.red once if it came from another site.

## 0.38.1 - 8 November 2026
- Civitai panel without a search word showed almost nothing (user feedback: Illustrious embeddings, only one result): the list asked for "most downloaded, period: month", and Civitai's period means "only models from this period", so older classics such as Lazy Embeddings were left out. It now asks for all time (checked by the user in the Civitai API).
- Small files show KB / MB instead of "0 MB" / "0.00 GB" (embeddings are often under 1 MB).

## 0.38.0 - 8 November 2026
- Models card: the model list is folded in by default (user feedback: tidier). Its button says "Your model list: N models, M on the instance" (plus "downloads running" when so). It opens by itself while something downloads or failed, and after an import; the 10-model limit with "Show all" stays.

## 0.37.2 - 8 November 2026
- Models card rows are a fixed grid again (0.37.0 broke them: the × fell onto its own line): name, folder, status, action button, ×. While downloading the status shows "50% · 17.6 MB/s" and the action button is "Cancel"; on the instance it is "Delete on instance".

## 0.37.1 - 8 November 2026
- The import section now says it also takes a list exported with "Export list" (smacle-models.conf): "Import models: your exported list, your old download script, or links".

## 0.37.0 - 8 November 2026
- Generate: "Insert LoRA" next to "Insert embedding": adds the LoRA to the LoRA list and, if its maker gives trigger words (Civitai "trained words"), adds those to the prompt; if not (e.g. turbo LoRAs) it says so. Each LoRA row shows its trigger words with an "insert" link.
- Slider LoRAs (recognised by "slider" in the name or file name) get a slider from -3 to +3, starting at 0, next to a box where a bigger value can be typed for LoRAs that support it.
- Civitai panel: the type filter uses Civitai's own type names (from /api/v1/enums), with readable labels: "Embeddings (Textual Inversion)" now finds embeddings.
- Trigger words are remembered for Civitai models in your list (older entries get them in the background).
- Models card: the download percentage and MB/s stay on one line.

## 0.36.1 - 8 November 2026
- The user saw "curl: (92) HTTP/2 stream 1 was not closed cleanly: INTERNAL_ERROR" (0.33.0, curl downloader; Civitai's servers sometimes break HTTP/2 streams). The Python downloader (since 0.35.0) uses HTTP/1.1 and resumes; the curl fallback now also uses HTTP/1.1 and retries up to 8 times, resuming where it stopped.

## 0.36.0 - 8 November 2026
- First start: the disclaimer appears prominently in a window that must be accepted ("I understand and accept") before using SMACLE. Accepted once per installation: the note (disclaimer_accepted.txt) is kept next to SMACLE itself, not in .smacle, so a new installation shows it again even when .smacle stayed; updating to a newer version in the same folder does not. The text stays in the footer as before.

## 0.35.0 - 8 November 2026
- Cancel a download: a "Cancel" button next to a running or waiting download stops it on the instance (the whole process group) and removes the partial file. "Stop all downloads" in the Models card stops every download on the instance, also ones started before SMACLE was restarted.
- Downloads no longer hang (user feedback: stuck at 37% for 5 minutes): a connection that stays silent for 30 s is dropped and resumed where it stopped, with a fresh storage link from Civitai (those links are signed and expire). 4 connections instead of 8.
- Before deleting an instance, a check window: the models on the instance from your list (ticked = downloaded again on a new instance), and files that came another way (e.g. via Stability Matrix) — tick those and SMACLE fingerprints them (SHA256) and looks them up on Civitai; found ones join your list, files Civitai does not know are named before you confirm. Then type the instance number as before.
- "Export list" saves your model list as smacle-models.conf (models.conf format; it can be imported again). The list itself is kept in .smacle as before.
- After an import the whole list is shown (no 10-model limit) so you can check it.

## 0.34.0 - 8 November 2026
- Faster model downloads (user feedback: downloads were slow). curl fetched a file over one connection. A small downloader (Python standard library, sent along with each download, nothing to install) now fetches one file over 8 connections at once, each a different part, with retries that resume where they stopped; when a server does not allow parts it uses one connection, and without Python it falls back to curl. The API key is only sent to Civitai/Hugging Face itself, never to the storage server it redirects to.
- The download speed (MB/s) shows next to the percentage, in the Models card and in Generate's Civitai panel.

## 0.33.0 - 8 November 2026
- Instead of one "free version" (which was a Krea2 version for the user's Anima LoRA), a refused Civitai download now shows a list of all versions you may download, each with its base model; versions for the same base model as yours come first and are marked "same base model". Pick one and press "Use this version instead". "Get" in Generate also prefers the same base model.

## 0.32.1 - 8 November 2026
- Civitai's data did not mark the user's AddMicroDetails v2.0 as Early Access, so the free-version offer did not appear. Now, whenever Civitai refuses a version, SMACLE asks the download address of the other versions directly (newest first, without downloading, up to 6) and offers the first one you may download, with the same "Use the free version … instead" button.

## 0.32.0 - 8 November 2026
- Early Access on Civitai: SMACLE now looks up the newest version of the same model that anyone may download. In the Models card a refused Early Access download shows "Use the free version <name> instead" (adds it ticked, in the same folder; the early one is unticked). "Get" in Generate's Civitai panel takes the newest free version straight away and says so. Adding an Early Access link with "Look up and add" warns right away.

## 0.31.0 - 8 November 2026
- A Civitai download refused with 401/403 (user feedback: AddMicroDetails_Anima_v2, 403 although the key is set) is now looked into instead of always saying "set your token": no key → asks for it; version in Early Access → says so, with the end date (paid downloads only for now); otherwise SMACLE retries once via civitai.red (where mature models download) and remembers that domain when it works; if that fails too, it points to the model page (maker restrictions, mature-content setting).

## 0.30.1 - 8 November 2026
- Ticker: the attention shown was wrong after a VAE had loaded. ComfyUI also logs "Using pytorch attention in VAE", which the ticker took as the main attention. Those VAE lines are now skipped, and the check runs every 20 s instead of every minute. (the user's ComfyUI did start with --use-sage-attention.)

## 0.30.0 - 8 November 2026
- "ComfyUI extras" gets an Attention choice (the user saw "attention: pytorch" in the ticker): ComfyUI's default, SageAttention, FlashAttention, PyTorch attention, xformers or split attention, each with a one-line explanation. SMACLE adds the matching launch flag when it starts ComfyUI, but only if the needed package is really installed (otherwise ComfyUI starts with its default and the log says so). "Check instance" shows per choice whether it is installed; when SageAttention is chosen but missing, "Install SageAttention 1.0.6" installs it into ComfyUI's venv. Takes effect after "Restart ComfyUI".

## 0.29.1 - 8 November 2026
- Models card shows at most 10 models: busy ones, then the ones on the instance, then ticked ones, then the rest. With more than 10 a line says "Showing 10 of N", points to Stability Matrix's own Checkpoint Manager for big libraries, and has a "Show all N" / "Show fewer" button.
- The columns (folder, status, "Delete on instance") line up in every row.

## 0.29.0 - 8 November 2026
- Balance alarm (the user's idea): at the right of SMACLE Generate's bottom status line, "Warn me below [x] hours of balance" (on by default, 1 hour). When the balance would last less than that at the current rate, a pop-up says so once, with the balance, the rate and what happens when it runs out (auto top-up on or off). It comes back only after the balance has recovered above the limit. Works on the main screen too.

## 0.28.0 - 8 November 2026
- SMACLE Generate, top right: "ComfyUI log" opens a panel at the bottom with ComfyUI's log on the instance, refreshed every 2 s (with "follow" to stay at the newest line), and "Restart ComfyUI" (asks first; opens the log so you can watch it start).
- A ticker under the preview: GPU, VRAM in use, it/s (measured from ComfyUI's progress messages), step x of y, time left, elapsed, the duration of the last image, and which attention ComfyUI uses (sage, pytorch, xformers…, read from its start log), so you can see whether SageAttention is active.

## 0.27.1 - 8 November 2026
- Generate: the reload button next to the model list now also reloads the sampler and scheduler lists (new schedulers such as RES4LYF's beta57 appear after a ComfyUI restart). "Use this" in Community settings refuses settings the lists do not offer, instead of leaving an empty field.
- The VAE list no longer shows ComfyUI's special "pixel_space" entry (for models that work without a VAE; not what you want here).
- "Show ComfyUI log" is always available next to "Restart ComfyUI", and starts with a summary of custom nodes that loaded or failed (IMPORT FAILED).

## 0.27.0 - 8 November 2026
- Generate can use models without a built-in text encoder (the user's test with AnimaIka v5.0 failed with "clip input is invalid: None"). Under Model: "Text encoder" (with its encoder type) and "VAE", both "From the checkpoint" by default. The recipe then adds a CLIPLoader and/or VAELoader. Lists and encoder types come from the ComfyUI on the instance.
- For Anima, Flux, Z-Image and Qwen models SMACLE suggests a likely text encoder, encoder type and VAE from the files on the instance (for Anima: a Qwen3 / Anima text encoder, type "anima" or "cosmos", a Qwen-Image / Wan VAE); check them. CLIP skip is ignored with a separate text encoder.

## 0.26.0 - 8 November 2026
- Generate, Model: under the model list SMACLE shows the base model (Illustrious, Pony, Anima, …) with a link to its page. Known from your model list (Civitai base model, also looked up for older entries); for other files "Identify via Civitai" fingerprints the file on the instance (SHA256) and asks Civitai (by-hash); the answer is remembered. Types that need a separate text encoder (Anima, Flux, Z-Image, Qwen, …) get a clear note that Generate's basic recipe does not support them yet.
- Generate, Sampler: "Community settings" shows 1-2 common settings for the model's base model (sampler, scheduler, steps, CFG, CLIP skip) with a one-line reason each, and "Use this" fills them in. Settings that this ComfyUI lacks (e.g. beta57 without RES4LYF) say so instead.
- Main screen, new "ComfyUI extras" card: "Install RES4LYF when it is missing" (on by default). Checked just before SMACLE starts ComfyUI: git clone into custom_nodes plus its requirements in ComfyUI's venv (pip, or SM's uv when the venv has no pip). Log: /workspace/smacle-res4lyf.log.

## 0.25.0 - 8 November 2026
- Civitai panel: a base-model filter (Illustrious, NoobAI, Pony, SDXL, SD 1.5, Anima, Z-Image, Flux and all others), for both favourites and search, so you no longer get "everything". The list comes live from Civitai (GET /api/v1/enums, BaseModel), popular ones first; your choice is remembered in this browser.

## 0.24.2 - 8 November 2026
- Civitai panel: items that are not models (workflows, wildcards, poses and the like) no longer get a "Get" button but "not a model"; their name still links to their page. Seen in the user's real favourites (first test against the real Civitai: works).

## 0.24.1 - 8 November 2026
- Taken out again: adding --use-sage-attention automatically (user feedback: SageAttention is his own choice, not SMACLE's job). "Restart ComfyUI" stays.

## 0.24.0 - 8 November 2026
- When SMACLE starts ComfyUI on the instance, it adds --use-sage-attention by itself if SageAttention is installed in ComfyUI's venv (SM's own launch options are not used when SMACLE starts ComfyUI). The log line shows it.
- New "Restart ComfyUI" button next to "Close tunnel": stops the ComfyUI that SMACLE started and starts it again, e.g. after installing a Python package in SM.

## 0.23.1 - 8 November 2026
- Model names are links (with an arrow) to their page on Civitai or Hugging Face, so you can check it is the right model (Civitai can be confusing). Older Civitai entries look up their page once in the background. The results in Generate's Civitai panel are links too.

## 0.23.0 - 8 November 2026
- Models card: "Check for updates" asks Civitai, per Civitai model in your list, whether a newer version exists (Civitai lists a model's versions newest first). A model with a newer version shows "Newer version on Civitai: <name>" with an "Add newer version" button: the new version is added right below it, ticked, in the same folder; the old one stays in the list, unticked, so nothing disappears without you choosing. Hugging Face and other links are not checked.
- Civitai entries now also remember their model id and version id (older entries get them on the first check).

## 0.22.1 - 8 November 2026
- The button is now called "Open instance desktop" (clearer, the user's suggestion).

## 0.22.0 - 8 November 2026
- New "Open desktop" button on a running instance (the user's request: no more switching to the Vast.ai website). It opens the instance's own desktop (KasmVNC, port 3000 on the instance) in a new tab at http://127.0.0.1:8191, through a private SSH tunnel of its own, so no public port is needed. Separate from the ComfyUI tunnel, so the desktop also works before ComfyUI is installed or started. The tunnel closes with SMACLE.

## 0.21.5 - 8 November 2026
- Fold-out sections (Tokens, Import) now look like buttons: a border, a coloured arrow, "(click to open)" while closed, and a highlight on hover (user feedback: the small arrows were not recognisable as clickable). The import text box follows the dark theme.

## 0.21.4 - 8 November 2026
- A browser tab left open from an earlier SMACLE start now reloads itself as soon as it talks to the new SMACLE (the user's idea). Before, such a tab kept the old page and the old security key, so its buttons were refused ("Not allowed") without a clear sign; that is the likely reason the import seemed to do nothing. Every answer carries a session id (X-Smacle-Session); a page that sees a different one reloads. Pages were already sent with no-store, so the browser cache itself was not the problem.

## 0.21.3 - 8 November 2026
- Import shows its result (or the problem) right under the import box and keeps it there, and writes each attempt to terminal.txt (characters read, links found, models added, problems). Windows line endings in imported files are handled.

## 0.21.2 - 8 November 2026
- Import: the file chooser no longer filters on file types (Windows hid .sh files), and a file can also be dragged onto the import box.

## 0.21.1 - 8 November 2026
- Import is plainer and broader (user feedback: not everyone sees .sh and .conf as the same thing). The Models card's "Import models from your old download script or a list of links" now has a file chooser and understands: a models.conf list, the old download-models.sh (its download_civitai_url / download_hf lines, with the folder taken from the script's *_DIR variable), or any text with Civitai or Hugging Face links. Extras such as custom nodes are skipped.
- Civitai links on another Civitai domain (such as civitai.red) keep that domain, and a fileId in the link (a specific file of a version) is kept.

## 0.21.0 - 8 November 2026
- SMACLE Generate gets a "Get models from Civitai" panel under the settings (the user's request for the empty space there): a small browser with "My favourites" (the models you bookmarked on Civitai; needs your API key) and "Search" (all, checkpoints, LoRAs or embeddings; without a query the most downloaded of the month). Each result shows a thumbnail (blurred when Civitai marks it mature; click to show), type, base model and size, and a "Get" button that adds it to your model list and downloads it to the instance straight away (after a confirmation about paid storage). Download progress shows in the panel; when downloads finish, the model, LoRA and embedding lists reload themselves.
- Without a Civitai API key the panel first shows where to get one (profile picture > Account settings > API Keys > + Add API key) and a field to paste it.
- Civitai's public API has no download history, so favourites take its place.

## 0.20.0 - 8 November 2026
- New: Models card on the main screen, the click version of download_models.sh.
  - Paste a Civitai link (model page, with or without modelVersionId, or a download link) or a Hugging Face file link (/blob/ or /resolve/), or any direct link. SMACLE looks up name, type and size first (Civitai API; Hugging Face X-Linked-Size), without downloading.
  - The type picks Stability Matrix's shared folder (StableDiffusion, Lora, Embeddings, VAE, ESRGAN, ControlNet, TextEncoders, DiffusionModels, LyCORIS); changeable per model.
  - Your list is saved on this PC; tick models, see the total size, free space on the instance, storage cost per month and download traffic cost, then "Download selected to instance" (with a confirmation).
  - Downloads run on the instance itself (curl, resumable, detached, one after another) with progress per model; "Check instance" shows what is already there; "Delete on instance" removes a file there and keeps it in your list.
  - Tokens for Civitai and Hugging Face are stored only on this PC and handed to the instance as a root-only header file over SSH's input: never on a command line, never in terminal.txt. A refused download (401/403) says which token is needed.
  - Import of models.conf lines (source|identifier|category|filename).
- SMACLE Generate: a reload button next to the model list fetches models, LoRAs and embeddings again after a download.

## 0.19.2 - 8 November 2026
- SMACLE Generate fits the window (the user's request): no page scrolling on screens wider than 900 px. The image and live preview scale to the space left, the settings column scrolls on its own when needed, the result thumbnails sit in one row. Prompt boxes are a line shorter (they can still be dragged larger). Narrow windows keep the normal scrolling layout.

## 0.19.1 - 8 November 2026
- SMACLE Generate shows a compact status line below the panels with the essentials of the main screen: instance, GPU, status and price; tunnel; spent this session, balance and hours left; auto top-up (red when OFF); auto-stop (off, or idle minutes of the limit); last images brought home. Refreshes every 15 s (costs every 60 s).

## 0.19.0 - 8 November 2026
- New: SMACLE Generate, SMACLE's own basic text-to-image screen (the user's request), modelled on Stability Matrix Inference and common community settings. Opens from the main screen ("Open SMACLE Generate") once ComfyUI answers through the tunnel; address http://127.0.0.1:8190/generate.
  - Model (checkpoints on the instance), CLIP skip (default 2, usual for Illustrious/Pony).
  - Multiple LoRAs, each with its own weight; embeddings inserted into the prompt or negative prompt (`embedding:name`).
  - Sampler, scheduler, steps, CFG; size presets (SDXL buckets and SD 1.5) plus free width x height with a swap button.
  - Seed (-1 = random; "Use this seed" on a result), batch size and batch count.
  - Live preview with a progress bar, Stop (removes waiting runs and interrupts the running one), a gallery of this session's results.
  - Defaults follow the Illustrious community: Euler a, 25 steps, CFG 5.5, 832 x 1216, quality tags and a standard negative prompt. The last used settings are remembered.
- How it works: SMACLE builds the ComfyUI workflow in code for each run (as SM Inference does) and sends it to ComfyUI's API through the tunnel; a small built-in WebSocket client receives progress and previews. Finished images are copied to this PC at once (Pictures\SMACLE\Text2Img); the automatic bringing-home then recognises them and removes them from the instance. Every run gets a unique file name (SMACLE_<date-time>_<run>_<n>).

## 0.18.1 - 8 November 2026
- Vast.ai's rate limit (HTTP 429 "API requests too frequent", about 10 requests in a short window) was hit: the screen's 3-second refresh while waiting for ComfyUI, the background checks and every SSH command each asked Vast.ai for the instance list. Now one answer is reused for 5 seconds (cleared straight after start/stop/delete), and a 429 is retried after the wait Vast.ai asks for (up to 3 times) instead of shown as an error.
- Waiting for ComfyUI stops after 3 minutes: the screen then says ComfyUI did not answer, with "Show ComfyUI log" and "Try again", instead of asking forever.

## 0.18.0 - 8 November 2026
- Opening the tunnel now also starts ComfyUI on the instance when it is not running, over SSH and without Stability Matrix: it finds the ComfyUI that SM installed (folder with main.py, comfy/ and venv/), runs it with its own venv, `--listen 127.0.0.1 --port 8188 --preview-method auto`, detached from the SSH session. Models come via SM's extra_model_paths.yaml, outputs via SM's output link. A ComfyUI that is already running (e.g. started in SM) is left alone. Log: /workspace/smacle-comfyui.log, PID in /workspace/smacle-comfyui.pid.
- The screen says what is happening (checking, starting, running), has a "Show ComfyUI log" button, and explains when ComfyUI is not installed yet (install it once with SM in the instance's desktop).
- The tunnel no longer floods the window with "channel open failed: Connection refused" while ComfyUI is still starting (ssh LogLevel=QUIET for the tunnel).

## 0.17.0 - 8 November 2026
- Bringing images home (requirement 2): a new "Your images" card and a "Bring images home" button per instance. Finished images in Text2Img (ComfyUI's output) and Inference on the instance are streamed to this PC over SSH (one tar stream), every copy is checked by size, and only the checked files are then deleted on the instance. Files younger than 10 seconds are skipped (may still be written); a name that already exists locally with different content gets " (2)". Default folder: Pictures\SMACLE\<Text2Img|Inference>.
- Automatic: while the tunnel is open and ComfyUI answers, new images come home every 30 seconds. ON by default, switchable in the card.
- "Delete generated images" is now "Delete images on instance" and warns that images not yet brought home are lost.
- The "ARE YOU SURE?" dialog for automatic stop is shorter, so its first line no longer scrolls out of view.
- A browser closing a connection halfway (refresh, closed tab) no longer puts a long error in the window and terminal.txt.

## 0.16.4 - 7 November 2026
- Calmer wording where people tend to panic first and read afterwards: the "GPU rented by someone else" message now opens with "Nothing is lost: your files are safe", and the red auto-stop warning gets a small grey line saying the instance is not gone for good (Vast.ai starts it again once the GPU is free). The loud warning itself stays.

## 0.16.3 - 7 November 2026
- Automatic stop now warns loudly (the user's request): ticking the box shows a red "CAREFUL: you can lose your instance for the time being!" panel, and saving it ON asks "ARE YOU SURE?" with the explanation (anyone can rent the GPU while it is stopped; restarting can take hours; files stay on its disk).

## 0.16.2 - 7 November 2026
- Starting a stopped instance whose GPU has meanwhile been rented by someone else (Vast.ai: 'resources_unavailable', 'state change queued') now gives a plain explanation: the start is queued and happens by itself once the GPU is free, with GPU costs running again from then; or delete and rent another instance. Other refusals show Vast.ai's message instead of raw data.
- The Automatic stop card now warns that a stopped instance's GPU may be rented by someone else, so restarting can have to wait.

## 0.16.1 - 7 November 2026
- A stopped instance now shows "stopped: storage costs only" instead of its running price per hour (Vast.ai keeps reporting that price after a stop).
- Verified on a real instance: automatic stop (5 minutes) stopped an idle instance; Vast.ai then reports it as "exited".

## 0.16.0 - 7 November 2026
- New, opt-in (off by default): automatic stop. In the screen's "Automatic stop" card you choose 5 to 720 minutes; while SMACLE's window is open it checks every minute, over SSH, whether ComfyUI on each running instance has a generation running or queued. An instance that stays idle (empty queue, or ComfyUI not running) for that long is stopped (not deleted; storage keeps costing). Each instance shows "Auto-stop: idle for X min, stops at N min". If the check cannot reach an instance, it never stops it on a guess.

## 0.15.1 - 7 November 2026
- Starting SMACLE now checks whether the other SMACLE really answers, instead of trusting the lock file (which stays behind when the window is closed with its X). If nothing answers, it says "Waiting for the port to become free ..." and starts as soon as it can (up to 30 s), instead of wrongly saying "already running". If another program holds the port, it says so.
- Verified on Windows (0.15.0): a second start while SMACLE runs says "already running", opens the screen and closes.

## 0.15.0 - 7 November 2026
- A newer SMACLE now takes over from an older one that is still running: it asks the old one to stop (its tunnel closes too), waits for the port and says "Replaced SMACLE <old> with <new>". The same version started twice just opens the existing screen. After an update, simply double-click smacle.bat again. (Idea: the user.) The running SMACLE leaves its version and a secret in `.smacle\ui_lock.json`, so only SMACLE on this PC can ask it to stop.
- Port handling reworked: 0.14.3's exclusive mode could block a restart for minutes on Windows (Microsoft docs: an exclusive port stays unavailable until old connections are fully closed). Now Windows simply runs without address reuse (Windows then refuses a second listener), and Linux/macOS keep address reuse (which never allows two listeners there).
- Old SMACLE windows from before 0.15.0 do not understand the stop request; close those by hand once.

## 0.14.3 - 7 November 2026
- Fix: starting SMACLE several times made several copies share port 8190 on Windows, and the browser kept talking to the oldest one (so a new version or the disclaimer did not show, even after a hard refresh). Now only one SMACLE can own the port; a second start says "SMACLE is already running in another window", opens the existing screen and closes itself.

## 0.14.2 - 7 November 2026
- Disclaimer extended: use of Vast.ai is governed by Vast.ai's own terms of service; SMACLE is independent and not affiliated with or endorsed by Vast.ai.

## 0.14.1 - 7 November 2026
- Disclaimer at the bottom of SMACLE's screen: provided "as is", the end user is solely responsible for their actions, input and output (including Vast.ai costs and generated content), no liability of any kind.

## 0.14.0 - 7 November 2026
- The Costs card now shows prominently whether Vast.ai's auto top-up is ON or OFF, and roughly how many hours the balance lasts at the current rate. When it is OFF, the card turns red and explains (from Vast.ai's billing docs) that at zero balance instances are stopped, also mid-generation, and that after a short grace period instances and their data are deleted if no card is saved. Below 3 hours left it adds "Your balance runs out soon". The low-balance e-mail alert threshold is shown too.
- Field meaning (inferred, consistent with the user's account where auto top-up is off): `autobill_threshold` None = auto top-up off; `balance_threshold_enabled`/`balance_threshold` = the low-balance e-mail alert. `billing` now also prints `has_billing` (card saved) and an ON/OFF line.

## 0.13.1 - 7 November 2026
- New test command `billing`: shows only the balance and the fields `autobill_threshold`, `balance_threshold_enabled`, `balance_threshold`, to find out which one reflects Vast.ai's auto top-up (the user has it switched off). Nothing else from the account reply is printed.

## 0.13.0 - 7 November 2026
- New on SMACLE's screen: a Costs line, refreshed every minute: money spent since SMACLE started (from the change in the Vast.ai account balance, so GPU, storage and bandwidth are all included), the current hourly rate of running instances, and the balance. Idea from Stability Matrix's developers. Vast.ai's reply for the balance also contains the API key; SMACLE takes only the balance and never shows or logs the rest.

## 0.12.1 - 7 November 2026
- The download-cache notice is now accurate: Stability Matrix's own "Purge automatically" only cleans the cache on the machine where that Stability Matrix runs. SM on your own PC cannot clean the instance's cache; SMACLE's button does (pointed out by Stability Matrix's developers).

## 0.12.0 - 7 November 2026
- New: SMACLE's own screen. Double-click `smacle.bat` (or run `smacle ui`) and it opens in the browser at http://127.0.0.1:8190, served only on this PC. No typing needed:
  - Set-up: paste the Vast.ai API key (checked with Vast.ai before it is saved, stored only in the user folder), create and register SMACLE's SSH key with one button.
  - Instances: status and price, start, stop, delete (type the number to confirm), open/close the tunnel to ComfyUI on port 8189 with a clickable link once ComfyUI answers.
  - Clean-up: delete generated images on the instance and clean the download cache, each showing the amount first and asking for confirmation.
  - A notice about the roughly 23 GB download cache (paid storage) with "Don't show this again" (remembered in `.smacle\settings.json`).
  - Safety: only reachable from this PC, and buttons need a secret code per session, so other websites cannot press them.
- The test commands keep working; `smacle help` shows them.

## 0.11.1 - 7 November 2026
- terminal.txt now also contains the questions SMACLE asks (on Windows they bypassed the log; only the answers were logged).
- Verified on a real instance: `clean-outputs` deleted 7 generated files (about 9 MB); `uv-clean` correctly reported an already empty cache (SM's automatic purge was on).

## 0.11.0 - 7 November 2026
- Every run appends its screen output (and typed answers) to `terminal.txt` next to the script, with a header showing date, time, command and version, so Claude can read it without copy-pasting. Above 1 MB the log moves to `terminal.old.txt`. Not logged: what happens inside an interactive `smacle shell`.
- `shell <instance> <command>` now captures the output, so it is logged as well.

## 0.10.0 - 7 November 2026
- New: `clean-outputs` shows how many generated images (and how many MB) are on the instance, in Images/Text2Img (ComfyUI's output), Images/Inference and ComfyUI/temp, and deletes them after you type 'yes'. Folders stay; 'input' is left alone.
- New: `uv-clean` shows the size of the uv download cache on the instance and cleans it after you type 'yes', the same way SM does (`UV_CACHE_DIR=... uv cache clean`).
- Verified on a real instance: `tunnel --port 8189` and the "To see the GUI go to" line work.

## 0.9.0 - 7 November 2026
- `tunnel --port N` puts ComfyUI on another port on this PC (default stays 8188), so SMACLE can later run next to a local ComfyUI.
- `tunnel` now checks whether ComfyUI really answers through the tunnel and then prints "To see the GUI go to: http://127.0.0.1:<port>", the same line ComfyUI prints, which Stability Matrix can use later to detect startup.
- New: `shell` opens a terminal on the instance in this window, and `shell <instance> <command>` runs a single command, so the browser terminal is no longer needed.

## 0.8.1 - 6 November 2026
- Vast.ai requires quotes around template values with spaces. `pubkey` now prints the key with quotes, and the image's `svc-sshd/run` strips surrounding quotes and whitespace, so it works whether or not Vast.ai removes them.
- Verified: the dev image with the SSH server builds successfully via GitHub Actions.
- Verified end to end on a real instance: `status` shows the direct SSH port, `tunnel` connects, and ComfyUI opens at http://localhost:8188. Step 1 of the plan (SSH key + tunnel) is done.

## 0.8.0 - 6 November 2026
- The template's Entrypoint mode gives no SSH, so the dev image gets its own SSH server (see `repo-files/`: `Dockerfile.dev` + s6 service `svc-sshd`, key login only, key from the `SMACLE_PUBKEY` template variable).
- `status` and `tunnel` now find SSH the way vast-cli does: a direct port 22 mapping first, Vast.ai's SSH proxy as fallback.
- `tunnel` keeps a separate known-hosts file per instance, so a new instance's new host key does not cause warnings.
- New: `pubkey` shows SMACLE's public key, ready to paste into the template.
- Verified against the real API: `stop` without a number works.

## 0.7.0 - 6 November 2026
- `stop`, `start`, `destroy`, `tunnel` and `ssh-attach` no longer need an instance number when there is only one instance that fits (e.g. `smacle stop` stops the one running instance). With several, SMACLE lists them and asks for the number; it never guesses. `destroy` still asks you to type the number to confirm.

## 0.6.0 - 6 November 2026
- New: `tunnel <instance>` opens a private SSH tunnel so ComfyUI on the instance is reachable at http://localhost:8188 on this PC, without exposing it to the internet. Uses SMACLE's own key and the SSH address from the API.
- `volumes` rounds the size (30 GB instead of 29.999999999999947 GB).
- Verified against the real API: `volumes`, `ssh-setup`, `ssh-attach` and `ssh-keys` work.

## 0.5.1 - 6 November 2026
- New: `ssh-attach <instance>` attaches SMACLE's key to an instance that already existed before the key was added to the account.

## 0.5.0 - 6 November 2026
- New: `ssh-keys` shows the SSH keys on your Vast.ai account (look-up only).
- New: `ssh-setup` creates SMACLE's own SSH key (`.smacle\smacle_ed25519`, so existing keys in `.ssh` are left alone) and, after you type 'yes', adds its public half to your Vast.ai account. Skips anything that is already done.

## 0.4.0 - 6 November 2026
- Removed `offers`. Decision: renting is done by hand on the Vast.ai website, which already has good filters. SMACLE takes over once an instance is running. What was learned about searching offers is kept in CLAUDE.md in case it returns.

## 0.3.3 - 6 November 2026
- `offers` now also filters on host reliability (90%+) and maximum rental duration (1 day+), matching the user's website filters. A 56% reliable host had slipped through.
- Reliability is shown as a percentage, like on the website.

## 0.3.2 - 6 November 2026
- `offers` now prices offers with 40 GB of storage instead of 75 GB (75 came from the old volume; 40 GB is the user's minimum working space).

## 0.3.1 - 6 November 2026
- `offers` showed "0 match" without saying why. It now counts the reasons offers were rejected, and `smacle offers all` lists every offer the server returned with its total price, GPU-only price, storage cost, driver and verdict.

## 0.3.0 - 6 November 2026
- `offers` no longer depends on a volume. It searches Vast.ai for offers matching `OFFER_SEARCH` at the top of the script: 1x RTX 3090, driver 580+, Europe plus nearby Eurasia (TR, GE, AM, AZ, marked with a latency note), max $0.190/hour including 75 GB storage, verified hosts only, cheapest first.
- Filters are applied by the server and double-checked locally. The command only looks; it never rents.

## 0.2.5 - 6 November 2026
- The volume list now asks for `owner=me&type=all_volume`, as the official vast-cli does. (The earlier empty result turned out to be correct: there is no volume rented.)
- Tested against the real API: `status` and `templates` work.

## 0.2.4 - 6 November 2026
- `smacle.bat` now tidies up: on every start it removes older `smacle_v*.py` files (and the old `smacle.py`) from its own folder, but only if the current version is actually present.

## 0.2.3 - 6 November 2026
- All code, messages, comments and documentation are now in British English, ready to be shared with the Stability Matrix developers later.
- Personal details removed from the script's help text; template names are now a clearly marked setting (`TEMPLATE_NAMES`).

## 0.2.2 - 6 November 2026
- The script is now called `smacle_v<version>.py`, so the version number is in the file name.
- New: `smacle.bat` always starts the current version. Type `smacle status` instead of `python smacle.py status`.

## 0.2.1 - 6 November 2026
- The instance overview (`status`) now uses the new Vast.ai address `/api/v1/instances/`; the old one returned error 410.
- Fetches the list in pages (Vast.ai returns at most 25 at a time).
- New command `version`; the version number is also shown at the top of `help`.

## 0.2.0 - 6 November 2026
- New look-up-only commands that cost nothing: `volumes`, `templates`, `offers`.
- The API key now lives outside the shared folder (`C:\Users\<name>\.smacle\vast_api_key.txt`); the script refuses to start if a key file is found in the project folder.

## 0.1.0 - earlier (claude.ai chat)
- First version: `status`, `start`, `stop`, `stop-all`, `destroy`.
