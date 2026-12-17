// One box to reach everything, and the list of shortcuts.
import { go, link, store } from "./store.js";
import { Dialog, Icon, Keys, TOOLS, hide, html, plain, useEffect, useRef, useState } from "./ui.js";
import { Head, says } from "./home.js";

export function Palette({ commands }) {
  const [text, type] = useState(""), [at, move] = useState(0), list = useRef(), wanted = plain(text).split(/\s+/).filter(Boolean);
  const all = [
    ...store.data.projects.flatMap((p) => [...p.tasks, ...p.team].map((t) => ({ name: t.title, about: `${p.name} · ${t.away ? "đã cất" : says(t)}`, head: t, run: () => go(link(p.path, t.folder, t.branch)), first: t.away ? 0 : t.needs ? 3 : t.job ? 2 : 1 }))),
    ...commands.map((c) => ({ ...c, first: 2 })),
    ...store.data.projects.map((p) => ({ name: p.name, about: "Dự án", icon: "folder", run: () => go(link(p.path)), first: 1 })),
  ].map((x) => ({ ...x, text: plain(`${x.name} ${x.about || ""}`) })).filter((x) => wanted.every((w) => x.text.includes(w)))
    .sort((a, b) => (wanted.length ? plain(b.name).startsWith(wanted[0]) - plain(a.name).startsWith(wanted[0]) : 0) || b.first - a.first).slice(0, 40);
  const here = Math.min(at, all.length - 1), run = (x) => { hide(); x.run(); };
  useEffect(() => { list.current?.querySelector("[aria-selected=true]")?.scrollIntoView({ block: "nearest" }); }, [here]);
  const keys = (e) => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (step) { e.preventDefault(); move((here + step + all.length) % all.length); } else if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229 && all[here]) { e.preventDefault(); run(all[here]); }
  };
  return html`<${Dialog} title="Tìm" kind="palette" loose><input type="text" role="combobox" aria-expanded="true" aria-controls="found" aria-activedescendant=${all.length ? `found-${here}` : undefined} autofocus autocomplete="off" spellcheck="false"
      placeholder="Tìm việc, dự án, lệnh. Gõ không dấu cũng được" value=${text} onInput=${(e) => { type(e.target.value); move(0); }} onKeyDown=${keys} aria-label="Tìm" />
    <ul id="found" role="listbox" ref=${list}>${all.map((x, i) => html`<li key=${i} id=${`found-${i}`} role="option" aria-selected=${i === here} onPointerMove=${() => i !== here && move(i)} onClick=${() => run(x)}>
      ${x.head ? html`<${Head} t=${x.head} />` : html`<${Icon} name=${x.icon || "right"} />`}<strong>${x.name}</strong>${x.about && html`<small>${x.about}</small>`}${x.keys && html`<${Keys} k=${x.keys} />`}</li>`)}</ul>
    ${!all.length && html`<p class="hint">Không thấy gì. Thử từ khác.</p>`}<//>`;
}
export const Shortcuts = ({ commands }) => html`<${Dialog} title="Phím tắt" kind="small" loose><dl class="shortcuts">${commands.filter((c) => c.keys).map((c) => html`<dt>${c.name}</dt><dd><${Keys} k=${c.keys} /></dd>`)}
  <dt>Gửi lời nhắn, giao việc</dt><dd><${Keys} k="⏎" /></dd><dt>Xuống dòng khi viết</dt><dd><${Keys} k="⇧ ⏎" /></dd></dl><//>`;
