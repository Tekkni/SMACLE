"""Tips, settings and test prompts for six base models (0.97.0): Illustrious, Anima, Pony, NoobAI, Krea 2 and MOSS Image.
Text checks of the page and checks of the shipped data; nothing goes to the internet, no instance."""
import re

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()
G = sm.GEN_PAGE
SIX = ["Illustrious", "Anima", "Pony", "NoobAI", "Krea 2", "MOSS Image"]

# 1. A tip block with a source for each of the six; the developer's view: which known base models have none
tips = getattr(sm, "COMPARE_TIPS", {})
have = [b for b in SIX if b in tips and tips[b].get("src") and tips[b].get("lines")]
missing = [b for b in sm.POPULAR_BASES if b not in tips]
check(have == SIX, "a tip block with a source for each of the six base models (have: %s)" % have)
print("     (for developers) popular base models without a tip block of their own: %s" % (", ".join(missing) or "none"))
neutral = getattr(sm, "COMPARE_TIP_NEUTRAL", [])
check(neutral and any("page" in line for line in neutral) and "Other / not sure" in G and "Tips for:" in G,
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
    check(('"%s": [' % name) in G and src in G, "settings for %s, with its model card %s" % (name, src))
check(re.search(r"/\^Krea", G) and re.search(r"/\^MOSS", G) and "/krea2/" in G and "/moss/" in G,
      "Krea 2 and MOSS are recognised by their base model's name, and their text encoder type suggested")

# 5. (live test of 0.97.0, the author) "Tips for:" offers only bases that matter: those of the ticked checkpoints,
# else those in the model list, else all six; always "Other / not sure" and the current choice. A text check of the
# page (not run in a browser): the list comes from cmpBases(), ticking a checkpoint redraws the card, the default
# falls back to the first base offered, and the general tip no longer names Anima.
check("function cmpBases" in G and "Object.keys(tips).map(k =>" not in G
      and 'data-kind="\' + kind + \'"' in G and "kind === \"checkpoints\" ? \"compareOpen()\" : \"compareEstimate()\"" in G,
      "the list of bases comes from cmpBases(), and ticking a checkpoint redraws the card")
check("offered.includes(screen)" in G and "offered[0]" in G,
      "by default the screen's model's base, or the first base offered when that one is not in the list")
check("for Anima: Anima's own checkpoint" not in G
      and "<b>Tip:</b> tick the base model as well, as a reference, and use the base model's settings above." in G,
      "the general tip names no base model; the block per base model has the specifics")

finish()
