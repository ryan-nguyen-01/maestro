// The page of one task: an acceptance sheet. On top the user's own words, then what "done" means and the evidence for it,
// and at the end who worked, who checked, and who accepts.
import { AddPicture, Agent, ModeMenu, Pictures, pick, usePictures } from "./compose.js";
import { Patch, beside } from "./diff.js";
import { Count } from "./log.js";
import { Programs } from "./projects.js";
import { Progress, openLog } from "./score.js";
import { api, changed, desktop, draft, dropPicture, go, keep, link, load, open, picturesOf, projectOf, query, refresh, shot, store } from "./store.js";
import { Ago, Button, CARES, Choices, Clock, Dialog, Icon, Md, Menu, Pop, Sent, TOOLS, Words, confirm, copy, html, oclock, secs, sentPictures, show, toast, useEffect, useState } from "./ui.js";

export const LIVE = ["agreeing", "working", "proving", "checking"];
export const STATES = {
  NEW: "Chưa bắt đầu", NEED_ONBOARDING: "Chờ tìm hiểu dự án", ONBOARDED: "Đã tìm hiểu dự án", NEED_AGENT_CREATION_APPROVAL: "Chờ duyệt agent", AGENTS_READY: "Agent đã sẵn sàng",
  READY_FOR_ANALYSIS: "Sẵn sàng phân tích", ANALYZED: "Đã phân tích", ARCHITECTURE_REVIEWING: "Đang xem kiến trúc", PLANNED: "Đã có kế hoạch", IN_DEV: "Đang viết code", DEV_VERIFYING: "Đang tự kiểm tra",
  DEV_BLOCKED: "Đang kẹt", DEV_DONE: "Viết code xong", QC_READY: "Chờ kiểm tra", QC_TESTING: "Đang kiểm tra", BLOCKED_BY_BUG: "Có lỗi phải sửa trước", FIXING: "Đang sửa lỗi", QC_RETESTING: "Đang kiểm tra lại",
  QC_DONE: "Đạt kiểm tra", MEMORY_SYNCING: "Đang ghi bài học", DONE: "Xong",
};
const KINDS = [
  { id: "command", name: "Máy chạy lệnh", about: "App chạy lệnh ở thư mục gốc. Thoát mã 0 là đạt" },
  { id: "screen", name: "Máy mở trang", about: "App mở trang ở 360, 768, 1280 px, chụp lại và bắt lỗi. Rồi bạn xem ảnh" },
  { id: "eye", name: "Chỉ bạn xem", about: "Máy không kiểm được. Bạn tự mở và nhìn" },
];
const call = (t, what, body = {}) => api(`/api/${what}`, { project: t.project, task: t.name, ...body });
const toolOf = (s) => TOOLS[s.runs.at(-1)?.tool || s.writer];

// ------------------------------------------------------------------ the evidence for one criterion, as the app knows it now
export function evidence(t, c) {
  const s = t.sheet, fresh = t.code?.fresh || {}, proof = s.proofs[c.id], eye = s.eyes[c.id], verdict = s.check?.verdicts?.[c.id];
  const runs = s.stage === "proving" && t.thread.findLast((e) => e.kind === "proof" && e.criterion === c.id)?.state === "run";
  const machine = c.proof.kind === "eye" ? "none" : runs ? "run" : !proof ? "empty" : fresh[`proof:${c.id}`] === false ? "old" : proof.state;
  const you = !eye ? (c.proof.kind === "command" ? "none" : "empty") : fresh[`eye:${c.id}`] === false ? "old" : eye.ok ? "pass" : "fail";
  const other = !verdict ? "empty" : fresh.check === false ? "old" : { met: "fine", not_met: "doubt", unsure: "doubt" }[verdict.verdict] || "empty"; // an opinion, so never "pass"
  const met = { command: machine === "pass" || you === "pass", screen: machine === "pass" && you === "pass", eye: you === "pass" }[c.proof.kind];
  return { machine, you, other, met, proof, eye, verdict };
}
const MARKS = {
  pass: ["check", "đạt"], fail: ["cross", "chưa đạt"], fine: ["check", "ổn"], doubt: ["ask", "nghi"], old: ["again", "code đã đổi"], run: ["", "đang chạy"], empty: ["", "chưa"], none: ["", ""],
};
const Mark = ({ is, say }) => html`<span class=${`mark ${is}`}><i>${MARKS[is][0] && html`<${Icon} name=${MARKS[is][0]} />`}</i>${say || MARKS[is][1]}</span>`;

// ------------------------------------------------------------------ what happens now, or what the work waits for
function Now({ t }) {
  const s = t.sheet, tool = toolOf(s), left = (t.code?.open || []).length, todo = t.thread.findLast((e) => e.kind === "todo")?.items, step = t.thread.findLast((e) => e.kind === "step");
  const asks = openAsks(t), since = s.runs.at(-1)?.from, rows = s.criteria.map((c) => evidence(t, c)), broken = rows.filter((e) => !e.met && (e.machine === "fail" || e.you === "fail")).length, toSee = left - broken;
  const rest = [toSee > 0 && `${toSee} tiêu chí cần bạn xem`, broken > 0 && `${broken} chưa đạt`].filter(Boolean).join(", ");
  const [what, more] = {
    new: [t.state === "NEW" || !t.state ? "Chưa bắt đầu" : `${STATES[t.state] || t.state}, làm ngoài app`, ""],
    agreeing: [`${tool} đang đọc code để lập phiếu`, "Lượt này chỉ đọc, chưa sửa file nào."],
    agree: ["Chờ bạn chốt phiếu", "Sửa cho đúng ý bạn. Sau khi code xong, app chạy đúng những chứng cứ ghi ở đây."],
    working: [asks.length ? `${tool} đang chờ bạn` : `${tool} đang làm`, s.rounds ? "Có chứng cứ chưa đạt, nên app đã trả lại để sửa." : ""],
    proving: ["Máy đang chạy chứng cứ", t.live.proof?.out?.split("\n").at(-1) || ""],
    checking: [`${tool} đang soi độc lập`, "Chỉ đọc, không sửa. Nó chỉ nêu chỗ nghi; chứng cứ là việc của máy và của bạn."],
    review: [!left && t.code ? "Đủ chứng cứ, chờ bạn nghiệm thu" : "Chờ bạn nghiệm thu", [rest && `Còn ${rest}.`, s.why].filter(Boolean).join(" ")],
    ask: [`${tool} hỏi bạn trước khi làm tiếp`, s.why],
    stuck: ["Đang kẹt", s.why],
    stopped: ["Đã dừng", s.why || "Code đang dở vẫn còn nguyên. Làm tiếp được từ chỗ này."],
    queued: ["Chờ tới lượt", `${s.why} Mỗi lúc chỉ một việc sửa code trong một thư mục, để phần của từng việc không lẫn vào nhau.`],
    accepted: ["Đã nghiệm thu", s.why],
  }[s.stage];
  const waits = ["agree", "review", "ask", "stuck"].includes(s.stage) || asks.length > 0, live = LIVE.includes(s.stage) && !asks.length;
  return html`<section class="now" aria-live="polite">
    <p class="what">${live && html`<i class="beat" aria-hidden="true"><b></b><b></b><b></b><b></b></i>`}${waits ? html`<mark>${what}</mark>` : html`<strong>${what}</strong>`}
      ${live && since && html`<${Clock} from=${s.stage === "proving" ? s.since : since} />`}</p>
    ${more && html`<p class=${s.stage === "ask" || s.stage === "stuck" ? "why" : "hint"}>${more}</p>`}
    ${s.stage === "working" && !asks.length && step?.state === "run" && html`<p class="hint doing">${{ read: "Đọc", edit: "Sửa", run: "Chạy", search: "Tìm" }[step.verb] || "Dùng"} <code>${step.target}</code></p>`}
    ${s.stage === "working" && todo?.length > 0 && html`<ul class="todo">${todo.map((i) => html`<li class=${i.state}>${i.text}</li>`)}</ul>`}
    ${s.stage === "stuck" && /chưa đăng nhập/.test(s.why) && html`<${Programs} only=${s.runs.at(-1)?.tool || s.writer} />`}
    ${asks.map((a) => html`<${Ask} key=${a.id} t=${t} a=${a} />`)}</section>`;
}

// ------------------------------------------------------------------ a greeting or a question: the answer, and what was said after it
function Talk({ t }) {
  const said = t.thread.filter((e) => e.kind === "reply" || e.kind === "user" && e.how !== "mid");
  if (!said.some((e) => e.kind === "reply")) return null;
  return html`<section class="talk" aria-label="Trao đổi">${said.map((e) => e.kind === "reply"
    ? html`<div class="answer"><p class="who">${toolOf(t.sheet)}</p><${Md} text=${e.text} /></div>`
    : html`<div class="asked"><p class="who">Bạn</p>${sentPictures(e.text).text && html`<p>${sentPictures(e.text).text}</p>`}<${Sent} t=${t} files=${sentPictures(e.text).files} /></div>`)}
    ${t.sheet.stage === "answered" && html`<p class="hint">Không có gì cần sửa trong dự án. Nói tiếp ở ô dưới; nếu đó là một việc cần làm, app lập phiếu cho việc ấy.</p>`}</section>`;
}

function openAsks(t) {
  const found = new Map();
  for (const e of t.thread) if (e.kind === "ask") found.set(e.id, e); else if (e.kind === "settled") found.delete(e.id);
  return [...found.values()];
}

// ------------------------------------------------------------------ what an agent asks in the middle of its work
function Ask({ t, a }) {
  const [said, say] = useState({}), [no, refuse] = useState(false), [note, write] = useState("");
  const answer = (how, answers) => call(t, "answer", { ask: a.id, how, note, answers });
  const tool = toolOf(t.sheet);
  if (a.what === "question") {
    const ready = a.questions.every((q) => said[q.id]?.length);
    return html`<div class="ask">${a.questions.map((q) => html`<fieldset key=${q.id}><legend>${q.question}</legend><${Options} q=${q} value=${said[q.id]} onpick=${(v) => say({ ...said, [q.id]: v })} /></fieldset>`)}
      <p class="row"><${Button} class="primary" disabled=${!ready} onclick=${() => answer("yes", said)}>Trả lời<//></p></div>`;
  }
  const verb = { run: "chạy lệnh", edit: "sửa file", web: "mở mạng" }[a.verb] || "dùng công cụ";
  return html`<div class="ask">${a.what === "plan" ? html`<h3>${tool} trình kế hoạch</h3><${Md} text=${a.text} />` : html`<h3>${tool} xin phép ${verb}</h3>
      ${(a.note || a.why) && html`<p class="hint">${[a.note, a.why].filter(Boolean).join(" ")}</p>`}
      ${a.files?.length ? a.files.map((f) => html`<figure class="wants" key=${f.path}><figcaption><code>${f.path}</code></figcaption><div tabindex="0"><${Patch} text=${f.diff} /></div></figure>`) : html`<pre tabindex="0">${a.target || verb}</pre>`}`}
    ${no ? html`<${Words} focus value=${note} onchange=${write} onsend=${() => answer("no")} placeholder=${`Nói cho ${tool} biết nên làm cách nào khác (không bắt buộc)`} aria-label="Lý do không cho" />
      <p class="row"><${Button} class="primary" onclick=${() => answer("no")}>Không cho<//><button type="button" class="link" onClick=${() => refuse(false)}>Quay lại</button></p>`
    : html`<p class="row"><${Button} class="primary" onclick=${() => answer("yes")}>${a.what === "plan" ? "Đồng ý, làm đi" : "Cho phép"}<//>${a.stay && html`<${Button} onclick=${() => answer("stay")}>Cho phép tới hết lượt này<//>`}<button type="button" onClick=${() => refuse(true)}>Không…</button></p>`}</div>`;
}
function Options({ q, value = [], onpick }) {
  const list = [].concat(value), own = list.find((v) => !q.options.some((o) => (o.label || o) === v)) || "", [free, set] = useState(Boolean(own));
  const pick = (label) => { set(false); onpick(q.many ? (list.includes(label) ? list.filter((v) => v !== label) : [...list, label]) : [label]); };
  return html`<div class="options">${q.options.map((o) => { const label = o.label || o; return html`<button key=${label} type="button" aria-pressed=${list.includes(label)} onClick=${() => pick(label)}>${label}${o.about && html`<small>${o.about}</small>`}</button>`; })}
    <button type="button" aria-pressed=${free} onClick=${() => { set(true); onpick(own ? [own] : []); }}>Khác…</button>${free && html`<${Words} focus value=${own} onchange=${(v) => onpick(v ? [v] : [])} onsend=${() => {}} placeholder="Viết câu trả lời của bạn" aria-label=${q.question} />`}</div>`;
}

// ------------------------------------------------------------------ the sheet before the work: the user says what "done" means
export const plans = new Map(); // what the user has changed in a sheet and not agreed to yet
function planOf(t) {
  const key = `${t.id}\n${t.sheet.since}`;
  if (!plans.has(key)) plans.set(key, { criteria: structuredClone(t.sheet.criteria), answers: Object.fromEntries(t.sheet.questions.map((q) => [q.question, q.answer || q.options[0] || ""])) });
  return plans.get(key);
}
function Plan({ t }) {
  const s = t.sheet, plan = planOf(t), touch = (f) => { f(); changed(); };
  return html`<section class="plan">
    ${s.understood && html`<p class="understood">${s.understood}</p>`}
    ${s.questions.length > 0 && html`<div class="questions"><h2>${TOOLS[s.writer]} cần bạn chọn</h2><p class="hint">Lựa chọn đầu là gợi ý của ${TOOLS[s.writer]}.</p>${s.questions.map((q) => html`<fieldset key=${q.question}><legend>${q.question}</legend>
      <${Options} q=${q} value=${plan.answers[q.question]} onpick=${(v) => touch(() => { plan.answers[q.question] = v.join(", "); })} /></fieldset>`)}</div>`}
    <h2>Thế nào là xong</h2>
    <ol class="criteria edit">${plan.criteria.map((c, i) => html`<${Criterion} key=${c} c=${c} number=${i + 1} touch=${touch} drop=${() => touch(() => plan.criteria.splice(i, 1))} />`)}</ol>
    <button type="button" class="link" onClick=${() => touch(() => plan.criteria.push({ text: "", critical: true, proof: { kind: "eye", command: "", url: "", serve: "", look: "" } }))}><${Icon} name="plus" />Thêm tiêu chí</button>
    ${s.risks.length > 0 && html`<h2>Nên biết trước</h2><ul class="plain">${s.risks.map((r) => html`<li>${r}</li>`)}</ul>`}
    ${s.steps.length > 0 && html`<h2>Sẽ làm</h2><ol class="plain numbered">${s.steps.map((r) => html`<li>${r}</li>`)}</ol>`}</section>`;
}
function Criterion({ c, number, touch, drop }) {
  const field = (key, label, hint) => html`<label><span>${label}</span><input type="text" class=${key === "look" ? "" : "code"} value=${c.proof[key]} placeholder=${hint} spellcheck="false" autocomplete="off" onInput=${(e) => touch(() => { c.proof[key] = e.target.value; })} /></label>`;
  return html`<li><span class="id">${number}</span><div>
    <${Words} class="quiet" value=${c.text} focus=${!c.text} onchange=${(v) => touch(() => { c.text = v; })} onsend=${() => {}} placeholder="Một điều bạn thấy được, hoặc máy kiểm được" aria-label=${`Tiêu chí ${number}`} />
    <div class="how"><${Menu} title="Chứng cứ" items=${KINDS} value=${c.proof.kind} onpick=${(k) => touch(() => { c.proof.kind = k; })} />
      ${c.proof.kind === "command" && field("command", "Lệnh", "npm test")}
      ${c.proof.kind === "screen" && html`${field("url", "Trang", "index.html hoặc http://localhost:3000")}${/^https?:/.test(c.proof.url) && field("serve", "Lệnh mở server", "npm run dev")}`}
      ${c.proof.kind !== "command" && field("look", "Nhìn vào", "chỗ cần nhìn")}
      <label class="check"><input type="checkbox" checked=${!c.critical} onChange=${(e) => touch(() => { c.critical = !e.target.checked; })} /> Có thì tốt, không bắt buộc</label></div></div>
    <button type="button" class="bare" aria-label=${`Bỏ tiêu chí ${number}`} onClick=${drop}><${Icon} name="cross" /></button></li>`;
}

// ------------------------------------------------------------------ the sheet after it: each criterion and its evidence
function Evidence({ t }) {
  const s = t.sheet, rows = s.criteria.map((c) => ({ c, e: evidence(t, c) })), other = s.check || s.care === "careful", live = LIVE.includes(s.stage);
  const failed = ({ e }) => e.machine === "fail" || (e.machine === "old" && e.proof?.state === "fail");
  const next = (s.stage === "stuck" && rows.find(failed) || s.stage === "review" && (rows.find(({ c, e }) => !e.met && e.you !== "pass" && c.proof.kind !== "command" && e.machine !== "fail") || rows.find(({ e }) => e.machine === "fail")))?.c?.id; // the one to look at first
  const [open, set] = useState({}), isOpen = (id) => open[id] ?? id === next;
  const others = Object.keys(TOOLS).filter((x) => store.data.programs[x]?.version);
  const cols = other ? 4 : 3;
  return html`<section class="evidence"><h2 class="sr">Tiêu chí và chứng cứ</h2>
    ${s.understood && html`<p class="understood">${s.understood}</p>`}
    <table><thead><tr><th scope="col">Thế nào là xong</th><th scope="col">Máy chạy</th>${other && html`<th scope="col">Soi chéo</th>`}<th scope="col">Bạn xem</th></tr></thead>
      ${rows.map(({ c, e }) => html`<tbody key=${c.id} class=${e.met ? "met" : ""}><tr>
        <th scope="row"><button type="button" aria-expanded=${isOpen(c.id)} onClick=${() => set({ ...open, [c.id]: !isOpen(c.id) })}><span class="id">${c.id.slice(3).replace(/^0/, "")}</span><span>${c.text}${!c.critical && html` <small>có thì tốt</small>`}</span></button></th>
        <td data-label="Máy chạy"><${Mark} is=${e.machine} /></td>${other && html`<td data-label="Soi chéo"><${Mark} is=${e.other} /></td>`}<td data-label="Bạn xem"><${Mark} is=${e.you} say=${e.you === "empty" && s.stage === "review" ? html`<span class="turn">cần xem</span>` : ""} /></td></tr>
        ${isOpen(c.id) && html`<tr class="detail"><td colspan=${cols}><${Detail} t=${t} c=${c} e=${e} live=${live} onseen=${() => set({ ...open, [c.id]: false })} /></td></tr>`}</tbody>`)}</table>
    ${!live && s.base && !s.accepted && s.stage !== "agree" && html`<p class="row tools">${s.criteria.some((c) => c.proof.kind !== "eye") && html`<${Button} class="link" icon="again" onclick=${() => call(t, "prove")}>Chạy lại chứng cứ<//>`}
      ${others.map((x) => html`<${Button} class="link" icon="eye" onclick=${() => call(t, "check", { tool: x })}>${s.check?.tool === x ? `${TOOLS[x]} soi lại` : x === s.writer ? `${TOOLS[x]} soi, phiên mới` : `Nhờ ${TOOLS[x]} soi`}<//>`)}</p>`}
    ${s.check && html`<p class="hint">${TOOLS[s.check.tool]} soi <${Ago} at=${s.check.at} />: ${s.check.summary}</p>`}</section>`;
}
function Detail({ t, c, e, live, onseen }) {
  const [note, write] = useState(""), [no, refuse] = useState(false), p = c.proof;
  const see = async (ok) => { await call(t, "eye", { criterion: c.id, ok, note }); if (ok) onseen(); refuse(false); };
  return html`<div class="detail-box">
    ${p.kind === "command" && html`<p class="cmd"><code>${p.command}</code>${e.proof && html`<span class="hint">${[e.proof.exit !== null && e.proof.exit !== undefined && `thoát mã ${e.proof.exit}`, secs(e.proof.secs)].filter(Boolean).join(", ")}, <${Ago} at=${e.proof.at} /></span>`}</p>`}
    ${p.kind === "screen" && html`<p class="cmd"><code>${p.url}</code>${e.proof && html`<span class="hint"><${Ago} at=${e.proof.at} /></span>`}</p>`}
    ${p.look && p.kind !== "command" && html`<p><strong>Nhìn vào:</strong> ${p.look}</p>`}
    ${(e.proof?.shots?.length > 0 || t.sheet.before?.[c.id]) && html`<${Shots} t=${t} c=${c} shots=${e.proof?.shots || []} before=${t.sheet.before?.[c.id]?.shots || []} />`}
    ${e.proof?.faults?.length > 0 ? html`<ul class="faults">${e.proof.faults.map((f) => html`<li>${f}</li>`)}</ul>` : p.kind === "command" && e.proof?.out && html`<${Out} text=${e.proof.out} open=${e.proof.state !== "pass"} />`}
    ${!e.proof && p.kind !== "eye" && html`<p class="hint">Máy chưa chạy. App tự chạy khi agent làm xong.</p>`}
    ${e.machine === "old" && html`<p class="hint">Code đã đổi sau lần chạy này, nên nó không còn là chứng cứ.</p>`}
    ${e.verdict && html`<p class="verdict"><strong>${TOOLS[t.sheet.check.tool]}:</strong> ${{ met: "thấy đạt", not_met: "nghi chưa đạt", unsure: "không chắc" }[e.verdict.verdict] || "không nói"}. ${e.verdict.why} ${e.verdict.where && html`<code>${e.verdict.where}</code>`}</p>`}
    ${e.eye && html`<p class="hint">Bạn đã xem <${Ago} at=${e.eye.at} />: ${e.eye.ok ? "đạt" : "chưa đạt"}${e.eye.note && `. ${e.eye.note}`}${e.you === "old" ? " Code đã đổi sau đó, cần xem lại." : ""}</p>`}
    ${!live && t.sheet.base && !t.sheet.accepted && (no ? html`<${Words} focus value=${note} onchange=${write} onsend=${() => see(false)} placeholder="Bạn thấy gì chưa đạt?" aria-label="Chỗ chưa đạt" />
      <p class="row"><${Button} class="primary" onclick=${() => see(false)}>Ghi chưa đạt<//><button type="button" class="link" onClick=${() => refuse(false)}>Quay lại</button></p>`
    : html`<p class="row">${html`<${Button} class=${p.kind === "command" ? "" : "primary"} icon="check" onclick=${() => see(true)}>${p.kind === "command" ? "Tôi đã tự kiểm, đạt" : "Đạt"}<//>`}<button type="button" onClick=${() => refuse(true)}>Chưa đạt…</button>
      ${p.kind !== "eye" && html`<${Button} class="link" icon="again" onclick=${() => call(t, "prove", { only: [c.id] })}>Chạy lại<//>`}
      ${e.eye && !e.eye.ok && html`<${Button} class="link" onclick=${async () => { await call(t, "say", { text: `${c.id} chưa đạt: ${e.eye.note || c.text}` }); }}>Giao ${TOOLS[t.sheet.writer]} sửa<//>`}</p>`)}</div>`;
}
function Out({ text, open }) {
  const lines = text.trimEnd().split("\n"), [all, set] = useState(false);
  return html`<details open=${open}><summary>App thấy gì</summary><pre tabindex="0">${all || lines.length <= 14 ? lines.join("\n") : `…\n${lines.slice(-12).join("\n")}`}</pre>${!all && lines.length > 14 && html`<button type="button" class="link" onClick=${() => set(true)}>Xem cả ${lines.length} dòng</button>`}</details>`;
}
function Shots({ t, c, shots, before }) { // after the work, and as the page was before it, at the same widths
  const zoom = (side, at) => show(() => html`<${Zoom} t=${t} c=${c} sides=${{ after: shots, before }} side=${side} at=${at} />`);
  const row = (side, list) => html`<div class="shots">${list.map((s, i) => html`<button key=${s.file} type="button" onClick=${() => zoom(side, i)} style=${{ flexGrow: s.width ** 0.5 }}><img src=${shot(t, s.file)} alt=${`${side === "before" ? "Trước khi sửa" : "Trang"} ở ${s.width} px`} /><span>${s.width} px</span></button>`)}</div>`;
  if (!before.length) return row("after", shots);
  return html`<div class="sides">${shots.length > 0 && html`<p class="side-name">Sau</p>${row("after", shots)}`}<p class="side-name">Trước khi sửa</p>${row("before", before)}</div>`;
}
const SIDES = { after: "Sau", before: "Trước" };
function Zoom({ t, c, sides, side: first, at }) {
  const [side, turn] = useState(first), list = sides[side], [i, set] = useState(at), s = list[Math.min(i, list.length - 1)];
  const both = sides.after.length > 0 && sides.before.length > 0;
  return html`<${Dialog} title=${c.text} kind="zoom" loose><div class="row">${both && html`<p class="tabs" role="group" aria-label="Trước hay sau">${Object.entries(SIDES).map(([id, name]) => html`<button type="button" aria-pressed=${id === side} onClick=${() => turn(id)}>${name}</button>`)}</p>`}
      <p class="tabs" role="group" aria-label="Cỡ màn hình">${list.map((x, n) => html`<button type="button" aria-pressed=${n === i} onClick=${() => set(n)}>${x.width} px</button>`)}</p></div>
    <div class="picture" tabindex="0"><img src=${shot(t, s.file)} alt=${`${side === "before" ? "Trước khi sửa" : "Trang"} ở ${s.width} px`} width=${s.width} /></div><//>`;
}

// ------------------------------------------------------------------ what the second model raised
const LEVELS = { blocks: "Chặn", should: "Nên sửa", minor: "Nhỏ" };
function Doubts({ t }) {
  const s = t.sheet, [picked, pick] = useState({}), list = s.doubts.filter((d) => d.check === s.checks || d.state === "open"), left = list.filter((d) => d.state === "open");
  if (!list.length) return null;
  const chosen = left.filter((d) => picked[d.id] ?? d.level !== "minor").map((d) => d.id), live = LIVE.includes(s.stage);
  const act = (act, ids) => call(t, "doubt", { ids, act });
  return html`<section class="doubts"><h2>${left.length ? `${left.length} chỗ nghi` : "Các chỗ nghi đã xử lý"}</h2>
    ${left.length > 0 && html`<p class="hint">Model soi có thể sai. Khi bạn giao, ${TOOLS[s.writer]} phải kiểm chứng từng chỗ trước khi sửa.</p>`}
    <ul>${list.map((d) => html`<li key=${d.id} class=${d.state}>${d.state === "open" && !live ? html`<input type="checkbox" aria-label=${d.title} checked=${chosen.includes(d.id)} onChange=${(e) => pick({ ...picked, [d.id]: e.target.checked })} />` : html`<span></span>`}
      <div><p><strong>${d.title}</strong> <span class=${`level ${d.level}`}>${LEVELS[d.level]}</span>${d.state !== "open" && html`<span class="muted"> ${d.state === "sent" ? "đã giao xem lại" : "bạn bỏ qua"}</span>`}</p>
        <button type="button" class="link where" onClick=${() => { store.panel = "diff"; store.at = { file: d.file, n: Date.now() }; changed(); }}>${d.file}${d.line > 0 && `:${d.line}`}</button>
        <p>${d.problem}</p>${d.how_to_see && html`<p class="hint">Cách thấy: ${d.how_to_see}</p>`}
        ${d.state === "open" ? !live && html`<${Button} class="link" onclick=${() => act("dismiss", [d.id])}>Bỏ qua<//>` : !live && d.state === "dismissed" && html`<${Button} class="link" onclick=${() => act("open", [d.id])}>Mở lại<//>`}</div></li>`)}</ul>
    ${left.length > 0 && !live && html`<p class="row"><${Button} disabled=${!chosen.length} onclick=${() => act("send", chosen)}>Giao ${TOOLS[s.writer]} xem ${chosen.length ? `${chosen.length} chỗ` : "các chỗ đã chọn"}<//></p>`}</section>`;
}

// ------------------------------------------------------------------ the changes, and the way back
function Changes({ t }) {
  const s = t.sheet, files = (t.code?.files || []).filter((f) => !f.records), live = LIVE.includes(s.stage);
  if (!files.length && !s.undone) return null;
  const see = (file) => { store.panel = "diff"; store.at = { file, n: Date.now() }; changed(); };
  const mine = files.filter((f) => !f.you).length;
  const back = () => confirm("Trả về như trước khi làm?", `Phần của việc này ở ${mine} file được bỏ đi. Phần của việc khác, và chỗ bạn tự sửa ở dòng khác, còn nguyên.\nApp giữ bản hiện tại, nên bạn lấy lại được.`, "Trả về", async () => {
    await call(t, "go-back");
    toast("Đã trả về. Bạn có thể lấy lại ở mục Thay đổi.");
  });
  return html`<section class="changes"><h2>Thay đổi</h2>
    ${files.length > 0 ? html`<ul>${files.slice(0, 6).map((f) => html`<li key=${f.path}><button type="button" onClick=${() => see(f.path)}><span><code title=${f.path}>${f.path}</code>${beside(f) && html`<small>${beside(f)}</small>`}</span><${Count} ...${f} /></button></li>`)}</ul>` : html`<p class="hint">Không còn thay đổi nào trong thư mục.</p>`}
    <p class="row tools">${files.length > 6 && html`<button type="button" class="link" onClick=${() => see()}>Xem cả ${files.length} file</button>`}
      ${!live && !s.commit && (s.undone ? html`<${Button} class="link" icon="undo" onclick=${() => call(t, "go-back", { again: true })}>Lấy lại thay đổi<//>` : mine > 0 && html`<button type="button" class="link" onClick=${back}><${Icon} name="undo" />Trả về như trước khi làm</button>`)}</p>
    ${t.code?.moved && html`<p class="hint">Các file này đã đổi tiếp sau khi bạn nghiệm thu. Danh sách này là những gì bạn đã nhận.</p>`}</section>`;
}

// ------------------------------------------------------------------ the end of the sheet: who worked, who checked, who accepts
function Sign({ t }) {
  const s = t.sheet, met = s.criteria.filter((c) => evidence(t, c).met).length, writers = [...new Set(s.runs.filter((r) => r.role === "writer").map((r) => TOOLS[r.tool]))], last = s.runs.filter((r) => r.role === "writer" && r.to).at(-1);
  if (!s.base) return null;
  const left = s.doubts.filter((d) => d.state === "open").length;
  return html`<section class="sign" aria-label="Ký nhận">
    <div><h3>Bên làm</h3><p>${writers.join(", ") || TOOLS[s.writer]}</p><span>${!last || s.stage === "working" ? "đang làm" : `${last.ok ? "xong" : "dừng"} lúc ${oclock(last.to)}`}</span></div>
    <div><h3>Bên kiểm</h3><p>Máy${s.check && `, ${TOOLS[s.check.tool]}`}</p><span>${met} trên ${s.criteria.length} tiêu chí đạt${left ? `, ${left} chỗ nghi` : ""}</span></div>
    <div class=${s.accepted ? "signed" : ""}><h3>Bên nhận</h3><p>${s.accepted ? "Bạn đã nhận" : " "}</p><span>${s.accepted ? oclock(s.accepted) : "chưa nhận"}</span></div></section>`;
}
function Commit({ t }) {
  const s = t.sheet, [about, set] = useState(null), [message, write] = useState(""), [off, leave] = useState(null), can = s.accepted && !s.commit && !s.undone;
  useEffect(() => {
    if (can) api("/api/commit" + query({ project: t.project, task: t.name })).then((a) => { set(a); write(a.message); leave(new Set(a.files.filter((f) => f.how === "mixed").map((f) => f.path))); }).catch((e) => toast(e.message, true));
  }, [s.accepted, can]);
  const report = html`<${Button} class="link" icon="copy" onclick=${async () => copy((await api("/api/report" + query({ project: t.project, task: t.name }))).text, "Đã chép biên bản, dán được vào pull request.")}>Chép biên bản<//>
    <${Button} class="link" icon="file" onclick=${() => keepPaper(t)}>Lưu biên bản có ảnh<//>`;
  if (!s.accepted) return null;
  if (s.commit) return html`<p class="row committed"><${Icon} name="check" />Đã commit <code>${s.commit}</code>${report}</p>`;
  if (!can || !about) return null;
  if (!about.git || !about.files.length) return html`<p class="row">${about.git ? html`<span class="hint">Không còn gì để commit.</span>` : html`<span class="hint">Dự án chưa có Git, nên chưa commit được.</span>`}${report}</p>`;
  const files = about.files.filter((f) => !off.has(f.path)), own = about.files.filter((f) => !f.path.startsWith(".workspace/")), notes = about.files.filter((f) => !own.includes(f));
  const flip = (list, on) => { const now = new Set(off); for (const f of list) now[on ? "delete" : "add"](f.path); leave(now); };
  const said = { part: "chỉ phần của việc này, phần khác ở lại trong thư mục", mixed: "lẫn dòng có từ trước việc này" };
  return html`<section class="commit"><h2>Commit vào nhánh ${about.branch || "hiện tại"}</h2>
    <${Words} value=${message} onchange=${write} onsend=${() => {}} aria-label="Lời ghi commit" />
    <ul>${own.map((f) => html`<li><label class="check"><input type="checkbox" checked=${!off.has(f.path)} onChange=${(e) => flip([f], e.target.checked)} /><code>${f.path}</code>${(f.you || said[f.how]) && html`<small>${f.you ? "bạn tự sửa" : f.how === "mixed" && f.also ? `lẫn dòng của việc “${f.also[0]}”` : said[f.how]}</small>`}</label></li>`)}
      ${notes.length > 0 && html`<li><label class="check"><input type="checkbox" checked=${notes.some((f) => !off.has(f.path))} onChange=${(e) => flip(notes, e.target.checked)} />${notes.length} file hồ sơ của việc này, để nhóm thấy</label></li>`}</ul>
    ${about.rest.length > 0 && html`<p class="hint">Lúc máy chạy chứng cứ, thư mục còn ${about.rest.length} file khác chưa commit: ${about.rest.slice(0, 3).join(", ")}${about.rest.length > 3 ? "…" : ""}. Chúng không nằm trong bản commit này.</p>`}
    <p class="row"><${Button} class="primary" disabled=${!files.length || !message.trim()} onclick=${async () => { const r = await call(t, "commit", { message, files: files.map((f) => f.path) }); toast(`Đã commit ${r.commit}.`); }}>Commit ${files.length} file<//>${report}</p></section>`;
}

// one HTML file, with the pictures in it: it opens anywhere, without the app
async function keepPaper(t) {
  const { name, html: text } = await api("/api/paper" + query({ project: t.project, task: t.name }));
  if (desktop) {
    const where = await desktop.postMessage({ do: "save", name, text });
    if (where) toast("Đã lưu biên bản.");
    return;
  }
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([text], { type: "text/html" })), download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}

// ------------------------------------------------------------------ the page
export function Sheet() {
  const { project, task, branch } = store.route, t = open(project, task, branch), p = projectOf(project);
  const [long, all] = useState(false);
  useEffect(() => { document.title = t.title ? `${t.title} - Maestro` : "Maestro"; }, [t.title]);
  if (t.error) return html`<div class="page"><h1>Không mở được việc này</h1><p class="hint">${t.error}</p><p class="row"><${Button} onclick=${() => load(t)}>Thử lại<//><a class="button" href=${link(project)}>Về dự án</a></p></div>`;
  if (!t.words && t.loading) return html`<div class="page" aria-busy="true"><div class="ghost title"></div><div class="ghost"></div><div class="ghost"></div></div>`;
  const given = sentPictures(t.words || t.title), words = given.text || t.title, cut = words.length > 520 || words.split("\n").length > 8, [first, ...rest] = words.split("\n"), head = first.length <= 170 ? first : "";
  const away = !branch && p?.tasks.find((x) => x.folder === task)?.away;
  return html`<article class="page sheet">${away && html`<p class="banner away"><${Icon} name="away" />Việc này đã cất, nên không hiện trong các danh sách.<${Button} class="link" onclick=${() => putAway(t, true)}>Lấy ra<//></p>`}<header>${!branch && t.sheet && html`<${More} t=${t} away=${away} />`}
      ${head ? html`<h1>${head.replace(/^#+\s*/, "")}</h1>${rest.join("\n").trim() && html`<p class=${`words${cut && !long ? " cut" : ""}`}>${rest.join("\n").trim()}</p>`}` : html`<h1 class="sr">${t.title}</h1><p class=${`words first${cut && !long ? " cut" : ""}`}>${words}</p>`}
      ${cut && html`<button type="button" class="link" onClick=${() => all(!long)}>${long ? "Thu gọn" : "Xem cả lời giao"}</button>`}<${Sent} t=${t} files=${given.files} /></header>
    ${t.sheet ? html`${t.sheet.stage !== "answered" && html`<${Now} t=${t} /><${Progress} t=${t} onrun=${(run) => { openLog(run); changed(); }} />`}<${Talk} t=${t} />
      ${t.sheet.stage === "answered" ? null : t.sheet.stage === "agree" ? html`<${Plan} t=${t} />` : t.sheet.agreed || t.sheet.base ? html`<${Evidence} t=${t} />` : t.sheet.stage === "new" && html`<${Before} t=${t} p=${p} />`}
      ${t.sheet.stage !== "agree" && html`<${Doubts} t=${t} /><${Changes} t=${t} /><${Sign} t=${t} /><${Commit} t=${t} />`}` : html`<${Elsewhere} t=${t} branch=${branch} p=${p} />`}</article>`;
}
// ------------------------------------------------------------------ what else can be done with a task
export function putAway(t, back = false) { // t: an open task, or one from a list ({project, name, title})
  const done = async () => { await call(t, "away", { back }); toast(back ? "Đã lấy ra." : "Đã cất. Lấy ra lại ở cuối trang dự án."); refresh(0); };
  if (back) return done().catch((e) => toast(e.message, true));
  const mine = (t.code?.files || []).filter((f) => !f.records && !f.you).length, open = mine > 0 && !t.sheet?.commit && !t.sheet?.undone;
  return confirm(`Cất “${t.title}”?`, ["Việc này rời khỏi các danh sách trên máy này. Thư mục việc và hồ sơ còn nguyên, nhóm vẫn thấy. Lấy ra lại ở cuối trang dự án.",
    open && `${mine} file việc này đã sửa vẫn nằm trong thư mục. Muốn bỏ phần đó, bấm “Trả về như trước khi làm” trước khi cất.`].filter(Boolean).join("\n"), "Cất", done);
}
export function throwAway(t) {
  return confirm(`Xoá hẳn “${t.title}”?`, ["Lời giao, ảnh, phiếu và nhật ký của việc này bị xoá khỏi máy. Không lấy lại được trong app.",
    "Nếu thư mục việc đã có trong Git, nhóm sẽ thấy nó bị xoá ở lần commit sau. Code việc này đã sửa phải được trả về trước, app không xoá code."].join("\n"), "Xoá hẳn", async () => {
    try { await call(t, "throw-away"); } catch (e) { toast(e.message, true); return; }
    if (store.route.task === t.name) go(link(t.project));
    toast("Đã xoá.");
    refresh(0);
  }, true);
}
// what can be done with a task from a list, without opening it
export const taskMenu = (p, x) => {
  const t = { project: p.path, name: x.folder, title: x.title }, live = [...LIVE, "queued"].includes(x.job?.stage);
  return [{ id: "away", name: x.away ? "Lấy ra" : "Cất việc này", about: live ? "Dừng việc trước rồi mới cất được" : x.away ? "Hiện lại trong các danh sách" : "Ẩn khỏi danh sách. Không xoá gì", disabled: live && !x.away, run: () => putAway(t, Boolean(x.away)) },
    { id: "delete", name: "Xoá hẳn", about: live ? "Dừng việc trước rồi mới xoá được" : "Chỉ khi việc không còn code đã sửa", disabled: live, run: () => throwAway(t) }];
};
function More({ t, away }) {
  const live = LIVE.includes(t.sheet.stage), items = [
    { id: "away", name: away ? "Lấy ra" : "Cất việc này", about: live ? "Dừng việc trước rồi mới cất được" : away ? "Hiện lại trong các danh sách" : "Ẩn khỏi danh sách. Không xoá gì", disabled: live && !away },
    { id: "folder", name: "Mở thư mục việc", about: "Lời giao, ảnh và hồ sơ mà agent ghi" },
    { id: "delete", name: "Xoá hẳn", about: live ? "Dừng việc trước rồi mới xoá được" : "Chỉ khi việc không còn code đã sửa", disabled: live },
  ];
  const run = (id) => id === "away" ? putAway(t, away) : id === "delete" ? throwAway(t) : api("/api/show", { project: t.project, file: `.workspace/work/tasks/${t.name}`, how: "finder" }).then((r) => !r.opened && toast(`Không mở được ${r.with}.`, true), (e) => toast(e.message, true));
  return html`<${Pop} title="Thêm" class="bare more" label=${html`<${Icon} name="more" /><span class="sr">Thêm</span>`}>${(close) => html`<${Choices} label="Thêm" items=${items} onpick=${(id) => { close(); run(id); }} />`}<//>`;
}

function Before({ t, p }) { // not started in the app: a task that waits, or one that a terminal works on
  if (t.state !== "NEW") return html`<${Story} t=${t} /><${Terminal} p=${p} task=${t.name} />`;
  return t.criteria?.length > 0 ? html`<section class="plan"><h2>Thế nào là xong</h2><ol class="plain numbered">${t.criteria.map((c) => html`<li>${c.text}</li>`)}</ol></section>` : null;
}
const Story = ({ t }) => t.history?.length > 0 && html`<section class="story"><h2>Đã đi qua</h2><ol>${t.history.map((x) => html`<li><strong>${STATES[x.to] || x.to}</strong> <${Ago} at=${x.at} />${x.note && html`<p>${x.note}</p>`}</li>`)}</ol></section>`;
const Elsewhere = ({ t, branch }) => html`<section class="now"><p class="what"><strong>${STATES[t.state] || t.state}</strong></p><p class="hint">Việc này đang ở nhánh ${branch}. Chuyển thư mục sang nhánh đó để làm tiếp ở đây.</p></section><${Story} t=${t} />`;

export function Terminal({ p, task = "" }) {
  const start = (tool) => html`<${Button} icon="terminal" onclick=${async () => {
    const r = await api("/api/terminal", { project: p.path, tool, task });
    if (r.opened) toast(`Đã mở ${TOOLS[tool]} trong cửa sổ Terminal.`); else await copy(r.command, "Đã chép lệnh. Dán vào cửa sổ dòng lệnh để chạy.");
  }}>${TOOLS[tool]}<//>`;
  return html`<p class="row terminal"><span class="hint">Hoặc làm tiếp trong Terminal bằng</span>${start("claude")}${start("codex")}</p>`;
}

// ------------------------------------------------------------------ the dock: the one place to speak, and the one thing to do next
export function SheetDock() {
  const { project, task, branch } = store.route, t = open(project, task, branch), s = t.sheet, key = `${project}\n${task}`, words = draft(key), pics = usePictures(key), shown = picturesOf(key);
  if (!s) return null;
  const live = LIVE.includes(s.stage), tool = TOOLS[s.writer], plan = s.stage === "agree" && planOf(t), left = s.criteria.filter((c) => !evidence(t, c).met);
  const deaf = live && s.stage !== "working", first = words.trim() ? "" : "primary"; // the words go first when there are any
  const hears = { working: `Nhắn thêm cho ${tool}, nó đọc ngay giữa chừng`, agree: `Muốn đổi gì trong phiếu? ${tool} lập lại theo lời bạn`, ask: "Trả lời để làm tiếp", accepted: "Còn muốn thêm gì ở việc này?", answered: "Nói tiếp, hoặc nói việc cần làm" }[s.stage]
    || (live ? "Đợi bước này xong, hoặc dừng nó, rồi nói tiếp" : "Chỗ cần sửa, hoặc việc tiếp theo");
  const send = async () => {
    const text = draft(key); // as it is now, not as it was drawn
    if (!text.trim() && !t.notes.length && !picturesOf(key).length) return;
    await call(t, "say", { text, comments: t.notes.map(({ key: _, ...n }) => n), pictures: picturesOf(key).map((x) => x.id) });
    t.notes = [];
    keep(key, "");
    dropPicture(key);
  };
  const accept = async () => { await call(t, "accept", { anyway: left.length > 0 }); toast("Đã nghiệm thu."); refresh(); };
  const choose = (how) => call(t, "choose", how);
  const main = live ? html`<${Button} icon="stop" onclick=${() => call(t, "stop")}>Dừng<//>` : {
    queued: html`<${Button} onclick=${() => call(t, "stop")}>Bỏ khỏi hàng chờ<//>`,
    new: html`<${Button} class="primary" onclick=${() => call(t, "begin", { care: s.care })}>Bắt đầu<//>`,
    agree: html`<${Button} class=${first} onclick=${() => call(t, "agree", plan)}>Chốt phiếu, bắt đầu làm<//>`,
    stopped: html`<${Button} class=${first} icon="play" onclick=${() => call(t, "go-on")}>Làm tiếp<//>`,
    stuck: html`<${Button} class=${first} icon="play" onclick=${() => call(t, "go-on")}>Làm tiếp<//>`,
    review: !left.length ? html`<${Button} class=${first} onclick=${accept}>Nghiệm thu<//>` : html`<button type="button" onClick=${() => confirm("Nghiệm thu khi chưa đủ chứng cứ?",
      `Còn ${left.length} tiêu chí chưa đạt: ${left.map((c) => c.text).join("; ")}.\nBiên bản sẽ ghi rõ các chỗ còn để ngỏ.`, "Vẫn nghiệm thu", accept)}>Nghiệm thu dù còn ${left.length} chỗ</button>`,
  }[s.stage];
  return html`<form class="dock" onSubmit=${(e) => e.preventDefault()}><div class=${`box${pics.over ? " over" : ""}`} ...${deaf || s.stage === "new" ? {} : pics.on}>
    ${s.stage !== "new" && html`<${Pictures} k=${key} /><${Words} id="words" value=${words} onchange=${(v) => keep(key, v)} onsend=${() => send().catch((e) => toast(e.message, true))} placeholder=${hears} aria-label="Lời nhắn" disabled=${deaf} />`}
    <div class="row">${s.stage !== "new" && html`<${AddPicture} take=${pics.take} disabled=${deaf} />`}${s.stage === "new" && html`<${Menu} title="Kỹ tới đâu" items=${CARES} value=${s.care} onpick=${pick((care) => choose({ care }))} />`}
      <${Agent} writer=${s.writer} model=${s.model} effort=${s.effort} disabled=${live} onpick=${pick(choose)} /><${ModeMenu} value=${s.mode} disabled=${live} onpick=${pick((mode) => choose({ mode }))} />
      <span class="gap"></span>${(words.trim() || t.notes.length > 0 || shown.length > 0) && !deaf && s.stage !== "new" && html`<${Button} class="send primary" icon="up" aria-label="Gửi" onclick=${send} />`}${main}</div></div></form>`;
}
