// The frame around every page: the list of projects, the bar on top, the dock, the panel, and the keys.
import { render } from "./vendor/preact.js";
import { Compose } from "./compose.js";
import { Head, Home, Project, needsOf, says } from "./home.js";
import { Count } from "./log.js";
import { Palette, Shortcuts } from "./palette.js";
import { Panel, TABS } from "./panel.js";
import { AddProject, NewProject, Settings } from "./projects.js";
import { LIVE, Sheet, SheetDock, putAway, taskMenu } from "./sheet.js";
import { api, changed, desktop, go, link, listen, news, open, prefer, projectOf, refresh, route, store, watch } from "./store.js";
import { Button, Choices, Icon, Keys, Pop, RowMenu, TOOLS, confirm, html, oclock, onRowMenu, show, span, toast, useEffect, useRef } from "./ui.js";

const mac = /Mac/.test(navigator.platform), wide = () => innerWidth >= 1180;
const taskHere = () => store.route.page === "task" && open(store.route.project, store.route.task, store.route.branch);
const pathHere = () => store.route.project || store.data.prefs.last;
function tab(id) {
  store.panel = store.panel === id ? "" : id;
  store.at = null;
  if (wide()) prefer({ panel: store.panel }); else changed();
}

// ------------------------------------------------------------------ everything that can be done from the keyboard and from the menus of the Mac app
const key = (code, sign, how = {}) => ({ code, keys: mac ? `${how.alt ? "⌥" : "⌘"} ${sign}` : `${how.alt ? "Alt" : "Ctrl"} ${sign}`, ...how });
const commands = () => {
  const t = taskHere(), waits = needsOf().filter((n) => n.task);
  return [
    { id: "new", name: "Giao việc mới", icon: "write", ...(desktop ? key("KeyN", "N") : key("KeyN", "N", { alt: true })), run: () => { go("#/"); setTimeout(() => document.getElementById("words")?.focus(), 60); } },
    { id: "find", name: "Tìm việc, dự án, lệnh", hidden: true, ...key("KeyK", "K"), run: () => show(() => html`<${Palette} commands=${commands().filter((c) => !c.hidden)} />`) },
    { id: "next", name: "Việc đang chờ bạn kế tiếp", icon: "right", ...key("Quote", "'"), run: () => {
      if (!waits.length) return toast("Không có gì đang chờ bạn.");
      const at = waits.findIndex((n) => n.p.path === store.route.project && n.task === store.route.task), n = waits[(at + 1) % waits.length];
      go(link(n.p.path, n.task));
    } },
    { id: "home", name: "Tổng quan", icon: "list", ...(desktop ? key("Digit1", "1") : {}), run: () => go("#/") },
    { id: "log", name: "Nhật ký của việc", icon: "list", off: !t, ...key("KeyJ", "J"), run: () => tab("log") },
    { id: "diff", name: "Thay đổi của việc", icon: "write", off: !t, ...(desktop ? key("KeyD", "D") : key("KeyD", "D", { alt: true })), run: () => tab("diff") },
    { id: "stop", name: "Dừng việc đang chạy", icon: "stop", off: !t || ![...LIVE, "queued"].includes(t.sheet?.stage), ...key("Period", "."), run: () => api("/api/stop", { project: t.project, task: t.name }).catch((e) => toast(e.message, true)) },
    { id: "away", name: t?.away ? "Lấy việc này ra" : "Cất việc này", icon: "away", off: !t?.sheet || store.route.branch || (LIVE.includes(t.sheet.stage) && !t.away), run: () => putAway(t, Boolean(t.away)) },
    { id: "create", name: "Tạo dự án", icon: "plus", run: () => show(() => html`<${NewProject} />`) },
    { id: "add", name: "Thêm dự án có sẵn", icon: "folder", ...(desktop ? key("KeyO", "O") : {}), run: () => show(() => html`<${AddProject} />`) },
    { id: "side", name: "Ẩn hoặc hiện danh sách dự án", icon: "side", ...key("KeyB", "B"), run: () => { store.side = !store.side; changed(); } },
    { id: "back", name: "Quay lại", hidden: true, ...(desktop ? key("BracketLeft", "[") : {}), run: () => history.back() },
    { id: "forward", name: "Đi tới", hidden: true, ...(desktop ? key("BracketRight", "]") : {}), run: () => history.forward() },
    { id: "settings", name: "Thiết lập", icon: "set", ...key("Comma", ","), run: () => show(() => html`<${Settings} />`) },
    { id: "keys", name: "Phím tắt", icon: "ask", ...key("Slash", "/"), run: () => show(() => html`<${Shortcuts} commands=${commands()} />`) },
  ].filter((c) => !c.off);
};
const command = (id) => commands().find((c) => c.id === id);
window.maestroMenu = (id) => { if (store.data) command(id)?.run(); };
document.addEventListener("keydown", (e) => {
  if (e.shiftKey || !store.data || (store.dialog && e.code !== "KeyK")) return;
  const main = mac ? e.metaKey && !e.ctrlKey : e.ctrlKey, c = commands().find((x) => x.code === e.code && (x.alt ? e.altKey && !e.metaKey && !e.ctrlKey : main && !e.altKey));
  if (!c) return;
  e.preventDefault();
  if (!store.dialog) c.run();
});

// ------------------------------------------------------------------ the list on the left
function Side() {
  const { projects, limits, prefs } = store.data, needs = needsOf().length, folded = new Set(prefs.folded || []);
  const fold = (path) => { folded[folded.has(path) ? "delete" : "add"](path); prefer({ folded: [...folded] }); };
  return html`<nav class="side" aria-label="Dự án và việc"><div class="grip" data-drag></div>
    <ul class="main-links"><li><button type="button" onClick=${command("new").run}><${Icon} name="write" />Giao việc mới<${Keys} k=${command("new").keys} /></button></li>
      <li><button type="button" onClick=${command("find").run}><${Icon} name="search" />Tìm<${Keys} k=${command("find").keys} /></button></li>
      <li><a href="#/" aria-current=${store.route.page === "home" ? "page" : undefined}><svg class="icon" viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 4h13M1.5 8h13M1.5 12h13" /><circle cx="5.5" cy="10" r="1.7" /><circle cx="11" cy="6" r="1.7" /></svg>Tổng quan${needs > 0 && html`<b class="badge" title="đang chờ bạn">${needs}</b>`}</a></li></ul>
    <div class="side-head"><h2>Dự án</h2><${Pop} title="Thêm dự án" class="bare" label=${html`<${Icon} name="plus" /><span class="sr">Thêm dự án</span>`}>${(close) => html`<${Choices} label="Thêm dự án" items=${[{ id: "create", name: "Tạo dự án" }, { id: "add", name: "Thêm dự án có sẵn" }]} onpick=${(id) => { close(); command(id).run(); }} />`}<//></div>
    <div class="side-list">${projects.map((p) => {
      const all = p.tasks.filter((t) => !t.away).sort((a, b) => Boolean(b.needs) - Boolean(a.needs) || LIVE.includes(b.job?.stage) - LIVE.includes(a.job?.stage)), here = store.route.project === p.path, closed = folded.has(p.path);
      const shown = all.filter((t, i) => i < 5 || t.needs || (here && t.folder === store.route.task)), waits = closed ? all.filter((t) => t.needs).length : 0;
      return html`<section key=${p.path}><div class="project-row"><button type="button" class="bare" aria-expanded=${!closed} aria-label=${`Việc của ${p.name}`} onClick=${() => fold(p.path)}><${Icon} name=${closed ? "right" : "down"} /></button>
          <a href=${link(p.path)} aria-current=${here && store.route.page === "project" ? "page" : undefined} title=${p.path}>${p.name}</a>${waits > 0 && html`<b class="badge">${waits}</b>`}</div>
        ${!closed && html`<ul>${shown.map((t) => html`<li key=${t.folder} class="task-row" onContextMenu=${onRowMenu}><a href=${link(p.path, t.folder)} aria-current=${here && t.folder === store.route.task ? "page" : undefined} title=${`${t.title}\n${says(t)}`}><${Head} t=${t} /><span>${t.title}</span><span class="sr">, ${says(t)}</span></a><${RowMenu} label=${`Thêm cho việc ${t.title}`} items=${taskMenu(p, t)} /></li>`)}
          ${all.length > shown.length && html`<li><a class="muted" href=${link(p.path)}><i class="head none"></i><span>Cả ${all.length} việc</span></a></li>`}</ul>`}</section>`;
    })}</div>
    <footer>${Object.entries(TOOLS).map(([id, name]) => html`<${Limit} key=${id} name=${name} known=${limits[id]} there=${Boolean(store.data.programs[id]?.version)} />`)}<button type="button" onClick=${command("settings").run}><${Icon} name="set" />Thiết lập</button></footer></nav>`;
}
// what is left of each window, the short one and the week: green while there is room, yellow from 60%, red from 85%
function Limit({ name, known, there }) {
  const now = Date.now() / 1000, windows = known?.windows || [];
  if (!there) return null;
  if (!windows.length) return html`<div class="limit"><span class="who">${name}</span><span class="unknown">biết sau lượt chạy đầu</span></div>`;
  return html`<div class="limit"><span class="who">${name}</span>${windows.map((w) => {
    const reset = w.resets > 0 && w.resets <= now, part = reset ? 0 : Math.round(w.used * 100), level = part >= 85 ? "high" : part >= 60 ? "mid" : "low";
    const left = w.resets > now ? span(w.resets - now) : "";
    const about = reset ? `${w.name}: đã đặt lại lúc ${oclock(w.resets)}. Số mới có sau lượt chạy tới.` : `${w.name}: đã dùng ${part}%, đặt lại lúc ${oclock(w.resets)}${left && `, còn ${left}`}`;
    return html`<span class="window ${level}${reset ? " reset" : ""}" title=${about}><span>${w.name}</span><span class="gauge" role="meter" aria-valuemin="0" aria-valuemax="100" aria-valuenow=${part} aria-label=${`${name}, ${about}`}><i style=${{ width: `${Math.max(part, 2)}%` }}></i></span><span class="pct">${part}%</span></span>`;
  })}</div>`;
}

// ------------------------------------------------------------------ the bar on top
function Top() {
  const { route: r } = store, p = projectOf(r.project), t = taskHere(), files = (t?.code?.files || []).filter((f) => !f.records);
  return html`<header class="top" data-drag><button type="button" class="bare" aria-label="Danh sách dự án" aria-pressed=${store.side} title=${`Danh sách dự án (${command("side").keys})`} onClick=${command("side").run}><${Icon} name="side" /></button>
    ${desktop && html`<button type="button" class="bare" aria-label="Quay lại" onClick=${() => history.back()}><${Icon} name="left" /></button><button type="button" class="bare" aria-label="Đi tới" onClick=${() => history.forward()}><${Icon} name="right" /></button>`}
    <p class="where">${r.page === "home" ? "Tổng quan" : r.page === "project" ? "Dự án" : html`<a href=${link(r.project)}>${p?.name || "Dự án"}</a>`}</p>
    ${t && html`<div class="views" role="group" aria-label="Xem bên cạnh">${TABS.map(([id, name, icon]) => html`<button type="button" aria-pressed=${store.panel === id} title=${name} onClick=${() => tab(id)}><${Icon} name=${icon} /><span>${name}</span>${id === "diff" && files.length > 0 && html`<${Count} added=${files.reduce((n, f) => n + f.added, 0)} removed=${files.reduce((n, f) => n + f.removed, 0)} />`}</button>`)}</div>`}</header>`;
}
function Edge() { // the border of the panel can be moved, with the mouse and with the arrow keys
  const width = store.width, set = (w) => { store.width = Math.round(Math.max(320, Math.min(w, innerWidth * 0.6))); changed(); };
  return html`<div class="edge" role="separator" aria-orientation="vertical" aria-label="Bề rộng khung bên" aria-valuenow=${width} aria-valuemin="320" aria-valuemax="1200" tabindex="0"
    onPointerDown=${(e) => { e.target.setPointerCapture(e.pointerId); }} onPointerMove=${(e) => e.target.hasPointerCapture(e.pointerId) && set(innerWidth - e.clientX)} onPointerUp=${() => prefer({ width: store.width })}
    onKeyDown=${(e) => { const step = { ArrowLeft: 24, ArrowRight: -24 }[e.key]; if (step) { e.preventDefault(); set(width + step); prefer({ width: store.width }); } }}></div>`;
}

function Newer({ what }) { // the repository has moved on, and this window, or the engine behind it, has not
  const start = async () => {
    if (what === "window") { const r = await api("/api/rebuild", {}); if (!r.ok) throw new Error(r.log); }
    const live = store.data.projects.flatMap((p) => p.tasks).filter((t) => LIVE.includes(t.job?.stage)).length;
    if (live) confirm("Mở lại bây giờ?", `${live} việc đang chạy sẽ dừng lại. Code đang dở còn nguyên, và bạn làm tiếp được sau khi mở lại.`, "Mở lại", () => desktop.postMessage({ do: what === "window" ? "relaunch" : "restart" }));
    else desktop.postMessage({ do: what === "window" ? "relaunch" : "restart" });
  };
  return html`<p class="banner">${desktop ? html`Maestro trên máy có bản mới.<${Button} class="link" onclick=${start}>${what === "window" ? "Dựng và mở lại" : "Mở lại để dùng"}<//>` : "Maestro trên máy vừa được cập nhật. Đóng rồi mở lại app để dùng bản mới."}</p>`;
}

function App() {
  const { data, route: r } = store, main = useRef(), place = location.hash;
  useEffect(() => { main.current?.scrollTo(0, 0); }, [place]);
  if (!data) return html`<main class="alone">${store.trouble ? html`<h1>Không mở được</h1><p class="hint">${store.trouble}</p><p class="row"><${Button} class="primary" onclick=${start}>Thử lại<//></p>` : html`<p class="hint" aria-busy="true">Đang mở…</p>`}</main>`;
  const page = data.projects.length || r.page !== "home" ? r.page : "welcome", panel = page === "task" && store.panel, theme = data.prefs.theme || "";
  if (document.documentElement.dataset.theme !== theme) { document.documentElement.dataset.theme = theme; desktop?.postMessage({ do: "theme", theme }); }
  return html`<div class=${`frame${store.side ? "" : " no-side"}${panel ? " with-panel" : ""}`} style=${{ "--panel": `${store.width}px` }}>
    ${store.side && html`<${Side} /><button type="button" class="veil for-side" aria-label="Đóng danh sách" onClick=${command("side").run}></button>`}
    <${Top} />
    <main id="main" ref=${main} tabindex="-1">
      ${!store.online && html`<p class="banner" role="alert">Mất kết nối với engine của Maestro, đang nối lại…${!desktop && html` Nếu bạn đã đóng nó, chạy lại <code>python3 maestro/app</code>.`}</p>`}
      ${data.old && html`<${Newer} what=${data.old} />`}
      ${{ home: html`<${Home} />`, welcome: html`<${Home} />`, project: html`<${Project} key=${r.project} />`, task: html`<${Sheet} key=${place} />` }[page]}</main>
    ${page === "task" ? html`<${SheetDock} key=${place} />` : page !== "welcome" && html`<${Compose} key=${r.project || ""} fixed=${r.project} />`}
    ${panel && html`<${Edge} /><aside class="panel" aria-label=${TABS.find(([id]) => id === panel)[1]}><${Panel} tab=${panel} /></aside>`}</div>
    ${store.dialog && html`<${store.dialog} key=${store.dialog} />`}`;
}

// ------------------------------------------------------------------ what the user should hear about when the window is behind others
news.add((was, now) => {
  const known = new Set((was?.projects || []).flatMap((p) => p.needs.map((n) => [p.path, n.task, n.kind, n.ask, n.since].join())));
  desktop?.postMessage({ do: "badge", count: needsOf().length, live: now.projects.flatMap((p) => p.tasks).filter((t) => LIVE.includes(t.job?.stage)).length });
  if (!was || document.hasFocus() || now.prefs.quiet) return;
  for (const p of now.projects) for (const n of p.needs) {
    if (known.has([p.path, n.task, n.kind, n.ask, n.since].join())) continue;
    const hash = link(p.path, n.task), body = `${p.name}: ${n.why}`;
    if (desktop) desktop.postMessage({ do: "notify", title: n.what, body, hash });
    else if (window.Notification?.permission === "granted") new Notification(n.what, { body, tag: hash }).onclick = () => { window.focus(); go(hash); };
  }
});

// the empty parts of the frame move the window of the Mac app
if (desktop) {
  document.documentElement.classList.add("desktop");
  const free = (e) => e.button === 0 && e.target.closest("[data-drag]") && !e.target.closest("a, button, input");
  document.addEventListener("mousedown", (e) => { if (free(e)) desktop.postMessage({ do: e.detail === 2 ? "zoom" : "drag" }); });
  document.addEventListener("click", (e) => { const a = e.target.closest("a[target=_blank]"); if (a) { e.preventDefault(); desktop.postMessage({ do: "open", url: a.href }); } });
}

async function start() {
  await refresh(0);
  if (!store.data) return;
  const { prefs } = store.data;
  store.panel = wide() ? prefs.panel ?? "log" : "";
  store.side = innerWidth >= 820;
  store.width = Math.min(prefs.width || 440, innerWidth * 0.6);
  route();
  listen();
}
window.addEventListener("hashchange", () => { store.at = null; if (innerWidth < 820) store.side = false; if (!wide()) store.panel = ""; route(); });
const root = document.getElementById("app");
let offered = "";
watch(() => {
  render(html`<${App} />`, root);
  const ids = desktop && store.data ? commands().map((c) => c.id) : [];
  if (ids.join() !== offered) { offered = ids.join(); desktop.postMessage({ do: "menu", ids }); } // the menus show what can be done here
});
changed();
start();
