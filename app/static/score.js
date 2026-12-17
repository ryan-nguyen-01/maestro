// Who did what in one task, and for how long, as spans of time; and the steps of the task drawn from them.
import { store } from "./store.js";
import { Clock, Icon, html, span, useEffect, useState } from "./ui.js";

const WAITS = { agree: "Bạn xem phiếu", review: "Bạn nghiệm thu", ask: "Chờ bạn trả lời", stuck: "Kẹt, chờ bạn", permission: "Chờ bạn cho phép", question: "Chờ bạn trả lời", plan: "Chờ bạn duyệt" };
const WORKS = { agreeing: "lập phiếu", working: "làm", checking: "soi", proving: "Máy chạy chứng cứ" };

export function spans(t) {
  const out = [], asks = new Map();
  let now = null, round = 0;
  const begin = (next, at) => {
    if (now) {
      now.to = at;
      if (at - now.from < 0.4 && now.who === "you") { // too short to be a wait: the work went on
        out.pop();
        const before = out[out.length - 1];
        if (before && next && before.who === next.who && before.run === next.run) { delete before.to; now = before; return; }
      }
    }
    now = next && { ...next, from: at };
    if (now) out.push(now);
  };
  for (const e of t.thread) {
    if (e.kind === "stage") {
      asks.clear();
      if (e.to === "working") round++;
      begin(WORKS[e.to] ? { who: e.to === "proving" ? "machine" : t.sheet.writer, stage: e.to, round } : WAITS[e.to] ? { who: "you", stage: e.to } : e.to === "stopped" ? { who: "you", stage: "stopped", off: true } : e.to === "queued" ? { who: t.sheet.writer, stage: "queued", off: true } : null, e.at);
    } else if (e.kind === "run" && now && now.who !== "you") Object.assign(now, { who: e.tool, run: e.run });
    else if (e.kind === "ask") {
      if (!asks.size) { const { who, stage, run } = now || {}; asks.back = { who, stage, run, round }; begin({ who: "you", stage: e.what, run }, e.at); }
      asks.set(e.id);
    } else if (e.kind === "settled" && asks.delete(e.id) && !asks.size && asks.back?.who) begin(asks.back, e.at);
  }
  return out;
}

// The steps of a task, in the words of the user: what is done, what happens now, and what waits for them.
const STEP = { agreeing: "plan", agree: "agree", working: "work", queued: "work", ask: "work", permission: "work", question: "work", plan: "work",
  proving: "prove", checking: "check", review: "review", stuck: "", stopped: "" };
const NAMES = { plan: "Lập phiếu", agree: "Bạn chốt phiếu", work: "Làm", prove: "Máy kiểm", check: "Soi lại", review: "Bạn nghiệm thu" };
export function Progress({ t, onrun }) {
  const s = t.sheet, all = spans(t), [, tick] = useState(0), open = all.length > 0 && !all[all.length - 1].to;
  useEffect(() => { if (open) { const timer = setInterval(() => tick((n) => n + 1), 5000); return () => clearInterval(timer); } }, [open]);
  if (!all.length && s.stage === "new") return null;
  const now = Date.now() / 1000, long = (x) => (x.to || now) - x.from;
  for (const x of all) x.step = STEP[x.stage] ?? (x.stage === "stopped" ? "" : "work");
  const order = [...(s.care === "quick" ? [] : ["plan", "agree"]), "work", "prove", ...(all.some((x) => x.step === "check") || s.checker ? ["check"] : []), "review"];
  const last = [...all].reverse().find((x) => x.step), here = s.stage === "accepted" ? "end" : STEP[s.stage] || last?.step || order[0];
  const at = order.indexOf(here), off = ["stuck", "stopped"].includes(s.stage);
  return html`<ol class="progress" aria-label="Tiến trình">${order.map((id, i) => {
    const mine = all.filter((x) => x.step === id), time = mine.reduce((n, x) => n + long(x), 0), runs = mine.filter((x) => x.round).map((x) => x.round);
    const state = here === "end" || i < at ? "done" : i > at ? "todo" : off ? "off" : mine.at(-1)?.who === "you" || ["agree", "review"].includes(id) ? "waits" : "now";
    const rounds = id === "work" && new Set(runs).size > 1 ? `, ${new Set(runs).size} lượt` : "";
    const say = { done: time >= 1 ? `${span(time)}${rounds}` : "xong", todo: "", off: s.stage === "stuck" ? "đang kẹt" : "đã dừng",
      waits: html`chờ bạn${mine.at(-1) && !mine.at(-1).to ? html` <${Clock} from=${mine.at(-1).from} />` : ""}`, now: html`đang chạy${mine.at(-1) && !mine.at(-1).to ? html` <${Clock} from=${mine.at(-1).from} />` : ""}` }[state];
    const run = mine.map((x) => x.run).filter(Boolean).at(-1);
    return html`<li key=${id} class=${state} aria-current=${state === "waits" || state === "now" ? "step" : undefined}>
      <button type="button" disabled=${!mine.length} title=${mine.length ? "Xem bước này trong nhật ký" : ""} onClick=${() => onrun(run)}>
        <i aria-hidden="true">${state === "done" ? html`<${Icon} name="check" />` : state === "off" ? "!" : i + 1}</i><span><strong>${NAMES[id]}</strong><small>${say}</small></span></button></li>`;
  })}</ol>`;
}

export const openLog = (run) => { store.panel = "log"; store.at = run ? { run, n: Date.now() } : null; };
