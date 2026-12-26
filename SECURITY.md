# Security policy

SMACLE handles things that must stay private: your Vast.ai API key, your Civitai and Hugging Face tokens and your
SSH key. A report that something leaks or could leak, even a little, is very welcome.

## Which versions

Only the latest release (the newest tag on the repository's Releases page) is looked after. SMACLE is at 0.x, so there
is no older line that gets fixes of its own.

## How to report

**Privately**, not in a public Issue: on the repository's page open the **Security** tab and choose
**Report a vulnerability**. Only the maintainers can read what you send there.

Please include which SMACLE version you ran (it is under the title on the main screen), what you did, what you
expected and what happened. A short description is enough; you do not have to write an exploit.

**Never put a real API key, token, private key or prompt in a report, and never in a public Issue.** If you have
pasted one somewhere public by mistake, revoke it first (on Vast.ai, Civitai or Hugging Face) and then tell us.

This is a hobby project and there is no fixed reply time; a report is read, taken seriously, and answered as soon as
the author can.

## What counts

- A key or token written to the log, a file other than the one meant for it, a command line, or a screen.
- A token sent to a host it does not belong to (including after a redirect to a storage host).
- Anything that makes ComfyUI or KoboldCpp on the instance, or SMACLE's own screen, reachable from outside: all are meant
  to listen on 127.0.0.1 only, with all traffic through an SSH tunnel (KoboldCpp is started with `--host 127.0.0.1`, never
  with its own remote tunnel).
- A way to run a command on the instance or on your PC that you did not ask for, for example through a file name,
  a link or an imported list.
- A prompt that ends up in the log, the notes or an export (other than the text of a post about an image with "Include the prompt" ticked).

## What is known and designed on purpose

How SMACLE is meant to be safe, and what the two security read-throughs found, is in `docs/DEVELOPER_BRIEF.md`
("Security"). The rules that do not bend are at the top of `CLAUDE.md`. The automatic checks for them are in
`tests/test_security.py`.
