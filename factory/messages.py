"""Messages the assistant suggests for one customer. The owner reads, changes and sends them; the program only keeps them.

A suggestion waits in the customer's record until the owner says it was sent, which moves the words to the history.
"""

from __future__ import annotations

import re
import secrets
from datetime import date
from pathlib import Path

from factory import customers, tasks
from factory.clock import isoformat, now
from factory.customers import CHANNELS, WE, CustomerError, due, load, load_all, save, words
from factory.textnorm import fold, for_terminal, one_line

FILE = "tin-nhan.md"
MEANING_RE = re.compile(r"^##[ \t]*Nghĩa tiếng Việt[ \t]*$", re.M | re.I)
BLANK_RE = re.compile(r"\{\{|\[[^\]\n]*\]|_{3,}|…{2,}|\bX{3,}\b")
MAX_MESSAGE, MAX_DRAFTS = 4000, 10


def _vietnamese(language: str) -> bool:
    return bool(re.search(r"\bviet\b|\bvietnamese\b", fold(language)))


def _others(root: Path, one: dict, text: str) -> list[str]:
    """Names of other customers in the message: one customer must not learn about another by accident."""
    own, said = {fold(one["name"]), fold(one["company"])}, fold(text)
    names = {name for other in load_all(root)[0] if other["id"] != one["id"] for name in (other["name"], other["company"]) if len(fold(name).split()) > 1 and fold(name) not in own}
    return sorted(name for name in names if re.search(rf"(?<!\w){re.escape(fold(name))}(?!\w)", said))


def suggest(root: Path, customer_id: str, task_id: str, channel: str, purpose: str, today: date | None = None) -> str:
    """Takes the message from the task's own folder. A new one for the same purpose and channel replaces the last."""
    one = load(root, customer_id)
    tasks.load(root, task_id)
    if not one["language"]:
        raise CustomerError("Chưa biết khách dùng ngôn ngữ nào. Hãy hỏi chủ, rồi ghi bằng `customer change … --language`.")
    place = tasks.folder(root, task_id) / FILE
    if not place.is_file():
        raise CustomerError(f"Hãy ghi tin nhắn vào {tasks.TASKS}/{task_id}/{FILE} trước.")
    text, *rest = MEANING_RE.split(for_terminal(place.read_text(encoding="utf-8-sig")), maxsplit=1)
    text, meaning = text.strip(), rest[0].strip() if rest else ""
    if not text or len(text) > MAX_MESSAGE:
        raise CustomerError(f"Tin nhắn phải có nội dung, và dài tối đa {MAX_MESSAGE} ký tự.")
    if not meaning and not _vietnamese(one["language"]):
        raise CustomerError(f"Tin nhắn này viết bằng {one['language']}. Hãy thêm phần “## Nghĩa tiếng Việt” ở cuối {FILE}, để chủ hiểu mình sắp gửi gì.")
    if found := BLANK_RE.search(text):
        raise CustomerError(f"Tin nhắn còn chỗ chưa điền: “{found[0]}”. Hãy hỏi chủ rồi viết đủ, hoặc bỏ câu đó.")
    purpose = words(purpose, "mục đích của tin nhắn")
    new = {"id": secrets.token_hex(4), "channel": channel, "purpose": purpose, "text": text, "meaning": meaning, "at": isoformat()}
    one["drafts"] = [item for item in one["drafts"] if (item["channel"], fold(item["purpose"])) != (channel, fold(purpose))] + [new]
    if len(one["drafts"]) > MAX_DRAFTS:
        raise CustomerError(f"Khách này đang có {MAX_DRAFTS} tin nhắn chờ. Hãy hỏi chủ tin nào không dùng nữa rồi bỏ bớt.")
    save(root, one)
    lines = [f"Đã đưa tin nhắn {new['id']} vào trang Khách hàng của Sổ việc để chủ xem, chép và tự gửi qua {CHANNELS[channel]}. Chưa gửi gì cho khách."]
    if names := _others(root, one, text):
        lines.append(f"Hãy xem lại: tin nhắn có nhắc đến {', '.join(names)}, là khách khác của chủ.")
    if channel not in one["reach"]:
        lines.append(f"Chưa ghi địa chỉ {CHANNELS[channel]} của khách này.")
    return "\n".join(lines) + "\n"


def _draft(one: dict, draft_id: object) -> dict:
    found = next((item for item in one["drafts"] if item["id"] == draft_id), None)
    if not found:
        raise CustomerError("Không còn tin nhắn này. Có thể nó đã được gửi hoặc đã bỏ.")
    return found


def sent(root: Path, customer_id: object, draft_id: object, text: str = "", next_: str = "", next_what: str = "", today: date | None = None) -> str:
    """The owner says the message has gone out. Their own wording, if they changed it, is what is kept."""
    today, one = today or now().date(), load(root, customer_id)
    item = _draft(one, draft_id)
    text = for_terminal(text).strip() or item["text"]
    if len(text) > MAX_MESSAGE:
        raise CustomerError(f"Tin nhắn dài tối đa {MAX_MESSAGE} ký tự.")
    done = due(one, today)
    if next_:
        one["next"] = customers.next_date(next_, next_what, today)
    elif done:
        one["next"] = None
    one["drafts"].remove(item)
    customers.log(one, today.isoformat(), WE, item["channel"], text)
    save(root, one)
    return f"Đã ghi là chủ vừa gửi tin nhắn cho {one_line(one['name'])}." + (" Hẹn cũ đã xong. Hãy hỏi chủ có muốn hẹn lần sau không." if done and not next_ else "") + "\n"


def drop(root: Path, customer_id: object, draft_id: object) -> str:
    one = load(root, customer_id)
    one["drafts"].remove(_draft(one, draft_id))
    save(root, one)
    return "Đã bỏ tin nhắn. Khách chưa nhận được gì.\n"
