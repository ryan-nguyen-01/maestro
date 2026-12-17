// What the task has changed in the project, and the user's remarks beside the lines.
import { api, changed, patch, refresh, store } from "./store.js";
import { Count } from "./log.js";
import { Button, Icon, TOOLS, Words, html, memo, toast, useEffect, useState } from "./ui.js";

const STATES = { A: "mới", M: "", D: "đã xoá", R: "đổi tên" };

function rowsOf(text) {
  const rows = [];
  let a = 0, b = 0, inside = false;
  for (const l of text.split("\n")) {
    const at = l.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@ ?(.*)/);
    if (at) { [a, b, inside] = [+at[1], +at[2], true]; rows.push({ kind: "hunk", text: at[3] }); }
    else if (l.startsWith("diff --git")) inside = false;
    else if (/^Binary files/.test(l)) rows.push({ kind: "hunk", text: "File nhị phân, không có gì để đọc." });
    else if (!inside) continue;
    else if (l[0] === "+") rows.push({ kind: "add", b: b++, text: l.slice(1) });
    else if (l[0] === "-") rows.push({ kind: "del", a: a++, text: l.slice(1) });
    else if (l[0] === " ") rows.push({ kind: "", a: a++, b: b++, text: l.slice(1) });
  }
  // in lines that were changed, show which part
  for (let i = 0; i < rows.length; i++) {
    if (rows[i].kind !== "del") continue;
    let dels = i, adds;
    while (rows[dels]?.kind === "del") dels++;
    for (adds = dels; rows[adds]?.kind === "add";) adds++;
    for (let k = 0; k < Math.min(dels - i, adds - dels); k++) {
      const x = rows[i + k], y = rows[dels + k], most = Math.min(x.text.length, y.text.length);
      let from = 0, to = 0;
      while (from < most && x.text[from] === y.text[from]) from++;
      while (to < most - from && x.text[x.text.length - 1 - to] === y.text[y.text.length - 1 - to]) to++;
      if ((from + to) * 3 > most) { x.part = [from, x.text.length - to]; y.part = [from, y.text.length - to]; }
    }
    i = adds - 1;
  }
  return rows;
}
export const beside = (f) => (f.you ? "bạn tự sửa" : f.mixed ? `lẫn dòng của việc “${f.also?.[0]}”` : ""); // whose changes are in it, when they are not only of this task
const shapeOf = (rows) => `diff${rows.some((r) => r.a) && rows.some((r) => r.b) ? "" : " one"}`, SIGNS = { add: "thêm: ", del: "bỏ: " };
const Code = ({ r }) => r.part && r.part[1] > r.part[0] ? html`${r.text.slice(0, r.part[0])}<mark>${r.text.slice(...r.part)}</mark>${r.text.slice(r.part[1])}` : r.text || " ";

export const Patch = memo(({ text }) => { // only to read: what an agent asks to change
  const rows = rowsOf(text);
  return html`<table class=${shapeOf(rows)}><tbody>${rows.map((r) => r.kind === "hunk" ? html`<tr class="hunk"><td colspan="3">${r.text || "⋯"}</td></tr>`
    : html`<tr class=${r.kind}><td class="no">${r.a}</td><td class="no">${r.b}</td><td class="code"><span class="sr">${SIGNS[r.kind]}</span><${Code} r=${r} /></td></tr>`)}</tbody></table>`;
});

const File = memo(({ t, file, text, count }) => {
  const [all, whole] = useState(false), [at, write] = useState(null), [words, set] = useState("");
  if (text === null || text === undefined) return html`<p class="empty">Đang đọc…</p>`;
  if (text.error) return html`<p class="empty">${text.error}</p>`;
  const rows = rowsOf(text), shown = all ? rows : rows.slice(0, 700);
  const note = (r) => {
    if (words.trim()) t.notes.push({ file, line: r.b ?? r.a, key: `${r.kind === "del" ? "a" : "b"}${r.b ?? r.a}`, code: r.text, text: words.trim() });
    write(null);
    set("");
    changed();
  };
  return html`<table class=${shapeOf(rows)}><tbody>${shown.map((r, i) => {
    if (r.kind === "hunk") return html`<tr class="hunk"><td colspan="3">${r.text || "⋯"}</td></tr>`;
    const key = `${r.kind === "del" ? "a" : "b"}${r.b ?? r.a}`, mine = t.notes.filter((n) => n.file === file && n.key === key);
    return html`<tr class=${r.kind}><td class="no">${r.a}</td><td class="no">${r.b}</td><td class="code"><button type="button" class="remark" aria-label=${`Góp ý ở dòng ${r.b ?? r.a}`} onClick=${() => { write(i); set(""); }}><${Icon} name="plus" /></button>
        <span class="sr">${SIGNS[r.kind]}</span><${Code} r=${r} /></td></tr>
      ${mine.map((n) => html`<tr class="remarks"><td colspan="3"><div><p>${n.text}</p><button type="button" class="bare" aria-label="Bỏ góp ý này" onClick=${() => { t.notes = t.notes.filter((x) => x !== n); changed(); }}><${Icon} name="cross" /></button></div></td></tr>`)}
      ${at === i && html`<tr class="remarks"><td colspan="3"><div class="writes"><${Words} focus value=${words} onchange=${set} onsend=${() => note(r)} placeholder="Chỗ này cần đổi gì?" aria-label="Góp ý" />
        <p class="row end"><button type="button" class="link" onClick=${() => write(null)}>Thôi</button><button type="button" onClick=${() => note(r)}>Ghi lại</button></p></div></td></tr>`}`;
  })}</tbody></table>${rows.length > shown.length && html`<button type="button" class="link more" onClick=${() => whole(true)}>Hiện nốt ${rows.length - shown.length} dòng</button>`}`;
}, (a, b) => a.text === b.text && a.count === b.count && a.file === b.file);

export async function showFile(t, file, how) {
  const r = await api("/api/show", { project: t.project, file, how });
  if (!r.opened) toast(`Không mở được bằng ${r.with}.`, true);
}

export async function sendNotes(t, text = "") {
  await api("/api/say", { project: t.project, task: t.name, text, comments: t.notes.map(({ key, ...n }) => n) });
  t.notes = [];
  toast(`Đã gửi cho ${TOOLS[t.sheet.writer]}.`);
  refresh();
}

export function Diff({ t }) {
  const files = t.code?.files || [], own = files.filter((f) => !f.records), notes = files.filter((f) => f.records);
  const [open, set] = useState(null), [records, showRecords] = useState(false);
  const isOpen = (f) => (open ? open.has(f.path) : own.length <= 4 && f.added + f.removed < 300 && !f.records);
  const toggle = (path) => { const now = new Set(files.filter(isOpen).map((f) => f.path)); now[now.has(path) ? "delete" : "add"](path); set(now); };
  useEffect(() => {
    const file = store.at?.file;
    if (!file) return;
    if (!isOpen(files.find((f) => f.path === file) || {})) toggle(file);
    setTimeout(() => document.querySelector(`[data-file="${CSS.escape(file)}"]`)?.scrollIntoView({ block: "start" }), 60);
  }, [store.at]);
  const shown = records ? files : own;
  useEffect(() => { for (const f of shown) if (isOpen(f)) patch(t, f.path); });
  if (!files.length) return html`<p class="empty">${t.sheet?.base ? "Việc này chưa đổi file nào." : "Khi agent sửa file, thay đổi hiện ở đây theo từng dòng."}</p>`;
  return html`<div class="files">
    <p class="total">${own.length} file <${Count} added=${own.reduce((n, f) => n + f.added, 0)} removed=${own.reduce((n, f) => n + f.removed, 0)} /></p>
    ${shown.map((f) => html`<section key=${f.path} data-file=${f.path}><button type="button" class="file" aria-expanded=${isOpen(f)} onClick=${() => toggle(f.path)}><${Icon} name=${isOpen(f) ? "down" : "right"} />
      <span class="path" title=${f.was ? `${f.was} → ${f.path}` : f.path}><span>${f.path.split("/").slice(0, -1).join("/")}${f.path.includes("/") && "/"}</span><strong>${f.path.split("/").pop()}</strong></span>${[STATES[f.state], beside(f)].filter(Boolean).map((x) => html`<small>${x}</small>`)}<${Count} ...${f} /></button>
      ${isOpen(f) && f.state !== "D" && html`<p class="row open-with"><${Button} class="link" icon="write" onclick=${() => showFile(t, f.path, "editor")}>Mở bằng ${store.data.editor || "app mặc định"}<//><${Button} class="link" icon="folder" onclick=${() => showFile(t, f.path, "finder")}>${/Mac/.test(navigator.platform) ? "Hiện trong Finder" : "Mở thư mục"}<//></p>`}
      ${isOpen(f) && f.also && !f.mixed && html`<p class="hint also">Việc “${f.also[0]}” cũng sửa file này. Ở đây chỉ có phần của việc đang xem.</p>`}
      ${isOpen(f) && html`<${File} t=${t} file=${f.path} text=${t.patches?.[f.path]} count=${t.notes.length} />`}</section>`)}
    ${notes.length > 0 && html`<button type="button" class="link" onClick=${() => showRecords(!records)}>${records ? "Ẩn" : "Hiện"} ${notes.length} file ghi chép của Maestro</button>`}</div>
    ${t.notes.length > 0 && html`<div class="send-notes"><span>${t.notes.length} góp ý chưa gửi</span><${Button} class="primary" onclick=${() => sendNotes(t)}>Gửi cho ${TOOLS[t.sheet.writer]}<//></div>`}`;
}
