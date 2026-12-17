"""What the app says to the agents, and the forms in which it wants an answer.

The user can read each of these texts in the log of the task. They are in Vietnamese, like the app.
"""
from __future__ import annotations

import re

NAMES = {"claude": "Claude", "codex": "Codex"}


def obj(**props) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def many(item: dict) -> dict:
    return {"type": "array", "items": item}


def one_of(*values: str) -> dict:
    return {"type": "string", "enum": list(values)}


TEXT, YES, NUMBER = {"type": "string"}, {"type": "boolean"}, {"type": "integer"}
KINDS = ("feature", "fix", "refactor", "docs", "test", "chore")
PLAN = obj(reply=TEXT, understood=TEXT, type=one_of(*KINDS),
           criteria=many(obj(text=TEXT, critical=YES, proof=obj(kind=one_of("command", "screen", "eye"), command=TEXT, url=TEXT, serve=TEXT, look=TEXT))),
           steps=many(TEXT), questions=many(obj(question=TEXT, options=many(TEXT))), risks=many(TEXT))
CHECK = obj(summary=TEXT, criteria=many(obj(id=TEXT, verdict=one_of("met", "not_met", "unsure"), why=TEXT, where=TEXT)),
            doubts=many(obj(title=TEXT, level=one_of("blocks", "should", "minor"), file=TEXT, line=NUMBER, problem=TEXT, how_to_see=TEXT, fix=TEXT)))


def quoted(text: str) -> str:
    return f"<<<\n{text.strip()}\n>>>"


TALK = """Trước hết, xem đó có phải là một việc cần sửa hay tạo gì trong dự án không. Một lời chào, một câu hỏi, hay một lời chưa nói muốn làm gì thì
không phải: khi đó không lập phiếu. Ghi câu trả lời vào reply, ngắn và tự nhiên như một đồng nghiệp, bằng ngôn ngữ của người dùng, và để mọi
ô khác rỗng (type là "chore"). Với một lời chào thì chào lại và hỏi họ muốn làm gì, không cần đọc file nào. Với một câu hỏi về dự án thì đọc đúng
chỗ cần đọc, trả lời, và nêu file đã dựa vào."""
PLAIN = ("Viết bằng ngôn ngữ của người dùng, bằng lời thường: không nhắc tên các bước, trạng thái hay file nội bộ của Maestro "
         "(như onboarding, Direction gate, `.workspace/`), trừ khi việc này là về chính chúng.")


def talk(said: str) -> str:
    return f"""Người dùng nói tiếp, nguyên văn:
{quoted(said)}

{TALK}

Nếu bây giờ là một việc cần làm, lập phiếu nghiệm thu cho việc đó như đã hẹn ở đầu phiên, với reply là chuỗi rỗng. {PLAIN}"""


def plan(words: str, checks: list[str], lessons: list[dict] | None = None) -> str:
    own = "Dự án có sẵn các lệnh kiểm tra: " + ", ".join(f"`{c}`" for c in checks) + "." if checks else "App không thấy lệnh kiểm tra nào có sẵn trong dự án."
    if lessons:
        own += "\n\nỞ các việc trước trong dự án này, người dùng đã tự xem và ghi là chưa đạt. Nếu việc này đụng tới cùng chỗ, đưa điều đó vào tiêu chí:\n" + "\n".join(
            f"- Việc “{x['task']}”, tiêu chí “{x['criterion']}”: {x['note']}" for x in lessons)
    return f"""Đây là lời mới của người dùng trong app Maestro. Lượt này chỉ đọc, không sửa file nào.

Lời của người dùng, nguyên văn:
{quoted(words)}

{TALK}

Nếu đó là việc cần làm, đọc vừa đủ để hiểu dự án: file hướng dẫn ở thư mục gốc, `.workspace/project.yaml`, luật riêng ở `.workspace/custom/rules/` nếu có, và đúng phần code liên quan. {own}

Rồi trả về phiếu theo mẫu đã hẹn, với reply là chuỗi rỗng. {PLAIN}
- understood: một câu nói lại việc cần làm và lý do.
- criteria: từ 2 tới 6 tiêu chí. Mỗi tiêu chí là một điều người dùng thấy được hoặc máy kiểm được, không phải cách làm. critical = true khi thiếu nó thì việc coi như hỏng. Có luật riêng của dự án liên quan tới việc này thì đưa vào tiêu chí.
- proof, chứng cứ của từng tiêu chí. App sẽ tự chạy nó sau khi code xong, không dựa vào lời kể:
  - command: một lệnh chạy từ thư mục gốc, thoát mã 0 khi đạt và khác 0 khi không đạt. Ưu tiên test, lint, build sẵn có. Cần test mới thì ghi lệnh chạy đúng test sẽ viết. Không dùng lệnh cần mật khẩu hay xoá dữ liệu.
  - screen: cho giao diện web. url là file trong dự án (`index.html`) hoặc địa chỉ `http://localhost:…`, serve là lệnh mở server nếu cần, look nói rõ nhìn vào đâu. App mở trang ở 360, 768 và 1280 px, chụp lại, bắt lỗi console và tràn ngang.
  - eye: chỉ khi hai cách trên không được. look nói rõ người dùng phải mở gì, nhìn gì.
  Ô không dùng thì để chuỗi rỗng.
- steps: từ 2 tới 6 bước sẽ làm.
- questions: chỉ hỏi điều mà trả lời khác đi thì kết quả khác đi, tối đa 3 câu, mỗi câu 2 tới 4 lựa chọn, đặt lựa chọn bạn khuyên lên đầu. Không có thì để rỗng.
- risks: điều có thể hỏng hoặc lời yêu cầu có chỗ chưa ổn, tối đa 3. Không có thì để rỗng."""


def criterion(c: dict) -> str:
    p = c["proof"]
    how = {"command": f"app chạy `{p.get('command')}`", "screen": f"app mở {p.get('url')} ở 360, 768, 1280 px" + (f", sau khi chạy `{p['serve']}`" if p.get("serve") else ""),
           "eye": "người dùng xem"}[p["kind"]]
    look = f" Nhìn vào: {p['look']}." if p.get("look") and p["kind"] != "command" else ""
    return f"- {c['id']}{' (bắt buộc)' if c['critical'] else ''}: {c['text']}\n  Chứng cứ: {how}.{look}"


RULES = """- Không đổi tiêu chí, không nới hay bỏ test để nó đạt. Tiêu chí hoặc lệnh sai thì nói ra.
- Không commit, không push: người dùng làm việc đó trong app.
- Không cần ghi trạng thái task hay biên bản kiểm tra vào `.workspace/work/`: app ghi.
- Kết thúc bằng tối đa 5 dòng, viết cho người dùng: đã đổi gì, còn gì chưa làm được. Dòng cuối cùng là một trong bốn:
  MAESTRO: done
  MAESTRO: ask <một câu hỏi, khi phải có câu trả lời mới làm tiếp được>
  MAESTRO: stuck <lý do>
  MAESTRO: answer   (khi lời người dùng chỉ là lời chào hay câu hỏi, không có gì cần sửa: trả lời ở trên, không sửa file nào)"""


def work(task: str, words: str, sheet: dict) -> str:
    parts = [f"Làm task {task} trong app Maestro, ở thư mục này."]
    if sheet["care"] == "quick":
        parts.append("Người dùng muốn làm luôn: không lập kế hoạch riêng, không xin duyệt.")
    else:
        parts.append("Người dùng đã chốt phiếu dưới đây trong app. Đó là sự đồng ý cho bước phân tích, nên làm luôn, không xin duyệt lại.")
    parts.append(f"Lời của người dùng, nguyên văn:\n{quoted(words)}")
    answered = [f"- {q['question']} → {q['answer']}" for q in sheet["questions"] if q.get("answer")]
    if answered:
        parts.append("Người dùng đã trả lời:\n" + "\n".join(answered))
    parts.append("Tiêu chí:\n" + "\n".join(criterion(c) for c in sheet["criteria"]))
    if sheet["steps"]:
        parts.append("Các bước đã nêu trong phiếu:\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(sheet["steps"], 1)))
    if any(c["proof"]["kind"] != "eye" for c in sheet["criteria"]):
        parts.append("Khi bạn dừng, app tự chạy các chứng cứ ở trên trên đúng thư mục này và ghi kết quả. Lời kể của bạn không tính là chứng cứ, nên hãy tự chạy "
                     "các lệnh và trang đó trước khi dừng.\n" + RULES)
    else:  # nothing for a machine to run: the user looks, and a tool built to look for them would only cost time
        parts.append("Không có lệnh hay trang nào để chạy: người dùng tự xem kết quả. Sửa xong, đọc lại chỗ đã sửa một lần rồi dừng. Đừng cài hay dựng công cụ "
                     "kiểm tra, đừng chụp màn hình.\n" + RULES)
    return "\n\n".join(parts)


def again(failed: list[tuple[dict, dict]]) -> str:
    """[(criterion, what the app saw)]"""
    parts = [f"App đã chạy chứng cứ sau khi bạn dừng. {len(failed)} chỗ chưa đạt:"]
    for c, seen in failed:
        p = c["proof"]
        what = f"`{p['command']}` thoát mã {seen.get('exit')}" if p["kind"] == "command" else f"mở {p['url']} thấy lỗi"
        parts.append(f"{c['id']}: {c['text']}\n{what}. App thấy:\n{quoted((seen.get('out') or 'không in ra gì')[-3000:])}")
    parts.append("Tìm nguyên nhân rồi sửa. Không nới hay bỏ test để nó đạt. Nếu chính tiêu chí hoặc lệnh sai thì nói ra và dừng.\n"
                 "Kết thúc như lần trước, với dòng cuối là MAESTRO: done, ask hoặc stuck.")
    return "\n\n".join(parts)


def message(text: str, comments: list[dict]) -> str:
    """The user's own words, with what they wrote beside the lines of the diff."""
    parts = [text.strip()] if text.strip() else []
    if comments:
        parts.append("Góp ý của người dùng trên bản thay đổi:\n" + "\n".join(
            f"- {c.get('file')}:{c.get('line')} `{str(c.get('code', '')).strip()[:160]}`\n  {c.get('text')}" for c in comments))
    return "\n\n".join(parts)


def follow_up(text: str, sheet: dict) -> str:
    return f"{text}\n\n(App vẫn giữ {len(sheet['criteria'])} tiêu chí đã chốt và sẽ chạy lại chứng cứ khi bạn dừng. Kết thúc với dòng cuối là MAESTRO: done, ask hoặc stuck.)"


GO_ON = "Lượt trước dừng giữa chừng. Xem lại các file đang dở, rồi làm tiếp cho xong theo phiếu. Kết thúc với dòng cuối là MAESTRO: done, ask hoặc stuck."


def check(words: str, sheet: dict, diff: str, proofs: dict) -> str:
    writer = NAMES[sheet["writer"]]
    seen = "\n".join(f"- {c['id']}: {'đạt' if proofs[c['id']]['state'] == 'pass' else 'chưa đạt'} (app tự chạy)" for c in sheet["criteria"] if c["id"] in proofs)
    return f"""Bạn là người soi độc lập một thay đổi do {writer} viết, trong app Maestro. Bạn chỉ đọc, không sửa gì. Bạn không có lời giải thích của người viết, và không cần nó.

Lời của người dùng, nguyên văn:
{quoted(words)}

Tiêu chí đã chốt:
{chr(10).join(criterion(c) for c in sheet["criteria"])}

Kết quả app tự chạy:
{seen or "- chưa có chứng cứ nào chạy bằng máy"}

Thay đổi:
{quoted(diff)}

Đọc code quanh chỗ thay đổi trước khi kết luận. Trả lời theo mẫu đã hẹn, bằng ngôn ngữ của người dùng:
- criteria: với từng tiêu chí, met chỉ khi bạn chỉ ra được chỗ trong code (where = file:dòng), not_met khi thấy chỗ sai, unsure khi không đủ căn cứ.
- doubts: chỉ nêu điều làm sai kết quả, mất dữ liệu, hở bảo mật, hỏng chỗ khác, hay trái lời người dùng. Mỗi điều phải có file, dòng, và how_to_see: làm thế nào để thấy nó sai. Không nêu chuyện sở thích, đặt tên, hay định dạng. Không chắc thì ghi level = minor và nói là không chắc. Không có gì thì để rỗng: rỗng là câu trả lời tốt.
- summary: một hoặc hai câu."""


def doubts(chosen: list[dict]) -> str:
    """A reviewer can be wrong, so the writer has to look before it changes anything."""
    lines = [f"{d['id']}. {d['title']} ({d['file']}:{d['line']})\n   {d['problem']}\n   Cách thấy: {d['how_to_see']}\n   Gợi ý: {d['fix']}" for d in chosen]
    return ("Một model khác đã soi thay đổi này và nêu các chỗ sau. Nó có thể sai: hãy kiểm chứng từng chỗ trước khi sửa. Chỗ nào đúng thì sửa, "
            "chỗ nào sai thì để nguyên và nói vì sao trong một câu.\n\n" + "\n".join(lines)
            + "\n\nKết thúc với dòng cuối là MAESTRO: done, ask hoặc stuck.")


def ending(text: str) -> tuple[str, str, str]:
    """(the text without its last line, done | ask | stuck | answer | "", what that line said)"""
    found = list(re.finditer(r"(?im)^[\s*_`>-]*MAESTRO:[\s*_`]*(done|ask|stuck|answer)\b[\s*_`:—–-]*(.*?)[\s*_`]*$", text))
    if not found:
        return text.strip(), "", ""
    last = found[-1]
    return (text[:last.start()] + text[last.end():]).strip(), last.group(1).lower(), last.group(2).strip(" <>")
