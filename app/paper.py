"""The acceptance sheet of one task as a single HTML file: the words, each criterion with its evidence and pictures, the doubts,
the changes, and who signed. It opens in any browser, without the app and without the network, so it can go to a client,
a teammate, or into a ticket.
"""
from __future__ import annotations

import base64
import html
from datetime import datetime
from pathlib import Path

import agents

STYLE = """:root { color-scheme: light; --ink: #15171c; --muted: #555c69; --line: #dde1e7; --bad: #b3261e; --marker: #ffe04a; }
* { box-sizing: border-box; } body { margin: 0; background: #eceef2; color: var(--ink); font: 15px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width: 860px; margin: 32px auto; background: #fff; padding: 48px 56px; border-radius: 10px; }
header p, .hint, small { color: var(--muted); } h1 { font-size: 26px; line-height: 1.25; margin: 4px 0 12px; } h2 { font-size: 15px; margin: 36px 0 8px; }
.words { white-space: pre-wrap; } mark { background: var(--marker); padding: 0 4px; }
table { width: 100%; border-collapse: collapse; } th, td { text-align: left; vertical-align: top; padding: 8px 6px; border-bottom: 1px solid var(--line); }
th { font-size: 13px; color: var(--muted); font-weight: 500; } td.mark, td.id { white-space: nowrap; width: 1%; } .pass { font-weight: 600; } .fail { color: var(--bad); font-weight: 600; }
.detail td { border-bottom: 1px solid var(--line); padding-top: 0; } pre { margin: 6px 0; padding: 8px 10px; background: #f4f5f7; border-radius: 6px; overflow-x: auto;
  font: 12px/1.5 ui-monospace, Menlo, monospace; white-space: pre-wrap; } code { font: 13px ui-monospace, Menlo, monospace; }
.shots { display: flex; gap: 8px; align-items: flex-start; margin: 6px 0; } figure { margin: 0; flex: 1 1 0; min-width: 0; border: 1px solid var(--line); border-radius: 6px; overflow: hidden; }
figure img { display: block; width: 100%; max-height: 520px; object-fit: cover; object-position: top; } figcaption { font-size: 12px; color: var(--muted); padding: 2px 8px; border-top: 1px solid var(--line); }
ul { padding-left: 20px; } .sign { display: grid; grid-template-columns: repeat(3, 1fr); border-top: 2px solid var(--ink); margin-top: 36px; }
.sign div { padding: 10px 12px 0 0; } .sign h3 { font-size: 13px; color: var(--muted); font-weight: 500; margin: 0; } .sign p { margin: 2px 0; font-weight: 600; }
footer { margin-top: 40px; font-size: 12px; color: var(--muted); }
@media (max-width: 700px) { main { margin: 0; padding: 24px 18px; border-radius: 0; } .shots { flex-direction: column; } }
@media print { body { background: #fff; } main { margin: 0; padding: 0; } }"""


def e(text) -> str:
    return html.escape("" if text is None else str(text), quote=True)


def when(at) -> str:
    """A time of the record, in this computer's time zone."""
    try:
        moment = datetime.fromtimestamp(at) if isinstance(at, (int, float)) else datetime.fromisoformat(str(at).replace("Z", "+00:00")).astimezone()
    except (ValueError, OSError):
        return e(at)
    return moment.strftime("%H:%M, %d/%m/%Y")


def picture(path: Path) -> str:
    try:
        return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    except OSError:
        return ""


def page(job, project: str) -> str:
    s, code = job.sheet, job.code()
    fresh, left = code["fresh"], set(code["open"])
    rows = []
    for c in s["criteria"]:
        p, eye, kind = s["proofs"].get(c["id"]), s["eyes"].get(c["id"]), c["proof"]["kind"]
        old = p and fresh.get(f"proof:{c['id']}") is False
        ran = "" if kind == "eye" else "chưa chạy" if not p else "code đã đổi sau lần chạy" if old else "đạt" if p["state"] == "pass" else "chưa đạt"
        saw = "" if kind == "command" and not eye else "chưa xem" if not eye else "code đã đổi sau đó" if fresh.get(f"eye:{c['id']}") is False else "đạt" if eye["ok"] else "chưa đạt"
        mark = lambda x: f'<td class="mark {"pass" if x == "đạt" else "fail" if x == "chưa đạt" else ""}">{e(x) or "—"}</td>'
        more = []
        if kind == "command":
            more.append(f"<p><code>{e(c['proof']['command'])}</code>" + (f" <small>thoát mã {e(p.get('exit'))}, {e(p.get('secs'))} giây, {when(p['at'])}</small>" if p else "") + "</p>")
            if p and p.get("out"):
                more.append(f"<pre>{e(chr(10).join(p['out'].splitlines()[-20:]))}</pre>")
        elif kind == "screen":
            more.append(f"<p><code>{e(c['proof']['url'])}</code>" + (f" <small>{when(p['at'])}</small>" if p else "") + "</p>")
        if c["proof"].get("look") and kind != "command":
            more.append(f"<p><strong>Nhìn vào:</strong> {e(c['proof']['look'])}</p>")
        for name, given in (("Sau", (p or {}).get("shots")), ("Trước khi sửa", (s.get("before") or {}).get(c["id"], {}).get("shots"))):
            shots = [(x, picture(job.dir / "shots" / x["file"])) for x in given or []]
            if any(src for _, src in shots):
                more.append(f'<p class="hint">{name}</p><div class="shots">' + "".join(
                    f'<figure><img src="{src}" alt="{name}, ở {x["width"]} px"><figcaption>{x["width"]} px</figcaption></figure>' for x, src in shots if src) + "</div>")
        if p and p.get("faults"):
            more.append("<ul>" + "".join(f'<li class="fail">{e(f)}</li>' for f in p["faults"]) + "</ul>")
        if eye:
            more.append(f"<p class=\"hint\">Người nhận đã xem lúc {when(eye['at'])}: {'đạt' if eye['ok'] else 'chưa đạt'}{e('. ' + eye['note']) if eye.get('note') else ''}</p>")
        rows.append(f"<tbody><tr><td class=\"id\">{e(c['id'])}</td><td>{e(c['text'])}{'' if c['critical'] else ' <small>(có thì tốt)</small>'}</td>{mark(ran)}{mark(saw)}</tr>"
                    f'<tr class="detail"><td></td><td colspan="3">{"".join(more)}</td></tr></tbody>')
    doubts = ""
    if s["check"]:
        listed = "".join(f"<li><strong>{e(d['title'])}</strong> <small>{e(d['file'])}:{e(d['line'])}, "
                         f"{ {'open': 'chưa xử lý', 'sent': 'đã giao sửa', 'dismissed': 'người nhận bỏ qua'}[d['state']] }</small><br>{e(d['problem'])}</li>" for d in s["doubts"])
        doubts = (f"<h2>{e(agents.NAMES[s['check']['tool']])} soi độc lập</h2><p>{e(s['check']['summary'])}</p>"
                  "<p class=\"hint\">Ý kiến của một model khác chỉ nêu chỗ nghi. Nó không tính là chứng cứ.</p>" + (f"<ul>{listed}</ul>" if listed else ""))
    files = [f for f in code["files"] if not f["records"]]
    changes = "<ul>" + "".join(f"<li><code>{e(f['path'])}</code> <small>+{f.get('added') or 0} −{f.get('removed') or 0}"
                               f"{', người nhận tự sửa' if f.get('you') else ''}</small></li>" for f in files) + "</ul>" if files else "<p class=\"hint\">Không đổi file nào.</p>"
    writers = sorted({agents.NAMES[r["tool"]] + (f" ({r['model']})" if r.get("model") else "") for r in s["runs"] if r["role"] == "writer"})
    state = (f"<mark>Đã nghiệm thu</mark> lúc {when(s['accepted'])}" + (f". Còn để ngỏ: {e(', '.join(sorted(left)))}" if left else "")) if s["accepted"] else \
        f"<mark>Chưa nghiệm thu</mark>. Còn {len(left)} tiêu chí chưa có chứng cứ." if left else "<mark>Chưa nghiệm thu</mark>. Đủ chứng cứ."
    met = sum(1 for c in s["criteria"] if c["id"] not in left)
    first, _, rest = job.words.partition("\n")
    words = rest.strip() if first.strip().lstrip("# ") == s["title"] else job.words  # the title is the first line already
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>Biên bản: {e(s['title'])}</title><style>{STYLE}</style></head>
<body><main>
<header><p>{e(project)} · Biên bản nghiệm thu · {e(job.task)}</p><h1>{e(s['title'])}</h1></header>
{f'<p class="words">{e(words)}</p>' if words else ""}
<p>{state}</p>
{f"<h2>Hiểu là</h2><p>{e(s['understood'])}</p>" if s['understood'] else ""}
<h2>Thế nào là xong, và chứng cứ</h2>
<p class="hint">“Máy chạy” là lần app tự chạy lệnh hoặc mở trang trên đúng code này, không phải lời kể của agent.</p>
<table><thead><tr><th></th><th>Tiêu chí</th><th>Máy chạy</th><th>Người nhận xem</th></tr></thead>{"".join(rows)}</table>
{doubts}
<h2>Thay đổi</h2>{changes}
{f"<p>Commit <code>{e(s['commit'])}</code></p>" if s['commit'] else ""}
<section class="sign">
<div><h3>Bên làm</h3><p>{e(", ".join(writers) or agents.NAMES[s['writer']])}</p></div>
<div><h3>Bên kiểm</h3><p>Máy{e(", " + agents.NAMES[s['check']['tool']]) if s['check'] else ""}</p><small>{met} trên {len(s['criteria'])} tiêu chí đạt</small></div>
<div><h3>Bên nhận</h3><p>{"Đã nhận" if s['accepted'] else "&nbsp;"}</p><small>{when(s['accepted']) if s['accepted'] else "chưa nhận"}</small></div>
</section>
<footer>Maestro lập biên bản này lúc {when(datetime.now().timestamp())}.</footer>
</main></body></html>
"""
