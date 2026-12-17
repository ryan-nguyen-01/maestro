// Making, adding, updating and setting up projects, and the settings of the app.
import { api, desktop, go, link, prefer, query, refresh, store } from "./store.js";
import { Button, CARES, Choices, Dialog, Icon, MODES, TOOLS, confirm, copy, hide, html, show, toast, useEffect, useRef, useState } from "./ui.js";

const STEPS = { replace: "Thay bằng bản mới", update: "Cập nhật", merge: "Gộp, giữ phần của bạn", seed: "Thêm cái còn thiếu", adapt: "Đổi thiết lập", add: "Thêm", move: "Chuyển chỗ", remove: "Bỏ" };
const templateOf = (id) => store.data.templates.find((t) => t.id === id)?.title || id || "chưa rõ mẫu";
const noDomain = () => [{ id: "", title: "Chung", about: "Không có luật riêng" }, ...store.data.domains];
const Steps = ({ steps }) => html`<details><summary>Xem ${steps.length} bước</summary><ul class="change-steps">${steps.map((s) => html`<li><strong>${STEPS[s.kind] || s.kind}</strong> ${s.text}</li>`)}</ul></details>`;
const Result = ({ r, good }) => html`${r.ok ? html`<p>${good}</p>` : html`<p class="error">Không làm được. Nhật ký bên dưới nói vì sao; bản sao lưu nằm trong .workspace/local/apply-backups/ nếu đã có bước nào chạy.</p>`}<details open=${!r.ok}><summary>Nhật ký</summary><pre tabindex="0">${r.log}</pre></details>`;
const Radios = ({ name, items, value, onpick, legend }) => html`<fieldset><legend>${legend}</legend><div class="choices">${items.map((t) => html`<label key=${t.id}><input type="radio" name=${name} checked=${t.id === value} onChange=${() => onpick(t.id)} /><strong>${t.title}</strong><span>${t.about}</span></label>`)}</div></fieldset>`;

// ------------------------------------------------------------------ what a domain holds: the rules that every task of the project keeps
export function Rules({ d, open }) {
  if (!d?.groups) return null;
  const all = d.groups.reduce((n, g) => n + g.items.length, 0);
  return html`<details class="domain-rules" open=${open}><summary><strong>Nghiệp vụ của ${d.title.toLowerCase()}</strong><span class="hint">${all} quy tắc, ${d.tests.length} tình huống luôn được thử</span></summary>
    <p class="hint">Mỗi việc trong dự án phải giữ đúng những điều này: khi lập phiếu, khi viết code, và khi soi lại. Bạn sửa được bản luật trong dự án sau khi tạo.</p>
    <div class="rule-groups">${d.groups.map((g) => html`<section><h3>${g.name}</h3><ul>${g.items.map((x) => html`<li>${x}</li>`)}</ul></section>`)}</div>
    <section class="always"><h3>Luôn thử những tình huống này</h3><ul>${d.tests.map((x) => html`<li>${x}</li>`)}</ul></section>
    ${d.ask.length > 0 && html`<section class="ask-owner"><h3>Agent không tự quyết, phải hỏi người phụ trách tuân thủ</h3><p>${d.ask.join(", ")}.</p></section>`}</details>`;
}
const DomainPick = ({ value, onpick, legend }) => html`<${Radios} legend=${legend} name="domain" items=${noDomain()} value=${value} onpick=${onpick} />
  <${Rules} key=${value} d=${store.data.domains.find((d) => d.id === value)} open />`;

// ------------------------------------------------------------------ a folder on this computer
function Folders({ start = "", onpick, label }) {
  const [here, set] = useState(null), [typed, type] = useState(start), [error, fail] = useState("");
  const to = async (path) => {
    try { const r = await api("/api/browse" + query({ path })); set(r); type(r.path); fail(""); onpick(r); } catch (e) { fail(e.message); }
  };
  useEffect(() => { to(start); }, []);
  return html`<fieldset class="pick-folder"><legend>${label}</legend>
    <div class="row"><input type="text" aria-label=${label} spellcheck="false" autocomplete="off" value=${typed} onInput=${(e) => type(e.target.value)} onKeyDown=${(e) => { if (e.key === "Enter") { e.preventDefault(); to(typed); } }} onChange=${() => to(typed)} />
      ${desktop && html`<${Button} icon="folder" onclick=${async () => { const path = await desktop.postMessage({ do: "pick", path: here?.path || "" }); if (path) await to(path); }}>Chọn…<//>`}</div>
    ${error && html`<p class="error" role="alert">${error}</p>`}
    ${here && !desktop && html`<ul class="folders" tabindex="-1">${here.parent && html`<li><button type="button" onClick=${() => to(here.parent)}><${Icon} name="up" />Lên một cấp</button></li>`}
      ${here.folders.map((f) => html`<li key=${f.path}><button type="button" onClick=${() => to(f.path)}><${Icon} name="folder" />${f.name}${f.maestro && html`<small>có Maestro</small>`}</button></li>`)}</ul>`}</fieldset>`;
}

export function NewProject() {
  const [name, call] = useState(""), [template, pick] = useState("maestro-sdlc"), [domain, set] = useState(""), [git, use] = useState(true), [error, fail] = useState(""), parent = useRef(""), box = useRef();
  useEffect(() => { box.current.focus(); }, []);
  const make = async () => {
    try {
      const r = await api("/api/create", { name, parent: parent.current, template, domain, git });
      prefer({ last: r.path });
      await refresh(0);
      hide();
      go(link(r.path));
      toast("Đã tạo dự án. Viết việc đầu tiên vào ô bên dưới.");
    } catch (e) { fail(e.message); if (!name.trim()) box.current.focus(); }
  };
  return html`<${Dialog} title="Tạo dự án">
    <label class="field"><span>Tên dự án</span><input ref=${box} type="text" autocomplete="off" placeholder="Ví dụ: Ví điện tử Sen" value=${name} onInput=${(e) => call(e.target.value)} /></label>
    <${Radios} legend="Bạn muốn làm gì?" name="template" items=${store.data.templates.filter((t) => t.id !== "maestro-brownfield")} value=${template} onpick=${pick} />
    <${DomainPick} legend="Thuộc lĩnh vực nào?" value=${domain} onpick=${set} />
    <${Folders} label="Đặt trong thư mục" onpick=${(r) => { parent.current = r.path; }} />
    <label class="check"><input type="checkbox" checked=${git} onChange=${(e) => use(e.target.checked)} /> Tạo kho Git để chia sẻ với nhóm</label>
    ${error && html`<p class="error" role="alert">${error}</p>`}<p class="row end"><button type="button" onClick=${hide}>Thôi</button><${Button} class="primary" onclick=${make}>Tạo dự án<//></p><//>`;
}

export function AddProject() {
  const [at, set] = useState(null), [template, pick] = useState("maestro-brownfield"), [domain, choose] = useState(""), [plan, show_] = useState(null), [done, end] = useState(null);
  const open = async (path, said) => { prefer({ last: path }); await refresh(0); hide(); go(link(path)); toast(said); };
  const body = { path: at?.path, template, domain };
  if (done) return html`<${Dialog} title="Thêm dự án có sẵn"><${Result} r=${done} good="" /><//>`;
  if (plan) return html`<${Dialog} title="Cài Maestro vào code có sẵn">${plan.ok ? html`<p>Maestro sẽ được đặt cạnh code trong ${plan.path}. Code của bạn không bị di chuyển hay sửa.</p><${Steps} steps=${plan.steps} />
    <p class="row end"><button type="button" onClick=${() => show_(null)}>Chọn lại</button><${Button} class="primary" onclick=${async () => { const r = await api("/api/install", { ...body, dry: false }); if (r.ok) await open(r.path, "Đã cài xong."); else end(r); }}>Cài vào dự án<//></p>` : html`<${Result} r=${plan} /><p class="row end"><button type="button" onClick=${() => show_(null)}>Chọn lại</button></p>`}<//>`;
  return html`<${Dialog} title="Thêm dự án có sẵn"><${Folders} label="Mở thư mục của dự án" onpick=${set} />
    ${at?.maestro ? html`<p class="row end"><button type="button" onClick=${hide}>Thôi</button><${Button} class="primary" onclick=${async () => open((await api("/api/add", { path: at.path })).path, "Đã thêm dự án.")}>Thêm dự án này<//></p>`
      : at && html`<details><summary>Thư mục này có code nhưng chưa có Maestro?</summary><${Radios} legend="Cài mẫu nào vào thư mục đang mở?" name="template" items=${store.data.templates} value=${template} onpick=${pick} />
        <${DomainPick} legend="Thuộc lĩnh vực nào?" value=${domain} onpick=${choose} /><p class="row end"><${Button} onclick=${async () => show_(await api("/api/install", body))}>Xem trước khi cài<//></p></details>`}<//>`;
}

// ------------------------------------------------------------------ update, and a change of the template
export function Update({ p, to = "" }) {
  const [plan, set] = useState(null), [done, end] = useState(null), v = p.version, title = to ? `Đổi ${p.name} sang mẫu “${templateOf(to)}”` : `Cập nhật ${p.name}`;
  useEffect(() => { api("/api/update", { project: p.path, to }).then(set, (e) => set({ ok: false, log: e.message, steps: [] })); }, []);
  const run = async () => { end(await api("/api/update", { project: p.path, to, dry: false })); refresh(0); };
  return html`<${Dialog} title=${title}>${done ? html`<${Result} r=${done} good=${to ? "Đã đổi mẫu. Việc giao từ bây giờ theo mẫu này." : "Đã cập nhật xong, các bài kiểm tra đều đạt."} />`
    : !plan ? html`<p class="hint" aria-busy="true">Đang xem sẽ đổi những gì…</p>` : !plan.ok ? html`<${Result} r=${plan} />` : !plan.steps.length ? html`<p>Dự án đang là bản mới nhất.</p>` : html`
      <p>${to ? "Luật, agent và cách làm việc đổi theo mẫu mới." : `Từ ${v.version || "bản cũ"} lên ${v.available}.`} Code, tài liệu, công việc và thiết lập riêng của bạn giữ nguyên. Maestro sao lưu trước khi đổi.</p>
      ${p.git?.changed > 0 && html`<p class="note-box">Dự án có ${p.git.changed} file chưa commit. Commit trước thì dễ xem lại cái gì đã đổi.</p>`}<${Steps} steps=${plan.steps} />
      <p class="row end"><button type="button" onClick=${hide}>Để sau</button><${Button} class="primary" onclick=${run}>${to ? "Đổi mẫu" : "Cập nhật"}<//></p>`}<//>`;
}
export const Template = ({ p }) => html`<${Dialog} title=${`Đổi mẫu của ${p.name}`} loose><p class="hint">Chọn cách làm việc phù hợp hơn. Bạn xem trước thay đổi rồi mới quyết.</p>
  <div class="choices">${store.data.templates.filter((t) => t.id !== p.version.template).map((t) => html`<button type="button" onClick=${() => show(() => html`<${Update} key=${t.id} p=${p} to=${t.id} />`)}><strong>${t.title}</strong><span>${t.about}</span></button>`)}</div><//>`;

export function Domain({ p }) {
  const now = store.data.domains.find((d) => d.id === p.domain);
  const change = async (e) => {
    const domain = e.target.value;
    try {
      const r = await api("/api/domain", { project: p.path, domain });
      toast(r.kept ? `Đã đổi lĩnh vực. Bản luật cũ bạn từng sửa nằm ở ${r.kept}.` : domain ? "Đã đổi. Việc giao từ bây giờ phải theo luật của lĩnh vực này." : "Đã bỏ luật lĩnh vực.");
    } catch (x) { toast(x.message, true); }
    refresh(0);
  };
  return html`<section><h2><label for="domain">Lĩnh vực</label></h2><select id="domain" value=${p.domain} onChange=${change}>${noDomain().map((d) => html`<option value=${d.id}>${d.id ? d.title : "Chung, không có luật riêng"}</option>`)}</select>
    ${now && html`<ul class="rules">${now.highlights.map((x) => html`<li>${x}</li>`)}</ul><${Rules} key=${now.id} d=${now} />`}</section>`;
}

// ------------------------------------------------------------------ the two programs: there or not, signed in or not
async function setUp(tool, what) {
  const r = await api("/api/set-up", { tool, what });
  if (r.opened) toast(what === "install" ? `Đã mở Terminal để cài ${TOOLS[tool]}. Xong thì bấm Kiểm tra lại.` : `Đã mở Terminal. Đăng nhập ${TOOLS[tool]} bằng tài khoản bạn muốn trong trình duyệt, rồi bấm Kiểm tra lại.`);
  else await copy(r.command, "Đã chép lệnh. Dán vào cửa sổ dòng lệnh để chạy, rồi bấm Kiểm tra lại.");
}
export const recheck = () => api("/api/programs", {}).then(() => refresh(0), (e) => toast(e.message, true));
export function Programs({ only }) {
  const list = Object.entries(store.data.programs).filter(([id]) => !only || id === only);
  return html`<ul class="programs">${list.map(([id, x]) => html`<li class=${!x.version ? "missing" : x.signed === false ? "out" : "ok"}>
    <${Icon} name=${x.version && x.signed !== false ? "check" : "cross"} /><div><strong>${x.name}</strong>
      <span class="hint">${!x.version ? "chưa cài trên máy này" : x.signed === false ? `bản ${x.version}, chưa đăng nhập` : `bản ${x.version}${x.signed ? `, đã đăng nhập${x.who ? `: ${x.who}` : ""}` : ""}`}</span>
      ${!x.version && html`<code class="command">${x.install}</code>`}</div>
    ${!x.version ? html`<${Button} onclick=${() => setUp(id, "install")}>Cài<//><a class="button link" href=${x.guide} target="_blank" rel="noreferrer">Hướng dẫn</a>`
      : x.signed === false ? html`<${Button} class="primary" onclick=${() => setUp(id, "sign-in")}>Đăng nhập<//>`
      : x.signed && html`<${Button} class="link" onclick=${() => confirm(`Đổi tài khoản ${x.name}?`, `${x.name} sẽ đăng xuất${x.who ? ` khỏi ${x.who}` : ""} trên cả máy này, rồi mở trang đăng nhập để bạn chọn tài khoản khác.\n${x.name} trong Terminal và trong trình soạn code cũng sẽ dùng tài khoản mới.`, "Đổi tài khoản", () => setUp(id, "switch"))}>Đổi tài khoản<//>`}</li>`)}</ul>
    <p class="row"><${Button} class="link" icon="again" onclick=${recheck}>Kiểm tra lại<//><small>App dùng đúng chương trình bạn cài, với đăng nhập của bạn. App không thấy và không giữ mật khẩu hay khoá nào.</small></p>`;
}

// ------------------------------------------------------------------ settings
const THEMES = [{ id: "", name: "Theo máy" }, { id: "light", name: "Sáng" }, { id: "dark", name: "Tối" }];
export function Settings() {
  const { prefs, programs, maestro, home } = store.data, writer = prefs.writer || "claude";
  const Pick = ({ items, value, onpick, label }) => html`<p class="tabs" role="group" aria-label=${label}>${items.map((i) => html`<button type="button" aria-pressed=${i.id === value} onClick=${() => onpick(i.id)}>${i.name}</button>`)}</p>`;
  return html`<${Dialog} title="Thiết lập" loose><dl class="settings">
    <dt>Giao diện</dt><dd><${Pick} label="Giao diện" items=${THEMES} value=${prefs.theme || ""} onpick=${(theme) => prefer({ theme })} /></dd>
    <dt>Ai làm</dt><dd><${Pick} label="Ai làm" items=${Object.entries(TOOLS).map(([id, name]) => ({ id, name }))} value=${writer} onpick=${(id) => prefer({ writer: id })} /></dd>
    <dt>Agent tự làm tới đâu</dt><dd><${Pick} label="Agent tự làm tới đâu" items=${MODES} value=${prefs.mode || "edits"} onpick=${(mode) => prefer({ mode })} /><small>${MODES.find((m) => m.id === (prefs.mode || "edits")).about}.</small></dd>
    <dt>Thông báo</dt><dd><label class="check"><input type="checkbox" checked=${!prefs.quiet} onChange=${(e) => { prefer({ quiet: !e.target.checked }); if (e.target.checked) desktop ? desktop.postMessage({ do: "allow" }) : window.Notification?.requestPermission(); }} /> Báo khi có việc chờ bạn mà cửa sổ đang ở phía sau</label></dd>
    <dt>Chương trình</dt><dd><${Programs} /></dd>
    <dt>Dữ liệu</dt><dd><p class="path">${home}</p><small>Nhật ký, ảnh chụp và bản lưu để trả lại, chỉ trên máy này. Maestro chạy từ ${maestro}.</small></dd></dl><//>`;
}
