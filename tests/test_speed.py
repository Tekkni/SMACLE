"""A speed line in the log per finished image (0.91.0, the author: "nowhere is it kept which instance was fastest").
ComfyUI is a fake, the clock is made up; nothing goes to the internet."""
import builtins
import time as real_time
import types

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()


def fake_comfy(path, payload=None, timeout=15, raw=False):
    if path == "/prompt":
        return {"prompt_id": "s%d" % (len(sent) + 1)}
    if path == "/system_stats":
        return {"devices": [{"name": "cuda:0 NVIDIA RTX PRO 4000 Blackwell : cudaMallocAsync", "vram_total": 1, "vram_free": 1}]}
    return {}


sent = []
sm.comfy_request = fake_comfy
sm._ensure_ws = lambda: None
sm._collect = lambda pid: None
clock = [1000.0]
sm.time = types.SimpleNamespace(time=lambda: clock[0], sleep=real_time.sleep, strftime=real_time.strftime,
                                localtime=real_time.localtime, monotonic=real_time.monotonic)
sm._gpu["attention"] = "sage"
said = []
builtins_print = builtins.print
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))

O = dict(sm.GEN_DEFAULTS, model="anima-base-v1.0.safetensors", positive="a secret prompt text", negative="blurry",
         text_encoder="qwen_3_06b_base.safetensors", te_type="cosmos", sampler="er_sde", scheduler="simple",
         steps=30, width=832, height=1216)
try:
    pid = sm._queue_job(O, 1, 1)
    sent.append(pid)

    def ws(kind, **data):
        sm._on_ws_text({"type": kind, "data": dict(data, prompt_id=pid)})

    clock[0] = 1004.0                   # loading the model: 4 s before the first step
    for step in range(1, 31):           # 30 steps in 12 s: 2.5 it/s
        ws("progress", value=step, max=30)
        clock[0] += 0.4
    clock[0] = 1017.0
    ws("execution_success")
    end = real_time.time() + 2
    while real_time.time() < end and not any("speed:" in s for s in said):
        real_time.sleep(0.02)
finally:
    builtins.print = builtins_print
line = next((s for s in said if "speed:" in s), "")
check("30 steps at 2.50 it/s;" in line,
      "the log names the steps and how fast they went (%r)" % line)
check("RTX PRO 4000 Blackwell" in line and "832x1216" in line and "er_sde/simple" in line and "attention sage" in line
      and "anima-base-v1.0.safetensors" in line and "qwen_3_06b_base" in line and "13.0 s in all" in line,
      "with the GPU, size, sampler, attention, models and the whole time")
check("a secret prompt text" not in " ".join(said), "never the prompt (rule 5)")
check(not sm._gen.get("spec"), "nothing kept about the job once its line is written")

# hires fix: a second sampling pass of the same job gets its own speed
said.clear()
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    pid = sm._queue_job(dict(O, hires_passes=1), 2, 2)
    sent.append(pid)
    for step in range(1, 31):
        sm._on_ws_text({"type": "progress", "data": {"value": step, "max": 30, "prompt_id": pid}})
        clock[0] += 0.4
    for step in range(1, 16):           # 14 timed steps in 11.2 s: 1.25 it/s
        sm._on_ws_text({"type": "progress", "data": {"value": step, "max": 15, "prompt_id": pid}})
        clock[0] += 0.8
    sm._on_ws_text({"type": "execution_success", "data": {"prompt_id": pid}})
    end = real_time.time() + 2
    while real_time.time() < end and not any("speed:" in s for s in said):
        real_time.sleep(0.02)
finally:
    builtins.print = builtins_print
line = next((s for s in said if "speed:" in s), "")
check("30 steps at 2.50 it/s, hires pass 1: 15 steps at 1.25 it/s" in line, "each sampling pass its own speed (%r)" % line)

# a short progress after sampling (seen on a real instance, 6 Dec: "last image 0.8 s" for 35 steps): "last image" and
# the estimate go by the whole job, and the speed line shows no extra pass
said.clear()
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    pid = sm._queue_job(O, 3, 3)
    sent.append(pid)
    for step in range(1, 31):
        sm._on_ws_text({"type": "progress", "data": {"value": step, "max": 30, "prompt_id": pid}})
        clock[0] += 0.4
    sm._on_ws_text({"type": "progress", "data": {"value": 1, "max": 1, "prompt_id": pid}})
    clock[0] += 0.8
    sm._on_ws_text({"type": "execution_success", "data": {"prompt_id": pid}})
    end = real_time.time() + 2
    while real_time.time() < end and not any("speed:" in s for s in said):
        real_time.sleep(0.02)
finally:
    builtins.print = builtins_print
line = next((s for s in said if "speed:" in s), "")
check(sm._gen["last_duration"] >= 12, "\"last image\" is the whole job, not the last short step (%r s)" % sm._gen["last_duration"])
check("30 steps at 2.50 it/s;" in line and "hires" not in line, "no extra pass in the speed line (%r)" % line)

# What else the speed line says (the author, 10 Dec 2026: evidence in terminal.txt instead of a screenshot): the
# encoder type, the VAE, how many LoRAs were chosen, the upscale model, Scale and the hires passes. Nothing taken from
# the prompt, not even a count (the author: nothing near rule 5).
def one_line(o, seed):
    said.clear()
    builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
    try:
        pid = sm._queue_job(o, seed, seed)
        sent.append(pid)
        for step in range(1, 31):
            sm._on_ws_text({"type": "progress", "data": {"value": step, "max": 30, "prompt_id": pid}})
            clock[0] += 0.4
        sm._on_ws_text({"type": "execution_success", "data": {"prompt_id": pid}})
        end = real_time.time() + 2
        while real_time.time() < end and not any("speed:" in s for s in said):
            real_time.sleep(0.02)
    finally:
        builtins.print = builtins_print
    return next((s for s in said if "speed:" in s), "")


FULL = dict(O, te_type="moss", vae="flux2-vae.safetensors", upscaler="4x_foolhardy_Remacri.pth", scale=1.5,
            loras=[{"name": "a.safetensors", "weight": 0.8}, {"name": "b.safetensors", "weight": 1.0}],
            hires_passes=1, hires=[{"upscaler": "", "factor": 1.5, "denoise": 0.35, "steps": "", "cfg": ""}])
full = one_line(FULL, 4)
check("encoder type moss" in full and "VAE flux2-vae.safetensors" in full and "2 LoRAs" in full
      and "upscaled with 4x_foolhardy_Remacri.pth" in full and "scale x1.5" in full
      and "hires 1 pass" in full and "x1.5" in full and "denoise 0.35" in full
      and "a.safetensors" not in full and "0.8" not in full and "embedding" not in full,
      "the speed line names encoder type, VAE, how many LoRAs (no names or weights), upscaler, Scale and hires (%r)" % full)
other = one_line(dict(FULL, positive="something else entirely, embedding:x", negative="other words"), 6)
check(other == full, "the speed line is the same whatever the prompt says (%r)" % other)


class NoPrompt(dict):
    """Options whose prompts may not be read: any look at them is a failure."""
    def __getitem__(self, key):
        if key in ("positive", "negative"):
            raise AssertionError("the prompt was read")
        return dict.__getitem__(self, key)

    def get(self, key, default=None):
        if key in ("positive", "negative"):
            raise AssertionError("the prompt was read")
        return dict.get(self, key, default)

    def __iter__(self):
        raise AssertionError("all options were walked through")

    def items(self):
        raise AssertionError("all options were walked through")

    def values(self):
        raise AssertionError("all options were walked through")


said.clear()
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    spec = sm._speed_spec(NoPrompt(FULL))
    sm._speed_line([(30, 29, 11.6)], 12.0, spec)
    ok = True
except AssertionError as err:
    ok = str(err)
finally:
    builtins.print = builtins_print
check(ok is True and any("speed:" in s and "encoder type moss" in s for s in said),
      "the speed line's path never reads the prompt: options that fail on any look at it go through (%s)" % ok)
bare = one_line(dict(O, te_type="", text_encoder="", vae="", upscaler="", scale=1, loras=[]), 5)
check("the checkpoint's own VAE" in bare and "LoRA" not in bare and "upscaled" not in bare
      and "scale" not in bare and "hires" not in bare and "encoder type" not in bare and bare.endswith("."),
      "without VAE, LoRAs, upscaler, Scale or hires the line stays short and tidy (%r)" % bare)
# 0.98.1 (outside review): the size in the speed line is the size really made, gen_size() (a multiple of 16), not the
# typed size times Scale
_sizes = [sm._speed_spec({"width": 832, "height": 1216, "scale": sc})["size"] for sc in (1.15, 1.1, 1)]
_made = ["%dx%d" % sm.gen_size({"width": 832, "height": 1216, "scale": sc}) for sc in (1.15, 1.1, 1)]
check(_sizes == _made == ["960x1392", "912x1344", "832x1216"],
      "the speed line names the size really made: %s (made: %s)" % (_sizes, _made))
finish()
