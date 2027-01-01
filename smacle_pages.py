"""
SMACLE's pages - the five HTML pages of SMACLE's screen (main screen, SMACLE Generate, the comparison, the logs page
and the easter egg), with the JavaScript and CSS inside them.
Copyright (C) 2026 TheTekknician. Licensed under the GNU Affero General Public License v3 (see LICENSE).

Nothing in this file is logic: only text constants, which smacle.py imports under the same names and fills in before
it serves them (the __TOKEN__, __SESSION__, __VERSION__, __DISCLAIMER__ and __KOFI__ placeholders). Moved here word for
word from smacle.py in 0.98.3, so smacle.py is easier to read; keep this file next to smacle.py. Standard library only
(nothing is imported at all).
"""


# An easter egg (0.70.0; the author's wish, 22 Nov 2026): `smacle.bat -tekk` opens a little snake game next to the
# screen. It runs in the browser on this PC only: no instance, no cost. Calm on purpose (rule 10): it moves in steps,
# nothing flashes, and the game-over notice simply appears.
LOGS_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE logs</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui, "Segoe UI", sans-serif; }
  main { max-width:1200px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:22px; margin:4px 0 2px; }
  .sub { color:var(--muted); margin:0 0 14px; font-size:13px; }
  a { color:var(--accent); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .grow { flex:1 1 220px; }
  .muted { color:var(--muted); font-size:13px; }
  .bad { color:var(--bad); }
  button { font:inherit; font-size:13px; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:4px 10px; cursor:pointer; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(460px, 1fr)); gap:14px; margin-top:14px; }
  .wide { grid-column:1 / -1; }
  .pane h2 { font-size:15px; margin:0; }
  .pane .about { margin:2px 0 8px; }
  pre.log { margin:0; height:300px; overflow:auto; background:var(--bg); border:1px solid var(--line); border-radius:7px;
            padding:8px 10px; font:12px/1.45 ui-monospace, Consolas, "Cascadia Mono", monospace;
            white-space:pre-wrap; overflow-wrap:anywhere; }
  .wide pre.log { height:380px; }
  footer { color:var(--muted); font-size:12px; margin-top:18px; border-top:1px solid var(--line); padding-top:10px; }
  @media (max-width:520px) { .grid { grid-template-columns:1fr; } }
</style>
</head>
<body>
<main>
  <h1>SMACLE logs</h1>
  <p class="sub">version __VERSION__ &middot; <a href="/">Main SMACLE screen</a></p>
  <div class="card">
    <div class="row">
      <label class="row" style="gap:6px"><input type="checkbox" id="pause"> Pause updates</label>
      <button onclick="refreshAll(true)">Refresh now</button>
      <span class="muted grow" id="status">Loading…</span>
    </div>
    <p class="muted" style="margin:8px 0 0">SMACLE's own log is updated every 3 seconds, the instance's logs every 15
      seconds, and only while this page is in view. Each box keeps your place when you scroll up; at the bottom it
      follows the newest lines. Logs can contain instance numbers, addresses and model names: read them before you
      share them. Tokens and keys are shown as [hidden], your prompts as &lt;prompt&gt;.</p>
  </div>
  <div class="grid" id="panes"></div>
  <footer>__DISCLAIMER__</footer>
</main>
<script>
const TOKEN = "__TOKEN__";
const SESSION = "__SESSION__";
async function act(name, body) {
  const r = await fetch("/api/" + name, { method: "POST",
    headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body || {}) });
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  const j = await r.json();
  if (!j.ok) throw new Error(j.error);
  return j.result;
}
const panes = {};
function pane(key, title, about, wide) {
  if (panes[key]) return panes[key];
  const card = document.createElement("section");
  card.className = "card pane" + (wide ? " wide" : "");
  const head = document.createElement("div"); head.className = "row";
  const h = document.createElement("h2"); h.className = "grow"; h.textContent = title;
  const copy = document.createElement("button"); copy.textContent = "Copy";
  const end = document.createElement("button"); end.textContent = "To the newest";
  head.append(h, copy, end);
  const p = document.createElement("div"); p.className = "muted about"; p.textContent = about;
  const pre = document.createElement("pre"); pre.className = "log"; pre.textContent = "…";
  copy.onclick = () => navigator.clipboard.writeText(pre.textContent).then(() => { copy.textContent = "Copied"; setTimeout(() => copy.textContent = "Copy", 1500); }, () => {});
  end.onclick = () => { pre.scrollTop = pre.scrollHeight; };
  card.append(head, p, pre);
  document.getElementById("panes").appendChild(card);
  return (panes[key] = { card, pre });
}
function setText(key, text) {
  const pre = panes[key].pre;
  const atEnd = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 30 || pre.textContent === "…";
  if (pre.textContent !== text) { pre.textContent = text; if (atEnd) pre.scrollTop = pre.scrollHeight; }
}
function dropInstancePanes(keep) {
  for (const key of Object.keys(panes))
    if (key.startsWith("i:") && !keep.has(key)) { panes[key].card.remove(); delete panes[key]; }
}
let localAt = "", instAt = "", instProblem = "";
function showStatus() {
  document.getElementById("status").innerHTML = (localAt ? "This PC: " + localAt : "") +
    (instAt ? " &middot; instance: " + instAt : "") + (instProblem ? ' &middot; <span class="bad"></span>' : "");
  if (instProblem) document.querySelector("#status .bad").textContent = instProblem;
}
async function loadLocal() {
  pane("local", "SMACLE on this PC", "SMACLE's own log (terminal.txt next to smacle.py): what it did, and why something did not work.", true);
  try {
    const r = await act("logs-local");
    setText("local", r.text || r.note || "(empty)");
    localAt = new Date().toLocaleTimeString();
  } catch (e) { localAt = "no answer (" + e.message + ")"; }
  showStatus();
}
async function loadInstance() {
  try {
    const r = await act("logs-instance");
    if (!r.instance) {
      dropInstancePanes(new Set(["i:none"]));
      pane("i:none", "The instance", "The logs on the rented machine.", true);
      setText("i:none", r.note);
    } else {
      const keep = new Set(r.sections.map(s => "i:" + s.key));
      dropInstancePanes(keep);
      for (const s of r.sections) {
        pane("i:" + s.key, s.title, s.about, s.key === "comfyui");
        setText("i:" + s.key, s.text || "(empty)");
      }
    }
    instAt = new Date().toLocaleTimeString() + (r.instance ? " (instance " + r.instance + ")" : "");
    instProblem = "";
  } catch (e) { instProblem = e.message + " The boxes show the last answer."; }
  showStatus();
}
let tick = 0;
async function refreshAll(force) {
  if (!force && (document.hidden || document.getElementById("pause").checked)) return;
  tick += 1;
  await loadLocal();
  if (force || tick === 1 || tick % 5 === 0) await loadInstance();
}
refreshAll(true);
setInterval(() => refreshAll(false), 3000);
</script>
</body>
</html>
"""


# The comparison's own screen (0.87.1, the author: in Generate's right-hand column the grid did not fit). Opened with
# a button in Generate, in a tab of its own; since 1.3.0 a comparison is set up here as well.
COMPARE_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE comparison</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; --tip:#1d5fd1; --tipbg:#e9f1ff; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; --tip:#4aa3ff; --tipbg:#14263d; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui, "Segoe UI", sans-serif; }
  main { margin:0 auto; padding:14px clamp(14px, 1.6vw, 40px) 48px; }   /* 1.3.0: the whole width of the window */
  h2 { font-size:15px; margin:0 0 6px; }
  /* 1.3.0: setting up, in three columns next to each other on a wide window */
  .cols { display:grid; grid-template-columns:minmax(0, 1.35fr) minmax(0, 1fr) minmax(0, .85fr); gap:24px; align-items:start; margin-top:10px; }
  @media (max-width: 1150px) { .cols { grid-template-columns:minmax(0, 1fr); } }
  .opt { display:flex; gap:6px; align-items:flex-start; margin:3px 0; overflow-wrap:anywhere; }
  .opt > input { flex:none; margin-top:5px; }
  .small { font-size:12px; }
  .warn { color:var(--warn); } .bad { color:var(--bad); }
  .warnbox { border:1px solid var(--warn); border-radius:8px; padding:8px 10px; margin:8px 0; font-size:13px; }
  /* 1.5.0 (the author: "you read past it easily"): a hint that costs something when it is missed is framed in bright blue until
     "Got it" (tipOnce); after that it stands there in its quiet style. Amber, red and green have their own meaning already. */
  .hint { color:var(--muted); font-size:13px; margin:8px 0; }
  .hint.tip { color:var(--ink); border:2px solid var(--tip); background:var(--tipbg); border-radius:8px; padding:8px 10px; }
  .hint .gotit { border-color:var(--tip); color:var(--tip); font-weight:600; margin-top:6px; display:block; }
  #drop-zone, #drop-zone.tip { border:2px dashed var(--muted); border-radius:10px; padding:12px 14px; text-align:center; }
  #drop-zone b { color:var(--ink); font-size:14px; } #drop-zone .gotit { margin:6px auto 0; }
  #drop-zone.tip { border-color:var(--tip); }
  .dragging #drop-zone { border-style:solid; border-color:var(--tip); background:var(--tipbg); color:var(--ink); }
  .sets label { white-space:nowrap; } .sets input[type=number] { width:64px; }
  .sets :disabled { opacity:.5; }
  /* 1.8.0: the page's own settings: short lines, and what is seldom needed folded */
  .line { display:flex; flex-wrap:wrap; gap:6px 10px; align-items:center; margin:6px 0; font-size:13px; }
  .line > .name { flex:0 0 90px; color:var(--muted); } .line select.wide { flex:1 1 160px; min-width:0; }
  .line input[type=range] { flex:1 1 110px; min-width:0; } .line .num { width:76px; }
  .fold { border-top:1px solid var(--line); padding:7px 0; margin:0; } .fold > summary { font-size:13px; }
  .fold .pass { border-left:2px solid var(--line); padding-left:10px; margin:8px 0; }
  .lora { border-bottom:1px solid var(--line); padding-bottom:4px; }
  textarea { font:inherit; font-size:13px; width:100%; display:block; border:1px solid var(--line); border-radius:7px; padding:6px 8px;
             background:var(--bg); color:var(--ink); resize:vertical; margin:2px 0 6px; }
  select, input[type=number], input[type=text] { font:inherit; font-size:13px; border:1px solid var(--line); border-radius:7px; padding:3px 6px; background:var(--bg);
             color:var(--ink); max-width:100%; }
  input[type=number] { width:70px; }
  summary { cursor:pointer; }
  .grp { border:1px solid var(--line); border-radius:8px; padding:7px 10px; margin:6px 0; }
  .grp > summary { font-size:14px; } .grp > summary input { vertical-align:-2px; }
  .sub { margin:4px 0; }
  .parts { display:flex; flex-wrap:wrap; gap:6px 14px; margin:6px 0; font-size:13px; }
  .parts select { max-width:260px; }
  .listhead { color:var(--muted); margin-top:8px; font-size:12px; text-transform:uppercase; letter-spacing:.04em; }
  .tagframe { font-size:11px; color:var(--muted); border:1px solid var(--line); border-radius:4px; padding:0 4px; white-space:nowrap; }
  pre { white-space:pre-wrap; overflow-wrap:anywhere; font:12px/1.45 ui-monospace, Consolas, monospace; background:var(--bg); border-radius:6px;
        padding:6px 8px; margin:2px 0 8px; }
  .facts td { padding:1px 14px 1px 0; vertical-align:top; font-size:13px; overflow-wrap:anywhere; }
  button.primary { background:var(--accent); border-color:var(--accent); color:var(--card); padding:6px 16px; font-size:14px; }
  #grid td.na, #grid th.na { width:96px; min-width:96px; max-width:96px; color:var(--muted); font-size:12px; font-weight:normal; overflow-wrap:anywhere; text-align:left; }
  #grid td.na { border-left:1px dashed var(--line); }
  h1 { font-size:22px; margin:4px 0 2px; }
  .sub { color:var(--muted); margin:0 0 14px; font-size:13px; }
  a { color:var(--accent); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; margin-bottom:14px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .grow { flex:1 1 220px; }
  .muted { color:var(--muted); font-size:13px; }
  button { font:inherit; font-size:13px; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:4px 10px; cursor:pointer; }
  /* 1.4.0: a checkpoint list in as many columns as fit */
  .names { columns:300px; column-gap:22px; } .names .opt { break-inside:avoid; }
  #grid { overflow-x:auto; }
  #grid .tables { display:flex; gap:26px; width:max-content; min-width:100%; justify-content:center; align-items:flex-start; }
  #grid .tables.below { flex-direction:column; align-items:center; }
  #grid h3 { font-size:14px; margin:0 0 2px; text-align:center; overflow-wrap:anywhere; }
  #grid table { border-collapse:collapse; margin:0 auto; }
  #grid .gap { width:22px; min-width:22px; padding:0; }
  #grid tr.first td { padding-top:22px; }
  #grid th { padding:4px; text-align:center; font-size:18px; }
  #grid th .name { font-weight:normal; font-size:12px; color:var(--muted); overflow-wrap:anywhere; }
  #grid td { padding:4px; vertical-align:top; }
  #grid td.seed { color:var(--muted); font-size:12px; padding-right:8px; width:120px; min-width:120px; max-width:120px; overflow-wrap:anywhere; }
  #grid td.seed b { color:var(--ink); font-size:13px; }
  #grid img { display:block; width:100%; border-radius:6px; cursor:zoom-in; }
  #grid img { object-fit:cover; }
  #grid .cell { position:relative; margin:0 auto; }
  #grid .cell.here { box-shadow:0 0 0 4px var(--warn); border-radius:6px; }      /* the one in the full-size view beside the grid */
  #grid .pickable img { cursor:pointer; }
  #grid .full { position:absolute; top:6px; right:6px; background:rgba(0,0,0,.55); color:#fff; border-radius:5px;
                padding:0 7px; text-decoration:none; font-size:15px; line-height:24px; }
  #grid .picked img { outline:4px solid var(--accent); outline-offset:-4px; }
  #grid .badge { position:absolute; left:6px; top:6px; background:var(--accent); color:#fff; border-radius:5px;
                 padding:0 7px; font-size:12px; line-height:22px; }
  /* 1.4.0: the picks and marks in one short table */
  #tally table { border-collapse:collapse; margin:4px 0; font-size:13px; }
  #tally td, #tally th { padding:1px 16px 1px 0; text-align:left; vertical-align:top; overflow-wrap:anywhere; }
  #tally th { color:var(--muted); font-weight:normal; font-size:12px; }
  #tally .part td { padding-top:7px; font-weight:600; }
  #tally .num { white-space:nowrap; }
  button[aria-pressed="true"] { border-color:var(--accent); color:var(--accent); font-weight:600; }
  #legend p { margin:4px 0; font-size:13px; }
  /* 0.92.0: the full-size view with a caption and keys; a red cross per image */
  .lightbox .cap { margin-top:8px; font-size:13px; display:flex; flex-wrap:wrap; gap:6px 12px; align-items:center; }
  .lightbox .keys { color:var(--muted); font-size:12px; margin-top:4px; }
  .lightbox .tag { border-radius:5px; padding:0 7px; color:#fff; font-size:12px; line-height:22px; }
  /* 0.95.0 (the author: "the crosses cover the problem"): an open, numbered ring around the spot, so the flaw stays
     visible; the reason goes in words next to it and under the image */
  .spot { position:absolute; transform:translate(-50%, -50%); width:26px; height:26px; border:3px solid var(--bad);
          border-radius:50%; box-shadow:0 0 0 2px #fff, inset 0 0 0 1px #fff; pointer-events:none; }
  .spot .n { position:absolute; right:-12px; top:-13px; min-width:17px; height:17px; padding:0 4px; border-radius:9px;
             background:var(--bad); color:#fff; font:bold 11px/17px system-ui, sans-serif; text-align:center; font-style:normal; }
  #grid .spot { width:16px; height:16px; border-width:2px; }
  #grid .spot .n { right:-9px; top:-10px; min-width:13px; height:13px; font-size:9px; line-height:13px; padding:0 2px; }
  .lightbox .spot { width:46px; height:46px; pointer-events:auto; cursor:pointer; }
  .lightbox .spot.sel { box-shadow:0 0 0 2px #fff, 0 0 0 5px var(--accent); }
  .spot .w { position:absolute; left:100%; top:50%; transform:translateY(-50%); margin-left:10px; font-size:13px;
             font-weight:600; white-space:nowrap; background:rgba(255,255,255,.9); color:var(--bad); border-radius:4px;
             padding:0 5px; font-style:normal; }
  #grid .spot .w { display:none; }
  .lightbox .stage { position:relative; width:fit-content; margin:0 auto; user-select:none; -webkit-user-select:none; }
  .lightbox .stage img { cursor:crosshair; }
  /* 1.6.0: zoomed in, the image's box stays as it is and cuts off what does not fit, the marks too */
  .lightbox .stage.zoomed { overflow:clip; border-radius:6px; touch-action:none; }
  .lightbox .stage.zoomed img { transform-origin:0 0; cursor:grab; }
  .lightbox .stage.panning, .lightbox .stage.panning img, .lightbox .stage.panning .spot { cursor:grabbing; }
  .lightbox .zoom { display:flex; gap:8px; align-items:center; margin-top:6px; font-size:12px; width:0; min-width:100%; }
  .lightbox .zoom input { flex:0 1 260px; min-width:0; margin:0; }
  /* the caption, the reasons and the keys wrap to the image's width instead of widening the panel */
  .lightbox .cap, .lightbox .keys { width:0; min-width:100%; }
  .lightbox .why { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:6px; width:0; min-width:100%; }
  .lightbox .notes { margin-top:4px; font-size:13px; color:var(--bad); width:0; min-width:100%; min-height:1.5em; }
  #lbword { flex:1 1 220px; max-width:360px; }
  /* 0.89.4 (the author): full size floats over the page, as in SMACLE Generate */
  .lightbox { position:fixed; inset:0; z-index:50; background:rgba(0,0,0,.4); display:flex; align-items:center;
              justify-content:center; }
  .lightbox .panel { position:relative; background:var(--card); border:1px solid var(--line); border-radius:12px;
              padding:10px; box-shadow:0 10px 40px rgba(0,0,0,.45); max-width:92vw; }
  .lightbox:not(.beside) .panel { min-width:min(560px, 92vw); }      /* 1.6.0: room for the text under a standing image, so that all of it fits */
  .lightbox img { max-width:calc(92vw - 20px); max-height:calc(92vh - 245px); height:calc(92vh - 245px); width:auto;
              object-fit:contain; display:block; border-radius:6px; }
  /* 1.4.0: on a wide window it stands beside the grid, which gets the rest of the width (--side: the panel's) */
  .lightbox.beside { inset:8px 12px auto auto; width:var(--side); background:none; z-index:5; }
  .lightbox.beside .panel { width:100%; max-width:none; max-height:calc(100vh - 16px); overflow:auto; }
  .lightbox.beside .stage { width:auto; }
  .lightbox.beside img { width:100%; max-width:100%; height:calc(100vh - 330px); max-height:none; }
  .lightbox.beside .x { top:6px; right:6px; z-index:2; }
  body.beside main { padding-right:calc(var(--side) + 28px); }
  .lightbox .under { display:flex; gap:14px; align-items:flex-start; width:0; min-width:100%; margin-top:8px; }
  .lightbox .under .cap { flex:1 1 auto; width:auto; min-width:0; margin:0; }
  /* where it is in the grid: one small box per image */
  .map { flex:none; display:flex; gap:5px; max-width:50%; }
  .map.below { flex-direction:column; }
  .map .line { display:flex; gap:1px; margin-bottom:1px; } .map .line.first { margin-top:4px; }
  .map i { display:block; width:var(--mw); height:var(--mh); background:var(--muted); opacity:.45; cursor:pointer; }
  .map i.none { opacity:.15; cursor:default; } .map i.pick { background:var(--accent); opacity:1; }
  .map i.now { background:var(--warn); opacity:1; } .map i.sep { width:5px; background:none; cursor:default; }
  .lightbox .x { position:absolute; top:-12px; right:-12px; width:28px; height:28px; border-radius:50%; padding:0;
              line-height:26px; text-align:center; font-size:18px; }
  #steps { margin:8px 0 0; padding-left:20px; font-size:14px; }
  #steps li { margin:3px 0; color:var(--muted); }
  #steps li.now { color:var(--ink); font-weight:600; }
  #steps li.ok { color:var(--ok); }
  button:disabled { opacity:.5; cursor:not-allowed; }
  .wait { border:1px dashed var(--line); border-radius:6px; display:flex; align-items:center; justify-content:center;
          color:var(--muted); font-size:13px; aspect-ratio:var(--ratio, 2 / 3); }
  .wait.none { border:1px dashed var(--muted); text-align:center; padding:0 10px; }
  #grid .cfgval { text-align:center; font-size:12px; color:var(--muted); }
  .ticker { font:12px ui-monospace, Consolas, monospace; color:var(--muted); margin:0 2px; overflow-wrap:anywhere; }
  .ticker b { color:var(--ink); font-weight:600; }
  footer { color:var(--muted); font-size:12px; margin-top:18px; border-top:1px solid var(--line); padding-top:10px; }
</style>
</head>
<body>
<main>
  <h1>SMACLE comparison <span class="muted" style="font-weight:normal">XYZ</span></h1>
  <p class="sub">version __VERSION__ &middot; <a href="/generate">SMACLE Generate</a> &middot; <a href="/">Main SMACLE screen</a></p>
  <div class="card" id="drop-box" role="status" style="display:none"></div>
  <details class="card" id="setup" open><summary><b>Set up a comparison</b>
    <span class="muted">what to compare, the prompts and the settings</span></summary>
    <div class="warnbox" id="notready">Looking for ComfyUI… Open the tunnel to an instance on the main SMACLE screen if this stays here.</div>
    <div id="copy-row" style="display:none; margin-top:8px"><div class="row">
      <button onclick="takeGenerate()" id="take-gen" title="Puts the prompts and the settings SMACLE Generate has now on this page, once. The types' own blocks keep theirs.">Copy Generate's settings and prompts</button>
      <span class="muted grow" id="copy-said" role="status">This page has settings of its own: what you change in SMACLE Generate changes nothing here. SMACLE keeps
        them on this PC, but never your prompts.</span></div></div>
    <div class="cols" id="cols" style="display:none">
      <section>
        <h2>1. What to compare</h2>
        <div class="row">
          <label class="opt"><input type="radio" name="cmp-what" id="cmp-what-ck" value="checkpoints" checked onchange="compareOpen()"> checkpoints</label>
          <label class="opt"><input type="radio" name="cmp-what" id="cmp-what-enc" value="encoders" onchange="compareOpen()"> text encoders</label>
          <label class="opt" title="Every ticked checkpoint with every ticked text encoder"><input type="radio" name="cmp-what"
            id="cmp-what-both" value="both" onchange="compareOpen()"> both, crossed</label>
          <span class="grow"></span>
          <button onclick="reloadOptions()" title="Ask the instance again which checkpoints, text encoders and VAEs it has">Reload the lists</button></div>
        <div class="muted" id="cmp-intro" style="margin:6px 0"></div>
        <div class="hint" id="types-tip"><b>Settings are per type here.</b> Each type below has its own sampler, scheduler, steps, CFG and CLIP skip in
          its own block, and what you see there is what is sent. The size, seed, LoRAs, upscaler and hires fix under 3 go to every type
          (a type with a saved size says so).</div>
        <div id="made-with" style="display:none">
          <div class="line" id="row-model"><label class="name" for="set-model">Checkpoint</label><select id="set-model" class="wide"></select></div>
          <div class="line"><label class="name" for="set-te_type">Encoder type</label><select id="set-te_type" class="wide" title="The kind of model the text encoders are for"></select></div>
          <div class="line"><label class="name" for="set-vae">VAE</label><select id="set-vae" class="wide"></select></div></div>
        <div class="row" id="give-row"><button id="give-all" onclick="giveAll('generate')" title="Puts the sampler, scheduler, steps, CFG and CLIP skip SMACLE Generate has now in every type's block">Give every type Generate's settings</button>
          <button id="give-image" onclick="giveAll('image')" style="display:none" title="Puts the picture's sampler, scheduler, steps, CFG and CLIP skip in every type's block">Give every type the picture's settings</button>
          <span class="muted small grow" id="give-said" role="status"></span></div>
        <div id="plain-cfg" style="display:none">
          <label class="opt" style="margin-top:8px"><input type="checkbox" id="cfg-on" onchange="cfgTick()"> <span><b>CFG in steps</b>: each
            prompt and seed again for every value</span></label>
          <div class="row" id="cfg-row" style="display:none"><label>from <input type="number" id="cfg-from" value="3" min="0.1" max="30" step="0.1" oninput="compareEstimate()"></label>
            <label>to <input type="number" id="cfg-to" value="6" min="0.1" max="30" step="0.1" oninput="compareEstimate()"></label>
            <label>step <input type="number" id="cfg-step" value="1" min="0.05" max="30" step="0.05" oninput="compareEstimate()"></label></div>
          <div class="muted" id="turbo-note" style="display:none; margin:4px 0">Turbo or distilled checkpoints are ticked. They are
            mostly made for a CFG of about 1, so a higher or stepped CFG usually looks bad for them. That is normal; it says little about the checkpoint.</div></div>
        <label class="opt" id="cmp-all-row" style="margin:6px 0"><input type="checkbox" id="cmp-all" onchange="tickAll(this.checked)">
          <b>All checkpoints</b> <span class="muted" id="cmp-all-count"></span></label>
        <div id="cmp-list"></div>
        <details style="margin-top:8px"><summary class="muted">Tips</summary><div class="muted" id="cmp-tip"></div></details>
      </section>
      <section>
        <h2>2. Prompts <span class="muted" style="font-weight:normal">each prompt makes its own rows; up to 6</span></h2>
        <div class="hint" id="drop-zone"><b>Drop a picture here to use its prompt and settings</b><br>A PNG made by SMACLE, ComfyUI or Stability
          Matrix, or one with A1111-style settings inside. Anywhere on this page works too. It is read on this PC only.</div>
        <label class="opt"><input type="checkbox" id="cmp-screen" checked onchange="compareEstimate()"> Your prompt from the Prompt box</label>
        <textarea id="positive" rows="4" autocomplete="off" aria-label="Prompt" placeholder="Prompt" oninput="compareEstimate()"></textarea>
        <label class="muted" for="negative">Negative prompt (goes with every prompt<span id="neg-types">; you can switch it off per type</span>)</label>
        <textarea id="negative" rows="2" autocomplete="off" oninput="compareEstimate()"></textarea>
        <div class="muted" id="from-gen"></div>
        <div class="warnbox" id="own-head" style="display:none"></div>
        <details id="cmp-tests-box" style="margin:8px 0"><summary class="muted">Test prompts from SMACLE: each tests one thing</summary>
          <div class="muted" id="cmp-heads" style="margin:4px 0"></div>
          <div id="cmp-tests"></div>
          <div class="muted" style="margin-top:4px">Written for anime models such as Anima (tags and sentences). "Standing" or
            "lying": the frame a test was written for; in the other frame a head or feet can fall off the edge.</div></details>
        <div id="cmp-frame" style="display:none; margin:6px 0; font-size:13px">
          <div id="cmp-frame-text" style="color:var(--warn)"></div>
          <label class="opt" style="margin-top:4px"><input type="checkbox" id="cmp-own-frame" onchange="compareEstimate()"> Make those in
            their own frame (width and height swapped: the same number of pixels, so the same time)</label></div>
        <label class="muted" for="cmp-own">Own prompts, one per line (optional; not saved)</label>
        <textarea id="cmp-own" rows="2" autocomplete="off" oninput="compareEstimate()"></textarea>
        <details id="preview" ontoggle="drawPreview()"><summary class="muted">See exactly which text will be sent</summary><div id="preview-text"></div></details>
      </section>
      <section>
        <h2>3. Settings</h2>
        <div class="line"><label class="name" for="size-pick">Size</label><select id="size-pick" class="wide" onchange="pickSize()"></select></div>
        <div class="line"><span class="name"></span><input id="set-width" class="num" type="number" min="64" max="4096" step="8" aria-label="Width" title="Width"> &times;
          <input id="set-height" class="num" type="number" min="64" max="4096" step="8" aria-label="Height" title="Height">
          <button onclick="swapSize()" title="Swap width and height">&#8646;</button></div>
        <div class="line"><label class="name" for="set-scale">Scale</label><input id="set-scale" type="range" min="1" max="2" step="0.05"
          title="Makes the image bigger in the same ratio, so there is more room for what you describe"><span id="scale-now" class="muted"></span></div>
        <div id="size-now" class="small"></div>
        <div id="size-types" class="small muted"></div>
        <div class="line" style="margin-top:10px"><label class="name" for="set-seed">First seed</label><input id="set-seed" type="text" inputmode="numeric" style="width:150px" autocomplete="off">
          <button onclick="setField('seed', -1)" title="A new random seed at every Start">Random</button>
          <label>Seeds <select id="cmp-seeds" onchange="fieldChanged()"><option>1</option>
          <option>2</option><option>3</option><option selected>4</option></select></label></div>
        <div class="small muted" id="seed-now"></div>
        <label class="opt" style="margin:8px 0"><input type="checkbox" id="cmp-blind" checked onchange="compareEstimate()"> blind: A, B, C… in a random order</label>
        <details class="fold" id="fold-sampler"><summary><b id="sampler-name">Sampler settings</b> <span class="muted" id="sum-sampler"></span></summary>
          <div class="muted small" id="sampler-who"></div>
          <div class="line"><label class="name" for="set-sampler">Sampler</label><select id="set-sampler" class="wide"></select></div>
          <div class="line"><label class="name" for="set-scheduler">Scheduler</label><select id="set-scheduler" class="wide"></select></div>
          <div class="line"><label class="name" for="set-steps">Steps</label><input id="set-steps" class="num" type="number" min="1" max="150" step="1">
            <label>CFG <input id="set-cfg" class="num" type="number" min="0.1" max="30" step="0.1"></label>
            <label id="row-clip">CLIP skip <select id="set-clip_skip"><option>1</option><option>2</option></select></label></div></details>
        <details class="fold" id="fold-loras"><summary><b>LoRAs</b> <span class="muted" id="sum-loras"></span></summary>
          <div id="loras"></div>
          <button class="small" id="lora-add" onclick="addLora()">+ Add LoRA</button> <span class="muted small" id="lora-said"></span>
          <div class="muted small" style="margin-top:4px">They go to every image. Weight 1 = full strength. Trigger words go in the prompt.</div></details>
        <details class="fold" id="fold-more"><summary><b>Upscaler and hires fix</b> <span class="muted" id="sum-more"></span></summary>
          <div class="line"><label class="name" for="set-upscaler">Upscale with</label><select id="set-upscaler" class="wide"
            title="Enlarges the finished image with an upscale model on the instance. A few seconds more GPU time per image."></select></div>
          <div class="line"><label class="name" for="set-hires_passes">Hires fix</label><select id="set-hires_passes"><option value="0">Off</option>
            <option value="1">1 pass</option><option value="2">2 passes</option></select></div>
          <div id="hires"></div>
          <div class="muted small">Both cost GPU time for every image, and start off each time this page opens. Hires fix enlarges the image and paints it again, for finer detail.</div></details>
        <div class="row" style="margin-top:6px"><label for="cmp-judge">You judge on <span class="muted">(optional)</span></label>
          <input type="text" id="cmp-judge" class="grow" list="cmp-judge-list" maxlength="60" autocomplete="off" placeholder="for example: follows the prompt"
            title="Only a reminder for yourself: it is shown while you pick and next to the result">
          <datalist id="cmp-judge-list"><option value="follows the prompt"></option><option value="looks best"></option><option value="hands and faces"></option></datalist></div>
        <div id="cmp-estimate" style="margin:10px 0"></div>
        <div class="warnbox" id="cmp-warnings" style="display:none"></div>
        <div class="muted" id="cmp-notes"></div>
        <div class="muted small" id="engine-line" style="margin-top:8px"></div>
        <div class="row" style="margin-top:8px"><button class="primary" id="cmp-go" onclick="compareStart()" disabled>Start</button>
          <span class="muted" id="cmp-busy"></span></div>
        <div class="warnbox" id="confirm" style="display:none"><div id="confirm-text"></div>
          <div class="row" style="margin-top:6px"><button class="primary" id="confirm-yes" onclick="compareStart(true)"></button>
            <button onclick="confirmHide()">Not now</button></div></div>
        <div id="cmp-said" class="bad" role="status"></div>
      </section>
    </div>
  </details>
  <div class="card">
    <div class="row"><b class="grow" id="progress">Looking for a comparison…</b>
      <button onclick="stopRun()" id="stoprun" style="display:none" title="Stops only this comparison's own images: what is in already stays, and other jobs on the instance go on">Stop this comparison</button>
      <button onclick="reveal()" id="reveal" style="display:none">Show which is which</button>
      <button class="small" onclick="revealAnyway()" id="reveal-anyway" style="display:none" title="For a comparison you stopped: without a pick in every row">Show the names anyway</button>
      <button onclick="hideNames()" id="hide" style="display:none" title="Blind again: the letters lose their names, and you can pick again">Hide the names again</button>
      <button onclick="saveGrid()" id="save" style="display:none" title="One image of the grid: letters, seeds and CFG steps, names only after Show which is which, no other settings">Save as one image</button>
      <button onclick="saveGrid(true)" id="savejudged" style="display:none" title="The same, with your picks and numbered marks drawn on it and the reasons under each image: to keep, or to hand to someone or to a language model">Save with my picks and marks</button></div>
    <div id="mode" style="margin-top:4px; font-size:14px"></div>
    <ol id="steps" style="display:none"></ol>
    <div class="muted" id="key" style="margin-top:6px"></div>
    <div id="tally" style="margin-top:6px; font-size:14px"></div>
    <div class="muted" id="saved" style="margin-top:4px"></div>
  </div>
  <div class="card" id="sent" style="display:none"></div>
  <div class="card" id="grid-card"><div class="row" id="view" style="display:none; margin-bottom:8px"><span class="muted" id="view-what"></span>
    <button id="view-side" onclick="setView('side')">Side by side</button><button id="view-below" onclick="setView('below')">Below each other</button></div>
    <div id="grid"></div><div id="legend" class="muted"></div></div>
  <div id="ticker" class="ticker"></div>
  <footer>__DISCLAIMER__</footer>
</main>
<script>
const TOKEN = "__TOKEN__";
const SESSION = "__SESSION__";
function esc(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
async function call(path, opts) {
  const r = await fetch(path, opts);
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  const j = await r.json();
  if (!j.ok) throw new Error(j.error);
  return j.result;
}
const act = (name, body) => call("/api/" + name, { method: "POST",
  headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body || {}) });
// ---- Setting up a comparison (on this page since 1.3.0; until then a card in SMACLE Generate) ----
// Outside names (files, types) are only ever put on the page as text (rule 11): el() below makes text nodes.
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k in e && k !== "style" && k !== "list") e[k] = v; else e.setAttribute(k, v); }
  e.append(...kids.filter(k => k !== null && k !== undefined));
  return e;
}
const byId = id => document.getElementById(id);
let opts = null, pageSet = null, picture = null, engine = {}, sizesNow = {}, plan = null, planAt = 0, planTimer = null, wantTimer = null, state = null;
const cmpTicks = { encoders: new Set(), checkpoints: new Set() };
const groups = {};                                       // per type: its text encoder, encoder type, VAE and the two boxes
const boxes = {};                                        // per type: the elements that change after each look at the plan
const FROM_CK = "@checkpoint";

// ---- SMACLE Generate is the engine, not the source (1.8.0) ----
// This page has settings of its own (pageSet), kept by SMACLE on this PC; nothing Generate says changes them, only a click on
// "Copy Generate's settings and prompts" (or a dropped picture) does. Generate's fields come from its open tab when there is one
// (straight from tab to tab, nothing is stored or sent anywhere), else as SMACLE remembers them. What stays Generate's is where the
// images go and what is saved in them (engine): that is only shown here.
const genTab = "BroadcastChannel" in window ? new BroadcastChannel("smacle-generate") : null;
const answered = new Set();                                          // who waits for an answer of Generate's tab
if (genTab) genTab.onmessage = e => {
  if (e.data && e.data.saved) refreshTypes();                       // 1.5.0: settings saved or forgotten in another tab
  if (!e.data || !e.data.settings) return;
  drawEngine(e.data.settings);
  answered.forEach(ok => ok(e.data.settings)); answered.clear();
};
async function latestGenerate() {
  const live = !genTab ? null : await new Promise(ok => { answered.add(ok); genTab.postMessage({ ask: true }); setTimeout(() => ok(null), 300); });
  return live ? { live: true, set: live } : { live: false, set: await act("gen-compare-generate") };
}
window.addEventListener("focus", () => { refreshTypes(); });
function drawEngine(s) {
  engine = { ws_save: !!s.ws_save && !!(!opts || opts.ws_save_available), keep_meta: s.keep_meta !== false, forget_prompt: !!s.forget_prompt };
  byId("engine-line").replaceChildren("Images go " + (engine.ws_save ? "straight to this PC" : "to this PC via the instance") + ", " +
    (engine.keep_meta ? "with the settings and prompt saved inside each one" : "without settings or prompt inside them") + ". Change that in ",
    el("a", { href: "/generate", target: "_blank" }, "SMACLE Generate"), ", under \u201cWhere your images go\u201d.");
}
async function takeGenerate() {
  const at = ++dropCount, said = text => { byId("copy-said").textContent = text; };       // also lets go of a picture still being read
  let got;
  if (!opts) return;
  try { got = await latestGenerate(); } catch (e) { return said("Nothing was copied: " + e.message); }
  if (at !== dropCount) return;                           // a picture was dropped meanwhile
  const s = got.set, type = infoOf(s.model);
  picture = null; dropSay(); byId("give-said").textContent = "";
  fillPrompts(got);
  putFields(Object.fromEntries(PAGE_KEYS.filter(k => k in s).map(k => [k, s[k]])));
  if (type.needs && s.text_encoder) partsFromPage(true);
  foldNow(); showPage(); keepSoon();
  said("Copied from " + (got.live ? "your open SMACLE Generate tab" : "what SMACLE remembers of Generate (no Generate tab is open; upscaler and hires fix are off)") +
    ": the prompts, size, seed, LoRAs, upscaler, hires fix and sampler settings" + (type.needs && s.text_encoder ? ", and the text encoder and VAE for " + type.type : "") +
    "." + (compareWhat() === "checkpoints" ? " Types with sampler settings of their own keep those." : ""));
}
function fillPrompts(got) {
  ["positive", "negative"].forEach(k => { byId(k).value = got.set[k] || ""; });
  byId("from-gen").textContent = got.live ? "Filled in from your open SMACLE Generate tab. It stays as it is here."
    : "Filled in from what SMACLE remembers of Generate (no Generate tab is open). It stays as it is here.";
}

// ---- The page's own settings ----
const PAGE_KEYS = ["width", "height", "scale", "seed", "sampler", "scheduler", "steps", "cfg", "clip_skip", "model", "text_encoder", "te_type", "vae", "upscaler", "hires_passes", "hires", "loras"];
const SIMPLE = PAGE_KEYS.filter(k => !["text_encoder", "hires", "loras"].includes(k));      // one box each, "set-" and its name
const PRESETS = [["1024 x 1024 (SDXL square)",1024,1024],["832 x 1216 (SDXL portrait)",832,1216],
  ["896 x 1152 (SDXL portrait)",896,1152],["768 x 1344 (SDXL tall)",768,1344],["1216 x 832 (SDXL landscape)",1216,832],
  ["1152 x 896 (SDXL landscape)",1152,896],["1344 x 768 (SDXL wide)",1344,768],["512 x 512 (SD 1.5)",512,512],
  ["512 x 768 (SD 1.5 portrait)",512,768],["768 x 512 (SD 1.5 landscape)",768,512]];
const has = (list, v) => (list || []).includes(v);
// A list with the value that is set; one this instance does not have stays visible as such, and is never sent
function fillList(box, list, value, first) {
  box.replaceChildren(...first.map(([v, t]) => el("option", { value: v }, t)), ...(list || []).map(v => el("option", { value: v }, v)));
  if (value && !has(list, value) && !first.some(([v]) => v === value)) box.append(el("option", { value }, value + " (not on this instance)"));
  box.value = value || "";
  if (box.selectedIndex < 0) box.selectedIndex = 0;
}
function drawFields() {
  const s = pageSet, choose = [["", "Choose\u2026"]];
  fillList(byId("set-model"), opts.checkpoints, s.model, choose); fillList(byId("set-te_type"), opts.te_types, s.te_type, choose);
  fillList(byId("set-vae"), opts.vaes, s.vae, [["", "From the checkpoint"]]);
  fillList(byId("set-sampler"), opts.samplers, s.sampler, choose); fillList(byId("set-scheduler"), opts.schedulers, s.scheduler, choose);
  fillList(byId("set-upscaler"), opts.upscalers, s.upscaler, [["", "none"]]);
  ["width", "height", "scale", "seed", "steps", "cfg", "clip_skip", "hires_passes"].forEach(k => { byId("set-" + k).value = String(s[k]); });
  drawLoras(); drawHires(); drawTexts();
}
function putFields(values) {
  Object.assign(pageSet, values);
  pageSet.loras = (pageSet.loras || []).map(l => ({ name: String(l.name), weight: l.weight }));
  pageSet.hires = [0, 1].map(i => Object.assign({ upscaler: "", factor: 1.25, denoise: 0.3, steps: "", cfg: "" }, (pageSet.hires || [])[i]));
  drawFields();
}
function setField(key, value) { pageSet[key] = value; if (byId("set-" + key)) byId("set-" + key).value = String(value); fieldChanged(); }
function fieldChanged() { drawTexts(); refreshGroups(); keepSoon(); compareEstimate(); }
SIMPLE.forEach(k => { const box = byId("set-" + k); box[box.tagName === "SELECT" ? "onchange" : "oninput"] = () => { pageSet[k] = box.value; fieldChanged(); }; });
byId("size-pick").replaceChildren(el("option", { value: "" }, "Own size"), ...PRESETS.map(p => el("option", { value: p[1] + "x" + p[2] }, p[0])));
function pickSize() { const p = PRESETS.find(x => x[1] + "x" + x[2] === byId("size-pick").value); if (p) setSize(p[1], p[2]); }
function setSize(w, h) { pageSet.height = h; byId("set-height").value = h; setField("width", w); }
function swapSize() { setSize(pageSet.height, pageSet.width); }
// The real size, as gen_size and hires_passes in smacle.py work it out (and scaleText and hiresText in Generate's page)
const bigger = (n, by) => Math.max(64, Math.round(n * by / 16) * 16), sizeWord = (w, h) => w + " \u00d7 " + h;
function realSizes() {
  const s = pageSet, by = Number(s.scale) || 1, side = n => by <= 1 ? n : bigger(n, by), w = side(parseInt(s.width, 10)), h = side(parseInt(s.height, 10));
  if (!(w > 0 && h > 0)) return [];
  const out = [[w, h]];
  s.hires.slice(0, Number(s.hires_passes) || 0).forEach(p => { const [a, b] = out[out.length - 1]; out.push([bigger(a, Number(p.factor) || 1), bigger(b, Number(p.factor) || 1)]); });
  return out;
}
function drawTexts() {
  const s = pageSet, what = compareWhat(), sizes = realSizes(), scale = Number(s.scale) || 1, big = sizes.some(x => Math.max(...x) > 4096), n = Number(s.hires_passes) || 0;
  byId("size-pick").value = s.width + "x" + s.height; if (byId("size-pick").selectedIndex < 0) byId("size-pick").value = "";
  byId("scale-now").textContent = "\u00d7" + scale.toFixed(2);
  const line = byId("size-now"); line.className = big || scale > 1 ? "small warn" : "small";
  line.replaceChildren(...(!sizes.length ? ["Fill in a width and a height."] : ["Images are made at ", el("b", {}, sizeWord(...sizes[0])), " (" + (sizes[0][0] * sizes[0][1] / 1e6).toFixed(1) + " MP)" +
    (scale > 1 ? ": Scale is \u00d7" + scale.toFixed(2) + ", so not " + sizeWord(s.width, s.height) : "") + sizes.slice(1).map((x, i) => ", hires pass " + (i + 1) + " makes that " + sizeWord(...x)).join("") +
    (s.upscaler ? ", then enlarged by the upscaler" : "") + "." + (big ? " Too big: at most 4096 per side." : scale >= 1.5 - 1e-9 ? " From about \u00d71.5 many models start to repeat things, such as a second figure." : "")]));
  const seed = String(s.seed).trim(), count = Number(byId("cmp-seeds").value), more = count > 1 ? ", and the " + (count - 1 === 1 ? "one" : count - 1) + " after it" : "";
  byId("seed-now").textContent = seed === "" || seed === "-1" ? "-1 = a new random seed at every Start" + more + "." : "Every column gets seed " + seed + more + ".";
  byId("sampler-name").textContent = what === "checkpoints" ? "Shared sampler settings" : "Sampler settings";
  byId("sum-sampler").textContent = setText(s);
  byId("sum-loras").textContent = s.loras.length ? s.loras.map(l => l.name.split(/[\\/]/).pop().replace(/\.safetensors$/, "") + " " + l.weight).join(", ") : "none";
  byId("sum-more").textContent = [n ? "hires fix, " + n + (n === 1 ? " pass" : " passes") : "", s.upscaler ? "upscaled with " + s.upscaler : ""].filter(Boolean).join(" \u00b7 ") || "off";
  document.querySelectorAll("#hires .pass").forEach((box, i) => { box.style.display = i < n ? "" : "none";
    box.querySelectorAll("output").forEach(o => { o.textContent = (o.dataset.k === "factor" ? "\u00d7" : "") + Number(s.hires[i][o.dataset.k]).toFixed(2); }); });
}
function drawHires() {
  byId("hires").replaceChildren(...[0, 1].map(i => { const p = pageSet.hires[i], set = (k, v) => { p[k] = v; fieldChanged(); };
    const up = el("select", { className: "wide", title: "Enlarges the image before it is painted again; none = plainly" }), slide = (k, min, max, step) => { const e = el("input", { type: "range", min, max, step }), o = el("output"); o.dataset.k = e.dataset.k = k;
      e.value = p[k]; e.oninput = () => set(k, Number(e.value)); return [e, o]; };
    fillList(up, opts.upscalers, p.upscaler, [["", "none: plainly"]]); up.onchange = () => set("upscaler", up.value);
    const own = (k, least, most, by) => { const e = el("input", { type: "number", className: "num", min: least, max: most, step: by, placeholder: "same" }); e.value = p[k]; e.dataset.k = k; e.oninput = () => set(k, e.value.trim()); return e; };
    return el("div", { className: "pass" }, el("b", { className: "small" }, "Pass " + (i + 1)), el("div", { className: "line" }, el("span", { className: "name" }, "Upscaler"), up),
      el("div", { className: "line" }, el("span", { className: "name" }, "Upscale by"), ...slide("factor", 1, 2, 0.05)),
      el("div", { className: "line", title: "How much is painted again: low keeps the image and adds detail, high changes more" }, el("span", { className: "name" }, "Denoise"), ...slide("denoise", 0.05, 1, 0.01)),
      el("div", { className: "line", title: "Empty: the same as the image itself gets" }, el("span", { className: "name" }, "Steps"), own("steps", 1, 150, 1), el("label", {}, "CFG ", own("cfg", 0.1, 30, 0.1)))); }));
}
function drawLoras() {
  const list = pageSet.loras;
  byId("lora-add").disabled = !(opts.loras || []).length; byId("lora-said").textContent = (opts.loras || []).length ? "" : "There are no LoRAs on the instance.";
  byId("loras").replaceChildren(...list.map((l, i) => { const pick = el("select", { className: "wide", "aria-label": "LoRA " + (i + 1) }), there = has(opts.loras, l.name);
    fillList(pick, opts.loras, l.name, []); pick.onchange = () => { l.name = pick.value; drawLoras(); fieldChanged(); };
    const weight = el("input", { type: "number", className: "num", min: -100, max: 100, step: 0.05, title: "Weight", "aria-label": "Weight" }); weight.value = l.weight; weight.oninput = () => { l.weight = weight.value; fieldChanged(); };
    const away = el("button", { className: "small", title: "Remove this LoRA" }, "\u00d7"); away.onclick = () => { list.splice(i, 1); drawLoras(); fieldChanged(); };
    const words = (((opts.lora_info || {})[l.name.split(/[\\/]/).pop()] || {}).triggers || []).join(", ");
    return el("div", { className: "lora" }, el("div", { className: "line" }, pick, weight, away), !there ? el("div", { className: "warn small" }, "Not on this instance, so it is not used.") : words ? el("div", { className: "muted small" }, "Trigger words: " + words) : null); }));
}
function addLora() { pageSet.loras.push({ name: opts.loras[0], weight: 1 }); drawLoras(); fieldChanged(); }
function foldNow() { byId("fold-loras").open = pageSet.loras.length > 0; byId("fold-more").open = !!pageSet.upscaler || Number(pageSet.hires_passes) > 0; }
// SMACLE keeps these on this PC a moment after a change, and at Start. No prompt is among them: PAGE_KEYS has none (rule 5)
let keepTimer = null;
function keepBody() { return Object.assign(Object.fromEntries(PAGE_KEYS.map(k => [k, pageSet[k]])), { seeds: byId("cmp-seeds").value,
  parts: Object.fromEntries(Object.entries(groups).filter(([, g]) => g.text_encoder || g.te_type || g.vae).map(([t, g]) => [t, { text_encoder: g.text_encoder, te_type: g.te_type, vae: g.vae }])) }); }
function keepSoon() { clearTimeout(keepTimer); keepTimer = setTimeout(keepNow, 400); }
function keepNow() {
  clearTimeout(keepTimer); keepTimer = null;
  return fetch("/api/gen-compare-keep", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(keepBody()) }).catch(() => {});
}
window.addEventListener("pagehide", () => { if (keepTimer) keepNow(); });
// What the server could not say as clearly: what is still to be chosen or filled in under 3
function pageGap() {
  const s = pageSet, what = compareWhat(), seed = String(s.seed).trim(), missing = (list, v, word, empty) => !v && !empty ? "Choose " + word + "." : v && !has(list, v) ? v + " is not on this instance: choose " + word + "." : "";
  const parts = what === "checkpoints" ? "" : (what === "encoders" ? missing(opts.checkpoints, s.model, "the checkpoint to make them with") : "") || missing(opts.te_types, s.te_type, "the encoder type") || missing(opts.vaes, s.vae, "a VAE", true) ||
    missing(opts.samplers, s.sampler, "a sampler under Sampler settings") || missing(opts.schedulers, s.scheduler, "a scheduler under Sampler settings");
  if (parts) return parts;
  const steps = Number(s.steps), cfg = Number(s.cfg);
  if (!(Number.isInteger(steps) && steps >= 1 && steps <= 150 && cfg > 0 && cfg <= 30)) return "Under \u201c" + byId("sampler-name").textContent + "\u201d: steps must be a whole number from 1 to 150, and CFG above 0 and at most 30.";
  if (!(seed === "" || seed === "-1" || (/^\d{1,20}$/.test(seed) && BigInt(seed) < 2n ** 64n - 4n))) return "The first seed must be a whole number, or -1 for a random one.";
  if (s.loras.some(l => String(l.weight).trim() === "" || !Number.isFinite(Number(l.weight)))) return "Fill in a weight for every LoRA.";
  return "";
}
function pageSettings() {
  const s = pageSet, there = (list, v) => has(list, v) ? v : "";
  return Object.assign(Object.fromEntries(PAGE_KEYS.map(k => [k, s[k]])), engine, { seed: String(s.seed).trim() || -1, scale: Number(s.scale), clip_skip: Number(s.clip_skip), hires_passes: Number(s.hires_passes),
    upscaler: there(opts.upscalers, s.upscaler), hires: s.hires.map(p => Object.assign({}, p, { upscaler: there(opts.upscalers, p.upscaler) })),
    loras: s.loras.filter(l => has(opts.loras, l.name)).map(l => ({ name: l.name, weight: Number(l.weight) })) });
}
function showPage() {
  if (!opts || !pageSet) return;
  byId("give-image").style.display = picture ? "" : "none";
  drawTexts(); refreshGroups(); drawIntro(); compareEstimate();
}

// ---- One-time tips (1.5.0): a bright frame around a hint until "Got it", remembered in this browser only ----
const tipsSeen = {};
function tipOnce(id) {
  const box = byId(id), button = box.querySelector(".gotit"), key = "smacle-tip-" + id;
  try { if (localStorage.getItem(key)) tipsSeen[id] = true; } catch (e) {}
  box.classList.toggle("tip", !tipsSeen[id]);
  if (tipsSeen[id]) { if (button) button.remove(); return; }
  if (button) return;
  const got = el("button", { className: "gotit" }, "Got it");
  got.onclick = () => { tipsSeen[id] = true; try { localStorage.setItem(key, "1"); } catch (e) {} tipOnce(id); };
  box.append(got);
}
["types-tip", "drop-zone"].forEach(tipOnce);

// ---- A picture dropped on this page: its prompt and settings go into the page's own fields, never its checkpoint, text encoder or VAE ----
// It is read in this browser; only its text goes to SMACLE on this PC, which keeps and logs nothing of it.
let dropCount = 0;
function dropSay(...lines) {
  const box = byId("drop-box"), close = el("button", { title: "Close", style: "float:right" }, "\u00d7");
  close.onclick = () => dropSay();
  box.replaceChildren(...(lines.length ? [close, ...lines.filter(x => x)] : []));
  box.style.display = lines.length ? "" : "none";
  if (lines.length) box.scrollIntoView({ block: "nearest" });
}
async function takeImage(file, name) {
  const at = ++dropCount, wrong = text => { if (at === dropCount) dropSay(el("div", { className: "warn" }, text + " Nothing was changed.")); };
  if (!opts || !pageSet) return wrong("Wait until this page has its lists from the instance, then drop it again.");
  let chunks = null, r;
  try { chunks = pngTexts(await file.arrayBuffer()); } catch (e) {}
  if (chunks === null) return wrong("SMACLE reads the settings from PNG images only, and this is not one.");
  if (!chunks.length) return wrong("This image carries no settings: it was saved without them, or by a program that does not write them.");
  try { r = await act("gen-compare-import", { chunks, size: file.size, choices: { loras: opts.loras, samplers: opts.samplers, schedulers: opts.schedulers, upscalers: opts.upscalers || [] } }); }
  catch (e) { return wrong(e.message); }
  if (at !== dropCount) return;                           // another picture, or Generate's fields were taken meanwhile
  const f = r.fields;
  // the image's own size: the scale goes back to 1; its own LoRAs, upscaler and hires fix, or none
  putFields(Object.assign("width" in f ? { scale: 1 } : {}, Object.fromEntries(Object.entries(f).filter(([k]) => PAGE_KEYS.includes(k))), { loras: r.loras }));
  picture = { name: r.blind ? "a picture from this comparison" : name, settings: Object.fromEntries(SET_KEYS.map(k => [k, pageSet[k]])) };
  ["positive", "negative"].forEach(k => { if (k in f) byId(k).value = f[k]; });
  byId("from-gen").textContent = "Filled in from " + picture.name + ".";
  byId("copy-said").textContent = "";
  const none = { "LoRAs": r.loras.length, "hires fix": f.hires_passes, "upscaler": f.upscaler };
  // 1.5.0: checkpoints have their settings per type, and a picture does not change those by itself
  const perType = compareWhat() === "checkpoints", ofType = perType ? Object.values(SET_NAMES) : [], s = picture.settings, given = SET_KEYS.filter(k => k in f).map(k => SET_NAMES[k]);
  const give = el("button", {}, "Give every type the picture's settings"); give.onclick = () => giveAll("image");
  byId("give-said").textContent = "";
  dropSay(el("b", {}, "Settings from the image"), " ", el("span", { className: "muted" }, picture.name),
    r.blind ? el("div", {}, "This comparison is still blind, so only what all its pictures share was filled in: the prompt, the seed and the settings the " +
        "comparison was started with. For this picture's own settings, press \u201cShow which is which\u201d first and drop it again.")
      : el("div", {}, "Filled in: " + r.filled.filter(x => !ofType.includes(x)).map(x => x in none && !none[x] ? x + " (none)" : x).join(", ") + "."),
    perType && given.length ? el("div", { style: "margin:4px 0" }, (r.blind ? "The comparison's " : "Its ") + given.join(", ").replace(/, ([^,]*)$/, " and $1") + " (" + setText(s) + ("clip_skip" in f ? ", CLIP skip " + s.clip_skip : "") +
      ") are not put in the types' blocks by themselves. ", give) : null,
    r.kept.length ? el("div", { className: "muted" }, "Not in the image or not available here, so left as before: " + r.kept.join(", ") + ".") : null,
    r.notes.length ? el("ul", { style: "margin:6px 0 0 18px; padding:0" }, ...r.notes.map(n => el("li", { className: "warn" }, n))) : null,
    el("div", { className: "muted" }, "The checkpoints, text encoder and VAE stay as you chose them. You can change everything here afterwards."));
  byId("setup").open = true;
  foldNow(); showPage(); keepSoon();
}
// A file is always caught, wherever it lands: the browser would open it in place of this page, and what is typed here would be
// gone. So is a link, except in a text box, where it is only put in as text. Of the links only a picture of SMACLE is read.
// A picture let go where it was picked up was a click with a small move of the mouse: that changes nothing.
let dragged = null;
document.addEventListener("dragstart", e => { dragged = e.target; });
document.addEventListener("dragend", () => { dragged = null; });
const inTextBox = e => !!(e.target && e.target.closest && e.target.closest("textarea, input"));
let dragTimer = null;            // a drag that leaves the window or ends elsewhere sends nothing: the highlight goes when dragover stops
function dragLit(on) { clearTimeout(dragTimer); document.body.classList.toggle("dragging", on); if (on) dragTimer = setTimeout(() => dragLit(false), 600); }
document.addEventListener("dragover", e => { const kind = dropKind(e);
  if (kind === "file") dragLit(true);
  if (kind === "file" || (kind === "link" && !inTextBox(e))) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; } });
document.addEventListener("drop", async e => {
  dragLit(false);
  const kind = dropKind(e);
  if (!kind) return;
  let url = null;
  try { url = new URL(e.dataTransfer.getData("text/uri-list").split("\n")[0].trim()); } catch (err) {}
  const ours = url && url.origin === location.origin && url.pathname === "/api/gen/image", file = e.dataTransfer.files[0];
  if (ours || kind === "file" || !inTextBox(e)) e.preventDefault();
  if (dragged && dragged === e.target) return;
  if (!ours) { if (file) takeImage(file, file.name || "an image"); return; }
  const path = url.searchParams.get("path") || "", at = ++dropCount;
  const own = last && Object.values(last.done).some(x => x.path === path);
  try {
    const got = await fetch(url.href);
    if (!got.ok) throw new Error();
    const blob = await got.blob();
    if (at === dropCount) takeImage(blob, own ? "a picture from this comparison" : path.split("/").pop() || "an image");
  } catch (err) { if (at === dropCount) dropSay(el("div", { className: "warn" }, "Could not read that picture. Nothing was changed.")); }
});

let optionsLoading = null;
function loadOptions() {
  if (optionsLoading) return optionsLoading;              // 1.9.2: one look at a time; a call while it runs joins it
  return optionsLoading = loadOptionsNow().finally(() => { optionsLoading = null; });
}
async function loadOptionsNow() {
  clearTimeout(wantTimer);
  let first = null;                                       // the prompt boxes are filled once, as the page opens; never again by themselves
  try { if (pageSet) opts = await call("/api/gen/options"); else [opts, first] = await Promise.all([call("/api/gen/options"), latestGenerate()]); }
  catch (e) { if (!opts) { byId("notready").textContent = e.message; wantTimer = setTimeout(loadOptions, 5000); } else say(e.message); return; }
  byId("notready").style.display = "none"; byId("cols").style.display = byId("copy-row").style.display = "";
  for (const k of ["checkpoints", "encoders"]) { const have = new Set(k === "encoders" ? opts.text_encoders : opts.checkpoints);
    cmpTicks[k].forEach(n => { if (!have.has(n)) cmpTicks[k].delete(n); }); }
  drawEngine(opts.settings);
  if (first) {
    const kept = opts.compare_settings;
    pageSet = {}; byId("cmp-seeds").value = String(kept.seeds);
    Object.entries(kept.parts).forEach(([type, p]) => Object.assign(groupState(type), p));
    fillPrompts(first);
    putFields(Object.fromEntries(PAGE_KEYS.map(k => [k, kept[k]])));
    foldNow(); partsFromPage(false);
  } else drawFields();
  compareOpen();
}
function reloadOptions() { say(""); loadOptions(); }
function say(text) { byId("cmp-said").textContent = text || ""; }

function compareWhat() { return byId("cmp-what-both").checked ? "both" : byId("cmp-what-ck").checked ? "checkpoints" : "encoders"; }
function compareTicked(kind) { const all = (kind === "encoders" ? opts.text_encoders : opts.checkpoints) || []; return all.filter(n => cmpTicks[kind].has(n)); }
function infoOf(name) { return ((opts && opts.compare_info) || {})[name] || { type: "Unknown", needs: false }; }
function typesOf(names) { const t = {}; names.forEach(n => (t[infoOf(n).type] = t[infoOf(n).type] || []).push(n));
  return Object.keys(t).sort((a, b) => (a === "Unknown") - (b === "Unknown") || t[b].length - t[a].length || (a < b ? -1 : 1)).map(k => [k, t[k]]); }

// One tick box with its name; for a checkpoint also its marks and, once it is ticked, what it will be made with
function tickLine(kind, name) {
  const box = el("input", { type: "checkbox", checked: cmpTicks[kind].has(name) });
  box.dataset.kind = kind; box.value = name;
  const text = el("span", {}, name), info = infoOf(name), line = el("div", { className: "muted small" });
  if (kind === "checkpoints") {
    if (info.turbo) text.append(" ", el("span", { className: "tagframe", title: "The name says turbo or distilled: usually wants its own steps and CFG, often CFG 1" }, "turbo"));
    if (info.aio) text.append(" ", el("span", { className: "tagframe", title: "An all-in-one file: it uses its own text encoder and VAE" }, "all-in-one"));
    if (info.saved === "model") text.append(" ", el("span", { className: "tagframe", title: "You saved settings for this checkpoint in SMACLE Generate" }, "own saved settings"));
    text.append(line);
    boxes.lines[name] = line;
  }
  box.onchange = () => { if (box.checked) cmpTicks[kind].add(name); else cmpTicks[kind].delete(name); ticksChanged(); };
  return el("label", { className: "opt" }, box, text);
}
function ticksChanged() { drawCounts(); refreshGroups(); drawTips(); compareEstimate(); }
function setTicks(names, on) {
  names.forEach(n => { if (on) cmpTicks.checkpoints.add(n); else cmpTicks.checkpoints.delete(n); });
  document.querySelectorAll('#cmp-list input[data-kind="checkpoints"]').forEach(i => { i.checked = cmpTicks.checkpoints.has(i.value); });
  ticksChanged();
}
function tickAll(on) { setTicks(opts.checkpoints || [], on); }
function drawCounts() {
  const count = (box, names, out) => { const n = names.filter(x => cmpTicks.checkpoints.has(x)).length;
    box.checked = n > 0 && n === names.length; box.indeterminate = n > 0 && n < names.length;
    out.textContent = n + " of " + names.length + " ticked"; };
  count(byId("cmp-all"), opts.checkpoints || [], byId("cmp-all-count"));
  Object.values(boxes.groups || {}).forEach(b => count(b.all, b.names, b.count));
}

function select(list, value, first, onpick) {
  const s = el("select", {});
  fillList(s, list, value, first);
  s.onchange = () => { onpick(s.value); compareEstimate(); };
  return s;
}
function groupState(type) {
  return groups[type] = groups[type] || { text_encoder: "", te_type: "", vae: "", before: "", negative: "", advised: false, open: false,
    // 1.5.0: what you changed in its settings; given = by the button for every type; typed = by hand; own, turbo, size: its ticks (null = as they start)
    edit: {}, given: "", typed: [], own: null, turbo: null, size: null, sendNeg: true, cfgOn: false, cfg: null, said: "", saidBad: false };
}
// ---- 1.5.0: a type's own sampler, scheduler, steps, CFG and CLIP skip. A box you did not touch follows where it comes from (what you
// saved for the type, else SMACLE's starting settings, else this page's shared sampler settings); one you changed stays as you left it.
const SET_NAMES = { sampler: "sampler", scheduler: "scheduler", steps: "steps", cfg: "CFG", clip_skip: "CLIP skip" }, SET_KEYS = Object.keys(SET_NAMES);
const setText = v => v.sampler + ", " + v.scheduler + " \u00b7 " + v.steps + " steps \u00b7 CFG " + v.cfg;
function typeNow(type) {
  const g = groupState(type), names = boxes.groups[type].names, t = (opts.compare_types || {})[type] || {}, s = pageSet || {};
  const turbos = names.filter(n => infoOf(n).turbo).length, start = turbos === names.length ? t.turbo || t.start : t.start || t.turbo, src = t.saved || start || s;
  const from = g.given || (t.saved ? "saved" : start ? (start === t.turbo ? "turbo" : "start") : "screen"), values = {}, notes = [];
  const fit = (k, v) => { const list = k === "sampler" ? opts.samplers : k === "scheduler" ? opts.schedulers : null, x = v === null || v === undefined ? "" : String(v); return !list || list.includes(x) ? x : ""; };
  SET_KEYS.forEach(k => {
    if (k in g.edit) { values[k] = fit(k, g.edit[k]); return; }
    values[k] = fit(k, src[k]) || fit(k, s[k]);
    if (src[k] && !fit(k, src[k])) notes.push("The " + SET_NAMES[k] + " " + src[k] + " is not on this instance" + (values[k] ? ", so " + values[k] + " from this page's shared sampler settings is used." : ": choose one."));
  });
  return { from, values, notes, start, owns: names.filter(n => infoOf(n).saved === "model").length, turbos: turbos < names.length && t.turbo ? turbos : 0, turboSet: t.turbo, sizeSet: t.size, sizeScale: t.scale,
    own: g.own === null ? !g.given : g.own, turbo: !!t.turbo && turbos < names.length && (g.turbo === null ? from === "start" : g.turbo), size: g.size === null ? !g.given : g.size };
}
function sourceText(type, now) {
  const g = groupState(type), typed = g.typed.map(k => SET_NAMES[k]);
  return { saved: "From what you saved for " + type + ".", start: "SMACLE's starting settings for " + type + (now.start ? " (" + now.start.name + ")" : "") + ".",
    turbo: "SMACLE's turbo starting settings for " + type + (now.start ? " (" + now.start.name + ")" : "") + ".",
    screen: "From this page's shared sampler settings (under 3): nothing is saved for this type, and SMACLE has no starting settings for it.",
    generate: "From SMACLE Generate, given to every type.", image: "From the picture, given to every type." }[now.from] +
    (typed.length ? " Changed by you: " + typed.join(", ") + "." : "") + (now.notes.length ? " " + now.notes.join(" ") : "");
}
function refreshGroups() {
  Object.keys(boxes.groups || {}).forEach(refreshGroup);
  if (compareWhat() !== "checkpoints") { byId("sampler-who").textContent = ""; return; }
  const users = Object.keys(boxes.groups || {}).filter(t => boxes.groups[t].names.some(n => cmpTicks.checkpoints.has(n)) && typeNow(t).from === "screen");
  byId("sampler-who").textContent = "Only for a type with nothing saved and no starting settings of SMACLE's: its block starts with these. " +
    (users.length ? "Used now by: " + users.join(", ") + "." : "No ticked type uses them now.");
}
// The size this type's images are made at, as SMACLE worked it out for the plan: the number that is sent
function drawSize(type, now) {
  const b = boxes.groups[type], sizes = sizesNow[type] || [], base = realSizes()[0], scale = Number(pageSet.scale) || 1, line = [];
  b.size1.replaceChildren(); b.sizeUse.style.display = "none";
  if (!sizes.length || !base) return;
  const saved = now.sizeSet && now.size ? savedWord(now) : "", same = now.sizeSet && sizeWord(...now.sizeSet) === sizeWord(pageSet.width, pageSet.height) && (now.sizeScale || 1) === scale;
  const own = now.own ? (plan && plan.columns || []).filter(c => c.type === type && !c.na && infoOf(c.name).saved === "model" && Object.fromEntries(c.lines || []).Size !== sizes.map(x => x.join(" x ")).join(", ")).length : 0;
  const first = sizeWord(...sizes[0]);
  if (turned(sizes[0], base)) line.push(" (the test prompts' own frame)"); else if (sizes[1]) line.push(" (test prompts in their own frame: " + sizeWord(...sizes[1]) + ")");
  if (!notPageSize(type)) line.push(" \u2014 this page's size" + (scale > 1 ? ", with its Scale" : "") + (!saved ? "" : same ? ", and the size saved for this type" : " (the " + saved + " you saved for this type has about as many pixels)") + ". ");
  else line.push(first === saved ? " \u2014 the size saved for this type" : " \u2014 not " + sizeWord(...base) + ": about as many pixels as the " + saved + " you saved for this type, in the shape of this page's size",
    scale > 1 ? "; this page's Scale does not count for it. " : ". ");
  b.size1.append("Size: ", el("b", {}, first), line.join(""),
    own ? own + (own === 1 ? " checkpoint has a saved size of its own: see its line." : " checkpoints have a saved size of their own: see their lines.") : "");
  if (saved && !same && !(now.sizeSet[0] % 8 || now.sizeSet[1] % 8)) { b.sizeUse.style.display = ""; b.sizeUse.textContent = "Make this page's size " + saved; }
}
const savedWord = now => sizeWord(...now.sizeSet) + (now.sizeScale ? " (Scale \u00d7" + now.sizeScale + ")" : "");
// A test prompt in its own frame has its sides swapped: that is not another size
const turned = ([w, h], [pw, ph]) => (w - h) * (pw - ph) < 0;
function notPageSize(type) {
  const at = (sizesNow[type] || [])[0], base = realSizes()[0];
  return !!at && !!base && sizeWord(...(turned(at, base) ? [at[1], at[0]] : at)) !== sizeWord(...base);
}
function refreshGroup(type) {
  const b = boxes.groups[type], g = groupState(type), now = typeNow(type), put = (box, on, shown) => { box.checked = on; box.closest("label").style.display = shown ? "" : "none"; };
  SET_KEYS.forEach(k => { if (b.sets[k].value !== now.values[k]) b.sets[k].value = now.values[k]; });
  b.source.textContent = sourceText(type, now);
  put(b.own, now.own, now.owns); put(b.turbo, now.turbo, now.turbos); put(b.size, now.size, now.sizeSet);
  b.ownText.textContent = "Checkpoints with their own saved settings keep them (" + now.owns + " here)";
  b.turboText.textContent = !now.turbos ? "" : "Turbo or distilled checkpoints (" + now.turbos + " here) get SMACLE's turbo starting settings instead: " + setText(now.turboSet);
  b.sizeText.textContent = !now.sizeSet ? "" : "Use the size saved for this type, " + savedWord(now) + ", when it has clearly more or fewer pixels than this page's size: then its number of pixels, in this page's shape";
  drawSize(type, now);
  const noClip = g.text_encoder && g.text_encoder !== FROM_CK && !b.names.some(n => infoOf(n).aio);
  b.sets.clip_skip.disabled = !!noClip; b.sets.clip_skip.title = noClip ? "Not used: CLIP skip does nothing with a text encoder of its own" : "";
  b.sets.cfg.disabled = g.cfgOn; b.sets.cfg.title = g.cfgOn ? "Not used now: CFG in steps takes its place" : "";
  b.cfgOn.checked = g.cfgOn; b.cfgRow.style.display = g.cfgOn ? "" : "none";
  b.neg.checked = g.sendNeg;
  b.undo.style.display = !g.sendNeg || g.given || g.typed.length || g.own !== null || g.turbo !== null || g.size !== null ? "" : "none";
  b.said.textContent = g.said; b.said.className = g.saidBad ? "warn small" : "muted small";
  b.sum.textContent = b.names.some(n => cmpTicks.checkpoints.has(n)) ? setText(Object.assign({}, now.values, g.cfgOn ? { cfg: g.cfg.from + " to " + g.cfg.to } : {})) + ((sizesNow[type] || []).length ? " \u00b7 " + sizeWord(...sizesNow[type][0]) : "") + (g.sendNeg ? "" : " \u00b7 no negative prompt") : "";
}
function changed(type) { const g = groupState(type); g.said = ""; refreshGroup(type); compareEstimate(); }
async function giveAll(from) {
  if (!opts || compareWhat() !== "checkpoints") return;
  let set = from === "image" ? picture && picture.settings : null;
  if (from !== "image") try { set = (await latestGenerate()).set; } catch (e) { byId("give-said").textContent = "Nothing was changed: " + e.message; return; }
  if (!set) return;
  Object.keys(boxes.groups).forEach(type => { const g = groupState(type);
    Object.assign(g, { edit: Object.fromEntries(SET_KEYS.map(k => [k, String(set[k])])), given: from, typed: [], own: null, turbo: null, size: null, sendNeg: true, said: "" }); });
  byId("give-said").textContent = "Every type now has " + (from === "image" ? "the picture's" : "Generate's") + " settings, also the checkpoints with saved settings of their own. \u201cBack to the starting values\u201d in a type undoes it.";
  refreshGroups(); compareEstimate();
}
function undoType(type) { Object.assign(groupState(type), { edit: {}, given: "", typed: [], own: null, turbo: null, size: null, sendNeg: true }); byId("give-said").textContent = ""; changed(type); }
// "Save for this type": the same place as Custom checkpoint settings in SMACLE Generate; a size saved there earlier stays
async function saveType(type) {
  const g = groupState(type), now = typeNow(type), v = Object.assign({}, now.values), said = (text, bad) => { g.said = text; g.saidBad = !!bad; if (boxes.groups[type]) refreshGroup(type); };
  if (SET_KEYS.some(k => !v[k]) || !(v.steps >= 1 && v.steps <= 150 && Number.isInteger(Number(v.steps))) || !(v.cfg > 0 && v.cfg <= 30)) return said("Not saved: fill in all five first (steps 1 to 150, CFG above 0 and at most 30).", true);
  let saved;
  try { saved = await act("preset-save", { scope: "type", key: type, values: v, merge: true, forget_prompt: !!engine.forget_prompt }); }
  catch (e) { return said("Not saved: " + e.message, true); }
  if (genTab) genTab.postMessage({ saved });
  if (await refreshTypes(false)) {                    // from here on the boxes come from what was just saved
    if (g.given) Object.assign(g, { own: now.own, turbo: now.turbo, size: now.size });
    SET_KEYS.forEach(k => { if (g.edit[k] === v[k]) delete g.edit[k]; });
    g.typed = g.typed.filter(k => k in g.edit); if (!Object.keys(g.edit).length) g.given = "";
  }
  g.said = "Saved for the type " + type + ": " + setText(v) + ", CLIP skip " + v.clip_skip + "." + (now.sizeSet ? " The size you saved with it earlier stays." : ""); g.saidBad = false;
  compareOpen();
}
// What is saved can change in SMACLE Generate while this page is open. true: this page has the latest
async function refreshTypes(show = true) {
  if (!opts) return false;
  let got;
  try { got = await act("gen-compare-types", { names: opts.checkpoints || [] }); } catch (e) { return false; }
  drawEngine(got.engine);
  if (JSON.stringify([got.info, got.types]) === JSON.stringify([opts.compare_info, opts.compare_types])) return true;
  opts.compare_info = got.info; opts.compare_types = got.types;
  if (show) compareOpen();
  return true;
}
// The text encoder and VAE that came along with the page's checkpoint go to that checkpoint's type, when it needs its own. As the
// page opens only for a type nothing is chosen for yet; with a copy of Generate's settings always
function partsFromPage(copy) {
  const s = pageSet, info = infoOf(s.model), g = groupState(info.type);
  if (!info.needs || (!copy && (g.text_encoder || g.te_type || g.vae))) return;
  Object.assign(g, { text_encoder: s.text_encoder || "", te_type: s.text_encoder ? s.te_type || "" : "", vae: s.vae || "" });
  if (boxes.groups && boxes.groups[info.type]) fillParts(info.type);
}
function fillParts(type) {
  const b = boxes.groups[type], g = groupState(type), needs = b.needs;
  const first = needs ? [["", "Choose…"], [FROM_CK, "From the checkpoint"]] : [["", "From the checkpoint"]];
  const set = k => v => { g[k] = v; keepSoon(); refreshGroup(type); b.typeRow.style.display = g.text_encoder && g.text_encoder !== FROM_CK ? "" : "none"; };
  b.typeRow.replaceChildren("Encoder type ", select(opts.te_types, g.te_type, [["", "Choose…"]], set("te_type")));
  b.parts.replaceChildren(el("label", {}, "Text encoder ", select(opts.text_encoders, g.text_encoder, first, set("text_encoder"))), b.typeRow,
    el("label", {}, "VAE ", select(opts.vaes, g.vae, first, set("vae"))));
  b.typeRow.style.display = g.text_encoder && g.text_encoder !== FROM_CK ? "" : "none";
}
// The advised quality prompts, on the tick only, into the two boxes where you see them; unticking takes the same text out
function advise(type, on) {
  const a = (opts.quality_prompts || {})[type], g = groupState(type), b = boxes.groups[type];
  g.advised = on;
  for (const [key, text] of [["before", a && a.positive], ["negative", a && a.negative]]) {
    if (!text) continue;
    const have = g[key], ours = have === text || have.startsWith(text + "\n\n");
    if (on && !ours) g[key] = text + (have.trim() ? "\n\n" + have : "");
    if (!on && ours) g[key] = have === text ? "" : have.slice(text.length + 2);
    b[key].value = g[key];
  }
  compareEstimate();
}
function groupBlock(type, names) {
  const g = groupState(type), needs = names.some(n => infoOf(n).needs), a = (opts.quality_prompts || {})[type], tip = (opts.compare_tips || {})[type];
  const b = boxes.groups[type] = { names, needs, all: el("input", { type: "checkbox", title: "All of this type" }), count: el("span", { className: "muted" }),
    warn: el("span", { className: "warn small" }), sum: el("span", { className: "muted small" }), parts: el("div", { className: "parts" }), typeRow: el("label") };
  b.all.onclick = e => e.stopPropagation();
  b.all.onchange = () => setTicks(names, b.all.checked);
  b.head = el("summary", {}, b.all, " ", el("b", {}, type), " ", b.count, " ", b.sum, " ", b.warn);
  // its settings (1.5.0)
  b.sets = {};
  SET_KEYS.forEach(k => { const list = k === "sampler" ? opts.samplers : k === "scheduler" ? opts.schedulers : k === "clip_skip" ? ["1", "2"] : null;
    const e = b.sets[k] = list ? el("select", {}, ...(k === "clip_skip" ? [] : [el("option", { value: "" }, "Choose\u2026")]), ...list.map(v => el("option", { value: v }, v)))
      : el("input", k === "steps" ? { type: "number", min: 1, max: 150, step: 1 } : { type: "number", min: 0.1, max: 30, step: 0.1 });
    e.dataset.set = k;
    e[list ? "onchange" : "oninput"] = () => { g.edit[k] = e.value; if (!g.typed.includes(k)) g.typed.push(k); changed(type); }; });
  const setRow = el("div", { className: "parts sets" }, ...SET_KEYS.map(k => el("label", {}, SET_NAMES[k][0].toUpperCase() + SET_NAMES[k].slice(1) + " ", b.sets[k])));
  b.source = el("div", { className: "muted small" });
  b.size1 = el("span"); b.sizeUse = el("button", { className: "small", style: "display:none" }); b.sizeUse.onclick = () => { const now = typeNow(type), at = now.sizeSet; pageSet.scale = byId("set-scale").value = now.sizeScale || 1; setSize(Number(at[0]), Number(at[1])); };
  const choice = key => { const box = b[key] = el("input", { type: "checkbox" }), text = b[key + "Text"] = el("span"); box.onchange = () => { g[key] = box.checked; changed(type); }; return el("label", { className: "opt small" }, box, text); };
  const ticks = [choice("own"), choice("turbo"), choice("size")];
  // the negative prompt, on unless you switch it off (some model cards need none); what the card says, and what CFG 1 does to it
  b.neg = el("input", { type: "checkbox" }); b.neg.onchange = () => { g.sendNeg = b.neg.checked; changed(type); }; b.negCfg = el("span", { className: "warn" });
  const says = (opts.negative_says || {})[type];
  const negTick = el("label", { className: "opt small" }, b.neg, el("span", {}, el("b", {}, "Send the negative prompt"), says ? el("span", { className: "muted" }, " " + says) : "", b.negCfg));
  b.cfgOn = el("input", { type: "checkbox" }); b.cfgSaid = el("span", { className: "muted small" });
  const cfgBox = (key, word, least, by) => { const e = el("input", { type: "number", min: least, max: 30, step: by }); e.dataset.cfg = key; if (g.cfg) e.value = g.cfg[key];
    e.oninput = () => { g.cfg[key] = e.value; changed(type); }; b["cfg_" + key] = e; return el("label", {}, word + " ", e); };
  b.cfgRow = el("div", { className: "row sets small" }, cfgBox("from", "from", 0.1, 0.1), cfgBox("to", "to", 0.1, 0.1), cfgBox("step", "step", 0.05, 0.05), b.cfgSaid);
  b.cfgOn.onchange = () => { g.cfgOn = b.cfgOn.checked;
    if (g.cfgOn && !g.cfg) {                           // one below and one above the CFG that stands there
      const at = Number(typeNow(type).values.cfg) || 4, tidy = x => String(Math.round(x * 100) / 100);
      g.cfg = { from: tidy(at > 2 ? at - 1 : at), to: tidy(Math.min(30, at + 1)), step: at > 2 ? "1" : "0.5" };
      for (const key of ["from", "to", "step"]) b["cfg_" + key].value = g.cfg[key];
    }
    changed(type); };
  const cfgTick = el("label", { className: "opt small" }, b.cfgOn, el("span", {}, el("b", {}, "CFG in steps"), " (optional): each prompt and seed again for every value, for all ticked checkpoints of this type"));
  b.turboNote = el("div", { className: "muted small", style: "display:none" }, "Turbo or distilled checkpoints are mostly made for a CFG of about 1, so a higher CFG usually looks bad for them. That is normal; it says little about the checkpoint.");
  const save = el("button", { className: "small", disabled: type === "Unknown", title: type === "Unknown" ? "SMACLE does not know the type of these, so there is no type to save for"
    : "Keeps these five on this PC for " + type + ", in the same place as \u201cCustom checkpoint settings\u201d in SMACLE Generate" }, "Save for this type");
  save.onclick = () => saveType(type);
  b.undo = el("button", { className: "small", title: "Undoes your changes to these settings and ticks" }, "Back to the starting values"); b.undo.onclick = () => undoType(type);
  b.said = el("span", { className: "muted small", role: "status" });
  const area = (key, rows, label) => { b[key] = el("textarea", { rows, value: g[key], autocomplete: "off" });
    b[key].oninput = () => { g[key] = b[key].value; compareEstimate(); };
    return el("label", { className: "muted" }, label, b[key]); };
  const tick = el("input", { type: "checkbox", checked: g.advised, disabled: !a || (!a.positive && !a.negative) });
  tick.onchange = () => advise(type, tick.checked);
  const advice = !a ? "No advised quality tags for this type." : (a.positive ? "" : "None advised for the prompt (" + a.positive_from + "). ") +
    (a.negative ? "" : "None advised for the negative prompt.");
  b.box = el("details", { className: "grp", open: g.open }, b.head,
    el("div", { className: "muted small" }, type === "Unknown" ? "SMACLE does not know the type of these, so it cannot tell whether they need a text encoder of " +
      "their own. \"Identify via Civitai\" in SMACLE Generate can find out." : needs ? "This type needs its own text encoder and VAE. They go to this type only." : ""),
    b.parts, setRow, b.source, el("div", { className: "small", style: "margin:4px 0" }, b.size1, " ", b.sizeUse), ...ticks, negTick, cfgTick, b.cfgRow, b.turboNote, el("div", { className: "row", style: "margin:6px 0" }, save, b.undo, b.said),
    el("details", { className: "sub", open: !!(g.before || g.negative) }, el("summary", { className: "muted" }, "Quality tags for this type (optional)"),
      el("label", { className: "opt" }, tick, el("span", {}, "Fill in the advised quality tags ", el("span", { className: "muted small" }, advice))),
      area("before", 2, "Goes before your prompt, with an empty line after it"), area("negative", 2, "Goes before your negative prompt")),
    tip ? el("details", { className: "sub" }, el("summary", { className: "muted" }, "Tips for this type"), tipBlock(tip)) : null,
    el("div", { className: "names" }, ...names.map(n => tickLine("checkpoints", n))));
  b.box.ontoggle = () => { g.open = b.box.open; };
  fillParts(type); refreshGroup(type);
  return b.box;
}
// Shipped text of SMACLE itself (COMPARE_TIPS), with its own layout
function tipBlock(tip) { const d = el("div", { className: "muted" }); d.innerHTML = tip.lines.map(t => '<div style="margin-top:6px">' + t + "</div>").join("") +
  '<div style="margin-top:6px"><a href="' + esc(tip.src) + '" target="smacle-card" rel="noopener">model card &#8599;</a></div>'; return d; }

function drawIntro() {
  const what = compareWhat(), cap = opts.compare_limits || {};
  byId("cmp-intro").textContent = what === "encoders"
    ? "Tick two or more (at most " + cap.encoders + "). Every encoder gets the same checkpoint, prompts, seeds and settings."
    : what === "checkpoints"
    ? "Tick two or more, grouped by type. The prompts and seeds are the same for all."
    : "Tick 2 to 4 checkpoints of one type and 2 to 4 text encoders: every checkpoint is made with every encoder, with the settings under 3. " +
      "In the grid a letter is a checkpoint and a digit an encoder: C2 is checkpoint C with encoder 2.";
}
function compareOpen() {
  const what = compareWhat(), list = byId("cmp-list");
  boxes.groups = {}; boxes.lines = {};
  const head = t => el("div", { className: "listhead" }, t);
  const plain = kind => { const names = (kind === "encoders" ? opts.text_encoders : opts.checkpoints) || [];
    return names.length ? names.map(n => tickLine(kind, n)) : [el("span", { className: "muted" }, "No " + (kind === "encoders" ? "text encoders" : "checkpoints") + " on the instance yet.")]; };
  if (what === "checkpoints") list.replaceChildren(...((opts.checkpoints || []).length ? typesOf(opts.checkpoints).map(([t, names]) => groupBlock(t, names)) : plain("checkpoints")));
  else if (what === "encoders") list.replaceChildren(...plain("encoders"));
  else list.replaceChildren(head("Checkpoints: A, B, C, D"), ...plain("checkpoints"), head("Text encoders: 1, 2, 3, 4"), ...plain("encoders"));
  byId("cmp-all-row").style.display = what === "checkpoints" ? "" : "none";
  byId("types-tip").style.display = byId("give-row").style.display = what === "checkpoints" ? "" : "none";
  byId("neg-types").style.display = what === "checkpoints" ? "" : "none";
  byId("plain-cfg").style.display = byId("made-with").style.display = what === "checkpoints" ? "none" : "";
  byId("row-model").style.display = what === "encoders" ? "" : "none";
  byId("row-clip").style.display = what === "checkpoints" ? "" : "none";       // CLIP skip does nothing with a text encoder of its own
  if (compareOpen.was !== what) { byId("fold-sampler").open = what !== "checkpoints"; compareOpen.was = what; }
  drawTests(); ticksChanged();
  showPage();
}
// ---- tips and test prompts (0.88.0 to 0.97.0, moved here from Generate in 1.3.0) ----
let cmpTipBase = null;       // which base model the tips and test prompts are for (null: from the page's checkpoint)
function cmpBaseOf(name) { const t = infoOf(name).type; return ((opts && opts.compare_tips) || {})[t] ? t : ""; }
function cmpScreenBase() { return pageSet ? cmpBaseOf(pageSet.model) : ""; }
// the base models "Tips for:" offers: those of the ticked checkpoints (when checkpoints are compared), else those on the
// instance, else all with tips; in the order of the tips
function cmpBases() {
  const all = Object.keys((opts && opts.compare_tips) || {});
  const of = names => { const found = new Set(names.map(cmpBaseOf).filter(Boolean)); return all.filter(k => found.has(k)); };
  let found = compareWhat() === "encoders" ? [] : of(compareTicked("checkpoints"));
  if (!found.length) found = of((opts && opts.checkpoints) || []);
  return found.length ? found : all;
}
function cmpBase() {
  if (cmpTipBase !== null) return cmpTipBase;
  const screen = cmpScreenBase(), offered = cmpBases();
  return !screen || offered.includes(screen) ? screen : (offered[0] || "");
}
function cmpSetBase(v) { cmpTipBase = v; drawTips(); compareEstimate(); }
// a shipped test prompt as it is sent: Anima's head swapped for the chosen base model's prefix (or none)
function cmpTestText(text) {
  const head = (opts && opts.compare_head) || "", pre = compareWhat() === "checkpoints" ? "" : ((opts && opts.compare_prefixes) || {})[cmpBase()] || "";
  return head && text.startsWith(head) ? pre + text.slice(head.length) : text;
}
function drawTips() {
  const what = compareWhat(), tips = opts.compare_tips || {}, base = cmpBase(), tip = base ? tips[base] : null, box = byId("cmp-tip");
  const offered = cmpBases(), shown = base && !offered.includes(base) ? offered.concat([base]) : offered;
  const part = html => { const d = el("div", { style: "margin-top:6px" }); d.innerHTML = html; return d; };      // SMACLE's own text only
  const choose = el("select", {}, ...shown.map(k => el("option", { value: k }, k)), el("option", { value: "" }, "Other / not sure"));
  choose.value = base; choose.onchange = () => cmpSetBase(choose.value);
  box.replaceChildren(part(what === "encoders" ? "<b>Tip:</b> tick the text encoder the model was made with as well, as a reference. " +
      "Encoders of one kind often differ only a little; several prompts and seeds show it better than one image."
    : "<b>Tip:</b> tick the base model as well, as a reference." + (what === "both" ? " <b>Crossing grows fast:</b> 4 \u00d7 4 is 16 images per prompt and seed." : "")),
    el("div", { style: "margin-top:6px" }, "Tips for: ", choose),
    tip ? tipBlock(tip) : part((opts.compare_tip_neutral || []).join("<br>")));
  document.querySelectorAll("#cmp-tests [data-test]").forEach(s => { s.textContent = cmpTestText(s.dataset.test); });
  drawHeads();
}
function drawHeads() {
  const box = byId("cmp-heads"), pre = opts.compare_prefixes || {};
  if (compareWhat() !== "checkpoints") { box.textContent = ""; return; }
  const types = typesOf(compareTicked("checkpoints")).map(x => x[0]);
  box.textContent = !types.length ? "" : "A test prompt starts with its type's own quality tags: " + types.map(t => t + ": " +
    ((groups[t] || {}).before || "").trim().replace(/\s+/g, " ").replace(/^$/, (pre[t] || "none").trim())).join("; ") +
    ". Text in a type's own box takes the place of that start, so there are never two.";
}
function drawTests() {
  const box = byId("cmp-tests"), was = new Set([...box.querySelectorAll("input:checked")].map(i => i.value));
  const kind = compareWhat() === "encoders" ? "encoders" : "checkpoints", tests = opts.compare_tests || [];
  const test = ([name, text, _kind, frame]) => { const t = el("input", { type: "checkbox", checked: was.has(name) }), body = el("span", { className: "muted" });
    t.value = name; t.onchange = compareEstimate; body.dataset.test = text;
    return el("label", { className: "opt" }, t, el("span", {}, el("b", {}, name), " ", frame ? el("span", { className: "tagframe", title: "Written for a " + frame + " image" }, frame) : "", " ", body)); };
  box.replaceChildren(el("div", { className: "listhead" }, kind === "checkpoints" ? "For checkpoints: how they look" : "For text encoders: how well they understand"),
    ...tests.filter(x => x[2] === kind).map(test), el("div", { className: "listhead" }, "Also useful"), ...tests.filter(x => x[2] !== kind).map(test));
}
// 0.96.0 (the author: "sometimes composition has a big effect"): a ticked test prompt written for the other frame
// than the page's size gets a quiet warning, and the choice to make it in its own frame
function compareFrames() {
  const box = byId("cmp-frame");
  if (!opts || !pageSet) return;
  const w = parseInt(pageSet.width, 10), h = parseInt(pageSet.height, 10);
  const have = h > w ? "standing" : w > h ? "lying" : "", ticked = new Set(comparePrompts().tests);
  const off = (opts.compare_tests || []).filter(t => ticked.has(t[0]) && t[3] && have && t[3] !== have).map(t => t[0]);
  box.style.display = off.length ? "" : "none";
  if (!off.length) return;
  const names = off.length === 1 ? off[0] : off.slice(0, -1).join(", ") + " and " + off[off.length - 1];
  const want = have === "lying" ? "standing" : "lying", text = byId("cmp-frame-text"), on = byId("cmp-own-frame").checked;
  // 0.96.1: "the other prompts" only when there are any (your prompt, own prompts, tests that are not turned)
  const p = comparePrompts();
  const others = (p.screen ? 1 : 0) + p.own.length + p.tests.filter(t => !off.includes(t)).length;
  const own = compareWhat() === "checkpoints";         // 1.3.0: a checkpoint can have a size of its own, so no numbers there
  text.style.color = on ? "var(--muted)" : "var(--warn)";
  text.textContent = on
    ? names + " will be made " + (own ? want : "at " + h + " \u00d7 " + w + " (" + want + ",") + " " + (own ? "(" : "") + (off.length === 1 ? "its" : "their") + " own frame)"
      + (others && !own ? "; the other prompts at " + w + " \u00d7 " + h : "") + "."
    : names + (off.length === 1 ? " is" : " are") + " written for a " + want + " image; " + (own ? "in this frame" : "at " + w + " \u00d7 " + h) +
      (want === "standing" ? " a head or feet may fall off the edge." : " what stands side by side may not fit.");
}
function comparePrompts() {
  return { screen: byId("cmp-screen").checked, tests: [...document.querySelectorAll("#cmp-tests input:checked")].map(i => i.value),
           own: byId("cmp-own").value.split("\n").map(l => l.trim()).filter(Boolean) };
}
// Your prompt may already start with one type's advised tags (Generate's tick puts them there): then every type gets them
function drawOwnHead() {
  const box = byId("own-head"), all = opts.quality_prompts || {}, text = byId("positive").value;
  const found = compareWhat() === "checkpoints" && Object.keys(all).find(t => all[t].positive && (text.trim() === all[t].positive || text.startsWith(all[t].positive + "\n\n")));
  box.style.display = found ? "" : "none";
  if (!found) return;
  const take = el("button", {}, "Take them out of this box");
  take.onclick = () => { byId("positive").value = text.trim() === all[found].positive ? "" : text.slice(all[found].positive.length + 2); compareEstimate(); };
  box.replaceChildren("Your prompt starts with the advised tags for " + found + ". As it stands, every type gets them" +
    (((groups[found] || {}).before || "").trim().startsWith(all[found].positive) ? ", and " + found + " twice (its own box has them too)" : "") + ". ", take);
}
function cfgTick() { byId("cfg-row").style.display = byId("cfg-on").checked ? "" : "none"; compareEstimate(); }

// ---- the plan: SMACLE works out what will be made, and this page shows it before Start ----
function setupBody() {
  const what = compareWhat(), there = (list, v) => v === FROM_CK || has(list, v) ? v : "", body = Object.assign({ what, seeds: Number(byId("cmp-seeds").value), blind: byId("cmp-blind").checked,
    settings: Object.assign(pageSettings(), { positive: byId("positive").value, negative: byId("negative").value }),
    checkpoints: what === "encoders" ? [] : compareTicked("checkpoints"), encoders: what === "checkpoints" ? [] : compareTicked("encoders"),
    own_frame: byId("cmp-own-frame").checked, base: cmpBase(), judge: byId("cmp-judge").value }, comparePrompts());
  if (what === "checkpoints") { body.mode = "best"; body.groups = {};
    Object.keys(boxes.groups).forEach(t => { const g = groupState(t), now = typeNow(t);       // exactly what stands in its block
      body.groups[t] = { text_encoder: there(opts.text_encoders, g.text_encoder), te_type: there(opts.te_types, g.te_type), vae: there(opts.vaes, g.vae), before: g.before, negative: g.negative, send_negative: g.sendNeg,
        settings: now.values, from: now.from, edited: g.typed, own: now.own, turbo: now.turbo, size: now.size, cfg: g.cfgOn ? g.cfg : null }; }); }
  else if (byId("cfg-on").checked) body.cfg = { from: byId("cfg-from").value, to: byId("cfg-to").value, step: byId("cfg-step").value };
  return body;
}
function compareEstimate() {
  if (!opts || !pageSet) return;
  compareFrames(); drawOwnHead(); drawHeads(); confirmHide();
  plan = null; planAt++; drawGo();                        // nothing can be started on an old plan
  clearTimeout(planTimer); planTimer = setTimeout(askPlan, 250);
}
async function askPlan() {
  const at = planAt;
  const gap = pageGap();
  let got = { problem: gap, columns: [], notes: [], total: 0 };
  if (gap) byId("fold-sampler").open = byId("fold-sampler").open || gap.includes("sampler settings") || gap.includes("Sampler settings");
  else try { got = await act("gen-compare-plan", setupBody()); } catch (e) { got.problem = e.message; }
  if (at !== planAt) return;                              // something was changed meanwhile
  plan = got;
  drawPlan();
}
function timeText(p) {
  if (!p.seconds) return "Time and cost: a guess is possible after one image.";
  const sec = p.total * p.seconds;
  return "About " + (sec < 90 ? Math.round(sec) + " s" : Math.round(sec / 60) + " min") + (p.price ? " and about $" + (sec / 3600 * p.price).toFixed(2) : "") +
    " (a guess from your last image, " + p.seconds + " s" + (p.price ? ", at $" + p.price + "/h" : "") + "; other steps or sizes, and loading each model once, come on top).";
}
function drawPlan() {
  const p = plan, what = compareWhat(), columns = p.columns || [];
  sizesNow = p.sizes || {}; Object.keys(boxes.groups).forEach(refreshGroup);
  const other = Object.keys(sizesNow).filter(t => boxes.groups[t] && boxes.groups[t].names.some(n => cmpTicks.checkpoints.has(n)) && notPageSize(t));
  byId("size-types").textContent = other.length ? "Not for " + other.map(t => t + ": " + sizeWord(...sizesNow[t][0])).join(", ") + " (a size is saved for " + (other.length === 1 ? "that type" : "those types") + "; see the block)." : "";
  Object.values(boxes.lines).forEach(l => { l.textContent = ""; l.className = "muted small"; });
  columns.forEach(c => { const l = boxes.lines[c.name]; if (!l) return;
    const line = Object.fromEntries(c.lines || []);
    l.textContent = c.na ? "Not made (N/A): " + c.na + "." : [line["Sampler and scheduler"], line["Steps"] + " steps", "CFG " + line["CFG"],
      line["CLIP skip"] > 1 ? "CLIP skip " + line["CLIP skip"] : "", line["Size"], c.negative_note].filter(Boolean).join(" \u00b7 ") + " \u2014 " + c.source + "." + (c.notes.length ? " " + c.notes.join(" ") : "");
    if (c.na) l.className = "warn small"; });
  Object.entries(boxes.groups).forEach(([t, b]) => { const na = columns.filter(c => c.type === t && c.na), had = b.warn.textContent;
    const steps = (columns.find(c => c.type === t && !c.na && c.cfgs.length) || { cfgs: [] }).cfgs;
    b.cfgSaid.textContent = steps.length ? steps.length + (steps.length === 1 ? " value: " : " values: ") + steps.join(", ") : "";
    const cfg1 = columns.filter(c => c.type === t && !c.na).map(c => c.cfg1);
    b.negCfg.textContent = !cfg1.some(x => x) ? "" : " ComfyUI does not use the negative prompt at CFG 1" + (cfg1.every(x => x === "all") ? ", so on or off makes no difference now." : ": that goes for some of these images (see the lines below).");
    b.turboNote.style.display = steps.length && b.names.some(x => cmpTicks.checkpoints.has(x) && infoOf(x).turbo) ? "" : "none";
    b.warn.textContent = na.length ? "\u26a0 " + na.length + " not made: " + [...new Set(na.map(c => c.na))].join("; ") : "";
    if (na.length && !had) b.box.open = true; });
  const n = columns.filter(c => !c.na).length, na = columns.length - n;
  const things = what === "encoders" ? compareTicked("encoders").length : p.made;
  const word = what === "encoders" ? "text encoders" : what === "checkpoints" ? "checkpoints" : "pairs";
  const est = byId("cmp-estimate"), made = {};
  columns.filter(c => !c.na).forEach(c => { made[c.type] = made[c.type] || { n: 0, cfgs: c.cfgs.length }; made[c.type].n++; });
  const perType = !Object.values(made).some(x => x.cfgs) ? "" : "(" + Object.entries(made).map(([t, x]) => x.n + " " + t + (x.cfgs ? " \u00d7 " + x.cfgs + " CFG" : "")).join(" + ") + ")";
  est.className = p.problem ? "warn" : "";
  est.replaceChildren(p.problem ? p.problem : el("b", {}, p.total + (p.total === 1 ? " image" : " images")),
    p.problem ? "" : " = " + (perType || things + " " + word) + " \u00d7 " + p.prompts + (p.prompts === 1 ? " prompt" : " prompts") + " \u00d7 " + byId("cmp-seeds").value + " seed(s)" +
      (p.cfgs && p.cfgs.length ? " \u00d7 " + p.cfgs.length + " CFG (" + p.cfgs.join(", ") + ")" : "") + ". " + timeText(p));
  byId("cmp-notes").textContent = (na && !p.problem ? na + " ticked checkpoint(s) will not be made; the rest will. " : "") + (p.notes || []).join(" ");
  byId("cmp-warnings").replaceChildren(...(p.warnings || []).map(t => el("div", {}, t))); byId("cmp-warnings").style.display = (p.warnings || []).length ? "" : "none";
  byId("turbo-note").style.display = what === "both" && byId("cfg-on").checked && compareTicked("checkpoints").some(x => infoOf(x).turbo) ? "" : "none";
  drawPreview(); drawGo();
}
function drawPreview() {
  const box = byId("preview-text");
  box.replaceChildren();
  if (!byId("preview").open || !plan) return;
  if (compareWhat() !== "checkpoints") { box.append(el("div", { className: "muted" }, "Your prompts exactly as they stand above; every text encoder or checkpoint gets the same.")); return; }
  const seen = new Set();
  plan.columns.filter(c => c.prompts).forEach(c => { if (seen.has(c.type)) return; seen.add(c.type); box.append(el("div", { className: "listhead" }, c.type), ...sentTexts(c));
    for (const [state, words] of [["all", "at CFG 1"], ["some", "where the CFG is 1"]]) {
      const names = c.no_negative || !c.negative ? [] : plan.columns.filter(x => x.type === c.type && x.prompts && x.cfg1 === state).map(x => x.name);
      if (names.length) box.append(el("div", { className: "warn small", style: "margin:-4px 0 8px" }, "ComfyUI does not use the negative prompt " + words + ": " + names.join(", ") + ".")); } });
  if (!seen.size) box.append(el("div", { className: "muted" }, "Tick at least two checkpoints and a prompt first."));
}
function sentTexts(c) {
  return c.prompts.map(([label, text]) => el("div", {}, el("b", { className: "small" }, label), el("pre", {}, text)))
    .concat([el("div", {}, el("b", { className: "small" }, "Negative prompt"), el("pre", {}, c.no_negative ? "(not sent: switched off for this type)" : c.negative || "(empty)"))]);
}
function drawGo() {
  const busy = state && state.running, ready = state && state.tunnel_ready;
  byId("cmp-go").disabled = !plan || !!plan.problem || !plan.total || busy || !ready || starting;
  byId("cmp-busy").textContent = starting ? "Sending to ComfyUI…" : busy ? "Wait until the images that are being made are done, or stop them." : state && !ready ? "The tunnel is closed." : "";
}
let starting = false;
function confirmHide() { byId("confirm").style.display = "none"; }
async function compareStart(sure) {
  if (!plan || plan.problem || starting) return;
  const ask = (opts.compare_limits || {}).ask, total = plan.total;
  if (total > ask && !sure) {
    byId("confirm-text").textContent = "This makes " + total + " images on your rented machine. " + timeText(plan);
    byId("confirm-yes").textContent = "Yes, make " + total + " images"; byId("confirm").style.display = ""; return;
  }
  confirmHide(); say(""); starting = true; drawGo(); keepNow();
  try {
    const sending = act("gen-compare", Object.assign(setupBody(), sure ? { confirmed: total } : {}));
    byId("setup").open = false;
    await sending;
    byId("progress").scrollIntoView({ block: "center" });
  } catch (e) { byId("setup").open = true; say(e.message); }
  starting = false; drawGo(); poll();
}
async function stopRun() {
  byId("stoprun").disabled = true;
  try { byId("saved").textContent = await act("gen-compare-stop"); } catch (e) { byId("saved").textContent = e.message; }
  byId("stoprun").disabled = false; poll();
}
// What one column was made with: only once the names are shown (SMACLE refuses it before that)
async function showSent(letter) {
  const box = byId("sent");
  let s;
  try { s = await act("gen-compare-sent", { letter }); } catch (e) { byId("saved").textContent = e.message; return; }
  if (!last || !last.c.names) return;
  const close = el("button", {}, "Close"); close.onclick = hideSent;
  box.replaceChildren(el("div", { className: "row" }, el("b", { className: "grow" }, letter + ": " + s.name), close),
    el("div", { className: "muted" }, "Made with " + s.source + "." + (s.notes.length ? " " + s.notes.join(" ") : "")),
    el("table", { className: "facts" }, ...s.lines.map(([k, v]) => el("tr", {}, el("td", { className: "muted" }, k), el("td", {}, v)))), ...sentTexts(s));
  box.style.display = ""; box.scrollIntoView({ block: "nearest" });
}
function hideSent() { byId("sent").replaceChildren(); byId("sent").style.display = "none"; }

// ---- The result: the grid, the picks and the marks ----
let shown = "", last = null, lastSt = null, gridRun = "";
const gridImgs = new Map();       // 1.3.0: an image that is on the page stays the same element, so a new one does not load all again
function imgUrl(r) { return "/api/gen/image?path=" + encodeURIComponent(r.path); }
// 1.4.0: the blocks of the grid. A crossed comparison has one per text encoder; else the rows form groups, one per prompt,
// or with one prompt one per seed (since 1.6.0 also without CFG steps). Side by side or below each other is your choice, kept in this browser only.
function blocksOf(c) {
  if (c.what === "both") return { kind: "cross", blocks: [...new Set(c.letters.map(l => l.slice(1)))].map(d => ({ rows: c.rows, letters: c.letters.filter(l => l.slice(1) === d),
    title: "Text encoder " + d + (c.axes ? ": " + c.axes[d] : "") })) };
  const by = key => { const m = new Map(); c.rows.forEach(row => m.set(key(row), (m.get(key(row)) || []).concat([row]))); return [...m.values()]; };
  const prompts = by(row => row.key.split("/")[0]), seeds = by(row => row.seed), many = prompts.length > 1 ? prompts : seeds.length > 1 ? seeds : null;
  return { kind: many === prompts ? "prompts" : many ? "seeds" : "", blocks: (many || [c.rows]).map(rows => ({ rows, letters: c.letters,
    title: !many ? "" : many === prompts ? rows[0].label : "Seed " + rows[0].seed })) };
}
const viewKey = kind => "smacle-compare-view-" + (kind === "cross" ? "cross" : "rows"), viewNow = {};
function viewOf(kind) {
  const key = viewKey(kind);
  if (!viewNow[key]) { let kept = null; try { kept = localStorage.getItem(key); } catch (e) {}
    viewNow[key] = kept === "side" || kept === "below" ? kept : kind === "cross" ? "side" : "below"; }
  return viewNow[key];
}
function setView(view) {
  if (!last) return;
  const key = viewKey(blocksOf(last.c).kind);
  viewNow[key] = view; try { localStorage.setItem(key, view); } catch (e) {}
  redraw();
}
// The tables the grid, the saved sheet and the small map are all made of: {below, tables: [{title, groups of letters, rows, starts}]}
function layoutOf(c) {
  const { kind, blocks } = blocksOf(c), below = viewOf(kind) === "below";
  const own = () => ({ below, tables: blocks.map(b => ({ title: b.title, groups: [b.letters], rows: b.rows, starts: new Set() })) });
  if (kind === "cross") return below ? own() : { below, tables: [{ title: "", groups: blocks.map(b => b.letters), rows: c.rows, starts: new Set() }] };
  const lines = kind === "seeds" && !c.cfg ? [] : blocks.slice(1);      // seeds without CFG steps are single rows: no room between them
  return kind && !below ? own() : { below: true, tables: [{ title: "", groups: [c.letters], rows: c.rows, starts: new Set(lines.map(b => b.rows[0].key)) }] };
}
// 1.6.0: side by side, blocks of one row each look like one long row, so there a pick is said to be per block
const rowWord = c => { const { tables } = layoutOf(c); return c.what !== "both" && tables.length > 1 && tables.every(t => t.rows.length === 1) ? "block" : "row"; };
function redraw() { if (lastSt) { shown = ""; draw(lastSt); } }
// 1.5.0: CFG in steps is per type, so a row only says which step it is; an image's own CFG is told once the names are shown
const stepText = row => row.cfg !== undefined ? "CFG " + row.cfg : row.step ? "CFG step " + row.step : "";
const EMPTY = "No image: fewer CFG steps here";
const cfgOf = (c, k) => c.names && c.cfgs && c.cfgs[k] !== undefined ? "CFG " + c.cfgs[k] : "";
const placesIn = (c, row) => c.letters.filter(l => !(c.empty || []).includes(row.key + "|" + l)).length;     // how many images a row has when all are in
const cellKey = (r) => (r.cmp.row || "0/" + r.cmp.seed) + "|" + r.cmp.letter;
function draw(st) {
  const c = st.compare;
  if (!c) { document.getElementById("progress").textContent = "No comparison yet: set one up above and press Start. " +
    "(SMACLE forgets a comparison when it is restarted; its images stay in your folder.)"; document.title = "SMACLE comparison"; ["stoprun", "reveal", "reveal-anyway", "hide", "save", "savejudged"].forEach(x => { byId(x).style.display = "none"; });
    byId("grid-card").style.display = "none"; byId("grid").replaceChildren(); byId("legend").replaceChildren(); byId("mode").textContent = ""; byId("tally").replaceChildren(); hideSent(); lbDrop(); last = lastSt = null; shown = ""; return; }
  byId("grid-card").style.display = "";
  lastSt = st;
  if (gridRun !== c.run) { gridRun = c.run; gridImgs.clear(); lbDrop(); byId("saved").textContent = ""; }
  if (!c.names) hideSent();
  const done = {};
  st.results.forEach(r => { if (r.cmp && r.cmp.run === c.run) done[cellKey(r)] = r; });
  last = { c, done };
  // 1.4.0: an image is never higher than a good part of the window, so a whole row with its letters is visible at once. The width of a
  // column follows from that and from the room; a lying and a standing row each keep their own shape.
  const lay = layoutOf(c), na = c.na || [], shape = row => row.size ? row.size[0] / row.size[1] : 0.7;
  const across = lay.below ? lay.tables.slice(0, 1) : lay.tables, cols = across.reduce((sum, t) => sum + t.groups.flat().length, 0);
  const room = (byId("grid").clientWidth || window.innerWidth - 80) - across.reduce((sum, t) => sum + 128 + (t.groups.length - 1) * 22, 0) - (across.length - 1) * 26 -
    cols * 8 - na.length * 106;
  const high = Math.max(160, Math.floor(Math.min(window.innerHeight * 0.76, window.innerHeight - 150))), wide = row => Math.floor(high * shape(row));
  const n = Object.keys(done).length, width = Math.max(90, Math.min(Math.floor(room / cols), Math.max(...c.rows.map(wide))));
  // 0.87.2 (the author: "I can't see whether it is done"): done, busy or stopped, also in the tab's title
  const state = n >= c.total ? "done" : c.waiting ? "busy" : "stopped";
  const key = c.run + ":" + n + ":" + state + ":" + (c.names ? 1 : 0) + ":" + (c.peeked ? 1 : 0) + ":" + width + ":" + high + ":" + lay.below + ":" + lay.tables.length + ":" + JSON.stringify(c.picks) + ":" + JSON.stringify(c.flaws || {}) + ":" + (c.failed || []).length;
  byId("stoprun").style.display = c.waiting ? "" : "none";
  if (key === shown) return;
  shown = key;
  const pr = document.getElementById("progress");
  pr.textContent = state === "done" ? "Done: all " + c.total + " images are in." : state === "busy" ? n + " of " + c.total +
    " done · making the rest…" : "Stopped at " + n + " of " + c.total + ": the rest was not made (stopped, or an error; SMACLE Generate says which).";
  pr.style.color = state === "done" ? "var(--ok)" : state === "stopped" ? "var(--warn)" : "";
  document.title = (state === "done" ? "✓ " : state === "busy" ? "(" + n + "/" + c.total + ") " : "") + "SMACLE comparison";
  document.getElementById("reveal").style.display = c.names ? "none" : "";
  document.getElementById("hide").style.display = c.names && c.blind ? "" : "none";
  document.getElementById("save").style.display = n ? "" : "none";
  document.getElementById("savejudged").style.display = n && (Object.keys(c.picks || {}).length || Object.keys(c.flaws || {}).length) ? "" : "none";
  byId("mode").textContent = modeText(c);
  // 0.88.0: a winner per row, picked blind (as in PartiPrompts comparisons: which image fits the prompt best)
  const picking = c.blind && !c.names;
  const thing = c.what === "checkpoints" ? "checkpoint" : "encoder", both = c.what === "both";
  document.getElementById("key").textContent = picking ? (both ? "A letter is a checkpoint and a digit a text encoder, each in a " +
    "random order: C2 is checkpoint C with encoder 2. One block per encoder. " : "The letters A, B, C… are the " + thing + "s in a random order. ") +
    "\u201cSave as one image\u201d keeps it blind and leaves your picks off; the images in your folder carry their settings." +
    (c.peeked ? " (The names were shown once in between, so this is no longer fully blind.)" : "") : "";
  const word = rowWord(c), picks = c.picks || {}, flaws = c.flaws || {}, judge = c.judge ? "You judge on: " + c.judge + "." : "";
  // Once a comparison was stopped, a row with fewer than two images has nothing to choose from
  const inRow = row => c.letters.filter(l => done[row.key + "|" + l]).length, toPick = c.rows.filter(row => (state === "stopped" ? inRow(row) : placesIn(c, row)) > 1);
  const left = toPick.filter(row => !picks[row.key]).length, rowsLeft = left + " " + word + (left === 1 ? "" : "s") + " still to pick";
  // 0.88.4 (the author pressed "Show which is which" too early): the steps in order, and that button only once every
  // row has a pick. 1.4.0: a pick is per row, the best of all its images (it was read as one per block).
  const oneRow = "A " + word + " is one prompt with one seed" + (c.cfg ? (c.rows[0].step ? " and one CFG step" : " and one CFG") : "") + ": pick the best of all its " + (state === "stopped" || (c.empty || []).length ? "" : c.letters.length + " ") + "images" +
    (both ? ", from all blocks together, so not one per block" : "") + ".";
  const steps = [
    [state !== "busy", state === "busy", state === "done" ? "All images are in." : state === "stopped" ? "Stopped: you can judge what is there." : "Wait until all images are in (" + n + " of " + c.total + ")."],
    [!left, state !== "busy" && left > 0, "Click the best image of each " + word + " (" + (left ? rowsLeft : "every " + word + " has its pick") + "). " + oneRow + (judge ? " " + judge : "") +
      " \u2922 opens an image full size: there the arrow keys go through them, a click puts a numbered mark where something is off, and F picks. Click another image to change a pick."],
    [false, !left && state !== "busy", "Press \u201cShow which is which\u201d to see which " + (both ? "checkpoint and encoder each code is" : thing + " each letter is") + ", and which won your picks."]];
  const stepsBox = document.getElementById("steps");
  stepsBox.style.display = picking ? "" : "none";
  stepsBox.replaceChildren(...steps.map(([ok, now, t]) => el("li", { className: ok ? "ok" : now ? "now" : "" }, (ok ? "\u2713 " : "") + t)));
  const rv = document.getElementById("reveal");
  rv.disabled = picking && left > 0;
  rv.textContent = picking && left > 0 ? "Show which is which (" + rowsLeft + ")" : "Show which is which";
  rv.title = picking && left > 0 ? oneRow : "";
  byId("reveal-anyway").style.display = picking && left > 0 && state === "stopped" ? "" : "none";      // 1.6.0 (the author): who stopped it need not pick every row
  byId("tally").replaceChildren(...tallyParts(c, done, toPick));
  const { kind, blocks } = blocksOf(c), view = viewOf(kind);
  byId("view").style.display = blocks.length > 1 ? "" : "none";
  byId("view-what").textContent = kind === "cross" ? "The blocks, one per text encoder:" : kind === "prompts" ? "The prompts:" : "The seeds:";
  for (const v of ["side", "below"]) byId("view-" + v).setAttribute("aria-pressed", String(view === v));
  // ---- the grid itself: outside names only as text (rule 11)
  const cell = (row, l) => { const k = row.key + "|" + l, r = done[k], w = Math.min(width, wide(row)), on = picks[row.key] === l, canPick = picking && placesIn(c, row) > 1;
    if (!r) { const none = (c.empty || []).includes(k), wait = el("div", { className: "wait" + (none ? " none" : "") }, none ? EMPTY : (c.failed || []).includes(k) ? "not made (an error)" : state === "stopped" ? "not made" : "\u2026");
      wait.style.cssText = "width:" + w + "px; margin:0 auto" + (row.size ? "; aspect-ratio:" + Number(row.size[0]) + " / " + Number(row.size[1]) : "");
      return el("td", {}, wait); }
    const box = el("div", { className: "cell" + (canPick ? " pickable" : "") + (on ? " picked" : "") }, on ? el("span", { className: "badge" }, "\u2605 pick") : null, gridImage(row.key, l, r, canPick));
    box.style.width = w + "px"; box.dataset.at = k;
    if (canPick) { const a = el("a", { className: "full", href: "#", title: "Full size: arrow keys go through them, a click on the image marks a flaw, F picks" }, "\u2922");
      a.onclick = () => { openAt(row.key, l); return false; }; box.append(a); }
    // 0.93.0: marks on the spot of a flaw, set in the full-size view (a click on the image), kept like the picks
    (flaws[k] || []).forEach(([x, y, word], i) => { const spot = el("span", { className: "spot", title: (i + 1) + (word ? " " + word : "") }, el("i", { className: "n" }, i + 1));
      spot.style.left = x * 100 + "%"; spot.style.top = y * 100 + "%"; box.append(spot); });
    return el("td", {}, box, cfgOf(c, k) ? el("div", { className: "cfgval" }, cfgOf(c, k)) : null); };
  const head = l => { const th = el("th", {}, l); th.style.width = width + 8 + "px";
    if (c.names) { const b = el("button", { className: "small", title: "The settings and the prompt this one was made with" }, "What was sent"); b.onclick = () => showSent(l);
      th.append(el("div", { className: "name" }, c.names[l]), b); }
    return th; };
  // 0.90.0: a gap between the blocks; since 1.4.0 a column of its own, so the first image of a block is as wide as the others
  const row = (first, groups, make, ...rest) => el("tr", {}, first, ...groups.flatMap((letters, i) => (i ? [el("td", { className: "gap" })] : []).concat(letters.map(make))), ...rest);
  const table = (t, last) => { const nas = last ? na : [];
    return el("div", {}, t.title ? el("h3", {}, t.title) : null, el("table", {},
      row(el("th"), t.groups, head, ...nas.map(x => el("th", { className: "na" }, "N/A", el("div", { className: "name" }, x.name)))),
      ...t.rows.map((at, i) => { const tr = row(el("td", { className: "seed" }, el("b", {}, at.label), el("br"), "seed " + at.seed, ...(stepText(at) ? [el("br"), el("b", {}, stepText(at))] : []),
          ...(at.own_frame && at.size ? [el("br"), frameNote(at)] : []), ...(both && picks[at.key] ? [el("br"), "\u2605 pick: " + picks[at.key]] : [])), t.groups, l => cell(at, l),
          ...(i ? [] : nas.map(x => el("td", { className: "na", rowSpan: t.rows.length }, "Not made: " + x.reason + "."))));
        if (t.starts.has(at.key)) tr.className = "first";
        return tr; }))); };
  byId("grid").replaceChildren(el("div", { className: "tables" + (lay.below ? " below" : "") }, ...lay.tables.map((t, i) => table(t, i === lay.tables.length - 1))));
  if (lb) lbShow();
  document.getElementById("legend").innerHTML = Object.entries(c.legend || {}).map(([l, t]) => "<p><b>" + esc(l) + ":</b> " + esc(t) + "</p>").join("");
}
function modeText(c) {
  const steps = c.cfg && !!c.rows[0].step;
  return c.mode === "best" ? "Each type with its own settings" + (steps ? ", and CFG in steps: step 1 is the first CFG of each type, step 2 the second, and so on." : c.cfg ? ", and the CFG of its row." : ".")
    : c.mode === "same" ? "Same for all: every checkpoint was made with the same settings" + (c.cfg ? ", with the CFG of its row." : ".") : c.cfg ? "CFG in steps: each row has its own CFG." : "";
}
function gridImage(row, letter, r, picking) {
  const key = row + "|" + letter;
  let img = gridImgs.get(key);
  if (!img || img.dataset.path !== r.path) {
    const at = last.c.rows.find(x => x.key === row);
    img = el("img", { alt: "", loading: "lazy", decoding: "async" });
    if (at && at.size) img.style.aspectRatio = Number(at.size[0]) + " / " + Number(at.size[1]);     // its place, until it is loaded
    // with settings per type every image keeps the row's shape: a few pixels' difference would give a column away
    img.onload = () => { if (last && last.c.mode === "best") return; img.style.aspectRatio = ""; ratio(img); };
    img.dataset.path = r.path; img.src = imgUrl(r);
    gridImgs.set(key, img);
  }
  img.title = picking ? "Pick this one as the best of its " + rowWord(last.c) : "Full size (arrow keys to go through them)";
  img.onclick = () => picking ? pick(row, letter) : openAt(row, letter);
  return img;
}
// 1.4.0: the picks and the marks in one short table (until then a wall of text with every pair and both file names): only what got
// any, each name once. A crossed comparison is added up per checkpoint and per text encoder first, as those say the most.
// "Without a mark" (0.94.0, the author): a steady model and one that varies per seed show it differently from the picks.
function tallyParts(c, done, toPick) {
  const picks = Object.entries(c.picks || {}), flaws = c.flaws || {}, both = c.what === "both", anyMark = Object.keys(flaws).length > 0;
  if (!picks.length && !anyMark) return c.blind && c.names ? ["No picks were made before the names were shown."] : [];
  const add = keyOf => { const t = {}, at = l => t[keyOf(l)] = t[keyOf(l)] || { key: keyOf(l), picks: 0, marks: 0, clean: 0, all: 0 };
    c.letters.forEach(l => { const e = at(l); c.rows.forEach(row => { const k = row.key + "|" + l, marks = (flaws[k] || []).length; if (!done[k]) return; e.all++; e.marks += marks; if (!marks) e.clean++; }); });
    picks.forEach(([_row, l]) => at(l).picks++);
    return Object.values(t); };
  const parts = both ? [["Per checkpoint", add(l => l[0]), c.axes], ["Per text encoder", add(l => l.slice(1)), c.axes], ["Per pair", add(l => l), null]] : [["", add(l => l), c.names]];
  const count = Math.max(toPick.length, picks.length), judged = c.judge ? ", judged on: " + c.judge : "", rows = " of " + count + " " + rowWord(c) + "s";
  if (c.blind && !c.names) {           // while you pick: one line, so the grid does not move under the mouse with every pick
    const per = parts[parts.length - 1][1].filter(e => e.picks).map(e => e.key + " " + e.picks), marks = Object.values(flaws).reduce((sum, x) => sum + x.length, 0);
    return [el("b", {}, "Your picks so far: " + picks.length + rows), judged + [""].concat(per, marks ? marks + (marks === 1 ? " mark" : " marks") : []).join(" \u00b7 ")];
  }
  const lines = [], none = [], named = !!c.names, wide = 2 + (named ? 1 : 0) + (anyMark ? 2 : 0) - (c.blind ? 0 : 1);
  parts.forEach(([title, list, names]) => {
    if (title) lines.push(el("tr", { className: "part" }, el("td", { colSpan: wide }, title)));
    if (title !== "Per pair") none.push(...list.filter(e => !e.picks && !e.marks).map(e => e.key));
    list.filter(e => e.picks || e.marks).sort((x, y) => y.picks - x.picks || x.marks - y.marks || (x.key.length - y.key.length) || (x.key < y.key ? -1 : 1))
      .forEach(e => lines.push(el("tr", {}, el("td", { className: "num" }, el("b", {}, e.key)), named ? el("td", {}, names ? names[e.key] : "") : null, c.blind ? el("td", { className: "num" }, e.picks) : null,
        ...(anyMark ? [el("td", { className: "num" }, e.marks), el("td", { className: "num" }, e.clean + " of " + e.all)] : [])))); });
  return [el("div", {}, el("b", {}, c.blind ? "Your blind picks: " + picks.length + rows : "Your marks"), judged),
    el("table", {}, el("tr", {}, el("th"), named ? el("th") : null, c.blind ? el("th", {}, "Picks") : null, ...(anyMark ? [el("th", { title: "Fewer is better" }, "Marks"),
      el("th", { title: "More is better: how steady it is over the prompts and seeds" }, "Images without a mark")] : [])), ...lines),
    none.length ? el("div", { className: "muted" }, (c.blind ? "No picks" + (anyMark ? " or marks" : "") : "No marks") + ": " + none.join(", ") + ".") : ""];
}
// 0.92.0 (the author): the full-size view goes through the images with the keyboard, marks a flaw and picks
let lb = null;     // {row, letter, box, z, cx, cy}: z is the zoom (1 = fit), cx and cy the spot of the picture in the middle (0 to 1)
const BESIDE = 1400;      // 1.4.0: from this width of the window on it stands beside the grid instead of over it
function lbPlace() {
  const beside = !!lb && window.innerWidth >= BESIDE, wasWide = document.body.classList.contains("beside");
  if (beside) {           // one width for the whole comparison, from its rows, so the grid stays where it is from image to image
    const shapes = last.c.rows.map(row => row.size ? row.size[0] / row.size[1] : 0.7);
    document.documentElement.style.setProperty("--side", Math.round(Math.max(460, Math.min(window.innerWidth * 0.42, (window.innerHeight - 330) * Math.max(...shapes) + 24))) + "px");
  }
  document.body.classList.toggle("beside", beside);
  if (lb) { lb.box.classList.toggle("beside", beside); lb.box.title = beside ? "" : "Click outside the image, or press Esc, to close"; }
  return beside !== wasWide;
}
// The image shown is outlined in the grid beside it, and scrolled into sight when you go to another one
function lbHere(scroll) {
  document.querySelectorAll("#grid .here").forEach(x => x.classList.remove("here"));
  if (!lb || !document.body.classList.contains("beside")) return;
  const at = [...document.querySelectorAll("#grid .cell")].find(x => x.dataset.at === lb.row + "|" + lb.letter);
  if (at) { at.classList.add("here"); if (scroll) at.scrollIntoView({ block: "nearest", inline: "nearest" }); }
}
function lbMap(c, done) {
  const lay = layoutOf(c), across = lay.below ? lay.tables.slice(0, 1) : lay.tables, cols = across.reduce((sum, t) => sum + t.groups.flat().length, 0);
  const rows = (lay.below ? lay.tables : lay.tables.slice(0, 1)).reduce((sum, t) => sum + t.rows.length, 0);
  const box = byId("lbmap"), dot = (row, l) => { const has = !!done[row.key + "|" + l], i = el("i", { className: row.key === lb.row && l === lb.letter ? "now" : !has ? "none" : (c.picks || {})[row.key] === l ? "pick" : "" });
    if (has) i.onclick = () => openAt(row.key, l); return i; };
  box.className = "map" + (lay.below ? " below" : "");
  box.style.setProperty("--mw", Math.max(2, Math.min(12, Math.floor(200 / cols) - 1)) + "px"); box.style.setProperty("--mh", Math.max(2, Math.min(12, Math.floor(72 / rows) - 1)) + "px");
  box.replaceChildren(...lay.tables.map(t => el("div", {}, ...t.rows.map(row => el("div", { className: "line" + (t.starts.has(row.key) ? " first" : "") },
    ...t.groups.flatMap((letters, i) => (i ? [el("i", { className: "sep" })] : []).concat(letters.map(l => dot(row, l)))))))));
}
function lbWhere(c) {
  const block = l => l.slice(1), own = c.what === "both" ? c.letters.filter(l => block(l) === block(lb.letter)) : c.letters, blocks = [...new Set(c.letters.map(block))];
  return "column " + (own.indexOf(lb.letter) + 1) + " of " + own.length + ", " + rowWord(c) + " " + (c.rows.findIndex(x => x.key === lb.row) + 1) + " of " + c.rows.length +
    (c.what === "both" ? ", block " + (blocks.indexOf(block(lb.letter)) + 1) + " of " + blocks.length : "");
}
function lbCells() {
  const { c, done } = last, out = [];
  c.rows.forEach((row, ri) => c.letters.forEach((l, li) => { if (done[row.key + "|" + l]) out.push({ row: row.key, letter: l, ri, li }); }));
  return out;
}
// 1.6.0 (the author): another image that you click starts with the whole image again; the arrow keys (keep) stay on the same spot
function openAt(row, letter, keep) {
  if (!lb) {
    const box = document.createElement("div");
    box.className = "lightbox";
    box.innerHTML = '<div class="panel"><div class="stage"><img alt=""><div class="spots"></div></div>' +
      '<div class="zoom"><label for="lbzoom">Zoom</label><input id="lbzoom" type="range" min="100" max="400" step="10" value="100" title="Double click: the whole image again"><span id="lbzoomed"></span></div>' +
      '<div class="under"><div class="cap"></div><div class="map" id="lbmap" title="Where this image is in the grid (click a box to go there)"></div></div><div class="notes"></div>' +
      '<div class="why"><input id="lbword" maxlength="40" placeholder="Why? A word for the selected mark (optional), Enter to keep">' +
      '<button id="lbdel" title="Take the selected mark away (or press Delete)">Remove this mark</button></div>' +
      '<div class="keys">' +
      "Click the image: a numbered mark where something is off, then type why and press Enter (or just go on with the " +
      "arrow keys) &middot; click a mark to " +
      "change its word &middot; Delete removes the selected mark, X the last one &middot; \u2190 \u2192 images &middot; " +
      "\u2191 \u2193 rows &middot; Shift+\u2190 \u2192 blocks &middot; Ctrl+\u2190 \u2192 first / last &middot; " +
      'F or Enter pick &middot; Esc close &middot; zoom with the mouse wheel over the image, or ] in and [ out, 0 the whole image again; ' +
      'zoomed in, drag the image to move it</div><button class="x" title="Close">\u00d7</button></div>';
    box.addEventListener("click", e2 => { if (e2.target === box && !box.classList.contains("beside")) lbClose(); });
    box.querySelector(".x").addEventListener("click", lbClose);
    box.querySelector(".stage img").addEventListener("click", lbClickImage);
    box.querySelector(".stage img").addEventListener("load", () => lbShow());
    lbZoomEvents(box);
    box.querySelector("#lbword").addEventListener("keydown", e2 => {
      e2.stopPropagation();
      if (e2.key === "Escape") { e2.target.blur(); return; }
      if (e2.ctrlKey && !e2.altKey && (e2.key === "[" || e2.key === "]")) { lbKey(e2, true); return; }      // without Ctrl (AltGr has Alt too) it is typed
      // an empty field has nothing for the arrow keys to move through: they go on to the next image straight away
      if (!e2.target.value && e2.key.startsWith("Arrow")) { e2.target.blur(); lbKey(e2, true); return; }
      if (e2.key !== "Enter" || !lb || !last) return;
      const spots = (last.c.flaws || {})[lb.row + "|" + lb.letter] || [], i = lbSelected(spots);
      if (i !== null) flaw(lb.row, lb.letter, { index: i, label: e2.target.value });
      e2.target.blur();
    });
    box.querySelector("#lbdel").addEventListener("click", e2 => { e2.stopPropagation(); lbRemoveSelected(); });
    document.addEventListener("keydown", lbKey);
    document.body.appendChild(box);
    lb = { box, row, letter, z: 1, cx: 0.5, cy: 0.5 };
    if (lbPlace()) redraw();                      // the grid has less room now
  }
  if (lb.row !== row || lb.letter !== letter) {      // a new image: nothing selected
    lb.sel = null;
    if (!keep) Object.assign(lb, { z: 1, cx: 0.5, cy: 0.5 });
  }
  lb.row = row; lb.letter = letter;
  lbShow(); lbHere(true);
}
// The selected mark: the one clicked last, or else the last one set
function lbSelected(spots) {
  if (!spots.length) return null;
  return lb.sel !== null && lb.sel !== undefined && lb.sel < spots.length ? lb.sel : spots.length - 1;
}
function lbRemoveSelected() {
  if (!lb || !last) return;
  const spots = (last.c.flaws || {})[lb.row + "|" + lb.letter] || [], i = lbSelected(spots);
  if (i === null || (last.c.blind && last.c.names)) return;
  lb.sel = null;
  flaw(lb.row, lb.letter, { remove: i });
}
function lbDrop() { if (!lb) return; lb.box.remove(); document.removeEventListener("keydown", lbKey); lb = null; lbPlace(); }
function lbClose() { lbDrop(); redraw(); }
function lbShow() {
  if (!lb || !last) return;              // an image that arrives after the view was closed
  const { c, done } = last, r = done[lb.row + "|" + lb.letter];
  if (!r) return;
  const img = lb.box.querySelector("img");
  if (img.dataset.path !== r.path) { img.src = imgUrl(r); img.dataset.path = r.path; }
  const row = c.rows.find(x => x.key === lb.row) || {}, picked = (c.picks || {})[lb.row] === lb.letter;
  const spots = (c.flaws || {})[lb.row + "|" + lb.letter] || [], marking = !(c.blind && c.names);
  const layer = lb.box.querySelector(".spots");
  const sel = lbSelected(spots);
  layer.innerHTML = spots.map(([x, y, w], i) => '<span class="spot' + (marking && i === sel ? " sel" : "") + '" title="' +
    (marking ? "Click to select this mark and change its word" : "") + '" data-i="' + i + '"><i class="n">' + (i + 1) + "</i>" +
    (w ? '<i class="w">' + esc(w) + "</i>" : "") + "</span>").join("");
  lbView();
  const word = lb.box.querySelector("#lbword"), why = lb.box.querySelector(".why");
  why.style.visibility = marking && spots.length ? "visible" : "hidden";   // its room is kept, so the image does not jump
  if (document.activeElement !== word) word.value = (sel !== null && spots[sel][2]) || "";
  word.placeholder = "Why mark " + (sel === null ? "" : sel + 1) + "? A word (optional), Enter to keep";
  layer.querySelectorAll(".spot").forEach(el => el.addEventListener("click", e2 => { e2.stopPropagation();
    if (!marking) return;
    lb.sel = Number(el.dataset.i); lbShow(); word.focus(); word.select(); }));
  // the reasons in words under the image, so the motivation is there even where a mark is small
  lb.box.querySelector(".notes").innerHTML = spots.length ? spots.map(([x, y, w], i) => "<b>" + (i + 1) + "</b> " + (w ? esc(w) : '<span class="muted">no word</span>')).join(" &middot; ") : "";
  const code = c.what === "both" ? "checkpoint " + lb.letter[0] + " with text encoder " + lb.letter.slice(1) : "";
  lb.box.querySelector(".cap").replaceChildren(...[el("b", {}, lb.letter), c.names ? el("span", {}, c.names[lb.letter]) : code ? el("span", {}, code) : null,
    picked ? el("span", { className: "tag", style: "background:var(--accent)" }, "\u2605 pick") : null,
    spots.length ? el("span", { className: "tag", style: "background:var(--bad)" }, spots.length + (spots.length === 1 ? " mark" : " marks")) : null,
    el("span", { className: "muted" }, (row.label || "") + " \u00b7 seed " + row.seed + (stepText(row) ? " \u00b7 " + stepText(row) : "") + (cfgOf(c, lb.row + "|" + lb.letter) ? " \u00b7 " + cfgOf(c, lb.row + "|" + lb.letter) : ""), ...(row.own_frame && row.size ? [" \u00b7 ", frameNote(row)] : [])),
    el("span", { className: "muted" }, lbWhere(c)), c.judge && c.blind && !c.names ? el("span", { className: "muted" }, "You judge on: " + c.judge) : null].filter(x => x));
  lbMap(c, done); lbHere(false);
}
function lbKey(e, fromWord) {
  if (!lb || !last) return;
  // beside the grid the rest of the page can be used too: typing there, or Enter on a button, is not meant for this view
  const onSlider = e.target && e.target.id === "lbzoom" && !/^(Arrow|Home|End|Page)/.test(e.key);      // the slider needs only its own keys
  if (!fromWord && !onSlider && e.target && (["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName) || (e.key === "Enter" && e.target.closest && e.target.closest("button, a, summary")))) return;
  const { c } = last, cells = lbCells(), i = cells.findIndex(x => x.row === lb.row && x.letter === lb.letter);
  if (i < 0) return;
  const along = (li, dir) => cells.filter(x => x.li === li && (x.ri - cells[i].ri) * dir > 0).sort((a, b) => (a.ri - b.ri) * dir)[0];      // the next row that has an image
  const here = cells[i], go = x => { if (x) { e.preventDefault(); openAt(x.row, x.letter, true); } };
  const k = e.key;
  if (k === "Escape") { e.preventDefault(); lbClose(); return; }
  if (k === "x" || k === "X") { e.preventDefault(); lb.sel = null; flaw(here.row, here.letter, { undo: true }); return; }
  if (k === "Delete" || k === "Backspace") { e.preventDefault(); lbRemoveSelected(); return; }
  if (k === "f" || k === "F" || k === "Enter") { e.preventDefault(); if (c.blind && !c.names && (c.picks || {})[here.row] !== here.letter) pick(here.row, here.letter); return; }
  // the character, not the place of the key: on many keyboards the brackets are typed with AltGr (Ctrl+Alt to a browser)
  if ((k === "[" || k === "]") && !e.metaKey) { e.preventDefault(); lbZoom(lb.z + (k === "]" ? 0.1 : -0.1)); return; }
  if (k === "0" && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); lbZoom(1); return; }
  if (k !== "ArrowLeft" && k !== "ArrowRight" && k !== "ArrowUp" && k !== "ArrowDown") return;
  const fwd = k === "ArrowRight" || k === "ArrowDown";
  if (e.ctrlKey || e.metaKey) { if (k === "ArrowLeft" || k === "ArrowRight") go(fwd ? cells[cells.length - 1] : cells[0]); return; }
  if (k === "ArrowUp" || k === "ArrowDown") { go(along(here.li, fwd ? 1 : -1)); return; }
  if (e.shiftKey) {
    if (c.what === "both") {          // the first image of the next / previous block in this row
      const block = l => l.slice(1), blocks = [...new Set(c.letters.map(block))], bi = blocks.indexOf(block(here.letter));
      const to = blocks[bi + (fwd ? 1 : -1)];
      go(to === undefined ? null : cells.find(x => x.ri === here.ri && block(x.letter) === to));
    } else go(along(here.li, fwd ? 1 : -1));
    return;
  }
  go(cells[i + (fwd ? 1 : -1)]);
}
// Where the picture itself is in its box (object-fit: contain leaves bands when the box has another shape), at zoom z with the spot
// cx, cy (0 to 1) in the middle, as far as that goes: a side that is larger than the box always fills it, a smaller one is centred
function zoomRect(bw, bh, nw, nh, z, cx, cy) {
  const scale = Math.min(bw / nw, bh / nh) * z, w = nw * scale, h = nh * scale;
  const at = (size, room, c) => size <= room ? (room - size) / 2 : Math.min(0, Math.max(room - size, room / 2 - c * size));
  return { left: at(w, bw, cx), top: at(h, bh, cy), width: w, height: h };
}
// The spot in the middle of the box when the picture is moved by dx, dy and then grows by a factor around px, py
function zoomSpot(bw, bh, rect, px, py, grow, dx, dy) {
  const along = (room, at, size, p, d) => (p - at) / size + (room / 2 - p - d) / (size * grow);
  return { cx: along(bw, rect.left, rect.width, px, dx), cy: along(bh, rect.top, rect.height, py, dy) };
}
function contentRect(img, z = 1, cx = 0.5, cy = 0.5) {
  const { width, height } = img.parentNode.getBoundingClientRect();      // the stage is as large as the image's box, and not zoomed itself
  return zoomRect(width, height, img.naturalWidth || width, img.naturalHeight || height, z, cx, cy);
}
// Puts the image and its marks where the zoom says. The marks keep their own size; one whose spot is out of sight is hidden
function lbView() {
  const img = lb.box.querySelector(".stage img"), stage = img.parentNode, room = stage.getBoundingClientRect(), zoomed = lb.z > 1;
  const fit = contentRect(img), rect = contentRect(img, lb.z, lb.cx, lb.cy), spots = (last.c.flaws || {})[lb.row + "|" + lb.letter] || [];
  img.style.transform = zoomed ? "translate(" + (rect.left - fit.left * lb.z) + "px, " + (rect.top - fit.top * lb.z) + "px) scale(" + lb.z + ")" : "";
  img.draggable = !zoomed;                            // zoomed in, a drag moves the picture instead of taking it along
  stage.classList.toggle("zoomed", zoomed);
  stage.querySelectorAll(".spot").forEach(el => {
    const [x, y] = spots[Number(el.dataset.i)] || [0, 0], left = rect.left + x * rect.width, top = rect.top + y * rect.height;
    el.style.left = left + "px"; el.style.top = top + "px";
    el.style.visibility = zoomed && (left < 0 || top < 0 || left > room.width || top > room.height) ? "hidden" : "";
  });
  byId("lbzoom").value = Math.round(lb.z * 100);
  byId("lbzoomed").textContent = Math.round(lb.z * 100) + "%";
}
// Moves the picture by dx, dy, or to zoom z around px, py in the box; what is kept is what is really shown, so within its edges
function lbMove(z, px, py, dx, dy) {
  const img = lb.box.querySelector(".stage img"), { width: bw, height: bh } = img.parentNode.getBoundingClientRect();
  if (!bw || !bh) return;
  const to = zoomSpot(bw, bh, contentRect(img, lb.z, lb.cx, lb.cy), px, py, z / lb.z, dx, dy), at = contentRect(img, z, to.cx, to.cy);
  Object.assign(lb, { z, cx: (bw / 2 - at.left) / at.width, cy: (bh / 2 - at.top) / at.height });
  lbView();
}
// To another zoom, in steps of 10%; what is at px, py stays there, by default the middle
function lbZoom(z, px, py) {
  const room = lb.box.querySelector(".stage").getBoundingClientRect();
  z = Math.min(4, Math.max(1, Math.round(z * 10) / 10));
  if (z !== lb.z) lbMove(z, px === undefined ? room.width / 2 : px, py === undefined ? room.height / 2 : py, 0, 0);
}
function lbZoomEvents(box) {
  const stage = box.querySelector(".stage"), img = stage.querySelector("img"), slider = box.querySelector("#lbzoom");
  let down = null, moved = false, turned = 0, byMouse = false;         // down: where the button went down, and since a drag began where the pointer was last
  const inBox = e => { const r = stage.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  slider.addEventListener("input", () => lbZoom(slider.value / 100));
  slider.addEventListener("dblclick", () => lbZoom(1));
  // after the mouse the keys are for the images again; someone who came to the slider with Tab stays on it
  slider.addEventListener("pointerdown", () => { byMouse = true; });
  slider.addEventListener("keydown", () => { byMouse = false; });
  ["change", "click"].forEach(on => slider.addEventListener(on, () => { if (byMouse) slider.blur(); }));
  stage.addEventListener("wheel", e => {
    const [px, py] = inBox(e), at = contentRect(img, lb.z, lb.cx, lb.cy);
    if (!e.deltaY || px < at.left || py < at.top || px > at.left + at.width || py > at.top + at.height) return;
    e.preventDefault();
    const by = e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 100 : 1);      // a notch is about 100: two steps
    turned = (turned * by < 0 ? 0 : turned) + by;
    const steps = Math.trunc(turned / 50);
    turned -= steps * 50;
    if (steps) lbZoom(lb.z - steps / 10, px, py);
  }, { passive: false });
  box.addEventListener("pointerdown", () => { down = null; moved = false; }, true);
  stage.addEventListener("pointerdown", e => { if (e.button === 0 && e.isPrimary) down = [e.clientX, e.clientY]; });
  // a word being typed keeps its field while the picture is moved
  stage.addEventListener("mousedown", e => { if (lb.z > 1 && document.activeElement === byId("lbword")) e.preventDefault(); });
  stage.addEventListener("pointermove", e => {
    if (!down) return;
    if (!(e.buttons & 1)) { down = null; return; }
    const dx = e.clientX - down[0], dy = e.clientY - down[1];
    if (!moved && Math.hypot(dx, dy) <= 4) return;    // a hand is never quite still: this is still a click
    if (!moved && lb.z > 1) { stage.setPointerCapture(e.pointerId); stage.classList.add("panning"); }
    moved = true;
    if (lb.z === 1) return;
    down = [e.clientX, e.clientY];
    lbMove(lb.z, 0, 0, dx, dy);
  });
  ["pointerup", "pointercancel"].forEach(on => stage.addEventListener(on, () => { down = null; stage.classList.remove("panning"); }));
  // the click that ends a drag is no click: no mark, no selecting, and no closing when it ends beside the image
  box.addEventListener("click", e => { if (moved && e.detail) { e.stopPropagation(); e.preventDefault(); } moved = false; }, true);
}
function lbClickImage(e) {
  if (!lb || !last) return;
  const c = last.c;
  if (c.blind && c.names) return;                     // fixed once the names are shown
  const img = e.currentTarget, r = img.parentNode.getBoundingClientRect(), rect = contentRect(img, lb.z, lb.cx, lb.cy);
  const x = (e.clientX - r.left - rect.left) / rect.width, y = (e.clientY - r.top - rect.top) / rect.height;
  if (x < 0 || x > 1 || y < 0 || y > 1) return;
  const at = { row: lb.row, letter: lb.letter };
  flaw(at.row, at.letter, { x: Math.round(x * 10000) / 10000, y: Math.round(y * 10000) / 10000 }).then(() => {
    if (!lb || lb.row !== at.row || lb.letter !== at.letter) return;
    lb.sel = null; lbShow();                          // the new mark is the last one, so it is the selected one
    const word = lb.box.querySelector("#lbword"); word.value = ""; word.focus();
  });
}
async function flaw(row, letter, how) {
  try { await act("gen-compare-flaw", Object.assign({ row, letter }, how)); shown = ""; draw(await call("/api/gen/compare")); return true; }
  catch (e) { document.getElementById("saved").textContent = e.message; }
}
async function pick(row, letter) {
  const c = last && last.c;
  if (!c) return;
  try { await act("gen-compare-pick", { row, letter: (c.picks || {})[row] === letter ? null : letter }); shown = "";
        draw(await call("/api/gen/compare")); }
  catch (e) { document.getElementById("saved").textContent = e.message; }
}
// 0.96.0: a test prompt made in its own frame says so, with its size
function frameNote(row) {
  return el("span", { title: "This test prompt was made in the frame it was written for" },
    (last && last.c.mode === "best" ? "" : Number(row.size[0]) + "\u00d7" + Number(row.size[1]) + ", ") + "own frame");
}
// A place still waiting has the shape of the images that are there already
function ratio(img) { document.documentElement.style.setProperty("--ratio", img.naturalWidth + " / " + img.naturalHeight); }
let pollTimer = null;
async function poll() {
  clearTimeout(pollTimer);
  try { const was = state && state.tunnel_ready; state = await call("/api/gen/compare"); draw(state); drawGo();
    if (!was && state.tunnel_ready && !opts) loadOptions(); }
  catch (e) { document.getElementById("progress").textContent = e.message; }
  clearTimeout(pollTimer);
  pollTimer = setTimeout(poll, document.hidden ? 6000 : 2000);
}
// The ticker of SMACLE Generate, under the comparison: one loop of its own, started once at the end of this script. While a
// comparison of checkpoints is blind SMACLE only tells this page a percentage: steps, speed and time could give a column away.
let tickTimer = null;
async function tick() {
  clearTimeout(tickTimer);
  let busy = false;
  try { const st = await call("/api/gen/compare-ticker"); busy = st.running;
    if (st.hidden) byId("ticker").textContent = [st.gpu && st.gpu.name, st.running && st.max ? st.value + "% of this image" : "", "attention: " + (st.attention || "unknown"),
      "speed and time are left out while the names are hidden"].filter(Boolean).join(" \u00b7 ");
    else drawTicker(st); } catch (e) {}
  tickTimer = setTimeout(tick, document.hidden ? 6000 : busy ? 800 : 2500);
}
window.addEventListener("resize", () => { if (last) { lbPlace(); shown = ""; poll(); } });      // asks again: the state kept here can be older than a reveal
async function reveal() {
  if (document.getElementById("reveal").disabled) return;
  const w = last && last.c.what;
  if (!confirm("Show which " + (w === "both" ? "checkpoint and encoder are behind each code" : (w === "checkpoints" ? "checkpoint" : "encoder") + " is which letter") + "? Your picks stay as they are from then on (you can hide the names again).")) return;
  await showNames();
}
async function showNames() { try { await act("gen-compare-reveal"); shown = ""; draw(await call("/api/gen/compare")); } catch (e) {} }
async function revealAnyway() {
  if (confirm("Show the names now, without a pick in every " + rowWord(last.c) + "? Your picks and marks stay as they are from then on (you can hide the names again).")) await showNames();
}
async function hideNames() { try { await act("gen-compare-hide"); byId("ticker").textContent = ""; shown = ""; draw(await call("/api/gen/compare")); } catch (e) {} }
// 0.87.2 (the author): a contact sheet at the images' own size, to look closely; only a very large sheet is made smaller
const SHEET_MAX = 50e6;     // pixels; 16 images of 832 x 1216 are 16 million
// 1.3.0: a browser gives an empty picture, without a word, for a canvas past its own limits; these stay below those
const SHEET_SIDE = 32000, SHEET_AREA = 110e6;
const loadImage = r => new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = imgUrl(r); });
let saving = false;
async function saveGrid(judged) {
  if (!last || saving) return;
  const btn = document.getElementById(judged ? "savejudged" : "save"), label = btn.textContent, note = document.getElementById("saved");
  saving = true; btn.disabled = true; btn.textContent = "Making the image…"; note.textContent = "";
  try {
    const { c, done } = last, size = {};
    // 1.3.0: one image at a time (200 at once take a few GB): first only their sizes, then each one again to draw it
    let any = null, missed = 0;
    for (const [k, r] of Object.entries(done)) { const im = await loadImage(r);
      if (im) { size[k] = [im.naturalWidth, im.naturalHeight]; any = any || { naturalWidth: im.naturalWidth, naturalHeight: im.naturalHeight }; im.src = ""; } }
    if (!any) { note.textContent = "No image could be read."; return; }
    const lay = layoutOf(c);           // 1.4.0: the blocks as they are on the screen, with a gap between them
    // 0.96.0: a test in its own frame makes rows of another shape: every row as high as its own images, every column
    // as wide as the widest image, each image at its own shape (until 0.95.0 all were drawn in the first one's shape)
    // 1.3.0: with settings per type the images of a row get one width, as a size of its own would give a column away
    const drawn = {};
    const rowNat = c.rows.map(row => { let w = 0, h = 0;
      const wide = Math.max(0, ...c.letters.map(l => (size[row.key + "|" + l] || [0])[0]));
      c.letters.forEach(l => { const s = size[row.key + "|" + l]; if (!s) return;
        const d = drawn[row.key + "|" + l] = c.mode === "best" && row.size ? [wide, wide * row.size[1] / row.size[0]] : s; w = Math.max(w, d[0]); h = Math.max(h, d[1]); });
      return w ? [w, h] : (row.size ? [Number(row.size[0]), Number(row.size[1])] : [any.naturalWidth, any.naturalHeight]); });
    const natW = Math.max(...rowNat.map(x => x[0])), natH = rowNat.reduce((sum, x) => sum + x[1], 0);
    const cv = document.createElement("canvas");
    let g = cv.getContext("2d");
    const wrap = (text, max) => { const out = []; let line = "";
      String(text).split(" ").forEach(w => { const t = line ? line + " " + w : w;
        if (g.measureText(t).width > max && line) { out.push(line); line = w; } else line = t; });
      if (line) out.push(line); return out; };
    // 0.95.0: in "Save with my picks and marks" every image gets its marks' reasons in words underneath, so a row is
    // as much higher as its longest list of reasons needs
    const notesOf = (row, l) => ((c.flaws || {})[row.key + "|" + l] || []).map(([fx, fy, w], i) => (i + 1) + " " + (w || "\u2014")).join(" \u00b7 ");
    // under the grid: how it was made, what was not made (with names only once they are shown), the test prompts
    const reasons = {};
    (c.na || []).forEach(x => (reasons[x.reason] = reasons[x.reason] || []).push(x.name));
    const under = [modeText(c), judged && c.judge ? "Judged on: " + c.judge + "." : ""].filter(Boolean).concat(Object.entries(reasons).map(([why, names]) => "N/A: " + (c.names ? names.join(", ") :
      names.length + (names.length === 1 ? " checkpoint" : " checkpoints")) + " not made: " + why + "."), Object.entries(c.legend || {}).map(([l, t]) => l + ": " + t));
    const layout = scale => {
      const cw = Math.round(natW * scale), rowH = rowNat.map(x => Math.round(x[1] * scale));
      const u = Math.max(1, cw / 400);                     // letters and labels grow with the images
      const pad = Math.round(8 * u), left = Math.round(130 * u), top = Math.round((c.names ? 46 : 30) * u);
      const gap = Math.round(34 * u), nlh = Math.round(19 * u), widthOf = k => drawn[k] ? Math.round(drawn[k][0] * scale) : cw;
      g.font = Math.round(14 * u) + "px sans-serif";
      let x0 = 0, y0 = 0, width = 0, bottom = 0;
      const tables = lay.tables.map(t => {
        const colX = {}, rowY = {}; let x = x0 + left, y = y0 + top;
        t.groups.forEach((letters, i) => { if (i) x += gap; letters.forEach(l => { colX[l] = x; x += cw + pad; }); });
        t.rows.forEach(row => { if (t.starts.has(row.key)) y += gap;
          const extra = (c.names && c.cfgs ? nlh : 0) + (!judged ? 0 : Math.max(0, ...t.groups.flat().map(l => { const text = notesOf(row, l);
            return text ? wrap(text, widthOf(row.key + "|" + l) - Math.round(8 * u)).length * nlh + Math.round(8 * u) : 0; })));
          rowY[row.key] = y; y += rowH[c.rows.indexOf(row)] + pad + extra; });
        const at = { x: x0, y: y0, colX, rowY, rows: t.rows };
        width = Math.max(width, x); bottom = Math.max(bottom, y);
        if (lay.below) y0 = y + gap; else x0 = x + gap;
        return at; });
      const legend = [];
      g.font = Math.round(13 * u) + "px sans-serif";
      under.forEach(t => legend.push(...wrap(t, width - Math.round(24 * u))));
      const legendTop = bottom + Math.round(8 * u), lh = Math.round(19 * u);
      return { cw, rowH, u, left, width, legend, nlh, tables, legendTop, lh, height: legendTop + (legend.length ? legend.length * lh + Math.round(12 * u) : 0) };
    };
    let scale = Math.min(1, Math.sqrt(SHEET_MAX / (c.letters.length * natW * natH))), at = layout(scale);
    for (let i = 0; i < 40 && (at.width > SHEET_SIDE || at.height > SHEET_SIDE || at.width * at.height > SHEET_AREA); i++) { scale *= 0.93; at = layout(scale); }
    const tooBig = "This comparison is too large for one image in this browser, so nothing was saved. The images themselves are in your folder.";
    if (at.width > SHEET_SIDE || at.height > SHEET_SIDE || at.width * at.height > SHEET_AREA || at.cw < 60) { note.textContent = tooBig; return; }
    const { cw, rowH, u, left, legend, nlh, tables, legendTop, lh } = at;
    cv.width = at.width; cv.height = at.height;
    g = cv.getContext("2d");
    if (!g) { note.textContent = tooBig; return; }
    g.fillStyle = "#ffffff"; g.fillRect(0, 0, cv.width, cv.height);
    if (g.getImageData(cv.width - 1, cv.height - 1, 1, 1).data[3] !== 255) { note.textContent = tooBig; return; }   // an empty canvas
    g.fillStyle = "#111111"; g.textAlign = "center"; g.imageSmoothingQuality = "high";
    tables.forEach(t => Object.entries(t.colX).forEach(([l, from]) => { const x = from + cw / 2;
      g.font = "bold " + Math.round(20 * u) + "px sans-serif"; g.fillText(l, x, t.y + Math.round(22 * u));
      if (c.names) { g.font = Math.round(13 * u) + "px sans-serif"; g.fillText(c.names[l].slice(0, 52), x, t.y + Math.round(40 * u)); } }));
    g.textAlign = "left"; g.font = Math.round(13 * u) + "px sans-serif";
    for (const t of tables) for (const row of t.rows) { const i = c.rows.indexOf(row), y = t.rowY[row.key], lx = t.x + Math.round(6 * u);
      g.font = "bold " + Math.round(13 * u) + "px sans-serif";
      const label = wrap(row.label, left - Math.round(12 * u));
      label.forEach((words, k) => g.fillText(words, lx, y + Math.round((18 + 17 * k) * u)));
      g.font = Math.round(13 * u) + "px sans-serif";
      g.fillText("seed " + row.seed, lx, y + Math.round((18 + 17 * label.length) * u));
      let below = 35 + 17 * label.length;
      if (stepText(row)) { g.font = "bold " + Math.round(13 * u) + "px sans-serif"; g.fillText(stepText(row), lx, y + Math.round(below * u)); below += 17;
        g.font = Math.round(13 * u) + "px sans-serif"; }
      if (row.own_frame && row.size) g.fillText((c.mode === "best" ? "" : Number(row.size[0]) + "\u00d7" + Number(row.size[1]) + ", ") + "own frame", lx,
                                                y + Math.round(below * u));
      for (const l of Object.keys(t.colX)) { const d = drawn[row.key + "|" + l];
        if ((c.empty || []).includes(row.key + "|" + l)) { g.save(); g.fillStyle = "#777777"; g.fillText(EMPTY, t.colX[l] + Math.round(8 * u), y + Math.round(18 * u)); g.restore(); }
        if (!d) continue;
        const im = await loadImage(done[row.key + "|" + l]); if (!im) { missed++; continue; }
        const iw = Math.round(d[0] * scale), ih = Math.round(d[1] * scale);
        const x0 = t.colX[l] + Math.round((cw - iw) / 2); const nw = im.naturalWidth, nh = im.naturalHeight,
          sw = Math.min(nw, nh * d[0] / d[1]), sh = Math.min(nh, nw * d[1] / d[0]);           // the row's shape: at most a thin edge falls off
        g.drawImage(im, (nw - sw) / 2, (nh - sh) / 2, sw, sh, x0, y, iw, ih); im.src = "";
        const own = cfgOf(c, row.key + "|" + l), under = own ? nlh : 0;       // its own CFG under it, once the names are shown
        if (own) g.fillText(own, x0 + Math.round(4 * u), y + rowH[i] + Math.round(16 * u));
        if (!judged) continue;
        // 0.94.0: your picks and marks drawn on, only in "Save with my picks and marks"
        if ((c.picks || {})[row.key] === l) {
          g.save(); g.strokeStyle = "#5b4bdb"; g.lineWidth = Math.round(8 * u); g.strokeRect(x0 + g.lineWidth / 2, y + g.lineWidth / 2, iw - g.lineWidth, ih - g.lineWidth);
          g.fillStyle = "#5b4bdb"; g.fillRect(x0, y, Math.round(90 * u), Math.round(28 * u));
          g.fillStyle = "#ffffff"; g.font = "bold " + Math.round(16 * u) + "px sans-serif"; g.fillText("\u2605 pick", x0 + Math.round(8 * u), y + Math.round(20 * u)); g.restore(); }
        // 0.95.0: an open ring with its number, so the flaw itself stays visible; the reasons go under the image
        ((c.flaws || {})[row.key + "|" + l] || []).forEach(([fx, fy, w], k) => {
          const cx = x0 + fx * iw, cy = y + fy * ih, r = Math.round(18 * u);
          g.save();
          [["#ffffff", 7], ["#d92d20", 3.5]].forEach(([col, lw]) => { g.strokeStyle = col; g.lineWidth = Math.round(lw * u);
            g.beginPath(); g.arc(cx, cy, r, 0, 2 * Math.PI); g.stroke(); });
          const bx = cx + r * 0.8, by = cy - r * 0.8, br = Math.round(11 * u);
          g.fillStyle = "#ffffff"; g.beginPath(); g.arc(bx, by, br + Math.round(2 * u), 0, 2 * Math.PI); g.fill();
          g.fillStyle = "#d92d20"; g.beginPath(); g.arc(bx, by, br, 0, 2 * Math.PI); g.fill();
          g.fillStyle = "#ffffff"; g.font = "bold " + Math.round(13 * u) + "px sans-serif"; g.textAlign = "center";
          g.fillText(String(k + 1), bx, by + Math.round(4.5 * u));
          g.restore(); });
        const why = notesOf(row, l);
        if (why) { g.save(); g.fillStyle = "#d92d20"; g.font = Math.round(14 * u) + "px sans-serif";
          wrap(why, iw - Math.round(8 * u)).forEach((line, k) => g.fillText(line, x0 + Math.round(4 * u), y + rowH[i] + under + Math.round(16 * u) + k * nlh));
          g.restore(); } } }
    legend.forEach((t, k) => g.fillText(t, Math.round(12 * u), legendTop + Math.round(14 * u) + k * lh));
    if (missed) { note.textContent = missed + " image(s) could not be read while the sheet was made, so nothing was saved. Try again."; return; }
    const blob = await new Promise(ok => cv.toBlob(ok, "image/png"));
    if (!blob) { note.textContent = tooBig; return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
    a.download = "SMACLE-compare-" + c.run + (c.names ? "" : "-blind") + (judged ? "-judged" : "") + ".png"; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    note.textContent = "Saved, " + cv.width + " x " + cv.height + " pixels, about " + Math.max(1, Math.round(blob.size / 1e6)) + " MB" +
      (scale < 1 ? ": made smaller (" + Math.round(scale * 100) + "% of the images' own size) to keep the file manageable." : c.mode === "best" ? ", the images of a row at one width." : ", at the images' own size.");
  } catch (e) { note.textContent = "The sheet could not be made, so nothing was saved: " + e.message; }
  finally { saving = false; btn.disabled = false; btn.textContent = label; }
}
// ---- The same as in SMACLE Generate's page (tests/test_xyz.py keeps them the same): the ticker, and reading a dropped PNG ----
function fmtTime(sec) { return sec >= 60 ? Math.floor(sec / 60) + "m " + (sec % 60) + "s" : sec + "s"; }
// The one line with the GPU, VRAM, it/s, step, ETA and attention, in #ticker
function drawTicker(st) {
  const parts = [];
  if (st.gpu && st.gpu.name) parts.push("<b>" + esc(st.gpu.name) + "</b>");
  if (st.gpu && st.gpu.total) parts.push("VRAM " + ((st.gpu.total - st.gpu.free) / 1073741824).toFixed(1) + "/" + (st.gpu.total / 1073741824).toFixed(0) + " GB");
  if (st.running) {
    parts.push("<b>" + (st.rate ? st.rate.toFixed(2) + " it/s" : "… it/s") + "</b>");
    if (st.max) parts.push("step " + st.value + "/" + st.max);
    if (st.eta !== null && st.eta !== undefined) parts.push("ETA " + fmtTime(st.eta));
    if (st.elapsed !== null && st.elapsed !== undefined) parts.push("elapsed " + fmtTime(st.elapsed));
  } else if (st.last_duration) parts.push("last image " + st.last_duration + " s");
  parts.push("attention: <b>" + esc(st.attention || "unknown") + "</b>");
  document.getElementById("ticker").innerHTML = parts.join(" &middot; ");
}
// The text chunks of a PNG (null: not a PNG)
function pngTexts(buf) {
  const u = new Uint8Array(buf), d = new DataView(buf), sig = [137, 80, 78, 71, 13, 10, 26, 10];
  if (u.length < 8 || sig.some((b, i) => u[i] !== b)) return null;
  const out = []; let pos = 8, total = 0;
  while (pos + 12 <= u.length) {
    const len = d.getUint32(pos), type = String.fromCharCode(u[pos + 4], u[pos + 5], u[pos + 6], u[pos + 7]);
    if (pos + 12 + len > u.length) break;
    if ((type === "tEXt" || type === "iTXt" || type === "zTXt") && total + len <= 8000000) {
      let s = ""; const body = u.subarray(pos + 8, pos + 8 + len);
      for (let i = 0; i < body.length; i += 32768) s += String.fromCharCode.apply(null, body.subarray(i, i + 32768));
      out.push({ type: type, data: btoa(s) }); total += len;
    }
    if (type === "IEND") break;
    pos += 12 + len;
  }
  return out;
}
// What is being dragged: a file, a link, or something else
function dropKind(e) {
  const t = e.dataTransfer ? [...e.dataTransfer.types] : [];
  return t.includes("Files") ? "file" : t.includes("text/uri-list") ? "link" : "";
}
loadOptions();
tick();
poll().then(() => { if (state && state.compare) byId("setup").open = false; });
</script>
</body>
</html>
"""

TEKK_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE Snake</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --cable:#0e9fb8; --gpu:#b45309; --ok:#1f8a4c; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --cable:#38d6ef; --gpu:#fbbf24; --ok:#4ade80; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:14px/1.45 system-ui, "Segoe UI", sans-serif; }
  main { max-width:560px; margin:0 auto; padding:16px; }
  h1 { font-size:20px; margin:0 0 4px; }
  .muted { color:var(--muted); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; margin:12px 0; }
  canvas { display:block; width:100%; height:auto; background:var(--bg); border-radius:8px; border:1px solid var(--line); }
  .row { display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; margin-bottom:8px; }
  #notice { text-align:center; margin-top:8px; min-height:1.5em; font-weight:600; }
  #effect { text-align:center; min-height:1.4em; font-size:13px; }
  .legend { display:grid; grid-template-columns:1fr 1fr; gap:2px 14px; font-size:12px; }
  .legend b { font-weight:600; }
  .silly { font-size:12px; color:var(--muted); font-style:italic; }
  footer { color:var(--muted); font-size:11px; margin-top:12px; border-top:1px solid var(--line); padding-top:10px; }
</style>
</head>
<body>
<main>
  <h1>SMACLE Snake</h1>
  <div class="silly"><b>Snake disclaimer.</b> In this game SMACLE stands for <b>S</b>lither <b>M</b>indfully
    <b>A</b>round <b>C</b>orners, <b>L</b>est <b>E</b>verything ends. Do not SMACK into the edges. Cables are not
    responsible for knots tied by their operators. No GPUs were harmed in the making of this game; they were merely
    collected. Power-ups are provided "as is", power-downs even more so. Any resemblance to your actual Vast.ai bill
    is purely coincidental, and your balance will not go up, however many GPUs you collect.</div>
  <div class="card">
    <div class="row"><span>GPUs collected: <b id="score">0</b></span><span>Best on this PC: <b id="best">0</b></span></div>
    <canvas id="board" width="480" height="480" aria-label="Snake game"></canvas>
    <div id="effect" class="muted"></div>
    <div id="notice">Press an arrow key to start.</div>
  </div>
  <div class="card">
    <div class="muted" style="margin-bottom:4px">Arrow keys or WASD to steer, space to pause, Enter to start again.
      Now and then something turns up for a few seconds:</div>
    <div class="legend">
      <span>&#x1F4B2; <b>Auto top-up</b>: +3 GPUs</span>
      <span>&#x1F4C8; <b>Price surge</b>: faster for a while</span>
      <span>&#x1F9F9; <b>Clean-up</b>: a shorter cable</span>
      <span>&#x1F500; <b>No Clip Type Selected</b>: steering reversed</span>
      <span>&#x1F6E1;&#xFE0F; <b>Lasting connection</b>: through the walls</span>
      <span>&#x1F512; <b>Early Access</b>: -2 GPUs</span>
      <span>&#x1F422; <b>Price drop</b>: slower for a while</span>
      <span>&#x23F3; <b>SSH time-out</b>: the cable hangs a moment</span>
    </div>
  </div>
  <div class="muted">This game: $0.000 an hour. It runs on your own PC, the instance is not involved.
    <a href="/">Back to SMACLE</a></div>
  <footer>SMACLE __VERSION__ &middot; by TheTekknician<br>__DISCLAIMER__</footer>
</main>
<script>
const N = 24, C = 20, STEP = 140;              // 24 x 24 cells; one step every 140 ms (calm, no flashing)
const calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const board = document.getElementById("board"), g = board.getContext("2d");
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
// Power-ups and power-downs: one at a time, now and then, gone again after a while (nothing blinks)
const KINDS = {
  topup:  {icon: "\u{1F4B2}", name: "Auto top-up", good: true},
  broom:  {icon: "\u{1F9F9}", name: "Clean-up", good: true},
  shield: {icon: "\u{1F6E1}️", name: "Lasting connection", good: true, secs: 10},
  turtle: {icon: "\u{1F422}", name: "Price drop", good: true, secs: 8},
  surge:  {icon: "\u{1F4C8}", name: "Price surge", good: false, secs: 8},
  noclip: {icon: "\u{1F500}", name: "No Clip Type Selected", good: false, secs: 6},
  lock:   {icon: "\u{1F512}", name: "Early Access", good: false},
  hang:   {icon: "⏳", name: "SSH time-out", good: false, secs: 1.5}};
let snake, dir, next, food, item, score, timer = null, paused = false, over = false, started = false;
let effects = {}, nextItemAt = 0;
let best = 0;
try { best = parseInt(localStorage.getItem("smacle-snake-best") || "0", 10) || 0; } catch (e) {}
document.getElementById("best").textContent = best;
const now = () => performance.now();
const free = () => { let p; do { p = {x: Math.floor(Math.random() * N), y: Math.floor(Math.random() * N)}; }
  while (snake.some(q => q.x === p.x && q.y === p.y) || (food && food.x === p.x && food.y === p.y)
         || (item && item.x === p.x && item.y === p.y)); return p; };
function reset() {
  snake = [{x: 11, y: 12}, {x: 10, y: 12}, {x: 9, y: 12}];
  dir = {x: 1, y: 0}; next = dir; score = 0; over = false; paused = false; started = false;
  food = null; item = null; effects = {}; nextItemAt = now() + 6000;
  food = free();
  setScore(0); showEffects(); draw();
}
function setScore(v) { score = Math.max(0, v); document.getElementById("score").textContent = score; }
function active(kind) { return (effects[kind] || 0) > now(); }
function showEffects() {
  const parts = Object.keys(effects).filter(active).map(k =>
    KINDS[k].icon + " " + KINDS[k].name + ": " + Math.ceil((effects[k] - now()) / 1000) + " s");
  document.getElementById("effect").textContent = parts.join("  ·  ");
}
function cell(x, y, colour, inset) {
  g.fillStyle = colour;
  g.beginPath(); g.roundRect(x * C + inset, y * C + inset, C - 2 * inset, C - 2 * inset, 5); g.fill();
}
function draw() {
  g.clearRect(0, 0, board.width, board.height);
  cell(food.x, food.y, css("--gpu"), 2);                       // the GPU: a little card with three fins
  g.fillStyle = css("--card");
  for (let i = 0; i < 3; i++) g.fillRect(food.x * C + 5 + i * 4, food.y * C + 6, 2, 8);
  if (item) {
    cell(item.x, item.y, KINDS[item.kind].good ? css("--ok") : css("--bad"), 1);
    g.font = "14px system-ui, 'Segoe UI Emoji', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
    g.fillText(KINDS[item.kind].icon, item.x * C + C / 2, item.y * C + C / 2 + 1);
  }
  const shield = active("shield");
  snake.forEach((p, i) => cell(p.x, p.y, i === 0 ? css("--accent") : css("--cable"), 1));
  if (shield) { g.strokeStyle = css("--ok"); g.lineWidth = 2;
    g.beginPath(); g.roundRect(snake[0].x * C, snake[0].y * C, C, C, 6); g.stroke(); }
}
function speed() {
  if (active("turtle")) return STEP * 1.6;
  if (active("surge")) return STEP * 0.65;
  return STEP;
}
function take(kind) {
  const k = KINDS[kind];
  if (kind === "topup") setScore(score + 3);
  else if (kind === "lock") setScore(score - 2);
  else if (kind === "broom") snake.length = Math.max(3, snake.length - 3);
  else if (kind === "surge" && calm) setScore(score - 2);    // reduced motion: no speeding up, a fee instead
  else if (k.secs) effects[kind] = now() + k.secs * 1000;
  if (kind === "turtle") delete effects.surge;
  if (kind === "surge") delete effects.turtle;
  document.getElementById("notice").textContent = k.icon + " " + k.name + "!";
}
function end() {
  over = true; clearTimeout(timer); timer = null;
  if (score > best) { best = score; try { localStorage.setItem("smacle-snake-best", best); } catch (e) {} }
  document.getElementById("best").textContent = best;
  document.getElementById("notice").textContent = "Tunnel closed. " + score + " GPU" + (score === 1 ? "" : "s") +
    " collected. Press Enter to rent... er, to play again.";
}
function step() {
  timer = null;
  if (over) return;
  if (!paused && !active("hang")) {
    dir = next;
    let head = {x: snake[0].x + dir.x, y: snake[0].y + dir.y};
    if (active("shield")) head = {x: (head.x + N) % N, y: (head.y + N) % N};
    if (head.x < 0 || head.y < 0 || head.x >= N || head.y >= N || snake.some(p => p.x === head.x && p.y === head.y)) {
      return end();
    }
    snake.unshift(head);
    if (head.x === food.x && head.y === food.y) { setScore(score + 1); food = free(); }
    else snake.pop();
    if (item && head.x === item.x && head.y === item.y) { take(item.kind); item = null; nextItemAt = now() + 5000 + Math.random() * 7000; }
    if (item && item.until < now()) { item = null; nextItemAt = now() + 5000 + Math.random() * 7000; }
    if (!item && now() > nextItemAt) {
      const kinds = Object.keys(KINDS);
      item = Object.assign(free(), {kind: kinds[Math.floor(Math.random() * kinds.length)], until: now() + 8000});
    }
    draw();
  }
  showEffects();
  timer = setTimeout(step, speed());
}
const keys = {ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0],
              w: [0, -1], s: [0, 1], a: [-1, 0], d: [1, 0]};
document.addEventListener("keydown", e => {
  let k = keys[e.key] || keys[(e.key || "").toLowerCase()];
  if (k) {
    e.preventDefault();
    if (active("noclip")) k = [-k[0], -k[1]];
    if (k[0] !== -dir.x || k[1] !== -dir.y) next = {x: k[0], y: k[1]};
    if (!started && !over) { started = true; document.getElementById("notice").textContent = ""; step(); }
  } else if (e.key === " ") {
    e.preventDefault();
    if (started && !over) { paused = !paused; document.getElementById("notice").textContent = paused ? "Paused. Space to go on." : ""; }
  } else if (e.key === "Enter" && over) {
    reset(); document.getElementById("notice").textContent = "Press an arrow key to start.";
  }
});
reset();
</script>
</body>
</html>
"""


GEN_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE Generate</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:14px/1.45 system-ui, "Segoe UI", sans-serif; }
  main { max-width:1400px; margin:0 auto; padding:14px 16px 40px; }
  footer { color:var(--muted); font-size:12px; margin-top:12px; border-top:1px solid var(--line); padding-top:10px; }
  header { display:flex; align-items:baseline; gap:12px; flex-wrap:wrap; margin-bottom:12px; }
  h1 { font-size:20px; margin:0; } h2 { font-size:14px; margin:0 0 8px; }
  /* the right column may shrink (minmax(0, ...)), so nothing is pushed past the window's edge (the author, 21 Nov) */
  .grid { display:grid; grid-template-columns: minmax(320px, 420px) minmax(0, 1fr); gap:14px; align-items:start; }
  @media (max-width: 980px) { .grid { grid-template-columns: minmax(0, 1fr); } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; margin-bottom:12px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:8px; }
  .row > label { flex:0 0 92px; color:var(--muted); font-size:13px; }
  .grow { flex:1 1 120px; min-width:0; }
  select, input, textarea { font:inherit; padding:5px 8px; border-radius:7px; border:1px solid var(--line);
                            background:var(--bg); color:var(--ink); min-width:0; }
  textarea { width:100%; resize:vertical; }
  input.num { width:80px; }
  button { font:inherit; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:5px 12px; cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; padding:8px 22px; }
  button.danger { color:var(--bad); }
  button:disabled { opacity:.5; cursor:default; }
  .muted { color:var(--muted); font-size:12px; } .bad { color:var(--bad); } .ok { color:var(--ok); } .warn { color:var(--warn); }
  .lora { display:flex; gap:6px; align-items:center; margin-bottom:6px; }
  .lora select { flex:1 1 auto; } .lora input { width:64px; }
  .bar { height:6px; background:var(--line); border-radius:99px; overflow:hidden; margin:8px 0; }
  .bar > div { height:100%; width:0; background:var(--accent); transition:width .2s; }
  .stage { display:flex; justify-content:center; align-items:center; min-height:420px; position:relative; background:var(--bg);
           border-radius:8px; border:1px solid var(--line); overflow:hidden; }
  .stage img { max-width:100%; max-height:72vh; display:block; }
  .stage img[src*="/api/gen/image"] { cursor:zoom-in; }
  /* larger view (0.73.0): click the finished image; it floats over SMACLE Generate in a panel as tall as the window
     allows, the page stays visible (dimmed) behind it. A click outside it, the x or Esc closes it. No animation (rule 10). */
  .lightbox { position:fixed; inset:0; z-index:50; background:rgba(0,0,0,.4); display:flex; align-items:center;
              justify-content:center; }
  .lightbox .panel { position:relative; background:var(--card); border:1px solid var(--line); border-radius:12px;
              padding:10px; box-shadow:0 10px 40px rgba(0,0,0,.45); max-width:92vw; }
  .lightbox img { max-width:calc(92vw - 20px); max-height:calc(92vh - 20px); height:calc(92vh - 20px); width:auto;
              object-fit:contain; display:block; border-radius:6px; }
  .lightbox .x { position:absolute; top:-12px; right:-12px; width:28px; height:28px; border-radius:50%; padding:0;
              line-height:26px; text-align:center; font-size:18px; }
  .stage img.fade { animation: smacle-fade .35s ease-out; }
  @keyframes smacle-fade { from { opacity:0; } to { opacity:1; } }
  @media (prefers-reduced-motion: reduce) { .stage img.fade { animation:none; } }
  .saveway { margin-top:2px; }
  #post-box { width:min(720px, calc(100vw - 32px)); max-height:calc(100vh - 40px); overflow-y:auto; background:var(--card);
              color:var(--ink); border:1px solid var(--line); border-radius:10px; padding:16px; }
  #post-box::backdrop { background:rgba(0,0,0,.45); }
  #post-box textarea { font:12px ui-monospace, Consolas, monospace; }
  /* 0.96.0: the frame a test prompt was written for, next to its name */
  .tagframe { font-size:11px; color:var(--muted); border:1px solid var(--line); border-radius:4px; padding:0 4px;
              white-space:nowrap; }
  .saveway label { display:flex; gap:8px; align-items:flex-start; margin-top:6px; color:var(--muted); font-size:13px; cursor:pointer; }
  .saveway label b { color:var(--fg, inherit); }
  .savefolder { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:10px; }
  .savefolder > span { flex:0 0 100%; }
  .savefolder input { flex:1 1 auto; min-width:0; }
  .saveway input[type=radio], .saveway input[type=checkbox] { width:auto; padding:0; margin:3px 0 0; flex:0 0 auto; border:0; }
  .row > label.previewpick { flex:0 0 auto; display:flex; gap:6px; align-items:center; white-space:nowrap; }
  .thumbs { display:flex; gap:6px; flex-wrap:wrap; margin-top:10px; }
  .notice { margin-top:8px; padding:8px 10px; border:1px solid var(--line); border-left:3px solid var(--accent);
            border-radius:6px; font-size:13px; line-height:1.45; }
  .notice button { margin-left:6px; }
  .thumbs img { height:84px; border-radius:6px; border:2px solid transparent; cursor:pointer; }
  .thumbs img.sel { border-color:var(--accent); }
  #strip { font-size:13px; color:var(--muted); display:flex; flex-wrap:wrap; gap:6px 18px; align-items:center; }
  #strip b { color:var(--ink); font-weight:600; }
  #strip .bad b, #strip .bad { color:var(--bad); }
  #msg { display:none; }
  #import-box { max-height:30vh; overflow-y:auto; }
  a { color:var(--accent); }
  .ticker { font:12px ui-monospace, Consolas, monospace; color:var(--muted); margin-top:6px; white-space:nowrap;
            overflow:hidden; text-overflow:ellipsis; }
  .ticker b { color:var(--ink); font-weight:600; }
  #logdrawer { position:fixed; left:0; right:0; bottom:0; height:38vh; background:var(--card); border-top:2px solid var(--accent);
               z-index:5; display:none; flex-direction:column; }
  #logdrawer pre { flex:1; margin:0; padding:8px 14px; overflow:auto; font:12px ui-monospace, Consolas, monospace; white-space:pre-wrap; }
  /* Fit to the window: no page scrolling; the image scales, the settings column scrolls on its own. */
  /* 1.1.3: from 981px, exactly where the single column of the rule above ends. It began at 901px: up to 980px there was
     one column in a page that could not scroll, so the prompt and the image could not be reached. */
  @media (min-width: 981px) {
    html, body { height:100%; overflow:hidden; }
    main { height:100vh; display:flex; flex-direction:column; padding-bottom:12px; }
    main > header, #msg, #import-box, #notready, #stripcard { flex:0 0 auto; }
    #stripcard { margin:0; padding:8px 12px; }
    .grid { flex:1 1 auto; min-height:0; grid-template-rows:100%; margin-bottom:10px; }
    .left { height:100%; overflow-y:auto; padding-right:4px; }
    .left .card:last-child { margin-bottom:0; }
    .right { height:100%; min-height:0; display:flex; flex-direction:column; }
    .right .card { flex:0 0 auto; }
    .right .stagecard { flex:1 1 auto; min-height:0; display:flex; flex-direction:column; margin-bottom:0; }
    .stage { flex:1 1 auto; min-height:120px; }
    .stagecard > :not(.stage) { flex:0 0 auto; }   /* only the image shrinks; the lines under it keep their height */
    .right .stagecard { overflow-y:auto; }          /* a very low window: scroll inside the card rather than hide things */
    .stage img { max-height:100%; object-fit:contain; }
    .thumbs { flex-wrap:nowrap; overflow-x:auto; flex:0 0 auto; }
    .thumbs img { height:64px; }
  }
</style>
</head>
<body>
<main>
  <header>
    <h1>SMACLE Generate</h1>
    <span class="muted">text to image on your cloud GPU &middot; version __VERSION__</span>
    <span id="working-on" style="font-size:13px"></span>
    <span class="grow"></span>
    <button onclick="document.getElementById('import-file').click()"
      title="Fill in the settings a PNG image was made with: from SMACLE, ComfyUI, Stability Matrix, A1111, Forge or Civitai. You can also drop the image on this screen.">Settings from an image</button>
    <input type="file" id="import-file" accept="image/png" style="display:none" onchange="importImage(this.files[0]); this.value = ''">
    <button onclick="toggleLog()" id="log-btn">ComfyUI log</button>
    <button onclick="restartComfy()" title="Stop and start ComfyUI on the instance">Restart ComfyUI</button>
    <a href="/" target="_blank">Main SMACLE screen</a>
  </header>
  <div id="msg" class="card"></div>
  <div id="import-box" class="card" style="display:none"></div>
  <div id="notready" class="card" style="display:none">
    <b>ComfyUI is not reachable yet.</b> If SMACLE is opening the tunnel by itself (auto-start), just wait: this
    usually takes under a minute, and this screen then fills itself. Otherwise, on the main SMACLE screen, press
    <b>Open tunnel to ComfyUI</b> on your instance and wait until its link appears.
  </div>

  <div class="grid" id="app" style="display:none">
    <div class="left">
      <section class="card">
        <h2>Model</h2>
        <div class="row"><select id="model" class="grow" onchange="modelInfo()"></select>
          <button title="Reload the lists of models, LoRAs and embeddings from the instance" onclick="reloadLists()">&#8635;</button></div>
        <div class="row"><label>CLIP skip</label><select id="clip_skip"><option value="1">1</option><option value="2">2</option></select>
          <span class="muted grow">Pony's model card asks for 2; check your model's page</span></div>
        <div id="model-info" class="muted" style="margin-top:2px"></div>
        <div id="scale-note" class="warn" style="display:none; font-size:12px; margin-top:2px"></div>
        <div class="row" style="margin-top:6px"><label>Text encoder</label><select id="text_encoder" class="grow" onchange="teTypeRow()"></select></div>
        <div class="row" id="te-type-row"><label>Encoder type</label><select id="te_type" class="grow"></select></div>
        <div class="row"><label>VAE</label><select id="vae" class="grow"></select></div>
        <div class="muted">"From the checkpoint" works for most SD 1.5 / SDXL / Illustrious / Pony models. Anima, Flux,
          Z-Image and the like need their own text encoder (and often VAE).</div>
        <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:8px 0 0"><input type="checkbox" id="auto_prompts" style="margin-top:3px" onchange="qpTicks()">
          <span>Fill in the advised quality prompts when I switch model type</span></label>
        <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:2px 0 0 22px"><input type="checkbox" id="auto_prompts_before" style="margin-top:3px" onchange="qpTicks()">
          <span>Put them before my own text, with an empty line after them</span></label>
        <div id="qp-line" class="muted" style="font-size:12px; margin-top:2px"></div>
      </section>
      <section class="card">
        <h2>LoRAs</h2>
        <div id="loras"></div>
        <div id="lora-notes" style="display:none; margin-top:8px"></div>
        <button onclick="addLora()">+ Add LoRA</button>
        <div class="muted" style="margin-top:6px">Weight 1 = full strength. The right weight differs per LoRA (turbo and slider LoRAs especially): see its notes. Trigger words go in the prompt.</div>
      </section>
      <section class="card">
        <h2>Custom checkpoint settings</h2>
        <div id="cp-line" class="muted"></div>
        <div id="cp-apply" style="margin-top:6px"></div>
        <div style="margin-top:6px"><button id="cp-save-type" onclick="cpSave('type')">Save for this model type</button>
          <button onclick="cpSave('model')">Save for this model</button></div>
        <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:6px 0 0"><input type="checkbox" id="cp_scale" style="margin-top:3px">
          <span>Also save Scale</span></label>
        <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:2px 0 0"><input type="checkbox" id="cp_prompts" style="margin-top:3px">
          <span>Also save my prompts</span></label>
        <div id="cp-msg" class="muted" style="font-size:12px; margin-top:4px"></div>
        <div class="muted" style="font-size:12px; margin-top:4px">Kept on this PC: sampler, scheduler, steps, CFG, CLIP skip,
          width and height.</div>
      </section>
      <section class="card">
        <h2>Sampler</h2>
        <div class="row"><label>Sampler</label><select id="sampler" class="grow"></select></div>
        <div class="row"><label>Scheduler</label><select id="scheduler" class="grow"></select></div>
        <div class="row"><label>Steps</label><input id="steps" class="num" inputmode="numeric" oninput="hiresText()">
          <label style="flex-basis:auto">CFG</label><input id="cfg" class="num" inputmode="decimal" oninput="hiresText()"></div>
        <button onclick="showPresets()">Suggested settings</button>
        <button onclick="showNotes()" title="What the maker writes on the checkpoint's Civitai page about settings">Checkpoint maker's notes</button>
        <div id="presets" style="display:none; margin-top:8px"></div>
        <div id="notes" style="display:none; margin-top:8px"></div>
      </section>
      <section class="card">
        <h2>Size</h2>
        <div class="row"><select id="preset" class="grow" onchange="pickPreset()"></select></div>
        <div class="row"><input id="width" class="num" inputmode="numeric" title="Width" oninput="scaleText()"><span>&times;</span>
          <input id="height" class="num" inputmode="numeric" title="Height" oninput="scaleText()">
          <button title="Swap width and height" onclick="swapSize()">&#8646;</button>
          <span class="muted">width &times; height</span></div>
        <div class="row" style="margin-top:6px"><label for="scale">Scale</label>
          <input id="scale" type="range" min="1" max="2" step="0.05" value="1" class="grow" oninput="scaleText()"
            title="Makes the image bigger in the same ratio, so there is more room for what you describe">
          <span id="scale-text" class="muted" style="white-space:nowrap"></span></div>
        <div id="size-real" class="warn" style="display:none; font-size:13px; margin-top:4px"></div>
        <div id="scale-warn" class="muted" style="display:none; font-size:13px; margin-top:4px"></div>
        <div class="row" style="margin-top:6px"><label>Upscale with</label><select id="upscaler" class="grow"
          title="Enlarges the finished image with an upscale model on the instance (a 2x model doubles width and height). A few seconds more GPU time."></select></div>
      </section>
      <section class="card">
        <h2>Hires fix</h2>
        <div class="row"><label>Passes</label><select id="hires_passes" class="grow" onchange="hiresText()">
          <option value="0">Off</option><option value="1">1 pass</option><option value="2">2 passes</option></select></div>
        <div class="muted" style="font-size:13px">Makes the image, enlarges it and paints it again at the bigger size, for
          finer detail. Every pass costs GPU time. Sampler and scheduler are those above; steps and CFG too, unless you
          fill them in.</div>
        <div id="hires-p1" style="display:none; margin-top:8px">
          <div style="font-weight:600; font-size:13px">Pass 1</div>
          <div class="row"><label>Upscaler</label><select id="hr1_upscaler" class="grow"
            title="Enlarges the image with an upscale model on the instance before it is painted again; none = plainly"></select></div>
          <div class="row"><label for="hr1_factor">Upscale by</label>
            <input id="hr1_factor" type="range" min="1" max="2" step="0.05" value="1.25" class="grow" oninput="hiresText()">
            <span id="hr1_factor_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label for="hr1_denoise">Denoise</label>
            <input id="hr1_denoise" type="range" min="0.05" max="1" step="0.01" value="0.3" class="grow" oninput="hiresText()"
              title="How much is painted again: low keeps the image and adds detail, high changes more">
            <span id="hr1_denoise_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label>Steps</label><input id="hr1_steps" class="num" style="width:96px" inputmode="numeric"
              title="Empty: the same as above. Each step runs at the bigger size.">
            <label style="flex-basis:auto">CFG</label><input id="hr1_cfg" class="num" style="width:96px" inputmode="decimal"
              title="Empty: the same as above"></div>
        </div>
        <div id="hires-p2" style="display:none; margin-top:8px">
          <div style="font-weight:600; font-size:13px">Pass 2</div>
          <div class="row"><label>Upscaler</label><select id="hr2_upscaler" class="grow"
            title="Enlarges the image with an upscale model on the instance before it is painted again; none = plainly"></select></div>
          <div class="row"><label for="hr2_factor">Upscale by</label>
            <input id="hr2_factor" type="range" min="1" max="2" step="0.05" value="1.25" class="grow" oninput="hiresText()">
            <span id="hr2_factor_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label for="hr2_denoise">Denoise</label>
            <input id="hr2_denoise" type="range" min="0.05" max="1" step="0.01" value="0.3" class="grow" oninput="hiresText()"
              title="How much is painted again: low keeps the image and adds detail, high changes more">
            <span id="hr2_denoise_text" class="muted" style="white-space:nowrap"></span></div>
          <div class="row"><label>Steps</label><input id="hr2_steps" class="num" style="width:96px" inputmode="numeric"
              title="Empty: the same as above. Each step runs at the bigger size.">
            <label style="flex-basis:auto">CFG</label><input id="hr2_cfg" class="num" style="width:96px" inputmode="decimal"
              title="Empty: the same as above"></div>
        </div>
        <div id="hires-text" class="muted" style="display:none; margin-top:6px"></div>
      </section>
      <section class="card">
        <h2>Seed and batch</h2>
        <div class="row"><label>Seed</label><input id="seed" inputmode="numeric" style="width:120px">
          <button onclick="document.getElementById('seed').value=-1" title="Random">&#127922; Random</button></div>
        <div class="row"><label>Batch size</label><input id="batch_size" class="num" inputmode="numeric" oninput="batchNotice()">
          <span class="muted">images at once</span></div>
        <div class="row"><label>Batch count</label><input id="batch_count" class="num" inputmode="numeric" oninput="batchNotice()">
          <span class="muted">runs after each other</span></div>
        <div class="notice" id="notice-batch" style="display:none">Tip: try a new prompt on a single image first. A batch
          repeats the same prompt, so one look first saves GPU time.
          <button onclick="noticeSeen('batch')">Got it</button></div>
        <div class="muted">Seed -1 = a new random seed each time.</div>
      </section>
      <section class="card">
        <h2>Compare checkpoints, text encoders or CFG values</h2>
        <div class="row"><span class="grow muted">One or more prompts through all your checkpoints, side by side and blind if you
          like. It has a page and settings of its own; a button there copies the prompt and settings of this screen.</span>
          <button class="primary" onclick="compareOpenPage()">Open the comparison page</button></div>
        <div class="muted" id="cmp-status" style="margin-top:4px"></div>
      </section>
      <section class="card">
        <h2>Where your images go</h2>
        <div class="saveway" id="ws-save-row">
          <label><input type="radio" name="saveway" id="ws_save"><span><b>Straight to this PC.</b> SMACLE aims to save nothing
            on the instance; ComfyUI sends the finished image back like a preview, and SMACLE writes the workflow into it.</span></label>
          <label><input type="radio" name="saveway" id="ws_save_off"><span><b>Via the instance.</b> ComfyUI saves the image
            there first; SMACLE copies it here and removes it there right away. A fallback, for when sending straight
            here does not work.</span></label>
          <div class="savefolder"><span class="muted">Saved in</span>
            <input id="outfolder" spellcheck="false" title="A full folder path on this PC. Empty = the default folder.">
            <button onclick="saveFolder()">Save</button></div>
          <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:6px 0"><input type="checkbox" id="keep_meta" style="margin-top:3px">
            <span>Save the settings, prompt and workflow inside each image (so you can see later how it was made). Untick it
            before sharing images: then they carry only the picture.</span></label>
          <div class="muted" style="font-size:12px">Images made another way on the instance (for example in ComfyUI's own
            screen) are brought here too while the tunnel is open, and removed there.</div>
          <div class="muted" style="font-size:12px; margin-top:6px">SMACLE aims to leave none of your prompts, stories or generated images on the rented machine (only the models and programs stay there).</div>
        </div>
      </section>
      <section class="card" id="getmodels">
        <h2>Get models from Civitai</h2>
        <div id="gm-key" style="display:none">
          <p class="muted" style="margin:0 0 6px">Many models (and your favourites) need your Civitai API key.
            On civitai.com: click your round profile picture top right &rsaquo; <b>Account settings</b>
            (gear icon) &rsaquo; scroll down to <b>API Keys</b> &rsaquo; <b>+ Add API key</b>, give it a name, copy the key.</p>
          <div class="row"><input id="gm-key-in" type="password" class="grow" placeholder="Paste your Civitai API key">
            <button onclick="gmSaveKey()">Save</button></div>
        </div>
        <div class="row">
          <button id="gm-tab-fav" onclick="gmMode('favorites')">My favourites</button>
          <button id="gm-tab-search" onclick="gmMode('search')">Search</button>
        </div>
        <div class="row" id="gm-search">
          <input id="gm-q" class="grow" placeholder="Search Civitai" onkeydown="if(event.key==='Enter')gmMode('search')">
          <label class="muted" for="gm-type">Model type</label>
          <select id="gm-type"><option value="">All</option><option value="Checkpoint">Checkpoints</option>
            <option value="LORA">LoRAs</option><option value="TextualInversion">Embeddings (Textual Inversion)</option></select>
          <button onclick="gmMode('search')">Go</button>
        </div>
        <div class="row">
          <span class="muted" style="width:40px">Site</span>
          <select id="gm-site" class="grow" onchange="gmSaveSite()" title="Which Civitai site SMACLE browses and downloads from">
            <option value="civitai.com">civitai.com</option><option value="civitai.green">civitai.green</option>
            <option value="civitai.red">civitai.red</option></select>
        </div>
        <div class="row" id="gm-base-row">
          <select id="gm-base" class="grow" onchange="gmSaveBase(); gmLoad()" title="Only models for this base model"><option value="">All base models</option></select>
        </div>
        <div id="gm-dl"></div>
        <div id="gm-list" class="muted">Nothing is asked of Civitai until you click or change something here. <b>My favourites</b>
          gets the models you bookmarked; <b>Search</b> gets the most downloaded ones, or what you typed. Another site or
          base model gets a new list too. Your Civitai API key goes with the question if you saved one, and the small
          pictures come from Civitai as well. The full list of base models appears after the first click.</div>
        <button id="gm-more" style="display:none; margin-top:6px" onclick="gmLoad(true)">More</button>
        <div class="muted" style="margin-top:6px">Favourites = the models you bookmarked on Civitai. Downloads go to your
          instance and appear in the lists above when they are done.</div>
      </section>
    </div>

    <div class="right">
      <section class="card">
        <h2>Prompt</h2>
        <textarea id="positive" rows="3" onfocus="lastBox=this"></textarea>
        <h2 style="margin-top:10px">Negative prompt</h2>
        <textarea id="negative" rows="2" onfocus="lastBox=this"></textarea>
        <label class="muted" style="display:flex; gap:6px; align-items:flex-start; margin:6px 0 0"><input type="checkbox" id="forget_prompt" style="margin-top:3px">
          <span>Forget my prompts when this screen closes. They are not saved on this PC, and the next time the boxes
          start with the default prompts. (Images keep their prompt if "Save the settings, prompt and workflow inside
          each image" is ticked.)</span></label>
        <div class="row" style="margin-top:8px">
          <select id="emb" class="grow"></select>
          <button onclick="insertEmbedding()">Insert embedding</button>
          <select id="lora-ins" class="grow"></select>
          <button onclick="insertLora()" title="Adds the LoRA to the LoRA list and its trigger words (if the maker gives any) to the prompt">Insert LoRA</button>
          <span class="grow"></span>
          <button class="danger" id="stop" onclick="stopGen()" disabled>Stop</button>
          <button class="primary" id="go" onclick="generate()">Generate</button>
        </div>
        <div class="bar"><div id="bar"></div></div>
        <div class="muted" id="status">Ready.</div>
      </section>
      <section class="card stagecard">
        <div class="stage" id="stage" onclick="fullSize(event)"><span class="muted">Your image appears here, with a live preview while it is made.</span></div>
        <div class="row" style="margin-top:8px">
          <span class="muted grow" id="info"></span>
          <label class="previewpick muted" title="The live preview changes while the image is made. Calm shows at most one picture a second, with a soft change; Off shows only the finished image.">Live preview
            <select id="previewmode" onchange="setPreviewMode(this.value)">
              <option value="calm">calm</option><option value="fast">fast</option><option value="off">off</option>
            </select></label>
          <button onclick="reuseSeed()" id="reuse" disabled>Use this seed</button>
          <button onclick="postOpen('discord')" id="post-discord" disabled title="Makes a text about this image for you to copy and paste into Discord. SMACLE sends nothing.">Discord post</button>
          <button onclick="postOpen('tweakers')" id="post-tweakers" disabled style="display:none" title="Makes a text about this image for you to copy and paste into a Tweakers forum message. SMACLE sends nothing.">Tweakers post</button>
          <button onclick="act('open-outputs-folder')">Open folder</button>
        </div>
        <div id="ticker" class="ticker"></div>
        <div class="thumbs" id="thumbs"></div>
        <div style="margin-top:6px; display:none" id="unwanted-link"><a href="#" class="muted" style="font-size:12px"
          onclick="showUnwanted(); return false">Unwanted image?</a></div>
        <div class="notice" id="notice-unwanted" style="display:none"></div>
      </section>
    </div>
  </div>
  <section class="card" id="stripcard" style="display:none"><div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap">
    <div id="strip" style="flex:1 1 auto"></div>
    <span class="muted" style="display:flex; gap:6px; align-items:center; white-space:nowrap" title="A pop-up when your balance would last less than this, at the current rate">
      <input type="checkbox" id="ba-on" onchange="saveBalanceAlert()"> &#9200; Warn me below
      <input id="ba-h" type="text" inputmode="decimal" style="width:48px" onchange="saveBalanceAlert()"> hours of balance</span>
  </div></section>
  <footer>__DISCLAIMER__ __KOFI__</footer>
</main>
<dialog id="post-box" aria-labelledby="post-title" onclose="postClear()">
  <h2 id="post-title"></h2>
  <div class="muted" id="post-image"></div>
  <p style="margin:8px 0; font-size:13px">SMACLE sends nothing: copy the text, paste it into your own message, and add the
    image yourself ("Open folder" shows where it is).</p>
  <label style="display:flex; gap:6px; align-items:center; margin:8px 0"><input type="checkbox" id="post-prompt" autocomplete="off"
    onchange="postLoad()"> Include the prompt</label>
  <div id="post-parts"></div>
  <div class="muted" id="post-notes"></div>
  <div style="text-align:right; margin-top:10px"><button onclick="document.getElementById('post-box').close()">Close</button></div>
</dialog>
<div id="logdrawer"><div class="row" style="padding:6px 14px; margin:0; border-bottom:1px solid var(--line)">
  <b class="grow">ComfyUI log on the instance (live)</b>
  <label class="row muted" style="gap:4px"><input type="checkbox" id="log-follow" checked> follow</label>
  <button onclick="toggleLog()">Close</button></div><pre id="logtext">Loading…</pre></div>
<script>
const TOKEN = "__TOKEN__";
// A tab left open from an earlier SMACLE start talks to the new SMACLE with an old key, so its
// buttons would fail. As soon as it notices the restart, it reloads itself.
const SESSION = "__SESSION__";
const _fetch = window.fetch.bind(window);
window.fetch = async (...args) => {
  const r = await _fetch(...args);
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  return r;
};
const PRESETS = [["1024 x 1024 (SDXL square)",1024,1024],["832 x 1216 (SDXL portrait)",832,1216],
  ["896 x 1152 (SDXL portrait)",896,1152],["768 x 1344 (SDXL tall)",768,1344],["1216 x 832 (SDXL landscape)",1216,832],
  ["1152 x 896 (SDXL landscape)",1152,896],["1344 x 768 (SDXL wide)",1344,768],["512 x 512 (SD 1.5)",512,512],
  ["512 x 768 (SD 1.5 portrait)",512,768],["768 x 512 (SD 1.5 landscape)",768,512]];
let opts = null, lastBox = null, selected = null, shownSeq = 0, seenResults = 0, pollTimer = null, noticesSeen = [], noticesKnown = false;
// One-time notices (A2): shown once per installation, then only on request. Prompts never go into them.
function showUnwanted() {
  const box = document.getElementById("notice-unwanted");
  box.innerHTML = settings().ws_save
    ? "<b>Only for images made in SMACLE Generate with \"Straight to this PC\".</b><br>Got an image you did not want? " +
      "No harm done. What you type as a prompt is never written to SMACLE's log. Just delete it on this PC; " +
      "SMACLE aimed to leave nothing of it on the rented machine."
    : "<b>Only for images made in SMACLE Generate.</b><br>With \"Via the instance\", an image passes through the " +
      "rented machine first; SMACLE Generate removes it there after bringing it home. What you type as a prompt is " +
      "never written to SMACLE's log.";
  box.innerHTML += ' <button onclick="noticeSeen(\'unwanted\')">Got it</button>';
  box.style.display = "block";
}
async function noticeSeen(name) {
  document.getElementById("notice-" + name).style.display = "none";
  if (noticesSeen.indexOf(name) < 0) noticesSeen.push(name);
  try { await act("notice-seen", { name: name }); } catch (e) {}
}
function batchNotice() {
  const many = ["batch_size", "batch_count"].some(id => parseInt(document.getElementById(id).value, 10) > 1);
  if (many && noticesKnown && noticesSeen.indexOf("batch") < 0) document.getElementById("notice-batch").style.display = "block";
}
// Live preview: images that change fast with strong contrast can bother people who are sensitive to flashing
// (guideline: no more than three flashes a second, WCAG 2.3.1). "calm" (the default) shows at most one picture
// a second with a soft change; "off" shows only the finished image. When the system asks for less motion
// (Windows: Accessibility > Visual effects > Animation effects off), the preview starts off. The person's own
// choice is remembered in this browser.
const PREVIEW_CALM_MS = 1000;
let lastPreviewAt = 0;
function storedPreviewMode() { try { return localStorage.getItem("smacle-preview"); } catch (e) { return null; } }
function systemWantsLessMotion() {
  try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; }
}
let previewMode = (["calm", "fast", "off"].includes(storedPreviewMode()) ? storedPreviewMode()
                   : (systemWantsLessMotion() ? "off" : "calm"));
function setPreviewMode(mode) {
  previewMode = mode;
  try { localStorage.setItem("smacle-preview", mode); } catch (e) {}
}
// 0.99.1 (seen on video, 13 Dec 2026): a preview that finishes loading after a finished image was put on the stage
// must not take its place. show() counts up stageGen; a preview asked for before that is dropped when it arrives. The
// first preview of a new job is asked for after the last show(), so it still replaces the previous finished image.
let stageGen = 0;
function showPreview(src) {
  const stage = document.getElementById("stage");
  const img = new Image(), gen = stageGen;
  img.onload = () => {
    if (previewMode === "off" || gen !== stageGen) return;
    const old = stage.querySelector("img.live");
    img.className = "live" + (previewMode === "calm" && old ? " fade" : "");
    if (!old) { stage.innerHTML = ""; stage.appendChild(img); return; }
    img.style.position = "absolute";               // the new picture fades in on top of the old one
    stage.appendChild(img);
    setTimeout(() => { old.remove(); img.style.position = ""; }, previewMode === "calm" ? 380 : 0);
  };
  img.src = src;
}

function fullSize(e) {          // the finished image (not the live preview), as large as the window allows
  const img = e.target;
  if (img.tagName !== "IMG" || img.src.indexOf("/api/gen/image") < 0) return;
  const box = document.createElement("div");
  box.className = "lightbox"; box.title = "Click outside the image, or press Esc, to close";
  const panel = document.createElement("div"); panel.className = "panel";
  const big = document.createElement("img"); big.src = img.src; big.alt = "";
  const x = document.createElement("button"); x.className = "x"; x.textContent = "\u00d7"; x.title = "Close";
  panel.appendChild(big); panel.appendChild(x); box.appendChild(panel);
  const close = () => { box.remove(); document.removeEventListener("keydown", onKey); };
  const onKey = k => { if (k.key === "Escape") close(); };
  box.addEventListener("click", e2 => { if (e2.target === box) close(); });
  x.addEventListener("click", close); document.addEventListener("keydown", onKey);
  document.body.appendChild(box);
}
function esc(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function say(text, kind) {
  const m = document.getElementById("msg");
  m.innerHTML = '<span class="' + (kind || "") + '">' + esc(text) + "</span>"; m.style.display = "block";
  clearTimeout(say.t); say.t = setTimeout(() => m.style.display = "none", 9000);
}
async function get(path) { const r = await fetch(path); const j = await r.json(); if (!j.ok) throw new Error(j.error); return j.result; }
async function act(name, body) {
  const r = await fetch("/api/" + name, { method: "POST",
    headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body || {}) });
  const j = await r.json();
  if (!j.ok) { say(j.error, "bad"); throw new Error(j.error); }
  if (typeof j.result === "string") say(j.result, "ok");
  return j.result;
}
function fill(id, list, value) {
  const el = document.getElementById(id);
  el.innerHTML = list.map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (value !== undefined && list.includes(value)) el.value = value;
}
function loraInfo(name) {
  const base = (name || "").split(/[\\/]/).pop();
  const k = (opts.lora_info || {})[base] || {};
  return { triggers: k.triggers || [], slider: k.slider || /slider/i.test(name || ""), page: k.page || "", name: k.name || "",
           known: base in (opts.lora_info || {}) };
}
// A LoRA SMACLE knows nothing about: look it up on Civitai by fingerprint (once per file), quietly.
const loraLookups = new Set();
async function lookUpLora(name) {
  const base = (name || "").split(/[\\/]/).pop();
  if (!name || loraLookups.has(base)) return;
  loraLookups.add(base);
  let found = null;
  try {
    const r = await fetch("/api/identify-lora", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify({ lora: name }) });
    const j = await r.json();
    if (j.ok) found = j.result;
  } catch (e) {}
  if (!found) loraLookups.delete(base);       // e.g. no tunnel yet: try again after the lists are reloaded
  opts.lora_info = opts.lora_info || {};
  opts.lora_info[base] = found ? { triggers: found.triggers || [], slider: /slider/i.test(name + " " + (found.name || "")),
                                   name: found.name, page: found.page, notfound: !found.page }
                               : { triggers: [], failed: true };
  document.querySelectorAll("#loras .lora").forEach(el => { if (el._draw) el._draw(el.querySelector("input.w").value); });
}
// Slider LoRAs: -3..+3 unless the maker's notes mention a wider weight, or the user typed a bigger number.
// Remembered per LoRA file in this browser; a failed look-up just keeps -3..+3, without a message.
function loraKey(name) { return String(name).split(/[\\/]/).pop(); }
function loraRanges() { try { return JSON.parse(localStorage.getItem("smacle-lora-range") || "{}"); } catch (e) { return {}; } }
function loraRangeSet(name, how, value) {
  const all = loraRanges(), k = loraKey(name), old = all[k] || {};
  old[how] = value; all[k] = old;
  try { localStorage.setItem("smacle-lora-range", JSON.stringify(all)); } catch (e) {}
}
function loraRange(name) {
  const r = loraRanges()[loraKey(name)] || {};
  return Math.max(3, r.user || 0, r.maker || 0);
}
function weightFromNotes(lines) {
  let top = 0;
  (lines || []).filter(l => /weight|strength/i.test(l)).forEach(l =>
    (l.match(/[-+]?\d+(?:\.\d+)?/g) || []).map(Number).forEach(n => { if (Math.abs(n) <= 20 && Math.abs(n) > top) top = Math.abs(n); }));
  return Math.ceil(top);
}
async function loraDetectRange(name, page, redraw) {
  loraRangeSet(name, "maker", 0);                          // asked once per LoRA file
  try {
    const r = await fetch("/api/maker-notes", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify({ page: page }) });
    const j = await r.json();
    const top = j.ok ? weightFromNotes(j.result.lines) : 0;
    if (top > 3) { loraRangeSet(name, "maker", top); redraw(); }
  } catch (e) {}
}
function hideLoraNotes() { const b = document.getElementById("lora-notes"); if (b) { b.style.display = "none"; b.dataset.page = ""; } }
function addLora(name, weight) {
  hideLoraNotes();
  if (!opts.loras.length) { say("There are no LoRAs on the instance.", "bad"); return; }
  const d = document.createElement("div"); d.className = "lora"; d.style.flexWrap = "wrap";
  const sel = document.createElement("select");
  sel.innerHTML = opts.loras.map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (name && opts.loras.includes(name)) sel.value = name;
  d.appendChild(sel);
  const rest = document.createElement("span"); rest.style.cssText = "display:contents";
  d.appendChild(rest);
  const draw = (w) => {
    const info = loraInfo(sel.value);
    const val = w !== undefined ? w : (info.slider ? 0 : 1);
    rest.innerHTML = (info.slider
      ? '<input type="range" min="' + (-loraRange(sel.value)) + '" max="' + loraRange(sel.value) + '" step="0.05" value="' +
        Math.max(-loraRange(sel.value), Math.min(loraRange(sel.value), val)) + '" style="flex:1 1 90px" title="Slider LoRA: -' +
        loraRange(sel.value) + ' to +' + loraRange(sel.value) + ' (type a bigger number in the box and the slider follows)">'
      : "") +
      '<input type="text" inputmode="decimal" class="w" value="' + val + '" title="Weight" style="width:56px">' +
      (info.page ? '<a href="' + esc(info.page) + '" target="_blank" title="' + esc(info.name || "Model page") +
        '" style="white-space:nowrap">model page &#8599;</a>' +
        ' <a href="#" style="white-space:nowrap" title="What the maker writes on this LoRA\'s Civitai page" onclick="showNotes(' +
        esc(JSON.stringify(info.page)) + '); return false">notes</a>'
        : !info.known ? '<span class="muted" style="font-size:12px; white-space:nowrap">finding page…</span>'
        : (opts.lora_info[sel.value.split(/[\\/]/).pop()] || {}).notfound
          ? '<span class="muted" style="font-size:12px; white-space:nowrap" title="SMACLE fingerprinted this file; Civitai does not know it">not on Civitai</span>' : "") +
      '<button title="Remove" onclick="this.closest(\'.lora\').remove(); hideLoraNotes()">&times;</button>' +
      (info.triggers.length ? '<div class="muted" style="flex-basis:100%; font-size:12px">Trigger: ' + esc(info.triggers.join(", ")) +
        ' <a href="#" onclick="addTriggers(' + esc(JSON.stringify(info.triggers)) + '); return false">insert</a></div>' : "") +
      (info.slider ? '<div class="muted" style="flex-basis:100%; font-size:12px">Slider LoRA: 0 = no effect, negative and positive push opposite ways.</div>' : "");
    const range = rest.querySelector("input[type=range]"), box = rest.querySelector("input.w");
    if (range) {
      range.oninput = () => box.value = range.value;
      box.oninput = () => {
        const n = parseFloat(box.value);
        if (isNaN(n)) return;
        if (Math.abs(n) > loraRange(sel.value)) {             // the user goes further: the slider follows, and remembers
          loraRangeSet(sel.value, "user", Math.ceil(Math.abs(n)));
          range.min = -loraRange(sel.value); range.max = loraRange(sel.value);
        }
        range.value = n;
      };
      if (info.page && loraRanges()[loraKey(sel.value)] === undefined) loraDetectRange(sel.value, info.page,
        (n => () => { if (loraKey(sel.value) === n) draw(rest.querySelector("input.w").value); })(loraKey(sel.value)));
    }
    if (!info.known) lookUpLora(sel.value);
  };
  d._draw = draw;
  sel.onchange = () => { hideLoraNotes(); draw(); };
  draw(weight);
  document.getElementById("loras").appendChild(d);
}
function addTriggers(words) {
  const box = document.getElementById("positive");
  const missing = words.filter(w => !box.value.toLowerCase().includes(w.toLowerCase()));
  if (!missing.length) { say("The trigger words are already in the prompt.", "ok"); return; }
  box.value = box.value.replace(/[\s,]*$/, "") + (box.value.trim() ? ", " : "") + missing.join(", ");
  say("Trigger words added: " + missing.join(", "), "ok");
}
function insertLora() {
  const name = document.getElementById("lora-ins").value; if (!name) return;
  addLora(name);
  const info = loraInfo(name);
  if (info.triggers.length) addTriggers(info.triggers);
  else say("LoRA added. Its maker gives no trigger words" + (info.slider ? " (slider LoRA: set its strength with the slider)." : "."), "ok");
}
function pickPreset() {
  const p = PRESETS[document.getElementById("preset").selectedIndex - 1];
  if (p) { document.getElementById("width").value = p[1]; document.getElementById("height").value = p[2]; }
  scaleText();
}
function swapSize() { const a = document.getElementById("width"), b = document.getElementById("height"); [a.value, b.value] = [b.value, a.value]; scaleText(); }
// 0.80.0: the size times the scale, the ratio kept; a scaled side rounded to a multiple of 16, a half upwards
// (gen_size in smacle.py does the same)
function scaleText() {
  const s = +document.getElementById("scale").value || 1;
  const w = parseInt(document.getElementById("width").value, 10), h = parseInt(document.getElementById("height").value, 10);
  const out = document.getElementById("scale-text"), warn = document.getElementById("scale-warn");
  if (!(w > 0 && h > 0)) { out.textContent = "\u00d7" + s.toFixed(2); warn.style.display = "none"; scaleNote(1); return; }
  const side = n => s <= 1 ? n : Math.max(64, Math.round(n * s / 16) * 16);
  const bw = side(w), bh = side(h), mp = (bw * bh / 1e6).toFixed(1);
  out.textContent = "\u00d7" + s.toFixed(2) + ": " + bw + " \u00d7 " + bh + " (" + mp + " MP)";
  out.className = bw > 4096 || bh > 4096 ? "bad" : "muted";
  warn.style.display = s >= 1.5 - 1e-9 || bw > 4096 || bh > 4096 ? "" : "none";   // 1.0.0: from x1.50 on, not above it
  scaleNote(s, w, h, bw, bh);
  warn.textContent = bw > 4096 || bh > 4096 ? "Too big: at most 4096 per side."
    : "Above about \u00d71.5 many models can start to repeat things (a second figure, an extra head). More room, but a try: an unwanted image is simply deleted.";
  hiresText();
}
// 1.0.0 (the author, 13 Dec 2026: a Scale left from an earlier session went unnoticed): a Scale that is not x1.00 is
// said plainly, with the real size, under the size and in the Model card, so a change of model shows it too. Nothing
// is reset: "we change nothing, we notify".
function scaleNote(s, w, h, bw, bh) {
  const real = document.getElementById("size-real"), note = document.getElementById("scale-note");
  const on = s > 1 && bw > 0 && bh > 0, x = on ? "\u00d7" + s.toFixed(2) : "", size = on ? bw + " \u00d7 " + bh : "";
  if (real) { real.style.display = on ? "" : "none";
    real.innerHTML = on ? "Scale is " + x + ": the image is made at <b>" + size + "</b>, not " + w + " \u00d7 " + h + "." : ""; }
  if (note) { note.style.display = on ? "" : "none";
    note.innerHTML = on ? "Scale is " + x + " (under Size), so images are made at " + size + ". Nothing was changed; set " +
      "Scale back to \u00d71.00 if you did not mean that." : ""; }
}
// 0.82.0: hires fix, one or two passes; each size rounded to a multiple of 16, a half upwards (hires_passes in
// smacle.py does the same). Empty steps and CFG fields show and use the values above.
function hiresText() {
  const el = document.getElementById("hires_passes"); if (!el) return;
  const n = +el.value || 0, v = id => document.getElementById(id).value;
  const s = +v("scale") || 1, w0 = parseInt(v("width"), 10), h0 = parseInt(v("height"), 10);
  const sideS = x => s <= 1 ? x : Math.max(64, Math.round(x * s / 16) * 16);
  let w = sideS(w0), h = sideS(h0); const parts = [];
  for (const i of [1, 2]) {
    const f = +v("hr" + i + "_factor") || 1, d = +v("hr" + i + "_denoise") || 0;
    document.getElementById("hires-p" + i).style.display = i <= n ? "" : "none";
    document.getElementById("hr" + i + "_factor_text").textContent = "\u00d7" + f.toFixed(2);
    document.getElementById("hr" + i + "_denoise_text").textContent = d.toFixed(2);
    document.getElementById("hr" + i + "_steps").placeholder = "same (" + (v("steps") || "?") + ")";
    document.getElementById("hr" + i + "_cfg").placeholder = "same (" + (v("cfg") || "?") + ")";
    if (i <= n && w > 0 && h > 0) {
      w = Math.max(64, Math.round(w * f / 16) * 16); h = Math.max(64, Math.round(h * f / 16) * 16);
      parts.push('<span class="' + (w > 4096 || h > 4096 ? "bad" : "") + '">pass ' + i + ": " + w + " \u00d7 " + h +
        " (" + (w * h / 1e6).toFixed(1) + " MP)</span>");
    }
  }
  const t = document.getElementById("hires-text");
  t.style.display = parts.length ? "" : "none";
  t.innerHTML = "Size after " + parts.join(", ") + (w > 4096 || h > 4096 ? ". Too big: at most 4096 per side." : ".");
}
function fillHiresUpscalers(values) {
  const list = opts.upscalers || [];
  [1, 2].forEach((i, k) => { const el = document.getElementById("hr" + i + "_upscaler");
    el.innerHTML = '<option value="">none: plainly</option>' + list.map(x => '<option value="' + esc(x) + '">' + esc(x) + "</option>").join("");
    if (values[k] && list.includes(values[k])) el.value = values[k]; });
}
function setHires(passes, list) {
  if (passes !== undefined && passes !== null) document.getElementById("hires_passes").value = String(passes);
  (list || []).slice(0, 2).forEach((p, k) => { const i = k + 1, put = (id, x) => { if (x !== undefined && x !== null) document.getElementById(id).value = String(x); };
    put("hr" + i + "_upscaler", p.upscaler); put("hr" + i + "_factor", p.factor); put("hr" + i + "_denoise", p.denoise);
    put("hr" + i + "_steps", p.steps); put("hr" + i + "_cfg", p.cfg); });
  hiresText();
}
function insertEmbedding() {
  const name = document.getElementById("emb").value; if (!name) return;
  const box = lastBox || document.getElementById("negative");
  const add = "embedding:" + name;
  box.value = box.value.replace(/\s*$/, "") + (box.value.trim() ? ", " : "") + add;
  box.focus();
}
function settings() {
  const v = id => document.getElementById(id).value;
  return { model: v("model"), text_encoder: v("text_encoder"), te_type: v("te_type"), vae: v("vae"), upscaler: v("upscaler"), clip_skip: +v("clip_skip"), sampler: v("sampler"), scheduler: v("scheduler"),
    steps: v("steps"), cfg: v("cfg"), width: v("width"), height: v("height"), scale: +v("scale"), seed: v("seed") || -1,
    batch_size: v("batch_size"), batch_count: v("batch_count"), positive: v("positive"), negative: v("negative"),
    ws_save: document.getElementById("ws_save").checked && !document.getElementById("ws_save").disabled,
    keep_meta: document.getElementById("keep_meta").checked,
    forget_prompt: document.getElementById("forget_prompt").checked,
    auto_prompts: document.getElementById("auto_prompts").checked,
    auto_prompts_before: document.getElementById("auto_prompts_before").checked,
    hires_passes: +v("hires_passes"),
    hires: [1, 2].map(i => ({ upscaler: v("hr" + i + "_upscaler"), factor: +v("hr" + i + "_factor"),
      denoise: +v("hr" + i + "_denoise"), steps: v("hr" + i + "_steps").trim(), cfg: v("hr" + i + "_cfg").trim() })),
    loras: [...document.querySelectorAll("#loras .lora")].map(d => ({ name: d.querySelector("select").value,
      weight: parseFloat(d.querySelector("input.w").value) || 0 })) };
}
async function load() {
  try { opts = await get("/api/gen/options"); }
  catch (e) { document.getElementById("notready").style.display = "block"; setTimeout(load, 4000); return; }
  document.getElementById("notready").style.display = "none";
  document.getElementById("app").style.display = "grid";
  const s = opts.settings;
  fill("model", opts.checkpoints, s.model); fill("sampler", opts.samplers, s.sampler); fill("scheduler", opts.schedulers, s.scheduler);
  fillOpt("text_encoder", opts.text_encoders, s.text_encoder);
  fillUpscalers("");                         // upscaling starts at "none" every time (the author's choice)
  document.getElementById("keep_meta").checked = s.keep_meta !== false;
  document.getElementById("forget_prompt").checked = !!s.forget_prompt;
  document.getElementById("auto_prompts").checked = s.auto_prompts === true;
  document.getElementById("auto_prompts_before").checked = s.auto_prompts_before !== false;
  document.getElementById("auto_prompts_before").disabled = s.auto_prompts !== true;
  fill("te_type", opts.te_types, s.te_type);
  for (const id of ["ws_save", "ws_save_off", "keep_meta", "forget_prompt"])
    document.getElementById(id).onchange = () => { const o = settings(); cpRender();
      act("gen-saveway", { ws_save: o.ws_save, keep_meta: o.keep_meta, forget_prompt: o.forget_prompt }).catch(() => {}); };
  { const w = document.getElementById("ws_save"), off = document.getElementById("ws_save_off");
    w.checked = !!s.ws_save && opts.ws_save_available; off.checked = !w.checked; w.disabled = !opts.ws_save_available;
    const f = document.getElementById("outfolder"); f.value = opts.folder; f.placeholder = opts.default_folder;
    if (!opts.ws_save_available) w.parentNode.title = "This ComfyUI does not have the SaveImageWebsocket node."; }
  fillOpt("vae", opts.vaes, s.vae);
  teTypeRow();
  modelInfo();
  fill("emb", opts.embeddings);
  if (!opts.embeddings.length) document.getElementById("emb").innerHTML = '<option value="">(no embeddings on the instance)</option>';
  fill("lora-ins", opts.loras);
  if (!opts.loras.length) document.getElementById("lora-ins").innerHTML = '<option value="">(no LoRAs on the instance)</option>';
  document.getElementById("preset").innerHTML = '<option>Choose a size…</option>' + PRESETS.map(p => "<option>" + p[0] + "</option>").join("");
  for (const k of ["clip_skip","steps","cfg","width","height","seed","batch_size","batch_count","positive","negative"])
    document.getElementById(k).value = s[k];
  document.getElementById("scale").value = s.scale || 1;
  // 0.82.0: hires fix starts off every time, like "Upscale with"; the numbers of each pass are remembered
  const hires = Array.isArray(s.hires) ? s.hires : [];
  fillHiresUpscalers(hires.map(p => p && p.upscaler));
  setHires(0, hires.map(p => Object.assign({}, p, { upscaler: undefined })));
  scaleText();
  document.getElementById("loras").innerHTML = "";
  (s.loras || []).forEach(l => addLora(l.name, l.weight));
  qpLoaded = true; modelInfo();              // 0.99.0: the prompt boxes are filled in now, so the advice may follow
  poll();
}
async function reloadLists(quiet) {
  if (!opts) return;
  const cur = settings();
  try { opts = await get("/api/gen/options"); } catch (e) { say(e.message, "bad"); return; }
  fill("model", opts.checkpoints, cur.model);
  fill("sampler", opts.samplers, cur.sampler); fill("scheduler", opts.schedulers, cur.scheduler);
  fillOpt("text_encoder", opts.text_encoders, cur.text_encoder); fill("te_type", opts.te_types, cur.te_type);
  fillUpscalers(cur.upscaler);
  fillHiresUpscalers(cur.hires.map(p => p.upscaler)); hiresText();
  fillOpt("vae", opts.vaes, cur.vae); teTypeRow(); modelInfo();
  fill("emb", opts.embeddings);
  if (!opts.embeddings.length) document.getElementById("emb").innerHTML = '<option value="">(no embeddings on the instance)</option>';
  fill("lora-ins", opts.loras);
  document.getElementById("loras").innerHTML = "";
  cur.loras.forEach(l => addLora(l.name, l.weight));
  if (!quiet) say("Lists reloaded from the instance.", "ok");
}
// Starting points per base model. Where a model card gives settings, the text says so and links it;
// the others are plain starting points, not official advice. Your model's own page always comes first.
// 1.3.0: the settings themselves stand in smacle.py (BASE_PRESETS, NEEDS_OWN_FLOW), as the comparison uses them too
const PRESETS_BY_BASE = __PRESETS_BY_BASE__;
const NEEDS_OWN_FLOW = __NEEDS_OWN_FLOW__;
function baseKey(base) {
  if (!base) return null;
  if (PRESETS_BY_BASE[base]) return base;
  for (const k of Object.keys(PRESETS_BY_BASE)) if (base.startsWith(k)) return k;
  // 0.97.0: Civitai's exact names for these were not looked up, so their start decides
  if (/^Krea\s*2/i.test(base)) return "Krea 2";
  if (/^MOSS/i.test(base)) return "MOSS Image";
  if (/^SDXL/.test(base)) return "SDXL 1.0";
  if (/^SD 1/.test(base)) return "SD 1.5";
  return null;
}
function fillUpscalers(value) {
  const el = document.getElementById("upscaler"), list = opts.upscalers || [];
  el.innerHTML = '<option value="">none</option>' + list.map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (value && list.includes(value)) el.value = value;
}
function fillOpt(id, list, value) {
  const el = document.getElementById(id);
  el.innerHTML = '<option value="">From the checkpoint</option>' + (list || []).map(v => '<option value="' + esc(v) + '">' + esc(v) + "</option>").join("");
  if (value && (list || []).includes(value)) el.value = value;
}
function teTypeRow() {
  document.getElementById("te-type-row").style.display = document.getElementById("text_encoder").value ? "flex" : "none";
}
// 0.99.0: an all-in-one file carries its own text encoder and VAE (its file name or Civitai name says so; the pattern
// comes from SMACLE, AIO_PATTERN)
function isAio(...names) {
  const re = new RegExp((opts && opts.aio_pattern) || "(?!)", "i");
  return names.some(n => !!n && re.test(n));
}
// 0.99.0 (the author's design): on the user's tick, the advised quality prompts go into the boxes on the screen when
// the base model changes. Only the boxes are changed, where the user sees it; nothing is added when a job is sent and
// nothing is logged. qpFill is the whole rule for one box: box = its text now, last = the block put there before,
// advice = the new block (null: no advice, leave the box; "": the card says empty), before = "put them before my own
// text", deflt = SMACLE's shipped default prompt. Our own block is recognised at the start of the box (with the empty
// line after it), so switching back and forth never stacks; a block the user edited counts as the user's text.
// Own text that already starts with (most of) the advised tags gets no block in front: did "has", missing = the advised
// tags that are nowhere in that text (shipped tags only), took = our own earlier block was taken out first.
function qpFill(box, last, advice, before, deflt, known) {
  // 0.99.2: known = [[base, block], ...] for this box, every advised block SMACLE ships; where a model advises nothing
  // (null) or the card says empty (""), SMACLE's own block of any base model goes, never the user's text
  box = box || "";
  const isDefault = t => !t.trim() || (!!deflt && t.trim() === deflt.trim());
  const remove = advice === null || advice === undefined || advice === "";
  let user = box, ours = false, from = null;
  const cands = [[null, last], [null, advice]].concat(remove ? (known || []) : []);
  for (const [base, b] of cands) {
    if (!b || ours) continue;
    if (user === b || user.startsWith(b + "\n\n")) {
      user = user === b ? "" : user.slice(b.length + 2); ours = true;
      from = base || ((known || []).find(k => k[1] === b) || [null])[0];
    }
  }
  if (remove) {
    if (ours) return { text: user, block: null, did: "removed", from: from };   // only our own block goes
    if (advice === "" && isDefault(box)) return { text: "", block: null, did: box ? "cleared" : "none" };
    if (advice === "") return { text: box, block: last, did: "kept" };
    return { text: box, block: last, did: "none" };
  }
  const tags = t => t.split(/[,\n]/).map(x => x.trim()).filter(x => x);
  if ((ours || before) && !isDefault(user)) {
    // at least half of the block's tags, and two (a one-tag block: that one), among the first tags of the user's text
    const want = [...new Set(tags(advice))], mine = tags(user).map(x => x.toLowerCase());
    const lead = mine.slice(0, want.length + 2), hits = want.filter(x => lead.includes(x.toLowerCase())).length;
    const words = t => " " + t.toLowerCase().replace(/[^\p{L}\p{N}_]+/gu, " ").trim() + " ", all = words(user);   // also "safe. A cat"
    if (hits && hits >= Math.min(want.length, Math.max(2, Math.ceil(want.length / 2))))
      return { text: user, block: ours ? null : last, did: "has", took: ours, from: from,
               missing: want.filter(x => !all.includes(words(x))) };
  }
  if (ours) return { text: user.trim() ? advice + "\n\n" + user : advice, block: advice, did: "filled" };
  if (isDefault(box)) return { text: advice, block: advice, did: "filled" };
  if (before) return { text: advice + "\n\n" + box, block: advice, did: "filled" };
  return { text: box, block: last, did: "kept" };
}
const AIO_NOTE = "This looks like an all-in-one file: it should carry its own text encoder and VAE, so leave both on 'From the checkpoint'.";
const OWN_FLOW_NOTE = "This type needs its own text encoder (and often VAE): choose them below. (An all-in-one file has them built in: then leave both on 'From the checkpoint'.)";
let qpLoaded = false, qpBase, qpKey = null, qpOn = false, qpLast = { positive: null, negative: null };
// the ticks: switching the main tick on fills in at once for the checkpoint loaded now (the author, 13 Dec 2026);
// switching it off, or the sub-tick, changes nothing in the boxes
function qpTicks() {
  const on = document.getElementById("auto_prompts").checked;
  document.getElementById("auto_prompts_before").disabled = !on;
  if (on && !qpOn && qpLoaded && qpKey) { qpBase = qpKey; qpApply(qpKey); }
  qpOn = on;
  rememberFields();
}
// the line under the ticks: what is advised for this base model and where it comes from (shipped text only)
function qpLine(key) {
  const el = document.getElementById("qp-line"), a = key && ((opts && opts.quality_prompts) || {})[key];
  if (!a) { el.innerHTML = key ? "No advised quality prompts for this base model." : ""; return; }
  const part = (label, text, from) => label + ": " + (text === null ? "none advised" : text === "" ? "leave it empty" :
    "<code>" + esc(text) + "</code>") + " (" + esc(from) + ")";
  el.innerHTML = "Advised for <b>" + esc(key) + "</b>: " + part("prompt", a.positive, a.positive_from) + "; " +
    part("negative", a.negative, a.negative_from) + ' &middot; <a href="' + esc(a.src) + '" target="_blank" rel="noopener">model card &#8599;</a>';
}
// called with the base model of the chosen checkpoint; acts only when that base differs from the one before
function qpMaybe(base) {
  const key = base ? (baseKey(base) || base) : null;
  qpLine(key);
  qpKey = key;
  if (document.getElementById("auto_prompts")) qpOn = document.getElementById("auto_prompts").checked;
  if (!qpLoaded || !key || key === qpBase) return;
  qpBase = key;
  if (qpOn) qpApply(key);
}
// fills both boxes for one base model (the rule is qpFill) and says in one or two sentences what happened
function qpApply(key) {
  const all = (opts && opts.quality_prompts) || {}, a = all[key];   // 0.99.2: no entry = no advice for either box
  const before = document.getElementById("auto_prompts_before").checked, done = [], took = [], why = [];
  const defs = (opts && opts.prompt_defaults) || {};
  for (const [id, name] of [["positive", "prompt"], ["negative", "negative prompt"]]) {
    const known = Object.keys(all).filter(b => all[b][id]).map(b => [b, all[b][id]]);
    const el = document.getElementById(id), r = qpFill(el.value, qpLast[id], a ? a[id] : null, before, defs[id], known);
    if (r.text !== el.value) el.value = r.text;
    qpLast[id] = r.block;
    if (r.did === "filled") done.push("filled in the " + name);
    else if (r.did === "cleared") done.push("emptied the " + name + " (the card advises an empty one)");
    else if (r.did === "removed" || r.took) took.push("Took the advised block" + (id === "positive" && r.from ? " of " + r.from : "") +
      " out of the " + name + (r.text.trim() ? " (your own text stays)." : "."));
    if (r.did === "has") why.push("Your " + name + " already starts with " + (r.missing.length ? "tags" : "the tags") + " advised for " +
      key + ", so nothing was added to it." + (r.missing.length ? " Advised, but not in your text: " + r.missing.join(", ") + "." : ""));
    else if (r.did === "kept") why.push(a && a[id] === "" ? "Your " + name + " has your own text, so it was left as it is (the card advises an empty one)."
      : "Your " + name + " already has your own text, so nothing was added. Switch on 'Put them before my own text' to put the advice first.");
  }
  if (done.length || took.length) rememberFields();
  const text = (done.length ? "Advised quality prompts for " + key + ": " + done.join("; ") + "." :
               a && !took.length && !why.length ? "Advised quality prompts for " + key + ": nothing to fill in." : "") +
               (took.length ? " " + took.join(" ") : "") + (why.length ? " " + why.join(" ") : "");
  if (text.trim()) say(text.trim(), "ok");
}
// For models that need their own text encoder: pick likely files and encoder type, if nothing is chosen yet.
function suggestParts(base) {
  if (!base) return;
  const pick = (list, res) => { for (const re of res) { const f = (list || []).find(x => re.test(x)); if (f) return f; } return ""; };
  const te = document.getElementById("text_encoder"), tt = document.getElementById("te_type"), va = document.getElementById("vae");
  let rules = null;
  if (/^Anima/i.test(base)) rules = { te: [/anima/i, /qwen.?3/i, /qwen/i], type: [/anima/i, /cosmos/i, /qwen/i], vae: [/qwen.?image/i, /wan/i, /anima/i] };
  else if (/^Flux/i.test(base)) rules = { te: [/t5xxl/i, /t5/i], type: [/^flux$/i], vae: [/^ae\./i, /flux/i] };
  else if (/^ZImage|^Z-Image/i.test(base)) rules = { te: [/qwen.?3/i, /qwen/i], type: [/lumina/i, /qwen/i], vae: [/^ae\./i, /flux/i] };
  else if (/^Qwen/i.test(base)) rules = { te: [/qwen.?2\.?5/i, /qwen/i], type: [/qwen.?image/i, /qwen/i], vae: [/qwen.?image/i] };
  // 0.97.0: the encoder type is matched in the instance's own list (MOSS showed as "moss" there, "moss_image" in its docs)
  else if (/^Krea/i.test(base)) rules = { te: [/qwen3.?vl/i], type: [/krea2/i, /krea/i], vae: [/qwen.?image/i] };
  else if (/^MOSS/i.test(base)) rules = { te: [/qwen3\.?5/i], type: [/moss/i], vae: [/flux.?2/i] };
  if (!rules) return;
  let changed = false;
  if (!te.value) { const f = pick(opts.text_encoders, rules.te); if (f) { te.value = f; changed = true; } }
  if (te.value) { const t = pick(opts.te_types, rules.type); if (t) tt.value = t; }
  if (!va.value) { const f = pick(opts.vaes, rules.vae); if (f) { va.value = f; changed = true; } }
  teTypeRow();
  if (changed) say("Text encoder / VAE suggested for " + base + "; check them under Model.", "ok");
}
function modelInfo() {
  const name = document.getElementById("model").value, el = document.getElementById("model-info");
  const k = (opts.known || {})[name];
  document.getElementById("presets").style.display = "none";
  document.getElementById("notes").style.display = "none";
  if (!k) {
    el.innerHTML = 'Base model unknown. <button onclick="identify()">Identify via Civitai</button>';
    qpMaybe(null);
    cpRender();
    scaleText();                              // 1.0.0: only brings the Scale note up to date; nothing is reset
    return;
  }
  const own = k.base && NEEDS_OWN_FLOW.some(x => k.base.startsWith(x));
  const aio = own && isAio(name, k.name);     // 0.99.0: an all-in-one file brings its own; nothing is suggested
  if (own && !aio) suggestParts(k.base);
  el.innerHTML = "Base model: <b>" + esc(k.base || "unknown") + "</b>" +
    (k.page ? ' &middot; <a href="' + esc(k.page) + '" target="_blank">' + esc(k.name) + " &#8599;</a>" : " &middot; " + esc(k.name || "")) +
    (aio ? "<br>" + AIO_NOTE : own ? '<br><span class="warn">' + OWN_FLOW_NOTE + "</span>" : "");
  qpMaybe(k.base);
  cpRender();
  scaleText();                                // 1.0.0: only brings the Scale note up to date; nothing is reset
}
// Custom checkpoint settings (the author, 13 Dec 2026): kept per model type and per model on a click on Save, filled in
// again only on a click on Apply. A change of model only updates the card's line: "we change nothing, we notify".
const CP_NAMES = { sampler: "sampler", scheduler: "scheduler", steps: "steps", cfg: "CFG", clip_skip: "CLIP skip",
                   width: "width", height: "height", scale: "Scale", positive: "prompt", negative: "negative prompt" };
function cpTarget() {
  const name = document.getElementById("model").value, k = ((opts && opts.known) || {})[name];
  return { name: name, base: k && k.base ? (baseKey(k.base) || k.base) : null,
           key: ((opts && opts.checkpoint_keys) || {})[name] || "name:" + name, nameKey: "name:" + name };
}
// the model's entry: under its fingerprint first, else under its file name (kept before the fingerprint was known);
// found = the key it was found under, so Apply and Forget use the entry that is shown
function cpModel(t) {
  const models = (((opts && opts.checkpoint_presets) || {}).models) || {};
  if (models[t.key]) return { entry: models[t.key], found: t.key };
  if (t.key !== t.nameKey && models[t.nameKey]) return { entry: models[t.nameKey], found: t.nameKey };
  return { entry: null, found: null };
}
// 1.1.3: the line under the buttons is about one checkpoint: written only while that one is still chosen (an answer to Save or
// Forget can come after a change), and cleared by cpRender when another one is chosen
function cpSaid(name, html) {
  if (document.getElementById("model").value === name) document.getElementById("cp-msg").innerHTML = html;
}
function cpRender() {
  const t = cpTarget(), p = (opts && opts.checkpoint_presets) || {};
  if (cpRender.shown !== t.name) { cpRender.shown = t.name; document.getElementById("cp-msg").innerHTML = ""; }
  const m = cpModel(t).entry, ty = t.base ? (p.types || {})[t.base] : null;
  const forget = document.getElementById("forget_prompt").checked, pr = document.getElementById("cp_prompts");
  pr.disabled = forget;
  pr.title = forget ? "Off while 'Forget my prompts' is ticked: your prompts are then never saved." : "";
  const st = document.getElementById("cp-save-type");
  st.disabled = !t.base;
  st.title = t.base ? "" : "The base model of this checkpoint is not known, so only this model can be saved.";
  document.getElementById("cp-line").innerHTML = (t.base ? "Model type: <b>" + esc(t.base) + "</b>. "
      : "Model type: unknown (only this model can be saved). ") +
    (m && ty ? "Saved settings found for this model and for its type." : m ? "Saved settings found for this model."
      : ty ? "Saved settings found for this model type." : "Nothing saved for this model or its type yet.") +
    (m || ty ? " Nothing is changed until you click Apply." : "") +
    (forget ? " <b>Your prompts are not saved while 'Forget my prompts' is ticked.</b>" : "");
  document.getElementById("cp-apply").innerHTML =
    (m ? '<button onclick="cpApply(\'model\')">Apply (this model)</button> <button onclick="cpForget(\'model\')">Forget (this model)</button> ' : "") +
    (ty ? '<button onclick="cpApply(\'type\')">Apply (' + esc(t.base) + ')</button> <button onclick="cpForget(\'type\')">Forget (' + esc(t.base) + ')</button>' : "");
}
function cpApply(scope) {
  const t = cpTarget(), p = (opts && opts.checkpoint_presets) || {};
  const entry = scope === "model" ? cpModel(t).entry : t.base ? (p.types || {})[t.base] : null;
  const msg = document.getElementById("cp-msg");
  if (!entry || !entry.values) { msg.innerHTML = "Nothing saved there."; return; }
  const changed = [], missing = [];
  for (const [k, v] of Object.entries(entry.values)) {
    const el = document.getElementById(k);
    if (!el || !(k in CP_NAMES)) continue;
    if (el.tagName === "SELECT" && !Array.from(el.options).some(o => o.value === String(v))) { missing.push(CP_NAMES[k]); continue; }
    if (String(el.value) === String(v)) continue;
    const old = el.value;
    el.value = String(v);
    el.dispatchEvent(new Event("input")); el.dispatchEvent(new Event("change"));
    // the prompts are named, never shown (rule 5)
    changed.push(k === "positive" || k === "negative" ? CP_NAMES[k] : CP_NAMES[k] + " " + esc(old) + " \u2192 " + esc(v));
  }
  if ("scale" in entry.values) scaleText();
  if (changed.length) rememberFields();
  msg.innerHTML = (changed.length ? "Applied the saved settings for " + (scope === "model" ? "this model" : esc(t.base)) + ": " +
    changed.join(", ") + "." : "The saved settings were already filled in.") +
    (missing.length ? " Not available on this instance, so left as it is: " + missing.join(", ") + "." : "");
}
function cpSave(scope) {
  const t = cpTarget(), o = settings(), values = {};
  if (scope === "type" && !t.base) return;
  const withScale = document.getElementById("cp_scale").checked;
  const pr = document.getElementById("cp_prompts"), withPrompts = pr.checked && !pr.disabled;
  for (const k of (opts.preset_keys || []).concat(withScale ? ["scale"] : [], withPrompts ? ["positive", "negative"] : []))
    values[k] = o[k];
  const body = { scope: scope, key: scope === "type" ? t.base : t.key, label: t.name, values: values,
                 with_scale: withScale, with_prompts: withPrompts, forget_prompt: o.forget_prompt };
  if (scope === "model" && t.key.startsWith("fp:") && cpModel(t).found === t.nameKey) body.also_forget = t.nameKey;
  act("preset-save", body)
    .then(p => { opts.checkpoint_presets = p; cpRender(); tellSaved(p);
      cpSaid(t.name, "Saved for " + (scope === "type" ? "the model type " + esc(t.base) : "this model") +
        (withScale ? ", with Scale" : "") + (withPrompts ? ", with your prompts" : "") + "."); })
    .catch(e => say(e.message, "bad"));
}
function cpForget(scope) {
  const t = cpTarget();
  act("preset-forget", { scope: scope, key: scope === "type" ? t.base : (cpModel(t).found || t.key) })
    .then(p => { opts.checkpoint_presets = p; cpRender(); tellSaved(p);
      cpSaid(t.name, "Forgot the saved settings for " + (scope === "type" ? esc(t.base) : "this model") + "."); })
    .catch(e => say(e.message, "bad"));
}
async function identify() {
  const el = document.getElementById("model-info");
  el.textContent = "Fingerprinting the file on the instance and asking Civitai… (big files take a little while)";
  try {
    const info = await act("identify-model", { model: document.getElementById("model").value });
    opts.known = opts.known || {}; opts.known[document.getElementById("model").value] = info;
  } catch (e) {}
  modelInfo();
}
// 0.88.2: fields filled in for you (from an image, or "Use these settings") are kept at once, not only at Generate
function rememberFields() { act("gen-remember", settings()).catch(() => {}); }
// A7: on the user's click only. Takes the example images' most common values; prompts are never touched.
function useExampleSettings(u) {
  const names = { sampler: "sampler", scheduler: "scheduler", steps: "steps", cfg: "CFG", clip_skip: "CLIP skip",
                  width: "width", height: "height" };
  const filled = [], kept = [];
  Object.keys(names).forEach(k => {
    const el = document.getElementById(k);
    if (!el) return;
    const ok = u[k] !== undefined && u[k] !== null &&
      (el.tagName !== "SELECT" || Array.from(el.options).some(o => o.value === String(u[k])));
    if (ok) { el.value = String(u[k]); el.dispatchEvent(new Event("input")); el.dispatchEvent(new Event("change")); filled.push(names[k]); }
    else kept.push(names[k]);
  });
  // the examples' own size is the size they were made at: the scale goes back to 1 (0.80.0)
  if (filled.includes("width") || filled.includes("height")) { document.getElementById("scale").value = 1; scaleText(); }
  if (filled.length) rememberFields();
  say(filled.length ? "Filled in: " + filled.join(", ") + "." + (kept.length ? " Kept yours: " + kept.join(", ") +
      " (not in the examples, or not available here)." : "") : "None of the example values fit this screen; nothing was changed.",
      filled.length ? "ok" : "bad");
}
// 0.81.0: the settings an image was made with, filled in here (from SMACLE, ComfyUI, Stability Matrix, A1111, Forge,
// Civitai). The image is read in this browser; only its text goes to SMACLE on this PC (127.0.0.1), never the picture,
// and SMACLE keeps and logs nothing of it. Only on the user's own drop or click; the prompt is shown, not sent anywhere.
function pngTexts(buf) {
  const u = new Uint8Array(buf), d = new DataView(buf), sig = [137, 80, 78, 71, 13, 10, 26, 10];
  if (u.length < 8 || sig.some((b, i) => u[i] !== b)) return null;
  const out = []; let pos = 8, total = 0;
  while (pos + 12 <= u.length) {
    const len = d.getUint32(pos), type = String.fromCharCode(u[pos + 4], u[pos + 5], u[pos + 6], u[pos + 7]);
    if (pos + 12 + len > u.length) break;
    if ((type === "tEXt" || type === "iTXt" || type === "zTXt") && total + len <= 8000000) {
      let s = ""; const body = u.subarray(pos + 8, pos + 8 + len);
      for (let i = 0; i < body.length; i += 32768) s += String.fromCharCode.apply(null, body.subarray(i, i + 32768));
      out.push({ type: type, data: btoa(s) }); total += len;
    }
    if (type === "IEND") break;
    pos += 12 + len;
  }
  return out;
}
async function importImage(file) {
  if (!file) return;
  if (!opts) { say("Wait until this screen has its lists from the instance, then try again.", "bad"); return; }
  let chunks = null;
  try { chunks = pngTexts(await file.arrayBuffer()); } catch (e) {}
  if (chunks === null) { say("SMACLE reads the settings from PNG images only, and this file is not one.", "bad"); return; }
  if (!chunks.length) { say("This image carries no settings: it was saved without them, or by a program that does not write them.", "bad"); return; }
  let r;
  try {
    r = await act("gen-import", { chunks: chunks, choices: { checkpoints: opts.checkpoints, loras: opts.loras,
      samplers: opts.samplers, schedulers: opts.schedulers, text_encoders: opts.text_encoders, te_types: opts.te_types,
      vaes: opts.vaes, upscalers: opts.upscalers || [] } });
  } catch (e) { return; }
  applyImport(r, file.name || "");
}
function applyImport(r, name) {
  const f = r.fields, put = (id, v) => { document.getElementById(id).value = String(v); };
  for (const k of ["text_encoder", "te_type", "vae", "upscaler", "model", "sampler", "scheduler", "steps", "cfg",
                   "clip_skip", "width", "height", "seed", "batch_size", "positive", "negative"])
    if (k in f) put(k, f[k]);
  if ("width" in f) document.getElementById("scale").value = 1;   // the image's own size: the scale goes back to 1
  scaleText();
  if (r.loras) { hideLoraNotes(); document.getElementById("loras").innerHTML = ""; r.loras.forEach(l => addLora(l.name, l.weight)); }
  if ("hires_passes" in f) setHires(f.hires_passes, f.hires);
  teTypeRow(); modelInfo(); batchNotice();
  rememberFields();
  const box = document.getElementById("import-box");
  box.innerHTML = '<button style="float:right" title="Close" onclick="this.parentNode.style.display=\'none\'">&times;</button>' +
    "<b>Settings from the image</b>" + (name ? ' <span class="muted">' + esc(name) + "</span>" : "") +
    '<div class="muted" style="font-size:13px">Read from ' + esc(r.source) + ".</div>" +
    '<div style="margin-top:4px">Filled in: ' + esc(r.filled.join(", ")) + ".</div>" +
    (r.kept.length ? '<div class="muted">Not in the image or not available here, so left as they were: ' + esc(r.kept.join(", ")) + ".</div>" : "") +
    (r.notes.length ? '<ul style="margin:6px 0 0 18px; padding:0">' + r.notes.map(n => '<li class="warn">' + esc(n) + "</li>").join("") + "</ul>" : "") +
    ("seed" in f ? '<div class="muted" style="margin-top:4px">The seed is the image\'s own, so the same settings give this ' +
      "picture again (or very nearly). Press Random under Seed for a new one.</div>" : "");
  box.style.display = "block";
  box.scrollIntoView({ block: "nearest" });
}
// Drop a PNG anywhere on this screen, or one of the pictures in the row under the image (made here).
function dropKind(e) {
  const t = e.dataTransfer ? [...e.dataTransfer.types] : [];
  return t.includes("Files") ? "file" : t.includes("text/uri-list") ? "link" : "";
}
document.addEventListener("dragover", e => { if (dropKind(e)) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; } });
document.addEventListener("drop", async e => {
  if (e.dataTransfer && e.dataTransfer.files.length) { e.preventDefault(); importImage(e.dataTransfer.files[0]); return; }
  if (dropKind(e) !== "link") return;
  let url = null;
  try { url = new URL(e.dataTransfer.getData("text/uri-list").split("\n")[0].trim(), location.href); } catch (err) {}
  if (!url || url.origin !== location.origin || url.pathname !== "/api/gen/image") return;   // anything else: as before
  e.preventDefault();
  try { const r = await fetch(url.href); importImage(new File([await r.blob()], url.searchParams.get("path") || "")); }
  catch (err) { say("Could not read that picture.", "bad"); }
});
async function showNotes(loraPage) {
  const box = document.getElementById(loraPage ? "lora-notes" : "notes");
  if (box.style.display === "block" && box.dataset.page === (loraPage || "")) { box.style.display = "none"; return; }  // the button opens and closes
  if (!loraPage) document.getElementById("presets").style.display = "none";        // one panel at a time
  box.dataset.page = loraPage || "";
  box.style.display = "block";
  box.innerHTML = '<span class="muted">Reading the model page on Civitai…</span>';
  let n;
  try {
    const r = await fetch("/api/maker-notes", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN },
      body: JSON.stringify(loraPage ? { page: loraPage } : { model: document.getElementById("model").value }) });
    const j = await r.json();
    if (!j.ok) { box.innerHTML = '<span class="muted">' + esc(j.error) + "</span>"; return; }
    n = j.result;
  } catch (e) { box.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; return; }
  const ex = n.examples;
  box.innerHTML =
    '<div class="muted" style="margin-bottom:4px">From <a href="' + esc(n.page) + '" target="_blank">' + esc(n.name) + " &#8599;</a>. Shown only; nothing is filled in.</div>" +
    (n.lines.length ? '<div style="border-top:1px solid var(--line); padding:6px 0"><b>About settings, in the maker\'s words</b>' +
       (n.only ? '<div class="muted" style="font-size:12px; margin-top:2px">' + esc(n.only) + "</div>" : "") +
       n.lines.map(l => '<div style="font-size:13px; margin-top:3px">' + esc(l) + "</div>").join("") + "</div>"
     : '<div class="muted" style="border-top:1px solid var(--line); padding:6px 0">SMACLE found no settings in the maker\'s ' +
       'text. Have a look at the <a href="' + esc(n.page) + '" target="_blank">model page &#8599;</a> itself.</div>') +
    (ex.settings.length ? '<div style="border-top:1px solid var(--line); padding:6px 0"><b>Used for the ' + ex.count + ' example image(s)</b>' +
       ex.settings.map(s => '<div style="font-size:13px; margin-top:3px"><span class="muted" style="display:inline-block; width:72px">' + esc(s[0]) + "</span>" + esc(s[1]) + "</div>").join("") +
       (!loraPage && ex.use && Object.keys(ex.use).length
         ? '<div style="margin-top:6px"><button id="use-ex" title="Fills in only these values; your prompts are never touched">Use these settings</button></div>' : "") +
       "</div>" : "");
  const useBtn = document.getElementById("use-ex");
  if (useBtn) useBtn.onclick = () => useExampleSettings(ex.use);
}
function showPresets() {
  const box = document.getElementById("presets");
  if (box.style.display === "block") { box.style.display = "none"; return; }   // the button opens and closes
  document.getElementById("notes").style.display = "none";                     // one panel at a time
  const k = (opts.known || {})[document.getElementById("model").value];
  const key = baseKey(k && k.base);
  const list = key ? PRESETS_BY_BASE[key] : null;
  if (!list) {
    box.innerHTML = '<span class="muted">' + (k ? "No suggested settings known for " + esc(k.base || "this model") + ". Check your model's page."
      : "First let SMACLE find out what this model is (see under Model).") + "</span>";
  } else {
    box.innerHTML = '<div class="muted" style="margin-bottom:4px">For <b>' + esc(key) + "</b>:</div>" + list.map((p, i) => {
      const missing = !opts.samplers.includes(p.sampler) || !opts.schedulers.includes(p.scheduler);
      return '<div style="border-top:1px solid var(--line); padding:6px 0">' +
        "<b>" + esc(p.name) + "</b> &middot; " + p.steps + " steps &middot; CFG " + p.cfg + " &middot; CLIP skip " + p.clip +
        '<div class="muted">' + esc(p.why) + (p.src ? ' <a href="' + esc(p.src) + '" target="_blank">model card &#8599;</a>' : "") + "</div>" +
        (missing ? '<div class="warn" style="font-size:12px">Not available on this ComfyUI' + (p.r4l ? " (needs RES4LYF; switch it on in the main screen and restart ComfyUI)." : ".") + "</div>"
                 : '<button style="margin-top:4px" onclick="usePreset(\'' + key + '\',' + i + ')">Use this</button>') + "</div>";
    }).join("");
  }
  box.style.display = "block";
}
function usePreset(key, i) {
  const p = PRESETS_BY_BASE[key][i];
  const has = (id, v) => [...document.getElementById(id).options].some(o => o.value === v);
  if (!has("sampler", p.sampler) || !has("scheduler", p.scheduler)) {
    say("This ComfyUI does not offer " + p.sampler + " / " + p.scheduler + ". Press the reload button next to the model list; " +
        (p.r4l ? "if it is still missing, RES4LYF did not load (see Show ComfyUI log on the main screen)." : ""), "bad");
    return;
  }
  document.getElementById("sampler").value = p.sampler; document.getElementById("scheduler").value = p.scheduler;
  document.getElementById("steps").value = p.steps; document.getElementById("cfg").value = p.cfg;
  document.getElementById("clip_skip").value = p.clip;
  say("Suggested settings applied: " + p.name + ".", "ok");
  document.getElementById("presets").style.display = "none";
}
let lastStatus = null, logTimer = null;
function toggleLog() {
  const d = document.getElementById("logdrawer");
  const open = d.style.display !== "flex";
  d.style.display = open ? "flex" : "none";
  clearTimeout(logTimer);
  if (open) pullLog();
}
async function pullLog() {
  const d = document.getElementById("logdrawer");
  if (d.style.display !== "flex") return;
  if (lastStatus && lastStatus.instance) {
    try {
      const r = await act("comfy-live-log", { id: lastStatus.instance });
      const pre = document.getElementById("logtext");
      pre.textContent = r.log;
      if (document.getElementById("log-follow").checked) pre.scrollTop = pre.scrollHeight;
    } catch (e) {}
  } else document.getElementById("logtext").textContent = "No tunnel open: start it on the main SMACLE screen.";
  logTimer = setTimeout(pullLog, 2000);
}
async function restartComfy() {
  if (!lastStatus || !lastStatus.instance) { say("Open the tunnel on the main SMACLE screen first.", "bad"); return; }
  if (!confirm("Restart ComfyUI on the instance? A running generation stops.")) return;
  try { await act("comfy-restart", { id: lastStatus.instance }); } catch (e) { return; }
  if (document.getElementById("logdrawer").style.display !== "flex") toggleLog();
}
function fmtTime(sec) { return sec >= 60 ? Math.floor(sec / 60) + "m " + (sec % 60) + "s" : sec + "s"; }
function drawTicker(st) {
  const parts = [];
  if (st.gpu && st.gpu.name) parts.push("<b>" + esc(st.gpu.name) + "</b>");
  if (st.gpu && st.gpu.total) parts.push("VRAM " + ((st.gpu.total - st.gpu.free) / 1073741824).toFixed(1) + "/" + (st.gpu.total / 1073741824).toFixed(0) + " GB");
  if (st.running) {
    parts.push("<b>" + (st.rate ? st.rate.toFixed(2) + " it/s" : "… it/s") + "</b>");
    if (st.max) parts.push("step " + st.value + "/" + st.max);
    if (st.eta !== null && st.eta !== undefined) parts.push("ETA " + fmtTime(st.eta));
    if (st.elapsed !== null && st.elapsed !== undefined) parts.push("elapsed " + fmtTime(st.elapsed));
  } else if (st.last_duration) parts.push("last image " + st.last_duration + " s");
  parts.push("attention: <b>" + esc(st.attention || "unknown") + "</b>");
  document.getElementById("ticker").innerHTML = parts.join(" &middot; ");
}
async function generate() {
  try { await act("gen-start", settings()); } catch (e) { return; }
  document.getElementById("go").disabled = true; document.getElementById("stop").disabled = false;
  document.getElementById("status").textContent = "Sent to ComfyUI…";
  poll();
}
async function saveFolder() {
  try {
    const msg = await act("outputs-folder", { folder: document.getElementById("outfolder").value });
    say(msg, "ok");
    opts = await get("/api/gen/options"); document.getElementById("outfolder").value = opts.folder;
  } catch (e) {}
}
async function stopGen() { try { await act("gen-stop"); } catch (e) {} }
// The comparison has a page of its own (1.3.0; until then it was set up in a card here). An open one is only brought to the
// front, not loaded again: what is typed there stays.
function compareOpenPage() {
  const tab = window.open("", "smacle-compare");
  if (!tab) return;
  let there = "";
  try { there = tab.location.pathname; } catch (e) {}
  if (there !== "/compare") tab.location = "/compare";
  tab.focus();
}
// That page asks this one for its fields and gets them straight from tab to tab: nothing is stored or sent anywhere
const compareTab = "BroadcastChannel" in window ? new BroadcastChannel("smacle-generate") : null;
function tellCompare() { if (compareTab && qpLoaded) compareTab.postMessage({ settings: settings() }); }
if (compareTab) compareTab.onmessage = e => { if (e.data && e.data.ask) tellCompare();
  if (e.data && e.data.saved && opts) { opts.checkpoint_presets = e.data.saved; cpRender(); } };      // 1.5.0: "Save for this type" there
function tellSaved(p) { if (compareTab) compareTab.postMessage({ saved: p }); }
document.addEventListener("change", tellCompare);
function renderCompare(st) {
  const c = st.compare, el = document.getElementById("cmp-status");
  if (!c) { el.innerHTML = ""; return; }
  const n = c.made;
  el.innerHTML = (n >= c.total ? "All " + c.total + " done &#10003;" : c.waiting ? n + " of " + c.total + " done" : "Stopped at " + n +
    " of " + c.total) + " &middot; " + '<a href="/compare" onclick="compareOpenPage(); return false">Open the comparison</a>';
}
document.addEventListener("DOMContentLoaded", () => { const p = document.getElementById("previewmode"); if (p) p.value = previewMode; });
function show(r) {
  selected = r;
  stageGen++;                                     // 0.99.1: previews still on their way are dropped (showPreview)
  document.getElementById("stage").innerHTML = '<img src="/api/gen/image?path=' + encodeURIComponent(r.path) +
    '" title="Click to see it full size">';
  document.getElementById("info").textContent = r.path + (r.seed !== null && r.seed !== undefined ? "  ·  seed " + r.seed : "");
  document.getElementById("reuse").disabled = r.seed === null || r.seed === undefined;
  ["post-discord", "post-tweakers"].forEach(id => { const b = document.getElementById(id); if (b) b.disabled = false; });
  document.querySelectorAll("#thumbs img").forEach(i => i.classList.toggle("sel", i.dataset.path === r.path));
}
// A post about the shown image (1.2.0): the text is made on this PC and only shown here; the user copies and pastes it.
// The box keeps the image it was opened for, also when a new one is finished meanwhile. "Include the prompt" is off each
// time it opens (rule 5), and closing it takes the text off the page. Outside text only as .value / textContent (rule 11).
let postFor = null, postAsk = 0;
function postOpen(format) {
  if (!selected) return;
  postClear();
  postFor = { path: selected.path, format: format };
  document.getElementById("post-title").textContent = format === "discord" ? "Discord post" : "Tweakers post";
  document.getElementById("post-image").textContent = "About: " + selected.path;
  document.getElementById("post-box").showModal();
  postLoad();
}
function postClear() {
  postFor = null; postAsk++;
  document.getElementById("post-prompt").checked = false;
  document.getElementById("post-parts").replaceChildren();
  document.getElementById("post-notes").textContent = "";
}
async function postLoad() {
  if (!postFor) return;
  const ask = ++postAsk, box = document.getElementById("post-parts"), notes = document.getElementById("post-notes");
  let made = null, wrong = "";
  try { made = await act("gen-post", { path: postFor.path, format: postFor.format, prompt: document.getElementById("post-prompt").checked }); }
  catch (e) { wrong = e.message; }
  if (ask !== postAsk) return;                    // closed, or the tick was changed meanwhile: a newer answer is on its way
  box.replaceChildren();
  notes.textContent = made ? made.notes.join(" ") : "";
  if (!made) { const p = document.createElement("p"); p.className = "warn"; p.textContent = wrong; box.appendChild(p); return; }
  if (made.parts.length > 1) notes.textContent = ("Discord takes at most " + made.limit + " characters per message, so this is " +
    made.parts.length + " messages: post them one after the other. " + notes.textContent).trim();
  made.parts.forEach((text, i) => {
    const area = document.createElement("textarea"), row = document.createElement("div"), count = document.createElement("span"),
          copy = document.createElement("button");
    area.readOnly = true; area.rows = made.parts.length > 1 ? 8 : 14; area.value = text;
    area.setAttribute("aria-label", "Text of the post" + (made.parts.length > 1 ? ", part " + (i + 1) : ""));
    row.className = "row"; row.style.marginTop = "4px";
    count.className = "muted grow";
    count.textContent = (made.parts.length > 1 ? "Part " + (i + 1) + " of " + made.parts.length + " · " : "") + text.length +
      (made.limit ? " of " + made.limit : "") + " characters";
    copy.className = "primary"; copy.textContent = "Copy";
    copy.onclick = async () => {
      try { await navigator.clipboard.writeText(area.value); copy.textContent = "Copied"; }
      catch (e) { area.focus(); area.select(); copy.textContent = "Now press Ctrl+C"; }
      setTimeout(() => copy.textContent = "Copy", 2500);
    };
    row.append(count, copy); box.append(area, row);
  });
}
function reuseSeed() { if (selected && selected.seed !== null) document.getElementById("seed").value = selected.seed; }
async function poll() {
  clearTimeout(pollTimer);
  let st;
  try { st = await get("/api/gen/status"); } catch (e) { pollTimer = setTimeout(poll, 2000); return; }
  (st.notices_seen || []).forEach(n => { if (noticesSeen.indexOf(n) < 0) noticesSeen.push(n); });
  noticesKnown = true;
  if (st.running && previewMode === "off" && !document.getElementById("nopreview")) {
    document.getElementById("stage").innerHTML = '<span class="muted" id="nopreview">Making your image… ' +
      "(the live preview is off; you can switch it on under the image)</span>";
  } else if (st.preview_seq !== shownSeq && st.running && previewMode !== "off"
             && (previewMode === "fast" || Date.now() - lastPreviewAt >= PREVIEW_CALM_MS)) {
    shownSeq = st.preview_seq;
    lastPreviewAt = Date.now();
    showPreview("/api/gen/preview?seq=" + shownSeq);
  }
  const wo = document.getElementById("working-on"), label = st.instance ? String(st.instance) : "";
  if (wo.dataset.inst !== label) {
    wo.dataset.inst = label;
    wo.innerHTML = label ? '&middot; working on instance <b>' + esc(label) + '</b> <a href="https://cloud.vast.ai/instances/" ' +
      'target="_blank" rel="noopener" title="Your instances on the Vast.ai website">Vast.ai &#8599;</a>' : "";
    document.title = label ? "SMACLE Generate · " + label : "SMACLE Generate";
  }
  // 0.82.1: redrawn when the number of images in all changes; the last 60 stay 60 from the 61st image on
  const resultCount = st.result_count === undefined ? st.results.length : st.result_count;
  if (resultCount !== seenResults) {
    const t = document.getElementById("thumbs");
    t.innerHTML = st.results.slice().reverse().map(r => '<img loading="lazy" data-path="' + esc(r.path) +
      '" src="/api/gen/image?path=' + encodeURIComponent(r.path) + '">').join("");
    t.querySelectorAll("img").forEach((img, i) => img.onclick = () => show(st.results[st.results.length - 1 - i]));
    if (resultCount > seenResults) show(st.results[st.results.length - 1]);
    if (st.results.length) document.getElementById("unwanted-link").style.display = "block";
    if (st.results.length && noticesSeen.indexOf("unwanted") < 0) showUnwanted();
    seenResults = resultCount;
  }
  const tweakers = document.getElementById("post-tweakers");
  if (tweakers) tweakers.style.display = st.tnet ? "" : "none";     // only when started with smacle-tnet.bat
  renderCompare(st);
  const pct = st.max ? Math.round(100 * st.value / st.max) : 0;
  document.getElementById("bar").style.width = (st.running ? pct : 0) + "%";
  document.getElementById("status").innerHTML = st.error ? '<span class="bad">' + esc(st.error) + "</span>"
    : st.running ? "Generating" + (st.max ? ": step " + st.value + " of " + st.max : "…") + (st.jobs > 1 ? " · " + st.jobs + " runs to go" : "")
    : (st.tunnel_ready ? "Ready. Images go " + (settings().ws_save ? "straight to this PC (SMACLE aims to save nothing on the instance)."
                                                 : "via the instance to this PC (copied here, then removed there).")
                       : "The tunnel is closed; open it on the main SMACLE screen.");
  document.getElementById("go").disabled = st.running || !st.tunnel_ready;
  document.getElementById("stop").disabled = !st.running;
  lastStatus = st; drawTicker(st);
  pollTimer = setTimeout(poll, st.running ? 400 : 2500);
}
// ---- Get models from Civitai (mini browser) ----
let gm = { mode: "favorites", next: null, items: [], hasKey: false, wasBusy: false, timer: null, turn: 0, lists: null };
function gmSize(b) { return b ? (b >= 1073741824 ? (b / 1073741824).toFixed(1) + " GB" : b >= 1048576 ? Math.round(b / 1048576) + " MB" : Math.max(1, Math.round(b / 1024)) + " KB") : ""; }
async function gmState() {
  let s; try { s = await get("/api/models?local=1"); } catch (e) { return; }
  gm.hasKey = s.tokens.civitai;
  document.getElementById("gm-key").style.display = gm.hasKey ? "none" : "block";
  const active = s.models.filter(m => m.status === "downloading" || m.status === "queued" || (m.status === "failed" && m.error));
  document.getElementById("gm-dl").innerHTML = active.map(m =>
    '<div class="muted" style="margin:4px 0">' + (m.status === "failed" ? '<span class="bad">' + esc(m.filename) + ": " + esc(m.error) + "</span>"
      : esc(m.filename) + ": " + (m.status === "queued" ? (m.starting != null && m.retry_in == null ? "starting… " + m.starting + " s" : "waiting") : (m.size ? Math.round(100 * m.done / m.size) + "%" : gmSize(m.done)) +
        (m.speed ? " · " + (m.speed / 1048576).toFixed(1) + " MB/s" : "")) + (m.note ? " · " + esc(m.note) : "")) + "</div>").join("");
  if (gm.wasBusy && !s.busy) reloadLists(true);
  gm.wasBusy = s.busy;
  clearTimeout(gm.timer);
  gm.timer = setTimeout(gmState, s.busy ? 3000 : 20000);
}
function gmMode(mode) { gm.mode = mode; gmLoad(); }
function gmTabs() {
  const mode = gm.mode;
  document.getElementById("gm-search").style.display = mode === "search" ? "flex" : "none";
  document.getElementById("gm-tab-fav").className = mode === "favorites" ? "primary" : "";
  document.getElementById("gm-tab-search").className = mode === "search" ? "primary" : "";
  document.getElementById("gm-tab-fav").style.padding = document.getElementById("gm-tab-search").style.padding = "5px 12px";
}
// 1.9.0: the one way to Civitai from this card, and only on a click or a change here (the author, 31 December 2026: what
// reaches another site waits for the user). turn: a later click makes an earlier one that still waits stop.
async function gmLoad(more) {
  const list = document.getElementById("gm-list"), turn = ++gm.turn;
  gmTabs();
  if (!more) list.textContent = "Loading…";
  await gm.ready;                                             // is there a key? (asked on this PC when the page opened)
  if (turn !== gm.turn) return;
  if (gm.mode === "favorites" && !gm.hasKey) { list.textContent = "Save your API key above to see your favourites."; return; }
  if (!more) { gm.items = []; gm.next = null; document.getElementById("gm-more").style.display = "none"; }
  await (gm.lists = gm.lists || gmBases());                   // Civitai's own lists, once
  if (turn !== gm.turn) return;
  let r;
  try {
    const body = { mode: gm.mode, query: document.getElementById("gm-q").value, types: document.getElementById("gm-type").value,
                   base: document.getElementById("gm-base").value };
    if (more) body.cursor = gm.next;
    const resp = await fetch("/api/civitai-browse", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN }, body: JSON.stringify(body) });
    const j = await resp.json(); if (!j.ok) throw new Error(j.error); r = j.result;
  } catch (e) { if (turn === gm.turn) list.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; return; }
  if (turn !== gm.turn) return;
  gm.items = gm.items.concat(r.items); gm.next = r.next;
  document.getElementById("gm-more").style.display = r.next ? "inline-block" : "none";
  if (!gm.items.length) { list.textContent = gm.mode === "favorites" ? "No favourites yet: bookmark models on Civitai." : "Nothing found."; return; }
  list.className = "";
  list.innerHTML = gm.items.map((it, i) =>
    '<div style="display:flex; gap:8px; align-items:center; padding:6px 0; border-top:1px solid var(--line)">' +
      (it.thumb ? '<img src="' + esc(it.thumb) + '" style="width:44px; height:56px; object-fit:cover; border-radius:5px;' +
        (it.nsfw ? ' filter:blur(8px); cursor:pointer" title="Click to show" onclick="this.style.filter=\'none\'"' : '"') + ">"
        : '<div style="width:44px; height:56px; border-radius:5px; background:var(--line)"></div>') +
      '<div style="flex:1; min-width:0"><div style="font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap" title="' +
        esc(it.name) + '"><a href="' + esc(it.page) + '" target="_blank">' + esc(it.name) + '</a></div><div class="muted">' + esc([it.type, it.base, gmSize(it.size)].filter(Boolean).join(" · ")) + "</div></div>" +
      (it.gettable ? '<button onclick="gmGet(' + i + ', this)">Get</button>'
                     : '<span class="muted" title="Not a model (for example a workflow); open its page instead" style="font-size:11px">not a model</span>') + "</div>").join("");
}
async function gmGet(i, btn) {
  const it = gm.items[i];
  if (!confirm("Download " + it.name + " (" + (gmSize(it.size) || "size unknown") + ") to your instance?\n\n" +
               "It takes up paid storage for as long as the instance exists.")) return;
  btn.disabled = true;
  try { await act("models-get", { version: it.version }); btn.textContent = "✓"; } catch (e) { btn.disabled = false; }
  gmState();
}
async function gmSaveKey() {
  const box = document.getElementById("gm-key-in");
  try { await act("save-token", { kind: "civitai", value: box.value }); box.value = ""; } catch (e) { return; }
  await gmState(); gmMode("favorites");
}
async function gmSaveSite() {
  try { await act("civitai-site", { site: document.getElementById("gm-site").value }); } catch (e) { return; }
  gm.lists = null; gmLoad();
}
function gmSaveBase() { try { localStorage.setItem("smacle-base", document.getElementById("gm-base").value); } catch (e) {} }
async function gmBases(local) {                              // local: only what SMACLE has already, Civitai is not asked
  let b; try { b = await act("civitai-bases", { local: !!local }); } catch (e) { return; }
  if (local && gm.turn) return;                               // the user was quicker: Civitai's own lists are on their way
  const el = document.getElementById("gm-base"), chosen = el.value;
  const opt = n => '<option value="' + esc(n) + '">' + esc(n) + "</option>";
  el.innerHTML = '<option value="">All base models</option>' +
    (b.popular.length ? '<optgroup label="Popular">' + b.popular.map(opt).join("") + "</optgroup>" : "") +
    (b.other.length ? '<optgroup label="All others">' + b.other.map(opt).join("") + "</optgroup>" : "");
  if (b.types && b.types.length) {
    const t = document.getElementById("gm-type"), cur = t.value;
    t.innerHTML = '<option value="">All</option>' + b.types.map(x => '<option value="' + esc(x[0]) + '">' + esc(x[1]) + "</option>").join("");
    t.value = cur;
  }
  if (b.site) document.getElementById("gm-site").value = b.site;
  let saved = local ? "" : chosen; try { saved = localStorage.getItem("smacle-base") || saved; } catch (e) {}
  // without Civitai's own list (not asked yet, or no answer) your base model stays, also when it is not in the short one
  if (saved && !b.other.length && ![...el.options].some(o => o.value === saved)) el.insertAdjacentHTML("beforeend", opt(saved));
  if (saved && [...el.options].some(o => o.value === saved)) el.value = saved;
}
gm.ready = gmState().then(() => { if (!gm.turn) gm.mode = gm.hasKey ? "favorites" : "search"; });
gmBases(true);
// Compact status, the essentials of the main screen.
let stripState = {}, stripCosts = null;
async function strip() {
  try {
    const [st, rows] = await Promise.all([get("/api/state"), get("/api/instances")]);
    stripState = { st, rows };
  } catch (e) { return; }
  drawStrip();
}
async function stripCost() {
  try { stripCosts = await get("/api/costs"); drawStrip(); balanceCheck(stripCosts, stripState.st && stripState.st.balance_alert); } catch (e) {}
}
async function saveBalanceAlert() {
  try { await act("balance-alert", { enabled: document.getElementById("ba-on").checked, hours: document.getElementById("ba-h").value }); } catch (e) {}
  strip().then(stripCost);
}
// Balance pop-up: once when the balance would last less than the chosen hours (again after it recovered).
function balanceCheck(c, ba) {
  if (!c || !ba || !ba.enabled || c.hours_left === null || c.hours_left === undefined) return;
  let shown = false;
  try { shown = sessionStorage.getItem("smacle-balance-alert") === "1"; } catch (e) {}
  if (c.hours_left >= ba.hours) { try { sessionStorage.removeItem("smacle-balance-alert"); } catch (e) {} return; }
  if (shown || document.getElementById("balance-pop")) return;
  try { sessionStorage.setItem("smacle-balance-alert", "1"); } catch (e) {}
  const d = document.createElement("div");
  d.id = "balance-pop";
  d.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.55); z-index:20; display:flex; align-items:center; justify-content:center";
  d.innerHTML = '<div style="background:var(--card); color:var(--ink); border:2px solid var(--bad); border-radius:12px; padding:20px 24px; max-width:460px">' +
    '<h2 style="margin:0 0 8px; color:var(--bad)">Your balance is running low</h2>' +
    "<p>At the current rate ($" + c.rate.toFixed(3) + "/hour) your balance of <b>$" + c.balance.toFixed(2) + "</b> lasts about <b>" + c.hours_left + " hours</b>.</p>" +
    (c.auto_topup ? "<p>Auto top-up is on, so Vast.ai will charge your card.</p>"
                  : "<p><b>Auto top-up is OFF.</b> When the balance reaches zero, Vast.ai stops your instances, also in the middle of a generation.</p>") +
    '<p class="muted">Top up on the Vast.ai website (Billing). You can change or switch off this warning at the bottom of SMACLE Generate.</p>' +
    '<div style="text-align:right"><button class="primary" onclick="document.getElementById(\'balance-pop\').remove()">OK</button></div></div>';
  document.body.appendChild(d);
}

function drawStrip() {
  const { st, rows } = stripState; if (!st) return;
  const on = document.getElementById("ba-on"), hrs = document.getElementById("ba-h");
  if (st.balance_alert && document.activeElement !== on && document.activeElement !== hrs) {
    on.checked = st.balance_alert.enabled; hrs.value = st.balance_alert.hours;
  }
  const parts = [];
  const t = st.tunnel;
  const inst = rows.find(r => r.id === t.instance) || rows.find(r => r.running);
  if (inst) parts.push("<span><b>" + esc(inst.gpu) + "</b> &middot; " + esc(inst.id) + " &middot; " + esc(inst.status) +
                       " &middot; " + esc(inst.price) + "</span>");
  else parts.push('<span class="bad">No running instance</span>');
  parts.push("<span>Tunnel: <b>" + (t.open ? (t.ready ? "open" : "starting") : "closed") + "</b></span>");
  const c = stripCosts;
  if (c) {
    parts.push("<span>Session: <b>$" + c.spent.toFixed(3) + "</b> &middot; balance <b>$" + c.balance.toFixed(2) + "</b>" +
               (c.hours_left !== null ? " (about " + c.hours_left + " h)" : "") + "</span>");
    parts.push(c.auto_topup ? "<span>Auto top-up: <b>on</b></span>"
                            : '<span class="bad">Auto top-up: <b>OFF</b></span>');
  }
  const a = st.auto_stop;
  if (!a.enabled) parts.push("<span>Auto-stop: <b>off</b></span>");
  else {
    const e = inst && a.instances[inst.id];
    parts.push("<span>Auto-stop: <b>" + (e ? "idle " + e.idle_min + " of " + e.limit + " min" : "on, " + a.minutes + " min") + "</b></span>");
  }
  if (st.fetch && st.fetch.last) parts.push("<span>Images: " + esc(st.fetch.last) + "</span>");
  document.getElementById("strip").innerHTML = parts.join("");
  document.getElementById("stripcard").style.display = "block";
}
load();
strip().then(stripCost);
setInterval(strip, 15000);
setInterval(stripCost, 60000);
</script>
__KOBOLD_GEN__
</body>
</html>
"""


UI_PAGE = r"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMACLE</title>
<style>
  :root { --bg:#f6f6f4; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e3e3de;
          --accent:#5b4bdb; --ok:#1f8a4c; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151514; --card:#1f1f1d; --ink:#ededea; --muted:#a3a39c; --line:#33332f;
            --accent:#9d92ff; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
         font:15px/1.5 system-ui, "Segoe UI", sans-serif; }
  main { max-width:860px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:22px; margin:4px 0 2px; } h2 { font-size:16px; margin:0 0 10px; }
  .sub { color:var(--muted); margin:0 0 18px; font-size:13px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px;
          padding:16px; margin-bottom:14px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .grow { flex:1 1 220px; }
  button { font:inherit; border:1px solid var(--line); background:var(--card); color:var(--ink);
           border-radius:7px; padding:6px 12px; cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  button.danger { color:var(--bad); }
  button:disabled { opacity:.5; cursor:default; }
  input[type=password], input[type=text], input[type=search] { font:inherit; padding:6px 10px; border-radius:7px;
           border:1px solid var(--line); background:var(--bg); color:var(--ink); width:100%; }
  .ok { color:var(--ok); } .warn { color:var(--warn); } .bad { color:var(--bad); }
  .muted { color:var(--muted); font-size:13px; }
  .inst { border-top:1px solid var(--line); padding:12px 0; }
  .inst:first-of-type { border-top:none; padding-top:0; }
  .pill { font-size:12px; padding:1px 8px; border-radius:99px; border:1px solid var(--line); }
  .notice { border-color:var(--warn); }
  footer { color:var(--muted); font-size:12px; margin-top:24px; border-top:1px solid var(--line); padding-top:12px; }
  #msg { position:sticky; top:0; z-index:2; display:none; }
  /* Fold-out sections look and behave like buttons (the little arrows were not seen as clickable). */
  details > summary { cursor:pointer; list-style:none; display:inline-flex; align-items:center; gap:8px;
                      padding:6px 12px; border:1px solid var(--line); border-radius:7px; background:var(--card);
                      color:var(--ink); font-size:14px; user-select:none; }
  details > summary::-webkit-details-marker { display:none; }
  details > summary::before { content:"\25B8"; color:var(--accent); font-size:15px; }
  details[open] > summary::before { content:"\25BE"; }
  details > summary:hover { border-color:var(--accent); }
  details > summary .hint { color:var(--muted); font-size:12px; }
  details[open] > summary .hint { display:none; }
  textarea { background:var(--bg); color:var(--ink); border:1px solid var(--line); border-radius:7px; padding:6px 8px; }
  a { color:var(--accent); }
  /* the model section's tick boxes half as large again (the author, 28 November 2026: clearer) */
  #models input[type=checkbox] { width:20px; height:20px; margin:2px 4px 0 0; flex:0 0 auto; vertical-align:middle; }
  #models .m-name { display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; overflow-wrap:anywhere; font-size:14px; }
  #models .m-file { display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:13px; }
  #m-rep { width:min(680px, calc(100vw - 32px)); background:var(--card); color:var(--ink); border:1px solid var(--line); border-radius:10px; padding:18px; }
  #m-rep::backdrop { background:rgba(0,0,0,.45); }
  #m-rep table { width:100%; table-layout:fixed; border-collapse:collapse; margin:10px 0; font-size:14px; }
  #m-rep th, #m-rep td { text-align:left; vertical-align:top; padding:5px 8px 5px 0; border-top:1px solid var(--line); overflow-wrap:anywhere; }
  #m-rep th:first-child { width:92px; color:var(--muted); font-weight:400; }
  #m-rep .m-caution { border:1px solid var(--warn); color:var(--warn); border-radius:7px; padding:7px 10px; margin:8px 0; }
  #m-rep input[type=checkbox] { width:20px; height:20px; margin:1px 0 0; flex:0 0 auto; }
  #models .m-src { display:inline-block; margin-top:3px; font-size:11px; padding:0 5px; border:1px solid var(--line); border-radius:99px; color:var(--muted); }
</style>
</head>
<body>
<main>
  <h1>SMACLE</h1>
  <p class="sub">Surely Making Artificially Created Legends Exciting &middot; version __VERSION__ &middot; renting is done on the Vast.ai website</p>
  <div id="msg" class="card"></div>

  <section class="card" id="costs" style="display:none">
    <div class="row"><h2 class="grow" style="margin:0">Costs</h2>
      <span id="cost-text" class="muted"></span></div>
    <div id="topup" style="margin-top:10px"></div>
  </section>

  <section class="card" id="yours">
    <div class="row"><h2 class="grow">Your instances</h2>
      <button onclick="refresh()">Refresh</button></div>
    <div id="instances" class="muted">Loading…</div>
    <pre id="comfylog" style="display:none; max-height:260px; overflow:auto; font-size:12px; white-space:pre-wrap"></pre>
    <details id="keybox" style="margin-top:10px">
      <summary>Using SMACLE on another PC, or after reinstalling? <span class="hint">(click to open)</span></summary>
      <p class="muted" style="margin:8px 0">Each SMACLE installation has its own key. An instance only lets in the keys it
        knew when it was made. If you rented the instance from another PC, or before you (re)installed SMACLE, it will
        refuse this one ("Permission denied").</p>
      <p class="muted" style="margin:0 0 8px">Pick the instance and press "Attach SMACLE's key". Wait about half a minute,
        then open the tunnel. You only need to do this once for each new instance that refuses.</p>
      <div class="row"><select id="keyinst"></select>
        <button onclick="attachKey(document.getElementById('keyinst').value)">Attach SMACLE's key</button></div>
      <div id="key-wait" class="muted" style="display:none; margin-top:6px; font-size:14px"></div>
    </details>
  </section>

  <section class="card" id="setup">
    <h2>Set-up</h2>
    <div id="setup-body" class="muted">Checking…</div>
  </section>

  <section class="card" id="autostop">
    <h2>Automatic stop</h2>
    <div class="row">
      <label class="row" style="gap:6px"><input type="checkbox" id="as-on" onchange="autoStopWarning()"> Stop instances after</label>
      <input id="as-min" type="text" inputmode="numeric" style="width:70px">
      <span>minutes without activity</span>
      <span class="grow"></span>
      <button onclick="saveAutoStop()">Save</button>
    </div>
    <p class="muted" style="margin:8px 0 0">Activity = a generation running or waiting in ComfyUI's queue, a model
      download, or SMACLE installing something on the instance, such as a node pack (for at most 30 minutes). Checked every minute, only while this SMACLE window is open. Stopping ends GPU costs; storage keeps
      costing until the instance is deleted. Anything else you do on the instance counts as idle.
      An instance where ComfyUI has not answered yet gets at least 30 minutes, because starting can be slow.
      <b>Note:</b> while an instance is stopped, someone else may rent its GPU. Starting it again
      then has to wait until that GPU is free (Vast.ai queues the start).</p>
    <div id="as-warn" class="bad" style="display:none; margin-top:10px; padding:10px 12px;
         border:2px solid var(--bad); border-radius:8px; font-size:16px">
      <b>CAREFUL: you can lose your instance for the time being!</b><br>
      Once it is stopped, anyone can rent its GPU. You then cannot start it again until that GPU is
      free, which can take hours. Your files stay on its disk, but you cannot use the instance meanwhile.
      <div class="muted" style="font-size:13px; margin-top:6px">Not gone for good while your balance lasts: Vast.ai
        starts it again by itself once the GPU is free, and nothing on it is lost. A stopped instance still costs
        storage. If your balance runs out, Vast.ai stops your instances, and after a short grace period it deletes
        them with everything on them, unless Vast.ai can charge a payment card saved on your account for the shortfall.</div>
    </div>
  </section>

  <section class="card" id="extras">
    <h2>ComfyUI extras</h2>
    <label style="display:flex; gap:8px; align-items:flex-start"><input type="checkbox" id="r4l-on" style="margin-top:3px"
      onchange="act('res4lyf',{enabled:this.checked})"><span>Install <b>RES4LYF</b> on the instance when it is missing
      (extra samplers and schedulers such as res_multistep and beta57)</span></label>
    <p class="muted" style="margin:6px 0 0">Off unless you switch it on. RES4LYF is code by other people (not part of SMACLE or
      ComfyUI) that then runs on your instance. SMACLE always installs the same checked version (1.2.2), never a newer one
      by itself. The first time adds a minute or so; on a ComfyUI that is already running, use "Restart ComfyUI".
      Switching it off does not remove it from an instance.</p>
    <div class="row" style="margin:8px 0 0"><button onclick="r4lLatest()">Look for a newer RES4LYF</button>
      <span id="r4l-latest" class="muted" style="flex:1 1 300px"></span></div>
    <label style="display:flex; gap:8px; align-items:flex-start; margin-top:12px"><input type="checkbox" id="gguf-on"
      style="margin-top:3px" onchange="act('gguf',{enabled:this.checked})"><span>Install <b>ComfyUI-GGUF</b> on the instance
      when it is missing (to use text encoders in the <b>.gguf</b> format in SMACLE Generate)</span></label>
    <p class="muted" style="margin:6px 0 0">Off unless you switch it on. ComfyUI itself cannot read .gguf files. ComfyUI-GGUF
      (by city96) is code by other people that then runs on your instance; SMACLE always installs the same version (of
      12 January 2026), never a newer one by itself. With it, SMACLE Generate lists .gguf text encoders too and loads
      them with its "CLIPLoader (GGUF)". Stability Matrix's Inference does not use it. Switching it off does not remove
      it from an instance.</p>
    <div class="row" style="margin:8px 0 0"><button onclick="ggufLatest()">Look for a newer ComfyUI-GGUF</button>
      <span id="gguf-latest" class="muted" style="flex:1 1 300px"></span></div>
    <label style="display:flex; gap:8px; align-items:flex-start; margin-top:12px"><input type="checkbox" id="samples-off"
      style="margin-top:3px" onchange="act('remove-samples',{enabled:this.checked})"><span>Remove the template's sample
      models (<b>SDXL Turbo</b> and <b>SD 1.5</b>) from an instance when SMACLE starts ComfyUI there</span></label>
    <p class="muted" style="margin:6px 0 0">Off unless you switch it on. Vast.ai's ComfyUI template puts these two on every
      new instance. Removing SDXL Turbo frees about 7 GB there; SD 1.5 is only a link into Vast.ai's image, so removing it
      just tidies the model list. A model with the same name in your own list is never removed.</p>
    <div class="row" style="margin-top:12px">
      <span style="width:90px"><b>Attention</b></span>
      <select id="attn" class="grow" onchange="saveAttention()"></select>
      <button onclick="checkAttention()">Check instance</button>
    </div>
    <div class="muted" id="attn-info" style="margin-top:4px"></div>
    <p class="muted" style="margin:4px 0 0">Applies when SMACLE starts ComfyUI; press <b>Restart ComfyUI</b> after changing it.
      The ticker under the preview in SMACLE Generate shows which one is really in use.</p>
  </section>

  <section class="card" id="models">
    <h2>Models</h2>
    <div id="id-notice" class="warnbox" style="display:none; border:1px solid var(--warn); border-radius:8px; padding:8px 10px; margin:0 0 10px">
      <b>Looking up your checkpoints</b> is part of how SMACLE works. It needs to know what type a checkpoint is to offer
      you the right starting settings. So after the tunnel opens, SMACLE asks Civitai about checkpoints it does not know
      yet. Only a fingerprint of the file is sent (a code worked out from it), not the file itself. Your Civitai token goes
      with it only when Civitai does not know the file without it. You can switch it off just below.
      <button onclick="act('notice-seen',{name:'identify'}).then(refresh)">Got it</button></div>
    <label style="display:flex; gap:8px; align-items:flex-start; margin:0 0 8px"><input type="checkbox" id="aid-on"
      style="margin-top:3px" onchange="act('auto-identify',{enabled:this.checked})"><span>Look up checkpoints SMACLE does
      not know at Civitai, by their fingerprint, once per file. On because it is part of how SMACLE works: it needs the
      type of a checkpoint to offer the right starting settings.</span></label>
    <label style="display:flex; gap:8px; align-items:flex-start; margin:0 0 8px"><input type="checkbox" id="chk-dl"
      style="margin-top:3px" onchange="act('check-downloads',{enabled:this.checked})"><span>After a download from Civitai,
      check the file against Civitai's fingerprint. The instance reads the whole file once more, so it takes a little
      longer; a damaged file is removed and you are told. Off by default.</span></label>
    <p class="muted" style="margin:0 0 8px">Paste the link of a model on Civitai or Hugging Face. SMACLE looks up its size first;
      you choose what goes to the instance. Your list stays on this PC, so a new instance gets your set back in one go.</p>
    <div class="row">
      <input class="grow" id="m-link" type="text" placeholder="https://civitai.com/models/… or https://huggingface.co/…/blob/…">
      <button class="primary" onclick="addModel()">Look up and add</button>
    </div>
    <details id="m-details" style="margin-top:10px">
      <summary id="m-summary">Your model list <span class="hint">(click to open)</span></summary>
      <div class="row" style="margin:8px 0 0">
        <input id="m-search" class="grow" type="search" placeholder="Find in your list: name, file name, base model, type or site"
          title="Shows only the models that contain all these words; Select all and Deselect all then work on those" oninput="mSearchSet(this.value)"></div>
      <div class="row" style="margin:8px 0 0">
        <button title="Ticks every model that is not on the instance yet (with Show: all, also the ones that are; nothing is downloaded twice)" onclick="mSelectAll(true)">Select all</button>
        <button onclick="mSelectAll(false)">Deselect all</button>
        <span class="grow" style="flex-basis:0"></span><label class="muted">Show
          <select id="m-filter" style="width:auto" onchange="mFilterSet(this.value)">
            <option value="all">all</option>
            <option value="on">on the instance</option>
            <option value="off">not on the instance</option>
          </select></label>
        <label class="muted">From
          <select id="m-from" style="width:auto" onchange="mFromSet(this.value)">
            <option value="all">all sites</option>
            <option value="civitai">Civitai</option>
            <option value="hf">Hugging Face</option>
            <option value="web">other links</option>
          </select></label>
        <label class="muted">Type
          <select id="m-type" style="width:auto" onchange="mTypeSet(this.value)"><option value="all">all types</option></select></label>
        <label class="muted">Sort
          <select id="m-sort" style="width:auto" onchange="mSortSet(this.value)">
            <option value="status">on the instance and ticked first</option>
            <option value="size">size, biggest first</option>
            <option value="type">type</option>
            <option value="typesize">type, then size</option>
          </select></label></div>
      <div style="margin:6px 0 0" id="m-sets-row">
       <div class="row">
        <label class="muted">Sets <select id="m-set" style="width:auto" onchange="mSetChosen=this.value; renderSets(mState)"></select></label>
        <button id="m-set-tick" title="Ticks exactly the models of this set" onclick="act('models-set-apply',{name:mSetChosen}).then(loadModels)">Tick this set</button>
        <button id="m-set-change" title="Choose the models of this set yourself, also the ones on the instance" onclick="mEditStart()">Change this set</button>
        <button id="m-set-del" onclick="if(confirm('Delete the set &quot;' + mSetChosen + '&quot;? Your models and ticks stay as they are.')) act('models-set-delete',{name:mSetChosen}).then(loadModels)">Delete set</button></div>
       <div class="row" style="margin:6px 0 0">
        <label class="muted" title="On a new instance the models of this set are ticked by themselves; downloading stays your own click. Only one set can be the default: choosing it here takes it away from the other set.">
          <input type="checkbox" id="m-set-std" onchange="act('models-set-standard',{name:mSetChosen,on:this.checked}).then(loadModels,loadModels)"> Default set for new instances<span id="m-set-std-now"></span></label>
        <span class="grow" style="flex-basis:0"></span>
        <input id="m-set-name" maxlength="40" placeholder="Name for a new set" style="width:180px">
        <button onclick="mSetSave()" title="Saves the ticked models and the ones already on this instance under this name">Save as set</button></div></div>
      <div class="row" id="m-set-edit" style="display:none; margin:6px 0 0; padding:6px 10px; border:1px solid var(--line); border-radius:6px">
        <span class="grow" id="m-set-edit-text" style="flex-basis:100%"></span>
        <button class="primary" onclick="mEditSave(false)">Save</button>
        <input id="m-set-edit-name" maxlength="40" placeholder="or a new name" style="width:160px">
        <button onclick="mEditSave(true)">Save as new set</button>
        <button onclick="mEditStop()">Cancel</button></div>
      <div id="m-undo" style="display:none; margin-top:8px; padding:6px 10px; border:1px solid var(--line); border-radius:6px; font-size:13px"></div>
      <div id="m-list" style="margin-top:8px" class="muted">Loading…</div>
    </details>
    <div class="row" style="margin-top:8px">
      <span class="grow muted" id="m-sum"></span>
      <button onclick="say('Asking Civitai…','ok'); act('models-updates').then(loadModels)">Check for updates</button>
      <button onclick="act('models-check').then(loadModels)">Check instance</button>
      <a href="/api/models/export" download><button>Export list</button></a>
      <button title="Stops every download on the instance, also ones from before a SMACLE restart"
        onclick="if(confirm('Stop all downloads on the instance and remove their partial files?')) act('models-stop-all').then(loadModels)">Stop all downloads</button>
      <button class="primary" id="m-go" onclick="downloadModels()">Download selected to instance</button>
    </div>
    <details style="margin-top:10px">
      <summary>Tokens for Civitai and Hugging Face <span class="hint">(click to open)</span></summary>
      <div class="row" style="margin-top:8px">
        <span style="width:120px">Civitai: <b id="tok-civitai"></b></span>
        <input class="grow" id="tok-civitai-in" type="password" placeholder="Paste your Civitai API key (Civitai: Account settings > API Keys)">
        <button onclick="saveTok('civitai')">Save</button>
      </div>
      <div class="row" style="margin-top:6px">
        <span style="width:120px">Hugging Face: <b id="tok-hf"></b></span>
        <input class="grow" id="tok-hf-in" type="password" placeholder="Paste a Hugging Face read token (Settings > Access Tokens)">
        <button onclick="saveTok('hf')">Save</button>
      </div>
      <div class="row" style="margin-top:6px">
        <span style="width:120px">Civitai site:</span>
        <select id="civ-site" class="grow" onchange="act('civitai-site',{site:this.value})">
          <option value="civitai.com">civitai.com</option><option value="civitai.green">civitai.green</option>
          <option value="civitai.red">civitai.red</option></select>
      </div>
      <p class="muted">Civitai: many models need a key. Hugging Face: only for gated models. Stored only on this PC. For a download SMACLE hands it to the instance over the private SSH connection;
        it never appears in a command or in terminal.txt. Save an empty field to remove a token.</p>
    </details>
    <details style="margin-top:6px">
      <summary>Import models: your exported list, your old download script, or links <span class="hint">(click to open)</span></summary>
      <p class="muted" style="margin:8px 0 6px">Choose the file: a list you exported with <b>Export list</b> (<b>smacle-models.conf</b>), your old <b>download-models.sh</b> or a <b>models.conf</b>,
        or paste text that contains Civitai or Hugging Face links. SMACLE picks out the models and looks each one up.
        Extras such as custom nodes are skipped.</p>
      <div class="row"><input type="file" id="m-file" onchange="readImportFile(this.files[0])"></div>
      <textarea id="m-import" rows="4" style="width:100%; margin-top:8px; font:12px monospace"
        placeholder="…or drag the file onto this box, or paste its text here"
        ondragover="event.preventDefault()" ondrop="event.preventDefault(); readImportFile(event.dataTransfer.files[0])"></textarea>
      <button onclick="importModels()">Import</button>
      <div id="m-import-result" style="margin-top:6px"></div>
    </details>
  </section>

  <section class="card" id="advanced">
    <h2>Advanced</h2>
    <p class="muted" style="margin:0 0 10px">For when you want to see more of what goes on. Nothing here is needed for normal use.</p>
    <div class="row">
      <a href="/logs" target="_blank" rel="noopener"><button>Open the logs</button></a>
      <span class="muted grow">Every log on one page, each in its own box: SMACLE on this PC, and ComfyUI, the services and
        the start of the instance. Opens in a new tab.</span>
    </div>
  </section>

  <dialog id="m-rep" aria-labelledby="m-rep-title"></dialog>

  <footer>__DISCLAIMER__ __KOFI__</footer>
</main>
<script>
const TOKEN = "__TOKEN__";
// A tab left open from an earlier SMACLE start talks to the new SMACLE with an old key, so its
// buttons would fail. As soon as it notices the restart, it reloads itself.
const SESSION = "__SESSION__";
const _fetch = window.fetch.bind(window);
window.fetch = async (...args) => {
  const r = await _fetch(...args);
  const now = r.headers.get("X-Smacle-Session");
  if (now && now !== SESSION) { location.reload(); throw new Error("SMACLE was restarted; reloading this page…"); }
  return r;
};
let state = {};

function say(text, kind) {
  const m = document.getElementById("msg");
  m.innerHTML = '<span class="' + (kind || "") + '">' + esc(text) + "</span>";
  m.style.display = "block";
  clearTimeout(say.t); say.t = setTimeout(() => m.style.display = "none", 9000);
  const kb = document.getElementById("keybox");
  if (kb && kind === "bad" && String(text).indexOf("Attach SMACLE's key") >= 0) kb.open = true;
}
function esc(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

async function get(path) {
  const r = await fetch(path); const j = await r.json();
  if (!j.ok) throw new Error(j.error); return j.result;
}
async function act(name, body) {
  const r = await fetch("/api/" + name, { method: "POST",
    headers: { "Content-Type": "application/json", "X-Smacle-Token": TOKEN },
    body: JSON.stringify(body || {}) });
  const j = await r.json();
  if (!j.ok) { say(j.error, "bad"); throw new Error(j.error); }
  if (typeof j.result === "string") say(j.result, "ok");
  return j.result;
}

const VAST_KEYS_URL = "https://cloud.vast.ai/manage-keys/";   // docs.vast.ai/guides/reference/api-keys
function renderSetup(s) {
  const el = document.getElementById("setup-body");
  // 1.9.0: Set-up stands above "Your instances" only while something is still missing, so a new user starts there
  { const card = document.getElementById("setup"), yours = document.getElementById("yours");
    const before = s.api_key && s.ssh_key && s.ssh_tools ? document.getElementById("autostop") : yours;
    if (card.nextElementSibling !== before) before.parentNode.insertBefore(card, before); }
  let h = "";
  if (s.key_in_project_folder)
    h += '<p class="bad">There is a vast_api_key.txt in the project folder, which may be shared. Move or delete it first.</p>';
  h += '<div class="row" style="margin-bottom:10px"><span class="grow">Vast.ai API key: ' +
       (s.api_key ? '<b class="ok">set</b>' : '<b class="warn">not set yet</b>') + "</span></div>";
  if (!s.api_key) {
    h += '<p class="muted">Create an API key on Vast.ai\'s <a href="' + VAST_KEYS_URL + '" target="_blank" rel="noopener">Keys page &#8599;</a> ' +
         '(sign in, then "API Keys", "+New"), copy it and paste it here. It is stored only on this PC, never in the project folder.</p>' +
         '<div class="row"><input class="grow" id="key" type="password" placeholder="Paste your Vast.ai API key">' +
         '<button class="primary" onclick="saveKey()">Save key</button></div>';
  }
  h += '<div class="row" style="margin-top:10px"><span class="grow">SMACLE\'s SSH key (for the private tunnel): ' +
       (s.ssh_key ? '<b class="ok">ready</b>' : '<b class="warn">not created yet</b>') +
       ' <a href="' + VAST_KEYS_URL + '" target="_blank" rel="noopener" style="font-size:12px" ' +
       'title="Vast.ai\'s Keys page, where SMACLE\'s SSH key appears under SSH Keys">see it on Vast.ai &#8599;</a></span>' +
       (s.api_key ? '<button onclick="act(\'ssh-setup\').then(refresh)">' + (s.ssh_key ? "Check on Vast.ai" : "Create and register") + "</button>" : "") +
       "</div>";
  if (!s.ssh_tools)
    h += '<p class="bad">ssh and ssh-keygen were not found. ' + esc(s.ssh_hint || "") + '</p>';
  el.className = ""; el.innerHTML = h;
}
function renderAutoStop(a) {
  const on = document.getElementById("as-on"), mins = document.getElementById("as-min");
  if (document.activeElement !== mins && document.activeElement !== on) {
    on.checked = a.enabled; mins.value = a.minutes;
    autoStopWarning();
  }
}
function autoStopWarning() {
  document.getElementById("as-warn").style.display =
    document.getElementById("as-on").checked ? "block" : "none";
}
async function saveAutoStop() {
  const on = document.getElementById("as-on").checked;
  if (on && !(state.auto_stop && state.auto_stop.enabled) && !confirm(
      "ARE YOU SURE?\n\n" +
      "Once stopped, anyone can rent its GPU. Starting again then waits until it is free, " +
      "which can take hours. Your files stay safe.\n\n" +
      "Switch automatic stop ON?")) return;
  await act("auto-stop", { enabled: on, minutes: document.getElementById("as-min").value });
  refresh();
}
async function saveKey() {
  const v = document.getElementById("key").value;
  await act("save-key", { key: v }); refresh();
}

async function r4lLatest() {
  const el = document.getElementById("r4l-latest");
  el.textContent = "Asking GitHub…";
  let r;
  try { r = await act("res4lyf-latest"); } catch (e) { el.textContent = ""; return; }
  const short = x => x.slice(0, 7);
  let h = "Newest on GitHub: <b>" + short(r.latest) + "</b>" + (r.date ? " (" + esc(r.date) + ")" : "") +
          (r.message ? ", \u201c" + esc(r.message) + "\u201d" : "") +
          ' <a href="' + esc(r.page) + '" target="_blank" rel="noopener">changes &#8599;</a>. ';
  if (r.using !== r.checked)
    h += "SMACLE uses a newer version you chose (" + short(r.using) + "). " +
         '<button onclick="act(\'res4lyf-use\',{newest:false}).then(r4lLatest)">Back to the checked version (1.2.2)</button>';
  else if (r.latest === r.checked)
    h += "That is the version SMACLE checked (1.2.2): nothing newer.";
  else
    h += "SMACLE uses the checked version (1.2.2, " + short(r.checked) + ") and never updates by itself. " +
         '<button onclick="if(confirm(\'Use RES4LYF\\\'s newest version instead?\\n\\nIt is code by other people that SMACLE has not checked; ' +
         'it may not work with your ComfyUI. You can go back to the checked version here at any time.\')) ' +
         'act(\'res4lyf-use\',{newest:true}).then(r4lLatest)">Use the newest instead</button>';
  el.innerHTML = h;
}
// 0.86.0: the same for ComfyUI-GGUF; its own version is the newest on GitHub when it was chosen (12 January 2026)
async function ggufLatest() {
  const el = document.getElementById("gguf-latest");
  el.textContent = "Asking GitHub…";
  let r;
  try { r = await act("gguf-latest"); } catch (e) { el.textContent = ""; return; }
  const short = x => x.slice(0, 7);
  let h = "Newest on GitHub: <b>" + short(r.latest) + "</b>" + (r.date ? " (" + esc(r.date) + ")" : "") +
          (r.message ? ", \u201c" + esc(r.message) + "\u201d" : "") +
          ' <a href="' + esc(r.page) + '" target="_blank" rel="noopener">changes &#8599;</a>. ';
  if (r.using !== r.pinned)
    h += "SMACLE uses a newer version you chose (" + short(r.using) + "). " +
         '<button onclick="act(\'gguf-use\',{newest:false}).then(ggufLatest)">Back to SMACLE\'s version</button>';
  else if (r.latest === r.pinned)
    h += "That is the version SMACLE installs: nothing newer.";
  else
    h += "SMACLE installs its own version (" + short(r.pinned) + ") and never updates by itself. " +
         '<button onclick="if(confirm(\'Use ComfyUI-GGUF\\\'s newest version instead?\\n\\nIt is code by other people that SMACLE has not tried; ' +
         'it may not work with your ComfyUI. You can go back to SMACLE\\\'s version here at any time.\')) ' +
         'act(\'gguf-use\',{newest:true}).then(ggufLatest)">Use the newest instead</button>';
  el.innerHTML = h;
}
async function attachKey(id) {
  if (!id) { say("There is no running instance to attach the key to.", "bad"); return; }
  try { await act("attach-key", { id: id }); } catch (e) { return; }
  say("SMACLE's key is attached to this instance. Wait about half a minute before opening the tunnel.", "ok");
  // a visible countdown: half a minute feels long without one
  const box = document.getElementById("key-wait");
  clearInterval(attachKey.timer);
  let left = 30;
  const tick = () => {
    box.innerHTML = left > 0
      ? "Vast.ai is putting the key on the instance… <b>" + left + "</b> s"
      : '<span class="ok">Ready: open the tunnel now.</span>';
    left--;
    if (left < -1) clearInterval(attachKey.timer);
  };
  box.style.display = "block"; tick();
  attachKey.timer = setInterval(tick, 1000);
}
async function stopInstance(id) {
  if (!confirm("Stop this instance?\n\n" +
               "- The GPU costs stop. Storage keeps costing until the instance is deleted.\n" +
               "- Everything on it stops, also a generation or download that is still running.\n" +
               "- While it is stopped, someone else may rent its GPU. Starting it again then has to wait until " +
               "that GPU is free (Vast.ai queues the start).")) return;
  try { await act("stop", { id: id }); } catch (e) {}
  refresh();
}
function idleText(id) {
  const a = state.auto_stop, e = a.instances[id];
  if (!e) return "Auto-stop: active (or not checked yet).";
  return "Auto-stop: idle for " + e.idle_min + " min" + (e.comfy ? "" : e.answered ? " (ComfyUI not running)" : " (ComfyUI has not answered yet)") +
         ", stops at " + e.limit + " min.";
}
function waitText(t, id) {
  const c = t.comfy;
  if (c === "notemplate")
    return '<span class="bad">This instance does not run Vast.ai\'s ComfyUI template (the template named "ComfyUI", ' +
           'image vastai/comfy). SMACLE works with that template only: rent an instance with it.</span> ';
  if (c === "crashed")
    return '<span class="bad">' + esc(t.problem || "ComfyUI stopped while starting.") + '</span> ';
  if (t.timeout)
    return '<span class="bad">ComfyUI did not answer within 3 minutes.</span> ' +
           '<button onclick="act(\'tunnel-open\',{id:\'' + id + '\'}).then(refresh)">Try again</button> ';
  if (c === "provisioning")
    return '<span class="muted">The instance is still setting itself up (first start: installing and downloading, ' +
           'can take several minutes). ComfyUI starts by itself after that; SMACLE keeps checking.</span> ';
  if (c === "failed")
    return '<span class="bad">Starting ComfyUI failed.</span> ';
  const what = c === "started" ? "ComfyUI is starting on the instance (usually under a minute)…"
             : c === "already" ? "ComfyUI is running; connecting…" : "Checking ComfyUI on the instance…";
  return '<span class="muted">' + what + '</span> ';   // the log button is in the row already
}
async function comfyLog(id) {
  const r = await act("comfy-log", { id });
  const box = document.getElementById("comfylog");
  box.textContent = r.log; box.style.display = "block";
}
function renderInstances(rows, t) {
  const el = document.getElementById("instances");
  const ks = document.getElementById("keyinst");
  if (ks) { const keep = ks.value;
    ks.innerHTML = rows.filter(i => i.running && i.ssh).map(i => '<option value="' + esc(i.id) + '">' + esc(i.gpu) +
      ' &middot; instance ' + esc(i.id) + (i.label ? " &middot; " + esc(i.label) : "") + '</option>').join("");
    if (keep) ks.value = keep; }
  if (!rows.length) { el.className = "muted"; el.textContent = "You have no instances. Rent one on the Vast.ai website, then press Refresh."; return; }
  el.className = "";
  el.innerHTML = rows.map(i => {
    const tunnelHere = t.open && t.instance === i.id;
    let tunnel = "";
    if (i.running && i.ssh) {
      tunnel = tunnelHere
        ? (t.ready ? '<a href="/generate" target="_blank"><button class="primary">Open SMACLE Generate</button></a> ' +
                    '<span class="muted">or ComfyUI itself:</span> <a href="' + t.url + '" target="_blank">' + t.url + '</a> ' : waitText(t, i.id)) +
          '<button onclick="act(\'tunnel-close\').then(refresh)">Close tunnel</button>' +
          '<button onclick="comfyLog(\'' + i.id + '\')">Show ComfyUI log</button>' +
          '<button title="Stop and start ComfyUI on the instance, e.g. after installing a Python package" onclick="act(\'comfy-restart\',{id:\'' + i.id + '\'}).then(refresh)">Restart ComfyUI</button>' +
          (state.attention_used ? ' <span class="muted" title="What ComfyUI itself says in its log on the instance">Attention in use: <b>' +
                                  esc(state.attention_used) + '</b></span>' : '')
        : '<button class="primary" onclick="openTunnel(\'' + i.id + '\', this)">Open tunnel to ComfyUI</button>';
    } else if (i.running) {
      tunnel = '<span class="muted">No SSH on this instance yet (still starting, or the template lacks SMACLE\'s SSH set-up).</span>';
    }
    return '<div class="inst">' +
      '<div class="row"><b class="grow">' + esc(i.gpu) + ' &middot; instance ' + esc(i.id) + (i.label ? " &middot; " + esc(i.label) : "") + '</b>' +
      '<span class="pill ' + (i.running ? "ok" : "muted") + '">' + esc(i.status) + '</span><span class="muted">' + esc(i.price) + '</span></div>' +
      '<div class="row" style="margin-top:8px">' + tunnel + '</div>' +
      ('<label class="muted" style="display:flex; gap:6px; align-items:center; margin-top:8px" title="Opt-in. ' +
        'When SMACLE starts and this instance is running, SMACLE opens the tunnel and shows SMACLE Generate. A stopped ' +
        'instance is never started by itself.">' +
        '<input type="checkbox" ' + (state.autostart === i.id ? "checked" : "") + ' onchange="act(\'autostart\',{id:this.checked?\'' +
        i.id + '\':null}).then(refresh)"> When SMACLE starts, go straight to SMACLE Generate with this instance</label>') +
      (i.running && state.auto_stop && state.auto_stop.enabled
        ? '<div class="muted" style="margin-top:6px">' + idleText(i.id) + '</div>' : "") +
      '<div class="row" style="margin-top:8px">' +
        (i.on_way ? '<span class="muted">Vast.ai is ' + esc(i.on_way) + ' this instance; that can take a few minutes. ' +
                    'This list refreshes by itself.</span>'
         : i.running ? '<button onclick="stopInstance(\'' + i.id + '\')">Stop instance</button>'
                   : '<button onclick="act(\'start\',{id:\'' + i.id + '\'}).then(refresh)">Start instance</button>') +
        (i.running && i.ssh ? '<button onclick="fetchHome(\'' + i.id + '\')">Bring images home</button>' +
                              '<button onclick="outputs(\'' + i.id + '\')">Delete images on instance</button>' : "") +
        '<div style="flex-basis:100%; display:flex; justify-content:flex-end">' +    // always its own line: same place for every kind
          '<button class="danger" onclick="destroy(\'' + i.id + '\')">Delete instance</button></div>' +
      '</div></div>';
  }).join("");
}

async function openTunnel(id, btn) {
  // The first time per instance SMACLE looks at it over SSH before the tunnel opens: say so, it can take a while.
  if (btn) { btn.disabled = true; btn.textContent = "Opening…"; }
  say("Opening the tunnel. SMACLE first checks the instance over SSH; that usually takes a few seconds, " +
      "but can take up to a minute.", "ok");
  try { await act("tunnel-open", { id }); } catch (e) { if (btn) { btn.disabled = false; btn.textContent = "Open tunnel to ComfyUI"; } }
  refresh();
}
async function fetchHome(id) {
  say("Bringing images home…", "ok");
  await act("outputs-fetch", { id }); refresh();
}
async function outputs(id) {
  const info = await act("outputs-info", { id });
  if (!info.files) { say("There are no generated images on this instance.", "ok"); return; }
  if (confirm(info.files + " generated file(s), about " + info.mb + " MB, are on the instance.\n\nDelete them there WITHOUT bringing them home first? Images that are not on this PC yet are lost. Files on this PC are not touched."))
    await act("outputs-delete", { id });
}
async function destroy(id) {
  // First: what is on the instance, and what should a next instance get back?
  const box = document.createElement("div");
  box.id = "destroy-pop";
  box.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.55); z-index:20; display:flex; align-items:center; justify-content:center";
  box.innerHTML = '<div class="card" style="max-width:680px; width:94%; max-height:86vh; overflow:auto; margin:0">' +
    "<h2>Delete instance " + esc(id) + "</h2><p class=\"muted\">Looking at the models on the instance…</p></div>";
  document.body.appendChild(box);
  let inv = { known: [], unknown: [] };
  try { inv = await act("models-inventory", { id }); } catch (e) { /* instance not reachable: still allow deleting */ }
  const row = (f, i, kind, checked) => '<label class="row" style="margin:2px 0; gap:6px"><input type="checkbox" data-kind="' + kind +
    '" data-i="' + i + '"' + (checked ? " checked" : "") + '><span class="grow">' + esc(f.name || f.filename) +
    ' <span class="muted">' + esc(f.category) + " &middot; " + gbs(f.size) + "</span></span></label>";
  box.firstChild.innerHTML = "<h2>Delete instance " + esc(id) + "</h2>" +
    '<p>This permanently deletes the instance and its disk. Before that: choose what a <b>next</b> instance should get back.</p>' +
    (inv.known.length ? "<h2 style=\"margin-top:12px\">In your model list</h2><p class=\"muted\" style=\"margin:0 0 4px\">Ticked = downloaded again with one click on a new instance.</p>" +
      inv.known.map((f, i) => row(f, i, "known", f.selected)).join("") : "") +
    (inv.unknown.length ? "<h2 style=\"margin-top:12px\">Not in your list (downloaded another way)</h2><p class=\"muted\" style=\"margin:0 0 4px\">" +
      "Ticked = SMACLE fingerprints the file and looks it up on Civitai; found ones go into your list. Takes a few seconds per GB.</p>" +
      inv.unknown.map((f, i) => row(f, i, "unknown", false)).join("") : "") +
    (!inv.known.length && !inv.unknown.length ? '<p class="muted">No model files found on the instance (or it could not be reached).</p>' : "") +
    '<p style="margin-top:14px">Type the instance number to confirm:</p><input id="destroy-num" type="text" style="width:160px">' +
    '<div class="row" style="margin-top:12px"><span class="grow muted" id="destroy-msg"></span>' +
    '<button onclick="document.getElementById(\'destroy-pop\').remove()">Cancel</button>' +
    '<button class="danger" id="destroy-go">Save choices and delete instance</button></div>';
  document.getElementById("destroy-go").onclick = async () => {
    const typed = document.getElementById("destroy-num").value, msg = document.getElementById("destroy-msg");
    if (typed.trim() !== String(id)) { msg.innerHTML = '<span class="bad">The number does not match.</span>'; return; }
    const checks = [...box.querySelectorAll("input[type=checkbox]")];
    const keep = checks.filter(c => c.dataset.kind === "known" && c.checked).map(c => inv.known[+c.dataset.i].id);
    const adopt = checks.filter(c => c.dataset.kind === "unknown" && c.checked).map(c => inv.unknown[+c.dataset.i]);
    try {
      if (inv.known.length) await act("models-keep", { ids: inv.known.map(f => f.id), keep });
      if (adopt.length) {
        msg.textContent = "Fingerprinting " + adopt.length + " file(s) and asking Civitai…";
        const r = await act("models-adopt", { id, files: adopt });
        if (r.unknown.length && !confirm("Not found on Civitai, so they cannot come back automatically:\n\n" + r.unknown.join("\n") + "\n\nDelete the instance anyway?")) return;
      }
      msg.textContent = "Deleting…";
      await act("destroy", { id, confirm: typed });
      box.remove(); refresh(); loadModels();
    } catch (e) { msg.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; }
  };
}

async function refresh() {
  try {
    state = await get("/api/state");
    renderSetup(state.setup);
    renderAutoStop(state.auto_stop);
    { const r = document.getElementById("r4l-on"); if (document.activeElement !== r) r.checked = state.res4lyf; }
    { const g = document.getElementById("gguf-on"); if (document.activeElement !== g) g.checked = state.gguf; }
    { const so = document.getElementById("samples-off"); if (document.activeElement !== so) so.checked = state.remove_samples; }
    { const c = document.getElementById("chk-dl"); if (document.activeElement !== c) c.checked = state.check_downloads; }
    { const a = document.getElementById("aid-on"); if (document.activeElement !== a) a.checked = state.auto_identify;
      document.getElementById("id-notice").style.display = state.identify_notice_seen ? "none" : "block"; }
    renderAttention();
    { const cs = document.getElementById("civ-site"); if (document.activeElement !== cs && state.civitai_site) cs.value = state.civitai_site; }
    if (!state.disclaimer_accepted) showDisclaimer();
    if (!state.setup.api_key) { document.getElementById("instances").textContent = "Set your API key first."; return; }
    const rows = await get("/api/instances");
    renderInstances(rows, state.tunnel);
    if (state.tunnel.open && !state.tunnel.ready && !state.tunnel.timeout) setTimeout(refresh, 3000);
  } catch (e) { say(e.message, "bad"); }
}
async function costs() {
  if (!state.setup || !state.setup.api_key) return;
  try {
    const c = await get("/api/costs");
    document.getElementById("costs").style.display = "block";
    document.getElementById("cost-text").innerHTML =
      "Spent since SMACLE started (" + c.minutes + " min): <b>$" + c.spent.toFixed(3) + "</b>" +
      " &middot; running now: <b>$" + c.rate.toFixed(3) + "/hour</b>" +
      " &middot; balance: $" + c.balance.toFixed(2);
    const t = document.getElementById("topup"), card = document.getElementById("costs");
    const left = c.hours_left === null ? "" : " At the current rate your balance lasts about <b>" + c.hours_left + " hours</b>.";
    if (c.auto_topup) {
      card.style.borderColor = "";
      t.innerHTML = '<b class="ok">Auto top-up: ON</b> <span class="muted">(Vast.ai charges your card when the balance gets low.)</span>' + left;
    } else {
      const urgent = c.hours_left !== null && c.hours_left < 3;
      card.style.borderColor = "var(--bad)";
      t.innerHTML = '<b class="bad" style="font-size:16px">Auto top-up: OFF</b><br>' +
        (urgent ? '<b class="bad">Your balance runs out soon.</b> ' : "") +
        "When your balance reaches zero, Vast.ai <b>stops your instances</b>, also in the middle of a generation. " +
        (c.card_saved ? "After a short grace period your saved card is charged for any negative balance."
                      : "After a short grace period, <b>instances and their data are deleted</b>, because no card is saved.") +
        left + (c.alert_on ? ' <span class="muted">Your low-balance e-mail alert is set at $' + esc(c.alert_at) + ".</span>" : "");
    }
    balanceCheck(c, state.balance_alert);
  } catch (e) { /* costs are a convenience; never block the screen */ }
}
// Balance pop-up: once when the balance would last less than the chosen hours (again after it recovered).
function balanceCheck(c, ba) {
  if (!c || !ba || !ba.enabled || c.hours_left === null || c.hours_left === undefined) return;
  let shown = false;
  try { shown = sessionStorage.getItem("smacle-balance-alert") === "1"; } catch (e) {}
  if (c.hours_left >= ba.hours) { try { sessionStorage.removeItem("smacle-balance-alert"); } catch (e) {} return; }
  if (shown || document.getElementById("balance-pop")) return;
  try { sessionStorage.setItem("smacle-balance-alert", "1"); } catch (e) {}
  const d = document.createElement("div");
  d.id = "balance-pop";
  d.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.55); z-index:20; display:flex; align-items:center; justify-content:center";
  d.innerHTML = '<div style="background:var(--card); color:var(--ink); border:2px solid var(--bad); border-radius:12px; padding:20px 24px; max-width:460px">' +
    '<h2 style="margin:0 0 8px; color:var(--bad)">Your balance is running low</h2>' +
    "<p>At the current rate ($" + c.rate.toFixed(3) + "/hour) your balance of <b>$" + c.balance.toFixed(2) + "</b> lasts about <b>" + c.hours_left + " hours</b>.</p>" +
    (c.auto_topup ? "<p>Auto top-up is on, so Vast.ai will charge your card.</p>"
                  : "<p><b>Auto top-up is OFF.</b> When the balance reaches zero, Vast.ai stops your instances, also in the middle of a generation.</p>") +
    '<p class="muted">Top up on the Vast.ai website (Billing). You can change or switch off this warning at the bottom of SMACLE Generate.</p>' +
    '<div style="text-align:right"><button class="primary" onclick="document.getElementById(\'balance-pop\').remove()">OK</button></div></div>';
  document.body.appendChild(d);
}
// ---- First start: the disclaimer, once per installation ----
function showDisclaimer() {
  if (document.getElementById("disclaimer-pop")) return;
  const d = document.createElement("div");
  d.id = "disclaimer-pop";
  d.style.cssText = "position:fixed; inset:0; background:rgba(0,0,0,.65); z-index:30; display:flex; align-items:center; justify-content:center";
  d.innerHTML = '<div class="card" style="max-width:560px; margin:0; border:2px solid var(--warn)">' +
    '<h2 style="font-size:18px">Before you start</h2>' +
    '<h3 style="font-size:15px; margin:12px 0 4px">Disclaimer</h3>' +
    "<p>SMACLE is provided <b>\"as is\"</b>, without warranty of any kind.</p>" +
    "<p>You, the end user, are <b>solely responsible</b> for your actions, your input and your output, including " +
    "<b>all costs on your Vast.ai account</b> and anything you generate. The authors accept no liability of any kind.</p>" +
    "<p>Your use of Vast.ai is governed by Vast.ai's own terms of service. SMACLE is an independent tool and is not " +
    "affiliated with or endorsed by Vast.ai.</p>" +
    "<p>SMACLE is not an official Stability Matrix product; it is its own program, to be used by itself as a simple text-to-image tool (SMACLE Generate), and built so that Stability Matrix's Inference can use it through a package of its own, which does not exist yet.</p>" +
    '<p class="muted">This disclaimer also stays at the bottom of every SMACLE screen.</p>' +
    '<div style="margin:14px 0; padding:10px 12px; border:2px solid var(--warn); border-radius:8px">' +
    '<h2 style="font-size:16px; margin:0 0 6px; color:var(--warn)">&#9888; LIVE PREVIEW: IMAGES THAT CHANGE</h2>' +
    "<p style=\"margin:0\">While an image is made, SMACLE Generate shows a <b>live preview that keeps changing</b>. " +
    "If fast-changing or flashing images bother you, set <b>Live preview</b> under the image to <b>off</b>. " +
    "It is calm by default, and off when your system is set to reduce animations.</p></div>" +
    '<h3 style="font-size:15px; margin:12px 0 4px">Where your images go</h3>' +
    '<p style="margin:0 0 6px">Your images are saved on this PC, in this folder. You can change it later in SMACLE Generate, ' +
    'under <b>Where your images go</b>.</p>' +
    '<input id="first-folder" spellcheck="false" style="width:100%" title="A full folder path on this PC">' +
    '<p class="muted">You see this window once per installation. SMACLE is free; if you like it, you can support ' +
    'its author on <a href="https://ko-fi.com/thetekknician" target="_blank" rel="noopener">Ko-fi &#8599;</a>. ' +
    'New to Vast.ai? If you sign up through <a href="https://cloud.vast.ai/?ref_id=668527" target="_blank" rel="noopener">this ' +
    'link &#8599;</a>, Vast.ai gives the author 3% of what you spend there as credit (optional).</p>' +
    '<div style="text-align:right"><button class="primary" id="disclaimer-ok">I understand and accept</button></div></div>';
  document.body.appendChild(d);
  const folder = document.getElementById("first-folder");
  folder.value = state.outputs_folder || "";
  document.getElementById("disclaimer-ok").onclick = async () => {
    const chosen = folder.value.trim();
    if (chosen && chosen !== state.outputs_folder) {
      try { await act("outputs-folder", { folder: chosen }); } catch (e) { return; }   // a folder SMACLE cannot use: say so, stay open
    }
    try { await act("accept-disclaimer"); } catch (e) { return; }
    d.remove(); state.disclaimer_accepted = true;
  };
}
// ---- Attention choice ----
let attnHave = null;
function renderAttention() {
  const el = document.getElementById("attn");
  if (document.activeElement === el) return;
  const a = state.attentions;
  el.innerHTML = Object.keys(a).map(k => '<option value="' + k + '">' + esc(a[k][0]) +
    (attnHave && a[k][2] ? (attnHave[k] ? " (installed)" : " (not installed)") : "") + "</option>").join("");
  el.value = state.attention;
  let info = esc(a[state.attention][1]);
  if (attnHave && !attnHave[state.attention])
    info += ' <span class="warn">Not installed on this instance: ComfyUI would start with its default.</span>' +
            (state.attention === "sage" ? ' <button onclick="installSage()">Install SageAttention 1.0.6</button>' : "");
  document.getElementById("attn-info").innerHTML = info;
}
async function saveAttention() {
  try { await act("attention", { choice: document.getElementById("attn").value }); } catch (e) {}
  document.getElementById("attn").blur(); refresh();
}
async function checkAttention() {
  say("Looking at the instance…", "ok");
  try { attnHave = await act("attention-check"); } catch (e) { return; }
  renderAttention();
}
async function installSage() {
  say("Installing SageAttention on the instance… (up to a minute)", "ok");
  try { await act("install-sage"); attnHave = await act("attention-check"); } catch (e) {}
  renderAttention();
}
// ---- Models card ----
let mState = null, mChecked = false, mTimer = null, mShowAll = false, mOpenedOnce = false;
let mSort = "status"; try { mSort = localStorage.getItem("smacle-model-sort") || "status"; } catch (e) {}
function mSortSet(v) { mSort = v; try { localStorage.setItem("smacle-model-sort", v); } catch (e) {} loadModels(); }
let mFilter = "all"; try { mFilter = localStorage.getItem("smacle-model-filter") || "all"; } catch (e) {}
const mSeenAsked = new Set();
let mSetChosen = "", mSetKey = "";
function renderSets(s) {
  const sets = (s && s.sets) || [], sel = document.getElementById("m-set");
  if (!sets.some(x => x.name === mSetChosen)) mSetChosen = ((sets.find(x => x.standard) || sets[0]) || {}).name || "";
  const key = JSON.stringify(sets);                      // rebuilt only when something changed (keeps an open list open)
  if (key !== mSetKey) {
    mSetKey = key;
    sel.innerHTML = sets.length ? sets.map(x => '<option value="' + esc(x.name) + '">' + esc(x.name) + " (" + x.count +
      " model" + (x.count === 1 ? "" : "s") + (x.standard ? ", default" : "") + ")</option>").join("")
      : '<option value="">no sets yet</option>';
  }
  sel.value = mSetChosen;
  const cur = sets.find(x => x.name === mSetChosen);
  document.getElementById("m-set-std").checked = !!(cur && cur.standard);
  const std = sets.find(x => x.standard);                // only one set at a time: say which one has it now
  document.getElementById("m-set-std-now").textContent = std && cur && !cur.standard ? ' (now "' + shortText(std.name, 16) + '")' : "";
  for (const id of ["m-set", "m-set-tick", "m-set-change", "m-set-std", "m-set-del"]) document.getElementById(id).disabled = !cur;
  document.getElementById("m-sets-row").style.display = mEdit ? "none" : "";
  document.getElementById("m-set-edit").style.display = mEdit ? "" : "none";
  if (mEdit) mEditText();
}
// Changing a set (0.76.1): the tick boxes then show the set, also for models on the instance; the download ticks
// stay as they are. Kept in this page only until Save or Cancel.
let mEdit = null;
function mEditStart() {
  const cur = ((mState && mState.sets) || []).find(x => x.name === mSetChosen);
  if (!cur) return;
  mEdit = { name: cur.name, ids: new Set(cur.ids), first: new Set(cur.ids) };
  loadModels();
}
function mEditToggle(id, on) { if (!mEdit) return; if (on) mEdit.ids.add(id); else mEdit.ids.delete(id); mEditText(); }
function mEditText() {
  document.getElementById("m-set-edit-text").innerHTML = "Changing the set <b>" + esc(mEdit.name) + "</b>: tick the models " +
    "that belong in it, also the ones on the instance (" + mEdit.ids.size + " now). Your download ticks stay as they are.";
}
function mEditSave(asNew) {
  const name = asNew ? document.getElementById("m-set-edit-name").value.trim().replace(/\s+/g, " ") : mEdit.name;
  act("models-set-save", { name, ids: [...mEdit.ids] }).then(() => { mSetChosen = name; mEditStop(); }).catch(() => {});
}
function mEditStop() { mEdit = null; document.getElementById("m-set-edit-name").value = ""; loadModels(); }
function mSelectAll(on) {
  // with a search on (0.79.0), a From filter (0.83.0) or a Type filter (1.1.0), Select all and Deselect all work on the models shown
  const words = mWords(), all = ((mState && mState.models) || []).filter(m => mFound(m, words));
  if (mEdit) {
    if (!mNarrowed()) mEdit.ids = new Set(on ? all.map(m => m.id) : []);
    else all.forEach(m => on ? mEdit.ids.add(m.id) : mEdit.ids.delete(m.id));
    loadModels(); return;
  }
  // with Show: all, also the models on the instance (their boxes can be ticked there); nothing is downloaded twice
  act("models-select-all", on ? { selected: true, ids: all
    .filter(m => mFilter === "all" || (m.status !== "present" && m.status !== "done")).map(m => m.id) }
    : mNarrowed() ? { selected: false, ids: all.map(m => m.id) } : { selected: false }).then(loadModels);
}
// A search over the list (0.79.0, the author: with 2000 models you want to find one quickly). Every word must occur in
// the name, the file name, the base model or the type; not remembered, so the list is whole again after a reload.
let mSearch = "", mSearchT = null;
function mSearchSet(v) { mSearch = v; clearTimeout(mSearchT); mSearchT = setTimeout(loadModels, 200); }
function mWords() { return mSearch.toLowerCase().split(/\s+/).filter(Boolean); }
// The From filter (0.83.0, the author): only the models from one site. Not remembered, like the search.
let mFrom = "all";
const M_FROM = { civitai: "Civitai", hf: "Hugging Face", web: "other links" };
function mFromSet(v) { mFrom = v; loadModels(); }
function mFromOk(m) { return mFrom === "all" || (mFrom === "web" ? m.source !== "civitai" && m.source !== "hf" : m.source === mFrom); }
// The Type filter (1.1.0, the author): only the types that are in the list, named as in each row. Not remembered either.
let mType = "all", mTypeKey = "";
function mTypeSet(v) { mType = v; loadModels(); }
function mTypeOk(m) { return mType === "all" || m.category === mType; }
function mTypeList(s) {
  const has = new Set(s.models.map(m => m.category)), sel = document.getElementById("m-type");
  const types = s.categories.filter(c => has.has(c)).concat([...has].filter(c => c && !s.categories.includes(c)));
  if (!has.has(mType)) mType = "all";                    // the last model of that type is gone: the whole list again
  const key = JSON.stringify(types);                     // rebuilt only when something changed (keeps an open list open)
  if (key !== mTypeKey) {
    mTypeKey = key;
    sel.innerHTML = '<option value="all">all types</option>' + types.map(c => '<option value="' + esc(c) + '">' + esc(c) + "</option>").join("");
  }
  sel.value = mType;
}
function mNarrowed() { return mWords().length > 0 || mFrom !== "all" || mType !== "all"; }
function mFound(m, words) {
  if (!mFromOk(m)) return false;
  if (!mTypeOk(m)) return false;
  if (!words.length) return true;
  const text = [m.name, m.filename, m.base, m.category, mSource(m)].filter(Boolean).join(" ").toLowerCase();
  return words.every(w => text.includes(w));
}
function mSetSave() {
  const box = document.getElementById("m-set-name"), name = box.value.trim().replace(/\s+/g, " ");
  act("models-set-save", { name }).then(() => { box.value = ""; mSetChosen = name; loadModels(); }).catch(() => {});
}
// Where a model comes from, as a small label under its size (0.82.3): the site, or the host of any other link
// (shortened; whole when full is true).
function mSource(m, full) {
  if (m.source === "civitai") return "Civitai";
  if (m.source === "hf") return "Hugging Face";
  try { const host = new URL(m.url).hostname.replace(/^www\./, ""); return full ? host : shortText(host, 13); } catch (e) { return ""; }
}
// Long names in the model list (0.76.5): cut at a word where possible; a file name keeps its start and its end.
function shortText(t, max) {
  t = String(t || "");
  if (t.length <= max) return t;
  const cut = t.slice(0, max - 1), sp = cut.lastIndexOf(" ");
  return (sp > max * 0.6 ? cut.slice(0, sp) : cut).replace(/[\s\-|,(\[]+$/, "") + "\u2026";
}
function shortFile(f, max) {
  f = String(f || "");
  if (f.length <= max) return f;
  const tail = Math.floor((max - 1) * 0.45);
  return f.slice(0, max - 1 - tail) + "\u2026" + f.slice(-tail);
}
function mFilterSet(v) { mFilter = v; try { localStorage.setItem("smacle-model-filter", v); } catch (e) {} loadModels(); }
const mHere = m => m.status === "present" || m.status === "done";     // on the instance
function gbs(b) { return b ? (b >= 1073741824 / 2 ? (b / 1073741824).toFixed(2) + " GB" : b >= 1048576 ? Math.round(b / 1048576) + " MB" : Math.max(1, Math.round(b / 1024)) + " KB") : "size unknown"; }
async function loadModels() {
  try { mState = await get("/api/models"); } catch (e) { return; }
  const s = mState;
  // a new instance: show what still has to go there (once; the choice can be changed back as always)
  if (s.first_look && !mSeenAsked.has(s.instance)) {   // once per instance on this page, also if it fails
    mSeenAsked.add(s.instance);
    act("models-seen", { instance: s.instance }).catch(() => {})
      .then(() => { if (mFilter !== "off") mFilterSet("off"); else loadModels(); });
    return;
  }
  renderSets(s);
  mTypeList(s);
  document.getElementById("tok-civitai").innerHTML = s.tokens.civitai ? '<span class="ok">set</span>' : '<span class="muted">not set</span>';
  document.getElementById("tok-hf").innerHTML = s.tokens.hf ? '<span class="ok">set</span>' : '<span class="muted">not set</span>';
  const el = document.getElementById("m-list");
  // the list is folded in by default; it opens by itself while something is downloading or failed
  const onInst = s.models.filter(m => m.status === "present" || m.status === "done").length;
  const busy = s.models.some(m => ["downloading", "queued", "failed"].includes(m.status));
  document.getElementById("m-summary").innerHTML = "<span>Your model list: <b>" + s.models.length + "</b> model" +
    (s.models.length === 1 ? "" : "s") + (onInst ? ", " + onInst + " on the instance" : "") +
    (busy ? ' <span class="warn">&middot; downloads running</span>' : "") + '</span><span class="hint">(click to open)</span>';
  if ((busy || mShowAll) && !mOpenedOnce) { document.getElementById("m-details").open = true; mOpenedOnce = true; }
  if (!busy && !mShowAll) mOpenedOnce = false;
  if (!s.models.length) { el.className = "muted"; el.textContent = "Your list is empty."; }
  else {
    el.className = "";
    // At most 10 rows: models on the instance, ticked or busy first; the rest behind "Show all".
    const rank = m => (["downloading", "queued", "failed"].includes(m.status) ? 0 : m.status === "present" || m.status === "done" ? 1 : m.selected ? 2 : 3);
    const typ = m => { const i = s.categories.indexOf(m.category); return i < 0 ? 999 : i; };
    const big = (a, b) => (b.size || 0) - (a.size || 0);
    const how = { status: (a, b) => rank(a) - rank(b), size: big, type: (a, b) => typ(a) - typ(b),
                  typesize: (a, b) => typ(a) - typ(b) || big(a, b) }[mSort] || ((a, b) => rank(a) - rank(b));
    // while a set is changed (0.76.6): the whole list, the set's models first (as they were when changing began, so
    // nothing jumps while you click); the Show filter waits until Save or Cancel
    const view = mEdit ? "all" : mFilter;
    const words = mWords(), from = (mType !== "all" ? " of type " + esc(mType) : "") + (mFrom !== "all" ? " from " + M_FROM[mFrom] : ""),
          found = from + (words.length ? " matching \u201c" + esc(mSearch.trim()) + "\u201d" : "");
    const ordered = s.models.map((m, i) => [m, i]).sort((a, b) =>
        (mEdit ? mEdit.first.has(b[0].id) - mEdit.first.has(a[0].id) : 0) || how(a[0], b[0]) || a[1] - b[1]).map(x => x[0])
      .filter(m => view === "all" || (view === "on") === mHere(m))
      .filter(m => mFound(m, words));
    document.getElementById("m-sort").value = mSort;
    document.getElementById("m-filter").value = view;
    document.getElementById("m-filter").disabled = !!mEdit;
    // folded in: the first 10, and every ticked model after them too (0.77.3, "show fewer, but include selected")
    const ticked = m => mEdit ? mEdit.ids.has(m.id) : !!m.selected;
    const shown = mShowAll ? ordered : ordered.filter((m, i) => i < 10 || ticked(m));
    const extra = shown.length - Math.min(10, ordered.length);
    el.innerHTML = shown.map(m => {
      const pct = m.size ? Math.min(100, Math.round(100 * m.done / m.size)) : 0;
      const st = m.status === "present" ? '<span class="ok">on instance</span>'
        : m.stopping && (m.status === "downloading" || m.status === "queued") ? '<span class="muted">stopping…</span>'
        : m.checking ? '<span class="muted" title="Comparing the file on the instance with Civitai\'s fingerprint">checking the file…</span>'
        : m.status === "downloading" ? '<span class="warn" style="white-space:nowrap">' + (m.size ? pct + "%" : gbs(m.done)) +
            (m.speed ? " &middot; " + (m.speed / 1048576).toFixed(1) + " MB/s" : "") + "</span>"
        : m.status === "queued" ? '<span class="muted">' + (m.retry_in != null ? "no answer, again in " + m.retry_in + " s"
            : m.starting != null ? "starting on the instance… " + m.starting + " s" : "waiting") + '</span>'
        : m.status === "failed" ? '<span class="bad" title="' + esc(m.error || "") + '">failed</span>'
        : m.status === "done" ? '<span class="ok">on instance</span>' : '<span class="muted">not on instance</span>';
      // a grid, so every column has a fixed place and nothing wraps onto its own line
      return '<div style="display:grid; grid-template-columns:26px minmax(0,1fr) 86px 122px 105px 150px 34px; gap:5px; align-items:center; border-top:1px solid var(--line); padding:6px 0">' +
        (mEdit ? '<input type="checkbox" ' + (mEdit.ids.has(m.id) ? "checked" : "") + ' title="Part of the set you are changing" onchange="mEditToggle(\'' + m.id + '\', this.checked)">'
          : mHere(m) && mFilter !== "all" ? '<input type="checkbox" disabled' + (m.selected ? " checked" : "") + ' title="Already on the instance: nothing to download. ' +
            'A grey tick: it is in your selection for a next instance. To tick it or not: Show all, or Change this set.">'
          : '<input type="checkbox" ' + (m.selected ? "checked" : "") + (mHere(m) ? ' title="Already on the instance. A tick keeps it in your selection for a next instance; it is not downloaded twice."' : "") + ' onchange="act(\'models-update\',{id:\'' + m.id + '\',selected:this.checked}).then(loadModels)">') +
        // long names: at most 60 characters on at most two lines, the file name shortened in the middle (0.76.5)
        '<span style="min-width:0">' + (m.page ? '<a href="' + esc(m.page) + '" target="_blank" title="' + esc(m.name) + ' (open the model page)"><span class="m-name"><b>' + esc(shortText(m.name, 60)) + '</b> &#8599;</span></a>'
          : '<span class="m-name" title="' + esc(m.name) + '"><b>' + esc(shortText(m.name, 60)) + '</b></span>') +
          '<span class="muted m-file" title="' + esc(m.filename) + '">' + esc(shortFile(m.filename, 32)) + "</span></span>" +
        // the size in a column of its own (0.73.1, the author: it has to stand out more)
        // under it, where the model comes from (0.82.3; there, so the file name keeps its full width)
        '<span style="text-align:right; white-space:nowrap"><span title="File size" style="font-weight:600; font-variant-numeric:tabular-nums">' +
          (m.size ? gbs(m.size) : '<span class="muted">?</span>') + "</span>" +
          (mSource(m) ? '<br><span class="m-src" title="Downloaded from ' + esc(mSource(m, true)) + '">' + esc(mSource(m)) + "</span>" : "") + "</span>" +
        '<select style="width:100%" onchange="act(\'models-update\',{id:\'' + m.id + '\',category:this.value}).then(loadModels)">' +
          s.categories.map(c => '<option' + (c === m.category ? " selected" : "") + ">" + c + "</option>").join("") + "</select>" +
        '<span style="font-size:13px">' + st + "</span>" +
        '<span style="text-align:right">' + (m.status === "present" || m.status === "done"
          ? '<button style="white-space:nowrap" title="Delete this file from the instance" onclick="delRemote(\'' + m.id + '\')">Delete on instance</button>'
          : (m.status === "downloading" || m.status === "queued") && !m.stopping && !m.checking
          ? '<button onclick="act(\'models-cancel\',{id:\'' + m.id + '\'}).then(loadModels)">Cancel</button>' : "") + "</span>" +
        '<button title="Remove from your list" onclick="removeModel(\'' + m.id + '\')">&times;</button>' +
        (m.update ? '<div style="grid-column:1/-1; font-size:13px"><span class="warn">Newer version on Civitai: <b>' + esc(m.update.name) + "</b>" +
          (m.update.base ? " for " + esc(m.update.base) : "") + "</span> " +
          (m.update.base && m.base && m.update.base.toLowerCase() !== m.base.toLowerCase()
            ? '<b class="pill warn" style="border-color:var(--warn)">&#9888; another base model: yours is for ' + esc(m.base) + "</b> " : "") +
          '<span style="display:inline-block"><button onclick="act(\'models-take-update\',{id:\'' + m.id + '\'}).then(loadModels)" title="The new version is added to your list; the old one stays in it">Add newer version</button> ' +
          (m.status === "downloading" || m.status === "queued"
            ? '<button disabled title="This model is being downloaded or waiting for it">Replace</button>'
            : '<button onclick="mReplaceLook(\'' + m.id + '\')" title="The new version takes the old one\'s place in your list. You see what changes first.">Replace</button>') +
          ' <button onclick="mSkip(\'' + m.id + '\')" title="Hides this one version for this model, for example a Turbo you do not want. A later new version still shows, and you can show it again.">Skip this version</button>' + mSkipAllButton(m) + '</span></div>' : "") +
        ((m.skipped || []).length ? '<div class="muted" style="grid-column:1/-1">Skipped: ' + mSkippedText(m.skipped) +
          ' - <button style="font-size:12px; padding:1px 8px" onclick="mShowAgain(\'' + m.id + '\')" title="Forgets what you skipped for this model, and asks Civitai again">Show again</button></div>' : "") +
        ((m.replaces || []).length ? '<div class="muted" style="grid-column:1/-1">Once this file is completely on an instance, SMACLE deletes the old file <b>' +
          m.replaces.map(r => esc(r.filename)).join("</b> and <b>") + '</b> there. <button onclick="act(\'models-replace-keep\',{id:\'' + m.id +
          '\'}).then(loadModels)">Keep the old file</button></div>' : "") +
        (m.status === "failed" && m.error ? '<div class="bad" style="grid-column:1/-1; font-size:13px">' + esc(m.error) + "</div>" : "") +
        (m.note && !m.stopping ? '<div class="warn" style="grid-column:1/-1; font-size:13px">' + esc(m.note) + "</div>" : "") +
        (m.alts && m.alts.length ? '<div class="row" style="grid-column:1/-1; font-size:13px; margin:4px 0 0">' +
          '<select id="alt-' + m.id + '" class="grow">' + m.alts.map(a => '<option value="' + a.version_id + '">' + esc(a.name) +
            (a.base ? " (" + esc(a.base) + ")" : "") + (a.base && a.base === m.base ? " - same base model" : "") + "</option>").join("") + "</select>" +
          '<button onclick="act(\'models-take-alt\',{id:\'' + m.id + '\',version:document.getElementById(\'alt-' + m.id + '\').value}).then(loadModels)">Use this version instead</button></div>' : "") +
        "</div>";
    }).join("") +
    (!ordered.length ? '<div class="muted" style="padding:6px 0">' +
        (mNarrowed() ? "No model" + (view === "on" ? " on the instance" : view === "off" ? " that is not on the instance" : " in your list") +
          from + (words.length ? " matches \u201c" + esc(mSearch.trim()) + "\u201d" : "") + "."
        : view === "on" ? "None of your models is on the instance." : "All your models are on the instance.") + "</div>" : "") +
    (ordered.length > 10
      ? '<div class="row" style="border-top:1px solid var(--line); padding-top:8px; margin:0"><span class="muted grow">' +
        (mShowAll ? "Showing all " + ordered.length + " models" + found + "." : "Showing the first 10 of " + ordered.length + " models" + found +
          (extra ? ", and the " + extra + " ticked further down." : ".")) +
        "</span>" +
        '<button onclick="mShowAll=!mShowAll; loadModels()">' + (mShowAll ? "Show fewer" : "Show all " + ordered.length) + "</button></div>"
      : ordered.length && mNarrowed() ? '<div class="muted" style="border-top:1px solid var(--line); padding-top:8px">' +
        ordered.length + (ordered.length === 1 ? " model" : " models") + found + ".</div>" : "");
  }
  const sel = s.models.filter(m => m.selected && m.status !== "present" && m.status !== "done");
  const total = sel.reduce((a, m) => a + (m.size || 0), 0);
  let sum = sel.length ? sel.length + " selected to download: <b>" + gbs(total) + "</b>" : "Tick models to download them.";
  if (s.free !== null && s.free !== undefined) {
    sum += " &middot; free on the instance: " + gbs(s.free);
    if (total > s.free) sum += ' <b class="bad">(not enough room)</b>';
    else if (sel.length) sum += " &middot; left after the download: <b>" + gbs(s.free - total) + "</b>";
  }
  if (sel.length && s.storage_cost) sum += " &middot; storage about $" + (total / 1073741824 * s.storage_cost).toFixed(2) + "/month while the instance exists";
  if (sel.length && s.down_cost) sum += " &middot; download traffic about $" + (total / 1073741824 * s.down_cost).toFixed(2);
  if (!s.instance) sum += ' &middot; <span class="warn">no running instance to download to</span>';
  if (s.models.some(m => m.status === "downloading"))
    sum += ' &middot; <span class="muted">progress and speed are updated every ' + s.poll + ' seconds (each look is a ' +
           'separate connection to the instance)</span>';
  document.getElementById("m-sum").innerHTML = sum;
  document.getElementById("m-go").disabled = !sel.length || !s.instance;
  if (s.instance && !mChecked) { mChecked = true; act("models-check").then(loadModels).catch(() => {}); }
  clearTimeout(mTimer);
  if (s.busy) mTimer = setTimeout(loadModels, 3000);
}
async function addModel() {
  const box = document.getElementById("m-link");
  say("Looking it up…", "ok");
  try {
    await act("models-add", { link: box.value }); box.value = "";
    // the new model is always in sight (the author, 22 November 2026): no search, Show back to all
    mSearch = ""; document.getElementById("m-search").value = "";
    mFrom = "all"; document.getElementById("m-from").value = "all"; mType = "all";
    if (mFilter !== "all") { mFilterSet("all"); return; }
  } catch (e) {}
  loadModels();
}
async function downloadModels() {
  const s = mState;
  const sel = s.models.filter(m => m.selected && m.status !== "present" && m.status !== "done");
  const total = sel.reduce((a, m) => a + (m.size || 0), 0);
  let text = "Download " + sel.length + " model(s), " + gbs(total) + ", to instance " + s.instance + "?\n\n" +
    "They take up paid storage for as long as the instance exists" +
    (s.storage_cost ? " (about $" + (total / 1073741824 * s.storage_cost).toFixed(2) + " per month)" : "") + ".";
  if (s.down_cost) text += "\nDownload traffic: about $" + (total / 1073741824 * s.down_cost).toFixed(2) + ".";
  if (s.free !== null && total > s.free) text += "\n\nWARNING: only " + gbs(s.free) + " is free on the instance.";
  else if (s.free !== null && s.free !== undefined) text += "\nFree on the instance afterwards: about " + gbs(s.free - total) + ".";
  if (!confirm(text)) return;
  await act("models-download", { ids: sel.map(m => m.id) });
  loadModels();
}
async function removeModel(id) {
  const m = (mState.models || []).find(x => x.id === id);
  try { await act("models-remove", { id }); } catch (e) { return; }
  const u = document.getElementById("m-undo");
  u.innerHTML = "Removed <b>" + esc(m ? m.name || m.filename : "a model") + "</b> from your list. " +
    '<button onclick="undoRemove()">Undo</button>';
  u.style.display = "block";
  loadModels();
}
async function undoRemove() {
  document.getElementById("m-undo").style.display = "none";
  try { await act("models-undo-remove"); } catch (e) {}
  loadModels();
}
// The skipped versions of a row: more than four are shortened, with the whole list on hover.
function mSkippedText(skipped) {
  const names = skipped.map(v => esc(v.name));
  return names.length <= 4 ? names.join(", ")
    : '<span title="' + names.join(", ") + '">' + names.slice(0, 3).join(", ") + " and " + (names.length - 3) + " more</span>";
}
// Not there when only one version would be skipped. A notice kept from before the number existed has the plain words.
function mSkipAllButton(m) {
  const n = Number(m.update.pending || 0);
  return n === 1 ? "" : ' <button onclick="mSkipAll(\'' + m.id + '\')" title="Hides every newer version Civitai has for this model now. A later new version still shows, and you can show them again.">Skip all' +
    (n ? " (" + n + ")" : "") + "</button>";
}
// Skip this version (1.1.0), and the way back. SMACLE asks Civitai again, so what comes next shows at once.
async function mSkip(id, all) {
  const m = mState.models.find(x => x.id === id);
  if (!m || !m.update) return;
  say("Asking Civitai\u2026", "ok");
  try { await act(all ? "models-skip-all" : "models-skip-update", { id, version: m.update.version_id }); } catch (e) {}
  loadModels();
}
function mSkipAll(id) { return mSkip(id, true); }
async function mShowAgain(id) {
  say("Asking Civitai\u2026", "ok");
  try { await act("models-unskip", { id }); } catch (e) {}
  loadModels();
}
// Replace (1.1.0): first what you get, then your own click. The answer of the look is kept only while the dialog is open.
let mRep = null;
async function mReplaceLook(id) {
  say("Asking Civitai\u2026", "ok");
  let r;
  try { r = await act("models-replace-look", { id }); } catch (e) { return; }
  document.getElementById("msg").style.display = "none";
  mRep = r;
  const row = (what, a, b) => "<tr><th>" + what + "</th><td>" + a + "</td><td>" + b + "</td></tr>";
  const caution = t => '<div class="m-caution">&#9888; ' + t + "</div>";
  const d = document.getElementById("m-rep");
  d.innerHTML = '<h2 id="m-rep-title">Replace with the newer version?</h2>' +
    "<table>" + row("", "<b>Now</b>", "<b>New</b>") +
    row("Version", esc(r.old.name), esc(r.new.name) + (r.new.page ? ' <a href="' + esc(r.new.page) + '" target="_blank" rel="noopener">model page &#8599;</a>' : "")) +
    row("File", esc(r.old.file), esc(r.new.file)) + row("Size", gbs(r.old.size), gbs(r.new.size)) +
    row("Base model", esc(r.old.base || "not known"), esc(r.new.base || "not known")) + "</table>" +
    (r.other_base ? caution("<b>Another base model:</b> the new version is for " + esc(r.new.base) + ", yours is for " + esc(r.old.base) +
      ". What you use with the old one (other models, prompts, settings) may not work with it.") : "") +
    (r.kind_warning ? caution(esc(r.kind_warning) + " Look at the model page first if you are not sure.") : "") +
    (r.early ? caution("This version is in Early Access on Civitai (paid downloads for now), so the download will probably be refused.") : "") +
    (r.civitai_file ? '<p class="muted">On Civitai the new file is called ' + esc(r.civitai_file) + ". That name is already in use, so SMACLE adds the version number.</p>" : "") +
    "<p>The new version takes the old one's place in your list" + (r.sets.length ? " and in your set" + (r.sets.length === 1 ? " " : "s ") +
      r.sets.map(n => "\u201c" + esc(n) + "\u201d").join(", ") : "") +
      ', and is ticked. <b>Nothing is downloaded now</b>: press "Download selected to instance" when you are ready.</p>' +
    '<label style="display:flex; gap:8px; align-items:flex-start"><input type="checkbox" id="m-rep-del"><span>Also delete the old file from the instance' +
      '<br><span class="muted">This happens once, on the instance where the new file arrives, and only after it is completely there. If the new file is ' +
      "already there, the old one is deleted at SMACLE's next look. If the download fails or you stop it, the old file stays. Without this tick the old file stays on the instance and takes up space.</span></span></label>" +
    (r.waiting.length ? '<p class="muted">Still to be deleted from an earlier Replace: ' + r.waiting.map(esc).join(", ") + ".</p>" : "") +
    '<div class="row" style="justify-content:flex-end; margin-top:14px"><button autofocus onclick="mReplaceClose()">Cancel</button>' +
    '<button class="primary" id="m-rep-go" onclick="mReplaceGo()">Replace</button></div>';
  d.showModal();
}
function mReplaceClose() { mRep = null; document.getElementById("m-rep").close(); }
async function mReplaceGo() {
  const r = mRep, delete_old = document.getElementById("m-rep-del").checked;
  if (!r) return;
  mReplaceClose();
  let done;
  try { done = await act("models-replace", { id: r.id, version: r.version, delete_old }); } catch (e) { loadModels(); return; }
  if (mEdit) for (const ids of [mEdit.ids, mEdit.first]) if (ids.delete(r.id)) ids.add(done.id);   // the set being changed keeps it
  say(done.text, "ok");
  await loadModels();
  if (mState && mState.instance) act("models-check").then(loadModels).catch(() => {});   // is the new file there already?
}
async function delRemote(id) {
  if (confirm("Delete this model file from the instance? It stays in your list, so you can download it again later."))
    { await act("models-delete-remote", { id }); loadModels(); }
}
async function saveTok(kind) {
  const box = document.getElementById("tok-" + kind + "-in");
  await act("save-token", { kind, value: box.value }); box.value = ""; loadModels();
}
function readImportFile(f) {
  if (!f) return;
  const r = new FileReader();
  r.onload = () => { document.getElementById("m-import").value = r.result; importModels(); };
  r.readAsText(f);
}
async function importModels() {
  const out = document.getElementById("m-import-result");
  out.innerHTML = '<span class="muted">Importing and looking up each model… this can take a few seconds per model.</span>';
  try {
    const msg = await act("models-import", { text: document.getElementById("m-import").value });
    out.innerHTML = '<span class="ok">' + esc(msg) + "</span>";
  } catch (e) { out.innerHTML = '<span class="bad">' + esc(e.message) + "</span>"; }
  mShowAll = true;                     // after an import, show the whole list
  loadModels();
}
loadModels();
setInterval(() => { if (!mState || !mState.busy) loadModels(); }, 30000);
refresh().then(costs);
setInterval(refresh, 15000);
setInterval(costs, 60000);
</script>
__KOBOLD__
</body>
</html>
"""
