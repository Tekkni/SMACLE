"""Generate forgets (0.75.0): its own jobs are removed from ComfyUI's job history once ComfyUI has finished them and
the images are on this PC (ComfyUI keeps every job, prompt included, until it restarts), and a tick box keeps the
prompt out of the settings file. ComfyUI is a fake that records what it is asked; nothing goes to the internet."""
import time

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
calls = []
history = {}


def fake_comfy(path, payload=None, timeout=15, raw=False):
    calls.append((path, payload))
    if path.startswith("/history/"):
        pid = path.rsplit("/", 1)[-1]
        return {pid: history[pid]} if pid in history else {}
    if path == "/history" and payload and "delete" in payload:
        for pid in payload["delete"]:
            history.pop(pid, None)
    if path == "/prompt":
        return {"prompt_id": "q%d" % len(calls)}
    return {}


sm.comfy_request = fake_comfy
sm._ensure_ws = lambda: None


def deleted(pid, wait=2.0):
    """Whether Generate asked ComfyUI to delete pid from its history (the request runs in the background)."""
    end = time.time() + wait
    while time.time() < end:
        if any(p == "/history" and pl == {"delete": [pid]} for p, pl in calls):
            return True
        time.sleep(0.02)
    return False


def ours(pid):
    with sm._gen_lock:
        sm._gen["ours"].append(pid)
        sm._gen["seeds"][pid] = 1


def ws(kind, pid, **data):
    sm._on_ws_text({"type": kind, "data": dict(data, prompt_id=pid)})


# 1. a finished job: removed from ComfyUI's history, but only after its images were looked up there
ours("p1")
history["p1"] = {"outputs": {}, "prompt": [0, "p1", {"6": {"inputs": {"text": "a prompt"}}}]}
sm._collect("p1")                                   # the images are home (none here: straight to this PC)
check(not deleted("p1", 0.3), "a finished job stays in ComfyUI's history until ComfyUI says it has finished it")
ws("executing", "p1", node=None)                    # ComfyUI's last message: sent after it wrote the history entry
check(deleted("p1") and "p1" not in history, "then Generate removes it from ComfyUI's history")
order = [p for p, _pl in calls if p.startswith("/history")]
check("/history" in order and order.index("/history/p1") < order.index("/history"),
      "the history is read for the images before it is removed")

# 2. ComfyUI's last message before SMACLE has the images: removed only after the images
calls.clear()
ours("p2")
history["p2"] = {"outputs": {}}
with sm._gen_lock:
    sm._gen["done"].add("p2")                       # "execution_success" came first: fetching has started
ws("executing", "p2", node=None)
check(not deleted("p2", 0.3), "not removed while the images are still being fetched")
sm._collect("p2")
check(deleted("p2"), "removed once the images are home")

# 3. a job that failed
calls.clear()
ours("p3")
history["p3"] = {"outputs": {}}
ws("execution_error", "p3", exception_message="boom", node_type="KSampler")
ws("executing", "p3", node=None)
check(deleted("p3"), "a job that failed is removed from the history too")

# 4. a job that was stopped
calls.clear()
ours("p4")
history["p4"] = {"outputs": {}}
sm.ui_gen_stop()
ws("execution_interrupted", "p4")
ws("executing", "p4", node=None)
check(deleted("p4"), "a job that was stopped is removed from the history too")

# 4b. 1.1.4 (review item A4): Stop interrupts only Generate's own running job, never one from another program
real_fake, running = fake_comfy, []


def with_queue(path, payload=None, timeout=15, raw=False):
    answer = real_fake(path, payload, timeout, raw)
    return {"queue_running": [[n, pid, {}, {}, []] for n, pid in enumerate(running)], "queue_pending": []} \
        if path == "/queue" and payload is None else answer


def interrupts():
    return [pl for p, pl in calls if p == "/interrupt"]


sm.comfy_request = with_queue
calls.clear()
running[:] = ["inference-job"]
ours("w1")
sm.ui_gen_stop()
check(interrupts() == [] and ("/queue", {"delete": ["w1"]}) in calls and not sm._gen["ours"],
      "a job from Inference runs, Generate's waits: only the waiting one is taken away (%r)" % interrupts())
calls.clear()
sm.ui_gen_stop()
check(interrupts() == [], "Stop with nothing of Generate's own interrupts nothing (%r)" % interrupts())
calls.clear()
running[:] = ["inference-job", "w2"]
ours("w2")
sm.ui_gen_stop()
check(interrupts() == [{"prompt_id": "w2"}], "Generate's own running job is interrupted, by its number (%r)" % interrupts())
sm.comfy_request = real_fake

# 5. someone else's job (another program on the same ComfyUI) is left alone
calls.clear()
history["other"] = {"outputs": {}}
ws("executing", "other", node=None)
check(not deleted("other", 0.3) and "other" in history, "a job Generate did not send is left alone")

# 6. the tick box: the prompt is not kept in the settings file
job = dict(sm.GEN_DEFAULTS, model="m.safetensors", positive="my own words", negative="my own negative")
sm.ui_gen_start(dict(job, forget_prompt=False))
kept = sm.load_settings()["generate"]
check(kept["positive"] == "my own words", "without the tick the prompt is remembered for next time, as before")
sm.ui_gen_start(dict(job, forget_prompt=True, steps=31))
kept = sm.load_settings()["generate"]
check(kept["positive"] == sm.GEN_DEFAULTS["positive"] and kept["negative"] == sm.GEN_DEFAULTS["negative"]
      and kept["forget_prompt"] is True and kept["steps"] == 31,
      "with the tick the prompt is not saved (the default prompts instead); other settings are")
check("my own words" not in (HOME / ".smacle" / "settings.json").read_text(encoding="utf-8"),
      "the prompt is nowhere in the settings file")
sm.set_settings(generate=dict(kept, positive="typed earlier", forget_prompt=False))
sm.ui_gen_saveway({"ws_save": True, "keep_meta": True, "forget_prompt": True})
kept = sm.load_settings()["generate"]
check(kept["positive"] == sm.GEN_DEFAULTS["positive"] and kept["forget_prompt"] is True and kept["steps"] == 31,
      "ticking it removes a prompt saved earlier at once, and leaves the other settings")
check('id="forget_prompt"' in sm.GEN_PAGE and "forget_prompt: o.forget_prompt" in sm.GEN_PAGE
      and sm.GEN_DEFAULTS["forget_prompt"] is False,
      "the tick box is on the screen, off by default, and saved the moment it is clicked")
# 0.98.4 (the author, 13 December 2026, CLAUDE.md rule 7): "nothing left on the rented machine" is an aim, not a
# guarantee, so the screen and the log say SMACLE aims for it instead of stating it as a fact
import inspect as _inspect
_flat = lambda t: " ".join(t.split())
_gen, _src = _flat(sm.GEN_PAGE), _inspect.getsource(sm.ui_gen_generate) if hasattr(sm, "ui_gen_generate") else ""
_old = ["Straight to this PC.</b> Nothing is saved on the instance", "The image is only on this PC",
        "Nothing of it was saved on the rented machine", "(nothing is saved on the instance)"]
_new = ["Straight to this PC.</b> SMACLE aims to save nothing on the instance",
        "SMACLE aimed to leave nothing of it on the rented machine", "(SMACLE aims to save nothing on the instance)"]
check(not [o for o in _old if o in _gen] and all(n in _gen for n in _new),
      "Generate's screen says SMACLE aims to keep images off the instance, not that nothing is ever there: "
      "old %s, missing %s" % ([o for o in _old if o in _gen], [n for n in _new if n not in _gen]))
_all = _inspect.getsource(sm)
check("images straight to this PC, nothing saved on the instance" not in _all and "images straight to this PC (aim: nothing saved on the instance)" in _all,
      "the log line for a batch says the same as an aim")
finish()
