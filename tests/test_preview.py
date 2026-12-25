"""The live preview on SMACLE Generate's stage (0.99.1). Seen on video by the author on 13 December 2026: after a job
ended, a late live-preview picture could take the finished image's place, so the click to see it full size did nothing.
The real showPreview() and show() of the page run in node with a small fake page: a fake stage, a fake Image whose
onload is fired by hand, and timers that run when the test says so. A real browser's timing is not reproduced here;
the order of events is set by hand."""
import json
import shutil
import subprocess
import tempfile

from _helpers import check, finish, fresh_home, load

fresh_home()
sm = load()
G = sm.GEN_PAGE


def js_function(src, name):
    i = src.index("function " + name + "(")
    depth, j = 0, src.index("{", i)
    for k in range(j, len(src)):
        depth += {"{": 1, "}": -1}.get(src[k], 0)
        if depth == 0:
            return src[i:k + 1]


node = shutil.which("node")
if not node:
    print("     (skipped: node is not installed here, so the stage was not run)")
    finish()

code = js_function(G, "showPreview") + "\n" + js_function(G, "show")
if "let stageGen" in G:
    line = G[G.index("let stageGen"):]
    code = line[:line.index("\n")] + "\n" + code

HARNESS = r"""
const SRC = %s;
function env(mode) {
  const timers = [], images = [];
  function el(tag, src) {
    const e = {tagName: tag, src: src || "", className: "", style: {}, title: "", parent: null,
               remove() { if (this.parent) { const c = this.parent.children; const i = c.indexOf(this); if (i >= 0) c.splice(i, 1); } this.parent = null; }};
    return e;
  }
  const stage = {children: [],
    set innerHTML(h) { this.children.forEach(c => c.parent = null); this.children = [];
      const m = /<img src="([^"]*)"(?: title="([^"]*)")?/.exec(h || "");
      if (m) { const e = el("IMG", m[1]); e.title = m[2] || ""; e.parent = this; this.children.push(e); } },
    appendChild(e) { if (e.parent) e.remove(); e.parent = this; this.children.push(e); },
    querySelector(sel) { return sel === "img.live" ? (this.children.find(c => (" " + c.className + " ").includes(" live ")) || null) : null; }};
  const fixed = {stage, info: {textContent: ""}, reuse: {disabled: false}};
  const document = {getElementById: id => fixed[id], querySelectorAll: () => []};
  function Image() { const e = el("IMG"); images.push(e); return e; }
  const setTimeout = (fn, ms) => { timers.push(fn); return timers.length; };
  const f = new Function("document", "Image", "setTimeout", "previewModeStart",
    "let previewMode = previewModeStart, selected = null;\n" + SRC + "\nreturn {showPreview, show};");
  const api = f(document, Image, setTimeout, mode);
  return {api, stage, images, load(i) { images[i].onload(); }, runTimers() { while (timers.length) timers.shift()(); },
          what() { return stage.children.map(c => (c.src.includes("/api/gen/image") ? "image:" : "preview:") + c.src.split("=").pop()
                                                   + (c.className ? "[" + c.className + "]" : "")); }};
}
const out = {};
function run(name, fn) { try { out[name] = fn(); } catch (e) { out[name] = "error: " + e.message; } }
const R = p => ({path: p, seed: 1});
// (a) a preview asked for while the job runs, then the finished image, then the late preview arrives
run("late", () => { const e = env("calm"); e.api.showPreview("/api/gen/preview?seq=7"); e.api.show(R("done.png"));
                    e.load(0); e.runTimers(); return e.what(); });
// (b) a new job: the stage still shows the previous finished image, and the first preview must replace it
run("new_job", () => { const e = env("calm"); e.api.show(R("before.png")); e.api.showPreview("/api/gen/preview?seq=1");
                       e.load(0); e.runTimers(); return e.what(); });
// (c) calm: two previews fade one into the other, and the old one goes once its timer runs
run("fade", () => { const e = env("calm"); e.api.showPreview("/api/gen/preview?seq=1"); e.load(0);
                    e.api.showPreview("/api/gen/preview?seq=2"); e.load(1); const during = e.what();
                    const pos = e.images[1].style.position; e.runTimers(); return [during, pos, e.what(), e.images[1].style.position]; });
// (c2) the fade's timer runs after the finished image was shown: it must not take that image away
run("fade_then_show", () => { const e = env("calm"); e.api.showPreview("/api/gen/preview?seq=1"); e.load(0);
                              e.api.showPreview("/api/gen/preview?seq=2"); e.load(1); e.api.show(R("done.png"));
                              e.runTimers(); return e.what(); });
// (d) a thumbnail clicked while a job runs: the preview already on its way is dropped, a later one shows as before
run("thumb", () => { const e = env("calm"); e.api.showPreview("/api/gen/preview?seq=3"); e.api.show(R("older.png"));
                     e.load(0); const after = e.what(); e.api.showPreview("/api/gen/preview?seq=4"); e.load(1); e.runTimers();
                     return [after, e.what()]; });
// off: no preview at all, as before
run("off", () => { const e = env("off"); e.api.show(R("before.png")); e.api.showPreview("/api/gen/preview?seq=1"); e.load(0);
                   return e.what(); });
console.log(JSON.stringify(out));
""" % json.dumps(code)

f = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
f.write(HARNESS)
f.close()
r = subprocess.run([node, f.name], capture_output=True, text=True, timeout=60)
res = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-400:]}

img = lambda p: "image:" + p
check(res.get("late") == [img("done.png")],
      "a live preview that arrives after the finished image is shown is dropped: the finished image stays (%r)"
      % res.get("late", res.get("error")))
check(res.get("new_job") == ["preview:1[live]"],
      "the first preview of a new job still replaces the previous finished image (%r)" % res.get("new_job"))
check(res.get("fade") == [["preview:1[live]", "preview:2[live fade]"], "absolute", ["preview:2[live fade]"], ""],
      "calm: the new preview fades in over the old one, and the old one goes when its timer runs (%r)" % res.get("fade"))
check(res.get("fade_then_show") == [img("done.png")],
      "the fade's timer, run after the finished image was shown, leaves that image alone (%r)" % res.get("fade_then_show"))
check(res.get("thumb") == [[img("older.png")], ["preview:4[live]"]],
      "a thumbnail clicked during a job: the preview already on its way is dropped, a later one shows as before (%r)"
      % res.get("thumb"))
check(res.get("off") == [img("before.png")], "with the live preview off nothing replaces the image (%r)" % res.get("off"))
check('title="Click to see it full size"' in G and 'img.src.indexOf("/api/gen/image") < 0' in G,
      "the finished image says it can be clicked, and the full-size view opens only finished images")

# 1.1.3: Generate's two layouts do not overlap. Between 901 and 980 px it had one column in a page that could not scroll,
# so the prompt and the image could not be reached (seen in a headless browser at 940 px).
import re
one_col = [int(n) for n in re.findall(r"@media \(max-width: (\d+)px\) \{ \.grid \{ grid-template-columns: minmax\(0, 1fr\); \} \}", sm.GEN_PAGE)]
fixed = [int(n) for n in re.findall(r"@media \(min-width: (\d+)px\) \{\s*html, body \{ height:100%; overflow:hidden; \}", sm.GEN_PAGE)]
check(len(one_col) == len(fixed) == 1 and fixed[0] == one_col[0] + 1,
      "the page stops scrolling only where the two columns begin: one column up to %r px, fixed from %r px" % (one_col, fixed))
finish()
