"""Tips, settings and test prompts for six base models (0.97.0): Illustrious, Anima, Pony, NoobAI, Krea 2 and MOSS Image.
Text checks of the page and checks of the shipped data; nothing goes to the internet, no instance."""
import re

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()
G, C = sm.GEN_PAGE, sm.COMPARE_PAGE      # 1.3.0: the comparison is set up on its own page
SIX = ["Illustrious", "Anima", "Pony", "NoobAI", "Krea 2", "MOSS Image"]

# 1. A tip block with a source for each of the six; the developer's view: which known base models have none
tips = getattr(sm, "COMPARE_TIPS", {})
have = [b for b in SIX if b in tips and tips[b].get("src") and tips[b].get("lines")]
missing = [b for b in sm.POPULAR_BASES if b not in tips]
check(have == SIX, "a tip block with a source for each of the six base models (have: %s)" % have)
print("     (for developers) popular base models without a tip block of their own: %s" % (", ".join(missing) or "none"))
neutral = getattr(sm, "COMPARE_TIP_NEUTRAL", [])
check(neutral and any("page" in line for line in neutral) and "Other / not sure" in C and "Tips for:" in C,
      "an unknown base model gets a neutral block (look at your model's page), and the card says 'Tips for:' with a choice")

# 2. Anima's tip keeps its content (model card settings, scheduler simple, the card's negative prompt)
anima = " ".join(tips.get("Anima", {}).get("lines", []))
check("er_sde" in anima and "30 to 50" in anima and "qwen_3_06b_base" in anima and "qwen_image_vae" in anima
      and "<b>Scheduler: simple</b>" in anima and "worst quality, low quality, score_1, score_2, score_3, artist name, "
      "blurry, jpeg artifacts, chromatic aberration" in anima,
      "Anima's tip keeps what it said: settings from its card, scheduler simple, the card's negative prompt")
check("negative prompt" in " ".join(tips.get("Pony", {}).get("lines", [])).lower(),
      "Pony's tip says what its card says about the negative prompt")

# 3. Test prompts: Anima's exactly as before; a prefix per base model; none for the others
text_of = getattr(sm, "compare_test_text", None)
same = text_of and all(text_of(n, "Anima") == t for n, t in sm.COMPARE_TESTS)
check(same, "the ten test prompts are byte for byte the same for Anima")
head = getattr(sm, "COMPARE_TEST_HEAD", "best quality, score_7, newest, safe, ")
body = {n: t[len(head):] for n, t in sm.COMPARE_TESTS}
pony = text_of and all(text_of(n, "Pony") == "score_9, score_8_up, score_7_up, rating_safe, " + body[n] for n in body)
ill = text_of and all(text_of(n, "Illustrious") == "masterpiece, best quality, good quality, " + body[n] for n in body)
noob = text_of and all(text_of(n, "NoobAI") == "masterpiece, best quality, newest, absurdres, highres, safe, " + body[n]
                       for n in body)
plain = text_of and all(text_of(n, b) == body[n] for n in body for b in ("Krea 2", "MOSS Image", "", None))
check(pony and ill and plain, "Pony and Illustrious get their own prefix; Krea 2, MOSS Image and unknown none")
check(noob, "NoobAI gets the prompt start of its model card (1.0)")
check("masterpiece, best quality, newest, absurdres, highres, safe," in " ".join(tips.get("NoobAI", {}).get("lines", []))
      and "negative prompt" in " ".join(tips.get("NoobAI", {}).get("lines", [])),
      "NoobAI's tip names its card's prompt start and points to the card's negative prompt")
safe = text_of and all("nsfw" not in text_of(n, b).lower() for n in body for b in SIX)
check(safe, "every test prompt stays safe for work, whatever the base model")
# the comparison itself uses the chosen base model's text; without one (an older screen) Anima's as before
o = dict(sm.GEN_DEFAULTS, positive="", width=832, height=1216)
rows_pony = sm._compare_prompts({"screen": False, "tests": ["Colours"], "base": "Pony"}, o)
rows_old = sm._compare_prompts({"screen": False, "tests": ["Colours"]}, o)
check(rows_pony == [("Colours", "score_9, score_8_up, score_7_up, rating_safe, " + body["Colours"])]
      and rows_old == [("Colours", dict(sm.COMPARE_TESTS)["Colours"])],
      "a comparison takes the test prompt for the chosen base model, and Anima's when none is sent")

# 4. Settings per base model in the page, each with its source where a card gives them
for name, src in (("Krea 2", "https://huggingface.co/krea/Krea-2-Turbo"), ("MOSS Image", "https://huggingface.co/OpenMOSS-Team/MOSS-Image-SFT"),
                  ("NoobAI", "https://huggingface.co/Laxhar/noobai-XL-1.0"),
                  ("Illustrious", "https://huggingface.co/OnomaAIResearch/Illustrious-xl-early-release-v0")):
    check(any(p.get("src") == src for p in sm.BASE_PRESETS.get(name, [])) and "__PRESETS_BY_BASE__" in G,   # 1.3.0: in smacle.py
          "settings for %s, with its model card %s" % (name, src))
check(re.search(r"/\^Krea", G) and re.search(r"/\^MOSS", G) and "/krea2/" in G and "/moss/" in G,
      "Krea 2 and MOSS are recognised by their base model's name, and their text encoder type suggested")

# 5. (live test of 0.97.0, the author) "Tips for:" offers only bases that matter: those of the ticked checkpoints,
# else those in the model list, else all six; always "Other / not sure" and the current choice. A text check of the
# page (not run in a browser): the list comes from cmpBases(), ticking a checkpoint redraws the card, the default
# falls back to the first base offered, and the general tip no longer names Anima.
check("function cmpBases" in C and "Object.keys(tips).map(k =>" not in C
      and "box.dataset.kind = kind" in C and "function ticksChanged() { drawCounts(); refreshGroups(); drawTips(); compareEstimate(); }" in C,
      "the list of bases comes from cmpBases(), and ticking a checkpoint redraws the card")
check("offered.includes(screen)" in C and "offered[0]" in C,
      "by default the screen's model's base, or the first base offered when that one is not in the list")
check("for Anima: Anima's own checkpoint" not in C
      and "<b>Tip:</b> tick the base model as well, as a reference." in C,
      "the general tip names no base model; the block per base model has the specifics")

# 6. 0.99.0 (the author, 13 December 2026). A. All-in-one files carry their own text encoder and VAE: no suggestions, a
# calm note. B. An opt-in tick fills the visible prompt boxes with the advised quality prompts when the base model changes
# (the user's own choice; nothing is added when a job is sent, nothing is logged).
import inspect
import json
import shutil
import subprocess
import tempfile
pattern = getattr(sm, "AIO_PATTERN", None)
is_aio = getattr(sm, "is_aio", lambda *n: None)
yes = ["z-image-turbo-bf16-aio.safetensors", "ANIMA-V1-Turbo-AIO_V5.safetensors", "Z-Image-Turbo/Base-AIO - v1",
       "model all-in-one v2", "All_In_One.safetensors", "aio.safetensors", "x all in one"]
no = ["Illustrious-XL-v1.0.safetensors", "v6.safetensors", "radiocaio.safetensors", "aioli-mix.safetensors",
      "naiomi.safetensors", "allinone.safetensors", "", None]
check(pattern and [n for n in yes if not is_aio(n)] == [] and [n for n in no if is_aio(n)] == []
      and is_aio("v6.safetensors", "Z-Image-Turbo/Base-AIO - fp8"),
      "an all-in-one file is recognised by its file name or its Civitai name ('aio' as a word, or all-in-one); "
      "'aio' inside another word is not: wrongly no %s, wrongly yes %s"
      % ([n for n in yes if not is_aio(n)], [n for n in no if is_aio(n)]))
check("This looks like an all-in-one file: it should carry its own text encoder and VAE, so leave both on "
      "'From the checkpoint'." in G
      and "(An all-in-one file has them built in: then leave both on 'From the checkpoint'.)" in G
      and "function isAio" in G and "aio_pattern" in G,
      "the page: a calm note for an all-in-one file, and the amber note says what to do with one")

table = getattr(sm, "QUALITY_PROMPTS", {})
shape = all(set(table.get(b, {})) >= {"src", "positive", "negative", "positive_from", "negative_from"}
            and table[b]["src"].startswith("https://") and table[b]["positive_from"] and table[b]["negative_from"]
            and all(table[b][k] is None or isinstance(table[b][k], str) for k in ("positive", "negative")) for b in SIX)
check(sorted(table) == sorted(SIX) and shape,
      "advised quality prompts for the six base models, each with its source and where each part comes from")
noob = (table.get("NoobAI") or {}).get("negative") or ""
want = ["nsfw", "worst quality", "old", "early", "low quality", "lowres", "signature", "username", "logo", "bad hands",
        "mutated hands", "mammal", "anthro", "furry", "ambiguous form", "feral", "semi-anthro"]
check([t.strip() for t in noob.split(",")] == want,
      "NoobAI's negative prompt is the card's 17 terms in its order: %r" % noob)
expect = {"Illustrious": ("masterpiece, best quality, good quality,", None),
          "Anima": (sm.COMPARE_TEST_HEAD.strip(), "worst quality, low quality, score_1, score_2, score_3, artist name, "
                    "blurry, jpeg artifacts, chromatic aberration"),
          "Pony": ("score_9, score_8_up, score_7_up, score_6_up, score_5_up, score_4_up,", ""),
          "NoobAI": ("masterpiece, best quality, newest, absurdres, highres, safe,", ", ".join(want)),
          "Krea 2": (None, None), "MOSS Image": (None, "")}
check({b: (table.get(b, {}).get("positive"), table.get(b, {}).get("negative")) for b in SIX} == expect
      and table.get("Anima", {}).get("negative", "") in " ".join(tips["Anima"]["lines"]),
      "each base model's advice is what its card says (none, empty or the text), Anima's negative as in its tip")
ui = sm.ui_gen_options.__code__.co_names
check({"QUALITY_PROMPTS", "AIO_PATTERN"} <= set(ui) and "quality_prompts" in inspect.getsource(sm.ui_gen_options)
      and "prompt_defaults" in inspect.getsource(sm.ui_gen_options),
      "the page gets the advice, the all-in-one pattern and the default prompts with its other options")

# the two ticks: off and on by default, kept like the other settings, only real true / false accepted
check(sm.GEN_DEFAULTS.get("auto_prompts") is False and sm.GEN_DEFAULTS.get("auto_prompts_before") is True,
      "the tick is off by default; 'before my own text' is on by default")
sm.ui_gen_remember({"auto_prompts": True, "auto_prompts_before": False})
kept = sm.load_settings().get("generate", {})
sm.ui_gen_remember({"auto_prompts": "yes", "auto_prompts_before": 1})
kept2 = sm.load_settings().get("generate", {})
check(kept.get("auto_prompts") is True and kept.get("auto_prompts_before") is False
      and kept2.get("auto_prompts") is True and kept2.get("auto_prompts_before") is False,
      "the ticks are remembered, and anything but true or false is refused: %r %r" % (kept, kept2))
sm.ui_gen_remember({"auto_prompts": False, "auto_prompts_before": True})
check('id="auto_prompts"' in G and 'id="auto_prompts_before"' in G and 'id="qp-line"' in G
      and "Fill in the advised quality prompts when I switch model type" in G
      and "Put them before my own text, with an empty line after them" in G
      and "auto_prompts: document.getElementById(\"auto_prompts\").checked" in G,
      "the two ticks and the line about the advice are on the screen, and they are sent with the other settings")
# rule 5: the advice is shipped text; nothing at send time, in the workflow or in a log uses it
send = "".join(inspect.getsource(f) for f in (sm.build_graph, sm._queue_job, sm.ui_gen_start, sm._speed_spec,
                                               sm._speed_line, sm._prompt_request))
check(not any(w in send for w in ("QUALITY_PROMPTS", "auto_prompts", "quality_prompts")),
      "nothing at send time, in the workflow or in the speed line uses the advice or the ticks (rule 5)")

# the fill logic, run in node without a page: one pure function, qpFill(box, lastBlock, advice, before, default)
def js_function(src, name):
    i = src.index("function " + name + "(")
    depth, j = 0, src.index("{", i)
    for k in range(j, len(src)):
        depth += {"{": 1, "}": -1}.get(src[k], 0)
        if depth == 0:
            return src[i:k + 1]


node = shutil.which("node")
if not node:
    print("     (skipped: node is not installed here, so the fill logic was not run)")
elif "function qpFill(" not in G or "function isAio(" not in G:
    check(False, "the page has qpFill and isAio to run in node")
else:
    D = "masterpiece, best quality, "
    A, B = "best quality, score_7, newest, safe,", "masterpiece, best quality, good quality,"
    cases = [
        ["", None, A, True, D], [D, None, A, True, D], ["a cat", None, A, True, D], ["a cat", None, A, False, D],
        [A + "\n\na cat", A, B, True, D], [B + "\n\na cat", B, A, True, D], [A + "\n\na cat", None, A, True, D],
        ["a cat", None, None, True, D], [A + "\n\na cat", A, "", True, D], ["a cat", None, "", True, D],
        [D, None, "", True, D], ["best quality, newest\n\na cat", A, B, True, D], [A, A, B, False, D],
        [A + "\n\na cat", A, B, False, D]]
    script = ("const opts = {aio_pattern: %s};\n%s\n%s\nconsole.log(JSON.stringify({fill: %s.map(c => qpFill(...c)), "
              "aio: [isAio('z-aio.safetensors'), isAio('radiocaio.safetensors'), isAio('x', 'Base-AIO - v1')]}));"
              % (json.dumps(pattern), js_function(G, "qpFill"), js_function(G, "isAio"), json.dumps(cases)))
    f = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
    f.write(script)
    f.close()
    r = subprocess.run([node, f.name], capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout) if r.returncode == 0 else {"fill": [], "aio": [], "error": r.stderr[-300:]}
    got = [(x["text"], x["block"]) for x in out["fill"]] or [None] * len(cases)
    want = [(A, A), (A, A), (A + "\n\na cat", A), ("a cat", None),
            (B + "\n\na cat", B), (A + "\n\na cat", A), (A + "\n\na cat", A),
            ("a cat", None), ("a cat", None), ("a cat", None),
            ("", None), (B + "\n\nbest quality, newest\n\na cat", B), (B, B),
            (B + "\n\na cat", B)]
    names = ["empty box", "default box", "own text, before on", "own text, before off (left alone)",
             "switch A to B", "and back to A", "the same block already there (a reload): not added twice",
             "no advice: left alone", "empty advice: only the block goes", "empty advice: own text stays",
             "empty advice: the default is cleared", "a block the user edited stays as their text", "before off: block swapped",
             "before off: block swapped, own text kept"]
    bad = [names[i] for i in range(len(cases)) if i >= len(got) or got[i] != want[i]]
    check(not bad and out["aio"] == [True, False, True],
          "the fill logic (run in node): %s%s" % ("all %d cases right" % len(cases) if not bad else "wrong: %s" % bad,
                                                  "" if out["aio"] == [True, False, True] else "; isAio %r" % out.get("aio")))
    kinds = [x["did"] for x in out["fill"]]
    # (0.99.2: taking out SMACLE's own block is "removed", told apart from emptying a box that held the default)
    check(kinds[3] == "kept" and kinds[7] == "none" and kinds[8] == "removed" and kinds[10] == "cleared" and kinds[0] == "filled",
          "it says what it did (filled, left alone, took its own block out, emptied the default, nothing), for the status "
          "line: %r" % kinds)


# 7. 0.99.0 (the author, 13 December 2026): ticking the main tick on fills in at once for the checkpoint loaded now;
# unticking and the sub-tick change nothing. With the sub-tick off and own text in a box, the message says why nothing
# was added. Run in node with a minimal fake page: the real qp functions, a fake document, say() and rememberFields().
if node and "function qpFill(" in G:
    def qp_source():
        src = js_function(G, "qpFill")
        let = G[G.index("let qpLoaded"):]
        src += "\n" + let[:let.index("\n")]
        for name in ("qpApply", "qpTicks", "qpLine", "qpMaybe"):
            if ("function " + name + "(") in G:
                src += "\n" + js_function(G, name)
        return src
    QP = qp_source()
    D = sm.GEN_DEFAULTS
    harness = r"""
const SRC = %s, OPTS = %s;
function env(pos, neg, before) {
  const el = {auto_prompts: {checked: false}, auto_prompts_before: {checked: before, disabled: true},
              "qp-line": {innerHTML: ""}, positive: {value: pos}, negative: {value: neg}};
  const said = [], doc = {getElementById: id => el[id]};
  const f = new Function("document", "opts", "say", "rememberFields", "baseKey", "esc",
    SRC + "; qpLoaded = true; return {qpMaybe, qpTicks};");
  const api = f(doc, OPTS, t => said.push(t), () => {}, b => b, s => String(s));
  return {el, said, api, tick(on) { el.auto_prompts.checked = on; api.qpTicks(); },
          box() { return [el.positive.value, el.negative.value]; }};
}
const out = {};
function run(name, fn) { try { out[name] = fn(); } catch (e) { out[name] = "error: " + e.message; } }
const IL = OPTS.quality_prompts["Illustrious"].positive, AN = OPTS.quality_prompts["Anima"];
run("empty", () => { const e = env("", "", true); e.api.qpMaybe("Illustrious"); e.tick(true); return e.box()[0]; });
run("default", () => { const e = env(OPTS.prompt_defaults.positive, "", true); e.api.qpMaybe("Illustrious"); e.tick(true); return e.box()[0]; });
run("own_before", () => { const e = env("a cat", "", true); e.api.qpMaybe("Illustrious"); e.tick(true); return e.box()[0]; });
run("own_after", () => { const e = env("a cat", "my neg", false); e.api.qpMaybe("Anima"); e.tick(true);
                         return [e.box(), e.said.slice(-1)[0] || ""]; });
run("on_off_on", () => { const e = env("a cat", "", true); e.api.qpMaybe("Illustrious"); e.tick(true); const one = e.box()[0];
                         e.tick(false); const off = e.box()[0]; e.tick(true); return [one, off, e.box()[0]]; });
run("subtick", () => { const e = env("a cat", "", true); e.api.qpMaybe("Illustrious"); e.tick(true); const one = e.box()[0];
                       e.el.auto_prompts_before.checked = false; e.api.qpTicks(); e.el.auto_prompts_before.checked = true;
                       e.api.qpTicks(); return [one, e.box()[0]]; });
run("off_untick", () => { const e = env("a cat", "", true); e.api.qpMaybe("Illustrious"); e.tick(false); return e.box()[0]; });
run("no_advice", () => { const e = env("a cat", "neg", true); e.api.qpMaybe("SDXL 1.0"); e.tick(true); return e.box(); });
run("unknown", () => { const e = env("a cat", "neg", true); e.api.qpMaybe(null); e.tick(true); return e.box(); });
run("change_still", () => { const e = env("a cat", "", true); e.el.auto_prompts.checked = true; e.api.qpMaybe("Illustrious");
                            return e.box()[0]; });
// 0.99.2: a model that advises nothing (null) or has no entry takes out SMACLE's own block of the model before
function on(pos, neg, before) { const e = env(pos, neg, before); e.el.auto_prompts.checked = true; return e; }
run("noob_moss", () => { const e = on("a cat", "my neg", true); e.api.qpMaybe("NoobAI"); const mid = e.box();
                         e.api.qpMaybe("MOSS Image"); return [mid, e.box(), e.said.slice(-1)[0] || ""]; });
run("pony_zimage", () => { const e = on("a cat", "", true); e.api.qpMaybe("Pony"); e.api.qpMaybe("ZImageTurbo");
                           return [e.box(), e.said.slice(-1)[0] || ""]; });
run("only_block", () => { const e = on("", "", true); e.api.qpMaybe("NoobAI"); e.api.qpMaybe("MOSS Image"); return e.box(); });
run("only_block_said", () => { const e = on("", "", true); e.api.qpMaybe("NoobAI"); e.api.qpMaybe("MOSS Image");
                               return e.said.slice(-1)[0] || ""; });
run("edited", () => { const e = on("a cat", "", true); e.api.qpMaybe("NoobAI");
                      e.el.positive.value = "masterpiece, best quality\n\na cat"; e.api.qpMaybe("MOSS Image"); return e.box()[0]; });
run("tick_off", () => { const e = on("a cat", "my neg", true); e.api.qpMaybe("NoobAI"); const mid = e.box();
                        e.el.auto_prompts.checked = false; e.api.qpTicks(); e.api.qpMaybe("MOSS Image"); return [mid, e.box()]; });
run("back_to_il", () => { const e = on("a cat", "my neg", true); e.api.qpMaybe("NoobAI"); e.api.qpMaybe("MOSS Image");
                          e.api.qpMaybe("Illustrious"); e.api.qpMaybe("Krea 2"); e.api.qpMaybe("Illustrious"); return e.box(); });
run("before_off", () => { const e = on("a cat", "", false); e.api.qpMaybe("NoobAI"); const mid = e.box();
                          e.api.qpMaybe("MOSS Image"); return [mid, e.box()]; });
run("after_reload", () => { const e = on(OPTS.quality_prompts["Pony"].positive + "\n\na cat", "", true);
                            e.api.qpMaybe("ZImageTurbo"); return [e.box(), e.said.slice(-1)[0] || ""]; });
// 1.6.0: own text that already starts with the advised tags (a dropped picture's prompt, say) gets no block in front of it
const NOOB = OPTS.quality_prompts["NoobAI"], own = (name, base, pos, neg, before) => run(name, () => { const e = on(pos, neg, before !== false);
  e.api.qpMaybe(base); return [e.box(), e.said.slice(-1)[0] || ""]; });
own("has_all", "Illustrious", "Masterpiece, best quality, good quality, 1girl, PRIVATE", "");
own("has_most", "Anima", "best quality, score_7, 1girl, PRIVATE. Safe.", "");
own("has_one", "Illustrious", "masterpiece, 1girl, PRIVATE", "");
own("has_late", "Illustrious", "1girl, a, b, c, d, e, f, masterpiece, best quality, good quality", "");
own("has_negative", "NoobAI", "a cat", NOOB.negative + ", PRIVATE");
own("has_before_off", "Illustrious", "masterpiece, best quality, good quality, 1girl", "", false);
run("has_after_block", () => { const e = on("masterpiece, best quality, good quality, 1girl", "", true); e.api.qpMaybe("NoobAI"); const mid = e.box()[0];
                               e.api.qpMaybe("Illustrious"); return [e.box(), e.said.slice(-1)[0] || "", mid]; });
run("has_switch", () => { const e = on("masterpiece, best quality, good quality, 1girl", "", true); e.api.qpMaybe("Illustrious"); const il = e.box()[0];
                          e.api.qpMaybe("Pony"); const pony = e.box()[0]; e.api.qpMaybe("Illustrious"); return [il, pony, e.box()[0], e.said.slice(-1)[0] || ""]; });
run("has_ticks", () => { const e = env("masterpiece, best quality, good quality, 1girl", "", true); e.api.qpMaybe("Illustrious"); e.tick(true); e.tick(false); e.tick(true); return e.box()[0]; });
console.log(JSON.stringify(out));
""" % (json.dumps(QP), json.dumps({"quality_prompts": sm.QUALITY_PROMPTS,
                                    "prompt_defaults": {"positive": D["positive"], "negative": D["negative"]}}))
    f = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
    f.write(harness)
    f.close()
    r = subprocess.run([node, f.name], capture_output=True, text=True, timeout=60)
    res = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-300:]}
    IL = sm.QUALITY_PROMPTS["Illustrious"]["positive"]
    check(res.get("empty") == IL and res.get("default") == IL and res.get("own_before") == IL + "\n\na cat",
          "ticking on fills in at once for the loaded checkpoint: an empty box, the default, own text with the advice "
          "first: %r" % {k: res.get(k) for k in ("empty", "default", "own_before", "error")})
    oa = res.get("own_after") or [[None, None], ""]
    check(oa[0] == ["a cat", "my neg"] and "Put them before my own text" in oa[1] and "already has your own text" in oa[1]
          and "negative prompt" in oa[1],
          "with 'before' off and own text, both boxes stay as they are and the message says why and what to switch on: %r" % oa)
    check(res.get("on_off_on") == [IL + "\n\na cat", IL + "\n\na cat", IL + "\n\na cat"]
          and res.get("subtick") == [IL + "\n\na cat", IL + "\n\na cat"] and res.get("off_untick") == "a cat",
          "on, off and on again does not stack; unticking and the sub-tick change nothing: %r"
          % {k: res.get(k) for k in ("on_off_on", "subtick", "off_untick")})
    # 8. 0.99.2 (the author, 13 December 2026): with the tick on, a model that advises nothing for a box, or has no
    # entry, takes out SMACLE's own advised block of any base model (never the user's text; an edited block stays)
    NB, NN = sm.QUALITY_PROMPTS["NoobAI"]["positive"], sm.QUALITY_PROMPTS["NoobAI"]["negative"]
    PB = sm.QUALITY_PROMPTS["Pony"]["positive"]
    nm = res.get("noob_moss") or [None, None, ""]
    check(nm[0] == [NB + "\n\na cat", NN + "\n\nmy neg"] and nm[1] == ["a cat", "my neg"]
          and "Took the advised block of NoobAI out of the prompt (your own text stays)." in nm[2]
          and "Took the advised block out of the negative prompt (your own text stays)." in nm[2] and "emptied" not in nm[2],
          "NoobAI to MOSS Image: both of SMACLE's blocks go, the user's own text stays, and the message says so: %r" % nm)
    # 1.0.0 (the author, 13 December 2026, seen with 0.99.2): no "nothing to fill in" in front of what was taken out,
    # and no "(your own text stays)" when the box ended up empty
    ob = res.get("only_block_said") or ""
    check("nothing to fill in" not in nm[2] and "nothing to fill in" not in ob
          and "Took the advised block of NoobAI out of the prompt." in ob
          and "Took the advised block out of the negative prompt." in ob and "your own text stays" not in ob,
          "the status line does not contradict itself: %r / %r" % (nm[2], ob))
    pz, ar = res.get("pony_zimage") or [None, ""], res.get("after_reload") or [None, ""]
    check(pz[0] == ["a cat", ""] and "Took the advised block of Pony out of the prompt" in pz[1]
          and ar[0] == ["a cat", ""] and "Took the advised block of Pony out of the prompt" in ar[1],
          "Pony to a model without advice (Z-Image): Pony's block goes, also one put there before the page was reloaded: "
          "%r %r" % (pz, ar))
    check(res.get("only_block") == ["", ""] and res.get("edited") == "masterpiece, best quality\n\na cat"
          and res.get("tick_off") == [[NB + "\n\na cat", NN + "\n\nmy neg"], [NB + "\n\na cat", NN + "\n\nmy neg"]],
          "only a block: the box ends empty; a block the user edited stays; with the tick off nothing changes: %r"
          % {k: res.get(k) for k in ("only_block", "edited", "tick_off")})
    IL = sm.QUALITY_PROMPTS["Illustrious"]["positive"]
    check(res.get("back_to_il") == [IL + "\n\na cat", "my neg"]
          and res.get("before_off") == [["a cat", NN], ["a cat", ""]],
          "Illustrious after that fills in again without stacking; with 'before' off the box with own text stays and "
          "the block that was put in goes: %r" % {k: res.get(k) for k in ("back_to_il", "before_off")})
    check(res.get("no_advice") == ["a cat", "neg"] and res.get("unknown") == ["a cat", "neg"]
          and res.get("change_still") == IL + "\n\na cat",
          "no advice for the base, or an unknown base: nothing happens and nothing fails; a base change still fills in: %r"
          % {k: res.get(k) for k in ("no_advice", "unknown", "change_still")})
    # 9. 1.6.0 (the author, 27 December 2026): own text that already starts with the advised tags does not get them twice
    has = lambda k: res.get(k) if isinstance(res.get(k), list) else [["", ""], ""]
    allof, most = has("has_all"), has("has_most")
    check(allof == [["Masterpiece, best quality, good quality, 1girl, PRIVATE", ""],
                    "Your prompt already starts with the tags advised for Illustrious, so nothing was added to it."],
          "own text that starts with the advised tags gets no second block, and the message says why: %r" % allof)
    check(most[0][0] == "best quality, score_7, 1girl, PRIVATE. Safe." and "already starts with tags advised for Anima" in most[1]
          and most[1].endswith("Advised, but not in your text: newest.") and "PRIVATE" not in most[1],
          "with only a part of them it names the advised tags that are missing, and nothing of the user's text: %r" % most)
    check(has("has_one")[0][0] == IL + "\n\nmasterpiece, 1girl, PRIVATE" and has("has_late")[0][0].startswith(IL + "\n\n1girl, a,"),
          "one advised tag, or the tags far into the text, is not enough: the block goes in front as before: %r" % [has("has_one"), has("has_late")])
    neg = has("has_negative")
    check(neg[0] == [NB + "\n\na cat", NN + ", PRIVATE"] and "Your negative prompt already starts with the tags" in neg[1] and "PRIVATE" not in neg[1],
          "each box for itself: the prompt is filled in, a negative prompt that has the tags is left alone: %r" % neg)
    check(has("has_before_off")[0][0] == "masterpiece, best quality, good quality, 1girl" and "already has your own text" in has("has_before_off")[1],
          "with 'before' off own text is left alone, as before: %r" % has("has_before_off"))
    late = has("has_after_block")
    check(late[2:] == [NB + "\n\nmasterpiece, best quality, good quality, 1girl"] and late[0][0] == "masterpiece, best quality, good quality, 1girl" and "Took the advised block of NoobAI out of the prompt" in late[1]
          and "already starts with the tags advised for Illustrious" in late[1], "the block of another base goes, and no new one comes: %r" % late)
    text, sw = "masterpiece, best quality, good quality, 1girl", has("has_switch")
    check(sw[:3] == [text, PB + "\n\n" + text, text] and res.get("has_ticks") == text,
          "to Pony and back, and the tick off and on: Pony's block comes and goes, nothing stacks: %r %r" % (sw, res.get("has_ticks")))

finish()
