"""Sets of models (0.76.0): the ticked models saved under a name and ticked again with one click; one set can be
ticked by itself on a new instance (the author, 28 November 2026). Nothing is downloaded by itself. No instance and no
network: the model list lives in the settings, the instance the list is about is a fake."""
from _helpers import check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
sm.get_instances = lambda: []
target = {"id": None}
sm._model_target = lambda: target["id"]


def entry(i, selected):
    return {"id": i, "name": "model " + i, "filename": i + ".safetensors", "category": "StableDiffusion",
            "source": "civitai", "url": "https://civitai.com/api/download/models/" + i, "selected": selected}


def ticked():
    return sorted(m["id"] for m in sm._models() if m.get("selected"))


def refused(fn, body):
    try:
        fn(body)
    except sm.UiError as err:
        return str(err)
    return None


sm.set_settings(models=[entry("a", True), entry("b", True), entry("c", False), entry("d", False)])

# saving
msg = sm.ui_models_set_save({"name": "  Anima   models "})
sets = sm.load_settings()["model_sets"]
check(sets == [{"name": "Anima models", "ids": ["a", "b"]}] and sm.load_settings()["standard_set"] == "Anima models"
      and "new instance" in msg,
      "the ticked models are saved under the name; the first set is the one for new instances: %r" % msg)
sm.ui_models_select_all({"selected": False})
sm.ui_models_keep({"keep": ["c"], "ids": ["c"]})
sm.ui_models_set_save({"name": "SDXL"})
check(sm.load_settings()["standard_set"] == "Anima models" and len(sm.load_settings()["model_sets"]) == 2,
      "a second set does not take over the one for new instances")
check(refused(sm.ui_models_set_save, {"name": "   "}) and refused(sm.ui_models_set_save, {"name": "x" * 41}),
      "a set needs a name of at most 40 characters")
sm.ui_models_select_all({"selected": False})
check(refused(sm.ui_models_set_save, {"name": "Empty"}) and len(sm.load_settings()["model_sets"]) == 2,
      "nothing ticked: no set is saved")

# ticking a set
msg = sm.ui_models_set_apply({"name": "Anima models"})
check(ticked() == ["a", "b"] and "Download selected" in msg, "a set ticks exactly its models: %r" % msg)
sm.ui_models_keep({"keep": ["d"], "ids": ["d"]})
sm.ui_models_set_save({"name": "SDXL"})
check([s["ids"] for s in sm.load_settings()["model_sets"] if s["name"] == "SDXL"] == [["a", "b", "d"]],
      "saving under an existing name replaces that set")
sm.set_settings(models=[m for m in sm._models() if m["id"] != "b"])
msg = sm.ui_models_set_apply({"name": "Anima models"})
check(ticked() == ["a"] and "no longer in your list" in msg, "a model removed from the list is left out: %r" % msg)
state = sm.ui_models_state()["sets"]
check(state == [{"name": "Anima models", "count": 1, "ids": ["a"], "standard": True},
               {"name": "SDXL", "count": 2, "ids": ["a", "d"], "standard": False}],
      "the screen gets each set with its number of models and which one is for new instances: %r" % state)

# the set for new instances
sm.ui_models_set_standard({"name": "SDXL", "on": True})
check(sm.load_settings()["standard_set"] == "SDXL", "another set can be chosen for new instances (one at a time)")
sm.ui_models_set_standard({"name": "SDXL", "on": False})
check(sm.load_settings()["standard_set"] == "", "or none")
check(refused(sm.ui_models_set_standard, {"name": "Gone", "on": True}), "a set that does not exist cannot be chosen")
# 0.77.4 (the author's video, 29 November 2026): ticking it for one set took it away from the other without a word, so
# it looked as if the tick was not kept. Still one set at a time (the author's choice: clearer, if less intuitive), but
# the message says which set lost it, and the screen says which set has it now.
sm.ui_models_set_standard({"name": "Anima models", "on": True})
msg = sm.ui_models_set_standard({"name": "SDXL", "on": True})
check(sm.load_settings()["standard_set"] == "SDXL" and "is now the default set for new instances" in msg and 'instead of "Anima models"' in msg,
      "choosing another set for new instances says which set no longer is: %r" % msg)
msg = sm.ui_models_set_standard({"name": "SDXL", "on": True})
check("instead of" not in msg, "choosing the same set again names no other: %r" % msg)
check("Default set for new instances" in sm.UI_PAGE and 'id="m-set-std-now"' in sm.UI_PAGE
      and "takes it away from the other set" in sm.UI_PAGE,
      "the screen calls it the default set, and shows which set has it now when another set is chosen in the list")

# a new instance: the chosen set is ticked, and nothing is downloaded
calls = []
sm.ui_models_download = lambda body: calls.append(body)
sm.set_settings(instances_seen=["1"])
sm.ui_models_select_all({"selected": False})
target["id"] = "2"
first = sm.ui_models_state()["first_look"]
msg = sm.ui_models_seen({"instance": "2"})
check(first and ticked() == ["a", "d"] and '"SDXL" is ticked' in (msg or "") and not calls,
      "on a new instance the chosen set is ticked and the screen says so; nothing is downloaded: %r" % msg)
sm.ui_models_select_all({"selected": False})
check(sm.ui_models_seen({"instance": "2"}) is None and ticked() == [], "only once per instance")
sm.ui_models_set_delete({"name": "SDXL"})
target["id"] = "3"
msg = sm.ui_models_seen({"instance": "3"})
check(ticked() == [] and sm.load_settings()["standard_set"] == "" and "ticked" not in (msg or "x"),
      "deleting the chosen set: a new instance only switches the filter, nothing is ticked: %r" % msg)

# the screen
check('id="m-set"' in sm.UI_PAGE and "Save as set" in sm.UI_PAGE and "Default set for new instances" in sm.UI_PAGE
      and "esc(x.name)" in sm.UI_PAGE, "the main screen has the sets row, and shows set names escaped")
# 0.76.1 (seen on a real instance, 28 November 2026): models already on the instance have a greyed-out tick box, so
# they never got into a set. Now "Save as set" takes them along, and a set can be changed afterwards.
sm.set_settings(models=[entry("a", False), entry("b", False), entry("c", True), entry("d", False)], model_sets=[],
                standard_set="", instances_seen=["7"])
target["id"] = "7"
with sm._dl_lock:
    sm._dl["present"] = {"7": {"a", "b"}}
msg = sm.ui_models_set_save({"name": "Mine"})
check([s["ids"] for s in sm.load_settings()["model_sets"]] == [["a", "b", "c"]] and "2 on the instance" in msg,
      "a set takes the ticked models and every model of the list on this instance: %r" % msg)
sm.ui_models_keep({"keep": ["a"], "ids": ["a"]})            # a hidden tick, as 0.66.0 keeps it
sm.ui_models_select_all({"selected": True, "ids": ["c", "d"]})
check(ticked() == ["a", "c", "d"], "Select all ticks the models not on the instance and keeps the others' ticks: %r" % ticked())
msg = sm.ui_models_set_save({"name": "Mine", "ids": ["b", "d", "gone"]})
check([s["ids"] for s in sm.load_settings()["model_sets"]] == [["b", "d"]] and ticked() == ["a", "c", "d"],
      "a set can be changed afterwards (also leaving out a model on the instance); ticks stay as they were: %r" % msg)
sm.ui_models_set_save({"name": "Mine too", "ids": ["a"]})
check(len(sm.load_settings()["model_sets"]) == 2, "or saved under a new name")
check(refused(sm.ui_models_set_save, {"name": "Empty", "ids": []}), "a changed set needs at least one model")
check("Change this set" in sm.UI_PAGE and "mEdit" in sm.UI_PAGE, "the main screen has a way to change a set")
# 0.76.2 (seen on a real instance, 28 November 2026): "Tick this set" changed nothing you could see for a model on the
# instance, because its greyed-out box never showed a tick. Now it shows one (greyed out) when the model is ticked.
check('disabled\' + (m.selected ? " checked" : "")' in sm.UI_PAGE and "Change this set" in sm.UI_PAGE,
      "a greyed-out box shows its tick when the model is ticked (in a set), and says how to change it")
# 0.76.3: the model section's tick boxes half as large again (the author: clearer); only there
check("#models input[type=checkbox] { width:20px; height:20px;" in sm.UI_PAGE and "#models input" not in sm.GEN_PAGE,
      "the tick boxes in the main screen's model section are 20 pixels (13 elsewhere)")
# 0.76.4 (the author, 28 November 2026): with Show on "all" the list is about your whole selection, not this instance,
# so a model on the instance has a normal (blue) tick box there; Select all then ticks those too
check('mHere(m) && mFilter !== "all"' in sm.UI_PAGE and 'mFilter === "all" || (m.status !== "present"' in sm.UI_PAGE,
      "with Show: all a model on the instance can be ticked, and Select all ticks it too; otherwise greyed out as before")
# 0.76.5 (the author, 28 November 2026): long model names made rows tall and hard to scan; at most 60 characters on
# at most two lines, a long file name shortened in the middle, the full text in the tooltip
check("function shortText(" in sm.UI_PAGE and "function shortFile(" in sm.UI_PAGE and "shortText(m.name, 60)" in sm.UI_PAGE
      and "-webkit-line-clamp:2" in sm.UI_PAGE and "grid-template-columns:26px" in sm.UI_PAGE,
      "the model list shortens long names and file names, with the full text in the tooltip")
# a set can always be changed, also without an instance (the author, 28 November 2026): nothing about it needs one
target["id"] = None
sm.ui_models_set_save({"name": "Offline", "ids": ["a", "c"]})
sm.ui_models_set_save({"name": "Offline", "ids": ["c"]})
check([s["ids"] for s in sm.load_settings()["model_sets"] if s["name"] == "Offline"] == [["c"]]
      and any(x["name"] == "Offline" for x in sm.ui_models_state()["sets"]),
      "a set is saved, changed and shown without any instance")
# 0.76.6 (seen by the author, 28 November 2026): changing a set with Show on "on the instance" and no instance showed
# an empty list, so the set's models could not be seen. While a set is changed, the whole list is shown, the set's
# models first; the Show filter comes back afterwards.
check('const view = mEdit ? "all" : mFilter' in sm.UI_PAGE and "mEdit.first.has" in sm.UI_PAGE
      and 'getElementById("m-filter").disabled = !!mEdit' in sm.UI_PAGE,
      "while a set is changed the whole list is shown, the set's models first, and the Show filter waits")
# 0.77.3 (the author, 29 November 2026): "show fewer, but include selected": folded in, the list shows the first 10
# and every ticked model after them too (while a set is changed: every model of the set), beyond the usual limit
check("const ticked = m => mEdit ? mEdit.ids.has(m.id) : !!m.selected" in sm.UI_PAGE
      and "ordered.filter((m, i) => i < 10 || ticked(m))" in sm.UI_PAGE and "ticked further down" in sm.UI_PAGE,
      "folded in, the list keeps every ticked model, also past the first 10, and says how many")
# 0.79.0 (the author, 29 November 2026: "a text filter; with 2000 models you want to find a 'Cat Tower' easily"):
# a search box over the model list. Select all and Deselect all work on what it shows.
sm.set_settings(models=[entry("a", True), entry("b", True), entry("c", True)], model_sets=[], standard_set="")
target["id"] = None
sm.ui_models_select_all({"selected": False, "ids": ["b"]})
check(ticked() == ["a", "c"], "Deselect all with a search on unticks only the models it shows: %r" % ticked())
sm.ui_models_select_all({"selected": False})
check(ticked() == [], "without a search Deselect all unticks everything, as before")
check('id="m-search"' in sm.UI_PAGE and "function mFound(" in sm.UI_PAGE and ".filter(m => mFound(m, words))" in sm.UI_PAGE
      and "selected: false, ids:" in sm.UI_PAGE,
      "the main screen has a search box over the model list, and Select all / Deselect all follow it")
check("mSearch = \"\"; document.getElementById(\"m-search\").value = \"\"" in sm.UI_PAGE and 'mFilterSet("all")' in sm.UI_PAGE,
      "adding a link clears the search and sets Show to all, so the new model is always in sight")
# 0.82.3 (the author, 3 December 2026: the list did not show where a model comes from): a small label under the size,
# "Civitai", "Hugging Face" or the host of any other link, also found by the search box. Under the size, so the file
# name keeps its width (on the file name's line it pushed the end of long names out of view).
rows = sm.ui_models_state()["models"]
check(len(rows) == 3 and all("source" in r and "url" in r for r in rows), "every row sent to the screen says where the model comes from")
check('if (m.source === "civitai") return "Civitai";' in sm.UI_PAGE and 'if (m.source === "hf") return "Hugging Face";' in sm.UI_PAGE
      and "new URL(m.url).hostname" in sm.UI_PAGE and '\'<br><span class="m-src" title="Downloaded from \'' in sm.UI_PAGE
      and "m.base, m.category, mSource(m)]" in sm.UI_PAGE and "m-src" not in sm.GEN_PAGE,
      "each row shows a small source label under its size, and the search box finds it")
check("esc(mSource(m))" in sm.UI_PAGE and "esc(mSource(m, true))" in sm.UI_PAGE, "the label is escaped (a link's host is the user's text)")
finish()
