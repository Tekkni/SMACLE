"""Mechanical checks on the documents (9 December 2026). No network; smacle.py is loaded as a module.

What this test does NOT check, so a green result does not mean the documents are right:
- whether a "seen" / "not yet" statement is true or up to date (README, CLAUDE.md, the brief, the changelogs);
- whether a SOURCE_REFERENCES row says what its source says, or whether a line number in someone else's code is right;
- personal names, addresses, instance numbers or account details (rule 8), and the topics that must not be documented
  at all: a check that spelled them out would document them itself;
- names in backticks (many are Stability Matrix's, ComfyUI's or only proposed), wording, spelling, the number of checks.
Those stay with the read-through before each tag (CLAUDE.md, "Every change")."""
import re

from _helpers import ROOT, check, finish, fresh_home, load

fresh_home()
sm = load()

# CHANGELOG_SM.md (the stand-in's changelog, until 0.98.0) is checked as long as it is kept
DOCS = ["CLAUDE.md", "README.md", "GETTING_STARTED.md", "CHANGELOG.md", "CHANGELOG_SM.md", "DISCLAIMER.md",
        "docs/DEVELOPER_BRIEF.md", "docs/SOURCE_REFERENCES.md", "tests/README.md", "docs/STATE.md", "docs/IDEAS.md"]
text = {d: (ROOT / d).read_text(encoding="utf-8") for d in DOCS if (ROOT / d).is_file()}
# smacle.py and, since 0.98.3, the pages it uses (smacle_pages.py); since 1.0.0 smacle_kobold.py too
code = {f: (ROOT / f).read_text(encoding="utf-8") for f in ("smacle.py", "smacle_pages.py", "smacle_kobold.py")
        if (ROOT / f).is_file()}


def line_of(t, pos):
    return t[:pos].count("\n") + 1


def before_history(t):
    """The brief's History is kept word for word, so old versions and line numbers there are allowed."""
    i = t.find("\n## History")
    return t if i < 0 else t[:i]


# 1. Versions: smacle.py against the top of CHANGELOG.md and CLAUDE.md's state line ("SMACLE <version>" at the start
# of a line; since 0.98.0 without the stand-in's version) ------------------------------------------------------------
top = re.search(r"^## ([\d.]+) ", text["CHANGELOG.md"], re.M).group(1)
state = re.search(r"^SMACLE (\d+\.\d+\.\d+)\b", text["CLAUDE.md"], re.M)
old_state = ["%s:%d SMACLE %s" % (d, line_of(t, m.start()), m.group(1))
             for d, t in text.items() if not d.startswith("CHANGELOG")
             for m in re.finditer(r"State: SMACLE ([\d.]+)", before_history(t)) if m.group(1) != sm.VERSION]
check(top == sm.VERSION and state and state.group(1) == sm.VERSION and not old_state,
      "versions agree: smacle.py %s / CHANGELOG.md %s / CLAUDE.md %s%s"
      % (sm.VERSION, top, state.group(1) if state else "state line not found",
         ("; old: " + ", ".join(old_state)) if old_state else ""))

# 2. SOURCE_REFERENCES: every row number once, and every number cited somewhere exists ------------------------------
rows = re.findall(r"^\| *([A-Z]?\d+) *\|", text["docs/SOURCE_REFERENCES.md"], re.M)
dups = sorted({r for r in rows if rows.count(r) > 1})
cite = re.compile(r"SOURCE_REFERENCES(?:\.md)?\s+((?:[A-Z]?\d+(?:\s*-\s*\d+)?)(?:\s*(?:,|and)\s*(?:[CVRS]\d+|\d+)"
                  r"(?:\s*-\s*\d+)?)*)")
missing = []
for d, t in list(text.items()) + list(code.items()):
    for m in cite.finditer(t):
        for part in re.split(r"\s*(?:,|and)\s*", m.group(1)):
            a = re.match(r"([A-Z]?)(\d+)(?:\s*-\s*(\d+))?$", part.strip())
            for n in range(int(a.group(2)), int(a.group(3) or a.group(2)) + 1) if a else ():
                if a.group(1) + str(n) not in rows:
                    missing.append("%s:%d %s%d" % (d, line_of(t, m.start()), a.group(1), n))
check(not dups and not missing, "SOURCE_REFERENCES: %d rows, each number once, every cited number exists%s"
      % (len(rows), "; " + ", ".join(dups + missing) if dups or missing else ""))

# 3. The brief's B items: numbered 1..n once each, and no reference to a B item that does not exist ------------------
brief = text["docs/DEVELOPER_BRIEF.md"]
start = brief.index("**B. Needs Stability Matrix first**")
items = [int(n) for n in re.findall(r"^(\d+)\. ", brief[start:brief.index("\n## ", start)], re.M)]
beyond = ["%s:%d B%s" % (d, line_of(t, m.start()), m.group(1))
          for d, t in text.items() for m in re.finditer(r"\bB(\d+)\b", t) if int(m.group(1)) > len(items)]
check(items == list(range(1, len(items) + 1)) and not beyond,
      "the brief's B items are 1 to %d, each once, and nothing refers to a higher one%s"
      % (len(items), "; " + ", ".join(beyond) if beyond else "" if items == list(range(1, len(items) + 1))
         else "; found %s" % items))

# 4. No Windows path with a real user name, no long hex string other than a git commit (40 characters) or a pinned
# SHA256 constant in the code
ALLOWED_USERS = {"First", "you", "<you>", "<user>", "%USERNAME%"}
found = []
for f, t in list(text.items()) + list(code.items()):
    for m in re.finditer(r"[A-Za-z]:\\\\?(?:Users|Documents and Settings)\\\\?([^\\\s`'\"<>)]+)", t, re.I):
        if m.group(1) not in ALLOWED_USERS:
            found.append("%s:%d %s" % (f, line_of(t, m.start()), m.group(0)))
    for m in re.finditer(r"\b[0-9a-fA-F]{32,}\b", t):
        # 1.0.0: a pinned download's SHA256 is allowed as the value of a code constant named ..._SHA256
        pinned = f in code and len(m.group(0)) == 64 and re.search(r"_SHA256 = \"$", t[max(0, m.start() - 40):m.start()])
        if len(m.group(0)) != 40 and not pinned:
            found.append("%s:%d a hex string of %d characters" % (f, line_of(t, m.start()), len(m.group(0))))
check(not found, "no Windows path with a user name and no long hex string except git commits%s"
      % ("; " + ", ".join(found) if found else ""))

# 5. No line numbers into SMACLE's own code outside the changelogs and the History (they drift with every change) ----
own = ["%s:%d %s" % (d, line_of(before_history(t), m.start()), m.group(0))
       for d, t in text.items() if not d.startswith("CHANGELOG")
       for m in re.finditer(r"`?smacle(?:_sm|_sm_main)?\.py`? \d{3,}", before_history(t))]
check(not own, "no line numbers into SMACLE's own code outside the changelogs and the History%s"
      % ("; " + ", ".join(own) if own else ""))

finish()
