// What the window knows, and how it hears from the engine. Nothing here draws.
const token = document.querySelector('meta[name="maestro"]').content;
const watchers = new Set(), drafts = new Map(), waiting = [];
let drawing = 0, reading = 0, reads = 0;

export const store = { data: null, tasks: new Map(), route: { page: "home" }, online: true, trouble: "", dialog: null, side: true };
export const desktop = window.webkit?.messageHandlers?.maestro; // the Mac app around this page, when there is one
export const watch = (f) => { watchers.add(f); return () => watchers.delete(f); };

export function changed() { // a timer, not a frame: a window in the background must keep its count and its title right
  if (!drawing) drawing = setTimeout(() => { drawing = 0; for (const f of watchers) f(); }, 12);
}

// ------------------------------------------------------------------ asking the engine
export async function api(path, body) {
  let r;
  try {
    r = await fetch(path, { method: body ? "POST" : "GET", headers: { "X-Maestro": token, ...(body && { "Content-Type": "application/json" }) }, body: body && JSON.stringify(body) });
  } catch {
    throw new Error("Không nối được với engine của Maestro.");
  }
  const out = await r.json();
  if (!r.ok) throw new Error(out.error);
  return out;
}
export const query = (o) => "?" + new URLSearchParams(Object.entries(o).filter(([, v]) => v));
export const shot = (t, file) => "/shot/" + query({ project: t.project, task: t.name, file });

export function refresh(soon = 120) {
  clearTimeout(reading);
  reading = setTimeout(read, soon);
  return new Promise((done) => waiting.push(done));
}
async function read() {
  const turn = ++reads;
  let next = null;
  try { next = await api("/api/state"); } catch (e) { store.trouble = e.message; }
  if (turn !== reads) return; // a newer reading is on its way, and wakes everybody
  if (next) {
    const was = store.data;
    Object.assign(store, { data: next, trouble: "" });
    for (const f of news) f(was, next);
  }
  changed();
  for (const f of waiting.splice(0)) f();
}
export const news = new Set(); // called with the state before and after

export function prefer(more) { // the engine keeps these, so every window shows the same
  Object.assign(store.data.prefs, more);
  changed();
  api("/api/prefs", more).catch(() => {});
}

// ------------------------------------------------------------------ where the user is
export const link = (project, task, branch) => "#/p/" + [project, task, branch].filter(Boolean).map(encodeURIComponent).join("/");
export const projectOf = (path) => store.data?.projects.find((p) => p.path === path);
export function go(hash) { if (location.hash === hash) route(); else location.hash = hash; }
export function route() {
  const [, page, project, task, branch] = location.hash.split("/").map(decodeURIComponent);
  store.route = page === "p" && project ? { page: task ? "task" : "project", project, task, branch: branch || "" } : { page: "home" };
  if (task) open(project, task, branch);
  changed();
}

// what the user is writing survives a reload of the page
export const draft = (key) => drafts.get(key) ?? sessionStorage.getItem(`draft:${key}`) ?? "";
export function keep(key, text) {
  drafts.set(key, text);
  if (text) sessionStorage.setItem(`draft:${key}`, text); else sessionStorage.removeItem(`draft:${key}`);
  changed();
}

// pictures pasted or dropped beside a draft: the engine keeps them at once, and they go with the words
const pending = new Map();
export const picturesOf = (key) => pending.get(key) || [];
export function dropPicture(key, id) { if (id) pending.set(key, picturesOf(key).filter((p) => p.id !== id)); else pending.delete(key); changed(); }
export async function addPictures(key, files) {
  const list = [...(files || [])].filter((f) => /^image\/(png|jpeg|webp|gif)$/.test(f.type));
  for (const f of list) {
    if (picturesOf(key).length >= 6) throw new Error("Mỗi lần gửi tối đa 6 ảnh.");
    if (f.size > 8e6) throw new Error("Ảnh lớn quá 8 MB. Chụp nhỏ lại rồi dán.");
    const url = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = () => no(new Error("Không đọc được ảnh này.")); r.readAsDataURL(f); });
    const { id } = await api("/api/picture", { data: url });
    if (!picturesOf(key).some((p) => p.id === id)) pending.set(key, [...picturesOf(key), { id, url }]);
    changed();
  }
  return list.length;
}
export const picture = (t, file) => "/picture/" + query({ project: t.project, task: t.name, file });

// ------------------------------------------------------------------ one task
const TWICE = ["step", "proof", "say"]; // told at the start and again at the end
const placeOf = (e) => (TWICE.includes(e.kind) ? `${e.kind}:${e.run || ""}:${e.id}` : e.n);

export function open(project, name, branch = "") {
  const id = [project, name, branch].join("\n");
  let t = store.tasks.get(id);
  if (!t) {
    t = { id, project, name, branch, loading: true, thread: [], live: {}, later: [], notes: [], v: 0 };
    store.tasks.set(id, t);
    load(t);
  }
  return t;
}

export async function load(t) {
  t.loading = true;
  try {
    const r = await api("/api/task" + query({ project: t.project, task: t.name, branch: t.branch }));
    Object.assign(t, { words: r.words, title: r.title, state: r.state, history: r.history, files: r.files, criteria: r.criteria, created: r.created_at,
      sheet: r.job?.sheet, thread: r.job?.thread || [], error: "" });
    t.places = new Map(t.thread.map((e, i) => [placeOf(e), i]));
    for (const i of t.later.splice(0)) take(t, i);
  } catch (e) { t.error = e.message; }
  t.loading = false;
  t.v++;
  look(t, 0);
  changed();
}

// the changed files, and which evidence is about the code as it is now
export function look(t, soon = 250) {
  if (!t.sheet?.base) { t.code = null; return; }
  clearTimeout(t.looking);
  t.looking = setTimeout(async () => {
    const call = t.call = {};
    try {
      const code = await api("/api/code" + query({ project: t.project, task: t.name }));
      if (t.call === call) { if (code.now !== t.code?.now) t.patches = {}; t.code = code; }
    } catch { /* the next look tries again */ }
    changed();
  }, soon);
}

export async function patch(t, file) {
  t.patches ??= {};
  if (t.patches[file] === undefined) {
    const all = t.patches;
    all[file] = null;
    try { all[file] = (await api("/api/patch" + query({ project: t.project, task: t.name, file }))).patch; } catch (e) { all[file] = { error: e.message }; }
    changed();
  }
}

function take(t, i) {
  if (i.sheet) {
    const was = t.sheet, now = i.sheet;
    t.sheet = now;
    if (was?.stage !== now.stage) t.live = {};
    if (!was || was.stage !== now.stage || was.base !== now.base || was.undone !== now.undone || JSON.stringify([was.proofs, was.eyes, was.check?.at]) !== JSON.stringify([now.proofs, now.eyes, now.check?.at])) look(t);
  } else if (i.live) {
    if (i.live.kind === "proof") t.live.proof = i.live; else t.live.say = i.live; // "think" takes the place of what was said
  } else if (i.entry) {
    const e = i.entry, twice = TWICE.includes(e.kind), key = placeOf(e), at = t.places.get(key);
    if (at === undefined) { t.places.set(key, t.thread.length); t.thread.push(e); } else if (twice && e.n !== t.thread[at].n) t.thread[at] = { ...t.thread[at], ...e, n: t.thread[at].n, at: t.thread[at].at, to: e.at };
    if (e.kind !== "todo") t.live = e.kind === "proof" && e.state === "run" ? { proof: {} } : {};
    if (e.kind === "step" && e.verb === "edit" && e.state === "ok") look(t, 1500);
  }
  t.v++;
}

// ------------------------------------------------------------------ what happens, as it happens
function hear(i) {
  if (i.reset) { refresh(); for (const t of store.tasks.values()) load(t); return; }
  if (i.limits) store.data.limits = i.limits;
  if (i.programs) store.data.programs = i.programs;
  if (i.changed) refresh();
  if (!i.task) return;
  const t = store.tasks.get([i.project, i.task, ""].join("\n"));
  if (t?.loading) t.later.push(i); else if (t && !t.error) take(t, i);
}

export async function listen() {
  let number = store.data.number, wait = 400;
  for (;;) {
    try {
      const r = await fetch(`/api/events?after=${number}`, { headers: { "X-Maestro": token } });
      if (r.status === 403) return location.reload(); // another engine runs here now
      const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
      if (!store.online) { store.online = true; refresh(0); }
      wait = 400;
      for (let rest = ""; ;) {
        const { value, done } = await reader.read();
        if (done) break;
        const lines = (rest + value).split("\n");
        rest = lines.pop();
        for (const line of lines) {
          const { n, items } = JSON.parse(line);
          number = n;
          items.forEach(hear);
        }
        changed();
      }
    } catch { /* the engine is gone, or the machine slept */ }
    store.online = false;
    changed();
    desktop?.postMessage({ do: "lost" });
    await new Promise((f) => setTimeout(f, wait));
    wait = Math.min(wait * 1.6, 4000);
  }
}

// work that goes on outside the app, in a terminal or by a teammate, shows when the user looks here
setInterval(() => { if (!document.hidden && store.online && store.data) refresh(0); }, 30000);
document.addEventListener("visibilitychange", () => {
  if (document.hidden || !store.data) return;
  refresh(0);
  const { project, task, branch } = store.route, t = task && store.tasks.get([project, task, branch].join("\n"));
  if (t && !t.loading) look(t, 0);
});
