// The log of a task: what was said and done, as it happens. It explains the sheet; it is never the evidence.
import { store } from "./store.js";
import { Button, Icon, Md, Sent, TOOLS, html, memo, oclock, secs, sentPictures, span, useEffect, useLayoutEffect, useRef, useState } from "./ui.js";

const VERBS = { read: "Đọc", search: "Tìm", edit: "Sửa", run: "Chạy", web: "Mở mạng", agent: "Giao việc phụ", skill: "Dùng skill", tool: "Dùng" };
const COUNTS = { read: (n) => `đọc ${n} file`, search: (n) => `tìm ${n} lần`, edit: (n) => `sửa ${n} file`, run: (n) => `chạy ${n} lệnh`, web: (n) => `mở mạng ${n} lần`, agent: (n) => `giao ${n} việc phụ`, skill: (n) => `dùng ${n} skill`, tool: (n) => `dùng công cụ ${n} lần` };
const ROLES = { planner: "lập phiếu", writer: "làm", checker: "soi độc lập" };
const HOW = { yes: "Bạn đã cho phép", stay: "Bạn đã cho phép tới hết lượt", no: "Bạn không cho", gone: "Không còn chờ" };
const short = (path) => path.split("/").pop();

function sum(list) {
  const files = (verb) => new Set(list.filter((s) => s.verb === verb).map((s) => s.target)).size;
  const said = Object.keys(COUNTS).map((v) => [v, ["read", "edit"].includes(v) ? files(v) : list.filter((s) => s.verb === v).length]).filter(([, n]) => n).map(([v, n]) => COUNTS[v](n)).join(", ");
  return said[0].toUpperCase() + said.slice(1);
}
export const Count = ({ added, removed }) => html`<span class="count">${added > 0 && html`<ins>+${added}</ins>`}${removed > 0 && html`<del>−${removed}</del>`}</span>`;

const State = ({ s }) => s === "run" ? html`<i class="spin" aria-label="đang chạy"></i>` : s === "fail" ? html`<span class="bad"><${Icon} name="cross" /><span class="sr">không đạt</span></span>` : s === "no" ? html`<span class="muted">bị chặn</span>` : html`<span class="good"><${Icon} name="check" /><span class="sr">xong</span></span>`;

function Row({ label, target, note, out, end, code }) {
  const [open, set] = useState(false), more = out || note;
  const line = html`<span class="verb">${label}</span><span class=${code ? "target code" : "target"} title=${target}>${target}</span><span class="end">${end}</span>`;
  return html`<li>${more ? html`<button type="button" class="step" aria-expanded=${open} onClick=${() => set(!open)}>${line}</button>` : html`<div class="step">${line}</div>`}
    ${open && html`<div class="out">${note && html`<p>${note}</p>`}${out && html`<pre tabindex="0">${out}</pre>`}</div>`}</li>`;
}
const Step = memo(({ s }) => html`<${Row} label=${VERBS[s.verb] || "Dùng"} target=${s.target || (s.verb === "edit" && s.files?.map((f) => f.path).join(", ")) || ""} code=${["run", "read", "edit"].includes(s.verb)} note=${s.note} out=${s.out}
  end=${html`${(s.added > 0 || s.removed > 0) && html`<${Count} ...${s} />`}<${State} s=${s.state} />`} />`);

function Steps({ list, live }) {
  const [open, set] = useState(false), few = list.length <= 3, shown = open || few ? list : live ? list.slice(-3) : [];
  const edits = [...new Map(list.filter((s) => s.verb === "edit" && s.state !== "no").map((s) => [s.target, s])).keys()];
  return html`<div class="steps">${!few && html`<button type="button" class="sum" aria-expanded=${open} onClick=${() => set(!open)}><${Icon} name=${open ? "down" : "right"} />${sum(list)}${edits.length > 0 && !open && html`<span class="muted"> ${edits.slice(0, 3).map(short).join(", ")}${edits.length > 3 ? "…" : ""}</span>`}</button>`}
    ${shown.length > 0 && html`<ul>${shown.map((s) => html`<${Step} key=${s.n} s=${s} />`)}</ul>`}</div>`;
}

function blocks(thread) {
  const out = [], settled = new Map(thread.filter((e) => e.kind === "settled").map((e) => [e.id, e.how]));
  let group = null;
  for (const e of thread) {
    if (["todo", "settled"].includes(e.kind) || (e.kind === "step" && e.inside)) continue;
    const kind = e.kind === "step" || e.kind === "proof" ? e.kind : "";
    if (kind && group?.of === kind) { group.list.push(e); continue; }
    group = kind ? { kind: `${kind}s`, of: kind, list: [e], n: e.n } : null;
    out.push(group || (e.kind === "ask" ? { ...e, how: settled.get(e.id) } : e));
  }
  return out;
}

function Run({ e, run }) {
  const used = run?.usage?.out;
  return html`<div class="run" data-run=${e.run}><h3>${TOOLS[e.tool]}, ${ROLES[e.role]}</h3><p>${[oclock(e.at), run?.model, run?.to && span(run.to - run.from), used && `${used.toLocaleString("vi-VN")} token viết ra`].filter(Boolean).join(" · ")}</p>
    <details><summary>App đã nói gì với ${TOOLS[e.tool]}</summary><pre tabindex="0">${e.text}</pre></details></div>`;
}
const STAGES = { agree: "Phiếu đã sẵn sàng, chờ bạn chốt", review: "Tới lượt bạn nghiệm thu", accepted: "Bạn đã nghiệm thu", stopped: "Đã dừng", queued: "Chờ tới lượt", stuck: "Đang kẹt", ask: "Agent hỏi bạn", answered: "Đã trả lời" };

const Block = memo(({ e, live, sheet }) => {
  switch (e.kind) {
    case "run": return html`<${Run} e=${e} run=${sheet.runs.find((r) => r.id === e.run)} />`;
    case "say": return html`<div class="say"><${Md} text=${e.text.replace(/\n*[\s*_`>-]*MAESTRO:[\s*_`]*(done|ask|stuck|answer).*$/is, "") || "Xong."} /></div>`;
    case "steps": return html`<${Steps} list=${e.list} live=${live} />`;
    case "proofs": return html`<div class="steps proofs"><h3>Máy chạy chứng cứ</h3><ul>${e.list.map((p) => html`<${Row} key=${p.id} label=${p.criterion} target=${p.target} code out=${p.out} end=${html`${p.secs > 0 && html`<span class="muted">${secs(p.secs)}</span>`}<${State} s=${p.state} />`} />`)}</ul></div>`;
    case "user": { const { text, files } = sentPictures(e.text); return html`<div class="user"><h3>Bạn</h3>${text && html`<p>${text}</p>`}<${Sent} t=${{ project: store.route.project, name: store.route.task }} files=${files} /></div>`; }
    case "reply": return html`<div class="say"><${Md} text=${e.text} /></div>`;
    case "ask": return html`<p class=${e.how ? "line" : "line waits"}><strong>${e.how ? (e.what === "question" ? "Bạn đã trả lời" : HOW[e.how]) : "Đang chờ bạn"}</strong> ${e.what === "question" ? e.questions?.[0]?.question : e.what === "plan" ? "Kế hoạch" : e.target}</p>`;
    case "stage": return STAGES[e.to] ? html`<p class="mark-line"><span>${STAGES[e.to]}</span> <time>${oclock(e.at)}</time></p>${e.why && e.to !== "ask" && html`<p class="why">${e.why}</p>`}` : null;
    case "agreed": return html`<p class="line"><strong>Bạn đã chốt</strong> ${e.criteria} tiêu chí</p>`;
    case "eye": return html`<p class="line"><strong>Bạn đã xem ${e.criterion}:</strong> ${e.ok ? "đạt" : "chưa đạt"}${e.note && `. ${e.note}`}</p>`;
    default: return html`<p class="line muted">${e.text}</p>`;
  }
}, (a, b) => a.v === b.v && a.live === b.live && a.sheet === b.sheet);

export function Live({ t }) { // what is being written right now
  const { say } = t.live;
  if (say?.kind === "say") return html`<div class="say now"><${Md} text=${say.text} /></div>`;
  const asked = t.thread.reduce((n, e) => n + (e.kind === "ask") - (e.kind === "settled"), 0) > 0;
  return !asked && ["agreeing", "working", "checking"].includes(t.sheet.stage) ? html`<p class="thinks"><i class="beat" aria-hidden="true"><b></b><b></b><b></b><b></b></i>${say ? "Đang nghĩ" : "Đang làm"}</p>` : null;
}

export function Log({ t }) {
  const box = useRef(), stick = useRef(true), [away, leave] = useState(false), all = blocks(t.thread), live = ["agreeing", "working", "checking", "proving"].includes(t.sheet.stage);
  useLayoutEffect(() => { if (stick.current) box.current.scrollTop = box.current.scrollHeight; });
  useEffect(() => {
    const at = store.at?.run && box.current.querySelector(`[data-run="${store.at.run}"]`);
    if (at) { stick.current = false; at.scrollIntoView({ block: "start" }); }
  }, [store.at]);
  const scrolled = () => {
    const { scrollTop, scrollHeight, clientHeight } = box.current;
    stick.current = scrollHeight - scrollTop - clientHeight < 60;
    leave(!stick.current);
  };
  return html`<div class="log" ref=${box} onScroll=${scrolled} tabindex="0" role="log" aria-live="off" aria-label="Nhật ký">
    ${!all.length && html`<p class="empty">Chưa có gì. Khi bạn cho bắt đầu, từng bước của agent hiện ở đây.</p>`}
    ${all.map((e, i) => html`<${Block} key=${e.n} e=${e} v=${e.list ? e.list.map((x) => `${x.state}${x.to}`).join() : `${e.to}${e.how}`} live=${live && i === all.length - 1} sheet=${e.kind === "run" ? t.sheet : null} />`)}
    <${Live} t=${t} /></div>
    ${away && html`<${Button} class="round to-end" aria-label="Xuống cuối nhật ký" icon="down" onclick=${() => { stick.current = true; leave(false); box.current.scrollTop = box.current.scrollHeight; }} />`}`;
}
