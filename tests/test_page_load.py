"""What the pages do by themselves when they open, and the order of the main screen (1.9.0): SMACLE Generate's card "Get
models from Civitai" asks Civitai nothing before a click or a change in that card; the main screen says what the look-up
of checkpoints is; "Your instances" stands above Set-up, unless something of the set-up is still missing. Civitai and
Vast.ai are played; no request leaves this PC. With Playwright and Chromium the pages run in a headless browser."""
import contextlib
import html
import http.server
import io
import json
import re
import threading
from urllib.parse import urlparse

from _helpers import browser_skipped, check, finish, fresh_home, load

HOME = fresh_home()
sm = load()
UI, GEN = sm.UI_PAGE, sm.GEN_PAGE
plain = lambda s: " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())

# 1. The main screen's texts and order, read in the page --------------------------------------------------------------
notice = plain(UI[UI.index('id="id-notice"') - 5:UI.index("Got it</button>")].split(">", 1)[1])
label = plain(UI[UI.index('id="aid-on"'):].split("<span>", 1)[1].split("</span>", 1)[0])
check("Stability Matrix" not in notice and "New:" not in notice, "the notice no longer says \"New:\" or names Stability Matrix")
check(all(w in notice for w in ("part of how SMACLE works", "starting settings", "fingerprint", "not the file itself", "Civitai token",
                                "switch it off")),
      "the notice says why SMACLE looks checkpoints up, what is sent, when the token is, and that it can be off: %r" % notice)
check("part of how SMACLE works" in label and "fingerprint" in label,
      "the switch itself says why it is on, as the notice goes away: %r" % label)
heads = [plain(h) for h in re.findall(r"<h2[^>]*>(.*?)</h2>", UI[UI.index("<main>"):UI.index("<script>")])]
check(heads[:6] == ["Costs", "Your instances", "Set-up", "Automatic stop", "ComfyUI extras", "Models"],
      "the page comes with \"Your instances\" above Set-up, so nothing moves when the set-up is complete: %r" % heads)

# 2. The server's side of the Civitai card ----------------------------------------------------------------------------
asked = []


def fake_web(url, method="GET", token="", follow=True):
    asked.append(url)
    if "/enums" in url:
        return 200, {}, json.dumps({"BaseModel": ["Anima", "Pony", "Rare Base"], "ModelType": ["Checkpoint", "LORA", "VAE"]}).encode()
    if "/api/v1/models?" in url:
        name = "A favourite" if "favorites=true" in url else "A search result"
        return 200, {}, json.dumps({"items": [{"id": 1, "name": name, "type": "LORA", "modelVersions": [
            {"id": 2, "baseModel": "Anima", "files": [{"primary": True, "sizeKB": 10}],
             "images": [{"type": "image", "url": "https://image.civitai.com/x/original=true/1.jpeg"}]}]}], "metadata": {}}).encode()
    return 503, {}, b""


sm._web = fake_web
try:
    local = sm.UI_ACTIONS["civitai-bases"]({"local": True})
except Exception as err:
    local = {"error": str(err)}
check(not asked and local.get("site") == "civitai.com" and local.get("popular") and local.get("types"),
      "the lists for the card can be had without asking Civitai")
sm.UI_ACTIONS["civitai-bases"]({})
full = sm.UI_ACTIONS["civitai-bases"]({"local": True})
check(len(asked) == 1 and "Rare Base" in full["other"], "Civitai's own lists are asked once and then remembered")
sm._base_models["list"] = None

# 3. In a browser -----------------------------------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
    browser_skipped("Playwright is not installed here, so the pages were not opened in a browser")

SETUP = {"api_key": True, "key_in_project_folder": False, "ssh_key": True, "ssh_tools": True, "ssh_hint": ""}
sm.ui_setup_state = lambda: dict(SETUP)
sm.ui_instances = lambda: []
sm.get_instances = lambda: []
sm.ui_gen_options = lambda: {"checkpoints": ["a.safetensors"], "loras": [], "samplers": ["euler"], "schedulers": ["simple"],
                             "text_encoders": [], "te_types": [], "vaes": [], "upscalers": [], "embeddings": [],
                             "settings": dict(sm.GEN_DEFAULTS), "known": {}, "lora_info": {}, "compare_tests": [], "turbo_words": []}
sm.comfy_answers = lambda *a, **k: True
sm.call = lambda *a, **k: {}
sm._gpu_info, sm._attention = lambda: None, lambda: None
# an entry from an old list, without a model number: SMACLE looks that up at Civitai when the list is asked for
sm.set_settings(disclaimer_accepted=True, models=[{"id": "1", "source": "civitai", "category": "Lora", "filename": "old.safetensors", "name": "old",
                         "url": "https://civitai.com/api/download/models/5"}])

ORDER = "[...document.querySelectorAll('main > section h2')].filter(h => h.offsetParent).map(h => h.textContent)"


def order_is(page, *names):
    try:
        page.wait_for_function("names => { const o = %s.filter(n => names.includes(n)); return o.join() === names.join(); }" % ORDER,
                               arg=list(names), timeout=4000)
        return True
    except Exception:
        return False


if sync_playwright:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), sm.UiHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root, results, browser, why = "http://127.0.0.1:%d" % server.server_port, [], None, ""
    note = lambda ok, text: results.append((ok, text))
    with sync_playwright() as pw, contextlib.redirect_stdout(io.StringIO()):
        try:
            browser = pw.chromium.launch()
        except Exception as err:
            why = str(err).split("\n")[0]
        if browser:
            errors, outside = [], []

            def fresh(path, before=""):
                """A new browser profile on one page; anything that is not this PC is noted and stopped."""
                context = browser.new_context(viewport={"width": 1300, "height": 900})
                context.set_default_timeout(6000)
                context.route(lambda url: not url.startswith(root), lambda route: (outside.append(route.request.url), route.abort()))
                if before:
                    context.add_init_script(before)
                page = context.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                asked.clear(), outside.clear()
                sm._base_models["list"] = None
                sm._ids_filling.update(busy=False, tried=set())
                page.goto(root + path)
                return page

            def tried(what, fn):
                """One group of checks: an older page that lacks something gives a FAIL here, not a stop."""
                try:
                    fn()
                except Exception as err:
                    note(False, "%s: stopped: %s" % (what, str(err).split("\n")[0]))

            LISTED = "name => document.getElementById('gm-list').textContent.includes(name)"
            BASE = "try { localStorage.setItem('smacle-base', 'Rare Base') } catch (e) {}"

            def generate(token):
                if token:
                    sm.write_private(sm.TOKEN_FILES["civitai"], "t" * 20)
                page = fresh("/generate", BASE)
                page.wait_for_function("document.getElementById('steps').value !== ''")
                page.wait_for_timeout(1500)
                return page

            def nothing_at_load():
                for token in (False, True):
                    page = generate(token)
                    say = page.inner_text("#gm-list")
                    note(not asked and not outside, "SMACLE Generate opens %s a Civitai key and asks Civitai nothing: %r"
                         % ("with" if token else "without", (asked + outside)[:3]))
                    note("until you click" in say and "My favourites" in say and "Search" in say and "API key" in say,
                         "the card says what a click does: %r" % " ".join(say.split()))
                    page.evaluate("gmState()")
                    page.wait_for_timeout(500)
                    note(not asked, "the card's look at running downloads stays on this PC: %r" % asked[:2])
                    page.context.close()

            def favourites():
                page = generate(True)
                page.click("#gm-tab-fav")
                page.wait_for_function(LISTED, arg="A favourite")
                urls = [u for u in asked if "/models?" in u]
                note(len(urls) == 1 and "favorites=true" in urls[0] and "baseModels=Rare+Base" in urls[0]
                     and page.input_value("#gm-base") == "Rare Base",
                     "My favourites: one question, with the base model remembered from before: %r" % urls)
                page.wait_for_timeout(200)
                # the host itself, read as a URL (not a substring): a URL with image.civitai.com elsewhere is not one
                note(any(urlparse(u).hostname == "image.civitai.com" for u in outside), "its small pictures come after the click")
                note(sum("/enums" in u for u in asked) == 1 and "VAE" in page.inner_text("#gm-type"),
                     "Civitai's lists of base models and types come with the first click, once")
                page.click("#gm-tab-search")
                page.wait_for_function(LISTED, arg="A search result")
                note("A favourite" not in page.inner_text("#gm-list") and page.is_visible("#gm-q"), "Search replaces the favourites")
                page.fill("#gm-q", "fox")
                page.press("#gm-q", "Enter")
                page.wait_for_timeout(600)
                note("query=fox" in asked[-1] and sum("/enums" in u for u in asked) == 1, "a typed search goes out as before: %r" % asked[-1])
                page.context.close()

            def first_action():
                page = generate(True)
                page.fill("#gm-q", "fox")
                page.click("#gm-search button")
                page.wait_for_function(LISTED, arg="A search result")
                urls = [u for u in asked if "/models?" in u]
                note(len(urls) == 1 and "query=fox" in urls[0], "typing a search as the first thing asks only that: %r" % urls)
                page.context.close()
                page = generate(True)
                page.select_option("#gm-site", "civitai.green")
                page.wait_for_function(LISTED, arg="A favourite")
                note(asked and all(u.startswith("https://civitai.green/") for u in asked), "another site as the first thing: only that site is asked")
                sm.set_settings(civitai_site="civitai.com")
                page.context.close()
                page = generate(True)
                page.select_option("#gm-base", "Pony")
                page.wait_for_function(LISTED, arg="A favourite")
                note("baseModels=Pony" in asked[-1] and page.input_value("#gm-base") == "Pony", "a base model as the first thing: used, and it stays chosen")
                page.context.close()

            def lists_fail():
                sm._web = lambda url, *a, **k: (asked.append(url), (503, {}, b""))[1] if "/enums" in url else fake_web(url, *a, **k)
                try:
                    page = generate(True)
                    page.click("#gm-tab-fav")
                    page.wait_for_function(LISTED, arg="A favourite")
                    note("baseModels=Rare+Base" in asked[-1] and page.input_value("#gm-base") == "Rare Base",
                         "Civitai's list of base models does not come: the one you had chosen is still used, not dropped without a word")
                    page.context.close()
                finally:
                    sm._web = fake_web

            def two_clicks():
                page = generate(True)
                page.evaluate("document.getElementById('gm-tab-fav').click(); document.getElementById('gm-tab-search').click()")
                page.wait_for_function(LISTED, arg="A search result")
                page.wait_for_timeout(400)
                note(page.inner_text("#gm-list").count("A search result") == 1 and "A favourite" not in page.inner_text("#gm-list"),
                     "two quick clicks: the last one counts, nothing is listed twice")
                page.context.close()

            def main_order():
                for what, change in (("no API key", {"api_key": False}), ("no SSH key", {"ssh_key": False}), ("no ssh tools", {"ssh_tools": False})):
                    SETUP.update({"api_key": True, "ssh_key": True, "ssh_tools": True})
                    SETUP.update(change)
                    page = fresh("/")
                    note(order_is(page, "Set-up", "Your instances", "Automatic stop", "ComfyUI extras", "Models"),
                         "%s: Set-up stands above Your instances: %r" % (what, page.evaluate(ORDER)))
                    SETUP.update({"api_key": True, "ssh_key": True, "ssh_tools": True})
                    page.evaluate("refresh()")
                    note(order_is(page, "Your instances", "Set-up", "Automatic stop", "ComfyUI extras", "Models"),
                         "%s, then put right: Your instances goes to the top: %r" % (what, page.evaluate(ORDER)))
                    page.context.close()

            def main_steady():
                page = fresh("/", "window.moved = 0; addEventListener('DOMContentLoaded', () => new MutationObserver(l => l.forEach(m => "
                             "m.addedNodes.forEach(n => { if (n.id === 'setup') window.moved++; }))).observe(document.querySelector('main'), {childList: true}))")
                page.wait_for_function("state && state.setup")
                page.evaluate("refresh()")
                page.wait_for_timeout(300)
                note(order_is(page, "Your instances", "Set-up", "Automatic stop") and page.evaluate("window.moved") == 0,
                     "set-up complete: Your instances first, and no card moved while loading")
                page.context.close()

            for what, fn in (("at load", nothing_at_load), ("favourites", favourites), ("first action", first_action), ("no lists", lists_fail), ("two clicks", two_clicks),
                             ("order", main_order), ("steady", main_steady)):
                tried(what, fn)
            note(not errors, "no script errors on the pages: %r" % errors[:2])
            browser.close()
    for ok, text in results:
        check(ok, text)
    if not browser:
        browser_skipped(why)
finish()
