// Build Buddy's web page, for phones and computers. All the rules are in Python (worker.js → phone.py): this file only draws and asks.
// Everything from a build is put on the page as text, never as HTML, because builds come from other people.
const $ = id => document.getElementById(id);
// A wide window (style.css has the same width): tabs on top, Problems and Numbers always at the side, and what you
// open is shown beside the list instead of over it.
const big = matchMedia("(min-width: 1000px)");
const touch = matchMedia("(pointer: coarse)").matches;
const DEVICE = touch ? "phone" : "computer", TAP = touch ? "Tap" : "Click";
const MARK = { error: "✗", warning: "!", info: "i" };

// ---------------------------------------------------------------- themes (themes.py; Dark is style.css's own)
const THEMES = {"Dark":{"about":"Build Buddy's own: charcoal with teal.","light":false,"vars":{"--bg":"#1b1c1e","--panel":"#26282b","--text":"#dcdde0","--dim":"#8c9099","--edge":"#373a3f","--on":"#454950","--error":"#ff5c8a","--warn":"#ffd166","--ok":"#7bd88f","--info":"#6fb3ff","--accent":"#6cc5bc","--on-accent":"#1b1c1e","--line-a":"#3f8ff0","--line-b":"#d9822b"}},"Ember":{"about":"Charcoal with orange, Build Buddy's first look.","light":false,"vars":{"--bg":"#1b1c1e","--panel":"#26282b","--text":"#dcdde0","--dim":"#8c9099","--edge":"#373a3f","--on":"#454950","--error":"#ff5c8a","--warn":"#ffd166","--ok":"#7bd88f","--info":"#6fb3ff","--accent":"#f2a541","--on-accent":"#1b1c1e","--line-a":"#3f8ff0","--line-b":"#d9822b"}},"Arcane":{"about":"Deep indigo with violet.","light":false,"vars":{"--bg":"#16172a","--panel":"#212342","--text":"#dcdcf0","--dim":"#a3a6c8","--edge":"#33365e","--on":"#44477a","--error":"#ff6b95","--warn":"#ffd166","--ok":"#7bd88f","--info":"#7fbcff","--accent":"#b197fc","--on-accent":"#16172a","--line-a":"#3f8ff0","--line-b":"#d9822b"}},"Moonlit steel":{"about":"Blue-grey steel with teal.","light":false,"vars":{"--bg":"#141b22","--panel":"#1e2833","--text":"#d8e2ea","--dim":"#99a8b6","--edge":"#2e3b49","--on":"#3d4d5e","--error":"#ff6b95","--warn":"#ffd166","--ok":"#7bd88f","--info":"#8fb8ff","--accent":"#4fc3c9","--on-accent":"#0e2a2c","--line-a":"#3f8ff0","--line-b":"#d9822b"}},"Woodland":{"about":"Forest green with brass.","light":false,"vars":{"--bg":"#151b17","--panel":"#1f2a22","--text":"#dde5dc","--dim":"#9dab9d","--edge":"#2f3d33","--on":"#3e5043","--error":"#ff6b95","--warn":"#ffd166","--ok":"#8fdf9a","--info":"#8fd0ff","--accent":"#d4bc6f","--on-accent":"#2a2410","--line-a":"#3f8ff0","--line-b":"#d9822b"}},"Parchment":{"about":"Light: cream page, ink text, wine red.","light":true,"vars":{"--bg":"#f3ead6","--panel":"#fffaf0","--text":"#2f251b","--dim":"#65574a","--edge":"#e6d9bd","--on":"#d6c6a3","--error":"#b3261e","--warn":"#805400","--ok":"#2c6e30","--info":"#1f5aa0","--accent":"#7a2e3a","--on-accent":"#fff6ee","--line-a":"#1f5aa0","--line-b":"#b8590a"}}};
const AUTO = "Match my phone";          // the saved name; shown with the device's own word
function applyTheme(pick) {
  const name = pick === AUTO ? (matchMedia("(prefers-color-scheme: light)").matches ? "Parchment" : "Dark") : pick;
  shownTheme = THEMES[name] ? name : "Dark";
  const t = THEMES[name] && name !== "Dark" ? THEMES[name] : null, root = document.documentElement.style;
  for (const k of Object.keys(THEMES.Dark.vars)) root.removeProperty(k);
  if (t) for (const [k, v] of Object.entries(t.vars)) root.setProperty(k, v);
  root.colorScheme = t && t.light ? "light" : "dark";
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = t ? t.vars["--bg"] : THEMES.Dark.vars["--bg"];
}
let shownTheme = "Dark";
const theme = () => localStorage.getItem("bb.theme") || "Dark";
applyTheme(theme());
matchMedia("(prefers-color-scheme: light)").addEventListener("change", () => { if (theme() === AUTO) { applyTheme(AUTO); recolour(); } });
function themePicker() {
  const list = [...Object.entries(THEMES).map(([n, t]) => [n, `${n}: ${t.about}`]), [AUTO, `Match my ${DEVICE}: Dark or Parchment, with your ${DEVICE}'s light or dark setting`]];
  return select("Theme", theme(), list, v => { localStorage.setItem("bb.theme", v); applyTheme(v); recolour(); });
}
/** The class rows' colours belong to a theme: draw them again. */
const recolour = () => { if (tab === "levels" && head.name != null) run(() => redraw()); };

function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "class") e.className = v;
    else if (k === "value") e.value = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...kids.flat(9).filter(x => x != null && x !== false && x !== ""));
  return e;
}

// ---------------------------------------------------------------- Python
/** Start a Python of its own: {ready, ask(name, ...args), stop()}. said(text) hears what it's busy with. */
function startPython(said) {
  const worker = new Worker("worker.js?v=2a5da4a74e69", { type: "module" });
  const waiting = new Map();
  let asked = 0;
  const ready = new Promise((ok, fail) => {
    worker.onerror = e => fail(new Error(e.message || "The page couldn't start Python."));
    worker.onmessage = ({ data }) => {
      if (data.step || data.say) said(data.step || data.say);
      else if (data.ready) ok();
      else if (data.failed) fail(new Error(data.failed));
      else {
        const [yes, no] = waiting.get(data.id);
        waiting.delete(data.id);
        "error" in data ? no(new Error(data.error)) : yes(data.result);
      }
    };
  });
  return { ready, stop() { worker.terminate(); for (const [yes] of waiting.values()) yes(null); },
    ask: (name, ...args) => new Promise((ok, fail) => {
      waiting.set(++asked, [ok, fail]);
      worker.postMessage({ id: asked, name, args });
    }) };
}
const { ready: python, ask } = startPython(text => { const s = $("step"); if (s) s.textContent = text; });

// What the screens showed last time, kept so they can be read while Python starts (about 5 seconds on a phone).
// Only for the same version of Build Buddy and the same build; every change throws it away first.
const VERSION = "2a5da4a74e69";
let views = null;
const read = (name, ...args) => views ? Promise.resolve(views[name]) : ask(name, ...args);
let viewJob;
function keepViews() {
  clearTimeout(viewJob);
  viewJob = setTimeout(() => run(async () => {
    const kept = {};
    for (const name of ["head", "problems", "next", "colours", ...Object.keys(TABS)]) kept[name] = await ask(name);
    try { localStorage.setItem("bb.views", JSON.stringify({ version: VERSION, id: current, views: kept })); } catch (e) { /* no room: it only starts slower */ }
  }), 1200);
}

// Taps run one after another, and a problem shows as a message instead of nothing happening.
let queue = Promise.resolve();
const run = job => (queue = queue.then(job).catch(e => toast(e.message)));
const edit = (name, ...args) => run(async () => {
  const message = await ask("do:" + name, ...args);
  await changed();
  if (message) toast(message, 7000);
});

let toastJob;
function toast(text, ms = 4000, button) {
  $("toast").replaceChildren(h("span", { class: "grow" }, text), button || "");
  $("toast").hidden = false;
  clearTimeout(toastJob);
  if (ms) toastJob = setTimeout(() => ($("toast").hidden = true), ms);
}

// ---------------------------------------------------------------- builds kept on this phone
const store = {
  list: () => JSON.parse(localStorage.getItem("bb.builds") || "{}"),
  keep(id, build, classes) {
    localStorage.setItem("bb.build." + id, JSON.stringify(build));
    localStorage.setItem("bb.builds", JSON.stringify({ ...this.list(), [id]: { name: build.name, classes, when: Date.now() } }));
    localStorage.setItem("bb.open", id);
  },
  get: id => JSON.parse(localStorage.getItem("bb.build." + id)),
  drop(id) {
    const all = this.list();
    delete all[id];
    localStorage.setItem("bb.builds", JSON.stringify(all));
    localStorage.removeItem("bb.build." + id);
  },
};
let current = null;             // the id the open build is kept under
let head = {};
const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

async function save() {
  clearTimeout(viewJob);
  localStorage.removeItem("bb.views");
  const build = await ask("dump");
  current ||= newId();
  keepViews();
  try { store.keep(current, build, head.classes); }
  catch (e) { toast("The space this page may use is full: this change isn't saved. Delete a build, or save this one as a file.", 0); }
}

async function changed() {
  await drawHead();
  await save();
  await redraw();
}

async function open(build, id = null, keep = true, top = true) {
  await ask("load", build);
  current = id;
  numberNewer = false;
  numberLevel = null;
  if (compared?.[0] === "set") compared = null;
  await drawHead();
  if (keep) await save();
  while (sheets.length) dropSheet();
  await redraw(top);
}

// ---------------------------------------------------------------- header and tabs
async function drawHead() {
  head = await read("head");
  $("name").textContent = head.name;
  $("classes").textContent = head.classes || "No classes yet";
  $("undo").disabled = !!views || !head.undo;
  $("redo").disabled = !!views || !head.redo;
  document.querySelector("#nav [data-tab=spells]").hidden = !head.casts;
  document.querySelector("#nav [data-tab=numbers]").hidden = big.matches;          // they're at the side
  if (tab === "spells" && !head.casts) tab = "character";
  if (tab === "numbers" && big.matches) tab = "levels";
  const p = $("problems");
  p.hidden = big.matches;
  p.className = "chip " + (head.errors ? "error" : head.warnings ? "warning" : "ok");
  p.textContent = head.errors || head.warnings ? [head.errors && head.errors + " ✗", head.warnings && head.warnings + " !"].filter(Boolean).join("  ") : "✓";
  p.setAttribute("aria-label", `Problems: ${head.errors} errors, ${head.warnings} warnings`);
}
const TABS = { character: ["Character", drawCharacter], levels: ["Levels", drawLevels], skills: ["Skills", drawSkills],
  spells: ["Spells", drawSpells], gear: ["Gear", drawGear], buffs: ["Buffs", drawBuffs], numbers: ["Numbers", drawNumbers] };
const shownTabs = () => Object.keys(TABS).filter(k => (k !== "spells" || head.casts) && (k !== "numbers" || !big.matches));      // Spells: casters only
let tab = "character";
for (const [key, [label]] of Object.entries(TABS))
  $("nav").append(h("button", { "data-tab": key, onclick: () => go(key) }, label));
const still = matchMedia("(prefers-reduced-motion: reduce)");
/** Move and fade the screen, and wait for it (never longer than it should take: a hidden page doesn't animate). */
async function slide(from, to, ms) {
  if (still.matches) return;
  const look = ([x, o]) => ({ transform: `translateX(${x}px)`, opacity: o });
  const a = $("main").animate([look(from), look(to)], { duration: ms, easing: "ease-out", fill: "forwards" });
  await Promise.race([a.finished.catch(() => {}), new Promise(r => setTimeout(r, ms + 100))]);
  a.cancel();
}
/** Show another tab. x: how far a swipe has already pulled the screen (0 for a tap on the tab). */
const go = (key, x = 0) => run(async () => {
  if (big.matches) {
    await closeAll();
    tab = key;
    return redraw(true);
  }
  const keys = shownTabs(), way = Math.sign(keys.indexOf(key) - keys.indexOf(tab)), wide = innerWidth;
  if (way && x) await slide([x, 1], [-way * wide, .3], 110);
  tab = key;
  letGo();
  $("main").style.opacity = way ? 0 : "";
  try { await redraw(true); } finally { $("main").style.opacity = ""; }
  if (way) await slide([way * (x ? wide * .6 : 40), .3], [0, 1], x ? 190 : 130);
});

// Swipe left or right for the next screen: it follows your finger, and the next tab lights up once letting go will
// switch. Not from the very edge, which is the phone's own Back, nor in a box you're typing in.
let drag = null;
function letGo() {
  drag = null;
  $("main").style.transform = "";
  for (const b of $("nav").children) b.classList.remove("next");
}
$("main").addEventListener("touchstart", e => {
  const t = e.touches[0], edge = 24, typing = e.target === document.activeElement && e.target.matches("input, textarea");
  if (drag?.on) letGo();
  drag = !big.matches && e.touches.length === 1 && t.clientX > edge && t.clientX < innerWidth - edge && !typing && !e.target.closest(".scroll")
    ? { x: t.clientX, y: t.clientY, at: Date.now(), on: false } : null;
}, { passive: true });
$("main").addEventListener("touchmove", e => {
  if (!drag) return;
  const x = e.touches[0].clientX - drag.x, y = e.touches[0].clientY - drag.y;
  if (!drag.on) {
    if (Math.abs(y) > 10 && Math.abs(y) >= Math.abs(x)) { drag = null; return; }      // scrolling
    if (Math.abs(x) < 12 || Math.abs(x) < 1.5 * Math.abs(y)) return;
    drag.on = true;
  }
  const keys = shownTabs();
  drag.next = keys[keys.indexOf(tab) + (x < 0 ? 1 : -1)];
  drag.dx = drag.next ? x : x * .2;                        // nothing further that way: it only gives a little
  drag.far = Math.abs(x) > innerWidth * .28 || (Math.abs(x) > 40 && Date.now() - drag.at < 250);
  $("main").style.transform = `translateX(${drag.dx}px)`;
  for (const b of $("nav").children) b.classList.toggle("next", drag.far && b.dataset.tab === drag.next);
}, { passive: true });
function lift(e) {
  const d = drag;
  if (!d?.on) { drag = null; return; }
  if (e.type === "touchend" && d.next && d.far) return void go(d.next, d.dx);
  letGo();
  slide([d.dx, 1], [0, 1], 150);
}
$("main").addEventListener("touchend", lift, { passive: true });
$("main").addEventListener("touchcancel", lift, { passive: true });

/** The box being used, so a redraw can go back to it, with what was typed in it meanwhile. */
const boxes = where => [...where.querySelectorAll("button, input, select, textarea, summary")];
let typed = null;
addEventListener("input", e => { typed = e.target; }, true);
addEventListener("change", e => { if (typed === e.target) typed = null; }, true);
function holdPlace(where) {
  const e = document.activeElement;
  if (!e || !where.contains(e)) return () => {};
  const label = e.getAttribute("aria-label"), at = boxes(where).indexOf(e), half = typed === e && /^(text|number)$/.test(e.type) ? e.value : null;
  return () => {
    const all = boxes(where), same = label ? all.find(x => x.getAttribute("aria-label") === label) : all[at]?.tagName === e.tagName ? all[at] : null;
    if (!same) return;
    same.focus({ preventScroll: true });
    if (half === null) { if (e.type === "number") same.select(); return; }
    same.value = half;                                                  // typing went on while Python was counting
    typed = same;
    same.addEventListener("blur", () => { if (typed === same) same.dispatchEvent(new Event("change", { bubbles: true })); }, { once: true });
  };
}
async function drawSide(fresh) {
  const side = $("side");
  side.hidden = !big.matches;
  if (side.hidden) return side.replaceChildren();
  const all = await read("problems"), key = "Problems", count = k => all.filter(x => x.kind === k).length;
  const said = [count("error") > 0 && h("span", { class: "error" }, `${count("error")} ✗ `), count("warning") > 0 && h("span", { class: "warning" }, `${count("warning")} !`)];
  const numbers = await drawNumbers();
  const y = fresh ? 0 : side.scrollTop, listed = side.querySelector(".problems")?.scrollTop || 0, resume = holdPlace(side);
  side.replaceChildren(h("details", { open: opened.has(key), ontoggle: remember(key) }, h("summary", {}, h("b", {}, key), h("span", {}, all.length ? said : h("span", { class: "ok" }, "✓ None"))),
    h("div", { class: "problems" }, problemList(all))), h("h2", {}, "Numbers"), ...numbers.flat(9).filter(Boolean));
  side.scrollTop = y;
  side.querySelector(".problems").scrollTop = listed;
  if (views) for (const e of side.querySelectorAll("button, input, select")) e.disabled = true;
  resume();
}

async function redraw(fresh) {
  document.body.dataset.tab = tab;
  for (const b of $("nav").children) b.dataset.tab === tab ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current");
  const y = fresh ? 0 : $("main").scrollTop;
  const got = (await TABS[tab][1]()).flat(9).filter(Boolean);
  const resume = fresh ? () => {} : holdPlace($("main"));
  if (drag?.on) letGo();                          // what the finger was on is gone
  $("main").replaceChildren(...got);
  if (views) {                                    // to look at only, until Python is ready
    $("main").prepend(h("p", { class: "starting small" }, h("i"), "Starting… you can look around already."));
    for (const e of $("main").querySelectorAll("button, input, select, textarea")) e.disabled = true;
  }
  $("main").scrollTop = y;
  resume();
  await drawSide(fresh);
  for (const s of sheets) if (s.live) await s.draw();
  markRow();
}
big.addEventListener("change", () => run(async () => {
  if (!head.name) return;                         // still starting
  await closeAll();
  await drawHead();
  await redraw(true);
}));

// ---------------------------------------------------------------- sheets: full screens on top, closed by Back
const sheets = [];
function dropSheet() { const s = sheets.pop(); s.box.remove(); s.closed?.(); markRow(); }
/** Light up the row in the list whose sheet is open beside it. */
function markRow() {
  const open = big.matches && sheets.map(s => s.row).filter(Boolean).at(-1);
  for (const e of $("main").querySelectorAll("[data-row]")) e.classList.toggle("on", e.dataset.row === open);
}
/** Close every sheet, and wait until they're gone. */
const closeAll = async () => { if (sheets.length) await new Promise(ok => { addEventListener("popstate", ok, { once: true }); history.go(-sheets.length); }); };
// On a wide window the list stays in reach: what's opened from there takes the place of what was open.
let fromPage = false;
addEventListener("click", e => { fromPage = big.matches && !!e.target.closest?.("#main, #side, header"); }, true);
addEventListener("keydown", e => {
  const writing = e.target.matches?.("input:not([type=checkbox]), textarea, select");
  if (e.key === "Escape" && sheets.length && !(writing && e.target.value && e.target.type === "search") && e.target.tagName !== "SELECT") { e.preventDefault(); back(); }
  else if (e.key === "Enter" && tab === "skills" && e.target.matches("#main input[type=number]")) {      // on to the next skill, as in a spreadsheet
    const all = [...$("main").querySelectorAll("input[type=number]")], next = all[all.indexOf(e.target) + (e.shiftKey ? -1 : 1)];
    e.preventDefault();
    if (next) { next.focus(); next.select(); } else e.target.blur();
  } else if ((e.ctrlKey || e.metaKey) && !e.altKey && !writing && /^[zy]$/i.test(e.key)) {
    e.preventDefault();
    $(e.key.toLowerCase() === "y" || e.shiftKey ? "redo" : "undo").click();
  }
});
// each history entry knows how many sheets it had, so going back several steps at once closes them all
addEventListener("popstate", e => { while (sheets.length > (e.state?.sheet || 0)) dropSheet(); });
const back = () => history.back();

/** Open a sheet. fill() gives {title, body, foot}; live sheets draw again after every change. */
async function sheet(fill, { live = true } = {}) {
  const body = h("div", { class: "body" }), title = h("h1"), foot = h("div", { class: "foot" });
  const shut = h("button", { class: "icon", "aria-label": "Back", onclick: back });
  const box = h("section", { class: "sheet", role: "dialog" },
    h("div", { class: "top" }, shut, title), body, foot);
  const s = { box, live, async draw(fresh) {
    const got = await fill(s);
    if (!got) return;
    const y = fresh ? 0 : body.scrollTop;
    title.textContent = got.title;
    box.setAttribute("aria-label", got.title);
    body.replaceChildren(...got.body.flat(9).filter(Boolean));
    foot.hidden = !got.foot;
    foot.replaceChildren(...(got.foot || []).filter(Boolean));
    body.scrollTop = y;
  } };
  await s.draw(true);
  if (fromPage) await closeAll();
  fromPage = false;
  shut.textContent = big.matches && !sheets.length ? "✕" : "‹";
  sheets.push(s);
  history.pushState({ sheet: sheets.length }, "");
  $("sheets").append(box);
  markRow();
  return s;
}

// ---------------------------------------------------------------- small pieces
const options = list => list.map(o => Array.isArray(o) ? o : [o, o]).map(([v, t]) => h("option", { value: v }, t || "—"));
function select(label, value, list, change, info = []) {
  const s = h("select", { onchange: () => change(s.value) }, options(list));
  s.value = value ?? "";
  return h("label", { class: "field" }, h("span", {}, label), s, info.map(x => h("small", { class: "dim" }, h("div", {}, x))));
}
const stepper = (value, name, change, low, high) => h("div", { class: "step" },
  h("button", { "aria-label": "Lower " + name, disabled: value <= low, onclick: () => change(value - 1) }, "−"), h("b", {}, String(value)),
  h("button", { "aria-label": "Raise " + name, disabled: value >= high, onclick: () => change(value + 1) }, "+"));
/** Two columns on a wide window, one after the other on a phone. */
const cols = (a, b) => h("div", { class: "cols" }, h("div", {}, a), h("div", {}, b));
const half = list => cols(list.slice(0, Math.ceil(list.length / 2)), list.slice(Math.ceil(list.length / 2)));
const problem = x => h("p", { class: x.kind + " small" }, `${MARK[x.kind]} ${x.text}`);

/** A search box over a list that asks Python for its rows as you type. */
function finder(rows, draw, hint, every) {
  const list = h("div"), q = h("input", { type: "search", placeholder: hint, "aria-label": hint, autocomplete: "off" });
  const all = every && h("input", { type: "checkbox" });
  let job, turn = 0;
  const go = async () => {
    const mine = ++turn;
    try {
      const got = await rows(q.value, !!all?.checked);
      if (mine === turn) list.replaceChildren(...(got.length ? got.map(draw) : [h("p", { class: "dim" }, "Nothing found.")]));
    } catch (e) { toast(e.message); }
  };
  q.addEventListener("input", () => { clearTimeout(job); job = setTimeout(go, 150); });
  all?.addEventListener("change", go);
  return { ready: go(), body: [q, all && h("label", { class: "tick" }, all, every), list] };
}

// ---------------------------------------------------------------- Character
async function drawCharacter() {
  const c = await read("character");
  const set = key => v => edit("set", key, v);
  const field = f => select(f.label, f.value, f.options, set(f.key), f.info);
  const name = h("input", { value: head.name, maxlength: 80, onchange: () => edit("set", "name", name.value) });
  const notes = h("textarea", { rows: 5, value: c.notes, onchange: () => edit("set", "notes", notes.value) });
  const [used, all] = c.points;
  return [await nextLine(), cols([h("label", { class: "field" }, h("span", {}, "Build name"), name),
    c.fields.map(f => h("div", { "data-at": f.key }, field(f))),
    h("div", { class: "field", "data-at": "deity" }, h("span", {}, "Deity"),
      h("button", { class: "row", onclick: () => run(pickDeity) },
        h("span", { class: "grow" }, c.deity.name || "Choose…", c.deity.info && h("small", {}, c.deity.info)), "›"))],
    [h("h2", { "data-at": "abilities" }, "Abilities", h("span", { class: used > all ? "error" : used < all ? "warning" : "ok" }, `${used} of ${all} points`)),
    c.abilities.map(a => h("div", { class: "row" }, h("b", { class: "lv" }, a.name),
      h("span", { class: "grow" }, h("b", {}, `${a.end} (${a.mod < 0 ? "" : "+"}${a.mod})`), h("small", {}, `starts at ${a.start}, costs ${a.cost}`)),
      stepper(a.buy, a.name, v => edit("bump", a.name, v - a.buy), 8, 18))),
    h("p", { class: "dim small" }, "The big number is at level 30, before gear and buffs."),
    h("h2", { "data-at": "gifts" }, "Gifts"), c.gift_warning && h("p", { class: "error" }, c.gift_warning), c.gifts.map(field),
    h("h2", {}, "Notes"), notes])];
}

const pickDeity = async () => {
  const find = finder((q, all) => ask("deities", q, all), d => h("button", { class: "row", onclick: () => { back(); edit("set", "deity", d.name); } },
    h("span", { class: "grow" + (d.bad.length ? " dim" : "") }, d.name, h("small", {}, d.info), d.bad.map(x => h("small", { class: "error" }, x)))),
  "Search a name or aspect", "Show deities this build can't follow");
  await find.ready;
  await sheet(() => ({ title: "Choose a deity", body: find.body,
    foot: [h("button", { onclick: () => { back(); edit("set", "deity", ""); } }, "No deity")] }), { live: false });
};

// ---------------------------------------------------------------- Levels
// Each class's rows in its own soft colour (classcolours.py works them out); the switch is kept on this device.
const coloured = () => localStorage.getItem("bb.classcolours") !== "off";
const square = c => h("span", { class: "square", style: "background:" + c, "aria-hidden": "true" });

const openColour = cls => sheet(async () => {
  const { classes, palette } = await ask("colours"), c = classes.find(x => x.name === cls);
  if (!c) return { title: cls, body: h("p", { class: "dim" }, "This class isn't in the build any more.") };
  const pick = v => { if (v) localStorage.removeItem("bb.classcolours"); edit("colour", cls, v); };
  const own = h("input", { type: "color", value: c.colour, "aria-label": "A colour of your own", onchange: () => pick(own.value) });
  const show = h("input", { type: "checkbox", onchange: () => { localStorage.setItem("bb.classcolours", show.checked ? "on" : "off"); run(() => redraw()); } });
  show.checked = coloured();
  return { title: `${cls}'s colour`, body: [h("p", { class: "dim small" }, "It's saved with the build. The rows get a soft shade of it."),
    h("div", { class: "swatches" }, palette.map(([name, v]) => h("button", { style: "background:" + v, title: name, "aria-label": name,
      "aria-pressed": String(v === c.colour), onclick: () => pick(v) }))),
    h("label", { class: "tick" }, own, h("span", {}, "Or a colour of your own")),
    c.picked && h("div", { class: "buttons" }, h("button", { onclick: () => pick(null) }, "Let Build Buddy pick")),
    h("label", { class: "tick" }, show, h("span", {}, "Show class colours"))] };
});

async function drawLevels() {
  const { classes } = await read("colours"), on = coloured(), tint = {};
  if (on) for (const c of classes) tint[c.name] = c.tint[shownTheme];
  const top = h("div", { class: "buttons" }, h("button", { onclick: () => run(openGuide) }, "Level-up guide"),
    classes.map(c => h("button", { class: "class", title: "Change its colour", onclick: () => run(() => openColour(c.name)) }, on && square(c.colour), `${c.name} ${c.n}`)));
  // the row opens the level; an empty feat slot in it goes straight to the picker (and with a mouse, a picked feat too)
  const slot = (l, s) => s.feat && (!big.matches || !s.ask) ? s.feat
    : h("button", { class: s.feat ? "feat" : "feat ask", title: s.feat ? "Change this feat" : null, onclick: () => run(() => pickFeat(l.lv, s)) }, s.feat || s.ask);
  const open = l => run(() => openLevel(l.lv));
  return [await nextLine(), top, (await read("levels")).map(l => h("div", { class: "row level" + (tint[l.cls] ? " tint" : ""), style: tint[l.cls] && "--tint:" + tint[l.cls], "data-row": "level " + l.lv,
    onclick: e => e.target.closest("button") || open(l) },
    h("span", { class: "lv" }, String(l.lv)),
    h("span", { class: "grow" }, h("button", { class: "name" + (l.class ? "" : " dim"), "aria-label": `Level ${l.lv}, ${l.class || "pick a class"}`, onclick: () => open(l) }, l.class || "Pick a class"),
      l.class && h("small", {}, [`BAB ${l.bab}`, l.up && `+1 ${l.up}`, l.needs_up && "+1 ability to pick", ...l.slots.filter(s => s.feat).map(s => slot(l, s))]
        .filter(Boolean).flatMap((x, i) => i ? [" · ", x] : [x]))),
    l.slots.some(s => !s.feat) && h("span", { class: "asks" }, l.slots.filter(s => !s.feat).map(s => slot(l, s))),
    h("span", { class: "mark " + l.mark }, MARK[l.mark] || (l.class ? "" : "›"))))];
}

async function openLevel(lv) {
  let count = 1;
  await sheet(async s => {
    const l = await ask("level", lv);
    s.row = "level " + lv;
    const move = d => run(async () => { lv += d; count = 1; await s.draw(true); markRow(); });
    const cls = h("select", { "aria-label": "Class" }, options(l.classes));
    cls.value = l.class;
    const n = h("input", { type: "number", inputmode: "numeric", min: 1, max: 31 - lv, value: count, "aria-label": "How many levels", style: "width:72px",
      onchange: () => { count = n.value; } });
    return { title: `Level ${lv}` + (l.class ? `: ${l.class} ${l.n}` : ""), body: [
      h("div", { class: "field" }, h("span", {}, "Class"), h("div", { class: "line" }, h("div", { class: "grow" }, cls), n, h("span", { class: "dim small" }, "levels"))),
      h("button", { class: "main", onclick: () => edit("class", lv, cls.value, n.value || 1) }, "Set class"),
      (l.filled || l.end > lv) && h("div", { class: "buttons" }, l.filled && h("button", { onclick: () => edit("clear", lv, lv) }, "Clear level"),
        l.end > lv && h("button", { onclick: () => edit("clear", lv, l.end) }, `Clear ${lv}–${l.end}`)),
      l.increase !== null && select("+1 ability", l.increase, l.abilities, v => edit("increase", lv, v)),
      l.slots.length > 0 && h("h2", {}, "Feats"),
      l.slots.map(x => h("div", { class: "line" },
        h(x.gone ? "div" : "button", { class: "row grow", onclick: x.gone ? null : () => run(() => pickFeat(lv, x)) },
          h("span", { class: "grow" + (x.bad ? " error" : x.feat ? "" : " dim") }, x.feat || "Choose…", h("small", {}, x.label)), x.gone ? "" : "›"),
        x.feat && h("button", { class: "icon", "aria-label": "Remove " + x.feat, onclick: () => edit("feat", lv, x.key, null) }, "✕"))),
      l.class && !l.slots.length && h("p", { class: "dim" }, "No feat to pick at this level."),
      l.problems.map(problem),
      l.granted.length > 0 && [h("h2", {}, "You get"), h("p", { class: "small" }, l.granted.join(", "))],
      l.also.length > 0 && h("p", { class: "small" }, "Your picks here also give: " + l.also.join(", "))],
    foot: [h("button", { disabled: lv <= 1, onclick: () => move(-1) }, "‹ Level " + Math.max(1, lv - 1)),
      h("button", { disabled: lv >= 30, onclick: () => move(1) }, `Level ${Math.min(30, lv + 1)} ›`)] };
  });
}

/** Choose a feat for a slot. Beside the list on a wide sheet, under the feat you tap on a narrow one: what it does. */
const pickFeat = async (lv, slot) => {
  const kept = { groups: true, all: false, text: true, ...JSON.parse(localStorage.getItem("bb.feats") || "{}") };
  const list = h("div", { class: "list" }), about = h("div", { class: "card about" }), box = h("div", { class: "feats" }, list, about);
  const q = h("input", { type: "search", placeholder: "Search feats", "aria-label": "Search feats", autocomplete: "off" });
  const shut = new Set(), known = new Map();
  let job, turn = 0, more = false, open = null, pointed = null, chosen = null;
  const wide = () => box.classList.contains("side");
  new ResizeObserver(() => { if (box.classList.toggle("side", box.clientWidth >= 520)) { open?.box.remove(); open = null; } }).observe(box);
  const know = async id => { if (!known.has(id)) known.set(id, await ask("feat", lv, slot.key, id)); return known.get(id); };
  const take = id => { history.go(-1); edit("feat", lv, slot.key, id); };
  const words = (f, button) => {
    const rest = h("p", { class: "feattext small", hidden: f.short && !more }, f.text);
    const link = f.short && h("button", { class: "link", onclick: () => { more = !more; rest.hidden = !more; link.textContent = more ? "Less" : "More…"; } }, more ? "Less" : "More…");
    return [f.why.map(x => h("p", { class: (f.can ? "warning" : "error") + " small" }, x)), f.short && h("p", {}, f.short),
      h("p", { class: "dim small" }, "Needs: " + f.requires), link, rest, button && h("button", { class: "main", onclick: () => take(f.id) }, "Take " + f.name)].flat().filter(Boolean);
  };
  const panel = async (id, button) => {
    pointed = id;
    const f = await know(id);
    if (pointed === id) about.replaceChildren(h("h2", {}, f.name), ...words(f, button));
  };
  const point = r => { if (wide() && kept.text && matchMedia("(hover: hover)").matches && pointed !== r.id) run(() => panel(r.id, r.id === chosen)); };
  const tap = (r, line) => run(async () => {
    if (!kept.text) return take(r.id);
    if (wide()) {
      chosen = r.id;
      for (const x of list.querySelectorAll(".row.on")) x.classList.remove("on");
      line.classList.add("on");
      return panel(r.id, true);
    }
    const again = open?.id === r.id;
    open?.box.remove();
    open?.line.setAttribute("aria-expanded", "false");
    open = null;
    if (again) return;
    const f = await know(r.id);
    open = { id: r.id, line, box: h("div", { class: "card about" }, words(f, true)) };
    line.setAttribute("aria-expanded", "true");
    line.after(open.box);
    open.box.scrollIntoView({ block: "nearest" });
  });
  const row = r => { const b = h("button", { class: "row" + (r.id === chosen ? " on" : ""), onclick: () => tap(r, b), onmouseenter: () => point(r) },
    h("span", { class: "grow" + (!r.can ? " dim" : r.warn ? " warning" : "") }, r.label, !r.can && h("small", {}, r.why.join("; ")))); return b; };
  const fold = (name, title, rows, start) => h("details", { class: "fold", open: shut.has(name) !== start, ontoggle: e => (e.target.open === start ? shut.delete(name) : shut.add(name)) },
    h("summary", {}, title), h("div", {}, rows));
  const draw = rows => rows.map(r => r.family ? fold("family " + r.family, h("span", { class: r.can ? "" : "dim" }, r.family, h("span", { class: "dim small" }, ` (${r.rows.length} to choose from)`)), r.rows.map(row), false) : row(r));
  const go = async () => {
    const mine = ++turn, got = await ask("feats", lv, slot.key, q.value, kept.all, kept.groups);
    if (mine !== turn) return;
    open = null;
    about.hidden = !kept.text;
    list.replaceChildren(...(got.length ? got.flatMap(g => g.group ? [fold("group " + g.group, h("b", {}, g.group), draw(g.rows), true)] : draw(g.rows))
      : [h("p", { class: "dim" }, q.value ? "Nothing found." : "No feat fits here yet.")]));
  };
  q.addEventListener("input", () => { clearTimeout(job); job = setTimeout(() => run(go), 150); });
  const tick = (key, label) => { const x = h("input", { type: "checkbox", onchange: () => { kept[key] = x.checked; localStorage.setItem("bb.feats", JSON.stringify(kept)); run(go); } });
    x.checked = kept[key]; return h("label", { class: "tick" }, x, label); };
  about.append(h("p", { class: "dim" }, "Point at a feat to see what it does, and click it to pick it."));
  await go();
  await sheet(s => ({ title: (s.row = "level " + lv, `Level ${lv}: ${slot.label}`), body: [q, h("div", { class: "ticks" }, tick("groups", "In groups"), tick("all", "Also feats I can't take here"), tick("text", "Descriptions")), box] }), { live: false });
};

// ---------------------------------------------------------------- Skills
async function drawSkills() {
  const s = await read("skills");
  return [h("h2", {}, "Skill points", h("span", { class: s.spent > s.points ? "error" : "" }, `${s.spent} of ${s.points} spent`)),
    half(s.rows.map(x => {
      const box = h("input", { type: "number", inputmode: "numeric", min: 0, max: 99, value: x.ranks || "", placeholder: "0", style: "width:64px;text-align:center",
        "aria-label": x.name + " ranks", class: x.bad ? "error" : "", onchange: () => edit("skill", x.name, box.value || 0) });
      return h("div", { class: "row" }, h("button", { class: "plain grow", onclick: () => run(() => showSkill(x.name)) }, x.name,
        h("small", {}, `${x.class ? "class" : "cross-class"}, up to ${x.max}`)), box, h("b", { class: "lv", style: "width:38px" }, x.total === null ? "" : String(x.total)));
    })),
    h("p", { class: "dim small" }, `The last number is the total with your gear and buffs. ${TAP} a skill's name to see where it comes from.`)];
}
const showSkill = name => sheet(async () => {
  const s = await ask("skill", name);
  return { title: s.name, body: [h("h2", {}, "Total", h("span", {}, s.total === null ? "pick classes first" : String(s.total))), s.parts.map(part),
    h("div", { class: "line", style: "margin-top:16px" }, h("span", { class: "grow" }, "Ranks", h("small", { class: "dim" }, ` (up to ${s.max})`)),
      stepper(s.ranks, name, v => edit("skill", name, v), 0, 99)),
    h("div", { class: "buttons" }, h("button", { onclick: () => edit("skill", name, s.max) }, "As high as it goes"), h("button", { onclick: () => edit("skill", name, 0) }, "None"))] };
});

// ---------------------------------------------------------------- Spells
const spellsOf = { q: "", school: "", can: false, mine: false };
async function drawSpells() {
  const f = spellsOf, list = h("div");
  let job, turn = 0;
  async function fill() {
    const mine = ++turn, got = await read("spells", f.q, f.school, f.can, f.mine);
    if (mine !== turn) return got;
    const narrowed = !!(f.q.trim() || f.school || f.mine);
    list.replaceChildren(...got.books.flatMap(b => spellbook(b, narrowed)));
    if (!got.books.some(b => b.levels.length)) list.append(h("p", { class: "dim" }, f.mine && !f.q.trim() ? "No spells picked yet." : "No spell matches."));
    return got;
  }
  const again = () => { clearTimeout(job); job = setTimeout(() => fill().catch(e => toast(e.message)), 180); };
  const tick = (key, text) => {
    const c = h("input", { type: "checkbox", onchange: () => { f[key] = c.checked; again(); } });
    c.checked = f[key];
    return h("label", { class: "tick grow" }, c, text);
  };
  const q = h("input", { type: "search", value: f.q, placeholder: "Search spells and what they do", "aria-label": "Search spells", autocomplete: "off", oninput: () => { f.q = q.value; again(); } });
  const got = await fill(), learns = got.books.some(b => b.learns);
  if (!learns) f.mine = false;
  return [q, select("School", f.school, [["", "All schools"], ...got.schools], v => { f.school = v; again(); }),
    h("div", { class: "line" }, tick("can", "Only what I can cast"), learns && tick("mine", "Only picked")),
    h("p", { class: "dim small" }, (learns ? "Open a level and tick the spells you'll learn. " : "Open a level to see its spells. ") + TAP + " a spell to read it."), list];
}
function spellbook(b, narrowed) {
  return b.levels.length ? [h("h2", {}, `${b.class} ${b.n}`, b.learns && b.know > 0 && h("span", { class: b.picked > b.know ? "error" : b.picked === b.know ? "ok" : "" }, `${b.picked} of ${b.know} picked`)),
    ...b.levels.map(l => {
      const key = `spells ${b.class} ${l.k}`;
      // after a search everything is open by itself: that isn't the user's choice, so it isn't remembered
      return h("details", { open: narrowed || opened.has(key), ontoggle: narrowed ? null : remember(key) },
        h("summary", {}, h("b", { class: l.can ? "" : "dim" }, l.k ? `Level ${l.k}` : "Cantrips"),
          [l.note, (l.know || l.picked) && `${l.picked} of ${l.know} picked`].filter(Boolean).join(" · ")),
        h("div", {}, l.slots && h("p", { class: "dim small" }, "Slots a day: " + l.slots),
          l.rows.map(s => {
            const box = b.learns && h("input", { type: "checkbox", "aria-label": `Learn ${s.name}`, onchange: () => edit("spell", b.class, l.k, s.name, box.checked) });
            if (box) box.checked = s.on;
            return h("div", { class: "spell" }, box, h("button", { class: "plain grow" + (s.why ? " dim" : s.on ? " ok" : ""), onclick: () => run(() => showSpell(b.class, l.k, s)) },
              s.name, h("small", {}, [s.school, s.note].filter(Boolean).join(" · "))));
          })));
    })] : [];
}
const showSpell = (cls, k, row) => sheet(async () => {
  const s = await ask("spell", cls, k, row.name, row.domain);
  return { title: s.name, body: [h("p", { class: s.can ? "ok" : "warning" }, s.status + (s.when ? `, ${s.when}` : "")),
    s.others && h("p", { class: "dim small" }, "Also: " + s.others), s.self_only && h("p", { class: "dim small" }, "You can only cast it on yourself."),
    s.buffs.map(([name, label, on]) => {
      const box = h("input", { type: "checkbox", onchange: () => edit("buff", name, box.checked) });
      box.checked = on;
      return h("label", { class: "tick" }, box, `Count ${label} in my numbers (as on the Buffs tab)`);
    }),
    h("p", { class: "feattext" }, s.does), h("p", { class: "feattext dim small" }, s.facts)],
  foot: s.learns ? [s.sooner && h("button", { onclick: () => edit("spell_sooner", cls, k, s.name) }, "Learn it sooner"),
    h("button", { class: s.on ? "danger" : "main", onclick: () => edit("spell", cls, k, s.name, !s.on) }, s.on ? "Forget it" : "Learn it")] : null };
});

// ---------------------------------------------------------------- Gear
async function drawGear() {
  const g = await read("gear");
  return [h("div", { class: "buttons" }, h("button", { onclick: () => run(openSets) }, "Gear sets" + (g.sets ? ` (${g.sets})` : "")),
    h("button", { onclick: () => run(() => openCompare()) }, "Compare"), h("button", { onclick: () => run(openShopping) }, "Shopping list")), g.slots.map(s => h("button", { class: "row", "data-row": "slot " + s.slot, onclick: () => run(() => openItem(s.slot)) },
    h("span", { class: "grow" }, h("small", {}, s.slot), s.name ? h("b", {}, s.name) : h("span", { class: "dim" }, "empty"), s.info && h("small", {}, s.info)), "›")),
  g.totals.length > 0 && h("h2", {}, "What it adds up to"),
  g.totals.map(t => h("details", { open: opened.has("gear " + t.group), ontoggle: remember("gear " + t.group) }, h("summary", {}, h("b", {}, t.group), t.rows.length > 1 ? String(t.rows.length) : ""),
    h("div", {}, t.rows.map(([a, b]) => part([a, b])))))];
}

async function openItem(slot) {
  const it = await ask("item", slot);
  const read = h("div"), name = h("input", { value: it.name, maxlength: 120, onchange: keep }), ess = {};
  const base = it.bases.length ? h("select", { onchange: () => { keep(); run(look); } }, options(it.bases)) : null;
  if (base) base.value = it.base;
  const text = h("textarea", { rows: 8, value: it.text, placeholder: "One property a line, as the game shows them, or short:\n+1 Str, Con, Wis\n+1 AC", onchange: keep });
  const more = h("div"), tools = h("div", { class: "buttons" });
  let job;
  const stop = () => { clearTimeout(job); keep(); };
  const addLine = line => { text.value = text.value.replace(/\s+$/, "") + (text.value.trim() ? "\n" : "") + line; keep(); run(readings); };
  text.addEventListener("input", () => { clearTimeout(job); job = setTimeout(() => { keep(); run(readings); }, 400); });
  function keep() {
    const e = Object.fromEntries(Object.entries(ess).map(([k, s]) => [k, s.value]));
    edit("item", slot, name.value, base ? base.value : "", text.value, e);
  }
  async function readings() {
    const lines = await ask("read_lines", slot, base ? base.value : "", text.value);
    read.replaceChildren(...lines.map(([a, b, how]) => h("p", { class: "small" },
      h("span", { class: { ok: "ok", words: "warning", bad: "error" }[how] }, { ok: "✓ ", words: "? ", bad: "✗ " }[how]), a, h("span", { class: "dim" }, " → " + b))));
  }
  async function look() {                                   // the essences it can take depend on the weapon
    const now = await ask("item", slot);
    for (const k of Object.keys(ess)) delete ess[k];
    more.replaceChildren(...now.warnings.map(x => h("p", { class: "warning small" }, x)), ...now.essences.map(e => {
      const f = select(e.label, e.value, e.options, () => { keep(); run(look); });
      ess[e.key] = f.querySelector("select");
      return f;
    }));
    const a = await ask("ammo", slot, base ? base.value : "");
    tools.replaceChildren(...[h("button", { onclick: () => { stop(); run(() => openEnchanter(slot, enchanted)); } }, "Enchant this…"),
      a.template && h("button", { onclick: () => { stop(); run(() => openTemplate(slot, enchanted)); } }, "Assembly Template…"),
      a.create && h("button", { onclick: () => { stop(); edit("ammo"); run(enchanted); } }, "Create Ammo"),
      h("button", { onclick: () => { stop(); run(() => openRecipes(slot, enchanted)); } }, "Pick from recipes…"),
      h("button", { onclick: () => run(() => openProperty(slot, addLine)) }, "Add property…")].filter(Boolean));
  }
  async function enchanted() {                              // the item changed elsewhere: the Enchanter, a recipe, a template...
    const now = await ask("item", slot);
    text.value = now.text;
    name.value = now.name;
    if (base) base.value = now.base;
    await look();
    await readings();
  }
  await look();
  await readings();
  await sheet(s => (s.row = "slot " + slot, { title: slot, body: [
    h("label", { class: "field" }, h("span", {}, "Name"), name), base && h("label", { class: "field" }, h("span", {}, it.base_label), base), more,
    h("label", { class: "field" }, h("span", {}, "Properties"), text), tools, read],
  foot: [h("button", { class: "danger", onclick: () => { clearTimeout(job); back(); edit("item", slot, "", "", "", {}); } }, "Clear slot"), h("button", { class: "main", onclick: () => { keep(); back(); } }, "Done")] }), { live: false });
}

/** The Arelith wiki's recipes for a slot (the desktop's Pick from recipes). */
async function openRecipes(slot, done) {
  const all = await ask("recipes", slot);
  const types = ["", ...new Set(all.map(r => r.type))].sort();
  let type = "";
  const f = finder(async (q, plain) => {
    const w = q.toLowerCase().trim();
    return all.filter(r => (plain || r.pr) && (!type || r.type === type) && (!w || (r.n + " " + r.pr).toLowerCase().includes(w))).slice(0, 150);
  }, r => h("button", { class: "row", onclick: () => run(() => showRecipe(slot, r.i, done)) },
    h("span", { class: "grow" }, h("b", {}, r.n), h("small", {}, r.type + (r.lv ? " · level " + r.lv : "") + (r.pr ? " · " + r.pr.split(";").length + " properties" : ""))), "›"),
  "Search recipes", "Show plain items too");
  const pick = select("Type", "", types.map(t => [t, t || "All"]), v => { type = v; f.body[0].dispatchEvent(new Event("input")); });
  await f.ready;
  await sheet(() => ({ title: "Recipes: " + slot, body: [pick, ...f.body,
    h("p", { class: "dim small" }, `${all.length} recipes fit this slot. From the Arelith wiki, via Arelith Buddy's crafting data.`)] }), { live: false });
}
async function showRecipe(slot, i, done) {
  const r = await ask("recipe", slot, i);
  await sheet(() => ({ title: r.n, body: [h("p", { class: "dim" }, r.info),
    r.lines.length ? r.lines.map(x => h("p", { class: "small" }, x)) : h("p", { class: "dim" }, "No properties (a mundane item)."),
    r.unread.length > 0 && h("p", { class: "warning small" }, "Build Buddy doesn't understand: " + r.unread.join("; "))],
  foot: [h("button", { class: "main", onclick: () => run(async () => {
    await closeSheet(); await closeSheet();
    edit("recipe", slot, i); run(done); toast("It's in the slot: change what you like.");
  }) }, "Use this item")] }), { live: false });
}

/** Pick a property from lists; add(line) puts it in the text (the desktop's Add property). slot "Buff": a custom buff. */
async function openProperty(slot, add) {
  const all = await ask("properties", slot === "Buff");
  const kinds = Object.keys(all.kinds);
  const st = { kind: kinds[0], which: "", amount: "", vs: "" };
  const line = h("p", {}, ""), reads = h("p", { class: "dim small" });
  let shown = "";
  const s = await sheet(async () => {
    const k = all.kinds[st.kind];
    const say = async () => {
      const r = await ask("property", st.kind, st.which, st.amount, st.vs, slot);
      shown = r.line;
      line.replaceChildren(r.line ? h("b", {}, r.line) : h("span", { class: "dim" }, "Pick one from the Which list."));
      reads.textContent = r.line ? "Reads as: " + r.reads : "";
    };
    let which = null;
    if (k.which.length > 40) {                              // feats, skills: type to search
      const list = h("datalist", { id: "prop-which" }, k.which.map(x => h("option", { value: x })));
      const box = h("input", { list: "prop-which", value: st.which, placeholder: "Type to search", autocomplete: "off",
        oninput: () => { st.which = box.value; run(say); } });
      which = h("label", { class: "field" }, h("span", {}, "Which"), box, list);
    } else if (k.which.length) which = select("Which", st.which, k.which, v => { st.which = v; run(say); });
    await say();
    return { title: "Add property", body: [
      select("Kind", st.kind, kinds, v => { const n = all.kinds[v]; Object.assign(st, { kind: v, which: n.which.length && v !== "Bonus feat" ? n.which[0] : "", amount: n.amount, vs: "" }); run(() => s.draw()); }),
      which, k.amounts.length > 0 && select("Amount", st.amount, k.amounts, v => { st.amount = v; run(say); }),
      k.vs && select("Only vs", st.vs, [["", "Always"], ...all.vs], v => { st.vs = v; run(say); }),
      line, reads, h("p", { class: "dim small" }, "Add puts the line at the end of the text; add as many as you like.")],
    foot: [h("button", { onclick: back }, "Done"), h("button", { class: "main", onclick: () => { if (shown) { add(shown); toast("Added: " + shown); } } }, "Add")] };
  }, { live: false });
  Object.assign(st, { which: all.kinds[st.kind].which[0] || "", amount: all.kinds[st.kind].amount });
  await s.draw();
}

/** Ammunition and thrown weapons: what an Assembly Template puts on them. */
async function openTemplate(slot, done) {
  const st = { name: null, level: null, picks: null };
  const s = await sheet(async () => {
    const t = await ask("template", slot, st.name, st.level, st.picks);
    Object.assign(st, { name: t.name, level: t.level, picks: t.slots.map(x => x.value) });
    const again = () => run(() => s.draw());
    const level = h("input", { type: "number", inputmode: "numeric", min: 1, max: 30, value: t.level, onchange: () => { st.level = +level.value || 1; again(); } });
    return { title: "Assembly Template", body: [h("p", {}, h("b", {}, t.item)),
      h("p", { class: "dim small" }, "An assembly template holds essences and weapon spells, and goes on a bundle of ammunition or thrown weapons. From the Arelith wiki, partly tested in game."),
      select("Template", t.name, t.names, v => { st.name = v; again(); }),
      h("label", { class: "field" }, h("span", {}, "Caster's character level (a wand's or scroll's caster level, if it's higher)"), level),
      h("p", { class: "dim small" }, t.info),
      t.slots.map((x, i) => select(x.kind + " slot", x.value, x.options, v => { st.picks[i] = v; again(); })),
      t.bad.map(x => h("p", { class: "error small" }, x + ".")),
      h("h2", {}, "Added to the item"), t.lines.length ? t.lines.map(x => h("p", { class: "small" }, x)) : h("p", { class: "dim" }, "Nothing"),
      t.notes.map(x => h("p", { class: "warning small" }, x + ".")), t.sources.map(([x, w]) => h("p", { class: (w ? "warning" : "dim") + " small" }, x + "."))],
    foot: [h("button", { onclick: () => run(async () => { await closeSheet(); await openEnchanter(slot, done); }) }, "Use the basin instead"),
      h("button", { class: "main", disabled: t.bad.length > 0, onclick: () => run(async () => { await closeSheet(); edit("template", slot, st.name, st.level, st.picks); run(done); }) }, "Put it on the item")] };
  }, { live: false });
}

/** The gear as a shopping list: what to craft, what to enchant onto what, motes and gold. */
async function openShopping() {
  const text = await ask("shopping", numberNewer ? numberLevel : null);
  await sheet(() => ({ title: "Shopping list", body: [h("pre", {}, text)],
    foot: [h("button", { onclick: () => download(text + "\n", "text/plain", " - shopping list.txt") }, "Save as a file"),
      h("button", { class: "main", onclick: () => copyText(text, "Copied: paste it into Discord, a note...") }, "Copy")] }), { live: false });
}

// ---------------------------------------------------------------- gear sets
const openSets = () => sheet(async () => {
  const g = await ask("gear_sets"), name = h("input", { value: g.name, maxlength: 60 });
  const keep = () => {
    if (g.sets.some(x => x.name === name.value.trim()) && !confirm(`There's already a set called "${name.value.trim()}". Replace it?`)) return;
    edit("keep_set", name.value);
  };
  return { title: "Gear sets", body: [
    h("p", { class: "dim small" }, "Keep several sets of gear with one build, like \"PvP\" and \"Final gear\", and switch between them."),
    g.sets.map(x => h("div", { class: "card" }, h("b", { class: x.worn ? "ok" : "" }, x.name + (x.worn ? "  ✓ wearing it" : "")), x.info && h("p", { class: "dim small" }, x.info),
      h("div", { class: "buttons" }, !x.worn && h("button", { onclick: () => wearSet(x.name, g.kept) }, "Wear it"),
        !x.worn && h("button", { onclick: () => run(() => openCompare(["set", x.name])) }, "Compare"),
        h("button", { class: "danger", onclick: () => confirm(`Delete the gear set "${x.name}"? What you're wearing stays.`) && edit("delete_set", x.name) }, "Delete")))),
    h("h2", {}, "Keep what you're wearing as a set"),
    g.any ? [h("label", { class: "field" }, h("span", {}, "Name"), name), h("button", { class: "main", onclick: keep }, "Keep it")] :
      h("p", { class: "dim small" }, "You aren't wearing anything yet.")],
  foot: [h("button", { onclick: back }, "Done")] };
});
function wearSet(name, kept) {
  if (kept || confirm(`What you're wearing now isn't kept as a set.\n\nWear "${name}" anyway? Undo brings your gear back.`)) edit("wear_set", name);
}

// ---------------------------------------------------------------- animal companions (companions.py)
const openCompanions = () => sheet(async () => {
  const c = await ask("companions");
  if (!c.rows.length) return { title: "Animal companions", body: [h("p", { class: "dim" }, "Animal companions are for Druids, and Rangers from level 4.")] };
  const s = c.setup, set = x => edit("companion", x);
  const tick = (on, text, change) => { const x = h("input", { type: "checkbox", onchange: () => change(x.checked) }); x.checked = on; return h("label", { class: "tick" }, x, text); };
  const number = (label, key) => { const x = h("input", { type: "number", inputmode: "numeric", min: 1, max: 200, value: s[key], onchange: () => set({ [key]: +x.value || s[key] }) }); return h("label", { class: "field" }, h("span", {}, label), x); };
  return { title: "Animal companions", body: [
    h("p", { class: "dim small" }, c.about), c.warning && h("p", { class: "warning small" }, c.warning),
    h("div", { class: "card" }, c.best.map(([job, who, why]) => h("p", {}, h("b", {}, job + ": "), who, h("span", { class: "dim" }, ", " + why)))),
    c.tokens[0] > 0 && select("Training", s.style, c.styles, v => set({ style: v })),
    c.tokens[0] > 0 && s.style !== c.own && c.training.length > 0 && h("p", { class: "dim small" }, c.training.join(", ")),
    c.tokens[0] > 0 && s.style === c.own && [false, true].map(epic => c.tokens[+epic] > 0 && h("details", { open: true }, h("summary", {}, `${epic ? "Epic training" : "Training"}: pick ${c.tokens[+epic]}`),
      c.feats.filter(f => f[1] === epic).map(([n, , cat, text]) => { const full = c.feats.filter(f => f[1] === epic && c.training.includes(f[0])).length >= c.tokens[+epic];
        return tick(c.training.includes(n), `${n}${cat ? ` (${cat})` : ""}: ${text}`, on => on && full ? (toast("Untick one first."), run(() => redraw())) : set({ own: on ? [...c.training, n] : c.training.filter(x => x !== n) })); }))),
    number("Target's AC", "ac"), number("Attack bonus of who's hitting it", "ab"),
    tick(s.flank, "It's flanking (sneak attacks count)", v => set({ flank: v })),
    c.beast ? select("Fighting", s.foe, c.foes, v => set({ foe: v })) : h("p", { class: "dim small" }, "Only a Beast-Master's companion gets a bonus against marked and favored enemies."),
    h("h2", {}, "All nine, most damage first"),
    h("div", { class: "card cmps" }, h("div", { class: "cmp dim" }, ["", "Damage", "Lasts", "AC"].map(x => h("span", {}, x))),
      c.rows.map(r => h("details", {}, h("summary", { class: "cmp" }, [r.name, r.damage, r.lasts, String(r.ac)].map(x => h("span", {}, x))),
        h("div", { class: "dim small" }, r.lines.map(([a, b]) => h("p", {}, h("b", {}, a + ": "), b)))))),
    h("p", { class: "dim small" }, `${TAP} an animal for its numbers. ${c.lasts}`), h("p", { class: "dim small" }, c.notes)],
  foot: [h("button", { class: "main", onclick: back }, "Done")] };
});

// ---------------------------------------------------------------- Compare
let compared = null;            // what it was last compared with, to change something and look again
let onlyDiffers = true;
const graphsOpen = new Set();
async function openCompare(source) {
  if (source) compared = source;
  let mode = null, mine = false, sneak = false, conceal = 0, blind = false;
  await sheet(async s => {
    const choose = x => { compared = x; mode = null; mine = false; run(() => s.draw(true)); };
    const sets = (await ask("gear_sets")).sets, kept = Object.entries(store.list()).filter(([id]) => id !== current).sort((a, b) => b[1].when - a[1].when);
    if (compared && (compared[0] === "set" ? !sets.some(x => x.name === compared[1]) : compared[0] === "kept" && !kept.some(([id]) => id === compared[1]))) compared = null;
    if (!compared) {
      const others = sets.filter(x => !x.worn);
      return { title: "Compare with…", body: [
        others.length > 0 && [h("h2", {}, "This build in other gear"), others.map(x => h("button", { class: "row", onclick: () => choose(["set", x.name]) }, h("span", { class: "grow" }, h("b", {}, x.name)), "›"))],
        !others.length && h("p", { class: "dim small" }, "To compare gear, keep what you're wearing as a gear set (on the Gear tab), change your gear, and come back here."),
        h("h2", {}, "Another build"), kept.map(([id, b]) => h("button", { class: "row", onclick: () => choose(["kept", id]) },
          h("span", { class: "grow" }, h("b", {}, b.name), h("small", {}, b.classes || "No classes yet")), "›")),
        h("div", { class: "buttons" }, h("button", { onclick: () => run(() => openCompendium((key, i) => choose([key, i]))) }, "From the Compendium"),
          openFile("Open a file", build => choose(["build", build])))] };
    }
    const c = await ask("compare", compared[0] === "kept" ? ["build", store.get(compared[1])] : compared, mode, mine, sneak, conceal, blind);
    const tick = (on, text, change) => { const x = h("input", { type: "checkbox", onchange: () => run(() => { change(x.checked); return s.draw(); }) }); x.checked = on; return h("label", { class: "tick" }, x, text); };
    const sections = c.sections.map(x => ({ ...x, rows: x.rows.filter(r => !(onlyDiffers && r.same)) })).filter(x => x.rows.length);
    return { title: "Compare", body: [
      h("button", { class: "row", onclick: () => run(() => { compared = null; return s.draw(true); }) }, h("span", { class: "grow" }, h("small", {}, `${head.name || "Your build"}, with`), h("b", {}, c.name)), "Change"),
      select("Count", c.mode, c.modes, v => run(() => { mode = v; return s.draw(); })),
      compared[0] !== "set" && tick(mine, "Same gear and buffs on both (yours)", v => { mine = v; mode = null; }),
      tick(onlyDiffers, "Only what differs", v => { onlyDiffers = v; }),
      c.say && h("p", { class: "warning small" }, c.say),
      c.graph && damageGraph(c.graph, [head.name || "Your build", c.name], [select("Target's concealment", c.graph.conceal, c.graph.levels, v => run(() => { conceal = +v; return s.draw(); })),
        c.graph.blind && h("p", { class: "dim small" }, c.graph.blind), c.graph.sneaks && tick(sneak, "Every hit is a sneak attack", v => { sneak = v; })]),
      c.hits && damageGraph(c.hits, [head.name || "Your build", c.name], [c.hits.hides && tick(blind, "The enemy has Blind-Fight", v => { blind = v; })]),
      sections.length > 0 && h("p", { class: "dim small" }, `Green: the other one is higher. Red: it's lower. ${TAP} a line to see where the difference comes from.`),
      c.sections.length > 0 && !sections.length && h("p", {}, "No differences."),
      sections.map(x => [h("h2", {}, x.title), h("div", { class: "card cmps" },
        h("div", { class: x.rows.some(r => !r.words) ? "cmp dim" : "cmp words dim" }, x.rows.some(r => !r.words) && h("span"), h("span", {}, "Yours"), h("span", {}, "Other")), x.rows.map(compareRow))])],
    foot: c.sections.length > 0 && [h("button", { onclick: () => copyText(c.text[+onlyDiffers], "Copied: paste it where you like.") }, "Copy as text"),
      compared[0] === "set" && !c.worn && h("button", { class: "main", onclick: () => run(async () => wearSet(compared[1], (await ask("gear_sets")).kept)) }, "Wear this set")] };
  });
}
/** Two lines: damage a round against every AC, or how often each AB hits you (compare.py's graph() and hit_graph()). more: what to tick under it. */
function damageGraph(g, names, more) {
  const draw = (tag, props, ...kids) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [k, v] of Object.entries(props)) e.setAttribute(k, v); e.append(...kids); return e; };
  const W = big.matches ? 760 : 360, H = big.matches ? 300 : 240, L = 36, R = 12, T = 10, B = 40, acs = g.acs, first = acs[0], last = acs[acs.length - 1], top = g.ticks[g.ticks.length - 1];
  const X = ac => L + (ac - first) / (last - first) * (W - L - R), Y = v => H - B - v / top * (H - T - B);
  const lines = [["a", g.a], ["b", g.b]].filter(([, y]) => y), at = draw("g", {});
  const read = h("p", { class: "small dim" }, `${TAP} the graph to see the numbers at one ${g.x}.`);
  const svg = draw("svg", { viewBox: `0 0 ${W} ${H}`, class: "graph", role: "img", "aria-label": `${g.side} against each ${g.x}. ${g.say}` },
    ...g.ticks.flatMap(t => [draw("line", { class: "grid", x1: L, x2: W - R, y1: Y(t), y2: Y(t) }), draw("text", { x: L - 6, y: Y(t) + 4, "text-anchor": "end" }, String(t))]),
    ...acs.filter((_, i) => i % 10 === 0).map(ac => draw("text", { x: X(ac), y: H - B + 17, "text-anchor": "middle" }, String(ac))),
    draw("text", { x: (L + W - R) / 2, y: H - 5, "text-anchor": "middle" }, `${g.axis} (up the side: ${g.unit || "damage a round"})`),
    ...lines.map(([k, y]) => draw("polyline", { class: k, points: y.map((v, i) => `${X(acs[i])},${Y(v)}`).join(" ") })), at);
  const point = e => {
    const box = svg.getBoundingClientRect(), x = (e.clientX - box.left) / box.width * W;
    const i = Math.max(0, Math.min(acs.length - 1, Math.round((x - L) / (W - L - R) * (last - first))));
    at.replaceChildren(draw("line", { class: "at", x1: X(acs[i]), x2: X(acs[i]), y1: T, y2: H - B }), ...lines.map(([k, y]) => draw("circle", { class: k, cx: X(acs[i]), cy: Y(y[i]), r: 5 })));
    read.textContent = `Against ${g.x} ${acs[i]}: ${lines.map(([k, y]) => `${k === "a" ? "yours" : "the other one"} ${Math.round(y[i])}${g.unit}`).join(", ")}${g.after}`;
    read.className = "small";
  };
  svg.addEventListener("pointermove", point);
  svg.addEventListener("pointerdown", point);
  const key = (k, i) => h("div", { class: "key" }, draw("svg", { viewBox: "0 0 30 10" }, draw("line", { class: k, x1: 0, x2: 30, y1: 5, y2: 5 })), h("span", {}, `${names[i]}: ${g.weapons[i]}`));
  const some = acs.map((_, i) => i).filter(i => i % 10 === 0), line = (name, y) => h("tr", {}, h("th", {}, name), some.map(i => h("td", {}, y ? Math.round(y[i]) + g.unit : "–")));
  const box = h("details", { ontoggle: () => graphsOpen[box.open ? "add" : "delete"](g.x) }, h("summary", {}, h("b", {}, g.x === "AC" ? "Damage graph" : "How often you're hit"),
    h("small", {}, g.x === "AC" ? "Damage a round against every AC, and who does more where" : "By an enemy of any AB, and who's hit less where")),
    h("div", {}, key("a", 0), key("b", 1), h("p", {}, g.say), g.guess && h("p", { class: "warning small" }, g.guess), svg, read, more,
      h("table", { class: "nums" }, h("thead", {}, h("tr", {}, h("th", {}, g.x), some.map(i => h("th", {}, String(acs[i]))))), h("tbody", {}, line("Yours", g.a), line("Other", g.b))),
      h("p", { class: "dim small" }, g.note)));
  box.open = graphsOpen.has(g.x);
  return box;
}
function compareRow(r) {
  const side = x => h("span", {}, x || "–"), diff = r.diff !== 0 && h("span", { class: r.diff > 0 ? "ok" : "error" }, (r.diff > 0 ? "+" : "") + r.diff);
  const line = [h("span", { class: r.same ? "dim" : "" }, r.label), side(r.a), side(r.b), diff], look = "cmp" + (r.words ? " words" : "");
  return r.why ? h("details", {}, h("summary", { class: look }, line), h("div", { class: "dim small lines" }, r.why)) : h("div", { class: look }, line);
}

// ---------------------------------------------------------------- the level-up guide
const openGuide = async () => {
  const s = await sheet(async () => {
    const g = await ask("guide"), n = g.done;
    if (!g.steps.length) return { title: "Level-up guide", body: [h("p", { class: "dim" }, "Pick classes first, on the Levels tab.")] };
    const to = i => run(async () => { await ask("do:guide_done", i); await changed(); show(); });
    return { title: `Level-up guide: ${n} of ${g.steps.length} done`, body: [
      !n && h("p", { class: "dim small" }, "The steps in the game's order. Tick each one off as you take it in game: where you are is saved with the build."),
      g.steps.map((x, i) => h("details", { open: i === n, class: i === n ? "now" : "" }, h("summary", {}, h("b", { class: i < n ? "dim" : "" }, (i < n ? "✓ " : "") + x.title)),
        h("div", {}, x.warn && h("p", { class: "warning small" }, x.warn), x.lines.map(l => h("p", { class: "step-line" + (l.startsWith(" ") ? " in" : l.endsWith(":") ? " head" : "") }, l.trim())),
          i < n ? h("button", { class: "link", onclick: () => to(i) }, "Go back to this step") : i > n && h("button", { class: "link", onclick: () => to(i + 1) }, "I'm done up to here")))),
      n >= g.steps.length && h("p", { class: "ok now" }, "✓ That's the whole build. Have fun!")],
    foot: [h("button", { onclick: () => copyText(g.text, "Copied the whole guide.") }, "Copy all"),
      n < g.steps.length && h("button", { class: "main", onclick: () => to(n + 1) }, "✓ Done: next step")] };
  });
  const show = () => s.box.querySelector(".now")?.scrollIntoView({ block: "start" });
  show();
};

// ---------------------------------------------------------------- the Enchanter
const motes = n => `${n} mote${n === 1 ? "" : "s"}`;
/** Nothing touches the item until "Enchant it": the list of what's prepared lives here. done() runs after that. */
async function openEnchanter(slot, done) {
  const st = { rune: 0, list: [], stack: slot === "Ammo" ? 500 : 50 };
  const now = () => [slot, st.rune, st.list, st.stack, numberNewer ? numberLevel : null];
  const s = await sheet(async () => {
    const e = await ask("enchanting", ...now()), w = e.who;
    const again = () => run(() => s.draw());
    const crafter = o => { const n = { ...w, ...o }; edit("crafter", n.on, n.level, n.tier, n.improved); };
    const tick = (on, text, change) => { const c = h("input", { type: "checkbox", onchange: () => change(c.checked) }); c.checked = on; return h("label", { class: "tick" }, c, text); };
    const level = h("input", { type: "number", inputmode: "numeric", min: 1, max: 30, value: w.level, onchange: () => crafter({ level: +level.value || 1 }) });
    const stack = e.stack && h("input", { type: "number", inputmode: "numeric", min: 1, max: 9999, value: e.stack, onchange: () => { st.stack = +stack.value || 1; again(); } });
    const left = e.free - e.motes;
    return { title: "Enchant: " + e.name, body: [
      h("div", { class: "chips" }, h("div", {}, h("b", { class: left < 0 ? "error" : "" }, String(left)), h("small", {}, left < 0 ? "Motes too many" : "Free motes left")),
        h("div", {}, h("b", {}, String(e.motes)), h("small", {}, "Motes to add")), h("div", {}, h("b", {}, e.gold.toLocaleString("en")), h("small", {}, "Gold"))),
      e.warnings.map(x => h("p", { class: "warning small" }, x)),
      h("h2", {}, "What you're adding"),
      e.prepared.map((x, i) => h("div", { class: "line" }, h("div", { class: "row grow" }, h("span", { class: "grow" }, x.line, h("small", {}, `${motes(x.motes)}, ${x.gold.toLocaleString("en")} gold`))),
        h("button", { class: "icon", "aria-label": "Take off " + x.line, onclick: () => { st.list.splice(i, 1); again(); } }, "✕"))),
      !e.prepared.length && h("p", { class: "dim small" }, "Nothing yet. The item doesn't change until you press Enchant it."),
      h("div", { class: "buttons" }, h("button", { class: e.prepared.length ? "" : "main", onclick: () => run(() => pickAspects(now, st, s)) }, "Add an enchantment")),
      stack && h("label", { class: "field" }, h("span", {}, "How many in the stack"), stack, h("small", { class: "warning" }, "The basin charges the gold for every one of them. Assembly Templates are only in the PC version for now.")),
      e.rune.has ? h("p", { class: "small" }, h("b", {}, "Rune: "), e.rune.has) :
        select("Put a crafted rune on it", String(e.rune.tier), e.rune.options, v => { st.rune = +v; again(); }, [`The motes it adds, and the level the item then needs. It takes ${e.rune.kind}.`]),
      e.script && [tick(e.script.known, `${w.on ? "The crafter" : "My character"} knows a ${e.script.name} language`, v => edit("reads_rune", e.script.name, v)),
        h("p", { class: "dim small" }, `Without one, the rune gives no motes. Any of: ${e.script.langs}.`)],
      h("h2", {}, "Who enchants it"),
      select("Your level now", String(e.level), Array.from({ length: e.last }, (_, i) => String(i + 1)), v => { numberNewer = false; edit("enchant_level", +v); },
        ["Pick the level your character is in game, to see what you can enchant now. It's saved with the build."]),
      tick(w.on, "Someone else enchants it", v => crafter({ on: v })),
      w.on ? [h("label", { class: "field" }, h("span", {}, "Their level"), level), select("Their Dweomercraft tier", String(w.tier), ["0", "1", "2", "3"], v => crafter({ tier: +v })),
        w.tier > w.max && h("p", { class: "warning small" }, `At level ${w.level} the highest tier is ${w.max}, so that's what counts.`),
        tick(w.improved, "They have Improved Dweomercrafting (reads every rune)", v => crafter({ improved: v }))] :
        [h("p", { class: "small" }, "You: " + w.you), w.why.map(part)],
      h("details", { open: opened.has("motes"), ontoggle: remember("motes") }, h("summary", {}, h("b", {}, "Free motes before this"), String(e.free)), h("div", {}, e.cap.map(part)))],
    foot: [h("button", { class: "main", disabled: !e.ready, onclick: () => run(async () => {
      const no = await ask("do:enchant", ...now());
      if (no) return toast(no);
      back();
      await changed();
      await done();
      toast("Enchanted. The new lines are in the item's properties.");
    }) }, "Enchant it")] };
  });
}
const pickAspects = (now, st, bench) => sheet(async s => {
  const a = await ask("aspects", ...now());
  const add = p => run(async () => {
    if (p.bad) return toast("Can't add: " + p.bad + ".");
    st.list.push([p.label, p.choice]);
    await s.draw();
    await bench.draw();
    toast(p.warn || `Added ${p.choice || p.label.split(": ")[0]} ${p.choice ? p.name : ""}`.trim() + ".", p.warn ? 7000 : 2000);
  });
  const look = p => p.bad || p.motes > a.left ? "dim" : "";
  return { title: a.left < 0 ? `${motes(-a.left)} too many` : `${motes(a.left)} left`, body: [
    a.groups.map(g => h("details", { open: opened.has("aspect " + g.group), ontoggle: remember("aspect " + g.group) },
      h("summary", {}, h("b", { class: g.motes[0] > a.left ? "dim" : "" }, g.group), g.motes.length > 1 ? `${g.motes[0]} to ${g.motes.at(-1)} motes` : motes(g.motes[0])),
      h("div", {}, g.note && h("p", { class: "dim small" }, g.note[0].toUpperCase() + g.note.slice(1) + "."),
        g.rows.map(r => r.picks.length === 1 ? h("button", { class: "spell plain pick", onclick: () => add(r.picks[0]) },
          h("span", { class: "grow " + look(r.picks[0]) }, r.what, r.picks[0].bad && h("small", {}, r.picks[0].bad)), h("span", { class: "dim" }, r.what === r.picks[0].name ? motes(r.picks[0].motes) : `${r.picks[0].name}, ${motes(r.picks[0].motes)}`)) :
          h("div", { class: "spell" }, h("span", { class: "grow pad" }, r.what, r.picks.every(p => p.bad) && h("small", {}, r.picks[0].bad)),
            r.picks.map(p => h("button", { class: look(p), "aria-label": `${r.what} ${p.name}, ${motes(p.motes)}`, onclick: () => add(p) }, p.name.replace("Level ", ""))))))))],
  foot: [h("button", { class: "main", onclick: back }, "Done")] };
}, { live: false });

// ---------------------------------------------------------------- Buffs
const opened = new Set(["Hit points", "Problems"]);
const remember = key => e => buffQuery && e.target.dataset.key ? null : opened[e.target.open ? "add" : "delete"](key);
let onlyMine = false, buffQuery = "";

async function drawBuffs() {
  const b = await read("buffs");
  const cl = h("input", { type: "number", inputmode: "numeric", min: 1, max: 40, value: b.cl, placeholder: String(b.auto), onchange: () => edit("buff_level", cl.value) });
  const mine = h("input", { type: "checkbox", onchange: () => run(() => { onlyMine = mine.checked; return redraw(); }) });
  mine.checked = onlyMine;
  const tickRow = (r, what) => {
    const box = h("input", { type: "checkbox", disabled: r.can === false && !r.on, onchange: () => what === "debuff" ? edit(what, r.name) : edit(what, r.name, box.checked) });
    box.checked = r.on;
    return h("label", { class: "tick" }, box, h("span", {}, r.label || r.name, r.from && h("span", { class: r.own ? "ok small" : "dim small" }, "  " + r.from),
      h("div", { class: "dim small" }, r.text, r.replaced && h("span", { class: "warning" }, " (replaced by a later one)"))));
  };
  const foeKey = "Debuffs on the enemy", restKey = "Only for other classes", foeRows = b.foe ? b.foe.rows.filter(r => r.on || !onlyMine || r.own) : [];
  const fold = (key, head, ...body) => h("details", { "data-key": key, open: opened.has(key), ontoggle: remember(key) }, h("summary", {}, h("b", {}, key), head), h("div", {}, body));
  const q = h("input", { type: "search", value: buffQuery, placeholder: "Search buffs and debuffs", "aria-label": "Search buffs and debuffs", autocomplete: "off", oninput: () => { buffQuery = q.value.trim().toLowerCase(); look(); } });
  /** A search shows the lines that match, in every group, open or not. */
  const look = () => { for (const d of page.querySelectorAll("details[data-key]")) {
    const all = d.dataset.key.toLowerCase().includes(buffQuery);
    let some = all;
    for (const r of d.querySelectorAll("label.tick")) { r.hidden = !all && !r.textContent.toLowerCase().includes(buffQuery); some ||= !r.hidden; }
    d.hidden = !some;
    d.open = buffQuery ? some : opened.has(d.dataset.key);
  } };
  const song = h("input", { type: "number", inputmode: "numeric", min: 1, max: 30, value: b.song, onchange: () => edit("song_level", song.value) });
  const petOn = b.companion.filter(r => r.on && !r.replaced), petKey = "Animal companion buffs";
  const page = h("div", {}, q, h("label", { class: "field" }, h("span", {}, "Caster level (blank: your own)"), cl),
    h("label", { class: "tick" }, mine, "Only what this build can cast or use"),
    cols(b.groups.map(g => {
      const rows = g.rows.filter(r => r.on || !onlyMine || (r.can && (r.own || !r.from)));
      const on = g.rows.filter(r => r.on);
      return rows.length > 0 && h("details", { "data-key": g.name, open: opened.has(g.name), ontoggle: remember(g.name) },
        h("summary", {}, h("b", {}, g.name), on.length ? `${on.length} on` : "", on.length > 0 && h("small", { class: "names" }, on.map(r => r.label).join(", "))),
        h("div", {}, g.name === b.friends && h("label", { class: "field" }, h("span", {}, "A friend's Bard Song: sung at level"), song), rows.map(r => tickRow(r, "buff"))));
    }),
    [h("details", { open: opened.has("Potions"), ontoggle: remember("Potions") }, h("summary", {}, h("b", {}, "Ability potions"), b.potions.filter(p => p[1]).map(([a, v]) => `${a} +${v}`).join(", ")),
      h("div", {}, b.potions.map(([a, v]) => h("div", { class: "line" }, h("span", { class: "grow" }, a), stepper(v, a, n => edit("potion", a, n), 0, 12))))),
    b.companion.length > 0 && h("details", { "data-key": petKey, open: opened.has(petKey), ontoggle: remember(petKey) },
      h("summary", {}, h("b", {}, "Animal companion"), petOn.length ? `${petOn.length} on` : "", petOn.length > 0 && h("small", { class: "names" }, petOn.map(r => r.name).join(", "))),
      h("div", {}, b.companion.map(r => tickRow(r, "companion_buff")), b.companion_notes.split("\n\n").map(x => h("p", { class: "dim small" }, x)))),
    foeRows.length > 0 && fold(foeKey, b.foe.sum, b.foe.effective && h("p", { class: "ok small" }, b.foe.effective), foeRows.map(r => tickRow(r, "debuff")),
      h("div", { class: "buttons" }, h("button", { onclick: () => run(openDebuffs) }, b.foe.other ? `Anything else: ${b.foe.other}` : "Anything else…")), h("p", { class: "dim small" }, b.foe.note)),
    !onlyMine && b.rest.length > 0 && fold(restKey, "", b.rest.map(r => tickRow(r, "buff"))),
    h("h2", {}, "Custom buffs"),
    b.custom.map((c, i) => {
      const box = h("input", { type: "checkbox", "aria-label": c.name, onchange: () => edit("custom", i, c.name, c.text, box.checked) });
      box.checked = c.on;
      return h("div", { class: "row" }, box, h("button", { class: "plain grow", onclick: () => run(() => customBuff(i, c)) }, c.name, h("small", {}, c.text)));
    }),
    h("div", { class: "buttons" }, h("button", { onclick: () => run(() => customBuff(null, { name: "", text: "", on: true })) }, "Add a custom buff…"),
      h("button", { onclick: () => edit("no_buffs") }, "Clear all buffs"))]));
  if (buffQuery) look();
  return [page];
}

async function customBuff(i, c) {
  const name = h("input", { value: c.name, maxlength: 80 }), text = h("textarea", { rows: 5, value: c.text, placeholder: "+2 Attack Bonus\n+4 dodge AC\nStr +4" });
  const read = h("div");
  let job;
  async function readings() {
    const lines = await ask("custom_lines", text.value);
    read.replaceChildren(...lines.map(([a, b, how]) => h("p", { class: "small" },
      h("span", { class: { ok: "ok", words: "warning", bad: "error" }[how] }, { ok: "✓ ", words: "? ", bad: "✗ " }[how]), a, h("span", { class: "dim" }, " → " + b))));
  }
  text.addEventListener("input", () => { clearTimeout(job); job = setTimeout(() => run(readings), 400); });
  const addLine = line => { text.value = text.value.replace(/\s+$/, "") + (text.value.trim() ? "\n" : "") + line; run(readings); };
  await readings();
  await sheet(() => ({ title: i === null ? "New custom buff" : "Custom buff", body: [h("label", { class: "field" }, h("span", {}, "Name"), name),
    h("label", { class: "field" }, h("span", {}, "What it does, written like item properties"), text),
    h("div", { class: "buttons" }, h("button", { onclick: () => run(() => openProperty("Buff", addLine)) }, "Add property…")), read],
  foot: [i !== null && h("button", { class: "danger", onclick: () => { back(); edit("custom", i, "", "", false); } }, "Remove"),
    h("button", { class: "main", onclick: () => { back(); edit("custom", i, name.value, text.value, c.on); } }, "Save")] }), { live: false });
}

// ---------------------------------------------------------------- Numbers
let numberLevel = null;
let numberNewer = false;        // picked after the Enchanter's level: then the Enchanter starts there
const part = ([what, v]) => /^[+-]?\d+%?$/.test(v) ? h("div", { class: "part" }, h("b", {}, v), h("span", {}, what)) : h("div", { class: "part words" }, what + ": " + v);

/** The animal companion's card: pick yours, see its numbers, or fold it away (remembered on this device). */
function petCard(c) {
  if (!c) return null;
  const folded = localStorage.getItem("bb.petcard") === "folded";
  return h("details", { class: "pet", open: !folded, ontoggle: e => localStorage.setItem("bb.petcard", e.target.open ? "open" : "folded") },
    h("summary", {}, h("b", {}, "Animal companion"), h("span", { class: "dim" }, c.animal || `level ${c.level}`)),
    h("div", {}, select("Yours", c.animal, [["", "Pick yours"], ...c.animals.map(a => [a, a])], v => edit("companion", { animal: v })),
      c.tiles.length > 0 && h("div", { class: "chips" }, c.tiles.map(([a, b]) => h("div", {}, h("b", {}, b), h("small", {}, a)))),
      c.foes.map(([who, seq, dmg]) => h("p", { class: "small" }, h("span", { class: "dim" }, `${who}: `), h("b", {}, seq), `, ${dmg} damage`)),
      h("p", { class: "dim small" }, `Level ${c.level}${c.training ? ", " + c.training : ""}.`),
      h("p", { class: "dim small" }, c.buffs), c.foe_note && h("p", { class: "dim small" }, c.foe_note),
      c.warning && h("p", { class: "warning small" }, "Bugged in the game right now: these are its real numbers."),
      h("button", { onclick: () => run(openCompanions) }, "Compare all nine…")));
}

async function drawNumbers() {
  const n = await read("numbers", numberLevel);
  if (!n.last) return [h("p", { class: "dim" }, "Pick classes first, on the Levels tab.")];
  if (numberLevel > n.last) numberLevel = null;
  const levels = [["", `Full build (level ${n.last})`], ...Array.from({ length: n.last }, (_, i) => [String(i + 1), `Level ${i + 1}`])];
  return [select(`Numbers ${n.with}, at`, String(numberLevel ?? ""), levels, v => run(() => { numberLevel = v ? +v : null; numberNewer = !!v; return redraw(!big.matches); })),
    n.not_worn.map(x => h("p", { class: "error small" }, "Not worn yet: " + x)),
    h("div", { class: "chips" }, n.chips.map(([a, b]) => h("div", {}, h("b", {}, String(b)), h("small", {}, a)))),
    petCard(n.companion),
    h("div", { class: "buttons" }, h("button", { onclick: () => run(openGoals) }, "Goals"), h("button", { onclick: () => run(() => openRaise("AB")) }, "What could raise this?"),
      h("button", { onclick: () => run(() => openCompare()) }, "Compare")),
    n.blocks.map(block), h("p", { class: "dim small" }, `${TAP} a line to see where its number comes from.`)];
}

function block(b) {
  const inside = [b.parts.map(part), b.notes.map(x => h("p", { class: "dim small" }, x))];
  if (b.goals) inside.unshift(b.goals.map(g => g.now >= g.goal ? h("p", { class: "ok" }, `✓ ${g.name} ${g.now} (goal ${g.goal})`) :
    h("button", { class: "row", onclick: () => run(() => openRaise(g.key)) }, h("span", { class: "grow" }, h("span", { class: "error" }, `✗ ${g.name} ${g.now}: ${g.goal - g.now} short of ${g.goal}`),
      h("small", {}, "What could raise this?")), "›")));
  if (b.groups) inside.unshift(b.groups.map(([what, total, parts]) => [h("h2", {}, `${what} ${total}`), parts.map(part)]));
  if (b.damage) inside.push(damage(b.damage));
  if (b.round) inside.push(round(b.round));
  if (b.foe) inside.unshift(foe(b.foe));
  if (b.raises) inside.push(h("button", { class: "link", onclick: () => run(() => openRaise(b.raises)) }, "What could raise this?"));
  if (b.choice) inside.push(h("button", { class: "link", onclick: () => run(() => choose(b.choice)) }, b.choice_text));
  return h("details", { open: opened.has(b.title), ontoggle: remember(b.title) }, h("summary", {}, h("b", {}, b.title), b.total || (b.round ? h("span", { class: "info" }, "set AC and concealment") : b.foe ? h("span", { class: "info" }, "set the enemy's AB") : ""),
    b.damage && h("small", {}, `${b.damage.dice}, ${b.damage.average}`)), h("div", {}, inside));
}
const damage = d => [h("h2", {}, "Damage " + d.dice), h("p", { class: "small" }, d.average), d.parts.map(part),
  d.lines.some(x => x.tick) && h("p", { class: "dim small" }, "Tick the lines that apply:"),
  d.lines.map(x => {
    if (!x.tick) return h("p", { class: "dim small" }, x.text);
    const box = h("input", { type: "checkbox", onchange: () => edit("pick_damage", d.key, x.tick) });
    box.checked = x.on;
    return h("label", { class: "tick" }, box, x.text);
  })];
function round(r) {
  const boxes = r.modes.map(m => { const c = h("input", { type: "checkbox", onchange: send }); c.checked = m.on; return c; });
  const ac = h("input", { type: "number", inputmode: "numeric", min: 1, max: 200, value: r.ac ?? "", placeholder: "such as 45", onchange: send });
  let conceal = r.conceal;
  function send() { edit("round", +ac.value || null, r.modes.filter((m, i) => boxes[i].checked).map(m => m.name), conceal); }
  return [h("label", { class: "field" }, h("span", {}, "Target's AC"), ac),
    select("Target's concealment", r.conceal, r.levels, v => { conceal = +v; if (ac.value) send(); }), r.blind && h("p", { class: "small" }, r.blind), debuffButton(r.debuffs),
    r.modes.map((m, i) => h("label", { class: "tick" }, boxes[i], `${m.name} (${m.less} to hit)`)),
    r.attacks.length > 0 && h("div", { class: "scroll" }, h("table", {}, h("tr", {}, ["Attack", "AB", "Hits", "Crits", "Average"].map(x => h("th", {}, x))),
      r.attacks.map(a => h("tr", {}, a.map(x => h("td", {}, x))))))];
}
const debuffButton = on => h("div", { class: "buttons" }, h("button", { onclick: () => run(openDebuffs) }, on ? `Debuffs: ${on}` : "Debuffs on the enemy"));
/** What you or a friend put on the enemy to lower their AC and AB. */
const openDebuffs = () => sheet(async () => {
  const level = numberNewer ? numberLevel : null, d = await ask("debuffs", level);
  const extra = (label, v) => { const e = h("input", { type: "number", inputmode: "numeric", min: 0, max: 50, value: v || "", placeholder: "0", onchange: () => edit("debuff_extra", +ac[1].value || 0, +ab[1].value || 0) }); return [h("label", { class: "field" }, h("span", {}, label), e), e]; };
  const ac = extra("Anything else: off their AC", d.ac), ab = extra("Anything else: off their AB", d.ab);
  const list = own => d.rows.filter(r => r.own === own).map(r => {
    const box = h("input", { type: "checkbox", onchange: () => edit("debuff", r.name, level) });
    box.checked = r.on;
    return h("label", { class: "tick" }, box, h("span", { class: "grow" }, r.name + " ", h("small", {}, `${r.worth}. ${r.about}`)));
  });
  return { title: "Debuffs on the enemy", body: [h("p", { class: "dim small" }, "Lower AC makes you hit more often, and lower AB makes them hit you less. Your own AC and AB don't change."),
    h("p", {}, h("b", {}, d.sum ? "Together: " + d.sum : "Nothing on the enemy yet.")),
    d.rows.some(r => r.own) && [h("h2", {}, "From your build"), list(true)], h("h2", {}, "From a friend, at their best"), list(false), ac[0], ab[0], h("p", { class: "dim small" }, d.note)],
  foot: [h("button", { class: "main", onclick: back }, "Done")] };
});
const foe = f => [h("label", { class: "field" }, h("span", {}, "Enemy's AB"),
  h("input", { type: "number", inputmode: "numeric", min: 1, max: 200, value: f.ab ?? "", placeholder: "such as 50", onchange: e => edit("enemy_ab", +e.target.value || null) })), debuffButton(f.debuffs),
  f.rows.length > 0 && h("div", { class: "scroll" }, h("table", {}, h("tr", {}, ["Their AB", "Hits you", "With Blind-Fight"].map(x => h("th", {}, x))),
    f.rows.map(a => h("tr", {}, a.map(x => h("td", {}, x))))))];
const choose = what => sheet(async () => ({ title: "Choose", body: (await ask("choice", what)).map(f => select(f.label, f.value, f.options, v => edit("choice", f.key, v))),
  foot: [h("button", { class: "main", onclick: back }, "Done")] }));

// ---------------------------------------------------------------- goals
// Searches try hundreds of changes, so they run in a second Python: the screens keep working, and a search can be
// stopped. It's kept a while for the next search, then closed to give the phone its memory back.
let helper = null, helperJob, searching = 0;
function stopSearch() { searching++; helper?.stop(); helper = null; }
async function search(said, name, ...args) {
  if (helper?.busy) stopSearch();
  clearTimeout(helperJob);
  const mine = ++searching;
  const py = helper ||= startPython(text => py.said(text));
  py.said = text => mine === searching && said(text);
  py.busy = true;
  py.ready.catch(() => {});                       // ask() says what went wrong
  const awake = await navigator.wakeLock?.request("screen").catch(() => null);      // a sleeping phone stops the search
  try {
    await py.ask("load", await ask("dump"));
    if (mine !== searching) return null;
    const got = await py.ask(name, ...args);
    return mine === searching ? got : null;
  } catch (e) {
    if (py === helper) stopSearch();               // the next search starts afresh
    throw e;
  } finally {
    py.busy = false;
    awake?.release();
    if (py === helper) helperJob = setTimeout(() => { if (!py.busy && !sheets.some(s => s.searches)) stopSearch(); }, 120000);
  }
}
/** Use what a search found, and go back to the Numbers tab. */
const useFound = (i, said) => run(async () => {
  const build = await helper.ask("found", i), deep = sheets.length;
  await ask("do:apply", build);
  while (sheets.length) dropSheet();
  history.go(-deep);
  await changed();
  toast(said + " The ↶ at the top puts it back.", 7000);
});
/** A sheet with a search in it: controls on top, then how far it is, then what it found. */
async function searchSheet(title, controls, foot) {
  const out = h("div");
  const s = await sheet(() => ({ title, body: [controls, out], foot }), { live: false });
  s.searches = true;
  s.closed = () => { if (helper?.busy) stopSearch(); };
  return async (draw, name, ...args) => {
    const said = h("p", {}, "Getting ready…");
    out.replaceChildren(h("div", { class: "busy" }, h("i"), said), h("p", { class: "dim small" }, (touch ? "This can take a minute on a phone. " : "This can take a while. ") + "Going back stops it."));
    try {
      const got = await search(text => { said.textContent = text; }, name, ...args);
      if (got) out.replaceChildren(...draw(got).flat(9).filter(Boolean));
      return got;
    } catch (e) { out.replaceChildren(h("p", { class: "error" }, "The search stopped: " + e.message)); }
  };
}

async function openGoals() {
  let g = await ask("goals"), now = {};
  const boxes = {}, marks = {}, note = h("p", { class: "dim small" });
  const full = h("input", { type: "checkbox", onchange: () => run(async () => { now = {}; g = await ask("goals", full.checked); keep(); look(); }) });
  full.checked = g.full;
  const wanted = () => Object.fromEntries(Object.entries(boxes).map(([k, b]) => [k, Math.round(+b.value) || 0]));
  const keep = () => edit("goals", wanted(), full.checked);
  function look() {
    for (const r of g.rows) {
      const goal = Math.round(+boxes[r.key].value) || 0, m = marks[r.key];
      m.className = !goal || r.now == null ? "dim" : r.now >= goal ? "ok" : "error";
      m.textContent = r.now == null ? "" : `now ${r.now}` + (!goal ? "" : r.now >= goal ? " ✓" : `, ${goal - r.now} short`);
    }
    note.textContent = !g.ready ? "Pick classes to see where the build is now." : g.weapon ? `No weapon on the Gear tab, so AB counts a plain ${g.weapon}.` : "";
  }
  const rows = g.rows.map(r => {
    boxes[r.key] = h("input", { type: "number", inputmode: "numeric", min: 0, max: 9999, value: r.goal ?? "", placeholder: "–", "aria-label": r.name, style: "width:84px;text-align:center", oninput: look, onchange: keep });
    return h("label", { class: "row" }, h("span", { class: "grow" }, r.name, marks[r.key] = h("small", {})), boxes[r.key]);
  });
  look();
  await sheet(() => ({ title: "Goals", body: [h("p", { class: "dim small" }, "Type the numbers you want at the end of the build. Leave the rest blank."), rows,
    h("label", { class: "tick" }, full, h("span", {}, "Assume +12 to every ability", h("div", { class: "dim small" }, "The most gear and buffs can give: for planning before your gear is in."))), note,
    h("p", { class: "dim small" }, "AC in Expertise uses Improved Expertise if the build has it. It costs AB while it's on.")],
  foot: [h("button", { class: "main", onclick: () => run(() => {
    if (!Object.values(wanted()).some(Boolean)) return toast("Type a goal first.");
    return openPlan(g);
  }) }, "Find a plan")] }), { live: false });
}

async function openPlan(g) {
  const uses = g.uses.map(([k, text, on]) => { const c = h("input", { type: "checkbox" }); c.checked = on; return [k, c, h("label", { class: "tick" }, c, text)]; });
  const button = h("button", { class: "main", onclick: () => find() }, "Find a plan");
  const use = h("button", { class: "main", hidden: true, onclick: () => useFound(0, "Plan applied.") }, "Use this plan");
  const go = await searchSheet("Reach your goals", [h("p", { class: "dim small" }, "The plan may change:"), uses.map(u => u[2]),
    h("p", { class: "dim small" }, "It's a good plan, not the only one. Class levels take longest to try. " + g.not_covered)], [button, use]);
  async function find() {
    use.hidden = true;
    button.className = "";
    button.textContent = "Look again";
    const got = await go(planLines, "reach", uses.filter(u => u[1].checked).map(u => u[0]));
    if (got) use.hidden = !got.steps.length;
  }
}
function planLines(p) {
  const n = p.goals.length;
  return [h("h2", {}, p.already ? "Your build already reaches every goal" : p.met === n ? (n > 1 ? `This plan reaches all ${n} goals` : "This plan reaches your goal") :
    p.steps.length ? `The closest it found: ${p.met} of ${n} goals` : "Nothing found that brings the goals closer together"),
  p.goals.map(g => h("p", { class: g.now >= g.goal ? "ok" : "error" }, `${g.now >= g.goal ? "✓" : "✗"} ${g.name}: ${g.was}${g.now !== g.was ? " → " + g.now : ""} (goal ${g.goal}${g.now >= g.goal ? "" : `, ${g.goal - g.now} short`})`)),
  h("p", { class: "dim small" }, p.about),
  p.steps.length > 0 && h("h2", {}, "The plan"),
  p.steps.map((o, i) => h("div", { class: "row" }, h("span", { class: "lv" }, String(i + 1)), h("span", { class: "grow" }, h("b", {}, o.title), h("small", {}, o.cost),
    o.others && h("small", {}, "Changes " + o.others), o.notes && h("small", {}, "Note: " + o.notes)))),
  p.clashes.length > 0 && h("h2", {}, "What stands in the way"),
  p.clashes.map(c => [h("p", { class: "error" }, `${c.name} is ${c.short} short`), c.lines.length ? c.lines.map(x => h("p", { class: "small" }, x)) :
    h("p", { class: "dim small" }, "Nothing Build Buddy tries raises it any further. Better gear, or more boxes ticked above, might.")])];
}

async function openRaise(key) {
  const g = await ask("goals"), names = g.raises;
  const full = h("input", { type: "checkbox", onchange: () => find() });
  const ac = h("input", { type: "number", inputmode: "numeric", min: 1, max: 200, value: g.ac, onchange: () => find() });
  let conceal = g.conceal;
  const target = h("div", {}, h("label", { class: "field" }, h("span", {}, "Target's AC"), ac), select("Target's concealment", conceal, g.levels, v => { conceal = +v; find(); }));
  full.checked = g.full;
  const which = select("Raise", key, names, v => { key = v; find(); });
  const go = await searchSheet("What could raise this?", [which, target, h("label", { class: "tick" }, full, "Assume +12 to every ability from gear and buffs")], null);
  const find = () => { target.hidden = key !== "DPR"; return go(r => raiseLines(r, g.not_covered), "raising", key, full.checked, +ac.value || null, conceal); };
  find();
}
function raiseLines(r, not) {
  const enough = r.groups.some(([, rows]) => rows.some(o => o.enough));
  return [h("h2", {}, `${r.name} now: ${r.now}`, r.goal && h("span", { class: r.now >= r.goal ? "ok" : "error" }, r.now >= r.goal ? `goal ${r.goal} ✓` : `${r.goal - r.now} short of ${r.goal}`)),
    h("p", { class: "dim small" }, r.about),
    h("p", { class: "dim small" }, r.groups.length ? "Each gain is for that change alone: they don't all add up." + (enough ? " Green ones reach your goal by themselves." : "") : "Nothing found that raises it without breaking a rule."),
    r.groups.map(([name, rows]) => [h("h2", {}, name), rows.map(o => h("button", { class: "row", onclick: () => run(() => showOption(o)) },
      h("b", { class: "lv " + (o.enough ? "ok" : "") }, `+${o.gain}`), h("span", { class: "grow" }, h("span", { class: o.enough ? "ok" : "" }, o.title), h("small", {}, o.cost)), "›"))]),
    h("p", { class: "dim small" }, not)];
}
const showOption = o => sheet(() => ({ title: `+${o.gain}  ${o.title}`, body: [h("p", {}, h("b", {}, "Takes: "), o.cost + "."),
  o.others && h("p", {}, h("b", {}, "Also changes: "), o.others + "."), o.notes && h("p", {}, h("b", {}, "Note: "), o.notes + ".")],
foot: [h("button", { class: "main", onclick: () => useFound(o.i, `Applied: ${o.title}.`) }, "Try it")] }), { live: false });

// ---------------------------------------------------------------- Problems
const GITHUB = "https://github.com/Venassap/build-buddy";
const openProblems = () => sheet(async () => {
  const all = await ask("problems");
  return { title: "Problems", body: all.length ? [problemList(all)] : [h("p", { class: "ok" }, "✓ No problems found.")] };
});
const problemList = all => [all.some(x => x.fix) && h("div", { class: "buttons" }, h("button", { onclick: () => run(openFix) }, "Find me a legal fix")),
  all.map(x => h("button", { class: "row", onclick: () => run(() => x.go ? toTab(x.go) : openLevel(x.lv)) },
    h("span", { class: "lv" }, x.go ? "" : String(x.lv)), h("span", { class: "mark " + x.kind }, MARK[x.kind]), h("span", { class: "grow" }, x.text)))];
/** The "Next" line over Character and Levels: the one thing to do next, and a tap that goes there. */
const nextLine = async () => {
  const x = await read("next"), say = { error: `✗ ${x.text}.`, step: `Next: ${x.text[0].toLowerCase()}${x.text.slice(1)}.`,
    look: `All filled in. Worth a look: ${x.text}.`, done: "✓ Your build is complete, and no problems found." }[x.kind];
  const there = async () => {
    if (x.slot) return pickFeat(x.level, x.slot);
    if (!x.go) return openLevel(x.level);
    await toTab(x.go);
    run(() => {                                   // after the tab is drawn: taps run one after another
      const at = x.go === "character" && document.querySelector(`main [data-at="${x.where}"]`);
      if (at) { at.scrollIntoView({ block: "center" }); at.classList.add("here"); setTimeout(() => at.classList.remove("here"), 1500); }
    });
  };
  return h("div", { class: "next" }, h("span", { class: "grow" }, h("b", { class: { error: "error", look: "warning", done: "ok" }[x.kind] || "" }, say),
    x.more > 0 && h("small", {}, `Then ${x.more} more thing${x.more > 1 ? "s" : ""} to do.`)),
    x.kind !== "done" && h("button", { class: "main", onclick: () => run(there) }, "Take me there"));
};
/** Close what's open and show a tab: where a problem that isn't on a level is put right. */
const toTab = async key => { await closeAll(); go(key); };
/** What the importer's repairs would change in this build; applied as one change, so Undo puts it all back. */
async function openFix() {
  const f = await ask("legal_fix");
  if (!f.changes.length) return sheet(() => ({ title: "Find me a legal fix", body: [h("p", {}, h("b", {}, "No automatic fix found.")),
    h("p", { class: "dim small" }, "What's left needs your choice: a different feat, more of a score, another class split. " + TAP + " a problem in the list to go to its level.")] }), { live: false });
  await sheet(() => ({ title: "Find me a legal fix", body: [h("p", {}, `Errors: ${f.before} now, ${f.after ? f.after + " left" : "none left"} after these changes:`),
    f.changes.map(c => h("p", { class: "small" }, "• " + c)), f.after > 0 && h("p", { class: "dim small" }, "The rest need your choice.")],
  foot: [h("button", { class: "main", onclick: () => run(async () => { await closeSheet(); edit("legal_fix"); toast("Changed. Undo puts it all back."); }) }, "Apply these changes")] }), { live: false });
}

// ---------------------------------------------------------------- your builds, and sharing
/** A button that asks for a build's file and hands the build over: got(build, what to say about it). */
function openFile(text, got) {
  const file = h("input", { type: "file", hidden: true, accept: ".json,.xlsx,.csv,.tsv,application/json,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", onchange: () => run(async () => {
    const f = file.files[0];
    file.value = "";
    if (!f) return;
    if (f.size > 1e7) throw new Error("That file is too big to be a build.");
    if (/\.(xls|xlsx|xlsm|ods|csv|tsv)$/i.test(f.name)) return openSpreadsheet(f, got);
    let build;
    try { build = JSON.parse(await f.text()); } catch (e) { throw new Error("That file isn't a Build Buddy build."); }
    await got(build);
  }) });
  return [h("button", { onclick: () => file.click() }, text), file];
}
const base64 = bytes => { let s = ""; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768)); return btoa(s); };
const openSpreadsheet = async (f, got) => pickTab(await ask("read_sheet", f.name, base64(new Uint8Array(await f.arrayBuffer()))), got);
/** A Google Sheets link's whole sheet, as bytes (Google lets pages download shared sheets). */
async function fetchSheet(url, what) {
  let r;
  try { r = await fetch(url); } catch (e) { throw new Error("Couldn't reach Google Sheets. Are you online?"); }
  const bytes = new Uint8Array(await r.arrayBuffer());
  if (!r.ok || bytes[0] !== 0x50 || bytes[1] !== 0x4b) throw new Error(what);
  return bytes;
}
async function pickTab(tabs, got) {
  const take = async i => { const x = await ask("sheet_build", i); await got(x.build, x.say); };
  if (tabs.length === 1) return take(0);
  await sheet(() => ({ title: "Which build?", body: [h("p", { class: "dim small" }, "That spreadsheet has several builds in it, one on each tab."),
    tabs.map(([name, n], i) => h("button", { class: "row", onclick: () => run(async () => { await closeSheet(); await take(i); }) },
      h("span", { class: "grow" }, h("b", {}, name), h("small", {}, `${n} levels`)), "›"))] }), { live: false });
}
/** Go back one sheet, and wait until it's gone. */
const closeSheet = () => new Promise(ok => { addEventListener("popstate", ok, { once: true }); back(); });
function download(what, type, ending) {
  const a = h("a", { href: URL.createObjectURL(new Blob([what], { type })), download: (head.name.replace(/[\\/:*?"<>|]+/g, " ").trim() || "Build") + ending });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}
async function copyText(what, said) { try { await navigator.clipboard.writeText(what); toast(said); } catch (e) { toast("Your browser didn't allow copying."); } }

/** A build from someone's spreadsheet: a Google Sheets link, cells copied and pasted, or a file. */
async function openImport(got) {
  const link = h("input", { type: "url", placeholder: "https://docs.google.com/spreadsheets/...", autocomplete: "off" });
  const cells = h("textarea", { rows: 6, placeholder: "Select the build's cells in the sheet, copy them, and paste them here." });
  const fetchIt = () => run(async () => {
    const url = await ask("sheet_url", link.value);
    toast("Fetching the sheet…");
    const bytes = await fetchSheet(url, "Google Sheets didn't send the sheet. Is it shared as \"Anyone with the link\"?");
    await pickTab(await ask("read_sheet", "Google sheet.xlsx", base64(bytes)), got);
  });
  await sheet(() => ({ title: "Import a spreadsheet", body: [
    h("p", { class: "dim small" }, "Every builder lays out their sheet differently, so this is best effort: an unusual layout may come in with gaps or mistakes. Anything Build Buddy can't read goes in the build's Notes. Always check the result against the sheet."),
    h("h2", {}, "A Google Sheets link"), h("label", { class: "field" }, h("span", {}, "Link (the sheet must be shared as \"Anyone with the link\")"), link),
    h("button", { class: "main", onclick: fetchIt }, "Fetch it"),
    h("h2", {}, "Or paste the cells"), cells,
    h("button", { onclick: () => run(async () => {
      if (/docs\.google\.com\/spreadsheets/.test(cells.value) && !cells.value.trim().includes("\n")) { link.value = cells.value.trim(); return fetchIt(); }
      if (!cells.value.trim()) throw new Error("Paste the build's cells first.");
      await pickTab(await ask("read_pasted", cells.value), got);
    }) }, "Read the cells"),
    h("h2", {}, "Or open a file"), h("div", { class: "buttons" }, openFile("Open a file (.xlsx, .csv)", got)),
    h("p", { class: "dim small" }, "Build Buddy reads sheets laid out like the Build Compendium's: a row per level with its class, feats and ability increase. It also reads the race, starting stats, Gifts and skills when the sheet has them in the Compendium's places; otherwise set those yourself.")] }), { live: false });
}

const gotBuild = async (build, say) => { await openFromSheet(build); if (say) toast(say, 12000); };
const openBuilds = () => sheet(async s => {
  const all = Object.entries(store.list()).sort((a, b) => b[1].when - a[1].when);
  return { title: "Your builds", body: [
    h("div", { class: "buttons" }, h("button", { class: "main", onclick: () => run(() => openFromSheet(null)) }, "New build"),
      openFile("Open a file", gotBuild), h("button", { onclick: () => run(() => openImport(gotBuild)) }, "Import a spreadsheet"), h("button", { onclick: () => run(() => openCompendium()) }, "Browse the Compendium"),
      h("button", { onclick: () => run(openShare) }, "Share this build"), h("button", { onclick: () => run(() => openCompare()) }, "Compare this build")),
    all.map(([id, b]) => h("div", { class: "line" }, h("button", { class: "row grow", onclick: () => run(() => openFromSheet(store.get(id), id)) },
      h("span", { class: "grow" }, h("b", { class: id === current ? "ok" : "" }, b.name), h("small", {}, (b.classes || "No classes yet") + (id === current ? " · open now" : "")))),
    id !== current && h("button", { class: "icon", "aria-label": "Delete " + b.name, onclick: () => {
      if (confirm(`Delete "${b.name}" from this ${DEVICE}? This can't be undone.`)) { store.drop(id); run(() => s.draw()); } } }, "✕"))),
    themePicker(),
    h("p", { class: "dim small" }, `Builds are kept on this ${DEVICE}, in this browser. Clearing the browser's data removes them, so save the ones you care about as a file too (Share this build). The downloaded version opens the same files. Open a file also reads spreadsheets: ones Build Buddy made, or any .xlsx or .csv laid out like the Build Compendium.`),
    h("div", { class: "buttons" }, h("button", { onclick: () => run(openAbout) }, "Report a problem, and credits"))] };
});
const outside = (url, text) => h("a", { href: url, target: "_blank", rel: "noopener" }, text);
const openAbout = () => sheet(() => ({ title: "About Build Buddy", body: [
  h("p", { class: "warning small" }, "This is a test version: keep a copy of builds you care about."),
  h("h2", {}, "Something not right?"),
  h("p", {}, outside(GITHUB + "/issues", "Report it on GitHub"), " (needs a free GitHub account). Please send:"),
  h("ul", {}, h("li", {}, "your build: Share this build, then Copy a link,"), h("li", {}, "what Build Buddy says, and what the PGCC or the game says, ideally with a screenshot of the character sheet,"),
    h("li", {}, "for an item that isn't read right: its properties text.")),
  h("h2", {}, "The desktop version"), h("p", {}, "For Windows. It opens the same build files. ", outside(GITHUB + "/releases/latest", "Download it from GitHub"), "."),
  h("h2", {}, "Made with AI"), h("p", {}, "Claude Code, Anthropic's AI coding tool, wrote all of Build Buddy's code. Venassap runs the project: deciding what it should do, and testing it against real characters in the PGCC."),
  h("h2", {}, "Credits"),
  h("p", {}, "Rules and data: Arelith's game files, and the Arelith wiki and its editors. Builds: the Build Compendium Revamped, the Arelith Discord Build Compendium and the builders who wrote them. Item recipes: the Arelith wiki, via Arelith Buddy."),
  h("p", { class: "dim small" }, "Build Buddy is a fan-made planning aid, not an official Arelith tool. The PGCC is the final word on what's legal.")] }), { live: false });
/** Open a build from a sheet, and step back out of every sheet. */
async function openFromSheet(build, id = null) {
  const deep = sheets.length;
  await open(build, id);
  if (deep) history.go(-deep);
}

/** Pick a build from the Compendium: it opens, or goes to take(list, number). */
async function openCompendium(take) {
  let key = "top";
  const find = finder(q => ask("compendium", key, q), x => h("button", { class: "row", onclick: () => run(async () => {
    if (take) { back(); return take(key, x.i); }
    const deep = sheets.length;
    await ask("from_compendium", key, x.i);
    const build = await ask("dump");
    await open(build);
    history.go(-deep);
    toast("Compendium builds can be out of date: check the problems at the top.", 6000);
  }) }, h("span", { class: "grow" }, x.name, x.info && h("small", {}, x.info))), "Search a class or build");
  await find.ready;
  const top = await ask("top_saved"), said = h("p", { class: "dim small" }), more = h("div");
  const showTop = () => {
    said.textContent = key === "top" ? `Top-Rated builds saved ${top.saved || "never"}.` : "The older Build Compendium: it isn't updated any more.";
    more.replaceChildren(...(key === "top" ? [h("div", { class: "buttons" }, h("button", { onclick: () => run(update) }, "Update from Google Sheets"))] : []));
  };
  async function update() {
    if (!confirm("Download the Top-Rated builds again from Google Sheets? That's about 30 sheets, a few MB, so Wi-Fi is best.")) return;
    said.textContent = "Reading the build directory…";
    try {
      const links = await ask("top_links", base64(await fetchSheet(top.directory, "Google Sheets didn't send the build directory.")));
      let done = 0;
      const one = async ([label, sid, url]) => {
        await ask("top_add", label, sid, base64(await fetchSheet(url, `Google Sheets didn't send ${label} (is it still public?)`)));
        said.textContent = `Downloaded ${++done} of ${links.length} class sheets…`;
      };
      for (let i = 0; i < links.length; i += 4) await Promise.all(links.slice(i, i + 4).map(one));
      const [sheets, builds, text] = await ask("top_finish");
      try { localStorage.setItem("bb.top", text); } catch (e) { toast(`This ${DEVICE} is out of room to keep them: they last until you close the page.`, 8000); }
      Object.assign(top, await ask("top_saved"));
      showTop();
      said.textContent = `Updated: ${builds} builds from ${sheets} class sheets.`;
      find.body[0].dispatchEvent(new Event("input"));
    } catch (e) {
      said.textContent = `Couldn't update: ${e.message} The saved builds are unchanged.`;
    }
  }
  showTop();
  const which = select("List", key, [["top", "Top-Rated builds"], ["other", "Older builds"]], v => { key = v; showTop(); find.body[0].dispatchEvent(new Event("input")); });
  await sheet(() => ({ title: "Build Compendium", body: [which, said, more, find.body] }), { live: false });
}
/** Top-Rated builds this phone downloaded before: put back, unless the page came with newer ones. */
async function restoreTop() {
  const text = localStorage.getItem("bb.top");
  if (!text) return;
  try {
    const mine = (JSON.parse(text).saved || "").slice(0, 10), bundled = (await ask("top_saved")).saved;
    if (mine >= bundled) await ask("top_restore", text); else localStorage.removeItem("bb.top");
  } catch (e) { localStorage.removeItem("bb.top"); }
}

const b64 = bytes => btoa(Array.from(bytes, x => String.fromCharCode(x)).join("")).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const through = (data, stream) => new Response(new Blob([data]).stream().pipeThrough(stream));
async function makeLink() {
  const small = await through(JSON.stringify(await ask("dump")), new CompressionStream("deflate-raw")).arrayBuffer();
  return location.origin + location.pathname + "#b=" + b64(new Uint8Array(small));
}
async function readLink(code) {
  if (code.length > 60000) throw new Error("That link is too long to be a build.");
  const bytes = Uint8Array.from(atob(code.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
  const reader = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader();
  const parts = [];
  for (let size = 0; ;) {
    const { done, value } = await reader.read();
    if (done) break;
    if ((size += value.length) > 2e6) throw new Error("That link is too big to be a build.");
    parts.push(value);
  }
  return JSON.parse(await new Blob(parts).text());
}

async function openShare() {
  const first = await ask("share_text"), on = new Set(first.default), out = h("pre", {}, first.text || "Pick classes first.");
  let text = first.text;
  const boxes = first.parts.map(([k, label]) => {
    const c = h("input", { type: "checkbox", onchange: () => run(async () => { on[c.checked ? "add" : "delete"](k); text = (await ask("share_text", [...on])).text; out.textContent = text; }) });
    c.checked = on.has(k);
    return h("label", { class: "tick" }, c, label);
  });
  const asFile = () => run(async () => download(JSON.stringify(await ask("dump"), null, 1), "application/json", ".json"));
  await sheet(() => ({ title: "Share this build", body: [
    h("div", { class: "buttons" }, h("button", { onclick: () => run(async () => copyText(await makeLink(), "Link copied. It opens this build in Build Buddy.")) }, "Copy a link"),
      h("button", { onclick: asFile }, "Save as a file"),
      h("button", { onclick: () => run(openExport) }, "Make a spreadsheet")),
    h("h2", {}, "As text"), boxes, out],
  foot: [h("button", { class: "main", onclick: () => copyText(text, "Copied.") }, "Copy the text"),
    navigator.share && h("button", { onclick: () => navigator.share({ text }).catch(() => {}) }, "Send…")] }), { live: false });
}

async function openExport() {
  const x = await ask("sheet_parts"), on = new Set(x.default);
  try { const last = JSON.parse(localStorage.getItem("bb.sheet")); if (last) { on.clear(); last.forEach(k => on.add(k)); } } catch (e) { /* the usual ticks */ }
  const tick = p => {
    const c = h("input", { type: "checkbox", onchange: () => on[c.checked ? "add" : "delete"](p.key) });
    c.checked = on.has(p.key);
    return h("label", { class: "tick" }, c, h("span", {}, p.label, p.empty && h("span", { class: "dim" }, ` (${p.empty})`)));
  };
  await sheet(() => ({ title: "Make a spreadsheet", body: [
    h("p", { class: "dim small" }, "The build itself is always in, laid out like the Build Compendium. It opens in Excel and Google Sheets, and Build Buddy can open it again with its gear and buffs."),
    h("h2", {}, "On the Build tab"), x.parts.filter(p => p.first).map(tick), h("h2", {}, "More tabs"), x.parts.filter(p => !p.first).map(tick),
    !x.ready && h("p", { class: "warning small" }, "Pick classes first, on the Levels tab.")],
  foot: [h("button", { class: "main", disabled: !x.ready, onclick: () => run(async () => {
    localStorage.setItem("bb.sheet", JSON.stringify([...on]));
    const data = atob(await ask("make_sheet", [...on]));
    download(Uint8Array.from(data, c => c.charCodeAt(0)), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx");
    toast("Spreadsheet made: it's with your downloads.");
  }) }, "Save the spreadsheet")] }), { live: false });
}

// ---------------------------------------------------------------- start
$("builds").onclick = () => run(openBuilds);
$("problems").onclick = () => run(openProblems);
$("undo").onclick = () => run(async () => { if (sheets.some(x => !x.live)) await closeAll(); await ask("undo"); await changed(); });
$("redo").onclick = () => run(async () => { if (sheets.some(x => !x.live)) await closeAll(); await ask("redo"); await changed(); });

async function fromLink() {
  const code = location.hash.match(/^#b=([\w-]+)$/);
  if (!code) return false;
  history.replaceState(null, "", location.pathname);
  try {
    await open(await readLink(code[1]));
    toast("Opened the build from your link. It's kept with your builds.");
    return true;
  } catch (e) { toast("That link doesn't hold a build Build Buddy can read.", 7000); return false; }
}
addEventListener("hashchange", () => run(fromLink));

async function start() {
  history.replaceState(null, "");                 // after a reload no sheet is open
  const link = location.hash.startsWith("#b="), id = localStorage.getItem("bb.open");
  let kept = null;
  try { kept = JSON.parse(localStorage.getItem("bb.views")); } catch (e) { /* start without it */ }
  for (const b of document.querySelectorAll("header button, nav button")) b.disabled = true;
  if (!link && kept && kept.version === VERSION && kept.id === id) {
    views = kept.views;
    for (const b of $("nav").children) b.disabled = false;
    await drawHead();
    await redraw(true);
  } else {
    $("main").replaceChildren(h("div", { class: "wait" }, h("img", { src: "icon-192.png", alt: "" }), h("i"), h("p", { id: "step" }, "Starting…"), h("p", { class: "warning small" }, "Test version"),
      !localStorage.getItem("bb.started") && h("p", { class: "dim small" }, "The first time takes longer: it downloads Python, then keeps it for next time.")));
  }
  return finish(id);
}

// Wait for Python outside the queue of taps, so the screens can be changed meanwhile; then open the build for real.
function finish(id) {
  python.then(() => run(() => begin(id)), failed);
}
function failed(e) {
  views = null;
  $("main").replaceChildren(h("div", { class: "wait" }, h("p", { class: "error" }, "Build Buddy couldn't start."), h("p", { class: "small" }, e.message),
    h("p", { class: "dim small" }, "It needs internet the first time, and a browser that's up to date."), h("button", { class: "main", onclick: () => location.reload() }, "Try again")));
}

async function begin(id) {
  const looking = !!views;
  views = null;
  localStorage.setItem("bb.started", "1");
  for (const b of document.querySelectorAll("header button, nav button")) b.disabled = false;
  await restoreTop();
  if (await fromLink()) return;
  let build = null;
  try { build = id && store.get(id); } catch (e) { /* a broken save: start with a new build, the save stays */ }
  await open(build || null, build ? id : null, false, !looking);
  if (build) keepViews();
}
run(start);

// offline use; sw.js fetches the newest page whenever there's internet
navigator.serviceWorker?.register("sw.js");
navigator.storage?.persist?.();
