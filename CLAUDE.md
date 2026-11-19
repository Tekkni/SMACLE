# SMACLE - context for an AI assistant

Read this before changing anything. It is the short, shareable version of the author's working notes: the rules,
the state on 17 November 2026, and the mistakes not to repeat. Details: `docs/DEVELOPER_BRIEF.md`,
`docs/SOURCE_REFERENCES.md`, `CHANGELOG.md`, `CHANGELOG_SM.md`.

## What this is

SMACLE ("Surely Making Artificially Created Legends Exciting"; until 11 November 2026 it stood for "Stability Matrix Cloud Edition", which read as an official Stability Matrix product) lets a Windows user drive a ComfyUI on a rented Vast.ai GPU through a
private SSH tunnel: from its own screen (SMACLE Generate) or from Stability Matrix's Inference. The aim is a real
Stability Matrix package (C#); until then `smacle_sm` is a stand-in that needs no change to Stability Matrix.

- `smacle.py`: everything. One file, Python standard library only. Serves its screen on 127.0.0.1:8190.
  Ports: 8189 = tunnel to ComfyUI, 8191 = tunnel to the instance's desktop.
- Package mode (0.54.0): `python smacle.py --port <port>` is how a launcher starts SMACLE (contract in
  `docs/DEVELOPER_BRIEF.md`): instance, ComfyUI, tunnel, then ComfyUI's ready line. No `main.py` swap.
- `smacle_sm.py` + `smacle_sm_main.py`: the stand-in, temporary: a thin layer over package mode that only adds the
  `main.py` swap, the mirror's stand-in files and the Anima links. `smacle_sm_main.py` replaces `main.py` of a ComfyUI package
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
  Add it to `docs/SOURCE_REFERENCES.md`. This project's assistant has been wrong before; seven corrections are listed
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
- Reproduce a bug with a test before fixing it, and run the test again after.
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

## State on 17 November 2026

SMACLE 0.62.0, SMACLE for Stability Matrix 0.11.2.

Verified on real instances (Stability Matrix image with an SSH server; last on an RTX 5080, 10 Nov): instances and
costs, tunnel, starting and restarting ComfyUI, Generate (also Anima with a separate text encoder), model downloads,
Cancel and Stop all, bringing images home, "Send images straight here" (websocket save), LoRA look-up, maker's
notes; through the stand-in: Inference with HiresFix, LoRAs, embeddings, upscalers, live log, maker's notes in the
console, and the model picker keeping its choice (0.9.0).

Verified on real instances of Vast.ai's own ComfyUI template (image `vastai/comfy`, 11 and 15 Nov 2026): kind detected,
tunnel, downloads into ComfyUI's folders, Generate (Anima + text encoder), live preview (asked per job, calm), "Straight
to this PC" and "Via the instance" (0.52.1: Generate removes its own images there), both with ComfyUI's own output
folder empty afterwards (`/internal/files/output`).

Not yet seen on a real instance: bringing home images made outside Generate on the Vast template; stand-ins for text encoders and upscalers (0.9.1); package
mode started directly by a launcher (only seen through the stand-in so far). Package mode through the stand-in
verified on the Vast template from Stability Matrix (15 Nov, 0.54.5 / 0.11.1): tunnel, ready line, Inference with the
Anima workflow (UNETLoader through the Anima link), live log with the new-launch banner, mirror, maker's notes, and
the temp-folder clean-up ("Removed 1 image(s) older than 3 minutes"; Inference's image goes to temp, not to output),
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
  Windows' OpenSSH; not checked). Low priority (the author, 19 Nov): two tunnels to one instance are rare.
- What refreshes Stability Matrix's model index after a generation was not traced.

Temporary, to be removed by the developers or an assistant when Stability Matrix asks per job for a preview:
package mode's `.env` line for the live preview on Vast.ai's image (0.55.0; `docs/DEVELOPER_BRIEF.md`, "Package mode").

Known gaps: instance kind "vast" has no desktop (its button is hidden since 0.60.0; RES4LYF and SageAttention there since 0.56.0, verified on a real instance on 15 Nov); `/workspace` and port 18188 are fixed; the stand-in's mirror is a workaround for SM's local-only lists. `known_hosts_<id>` files are never removed. Helper code exists twice in the two
pages. Maker's notes flatten a table from the model page into one line (since 0.60.0 a cell with only a setting's name takes the next cell's value). A line drawn (the author, 17 Nov): makers write
their pages freely, in several languages and sometimes playfully, so the notes stay a read-only aid with the model
page as the fallback; no more rules for edge cases. "Use these settings" uses only Civitai's data of the example
images, never the maker's free text. RES4LYF is opt-in and pinned to one commit
(`RES4LYF_COMMIT`, 0.56.0); moving that pin is a deliberate change, tried on a real instance first. Since 0.62.0 a
user can choose GitHub's newest commit on purpose ("Look for a newer RES4LYF"), and go back.

Parked ideas: an opt-in flag for filling Inference's fields from the maker's notes (developers to decide); the
disclaimer and first-start notice visible in the Stability Matrix route (the cost line is there since 0.58.0); a "copy volume to another machine"
button; a walk-through for a first-time user; dragging an image into SMACLE Generate to fill in its settings from the
PNG's own data (SMACLE's websocket saves, ComfyUI's SaveImage, and Stability Matrix Inference images, which carry
`parameters`, `parameters-json` and `smproj` text chunks: `StabilityMatrix.Avalonia/Helpers/PngDataHelper.cs` 108-124
at 54c66e2; PNG first, the prompt only into the field, never logged); an option to save images without generation
data (sharing an image would otherwise share its prompt); community recommendations (well-liked models on Civitai) that fit
the instance: within its GPU memory, and within the free disk space next to what is already there, not only from
Civitai (the author, 17 Nov). Parked deep, no priority: a language model that reads web pages to make those
recommendations, or to point out a trend; one of SMACLE's own features. It would never see what the user types as
a prompt (rule 5). Also parked deep: several instances at once (one tunnel and
one SMACLE Generate tab per instance); today there is one tunnel at a time, and every Generate tab works on that
instance (the author, 17 Nov: not expected soon, if ever). Upscaling: SMACLE Generate enlarges the finished image with an upscale model
(0.62.0); a second sampling pass (hires fix) and upscaling an image afterwards are parked. Some techniques simply have
to happen on the rented machine itself (an image must be there to work on); for those, "as few copies as possible,
nothing left behind" means: put it there for the job, remove it after (the author, 19 Nov: with Stability Matrix
too).

## Tests

`tests/` (see `tests/README.md`): `test_core.py`, `test_instance_kinds.py`, `test_vast_folders.py`, `test_timeouts.py` and `test_package.py`, 167 checks.
They load `smacle.py`, use a temporary HOME, and simulate the instance with a local bash or a fake.
GitHub runs them on every push (`.github/workflows/tests.yml`). Add a check for every bug fixed, and run them all
before every push. Not covered yet: `smacle_sm`'s mirror, and the security fixes of 0.46.0 (tested by hand scripts so far).
