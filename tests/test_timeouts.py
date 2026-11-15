"""SSH calls that never answer must not block SMACLE (0.49.1). A fake `ssh` that sleeps stands in for a hanging
connection to the instance."""
import inspect
import os
import stat
import time

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
fake_bin = HOME / "bin"
fake_bin.mkdir()
ssh = fake_bin / "ssh"
ssh.write_text("#!/bin/sh\nexec sleep 30\n")
ssh.chmod(ssh.stat().st_mode | stat.S_IEXEC)
os.environ["PATH"] = str(fake_bin) + os.pathsep + os.environ["PATH"]
sm = load()
sm.ssh_target = lambda iid: ([], "root@instance")

check(inspect.signature(sm.run_remote).parameters["timeout"].default == sm.REMOTE_TIMEOUT,
      "run_remote has a time limit by default (%s s)" % sm.REMOTE_TIMEOUT)
start = time.time()
code, out = sm.run_remote("1", "true", timeout=1)
check(code == 124 and time.time() - start < 10, "a hanging SSH call gives up: code %s after %.1f s" % (code, time.time() - start))

# Cancel while the instance does not answer: the button returns, the job stays marked to stop
sm.REMOTE_TIMEOUT = 1
real = sm.run_remote
sm.run_remote = lambda iid, cmd, timeout=1: real(iid, cmd, min(timeout or 1, 1))
sm._kinds["1"] = "vast"
sm.set_settings(models=[{"id": "w", "source": "web", "url": "https://e.example/w.safetensors", "category": "StableDiffusion",
                         "filename": "w.safetensors", "size": 1}])
sm._dl["jobs"]["w"] = {"id": "w", "instance": "1", "status": "downloading", "done": 0}
start = time.time()
msg = sm.ui_models_cancel({"id": "w"})
check(time.time() - start < 10 and sm._dl["jobs"]["w"].get("cancel") and "did not answer" in msg,
      "Cancel returns when the instance does not answer, and the job stays marked to stop")
check(sm.DL_POLL_SECONDS >= 10, "download progress is looked at every %s s, not every 3" % sm.DL_POLL_SECONDS)
finish()
