"""Custom checkpoint settings in SMACLE Generate (the author, 13 December 2026): sampler, scheduler, steps, CFG, CLIP
skip and size kept per model type (base model) and per model (its fingerprint where SMACLE knows it, else its file
name), on the user's click only, and filled in again only on a click on Apply: a change of model changes no field.
Scale and the prompts only with their own tick; the prompts never while "Forget my prompts" is on (rule 5). The page's
real functions run in node with a small fake page; nothing goes to the internet, no instance."""
import contextlib
import io
import json
import shutil
import subprocess
import tempfile

from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
G = sm.GEN_PAGE

# 1. Storage: a key of its own in the settings file, written through set_settings / changing_settings
presets = getattr(sm, "checkpoint_presets", lambda: None)
check(presets() == {"types": {}, "models": {}} and "checkpoint_presets" not in sm.load_settings(),
      "without the key in the settings file there is simply nothing saved yet: %r" % (presets(),))
save = getattr(sm, "ui_preset_save", None)
forget = getattr(sm, "ui_preset_forget", None)
VALUES = {"sampler": "dpmpp_2m", "scheduler": "karras", "steps": "30", "cfg": "6", "clip_skip": 2, "width": "832",
          "height": "1216", "scale": 1.5, "positive": "PRIVATE-PROMPT a cat", "negative": "PRIVATE-NEG blurry",
          "text_encoder": "te.safetensors", "vae": "v.safetensors", "loras": [{"name": "x"}], "hires_passes": 2}
said = io.StringIO()
if save and forget:
    with contextlib.redirect_stdout(said):
        save({"scope": "type", "key": "Illustrious", "label": "il.safetensors", "values": VALUES})
        save({"scope": "model", "key": "name:il.safetensors", "label": "il.safetensors", "values": VALUES,
              "with_scale": True, "with_prompts": True})
    kept = sm.load_settings().get("checkpoint_presets", {})
    t = kept.get("types", {}).get("Illustrious", {}).get("values", {})
    m = kept.get("models", {}).get("name:il.safetensors", {})
    check(sorted(t) == sorted(sm.PRESET_KEYS) and t["steps"] == "30" and t["clip_skip"] == 2,
          "for a model type only the fixed fields are kept (sampler to height), not Scale, prompts, encoder, VAE, LoRAs "
          "or hires: %r" % sorted(t))
    check(sorted(m.get("values", {})) == sorted(sm.PRESET_KEYS + ("scale", "positive", "negative"))
          and m["values"]["positive"] == "PRIVATE-PROMPT a cat" and m.get("label") == "il.safetensors",
          "for a model with both ticks: Scale and the prompts too, and the file name as its label")
    with contextlib.redirect_stdout(said):
        save({"scope": "type", "key": "Illustrious", "label": "other.safetensors", "values": dict(VALUES, steps="40")})
    check(sm.checkpoint_presets()["types"]["Illustrious"]["values"]["steps"] == "40",
          "saving again for the same type replaces what was kept")
    with contextlib.redirect_stdout(said):
        forget({"scope": "type", "key": "Illustrious"})
    left = sm.checkpoint_presets()
    check("Illustrious" not in left["types"] and "name:il.safetensors" in left["models"],
          "Forget takes away only that one: %r" % sorted(left["models"]))
    sm.set_settings(generate=dict(sm.GEN_DEFAULTS, forget_prompt=True))
    with contextlib.redirect_stdout(said):
        save({"scope": "model", "key": "name:b.safetensors", "label": "b.safetensors", "values": VALUES,
              "with_prompts": True})
    b = sm.checkpoint_presets()["models"]["name:b.safetensors"]["values"]
    check("positive" not in b and "negative" not in b,
          "with 'Forget my prompts' on, the prompts are never kept, even with the tick: %r" % sorted(b))
    sm.set_settings(generate=dict(sm.GEN_DEFAULTS, forget_prompt=False))
    with contextlib.redirect_stdout(said):
        save({"scope": "model", "key": "name:c.safetensors", "label": "c.safetensors", "values": VALUES,
              "forget_prompt": True, "with_prompts": True})
    check("positive" not in sm.checkpoint_presets()["models"]["name:c.safetensors"]["values"],
          "the same when the screen's own 'Forget my prompts' tick is on")
    bad = []
    for body in ({"scope": "everything", "key": "x", "values": VALUES}, {"scope": "model", "key": "c.safetensors", "values": VALUES},
                 {"scope": "type", "key": "", "values": VALUES}, {"scope": "model", "key": "name:x", "values": "no"}):
        try:
            with contextlib.redirect_stdout(said):
                save(body)
            bad.append(body["key"])
        except sm.UiError:
            pass
    check(not bad, "an unknown scope, a model key that is not fp: or name:, an empty type and values that are not a "
          "dict are refused: %r" % bad)
    check("PRIVATE" not in said.getvalue() and "PRIVATE" not in (sm.LOG_FILE.read_text() if sm.LOG_FILE.is_file() else ""),
          "no prompt text in what SMACLE prints or logs (rule 5)")
    sm.set_settings(checkpoint_presets={"types": {}, "models": {}})
else:
    check(False, "ui_preset_save and ui_preset_forget exist")

# 2. Which model is "the same model": its fingerprint where SMACLE knows it, else its file name
key = getattr(sm, "checkpoint_key", None)
if key:
    sm._remember_fingerprint("5", sm.MODELS_ROOT + "/checkpoints/known.safetensors", "ab" * 32, 1)
    sm.set_settings(models=[{"id": "m1", "filename": "listed.safetensors", "category": "StableDiffusion",
                             "sha256": "CD" * 32, "name": "L"}])
    got = [key("known.safetensors", "5"), key("listed.safetensors", "5"), key("other.safetensors", "5"),
           key("known.safetensors", "6")]
    check(got == ["fp:" + "ab" * 32, "fp:" + "cd" * 32, "name:other.safetensors", "name:known.safetensors"],
          "fingerprint from this instance's record, else the model list's SHA256, else the file name: %r" % got)
    sm.set_settings(models=[])
else:
    check(False, "checkpoint_key exists")
check("checkpoint_keys" in sm.inspect.getsource(sm.ui_gen_options) if hasattr(sm, "inspect") else
      "checkpoint_keys" in open(sm.__file__, encoding="utf-8").read(),
      "the page gets each checkpoint's key, and the saved settings, with its other options")
check('"preset-save"' in open(sm.__file__, encoding="utf-8").read() and "preset-forget" in sm.UI_ACTIONS
      and "preset-save" in sm.UI_ACTIONS, "two actions: save and forget")

# 3. The card on the page, between LoRAs and Sampler
i_l, i_c, i_s = G.find("<h2>LoRAs</h2>"), G.find("<h2>Custom checkpoint settings</h2>"), G.find("<h2>Sampler</h2>")
check(0 < i_l < i_c < i_s and 'id="cp_scale"' in G and 'id="cp_prompts"' in G
      and "Save for this model type" in G and "Save for this model" in G,
      "a card 'Custom checkpoint settings' between LoRAs and Sampler, with the two ticks and the two Save buttons")


# 4. The page's own functions in node: a change of model changes nothing; Apply fills only what was saved
def js_function(src, name):
    i = src.index("function " + name + "(")
    depth, j = 0, src.index("{", i)
    for k in range(j, len(src)):
        depth += {"{": 1, "}": -1}.get(src[k], 0)
        if depth == 0:
            return src[i:k + 1]


node = shutil.which("node")
names = ["cpTarget", "cpRender", "cpApply"] + (["cpModel"] if "function cpModel(" in G else [])
if not node:
    print("     (skipped: node is not installed here, so the card's functions were not run)")
elif not all(("function " + n + "(") in G for n in names):
    check(False, "the page has %s" % ", ".join(names))
else:
    const = G[G.index("const CP_NAMES"):]
    code = const[:const.index("};") + 2] + "\n" + "\n".join(js_function(G, n) for n in names)
    harness = r"""
const SRC = %s, FIELDS = %s;
function env(presets, base, mkey) {
  const ids = {model: "il.safetensors", sampler: "euler", scheduler: "normal", steps: "25", cfg: "5.5", clip_skip: "2",
               width: "1024", height: "1024", scale: "1", positive: "my own", negative: "my neg"};
  const el = {}, events = [];
  for (const k of Object.keys(ids)) el[k] = {value: ids[k], tagName: ["sampler", "scheduler", "clip_skip"].includes(k) ? "SELECT" : "INPUT",
    options: [{value: "euler"}, {value: "dpmpp_2m"}, {value: "normal"}, {value: "karras"}, {value: "1"}, {value: "2"}],
    dispatchEvent(e) { events.push(k + ":" + e.type); }};
  for (const k of ["cp-line", "cp-apply", "cp-msg"]) el[k] = {innerHTML: ""};
  for (const k of ["cp-save-type", "cp_prompts", "cp_scale", "forget_prompt"]) el[k] = {disabled: false, checked: false, title: ""};
  const opts = {known: base ? {"il.safetensors": {base}} : {}, checkpoint_keys: {"il.safetensors": mkey},
                checkpoint_presets: presets, preset_keys: FIELDS};
  let remembered = 0, qp = 0;
  const document = {getElementById: id => el[id]};
  const f = new Function("document", "opts", "rememberFields", "baseKey", "esc", "scaleText", "qpMaybe", "modelInfo", "Event",
    SRC + "\nreturn {cpTarget, cpRender, cpApply};");
  const api = f(document, opts, () => remembered++, b => b, s => String(s), () => {}, () => qp++, () => qp++,
                function (t) { this.type = t; });
  return {el, api, events, get remembered() { return remembered; }, get qp() { return qp; },
          vals() { return Object.fromEntries(Object.keys(ids).map(k => [k, el[k].value])); }};
}
const T = {values: {sampler: "dpmpp_2m", scheduler: "karras", steps: "30", cfg: "6", clip_skip: 1, width: "832", height: "1216"}};
const M = {values: Object.assign({}, T.values, {steps: "40", scale: 1.5, positive: "saved prompt", negative: "saved neg"}), label: "il.safetensors"};
const out = {};
function run(n, fn) { try { out[n] = fn(); } catch (e) { out[n] = "error: " + e.message; } }
run("switch", () => { const e = env({types: {Illustrious: T}, models: {"fp:aa": M}}, "Illustrious", "fp:aa"); const before = e.vals();
  e.api.cpRender(); return [JSON.stringify(before) === JSON.stringify(e.vals()), e.el["cp-line"].innerHTML, e.el["cp-apply"].innerHTML, e.remembered]; });
run("type", () => { const e = env({types: {Illustrious: T}, models: {}}, "Illustrious", "fp:aa"); e.api.cpRender(); e.api.cpApply("type");
  return [e.vals(), e.remembered, e.qp, e.el["cp-msg"].innerHTML]; });
run("model", () => { const e = env({types: {Illustrious: T}, models: {"fp:aa": M}}, "Illustrious", "fp:aa"); e.api.cpRender(); e.api.cpApply("model");
  return [e.vals(), e.el["cp-msg"].innerHTML, e.qp]; });
run("noprompts", () => { const e = env({types: {}, models: {"name:il.safetensors": T}}, null, "name:il.safetensors"); e.api.cpRender(); e.api.cpApply("model");
  return [e.vals(), e.el["cp-save-type"].disabled]; });
run("unknown", () => { const e = env({types: {Illustrious: T}, models: {}}, null, "name:il.safetensors"); e.api.cpRender();
  return [e.el["cp-line"].innerHTML, e.el["cp-apply"].innerHTML, e.el["cp-save-type"].disabled]; });
run("forget_on", () => { const e = env({types: {}, models: {}}, "Illustrious", "fp:aa"); e.el.forget_prompt.checked = true; e.api.cpRender();
  return [e.el.cp_prompts.disabled, e.el.cp_prompts.title]; });
run("forget_lines", () => { const on = env({types: {}, models: {}}, "Illustrious", "fp:aa"); on.el.forget_prompt.checked = true;
  on.api.cpRender(); const off = env({types: {}, models: {}}, "Illustrious", "fp:aa"); off.api.cpRender();
  return [on.el["cp-line"].innerHTML, off.el["cp-line"].innerHTML]; });
console.log(JSON.stringify(out));
""" % (json.dumps(code), json.dumps(list(getattr(sm, "PRESET_KEYS", ()))))
    f = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
    f.write(harness)
    f.close()
    r = subprocess.run([node, f.name], capture_output=True, text=True, timeout=60)
    res = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-400:]}
    sw = res.get("switch") or [False, "", "", -1]
    check(sw[0] is True and sw[3] == 0 and "found" in sw[1] and sw[2].index("cpApply('model')") < sw[2].index("cpApply('type')"),
          "a change of model changes no field: the card only says saved settings were found, with Apply for the model "
          "first and for its type second: %r" % (sw if sw[0] is not True else sw[1:3],))
    ty = res.get("type") if isinstance(res.get("type"), list) else [{}, 0, 1, str(res.get("type"))]
    check(ty[0].get("sampler") == "dpmpp_2m" and ty[0].get("steps") == "30" and ty[0].get("width") == "832"
          and ty[0].get("clip_skip") == "1" and ty[0].get("scale") == "1" and ty[0].get("positive") == "my own"
          and ty[1] == 1 and ty[2] == 0 and "steps 25" in ty[3] and "30" in ty[3],
          "Apply for the type fills only the saved fields, keeps Scale and the prompts, remembers the fields once, says "
          "what changed, and does not start the quality-prompt fill: %r" % (ty,))
    mo = res.get("model") if isinstance(res.get("model"), list) else [{}, str(res.get("model")), 1]
    check(mo[0].get("steps") == "40" and mo[0].get("scale") == "1.5" and mo[0].get("positive") == "saved prompt"
          and "saved prompt" not in mo[1] and mo[2] == 0,
          "Apply for the model uses its own values (it wins over the type), with Scale and the prompts that were saved with "
          "it; the message names the prompt but never shows its text: %r" % (mo,))
    np_ = res.get("noprompts") if isinstance(res.get("noprompts"), list) else [{}, str(res.get("noprompts"))]
    check(np_[0].get("positive") == "my own" and np_[0].get("scale") == "1" and np_[1] is True,
          "saved without the ticks: Scale and the prompts stay; with an unknown base only the model can be saved: %r" % (np_,))
    un = res.get("unknown") or ["", "x", False]
    check("unknown" in un[0].lower() and un[1] == "" and un[2] is True,
          "an unknown base model: no type settings offered, the type Save is off: %r" % (un,))
    fo = res.get("forget_on") or [False, ""]
    check(fo[0] is True and "Forget my prompts" in fo[1],
          "with 'Forget my prompts' on, the prompts tick is off, with the reason: %r" % (fo,))
    fl = res.get("forget_lines") if isinstance(res.get("forget_lines"), list) else ["", ""]
    SENT = "Your prompts are not saved while 'Forget my prompts' is ticked."
    check(("<b>" + SENT + "</b>") in fl[0] and SENT not in fl[1] and "<b>" not in fl[1].replace("<b>Illustrious</b>", ""),
          "with 'Forget my prompts' on, the card says in bold that the prompts are not saved; off, no such sentence: %r" % (fl,))

# 5. (the author, 13 December 2026) A model kept under "name:<file>" before its fingerprint was known stays findable
# once its key is "fp:<sha256>": the page looks under the fingerprint first, then under the name; saving under the
# fingerprint replaces the old name entry (also_forget, only that file's own "name:" key); Forget removes the one shown.
sm.set_settings(checkpoint_presets={"types": {"Illustrious": {"values": {"steps": "20"}}},
                                    "models": {"name:il.safetensors": {"values": {"steps": "30"}, "label": "il.safetensors"},
                                               "name:other.safetensors": {"values": {"steps": "31"}, "label": "other.safetensors"}}})
FP = "fp:" + "ab" * 32
refused = []
for extra in ({"also_forget": "fp:" + "cd" * 32}, {"also_forget": "name:other.safetensors"}, {"also_forget": "il.safetensors"},
              {"also_forget": "name:il.safetensors", "key": "name:il.safetensors"}):
    body = dict({"scope": "model", "key": FP, "label": "il.safetensors", "values": {"steps": "40"}}, **extra)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            sm.ui_preset_save(body)
        refused.append(False)
    except sm.UiError:
        refused.append(True)
    except Exception as err:
        refused.append("error %s" % type(err).__name__)
left = sm.checkpoint_presets()
check(refused == [True, True, True, True] and "name:il.safetensors" in left["models"]
      and "name:other.safetensors" in left["models"],
      "also_forget is refused unless it is 'name:' plus this file's own name, with a save under a fingerprint: %r" % refused)
with contextlib.redirect_stdout(io.StringIO()):
    try:
        sm.ui_preset_save({"scope": "model", "key": FP, "label": "il.safetensors", "values": {"steps": "40"},
                           "also_forget": "name:il.safetensors"})
    except sm.UiError:
        pass
left = sm.checkpoint_presets()
check(sorted(left["models"]) == sorted([FP, "name:other.safetensors"]) and left["models"][FP]["values"]["steps"] == "40"
      and left["types"] == {"Illustrious": {"values": {"steps": "20"}}},
      "saving under the fingerprint replaces the old name entry of that file only; types and other models stay: %r"
      % sorted(left["models"]))
sm.set_settings(checkpoint_presets={"types": {}, "models": {}})

if node and "function cpTarget(" in G:
    names5 = [n for n in ("cpModel", "cpTarget", "cpRender", "cpApply", "cpSave", "cpForget") if ("function " + n + "(") in G]
    const = G[G.index("const CP_NAMES"):]
    code5 = const[:const.index("};") + 2] + "\n" + "\n".join(js_function(G, n) for n in names5) + "\nfunction tellSaved() {}"      # tells the comparison's page (1.5.0)
    harness5 = r"""
const SRC = %s, FIELDS = %s, FP = "fp:" + "ab".repeat(32);
function env(models, types) {
  const ids = {model: "il.safetensors", sampler: "euler", scheduler: "normal", steps: "25", cfg: "5.5", clip_skip: "2",
               width: "1024", height: "1024", scale: "1", positive: "p", negative: "n"};
  const el = {}, calls = [];
  for (const k of Object.keys(ids)) el[k] = {value: ids[k], tagName: "INPUT", dispatchEvent() {}};
  for (const k of ["cp-line", "cp-apply", "cp-msg"]) el[k] = {innerHTML: ""};
  for (const k of ["cp-save-type", "cp_prompts", "cp_scale", "forget_prompt"]) el[k] = {disabled: false, checked: false, title: ""};
  const opts = {known: {"il.safetensors": {base: "Illustrious"}}, checkpoint_keys: {"il.safetensors": FP},
                checkpoint_presets: {types: types || {}, models: models}, preset_keys: FIELDS};
  const act = (name, body) => { calls.push([name, body]); return Promise.resolve({types: {}, models: {}}); };
  const settings = () => Object.fromEntries(Object.keys(ids).map(k => [k, el[k].value]));
  const document = {getElementById: id => el[id]};
  const f = new Function("document", "opts", "rememberFields", "baseKey", "esc", "scaleText", "act", "settings", "say", "Event",
    SRC + "\nreturn {cpTarget, cpRender, cpApply, cpSave, cpForget};");
  const api = f(document, opts, () => {}, b => b, s => String(s), () => {}, act, settings, () => {}, function (t) { this.type = t; });
  return {el, api, calls};
}
const OLD = {values: {steps: "30"}, label: "il.safetensors"}, NEW = {values: {steps: "40"}, label: "il.safetensors"};
(async () => {
  const out = {};
  async function run(n, fn) { try { out[n] = await fn(); } catch (e) { out[n] = "error: " + e.message; } }
  await run("name_only", async () => { const e = env({"name:il.safetensors": OLD}); const t = e.api.cpTarget(); e.api.cpRender();
    const line = e.el["cp-line"].innerHTML, before = e.el.steps.value; e.api.cpApply("model");
    return [t.nameKey, line.includes("found for this model"), before, e.el.steps.value]; });
  await run("fp_wins", async () => { const e = env({"name:il.safetensors": OLD, [FP]: NEW}); e.api.cpRender(); e.api.cpApply("model");
    return e.el.steps.value; });
  await run("forget_shown", async () => { const e = env({"name:il.safetensors": OLD}); e.api.cpRender(); e.api.cpForget("model");
    await null; return e.calls.map(c => [c[0], c[1].key]); });
  await run("save_replaces", async () => { const e = env({"name:il.safetensors": OLD}); e.api.cpRender(); e.api.cpSave("model");
    await null; return e.calls.map(c => [c[0], c[1].key, c[1].also_forget || null]); });
  await run("save_plain", async () => { const e = env({}); e.api.cpRender(); e.api.cpSave("model");
    await null; return e.calls.map(c => [c[0], c[1].key, c[1].also_forget || null]); });
  await run("labels", async () => { const e = env({[FP]: NEW}, {Illustrious: OLD}); e.api.cpRender();
    return e.el["cp-apply"].innerHTML; });
  console.log(JSON.stringify(out));
})();
""" % (json.dumps(code5), json.dumps(list(sm.PRESET_KEYS)))
    f = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
    f.write(harness5)
    f.close()
    r = subprocess.run([node, f.name], capture_output=True, text=True, timeout=60)
    res = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-400:]}
    check(res.get("name_only") == ["name:il.safetensors", True, "25", "30"],
          "an entry kept only under the file name is found while the key is the fingerprint, and Apply uses it: %r"
          % res.get("name_only", res.get("error")))
    check(res.get("fp_wins") == "40", "with both, the entry under the fingerprint wins: %r" % res.get("fp_wins"))
    check(res.get("forget_shown") == [["preset-forget", "name:il.safetensors"]],
          "Forget removes the entry that is shown (here the one under the file name): %r" % res.get("forget_shown"))
    check(res.get("save_replaces") == [["preset-save", FP, "name:il.safetensors"]]
          and res.get("save_plain") == [["preset-save", FP, None]],
          "saving under the fingerprint asks to replace the old name entry, and only when there is one: %r %r"
          % (res.get("save_replaces"), res.get("save_plain")))
    # 1.0.0 (13 December 2026, the assistant's own test): two buttons that both said only "Forget"
    lab = res.get("labels") or ""
    check(">Forget (this model)</button>" in lab and ">Forget (Illustrious)</button>" in lab and ">Forget</button>" not in lab,
          "each Forget button says what it forgets, like its Apply: %r" % lab)
NOTE = G[G.index('id="cp-msg"'):]
NOTE = " ".join(NOTE[:NOTE.index("</section>")].split())
check("Kept on this PC: sampler, scheduler, steps, CFG, CLIP skip, width and height." in NOTE
      and "click Apply" not in NOTE and "changes nothing by itself" not in NOTE,
      "the grey note under the buttons no longer repeats what the line above says (Apply changes nothing until clicked)")


# 1.0.0 (the author, 13 December 2026: a Scale of x1.50 left from an earlier session went unnoticed, and the warning
# about repeated things showed only above x1.5): the real size and a Scale that is not x1.00 are shown plainly (also
# in the Model card, so a change of model shows it), the warning starts at x1.5, and nothing is reset
if node and "function scaleText(" in G:
    sc = js_function(G, "scaleText") + "\n" + (js_function(G, "scaleNote") if "function scaleNote(" in G else "")
    harness6 = r"""
const SRC = %s;
function run(scale, w, h) {
  const el = {scale: {value: scale}, width: {value: w}, height: {value: h}};
  for (const k of ["scale-text", "scale-warn", "scale-note", "size-real"])
    el[k] = {textContent: "", innerHTML: "", className: "", style: {display: "none"}};
  const f = new Function("document", "hiresText", "compareFrames", "esc", SRC + "\nreturn {scaleText};");
  f({getElementById: id => el[id]}, () => {}, () => {}, s => String(s)).scaleText();
  return {text: el["scale-text"].textContent, warn: el["scale-warn"].style.display !== "none",
          note: el["scale-note"].innerHTML, noteShown: el["scale-note"].style.display !== "none",
          real: el["size-real"].innerHTML, realShown: el["size-real"].style.display !== "none", scale: el.scale.value};
}
console.log(JSON.stringify({one: run("1", "1024", "1024"), mid: run("1.45", "1024", "1024"),
                            at: run("1.5", "1024", "1024"), two: run("2", "832", "1216")}));
""" % json.dumps(sc)
    f = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
    f.write(harness6)
    f.close()
    r = subprocess.run([node, f.name], capture_output=True, text=True, timeout=60)
    res = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-400:]}
    one, mid, at = res.get("one") or {}, res.get("mid") or {}, res.get("at") or {}
    check(at.get("warn") is True and mid.get("warn") is False and one.get("warn") is False,
          "the warning about repeated things shows from x1.50 on (not only above it): %r" % res)
    check("1536 \u00d7 1536" in at.get("note", "") and "\u00d71.50" in at.get("note", "") and at.get("noteShown")
          and "1536 \u00d7 1536" in at.get("real", "") and at.get("realShown")
          and mid.get("noteShown") and not one.get("noteShown") and not one.get("realShown"),
          "a Scale that is not x1.00 is shown plainly with the real size, next to the size and in the Model card; at "
          "x1.00 nothing extra: %r" % {k: res.get(k) for k in ("one", "mid", "at", "error")})
    MI = js_function(G, "modelInfo")
    check(all(x.get("scale") in ("1", "1.45", "1.5", "2") for x in res.values() if isinstance(x, dict))
          and "scaleText()" in MI and 'getElementById("scale").value =' not in MI,
          "a change of model resets nothing: it only brings the Scale note up to date")
    check('id="scale-note"' in G and 'id="size-real"' in G, "the page has the place for both notes")

# 1.1.3: the line under the buttons ("Saved for this model.") is about one checkpoint: it stays after Save, Apply and
# Forget and when the card is drawn again, goes when another checkpoint is chosen, and an answer that comes after the
# change does not show under the other one
if node and "function cpTarget(" in G:
    names7 = [n for n in ("cpModel", "cpTarget", "cpSaid", "cpRender", "cpApply", "cpSave", "cpForget") if ("function " + n + "(") in G]
    const = G[G.index("const CP_NAMES"):]
    code7 = const[:const.index("};") + 2] + "\n" + "\n".join(js_function(G, n) for n in names7) + "\nfunction tellSaved() {}"      # tells the comparison's page (1.5.0)
    harness7 = r"""
const el = {};
for (const k of ["model", "sampler", "steps"]) el[k] = {value: k === "model" ? "a.safetensors" : "1", tagName: "INPUT", dispatchEvent() {}};
for (const k of ["cp-line", "cp-apply", "cp-msg"]) el[k] = {innerHTML: ""};
for (const k of ["cp-save-type", "cp_prompts", "cp_scale", "forget_prompt"]) el[k] = {disabled: false, checked: false, title: ""};
const kept = {types: {}, models: {"name:a.safetensors": {values: {steps: "2"}}}};
const opts = {known: {}, checkpoint_keys: {}, checkpoint_presets: kept, preset_keys: ["steps"]};
let answer;
const act = () => new Promise(r => { answer = () => r(kept); });
const f = new Function("document", "opts", "rememberFields", "baseKey", "esc", "scaleText", "act", "settings", "say", "Event",
  %s + "\nreturn {cpRender, cpApply, cpSave, cpForget};");
const api = f({getElementById: id => el[id]}, opts, () => {}, b => b, String, () => {}, act, () => ({steps: "2"}), () => {}, function () {});
const msg = () => el["cp-msg"].innerHTML, later = () => new Promise(r => setTimeout(r, 5));
(async () => {
  const o = {};
  api.cpRender(); api.cpSave("model"); answer(); await later(); o.save = msg(); api.cpRender(); o.redrawn = msg();
  el.model.value = "b.safetensors"; api.cpRender(); o.changed = msg();
  el.model.value = "a.safetensors"; api.cpRender(); api.cpApply("model"); o.apply = msg();
  api.cpForget("model"); answer(); await later(); o.forget = msg();
  api.cpSave("model"); el.model.value = "b.safetensors"; api.cpRender(); answer(); await later(); o.late = msg();
  console.log(JSON.stringify(o));
})();
""" % json.dumps(code7)
    r = subprocess.run([node, "-e", harness7], capture_output=True, text=True, timeout=60)
    o = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-400:]}
    check("Saved for" in o.get("save", "") and o.get("redrawn") == o.get("save") and "Applied" in o.get("apply", "")
          and "Forgot" in o.get("forget", ""), "the line stays after Save, Apply and Forget, also when the card is drawn again: %r" % o)
    check(o.get("changed") == "" and o.get("late") == "",
          "it is gone after a change of checkpoint, and a late answer does not show under another one: %r" % o)
finish()
