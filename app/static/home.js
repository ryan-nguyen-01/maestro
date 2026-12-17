// The overview, where every project is a part of one score, and the page of one project.
import { STATES, Terminal, taskMenu } from "./sheet.js";
import { AddProject, Domain, NewProject, Programs, Template, Update } from "./projects.js";
import { api, go, link, projectOf, refresh, store } from "./store.js";
import { Ago, Button, Icon, RowMenu, TOOLS, html, onRowMenu, show, toast, useState } from "./ui.js";

const PHASES = [["waiting", "Chờ bắt đầu"], ["analysis", "Phân tích"], ["building", "Đang làm"], ["checking", "Kiểm tra"], ["done", "Xong"]];
const LIVE = { agreeing: "đang lập phiếu", working: "đang làm", proving: "đang chạy chứng cứ", checking: "đang soi" };
const templateOf = (id) => store.data.templates.find((t) => t.id === id)?.title || id || "chưa rõ mẫu";
const domainOf = (id) => store.data.domains.find((d) => d.id === id)?.title || id;

export const says = (t) => t.needs || (LIVE[t.job?.stage] ? `${t.job.stage === "proving" ? "Máy" : TOOLS[t.job.tool]} ${LIVE[t.job.stage]}` : t.job?.stage === "stopped" ? "Đã dừng" : t.job?.stage === "queued" ? "Chờ tới lượt" : t.job?.stage === "answered" ? "Đã trả lời" : STATES[t.state] || t.state);
export const glyph = (t) => (t.needs ? "waits" : LIVE[t.job?.stage] ? "plays" : t.job?.stage === "stopped" ? "paused" : t.phase === "done" ? "done" : t.phase === "waiting" ? "rest" : "");
export const needsOf = () => store.data.projects.flatMap((p) => p.needs.map((n) => ({ ...n, p }))).sort((a, b) => ("ask" in b) - ("ask" in a));

// ------------------------------------------------------------------ what waits for the user
function Need({ n }) {
  const { p } = n, quick = n.kind === "permission" && n.verb === "run"; // the whole command is on this line, so it can be allowed from here
  return html`<li><div><p class="what">${quick ? html`<code>${n.what}</code>` : n.what}</p><p class="hint">${p.name} · ${n.why}${n.since > 0 && html` · <${Ago} at=${n.since} />`}</p></div>
    ${quick && html`<${Button} class="primary" onclick=${() => api("/api/answer", { project: p.path, task: n.task, ask: n.ask, how: "yes" }).then(() => refresh(0))}>Cho phép<//>`}
    ${n.act === "update" ? html`<button type="button" onClick=${() => show(() => html`<${Update} p=${p} />`)}>Xem bản cập nhật</button>` : html`<a class="button" href=${n.act === "continue" ? link(p.path) : link(p.path, n.task)}>${n.act === "continue" ? "Trả lời" : "Xem"}</a>`}</li>`;
}

export function Home() {
  const [all, set] = useState(false), needs = needsOf(), shown = all || needs.length <= 6 ? needs : needs.slice(0, 5), { projects } = store.data;
  document.title = needs.length ? `(${needs.length}) Maestro` : "Maestro";
  if (!projects.length) return html`<${Welcome} />`;
  return html`<div class="page home"><h1>${needs.length ? html`<mark>${needs.length} việc</mark> đang chờ bạn` : "Không có gì đang chờ bạn"}</h1>
    ${needs.length > 0 ? html`<ul class="needs">${shown.map((n) => html`<${Need} key=${[n.p.path, n.task, n.ask, n.what].join()} n=${n} />`)}</ul>${shown.length < needs.length && html`<button type="button" class="link" onClick=${() => set(true)}>Xem ${needs.length - shown.length} việc còn lại</button>`}`
      : html`<p class="hint">Khi agent cần bạn duyệt, trả lời hay nghiệm thu, việc đó hiện ở đây.</p>`}
    <section class="parts" aria-labelledby="parts-title"><h2 id="parts-title" class="sr">Các dự án</h2>
      <div class="bars" aria-hidden="true"><span></span>${PHASES.map(([, label]) => html`<span>${label}</span>`)}</div>${projects.map((p) => html`<${Part} key=${p.path} p=${p} />`)}</section></div>`;
}

// a project is a row of the board, a phase is a column, and a task is a card in it
function Part({ p }) {
  const trouble = { missing: "Không còn thư mục này trên máy.", none: "Thư mục không còn Maestro.", broken: "Không đọc được dự án này.", old: "Dùng Maestro từ trước bản 3. Cập nhật để xem công việc." }[p.kind];
  const all = [...p.tasks, ...p.team].filter((t) => !t.away), update = () => show(() => html`<${Update} p=${p} />`);
  return html`<article class="part"><div class="part-head"><h3>${trouble && p.kind !== "old" ? p.name : html`<a href=${link(p.path)}>${p.name}</a>`}</h3><p>${[templateOf(p.version.template), p.domain && domainOf(p.domain)].filter(Boolean).join(", ")}</p>
      ${p.version.update && p.kind === "current" && html`<button type="button" class="link" onClick=${update}>Có bản ${p.version.available === p.version.version ? "mới" : p.version.available}</button>`}</div>
    ${trouble ? html`<div class="bar rest"><p>${trouble}</p>${p.kind === "old" ? html`<button type="button" onClick=${update}>Xem bản cập nhật</button>` : html`<${Button} onclick=${() => forget(p)}>Bỏ khỏi danh sách<//>`}</div>`
      : !all.length ? html`<div class="bar rest"><p>Chưa có việc nào.</p></div>`
        : PHASES.map(([id, label]) => { const here = all.filter((t) => t.phase === id), most = id === "done" ? 2 : 4; return html`<div key=${id} class=${`bar ${id}${here.length ? "" : " empty"}`}><h4>${label}</h4><ul>${here.slice(0, most).map((t) => html`<li key=${t.folder}><${Note} p=${p} t=${t} /></li>`)}
          ${here.length > most && html`<li><a class="more" href=${link(p.path)}>và ${here.length - most} việc nữa</a></li>`}</ul></div>`; })}</article>`;
}
export const Head = ({ t }) => html`<i class=${`head ${glyph(t)}${t.branch ? " team" : ""}`} aria-hidden="true"></i>`;
const Note = ({ p, t }) => html`<a class=${`note ${glyph(t)}`} href=${link(p.path, t.folder, t.branch)} title=${`${t.title}\n${says(t)}${t.branch ? `, nhánh ${t.branch} của ${t.author}` : ""}`}><${Head} t=${t} /><span>${t.title}</span><span class="sr">, ${says(t)}</span>${t.branch && html`<small>${t.author}</small>`}</a>`;

function Welcome() {
  const there = Object.values(store.data.programs), ready = there.some((x) => x.version && x.signed !== false);
  return html`<div class="page welcome"><h1>Giao việc cho Claude và Codex. Nhận lại kèm chứng cứ.</h1>
    <p>Bạn nói việc cần làm. Maestro chốt với bạn thế nào là xong, để agent làm, rồi tự chạy kiểm tra trước khi đưa bạn nghiệm thu.</p>
    <p class="row"><button type="button" class="primary" onClick=${() => show(() => html`<${NewProject} />`)}>Tạo dự án</button><button type="button" onClick=${() => show(() => html`<${AddProject} />`)}>Thêm dự án có sẵn</button></p>
    ${there.length > 0 && html`<section class="set-up"><h2>${ready ? "Chương trình trên máy này" : "Trước hết: cài và đăng nhập một trong hai"}</h2><${Programs} /></section>`}</div>`;
}

// ------------------------------------------------------------------ one project
export async function forget(p) {
  await api("/api/forget", { project: p.path });
  toast(`Đã bỏ ${p.name} khỏi danh sách. Thư mục vẫn còn nguyên.`);
  go("#/");
  refresh(0);
}

export function Project() {
  const p = projectOf(store.route.project);
  document.title = p ? `${p.name} - Maestro` : "Maestro";
  if (!p || !["current", "old"].includes(p.kind)) return html`<div class="page"><h1>${p?.name || "Không có dự án này trong danh sách"}</h1>${p && html`<p class="hint">Không đọc được dự án này.</p><p class="row"><${Button} onclick=${() => forget(p)}>Bỏ khỏi danh sách<//></p>`}</div>`;
  const every = [...p.tasks, ...p.team], all = every.filter((t) => !t.away), away = every.filter((t) => t.away), update = () => show(() => html`<${Update} p=${p} />`), { version: v, handoff: f } = p;
  const paused = (t) => !t.needs && t.job?.stage === "stopped", rest = all.filter((t) => !t.needs && !paused(t));
  const groups = [["Đang chờ bạn", all.filter((t) => t.needs)], ...["building", "checking", "analysis"].map((id) => [PHASES.find(([x]) => x === id)[1], rest.filter((t) => t.phase === id)]),
    ["Tạm dừng", all.filter(paused)], ["Chưa bắt đầu", rest.filter((t) => t.phase === "waiting")], ["Xong", rest.filter((t) => t.phase === "done")]].filter(([, list]) => list.length);
  const outside = f && !(p.tasks.find((t) => t.folder === f.task)?.job); // the app knows its own tasks better than the note from a terminal
  return html`<div class="page project"><h1>${p.name}</h1><div class="two"><div>
      ${p.kind === "old" ? html`<p>Dự án này dùng Maestro từ trước bản 3. Cập nhật để xem và giao việc tại đây.</p><p class="row"><button type="button" class="primary" onClick=${update}>Xem bản cập nhật</button></p>` : html`
        ${outside && html`<section class="resume"><h2>Lần trước dừng ở đây</h2><p>${f.step || "Chưa ghi bước nào"}</p><p class="hint">${TOOLS[f.tool] && `${TOOLS[f.tool]}, `}${f.at && html`<${Ago} at=${f.at} />`}</p>
          ${[...f.questions, f.blocker].filter(Boolean).map((q) => html`<p class="waits">${q}</p>`)}<${Terminal} p=${p} /></section>`}
        ${!groups.length && html`<p class="hint">Chưa có việc nào. Viết việc đầu tiên vào ô bên dưới.</p>`}
        ${groups.map(([label, list]) => html`<${Group} key=${label} label=${label} list=${list} p=${p} />`)}
        ${away.length > 0 && html`<details class="away-list"><summary>Đã cất ${away.length} việc</summary><${Group} label="" list=${away} p=${p} /></details>`}`}</div>
    <aside aria-label="Thiết lập dự án">
      <section><h2>Mẫu</h2><p>${templateOf(v.template)}</p><p class="hint">${v.template || "không rõ"} ${v.version || "từ trước bản 3"}</p>
        ${v.update ? html`<button type="button" onClick=${update}>${v.available !== v.version ? `Cập nhật lên ${v.available}` : `Cập nhật ${v.changes} chỗ đã đổi`}</button>` : html`<p class="hint">Đang là bản mới nhất có trên máy.</p>`}
        <button type="button" class="link" onClick=${() => show(() => html`<${Template} p=${p} />`)}>Đổi mẫu</button></section>
      ${p.kind === "current" && html`<${Domain} p=${p} />`}
      <section><h2>Thư mục</h2><p class="path">${p.path}</p><p class="hint">${p.git ? `Nhánh ${p.git.branch || "không tên"}, ${p.git.changed ? `${p.git.changed} file chưa commit` : "đã commit hết"}` : "Chưa có Git, nên chưa chia sẻ được với nhóm."}</p>
        <${Button} class="link" onclick=${() => forget(p)}>Bỏ khỏi danh sách<//></section></aside></div></div>`;
}
function Group({ label, list, p }) {
  const [all, set] = useState(false), most = label === "Xong" ? 4 : 20, shown = all ? list : list.slice(0, most);
  return html`<section class="tasks">${label && html`<h2>${label}</h2>`}<ul>${shown.map((t) => html`<li key=${t.folder + t.branch} class="task-row" onContextMenu=${t.branch ? undefined : onRowMenu}><a href=${link(p.path, t.folder, t.branch)}><${Head} t=${t} /><span><strong>${t.title}</strong><small>${says(t)}${t.branch && `, nhánh ${t.branch} của ${t.author}`}${t.job?.criteria > 0 && !["agreeing", "agree"].includes(t.job.stage) && ` · đạt ${t.job.met}/${t.job.criteria} tiêu chí`}</small></span>${t.updated_at && html`<${Ago} at=${t.updated_at} />`}</a>${!t.branch && html`<${RowMenu} label=${`Thêm cho việc ${t.title}`} items=${taskMenu(p, t)} />`}</li>`)}</ul>
    ${shown.length < list.length && html`<button type="button" class="link" onClick=${() => set(true)}>Xem ${list.length - shown.length} việc còn lại</button>`}</section>`;
}
