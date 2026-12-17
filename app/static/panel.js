// Beside the sheet: the log, the changes, the page itself, and the documents that the agents wrote.
import { Diff } from "./diff.js";
import { Log } from "./log.js";
import { api, open, prefer, query, store } from "./store.js";
import { Button, Icon, Md, html, useEffect, useRef, useState } from "./ui.js";

export const TABS = [["log", "Nhật ký", "list"], ["diff", "Thay đổi", "write"], ["look", "Xem thử", "eye"], ["docs", "Hồ sơ", "file"]];

function Docs({ t }) {
  const [at, set] = useState(""), [text, fill] = useState(null);
  useEffect(() => { if (at) { fill(null); api("/api/file" + query({ project: t.project, task: t.name, file: at })).then((r) => fill(r.text), (e) => fill(e.message)); } }, [at, t.v]);
  if (!t.files?.length) return html`<p class="empty">Phiếu nghiệm thu, kết quả kiểm chứng và các tài liệu agent viết cho việc này sẽ nằm ở đây. Chúng đi cùng code trong Git, nên cả nhóm đọc được.</p>`;
  return html`<div class="docs"><ul>${t.files.map((f) => html`<li key=${f}><button type="button" aria-expanded=${f === at} onClick=${() => set(f === at ? "" : f)}><${Icon} name=${f === at ? "down" : "right"} />${f}</button>
    ${f === at && (text === null ? html`<p class="empty">Đang đọc…</p>` : f.endsWith(".md") ? html`<${Md} text=${text} />` : html`<pre tabindex="0">${text}</pre>`)}</li>`)}</ul></div>`;
}

// "3000", ":3000/orders", "localhost:3000" and "http://127.0.0.1:3000" are all understood. Always by name: then the page keeps its login inside this one
const local = (typed) => {
  const [, host, port, path] = typed.trim().match(/^(?:http:\/\/)?(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\])?:?(\d{2,5})?(\/.*)?$/i) || [];
  return host || port ? `http://localhost${port ? `:${port}` : ""}${path || "/"}` : "";
};
const SIZES = [[360, "Điện thoại"], [768, "Máy tính bảng"], [0, "Vừa khung"]];
function Look({ t }) {
  const known = t.sheet?.criteria.map((c) => c.proof.url).find((u) => /^https?:\/\/(localhost|127\.0\.0\.1)/.test(u)) || "", { prefs } = store.data;
  const [typed, type] = useState(prefs.ports?.[t.project] || known), [url, show] = useState(""), [size, fit] = useState(0), [again, turn] = useState(0), box = useRef(), [wide, measure] = useState(0), [no, say] = useState("");
  useEffect(() => { const seen = new ResizeObserver(([e]) => measure(e.contentRect.width)); seen.observe(box.current); return () => seen.disconnect(); }, []);
  const go = () => {
    const to = local(typed);
    if (!to) return say(typed.trim() ? "Chỉ mở được trang chạy trên máy này, ví dụ localhost:3000." : "");
    say("");
    type(to);
    show(to);
    turn(again + 1);
    prefer({ ports: { ...prefs.ports, [t.project]: to } });
  };
  const scale = size && wide ? Math.min(1, wide / size) : 1;
  return html`<div class="look"><form class="row" onSubmit=${(e) => { e.preventDefault(); go(); }}><input type="text" value=${typed} onInput=${(e) => type(e.target.value)} placeholder="http://localhost:3000" aria-label="Địa chỉ trang đang chạy trên máy" spellcheck="false" autocomplete="off" />
      <${Button} icon="again" aria-label="Mở hoặc tải lại" onclick=${go} /></form>
    ${no && html`<p class="error" role="alert">${no}</p>`}
    <p class="tabs" role="group" aria-label="Cỡ màn hình">${SIZES.map(([w, name]) => html`<button type="button" aria-pressed=${w === size} onClick=${() => fit(w)}>${name}</button>`)}</p>
    <div class="screen" ref=${box}>${url ? html`<iframe key=${again} src=${url} title="Trang đang chạy" sandbox="allow-scripts allow-forms allow-same-origin allow-popups allow-modals" style=${size ? { width: `${size}px`, height: `${100 / scale}%`, transform: `scale(${scale})` } : {}}></iframe>`
      : html`<p class="empty">Mở server của dự án, ví dụ <code>npm run dev</code>, rồi nhập địa chỉ của nó ở trên để bấm thử ngay tại đây.</p>`}</div></div>`;
}

export function Panel({ tab }) {
  const { project, task, branch } = store.route, t = open(project, task, branch);
  if (!t.sheet) return tab === "docs" ? html`<p class="empty">Chuyển sang nhánh ${branch} để đọc hồ sơ của việc này.</p>` : null;
  return { log: html`<${Log} key=${t.id} t=${t} />`, diff: html`<${Diff} key=${t.id} t=${t} />`, look: html`<${Look} key=${t.id} t=${t} />`, docs: html`<${Docs} key=${t.id} t=${t} />` }[tab];
}
