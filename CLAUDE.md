# SMACLE - context for an AI assistant

Read this before changing anything. It is the short, shareable version of the author's working notes: the rules,
the state on 11 November 2026, and the mistakes not to repeat. Details: `docs/DEVELOPER_BRIEF.md`,
`docs/SOURCE_REFERENCES.md`, `CHANGELOG.md`, `CHANGELOG_SM.md`.

## What this is

SMACLE ("Surely Making Artificially Created Legends Exciting"; until 11 November 2026 it stood for "Stability Matrix Cloud Edition", which read as an official Stability Matrix product) lets a Windows user drive a ComfyUI on a rented Vast.ai GPU through a
private SSH tunnel: from its own screen (SMACLE Generate) or from Stability Matrix's Inference. The aim is a real
Stability Matrix package (C#); until then `smacle_sm` is a stand-in that needs no change to Stability Matrix.

- `smacle.py`: everything. One file, Python standard library only. Serves its screen on 127.0.0.1:8190.
  Ports: 8189 = tunnel to ComfyUI, 8191 = tunnel to the instance's desktop.
- `smacle_sm.py` + `smacle_sm_main.py`: the stand-in. `smacle_sm_main.py` replaces `main.py` of a ComfyUI package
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
8. No personal names, addresses, instance numbers or account details in code or documents.
9. The disclaimer is accepted once per installation and stays at the bottom of every page.
10. Mind people who are sensitive to flashing images: the live preview is calm by default (at most one picture a
   second, soft fade), can be switched off, and is off when the system asks for reduced motion.

## How to work here

- **No assumptions about other people's code.** A statement about Stability Matrix, ComfyUI, Vast.ai or Civitai
  names the file, line and commit (or the documentation page), and is checked by searching the source, not recalled.
  Add it to `docs/SOURCE_REFERENCES.md`. This project's assistant has been wrong before; seven corrections are listed
  there. The public Stability Matrix repository is not the build the author runs (2.17.0-dev.3+812b9d8): say so.
- Keep three things apart in every report: verified on a real instance / tested with a simulated instance / read in
  the source and not run. Say plainly what is not known.
- Reproduce a bug with a test before fixing it, and run the test again after.
- Every change: new version (SemVer) in the `VERSION` constant, an entry in the changelog saying what was and was
  not tested, and for SMACLE a git tag `<version>` (no v, e.g. `0.48.0`) on the release commit (Stability Matrix installs and updates
  from tags). File names stay fixed; no version in a file name (that was the rule until 0.47.1).
  The assistant's session cannot create tags (pushing a tag and the refs API are refused); the author makes them
  on GitHub under Releases, "Draft a new release", new tag `<version>` on `main`.
- British English in code and documents. Texts in the screen are for people who are not programmers.
- Present larger changes before making them; the author decides.
- Shell commands sent to the instance: quote every name with `shlex.quote`; file names from websites, links and
  imported lists go through `_safe_filename`. `pkill -f` patterns must not match their own shell (`_not_self`).
- Settings are changed only through `changing_settings()` / `set_settings()` / `_change_models()` (lock, atomic write).
- Every command to the instance has a time limit (`run_remote` default `REMOTE_TIMEOUT`); a download is started
  detached and followed by polling.

## State on 11 November 2026

SMACLE 0.52.1, SMACLE for Stability Matrix 0.10.0.

Verified on real instances (Stability Matrix image with an SSH server; last on an RTX 5080, 10 Nov): instances and
costs, tunnel, starting and restarting ComfyUI, Generate (also Anima with a separate text encoder), model downloads,
Cancel and Stop all, bringing images home, "Send images straight here" (websocket save), LoRA look-up, maker's
notes; through the stand-in: Inference with HiresFix, LoRAs, embeddings, upscalers, live log, maker's notes in the
console, and the model picker keeping its choice (0.9.0).

Verified on real instances of Vast.ai's own ComfyUI template (image `vastai/comfy`, 11 and 15 Nov 2026): kind detected,
tunnel, downloads into ComfyUI's folders, Generate (Anima + text encoder), live preview (asked per job, calm), "Straight
to this PC" with ComfyUI's own output folder empty afterwards (`/internal/files/output`).

Not yet seen on a real instance: on the Vast template, "Via the instance" with Generate removing its own images (0.52.0);
bringing home images made outside Generate; the stand-in's
temp-only clean-up (0.8.0); stand-ins for text encoders and upscalers (0.9.1).

Open puzzles:
- 10 Nov: a download was started on the instance (the file arrived) but the SSH answer never reached SMACLE, and the
  queue waited. Same evening: an SSH time-out in the stand-in while SMACLE's own tunnel was open. Suspicion, unproven:
  that host limits simultaneous SSH connections. SMACLE opens a new connection per command. 0.46.2 / 0.46.3 only make
  it visible and survivable. 15 Nov, on a real instance of Vast.ai's template (another host): the same again (Cancel
  hung, the queue stayed on "waiting"). 0.49.1: a time limit on every command, progress looked at every 10 s instead
  of 3. Not proven to be the cause; a single SSH connection for everything would be the real fix.
- What refreshes Stability Matrix's model index after a generation was not traced.

Known gaps: for instance kind "vast" no RES4LYF, attention choice or desktop button; `/workspace` and port 18188 are fixed; the stand-in's mirror, Anima links and clean-up only know the
Stability Matrix image's folders. `known_hosts_<id>` files are never removed. Helper code exists twice in the two
pages. Maker's notes flatten a table from the model page into one line. RES4LYF is on by default and cloned unpinned.

Parked ideas: an opt-in flag for filling Inference's fields from the maker's notes (developers to decide); the cost
line, disclaimer and first-start notice visible in the Stability Matrix route; a "copy volume to another machine"
button; a walk-through for a first-time user.

## Tests

`tests/` (see `tests/README.md`): `test_core.py`, `test_instance_kinds.py`, `test_vast_folders.py` and `test_timeouts.py`, 44 checks.
They load `smacle.py`, use a temporary HOME, and simulate the instance with a local bash or a fake.
GitHub runs them on every push (`.github/workflows/tests.yml`). Add a check for every bug fixed, and run them all
before every push. Not covered yet: `smacle_sm`, and the security fixes of 0.46.0 (tested by hand scripts so far).
