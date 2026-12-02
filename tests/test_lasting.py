"""Lasting SSH connections (0.68.0, planned work A): short commands share at most two connections per instance
instead of a new login each. A fake `ssh` stands in: it runs a local bash, the way the instance's shell would."""
import os
import threading
import time

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
fake_bin = HOME / "bin"
fake_bin.mkdir()
spawns = HOME / "spawns.txt"
ssh = fake_bin / "ssh"
ssh.write_text('#!/bin/bash\necho x >> "%s"\nfor last; do :; done\n'
               'if [ "${SSH_MODE:-}" = refuse ]; then exec 1>&-; sleep 0.3; echo "root@1.2.3.4: Permission denied (publickey)." >&2; exit 255; fi\n'
               'if [ "$last" = "exec bash --noprofile --norc" ]; then exec bash --noprofile --norc; fi\n'
               'exec bash -c "$last"\n' % spawns)
ssh.chmod(0o755)
os.environ["PATH"] = str(fake_bin) + os.pathsep + os.environ["PATH"]
sm = load()
sm.ssh_target = lambda iid: ([], "root@instance")
count = lambda: len(spawns.read_text().split()) if spawns.exists() else 0

r1 = sm.run_remote("1", "printf a")
r2 = sm.run_remote("1", "echo hello; echo oops >&2")
r3 = sm.run_remote("1", "printf 'x\\n'; exit 3")
r4 = sm.run_remote("1", "echo still here")
check(r1 == (0, "a") and r2 == (0, "hello\noops\n") and r3 == (3, "x\n") and r4 == (0, "still here\n") and count() == 1,
      "four commands, one login: exact output, error output included, exit codes, and `exit` ends only the command "
      "(%r %r %r %r, %d login)" % (r1, r2, r3, r4, count()))

r = sm.run_remote("1", "(sleep 0.3; echo STRAY) & echo first")
time.sleep(0.6)
r5 = sm.run_remote("1", "echo second")
check(r == (0, "first\n") and r5 == (0, "second\n"), "late output of a background job does not end up in the next answer")

before = count()
started = time.time()
r6 = sm.run_remote("1", "sleep 5; echo late", timeout=1)
r7 = sm.run_remote("1", "echo after")
check(r6[0] == 124 and time.time() - started < 4 and r7 == (0, "after\n") and count() == before + 1,
      "a command over its time limit gives 124, and the next one logs in afresh")

before = count()
results, threads = [], [threading.Thread(target=lambda: results.append(sm.run_remote("2", "sleep 0.5; echo ok")))
                        for _ in range(4)]
started = time.time()
[t.start() for t in threads]
[t.join() for t in threads]
check(results == [(0, "ok\n")] * 4 and count() - before <= 2 and time.time() - started < 3,
      "four at the same moment: at most two connections for one instance (%d logins, %.1f s)"
      % (count() - before, time.time() - started))

before = count()
r8 = sm.run_remote("1", "echo long", timeout=600)
check(r8 == (0, "long\n") and count() == before + 1, "a command that may take long gets its own connection")

sm.close_lasting()
os.environ["SSH_MODE"] = "refuse"
r9 = sm.run_remote("3", "echo hi")
del os.environ["SSH_MODE"]
check(r9[0] == 255 and "Permission denied" in r9[1] and not sm.ssh_no_answer(*r9),
      "a refused key at login comes back as ssh said it, so the key hint still works: %r" % (r9,))

sm.run_remote("1", "true")
conns = list(sm._lasting.get("1", []))
sm.close_lasting("1")
check(conns and all(not c.alive() for c in conns) and "1" not in sm._lasting,
      "stopping or deleting an instance closes its lasting connections")
check('"exec bash --noprofile --norc"' in open(sm.__file__).read() and "base64 -d" in open(sm.__file__).read(),
      "the command travels base64-encoded, so no quoting in it can break the shell")
r10 = sm.run_remote("1", "cat > %s/heredoc.txt <<'EOF'\nline one\nlast line\nEOF\ncat %s/heredoc.txt; echo \"ünïcödé\"" % (HOME, HOME))
r11 = sm.run_remote("1", "seq 1 20000 | tail -n 1")
check(r10 == (0, "line one\nlast line\nünïcödé\n") and r11 == (0, "20000\n"),
      "a command with a here-document and non-ASCII text, and one with a lot of output: %r" % (r10,))

# 0.81.1 (an outside review, 2 December 2026): an ssh process SMACLE ends is also waited for, so it does not linger as
# a zombie on Linux and macOS (or as an open handle on Windows). Stand-ins for ssh: small Python processes.
import subprocess
import sys
sleeper = [sys.executable, "-c", "import time; time.sleep(30)"]
p1 = subprocess.Popen(sleeper)
sm._tunnel.update(proc=p1, instance="9", ready=True)
sm.ui_close_tunnel()
check(p1.returncode is not None, "Close tunnel: the ssh process is ended and waited for (exit code %r)" % p1.returncode)
stubborn = subprocess.Popen([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                             "print('ready', flush=True); time.sleep(30)"], stdout=subprocess.PIPE)
stubborn.stdout.readline()                                     # its handler is in place
started = time.time()
sm._tunnel.update(proc=stubborn, instance="9", ready=True)
sm.ui_close_tunnel()
check(stubborn.returncode is not None and time.time() - started < 6,
      "one that ignores the request to stop is killed after a short wait (%.1f s, exit code %r)"
      % (time.time() - started, stubborn.returncode))
lasting = sm._Lasting("9")
lasting.proc = held = subprocess.Popen(sleeper, stdin=subprocess.PIPE)
lasting.close()
check(held.returncode is not None and lasting.proc is None,
      "a lasting connection that is closed is waited for too (exit code %r)" % held.returncode)
finish()
