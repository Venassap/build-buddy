// Build Buddy's phone screens. All the rules are in Python (worker.js → phone.py): this file only draws and asks.
// Everything from a build is put on the page as text, never as HTML, because builds come from other people.
const $ = id => document.getElementById(id);
const MARK = { error: "✗", warning: "!", info: "i" };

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
  const worker = new Worker("worker.js?v=f50127f846ee", { type: "module" });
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
const VERSION = "f50127f846ee";
let views = null;
const read = (name, ...args) => views ? Promise.resolve(views[name]) : ask(name, ...args);
let viewJob;
function keepViews() {
  clearTimeout(viewJob);
  viewJob = setTimeout(() => run(async () => {
    const kept = {};
    for (const name of ["head", ...Object.keys(TABS)]) kept[name] = await ask(name);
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
  catch (e) { toast("Your phone's storage for this page is full: this change isn't saved. Delete a build, or save this one as a file.", 0); }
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
  document.querySelector("[data-tab=spells]").hidden = !head.casts;
  if (tab === "spells" && !head.casts) tab = "character";
  const p = $("problems");
  p.hidden = false;
  p.className = "chip " + (head.errors ? "error" : head.warnings ? "warning" : "ok");
  p.textContent = head.errors || head.warnings ? [head.errors && head.errors + " ✗", head.warnings && head.warnings + " !"].filter(Boolean).join("  ") : "✓";
  p.setAttribute("aria-label", `Problems: ${head.errors} errors, ${head.warnings} warnings`);
}
const TABS = { character: ["Character", drawCharacter], levels: ["Levels", drawLevels], skills: ["Skills", drawSkills],
  spells: ["Spells", drawSpells], gear: ["Gear", drawGear], buffs: ["Buffs", drawBuffs], numbers: ["Numbers", drawNumbers] };
const shownTabs = () => Object.keys(TABS).filter(k => k !== "spells" || head.casts);      // Spells: casters only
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
  drag = e.touches.length === 1 && t.clientX > edge && t.clientX < innerWidth - edge && !typing && !e.target.closest(".scroll")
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

async function redraw(fresh) {
  for (const b of $("nav").children) b.dataset.tab === tab ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current");
  const y = fresh ? 0 : $("main").scrollTop;
  const got = (await TABS[tab][1]()).flat(9).filter(Boolean);
  const at = !fresh && $("main").contains(document.activeElement) && document.activeElement.getAttribute("aria-label");
  if (drag?.on) letGo();                          // what the finger was on is gone
  $("main").replaceChildren(...got);
  if (views) {                                    // to look at only, until Python is ready
    $("main").prepend(h("p", { class: "starting small" }, h("i"), "Starting… you can look around already."));
    for (const e of $("main").querySelectorAll("button, input, select, textarea")) e.disabled = true;
  }
  $("main").scrollTop = y;
  if (at) [...$("main").querySelectorAll("[aria-label]")].find(e => e.getAttribute("aria-label") === at)?.focus({ preventScroll: true });
  for (const s of sheets) if (s.live) await s.draw();
}

// ---------------------------------------------------------------- sheets: full screens on top, closed by Back
const sheets = [];
function dropSheet() { const s = sheets.pop(); s.box.remove(); s.closed?.(); }
// each history entry knows how many sheets it had, so going back several steps at once closes them all
addEventListener("popstate", e => { while (sheets.length > (e.state?.sheet || 0)) dropSheet(); });
const back = () => history.back();

/** Open a sheet. fill() gives {title, body, foot}; live sheets draw again after every change. */
async function sheet(fill, { live = true } = {}) {
  const body = h("div", { class: "body" }), title = h("h1"), foot = h("div", { class: "foot" });
  const box = h("section", { class: "sheet", role: "dialog" },
    h("div", { class: "top" }, h("button", { class: "icon", "aria-label": "Back", onclick: back }, "‹"), title), body, foot);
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
  sheets.push(s);
  history.pushState({ sheet: sheets.length }, "");
  $("sheets").append(box);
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
  return [h("label", { class: "field" }, h("span", {}, "Build name"), name), c.fields.map(field),
    h("div", { class: "field" }, h("span", {}, "Deity"),
      h("button", { class: "row", onclick: () => run(pickDeity) },
        h("span", { class: "grow" }, c.deity.name || "Choose…", c.deity.info && h("small", {}, c.deity.info)), "›")),
    h("h2", {}, "Abilities", h("span", { class: used > all ? "error" : used < all ? "warning" : "ok" }, `${used} of ${all} points`)),
    c.abilities.map(a => h("div", { class: "row" }, h("b", { class: "lv" }, a.name),
      h("span", { class: "grow" }, h("b", {}, `${a.end} (${a.mod < 0 ? "" : "+"}${a.mod})`), h("small", {}, `starts at ${a.start}, costs ${a.cost}`)),
      stepper(a.buy, a.name, v => edit("bump", a.name, v - a.buy), 8, 18))),
    h("p", { class: "dim small" }, "The big number is at level 30, before gear and buffs."),
    h("h2", {}, "Gifts"), c.gifts.map(field),
    h("h2", {}, "Notes"), notes];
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
async function drawLevels() {
  return [h("div", { class: "buttons" }, h("button", { onclick: () => run(openGuide) }, "Level-up guide")), (await read("levels")).map(l => h("button", { class: "row", onclick: () => run(() => openLevel(l.lv)) },
    h("span", { class: "lv" }, String(l.lv)),
    h("span", { class: "grow" }, l.class ? h("b", {}, l.class) : h("span", { class: "dim" }, "Pick a class"),
      l.class && h("small", {}, [`BAB ${l.bab}`, l.up && `+1 ${l.up}`, l.needs_up && "+1 ability to pick", ...l.feats,
        l.open && `${l.open} feat${l.open > 1 ? "s" : ""} to pick`].filter(Boolean).join(" · "))),
    h("span", { class: "mark " + l.mark }, MARK[l.mark] || (l.class ? "" : "›"))))];
}

async function openLevel(lv) {
  let count = 1;
  await sheet(async s => {
    const l = await ask("level", lv);
    const move = d => run(async () => { lv += d; count = 1; await s.draw(true); });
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

const pickFeat = async (lv, slot) => {
  const find = finder((q, all) => ask("feats", lv, slot.key, q, all), f => h("button", { class: "row", onclick: () => run(() => showFeat(lv, slot, f.id)) },
    h("span", { class: "grow" + (f.bad.length ? " dim" : f.warn ? " warning" : "") }, f.name, f.bad.length > 0 && h("small", {}, f.bad.join("; "))), "›"),
  "Search feats", "Show feats I can't take here");
  await find.ready;
  await sheet(() => ({ title: `Level ${lv}: ${slot.label}`, body: find.body }), { live: false });
};

async function showFeat(lv, slot, id) {
  const f = await ask("feat", lv, slot.key, id);
  await sheet(() => ({ title: f.name, body: [f.why.map(x => h("p", { class: "error small" }, x)),
    h("p", {}, h("b", {}, "Requires: "), f.requires), h("p", { class: "feattext" }, f.text)],
  foot: [h("button", { class: "main", onclick: () => { history.go(-2); edit("feat", lv, slot.key, id); } }, "Take this feat")] }), { live: false });
}

// ---------------------------------------------------------------- Skills
async function drawSkills() {
  const s = await read("skills");
  return [h("h2", {}, "Skill points", h("span", { class: s.spent > s.points ? "error" : "" }, `${s.spent} of ${s.points} spent`)),
    s.rows.map(x => {
      const box = h("input", { type: "number", inputmode: "numeric", min: 0, max: 99, value: x.ranks || "", placeholder: "0", style: "width:64px;text-align:center",
        "aria-label": x.name + " ranks", class: x.bad ? "error" : "", onchange: () => edit("skill", x.name, box.value || 0) });
      return h("div", { class: "row" }, h("button", { class: "plain grow", onclick: () => run(() => showSkill(x.name)) }, x.name,
        h("small", {}, `${x.class ? "class" : "cross-class"}, up to ${x.max}`)), box, h("b", { class: "lv", style: "width:38px" }, x.total === null ? "" : String(x.total)));
    }),
    h("p", { class: "dim small" }, "The last number is the total with your gear and buffs. Tap a skill's name to see where it comes from.")];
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
    h("p", { class: "dim small" }, learns ? "Open a level and tick the spells you'll learn. Tap a spell to read it." : "Open a level to see its spells. Tap a spell to read it."), list];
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
    h("button", { onclick: () => run(() => openCompare()) }, "Compare")), g.slots.map(s => h("button", { class: "row", onclick: () => run(() => openItem(s.slot)) },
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
  const more = h("div");
  let job;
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
  }
  async function enchanted() {
    const now = await ask("item", slot);
    text.value = now.text;
    await look();
    await readings();
  }
  await look();
  await readings();
  await sheet(() => ({ title: slot, body: [
    h("label", { class: "field" }, h("span", {}, "Name"), name), base && h("label", { class: "field" }, h("span", {}, it.base_label), base), more,
    h("label", { class: "field" }, h("span", {}, "Properties"), text),
    h("div", { class: "buttons" }, h("button", { onclick: () => { clearTimeout(job); keep(); run(() => openEnchanter(slot, enchanted)); } }, "Enchant this…")), read],
  foot: [h("button", { class: "danger", onclick: () => { clearTimeout(job); back(); edit("item", slot, "", "", "", {}); } }, "Clear slot"), h("button", { class: "main", onclick: () => { keep(); back(); } }, "Done")] }), { live: false });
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

// ---------------------------------------------------------------- Compare
let compared = null;            // what it was last compared with, to change something and look again
let onlyDiffers = true;
async function openCompare(source) {
  if (source) compared = source;
  let mode = null, mine = false;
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
    const c = await ask("compare", compared[0] === "kept" ? ["build", store.get(compared[1])] : compared, mode, mine);
    const tick = (on, text, change) => { const x = h("input", { type: "checkbox", onchange: () => run(() => { change(x.checked); return s.draw(); }) }); x.checked = on; return h("label", { class: "tick" }, x, text); };
    const sections = c.sections.map(x => ({ ...x, rows: x.rows.filter(r => !(onlyDiffers && r.same)) })).filter(x => x.rows.length);
    return { title: "Compare", body: [
      h("button", { class: "row", onclick: () => run(() => { compared = null; return s.draw(true); }) }, h("span", { class: "grow" }, h("small", {}, `${head.name || "Your build"}, with`), h("b", {}, c.name)), "Change"),
      select("Count", c.mode, c.modes, v => run(() => { mode = v; return s.draw(); })),
      compared[0] !== "set" && tick(mine, "Same gear and buffs on both (yours)", v => { mine = v; mode = null; }),
      tick(onlyDiffers, "Only what differs", v => { onlyDiffers = v; }),
      c.say && h("p", { class: "warning small" }, c.say),
      sections.length > 0 && h("p", { class: "dim small" }, "Green: the other one is higher. Red: it's lower. Tap a line to see where the difference comes from."),
      c.sections.length > 0 && !sections.length && h("p", {}, "No differences."),
      sections.map(x => [h("h2", {}, x.title), h("div", { class: "card cmps" },
        h("div", { class: x.rows.some(r => !r.words) ? "cmp dim" : "cmp words dim" }, x.rows.some(r => !r.words) && h("span"), h("span", {}, "Yours"), h("span", {}, "Other")), x.rows.map(compareRow))])],
    foot: c.sections.length > 0 && [h("button", { onclick: () => copyText(c.text[+onlyDiffers], "Copied: paste it where you like.") }, "Copy as text"),
      compared[0] === "set" && !c.worn && h("button", { class: "main", onclick: () => run(async () => wearSet(compared[1], (await ask("gear_sets")).kept)) }, "Wear this set")] };
  });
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
      !e.prepared.length && h("p", { class: "dim small" }, "Nothing yet. The item doesn't change until you tap Enchant it."),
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
const opened = new Set(["Hit points"]);
const remember = key => e => opened[e.target.open ? "add" : "delete"](key);
let onlyMine = false;

async function drawBuffs() {
  const b = await read("buffs");
  const cl = h("input", { type: "number", inputmode: "numeric", min: 1, max: 40, value: b.cl, placeholder: String(b.auto), onchange: () => edit("buff_level", cl.value) });
  const mine = h("input", { type: "checkbox", onchange: () => run(() => { onlyMine = mine.checked; return redraw(); }) });
  mine.checked = onlyMine;
  return [h("label", { class: "field" }, h("span", {}, "Caster level (blank: your own)"), cl),
    h("label", { class: "tick" }, mine, "Only what this build can cast or use"),
    b.groups.map(g => {
      const rows = g.rows.filter(r => r.on || !onlyMine || (r.can && (r.own || !r.from)));
      const on = g.rows.filter(r => r.on);
      return rows.length > 0 && h("details", { open: opened.has(g.name), ontoggle: remember(g.name) },
        h("summary", {}, h("b", {}, g.name), on.length ? `${on.length} on` : "", on.length > 0 && h("small", {}, on.map(r => r.label).join(", "))),
        h("div", {}, rows.map(r => {
          const box = h("input", { type: "checkbox", disabled: !r.can && !r.on, onchange: () => edit("buff", r.name, box.checked) });
          box.checked = r.on;
          return h("label", { class: "tick" }, box, h("span", {}, r.label, r.from && h("span", { class: r.own ? "ok small" : "dim small" }, "  " + r.from),
            h("div", { class: "dim small" }, r.text, r.replaced && h("span", { class: "warning" }, " (replaced by a later one)"))));
        })));
    }),
    h("details", { open: opened.has("Potions"), ontoggle: remember("Potions") }, h("summary", {}, h("b", {}, "Ability potions"), b.potions.filter(p => p[1]).map(([a, v]) => `${a} +${v}`).join(", ")),
      h("div", {}, b.potions.map(([a, v]) => h("div", { class: "line" }, h("span", { class: "grow" }, a), stepper(v, a, n => edit("potion", a, n), 0, 12))))),
    h("h2", {}, "Custom buffs"),
    b.custom.map((c, i) => {
      const box = h("input", { type: "checkbox", "aria-label": c.name, onchange: () => edit("custom", i, c.name, c.text, box.checked) });
      box.checked = c.on;
      return h("div", { class: "row" }, box, h("button", { class: "plain grow", onclick: () => run(() => customBuff(i, c)) }, c.name, h("small", {}, c.text)));
    }),
    h("div", { class: "buttons" }, h("button", { onclick: () => run(() => customBuff(null, { name: "", text: "", on: true })) }, "Add a custom buff…"),
      h("button", { onclick: () => edit("no_buffs") }, "Clear all buffs"))];
}

async function customBuff(i, c) {
  const name = h("input", { value: c.name, maxlength: 80 }), text = h("textarea", { rows: 5, value: c.text, placeholder: "+2 Attack Bonus\n+4 dodge AC\nStr +4" });
  await sheet(() => ({ title: i === null ? "New custom buff" : "Custom buff", body: [h("label", { class: "field" }, h("span", {}, "Name"), name),
    h("label", { class: "field" }, h("span", {}, "What it does, written like item properties"), text)],
  foot: [i !== null && h("button", { class: "danger", onclick: () => { back(); edit("custom", i, "", "", false); } }, "Remove"),
    h("button", { class: "main", onclick: () => { back(); edit("custom", i, name.value, text.value, c.on); } }, "Save")] }), { live: false });
}

// ---------------------------------------------------------------- Numbers
let numberLevel = null;
let numberNewer = false;        // picked after the Enchanter's level: then the Enchanter starts there
const part = ([what, v]) => /^[+-]?\d+%?$/.test(v) ? h("div", { class: "part" }, h("b", {}, v), h("span", {}, what)) : h("div", { class: "part words" }, what + ": " + v);

async function drawNumbers() {
  const n = await read("numbers", numberLevel);
  if (!n.last) return [h("p", { class: "dim" }, "Pick classes first, on the Levels tab.")];
  if (numberLevel > n.last) numberLevel = null;
  const levels = [["", `Full build (level ${n.last})`], ...Array.from({ length: n.last }, (_, i) => [String(i + 1), `Level ${i + 1}`])];
  return [select(`Numbers ${n.with}, at`, String(numberLevel ?? ""), levels, v => run(() => { numberLevel = v ? +v : null; numberNewer = !!v; return redraw(true); })),
    n.not_worn.map(x => h("p", { class: "error small" }, "Not worn yet: " + x)),
    h("div", { class: "chips" }, n.chips.map(([a, b]) => h("div", {}, h("b", {}, String(b)), h("small", {}, a)))),
    h("div", { class: "buttons" }, h("button", { onclick: () => run(openGoals) }, "Goals"), h("button", { onclick: () => run(() => openRaise("AB")) }, "What could raise this?"),
      h("button", { onclick: () => run(() => openCompare()) }, "Compare")),
    n.blocks.map(block), h("p", { class: "dim small" }, "Tap a line to see where its number comes from.")];
}

function block(b) {
  const inside = [b.parts.map(part), b.notes.map(x => h("p", { class: "dim small" }, x))];
  if (b.goals) inside.unshift(b.goals.map(g => g.now >= g.goal ? h("p", { class: "ok" }, `✓ ${g.name} ${g.now} (goal ${g.goal})`) :
    h("button", { class: "row", onclick: () => run(() => openRaise(g.key)) }, h("span", { class: "grow" }, h("span", { class: "error" }, `✗ ${g.name} ${g.now}: ${g.goal - g.now} short of ${g.goal}`),
      h("small", {}, "What could raise this?")), "›")));
  if (b.damage) inside.push(damage(b.damage));
  if (b.round) inside.push(round(b.round));
  if (b.raises) inside.push(h("button", { class: "link", onclick: () => run(() => openRaise(b.raises)) }, "What could raise this?"));
  if (b.choice) inside.push(h("button", { class: "link", onclick: () => run(() => choose(b.choice)) }, b.choice_text));
  return h("details", { open: opened.has(b.title), ontoggle: remember(b.title) }, h("summary", {}, h("b", {}, b.title), b.total || (b.round ? h("span", { class: "info" }, "type a target's AC") : ""),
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
  function send() { edit("round", +ac.value || null, r.modes.filter((m, i) => boxes[i].checked).map(m => m.name)); }
  return [h("label", { class: "field" }, h("span", {}, "Target's AC"), ac),
    r.modes.map((m, i) => h("label", { class: "tick" }, boxes[i], `${m.name} (${m.less} to hit)`)),
    r.attacks.length > 0 && h("div", { class: "scroll" }, h("table", {}, h("tr", {}, ["Attack", "AB", "Hits", "Crits", "Average"].map(x => h("th", {}, x))),
      r.attacks.map(a => h("tr", {}, a.map(x => h("td", {}, x))))))];
}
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
    out.replaceChildren(h("div", { class: "busy" }, h("i"), said), h("p", { class: "dim small" }, "This can take a minute on a phone. Going back stops it."));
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
  const g = await ask("goals"), names = g.rows.map(r => [r.key, r.name]);
  const full = h("input", { type: "checkbox", onchange: () => find() });
  full.checked = g.full;
  const which = select("Raise", key, names, v => { key = v; find(); });
  const go = await searchSheet("What could raise this?", [which, h("label", { class: "tick" }, full, "Assume +12 to every ability from gear and buffs")], null);
  const find = () => go(r => raiseLines(r, g.not_covered), "raising", key, full.checked);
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
const openProblems = () => sheet(async () => {
  const all = await ask("problems");
  return { title: "Problems", body: all.length ? all.map(x => h("button", { class: "row", onclick: () => run(() => openLevel(x.lv)) },
    h("span", { class: "lv" }, String(x.lv)), h("span", { class: "mark " + x.kind }, MARK[x.kind]), h("span", { class: "grow" }, x.text))) :
    [h("p", { class: "ok" }, "✓ No problems found.")] };
});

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
async function openSpreadsheet(f, got) {
  const all = new Uint8Array(await f.arrayBuffer());
  const tabs = await ask("read_sheet", f.name, btoa(Array.from(all, x => String.fromCharCode(x)).join("")));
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

const openBuilds = () => sheet(async s => {
  const all = Object.entries(store.list()).sort((a, b) => b[1].when - a[1].when);
  return { title: "Your builds", body: [
    h("div", { class: "buttons" }, h("button", { class: "main", onclick: () => run(() => openFromSheet(null)) }, "New build"),
      openFile("Open a file", async (build, say) => { await openFromSheet(build); if (say) toast(say, 12000); }), h("button", { onclick: () => run(() => openCompendium()) }, "Browse the Compendium"),
      h("button", { onclick: () => run(openShare) }, "Share this build"), h("button", { onclick: () => run(() => openCompare()) }, "Compare this build")),
    all.map(([id, b]) => h("div", { class: "line" }, h("button", { class: "row grow", onclick: () => run(() => openFromSheet(store.get(id), id)) },
      h("span", { class: "grow" }, h("b", { class: id === current ? "ok" : "" }, b.name), h("small", {}, (b.classes || "No classes yet") + (id === current ? " · open now" : "")))),
    id !== current && h("button", { class: "icon", "aria-label": "Delete " + b.name, onclick: () => {
      if (confirm(`Delete "${b.name}" from this phone? This can't be undone.`)) { store.drop(id); run(() => s.draw()); } } }, "✕"))),
    h("p", { class: "warning small" }, "This is a test version: keep a copy of builds you care about."),
    h("p", { class: "dim small" }, "Builds are kept on this phone, in this browser. Clearing the browser's data removes them, so save the ones you care about as a file too (Share this build). The PC version opens the same files. Open a file also reads spreadsheets: ones Build Buddy made, or any .xlsx or .csv laid out like the Build Compendium.")] };
});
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
  const which = select("List", key, [["top", "Top-Rated builds"], ["other", "Older builds"]], v => { key = v; find.body[0].dispatchEvent(new Event("input")); });
  await sheet(() => ({ title: "Build Compendium", body: [which, find.body] }), { live: false });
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
$("undo").onclick = () => run(async () => { await ask("undo"); await changed(); });
$("redo").onclick = () => run(async () => { await ask("redo"); await changed(); });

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
    $("main").replaceChildren(h("div", { class: "wait" }, h("img", { src: "icon-192.png", alt: "" }), h("i"), h("p", { id: "step" }, "Starting…"), h("p", { class: "warning small" }, "Phone test version"),
      !localStorage.getItem("bb.started") && h("p", { class: "dim small" }, "The first time takes longer: it downloads Python, then keeps it on your phone.")));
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
