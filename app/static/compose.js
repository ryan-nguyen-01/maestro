// Giving work: the user's words, how careful it has to be, and who writes it.
import { Programs } from "./projects.js";
import { addPictures, api, draft, dropPicture, go, keep, link, picturesOf, prefer, projectOf, query, refresh, store } from "./store.js";
import { Button, CARES, Icon, MODES, Menu, Pop, TOOLS, Words, html, nameOf, toast, useEffect, useRef, useState } from "./ui.js";

const menus = {}; // {tool: [models]}, as the program itself offers them to this account
const EFFORTS = { minimal: "Rất ít", low: "Ít", medium: "Vừa", high: "Nhiều", xhigh: "Rất nhiều", max: "Tối đa" };

export const pick = (f) => (x) => Promise.resolve(f(x)).catch((e) => toast(e.message, true)); // a choice in a menu that the engine may refuse

// ------------------------------------------------------------------ who writes: the program, its model, how hard it thinks
export function Agent({ writer, model, effort, onpick, disabled }) {
  const name = menus[writer]?.find((m) => m.id === model)?.name;
  return html`<${Pop} title="Ai làm" class="pick" disabled=${disabled} label=${html`${TOOLS[writer]}<span class="muted">${model ? name || model : "mặc định"}${effort && `, ${EFFORTS[effort]?.toLowerCase() || effort}`}</span><${Icon} name="down" />`}>
    ${() => html`<${Models} writer=${writer} model=${model} effort=${effort} onpick=${onpick} />`}<//>`;
}
function Models({ writer, model, effort, onpick }) {
  const [, again] = useState(0), list = menus[writer], programs = store.data.programs;
  useEffect(() => {
    if (menus[writer]) return;
    api("/api/models" + query({ tool: writer })).then((r) => { menus[writer] = r.models; again((n) => n + 1); }, () => { menus[writer] = []; again((n) => n + 1); });
  }, [writer]);
  const now = list?.find((m) => (model ? m.id === model : m.usual || m.id === "")), efforts = now?.efforts || [];
  return html`<div class="models"><p class="tabs" role="group" aria-label="Chương trình">${Object.entries(TOOLS).map(([id, name]) => html`
      <button type="button" aria-pressed=${id === writer} disabled=${!programs[id]?.version} onClick=${() => id !== writer && onpick({ writer: id, model: (store.data.prefs.models || {})[id]?.model || "", effort: (store.data.prefs.models || {})[id]?.effort || "" })}>${name}</button>`)}</p>
    ${!programs[writer]?.version ? html`<p class="hint">Chưa thấy ${TOOLS[writer]} trên máy này.</p>` : !list ? html`<p class="hint">Đang hỏi ${TOOLS[writer]} có model nào…</p>` : html`
      <div class="menu" role="menu" aria-label="Model">${[...(list.some((m) => !m.id) ? [] : [{ id: "", name: "Mặc định", about: `Model đang đặt trong cấu hình ${TOOLS[writer]}` }]), ...list].map((m) => html`
        <button key=${m.id} type="button" role="menuitemradio" aria-checked=${m.id === model} onClick=${() => onpick({ writer, model: m.id, effort: m.efforts?.includes(effort) ? effort : "" })}><span class="tick">${m.id === model && html`<${Icon} name="check" />`}</span><strong>${m.name}</strong>${m.about && html`<small>${m.about}</small>`}</button>`)}</div>
      ${efforts.length > 0 && html`<${Effort} levels=${["", ...efforts]} value=${effort} onpick=${(x) => onpick({ writer, model, effort: x })} />`}`}</div>`;
}
// how hard it thinks: a slider that warms up as it goes, the way the Codex app shows it; each step is also a word to click
function Effort({ levels, value, onpick }) {
  const [at, move] = useState(Math.max(0, levels.indexOf(value))), name = (x) => (x ? EFFORTS[x] || x : "Mặc định"), last = levels.length - 1;
  useEffect(() => move(Math.max(0, levels.indexOf(value))), [value]);
  const heat = at / Math.max(last, 1);
  return html`<div class="efforts" style=${{ "--heat": heat }}><p><span id="efforts">Suy nghĩ kỹ tới đâu</span><strong>${name(levels[at])}</strong></p>
    <input type="range" min="0" max=${last} step="1" value=${at} aria-labelledby="efforts" aria-valuetext=${name(levels[at])} style=${{ "--at": `${heat * 100}%` }}
      onInput=${(e) => move(Number(e.target.value))} onChange=${(e) => onpick(levels[Number(e.target.value)])} />
    <p class="ticks">${levels.map((x, i) => html`<button type="button" class="link" aria-pressed=${i === at} tabindex="-1" onClick=${() => { move(i); onpick(x); }}>${name(x)}</button>`)}</p></div>`;
}
// ------------------------------------------------------------------ pictures beside the words: pasted, dropped, or picked
const IMAGE = /^image\/(png|jpeg|webp|gif)$/;
export function usePictures(key) {
  const [over, set] = useState(false), take = (files) => addPictures(key, files).catch((e) => toast(e.message, true));
  const has = (e) => [...(e.dataTransfer?.types || [])].includes("Files");
  return { over, take, on: {
    onPaste: (e) => { const files = [...(e.clipboardData?.files || [])].filter((f) => IMAGE.test(f.type)); if (!files.length) return; if (!e.clipboardData.getData("text/plain")) e.preventDefault(); take(files); },
    onDragOver: (e) => { if (has(e)) { e.preventDefault(); if (!over) set(true); } },
    onDragLeave: (e) => { if (!e.currentTarget.contains(e.relatedTarget)) set(false); },
    onDrop: (e) => { if (has(e)) { e.preventDefault(); set(false); take(e.dataTransfer.files); } },
  } };
}
export function Pictures({ k }) {
  const list = picturesOf(k);
  return list.length > 0 && html`<ul class="pictures" aria-label="Ảnh gửi kèm">${list.map((p, i) => html`<li key=${p.id}><img src=${p.url} alt=${`Ảnh ${i + 1}`} />
    <button type="button" class="bare" aria-label=${`Bỏ ảnh ${i + 1}`} title="Bỏ ảnh này" onClick=${() => dropPicture(k, p.id)}><${Icon} name="cross" /></button></li>`)}</ul>`;
}
export function AddPicture({ take, disabled }) {
  const input = useRef();
  return html`<button type="button" class="bare add-picture" disabled=${disabled} title="Thêm ảnh. Dán hoặc kéo ảnh vào ô cũng được" aria-label="Thêm ảnh" onClick=${() => input.current.click()}><${Icon} name="image" /></button>
    <input ref=${input} type="file" hidden accept="image/png,image/jpeg,image/webp,image/gif" multiple onChange=${(e) => { take(e.target.files); e.target.value = ""; }} />`;
}
export const ModeMenu = ({ value, onpick, disabled }) => html`<${Menu} title="Agent được tự làm tới đâu" items=${MODES} value=${value} disabled=${disabled} onpick=${onpick} />`;

// ------------------------------------------------------------------ the dock on the overview and on a project
export function Compose({ fixed }) {
  const { prefs, projects, programs } = store.data, ready = projects.filter((p) => p.kind === "current");
  const path = fixed || (ready.some((p) => p.path === prefs.last) ? prefs.last : ready[0]?.path), p = projectOf(path), key = `new\n${fixed || ""}`, words = draft(key);
  const easy = ["maestro-direct", "maestro-lite"].includes(p?.version.template), care = prefs.care?.[path] || (easy ? "quick" : "standard");
  const there = Object.keys(TOOLS).filter((x) => programs[x]?.version), writer = there.includes(prefs.writer) || !there.length ? prefs.writer || "claude" : there[0], mine = prefs.models?.[writer] || {}, mode = prefs.mode || "edits";
  const [checks, set] = useState({}), [off, leave] = useState({}), pics = usePictures(key);
  useEffect(() => { if (care === "quick" && path && !checks[path]) api("/api/checks" + query({ project: path })).then((r) => set((all) => ({ ...all, [path]: r.checks })), () => {}); }, [care, path]);
  if (!p || p.kind !== "current") return null;
  const own = checks[path] || [];
  const give = async (start) => {
    const words = draft(key); // as it is now, not as it was drawn
    if (!words.trim()) return document.getElementById("words").focus();
    const r = await api("/api/give", { project: path, words, start, care, writer, mode, model: mine.model || "", effort: mine.effort || "", pictures: picturesOf(key).map((x) => x.id), ...(care === "quick" && checks[path] ? { checks: own.filter((c) => !off[c]) } : {}) });
    keep(key, "");
    dropPicture(key);
    prefer({ last: path });
    await refresh(0);
    if (start) go(link(path, r.task)); else toast("Đã ghi lại đúng từng chữ, chưa bắt đầu.");
  };
  const out = programs[writer] && (!programs[writer].version || programs[writer].signed === false);
  return html`<form class="dock" onSubmit=${(e) => e.preventDefault()}>
    ${out && html`<div class="warn-box"><${Programs} only=${writer} /></div>`}
    <div class=${`box${pics.over ? " over" : ""}`} ...${pics.on}><${Pictures} k=${key} /><${Words} id="words" focus value=${words} onchange=${(v) => keep(key, v)} onsend=${() => give(true).catch((e) => toast(e.message, true))} placeholder="Giao việc bằng lời của bạn. Dán ảnh chụp màn hình vào đây cũng được" aria-label="Việc cần làm" />
      <div class="row"><${AddPicture} take=${pics.take} />${!fixed && html`<${Menu} title="Dự án" items=${ready.map((x) => ({ id: x.path, name: x.name }))} value=${path} onpick=${(id) => prefer({ last: id })} />`}
        <${Menu} title="Kỹ tới đâu" items=${CARES} value=${care} onpick=${(id) => prefer({ care: { ...prefs.care, [path]: id } })} />
        <${Agent} writer=${writer} model=${mine.model || ""} effort=${mine.effort || ""} onpick=${(how) => prefer({ writer: how.writer, models: { ...prefs.models, [how.writer]: { model: how.model, effort: how.effort } } })} />
        <${ModeMenu} value=${mode} onpick=${(id) => prefer({ mode: id })} /><span class="gap"></span>
        ${words.trim() && html`<${Button} class="link" onclick=${() => give(false)}>Để sau<//>`}<${Button} class="send primary" icon="up" aria-label="Giao việc" disabled=${!words.trim()} onclick=${() => give(true)} /></div></div>
    <p class="under">${care === "quick" ? html`${own.length ? "Làm xong, app chạy: " : "Làm ngay. Dự án chưa có lệnh kiểm tra nào, nên chỉ có mắt bạn."}${own.map((c) => html`<label class="check"><input type="checkbox" checked=${!off[c]} onChange=${(e) => leave({ ...off, [c]: !e.target.checked })} /><code>${c}</code></label>`)}` : nameOf(CARES.map((c) => ({ id: c.id, name: c.about })), care)}</p></form>`;
}
