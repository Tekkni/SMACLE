"""Maker's notes on a model page with versions for several base models (0.84.0): only the block of settings for the
chosen version's base model, plus the general lines; community short forms (ILL, ANM, ...) count only for base models
that the page's own versions have. The pages are made up after real ones (SOURCE_REFERENCES 63)."""
import json

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()

# The base model families
check([sm.base_family(b) for b in ("Illustrious", "NoobAI", "Pony", "Anima", "SDXL 1.0", "SD 1.5", "ZImageTurbo",
                                    "Flux.1 D", "Qwen", "Wan Video 2.2 I2V-A14B", None)]
      == ["illustrious", "noobai", "pony", "anima", "sdxl", "sd15", "zimage", "flux", "qwen", None, None],
      "Civitai's base models fall into families; others (and none) into no family")
both = {"illustrious", "anima"}
check(sm._named_bases("Animagine XL", both) == set() and sm._named_bases("an illustration", both) == set()
      and sm._named_bases("ILL & ANM", both) == both and sm._named_bases("anima-3.8b", both) == {"anima"},
      "short forms count as whole words only: Animagine is not Anima, an illustration is not ILL")

MOONLACE = ("<p>Thanks for the support!</p><h1>Illustrious</h1><p>Clip Skip - 2</p><p>DPM++ 2M Karras / Euler Ancestral / Restart</p>"
            "<p>Sampling Steps - 25-66</p><p>Cfg - 6-7</p><h3>ANIMA</h3><p>CFG: 4–6</p><p>Steps: 30–50</p>"
            "<p>Resolution range: 512–1536</p>")
NOVA = ("<p>Sampler: Euler a</p><p>Steps: 20~30</p><p>Clip skip: 1-2</p><p>(Pony):</p><p>CFG Scale: 5~7</p>"
        "<p>Denoising strength: 0.65 - 0.8</p><p>(Illustrious):</p><p>CFG Scale: 4~6</p>")


def notes(description, versions, chosen, version_text=""):
    """ui_maker_notes against a made-up Civitai answer."""
    for v in versions:
        v.setdefault("images", [])
        v.setdefault("description", version_text if v["id"] == chosen else "")
    real = sm._web
    sm._web = lambda url, token=None, **k: (200, {}, json.dumps({"name": "M", "description": description,
                                                                  "modelVersions": versions}).encode())
    sm._notes_cache.clear()
    try:
        return sm.ui_maker_notes({"page": "https://civitai.com/models/11?modelVersionId=%d" % chosen})
    finally:
        sm._web = real


two = lambda: [{"id": 1, "name": "v.0.1 3.8B ANM", "baseModel": "Anima"}, {"id": 2, "name": "v.0.4", "baseModel": "Illustrious"}]
n = notes(MOONLACE, two(), 1)
check(n["lines"] == ["CFG: 4–6", "Steps: 30–50", "Resolution range: 512–1536"]
      and n["only"] == "Only the settings for Anima; the page also has a part for Illustrious.",
      "the Anima version gets the ANIMA block only, and is told what was left out: %r" % n["lines"])
n = notes(MOONLACE, two(), 2)
check("Cfg - 6-7" in n["lines"] and "Clip Skip - 2" in n["lines"] and not any("4–6" in l for l in n["lines"])
      and n["only"].endswith("a part for Anima."), "the Illustrious version gets the Illustrious block only")

nova = lambda: [{"id": 5, "name": "IL v19.0", "baseModel": "Illustrious"}, {"id": 6, "name": "Pony v6.0", "baseModel": "Pony"}]
n = notes(NOVA, nova(), 5)
check(n["lines"] == ["Sampler: Euler a", "Steps: 20~30", "Clip skip: 1-2", "CFG Scale: 4~6"],
      "lines before the first block are general and stay; '(Pony):' and '(Illustrious):' are block headings: %r" % n["lines"])

inline = "<p>Steps: 30</p><p>ILL: CFG 6-7, clip skip 2</p><p>ANM: CFG 4.5, er_sde</p>"
n = notes(inline, two(), 1)
check(n["lines"] == ["Steps: 30", "ANM: CFG 4.5, er_sde"], "a line that starts with a short form is for that base model only")

n = notes("<h2>ILL & ANM</h2><p>CFG 5</p><h2>ILL</h2><p>CFG 7</p>", two(), 1)
check(n["lines"] == ["CFG 5"], "a heading that names both is general; the next heading starts a block again")

# Dot ANM: every version Illustrious, so "ANM" means nothing there; and a page without blocks stays as it was
dot = [{"id": 9, "name": "Dot Anime v0.1-alpha", "baseModel": "Illustrious"}]
n = notes("<h2>Dot ANM</h2><p>CFG 5, 28 steps</p><h2>Anima</h2><p>CFG 4</p>", dot, 9)
check(n["lines"] == ["CFG 5, 28 steps", "CFG 4"] and n["only"] == "",
      "a page whose versions all have one base model is shown as before (Dot ANM)")
n = notes("<p>CFG 5</p><p>Steps 30</p>", two(), 1)
check(n["lines"] == ["CFG 5", "Steps 30"] and n["only"] == "", "a page without blocks is shown as before")
odd = [{"id": 3, "name": "a", "baseModel": "Other"}, {"id": 4, "name": "b", "baseModel": "Illustrious"}]
n = notes(MOONLACE, odd, 3)
check(n["only"] == "" and n["lines"] == sm._settings_lines(sm._html_text(MOONLACE)),
      "a version whose base model SMACLE does not know is shown as before")

# The version's own text is treated the same way
n = notes("", two(), 1, version_text="<h3>Illustrious</h3><p>CFG 7</p><h3>Anima</h3><p>CFG 4</p>")
check(n["lines"] == ["CFG 4"], "the version's own description is split the same way")

# Shown on the screen and in the launcher's console
check("n.only ?" in sm.GEN_PAGE and "esc(n.only)" in sm.GEN_PAGE, "SMACLE Generate's notes say which part was left out")
said = []
real_notes, real_print = sm.ui_maker_notes, sm.print if hasattr(sm, "print") else None
sm.ui_maker_notes = lambda b: {"name": "M - v", "page": "p", "lines": ["CFG 4"], "only": "Only the settings for Anima; x.",
                               "examples": {"settings": [], "count": 0}}
import builtins
orig = builtins.print
builtins.print = lambda *a, **k: said.append(" ".join(str(x) for x in a))
try:
    sm.announce_notes("m.safetensors")
finally:
    builtins.print = orig
    sm.ui_maker_notes = real_notes
check(any("(Only the settings for Anima; x.)" in s for s in said), "and so does the launcher's console")
finish()
