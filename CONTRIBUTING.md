# Contributing to SMACLE

Thank you for wanting to help. SMACLE is written with AI assistants under the direction of its author (see
"How this is written, and how far to trust it" in `README.md`), and contributions from people are welcome, whether
you write code, test it, or only tell us what you saw.

## Ways to help, without writing code

- **A bug or a question:** open an *Issue*; a form asks for what helps most.
- **An experience or an idea:** start a *Discussion*: which models you tried and how they went, what you would like.
- **A mistake in the documents, or a claim that does not match the code or someone else's source:** an Issue is
  exactly right. AI-written text can look convincing and still be wrong.
- **Testing on a real instance** is the most valuable thing there is: it costs real GPU time, so what you see is worth
  more than what we guess.

## Before you send anything

- **Never put an API key, token, private key or prompt in an Issue, a pull request or a log excerpt.** SMACLE does not
  write them to `terminal.txt`, but the log can hold instance numbers, addresses and model names: read it before you
  paste it, and remove what you do not want to share.
- Be kind: `CODE_OF_CONDUCT.md`. A security problem goes through the private route in `SECURITY.md`, not into an Issue.

## Sending a change

For anything bigger than a small fix, open an Issue first, so nobody works on something that will not fit.

1. **Read `CLAUDE.md`** (it is the short form of the rules) and the part of `docs/DEVELOPER_BRIEF.md` that is about
   what you change. The rules that do not bend (keys never read, printed or logged; tokens only to their own host;
   SMACLE never rents an instance; ComfyUI only on 127.0.0.1 through the SSH tunnel; a prompt never written to the log
   or changed in transit) are checked by tests.
2. **Standard library only.** SMACLE is `smacle.py` plus `smacle_pages.py` (the pages as text) and `smacle_kobold.py` (KoboldCpp), with nothing to install
   besides Python and Windows' OpenSSH client. The three files stay together. Shell commands sent to the instance quote
   every name with `shlex.quote`, and every command has a time limit.
3. **Reproduce a bug with a check before you fix it,** and run the check again after. The tests are in `tests/` (list and
   how to run them: `tests/README.md`; they need Python 3 and bash and simulate the instance). Run all of them before
   you send the change; GitHub runs them on every push.
4. **Say what is and is not known.** A change is described with three things kept apart: *verified on a real
   instance*, *tested with a simulated instance*, *read in the source and not run*. Say plainly what you did not check.
5. **Claims about other people's code** (Stability Matrix, ComfyUI, Vast.ai, Civitai) name the file, line and commit, and
   go in `docs/SOURCE_REFERENCES.md`; they are checked in the source, not recalled.
6. **A change to `smacle.py`, `smacle_pages.py` or `smacle_kobold.py`** gets a new version in the `VERSION` constant (SemVer) and an entry in
   `CHANGELOG.md` saying what was and was not tested. The git tag `<version>` (no "v") is made by the author on GitHub.
   A change to the documents or the tests only gets no new version.
7. **British English** in code and documents; texts in the screen are written for people who are not programmers.
8. **No personal names, addresses, instance numbers or account details** in code or documents.

## If you used an AI assistant

That is fine; this project does so itself. The same rules apply to what it wrote: you are the one who sends it, so
run the tests, read what changed, and say in the description which parts were checked and how.

## Licence

SMACLE is GNU Affero General Public License v3.0 (`LICENSE`). By sending a change you agree that it is shared under the
same licence.
