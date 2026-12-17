// The small parts that every page is made of. Every text from a project goes onto the page as text, never as HTML.
import { Component, h } from "./vendor/preact.js";
import { useEffect, useLayoutEffect, useRef, useState } from "./vendor/hooks.js";
import htm from "./vendor/htm.js";
import { changed, picture, store } from "./store.js";

export const html = htm.bind(h);
export { useEffect, useLayoutEffect, useRef, useState };

export const TOOLS = { claude: "Claude", codex: "Codex" };
export const CARES = [
  { id: "quick", name: "Nhanh", about: "Làm ngay. App chạy các lệnh kiểm tra sẵn có, rồi bạn xem." },
  { id: "standard", name: "Chuẩn", about: "Chốt tiêu chí trước. Làm xong, app tự chạy chứng cứ của từng tiêu chí." },
  { id: "careful", name: "Kỹ", about: "Như Chuẩn, thêm một model khác chỉ đọc và tìm chỗ sai. Tốn thêm hạn mức." },
];
export const MODES = [
  { id: "ask", name: "Hỏi tôi", about: "Xin phép trước khi sửa file hay chạy lệnh" },
  { id: "edits", name: "Tự sửa file", about: "Sửa file trong dự án không cần hỏi, chạy lệnh thì hỏi" },
  { id: "auto", name: "Tự làm", about: "Bộ duyệt tự động của Claude hoặc Codex quyết định thay bạn" },
];
export const nameOf = (list, id) => list.find((x) => x.id === id)?.name || id;

// ------------------------------------------------------------------ drawing
export function memo(draw, same = (a, b) => Object.keys({ ...a, ...b }).every((k) => a[k] === b[k])) { // drawn again only when what it is given has changed
  return class extends Component {
    shouldComponentUpdate(next) { return !same(next, this.props); }
    render(props) { return h(draw, props); }
  };
}

const ICONS = {
  plus: "M8 3.5v9M3.5 8h9", write: "M3 13l.6-2.7 7.2-7.2a1.2 1.2 0 0 1 1.7 0l.4.4a1.2 1.2 0 0 1 0 1.7l-7.2 7.2L3 13zM9.6 4.3l2.1 2.1", search: "M7 11.5a4.5 4.5 0 1 1 0-9 4.5 4.5 0 0 1 0 9zM10.3 10.3l3.2 3.2",
  side: "M2.5 3.5h11v9h-11zM6.2 3.5v9", panel: "M2.5 3.5h11v9h-11zM9.8 3.5v9", down: "M4.5 6.5L8 10l3.5-3.5", right: "M6.5 4.5L10 8l-3.5 3.5", left: "M9.5 4.5L6 8l3.5 3.5",
  check: "M3.5 8.6l2.9 2.9 6.1-7", cross: "M4.5 4.5l7 7M11.5 4.5l-7 7", up: "M8 13V3.5M4 7.4l4-4 4 4", play: "M5.5 3.8l6.8 4.2-6.8 4.2z", stop: "M5 5h6v6H5z",
  again: "M12.7 9.6a5 5 0 1 1-.2-3.6M13 3.2v3.1H9.9", undo: "M3.2 6.3h6.1a3.4 3.4 0 0 1 0 6.8H6M6 3.4L3.1 6.3 6 9.2", copy: "M6 5.8h6.8v7H6zM10 5.8V3.2H3.2v7H6", out: "M9.2 3.2h3.6v3.6M12.8 3.2L7.6 8.4M6.8 4.4H3.2v8.4h8.4V9.2",
  folder: "M2.5 12.5v-9h4L8 5.5h5.5v7z", set: "M2.8 5h5.4M11.8 5h1.4M2.8 11h1.4M7.8 11h5.4M10 6.8a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6zM6 12.8a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6z",
  terminal: "M3 4.5L6.5 8 3 11.5M8.2 12h4.8", eye: "M1.8 8S4 3.8 8 3.8 14.2 8 14.2 8 12 12.2 8 12.2 1.8 8 1.8 8zM8 9.9a1.9 1.9 0 1 0 0-3.8 1.9 1.9 0 0 0 0 3.8z", file: "M4 2.5h5l3 3v8H4zM9 2.5v3h3",
  ask: "M5.9 6.1a2.1 2.1 0 1 1 3 1.9c-.6.3-.9.7-.9 1.3M8 11.6v.1", say: "M2.8 3.5h10.4v7H7.4L4.6 13v-2.5H2.8z", minus: "M4.5 8h7", list: "M6 4.5h7M6 8h7M6 11.5h7M3.2 4.5h.1M3.2 8h.1M3.2 11.5h.1",
  image: "M2.5 3.5h11v9h-11zM2.5 10.6l3.1-3.1 2.6 2.6 1.9-1.9 3.4 3.4M10.4 6.1h.1", away: "M2.5 3.8h11v2.6h-11zM3.5 6.4v6.1h9V6.4M6.4 9h3.2", more: "M3.6 8h.1M8 8h.1M12.4 8h.1",
};
export const Icon = ({ name }) => html`<svg class="icon" viewBox="0 0 16 16" aria-hidden="true"><path d=${ICONS[name]} /></svg>`;
export const Keys = ({ k }) => html`<kbd aria-hidden="true">${k}</kbd>`;

export function toast(text, bad = false) {
  const el = document.getElementById("toast");
  el.textContent = text;
  el.className = bad ? "bad" : "";
  if (el.matches(":popover-open")) el.hidePopover();
  el.showPopover(); // above an open dialog too
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => el.hidePopover(), bad ? 9000 : 4500);
}
export async function copy(text, said = "Đã chép.") {
  await navigator.clipboard.writeText(text);
  toast(said);
}

// a button that shows that it works, and cannot be pressed twice
export function Button({ onclick, class: kind = "", icon, children, ...more }) {
  const [busy, set] = useState(false), live = useRef(true);
  useEffect(() => () => { live.current = false; }, []);
  async function press(e) {
    if (busy) return;
    set(true);
    try { await onclick?.(e); } catch (x) { toast(x.message, true); }
    if (live.current) set(false);
  }
  return html`<button type="button" class=${kind} aria-busy=${busy || undefined} onClick=${press} ...${more}>${icon && html`<${Icon} name=${icon} />`}${children}</button>`;
}

// ------------------------------------------------------------------ what opens over the page
let count = 0;
export function Pop({ label, title, class: kind = "", children, disabled }) {
  const [id] = useState(() => `pop${++count}`), [open, set] = useState(false), button = useRef(), box = useRef();
  useLayoutEffect(() => {
    if (!open) return;
    const at = button.current.getBoundingClientRect(), { style } = box.current, size = box.current.getBoundingClientRect(), up = at.top > innerHeight - at.bottom;
    style.left = `${Math.max(8, Math.min(at.left, innerWidth - size.width - 8))}px`;
    style.top = up ? "auto" : `${at.bottom + 6}px`;
    style.bottom = up ? `${innerHeight - at.top + 6}px` : "auto";
    style.maxHeight = `${(up ? at.top : innerHeight - at.bottom) - 16}px`;
  });
  return html`<button ref=${button} type="button" class=${kind} popovertarget=${id} aria-expanded=${open} title=${title} disabled=${disabled}>${label}</button>
    <div ref=${box} id=${id} popover="auto" class="pop" onBeforeToggle=${(e) => set(e.newState === "open")}>${open && children(() => box.current.hidePopover())}</div>`;
}

function arrows(e) {
  const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (!step) return;
  e.preventDefault();
  const all = [...e.currentTarget.querySelectorAll("button:not(:disabled)")];
  all[(all.indexOf(document.activeElement) + step + all.length) % all.length]?.focus();
}
export function Choices({ items, value, onpick, label }) {
  const box = useRef();
  useEffect(() => { (box.current.querySelector("[aria-checked=true]") || box.current.querySelector("button"))?.focus(); }, []);
  return html`<div ref=${box} class="menu" role="menu" aria-label=${label} onKeyDown=${arrows}>${items.map((i) => html`
    <button key=${i.id} type="button" role="menuitemradio" aria-checked=${i.id === value} disabled=${i.disabled} onClick=${() => onpick(i.id)}>
      <span class="tick">${i.id === value && html`<${Icon} name="check" />`}</span><strong>${i.name}</strong>${i.about && html`<small>${i.about}</small>`}</button>`)}</div>`;
}
export const Menu = ({ items, value, onpick, name, title, class: kind = "pick", disabled }) => html`<${Pop} title=${title} class=${kind} disabled=${disabled}
  label=${html`${name || nameOf(items, value)}<${Icon} name="down" />`}>${(close) => html`<${Choices} items=${items} value=${value} label=${title} onpick=${(id) => { close(); onpick(id); }} />`}<//>`;

// the actions on one row of a list: a small button on the row, and the right click on it
export const RowMenu = ({ items, label }) => html`<${Pop} title="Thêm" class="bare row-more" label=${html`<${Icon} name="more" /><span class="sr">${label}</span>`}>${(close) => html`<${Choices} label=${label} items=${items} onpick=${(id) => { close(); items.find((i) => i.id === id).run(); }} />`}<//>`;
export const onRowMenu = (e) => { const b = e.currentTarget.querySelector(".row-more"); if (b) { e.preventDefault(); b.click(); } };

export function show(draw) { store.dialog = draw; changed(); }
export const hide = () => show(null);
export function Dialog({ title, children, kind = "", loose, onclose = hide }) {
  const el = useRef();
  useEffect(() => { el.current.showModal(); return () => el.current?.close(); }, []);
  return html`<dialog ref=${el} class=${kind} aria-labelledby="dialog-title" onCancel=${(e) => { if (e.target === el.current) { e.preventDefault(); onclose(); } }} onClick=${(e) => loose && e.target === el.current && onclose()}>
    <div class="dialog-head"><h2 id="dialog-title">${title}</h2><button type="button" class="bare" aria-label="Đóng" onClick=${onclose}><${Icon} name="cross" /></button></div>
    <div class="dialog-body">${children}</div></dialog>`;
}
export function confirm(title, text, yes, run, danger) {
  show(() => html`<${Dialog} title=${title} kind="small" loose>${text.split("\n").map((t) => html`<p>${t}</p>`)}
    <p class="row end"><button type="button" onClick=${hide}>Thôi</button><${Button} class=${danger ? "primary danger" : "primary"} onclick=${async () => { await run(); hide(); }}>${yes}<//></p><//>`);
}

// the words as they were sent: the lines that name the pictures become the pictures
const SENT = /\n*Ảnh kèm theo, mở từng file để xem:\n((?:- `[^`]+`\n?)+)/;
export function sentPictures(text = "") {
  const m = SENT.exec(text);
  return m ? { text: text.replace(SENT, "").trim(), files: [...m[1].matchAll(/pictures\/([0-9a-f]{16}\.\w+)`/g)].map((x) => x[1]) } : { text, files: [] };
}
export const Sent = ({ t, files }) => files.length > 0 && html`<ul class="pictures sent" aria-label="Ảnh bạn gửi kèm">${files.map((f, i) => html`<li key=${f}><button type="button" title="Xem lớn" onClick=${() => show(() => html`<${Dialog} title=${`Ảnh ${i + 1} bạn gửi kèm`} kind="zoom" loose><div class="picture" tabindex="0"><img src=${picture(t, f)} alt=${`Ảnh ${i + 1} bạn gửi kèm`} /></div><//>`)}><img src=${picture(t, f)} alt=${`Ảnh ${i + 1} bạn gửi kèm`} loading="lazy" /></button></li>`)}</ul>`;

// a box that grows with the words. Enter sends, and Enter that ends a Vietnamese syllable does not.
export function Words({ value, onchange, onsend, focus, ...more }) {
  const el = useRef();
  useLayoutEffect(() => {
    const { style, scrollHeight } = (el.current.style.height = "auto", el.current);
    style.height = `${Math.min(scrollHeight + 2, Math.max(120, innerHeight * 0.36))}px`;
  }, [value]);
  useEffect(() => { if (focus) el.current.focus(); }, []);
  return html`<textarea ref=${el} rows="1" value=${value} onInput=${(e) => onchange(e.target.value)} onKeyDown=${(e) => {
    if (e.key !== "Enter" || e.shiftKey || e.altKey || e.isComposing || e.keyCode === 229) return;
    e.preventDefault();
    onsend();
  }} ...${more}></textarea>`;
}

// ------------------------------------------------------------------ time
const relative = new Intl.RelativeTimeFormat("vi", { numeric: "auto" });
export const when = (at) => (typeof at === "number" ? at * 1000 : Date.parse(at));
export function ago(at) {
  const s = (when(at) - Date.now()) / 1000, far = Math.abs(s);
  if (!s && s !== 0) return "";
  if (far < 60) return "vừa xong";
  const [max, unit] = [[3600, "minute"], [86400, "hour"], [604800, "day"], [2629800, "week"], [31557600, "month"], [Infinity, "year"]].find(([m]) => far < m);
  return relative.format(Math.round(s / { 3600: 60, 86400: 3600, 604800: 86400, 2629800: 604800, 31557600: 2629800 }[max] || s / 31557600), unit);
}
export const Ago = ({ at }) => html`<time datetime=${new Date(when(at) || 0).toISOString()} title=${new Date(when(at)).toLocaleString("vi-VN")}>${ago(at)}</time>`;
export const oclock = (at) => new Date(when(at)).toLocaleString("vi-VN", Math.abs(Date.now() - when(at)) > 72e6 ? { hour: "2-digit", minute: "2-digit", day: "numeric", month: "numeric" } : { hour: "2-digit", minute: "2-digit" });
export function span(s) { // 0:42, 4:12, 2 giờ 05
  s = Math.max(1, Math.round(s));
  const two = (n) => String(n).padStart(2, "0");
  return s < 3600 ? `${Math.floor(s / 60)}:${two(s % 60)}` : s < 86400 ? `${Math.floor(s / 3600)} giờ ${two(Math.floor(s / 60) % 60)}` : `${Math.round(s / 86400)} ngày`;
}
export const secs = (s) => `${String(s < 10 ? Math.round(s * 10) / 10 : Math.round(s)).replace(".", ",")} giây`;
export function Clock({ from, to }) {
  const [, tick] = useState(0);
  useEffect(() => { if (!to) { const timer = setInterval(() => tick((n) => n + 1), 1000); return () => clearInterval(timer); } }, [!to]);
  return html`<span class="clock">${span((to || Date.now() / 1000) - from)}</span>`;
}
export const number = (n) => n.toLocaleString("vi-VN");
export const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase(); // "xuất" is found by "xuat"

// ------------------------------------------------------------------ what agents write: the part of Markdown that they use
function words(text) {
  return text.split(/(`[^`\n]+`|\*\*[^*\n]+\*\*|\[[^\]\n]+\]\([^)\s]+\))/).map((part, i) => {
    if (!(i % 2)) return part;
    if (part[0] === "`") return html`<code>${part.slice(1, -1)}</code>`;
    if (part[0] === "*") return html`<strong>${part.slice(2, -2)}</strong>`;
    const [, label, to] = part.match(/^\[(.+)\]\((.+)\)$/);
    return /^https?:\/\//.test(to) ? html`<a href=${to} target="_blank" rel="noreferrer">${label}</a>` : html`<span title=${to}>${label}</span>`;
  });
}
export const Md = memo(({ text }) => {
  const out = [], lines = text.split("\n");
  for (let i = 0; i < lines.length;) {
    const line = lines[i], fence = line.match(/^\s*(```+|~~~+)/), item = /^(\s*)([-*+]|\d+[.)])\s+/;
    if (fence) {
      const end = lines.findIndex((l, j) => j > i && l.trim().startsWith(fence[1])), last = end < 0 ? lines.length : end;
      out.push(html`<pre>${lines.slice(i + 1, last).join("\n")}</pre>`);
      i = last + 1;
    } else if (/^\s*\|.*\|\s*$/.test(line) && /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i + 1] || "")) {
      const rows = [];
      for (; /^\s*\|.*\|\s*$/.test(lines[i] || ""); i++) rows.push(lines[i].trim().slice(1, -1).split("|").map((c) => c.trim()));
      out.push(html`<div class="wide"><table><thead><tr>${rows[0].map((c) => html`<th>${words(c)}</th>`)}</tr></thead><tbody>${rows.slice(2).map((r) => html`<tr>${r.map((c) => html`<td>${words(c)}</td>`)}</tr>`)}</tbody></table></div>`);
    } else if (/^#{1,6}\s/.test(line)) {
      out.push(html`<p class="heading">${words(line.replace(/^#+\s+/, ""))}</p>`);
      i++;
    } else if (item.test(line)) {
      const list = [], numbered = /^\s*\d/.test(line);
      for (; i < lines.length && (item.test(lines[i]) || (/^\s{2,}\S/.test(lines[i]) && list.length)); i++) {
        if (item.test(lines[i])) list.push({ deep: lines[i].match(/^\s*/)[0].length > 1, text: lines[i].replace(item, "") }); else list[list.length - 1].text += " " + lines[i].trim();
      }
      out.push(html`<${numbered ? "ol" : "ul"} class="md-list">${list.map((l) => html`<li class=${l.deep ? "deep" : ""}>${words(l.text)}</li>`)}<//>`);
    } else if (!line.trim()) i++;
    else {
      const from = i;
      for (; i < lines.length && lines[i].trim() && !item.test(lines[i]) && !/^(\s*(```|~~~)|#{1,6}\s)/.test(lines[i]); i++);
      out.push(html`<p>${lines.slice(from, i).flatMap((l, n) => (n ? [html`<br />`, ...words(l)] : words(l)))}</p>`);
    }
  }
  return html`<div class="md">${out}</div>`;
});
