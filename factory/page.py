"""The Facebook Page the owner connected: its name, how often to look at it, and its key."""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
from dataclasses import dataclass
from pathlib import Path

from factory import meta, vault
from factory.audit import append_event
from factory.clock import isoformat, now, parse_time
from factory.connectors import load_connectors
from factory.files import write_whole
from factory.meta import MetaError
from factory.paths import CONNECTORS, PAGE_FILE, PAGE_KEY_FILE

MINUTES = (0, 1, 5, 15)
USUAL_MINUTES = 15
LOCK = threading.Lock()
NEEDED = {
    "pages_show_list": "thấy Page của bạn",
    "pages_messaging": "đọc và trả lời tin nhắn",
    "pages_read_engagement": "đọc nội dung trên Page",
    "pages_read_user_content": "đọc bình luận của khách",
    "pages_manage_engagement": "trả lời bình luận",
    "pages_manage_posts": "đăng bài",
}


class PageError(ValueError):
    pass


@dataclass(frozen=True)
class Page:
    id: str
    name: str
    since: str  # nothing the customers wrote before this is answered
    key: str
    proof: str

    def get(self, path: str, **fields: object) -> dict:
        return meta.get(path, self.key, appsecret_proof=self.proof, **fields)

    def post(self, path: str, **fields: object) -> dict:
        return meta.post(path, self.key, appsecret_proof=self.proof, **fields)


def saved(root: Path) -> dict:
    """What is known about the Page, without its key. Empty when none is connected."""
    try:
        found = json.loads((root / PAGE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) and found.get("id") and found.get("since") else {}


def update(root: Path, **changes: object) -> None:
    with LOCK:
        known = saved(root)
        if known:
            write_whole(root / PAGE_FILE, json.dumps({**known, **changes}, ensure_ascii=False, indent=1) + "\n")


def load(root: Path) -> Page:
    known = saved(root)
    if not known:
        raise PageError("Chưa kết nối Page Facebook.")
    try:
        secret = json.loads(vault.load(root / PAGE_KEY_FILE))
        return Page(known["id"], known["name"], known["since"], secret["key"], secret["proof"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise PageError("Không mở được khóa của Page trên máy này. Hãy kết nối lại Page.") from exc


def for_draft(root: Path, draft: dict) -> Page | None:
    """The Page a draft really goes to. None means a practice draft, which never leaves this machine."""
    if not draft.get("page_id"):
        return None
    page = load(root)
    if page.id != draft["page_id"]:
        raise PageError("Bản này thuộc một Page khác, không phải Page đang kết nối.")
    return page


def _proof(key: str, secret: str) -> str:
    """Shows Meta that the app itself is asking. It is made once, so the app's secret is never kept."""
    return hmac.new(secret.encode(), key.encode(), hashlib.sha256).hexdigest() if secret else ""


def _pages(key: str, proof: str) -> list[dict] | None:
    """The Pages this key opens, or None when it is already the key of one Page."""
    try:
        return [one for one in meta.get("me/accounts", key, fields="id,name,access_token", limit=100, appsecret_proof=proof).get("data", []) if one.get("access_token")]
    except MetaError as exc:
        if exc.code == 100:
            return None
        raise


def _missing(key: str, proof: str) -> list[str]:
    try:
        found = meta.get("me/permissions", key, appsecret_proof=proof).get("data", [])
    except MetaError:  # only a helpful hint: reading and sending say it themselves when something is missing
        return []
    given = {one.get("permission") for one in found if one.get("status") == "granted"}
    return [f"{name}: {use}" for name, use in NEEDED.items() if name not in given] if given else []


def connect(root: Path, key: str, app_id: str = "", secret: str = "", page_id: str = "") -> dict:
    """Connects one Page, or gives the list to choose from. Nothing typed here is kept except that Page's own key."""
    if not key or any(one.isspace() for one in key):
        raise PageError("Hãy dán đủ khóa truy cập, không có khoảng trắng.")
    if bool(app_id) != bool(secret):
        raise PageError("Hãy điền cả App ID và App Secret, hoặc để trống cả hai.")
    pages = _pages(key, _proof(key, secret))
    missing: list[str] = []
    if pages is None:
        me = meta.get("me", key, fields="id,name", appsecret_proof=_proof(key, secret))
        pages = [{"id": me.get("id"), "name": me.get("name"), "access_token": key}]
    else:
        if app_id:  # a key straight from Meta's page lasts an hour or two; this one gives Page keys without an end date
            longer = meta.get("oauth/access_token", grant_type="fb_exchange_token", client_id=app_id, client_secret=secret, fb_exchange_token=key)
            key = str(longer.get("access_token") or key)
            pages = _pages(key, _proof(key, secret)) or []
        missing = _missing(key, _proof(key, secret))
    if not pages:
        raise PageError("Tài khoản này chưa cho ứng dụng dùng Page nào. Khi lấy khóa, hãy chọn đúng Page và đồng ý các quyền.")
    chosen = next((one for one in pages if one["id"] == page_id), None) if page_id else pages[0] if len(pages) == 1 else None
    if chosen is None:
        return {"pages": [{"id": one["id"], "name": str(one.get("name") or one["id"])} for one in pages]}
    if not chosen.get("id"):
        raise PageError("Khóa này không mở được Page nào.")
    same = saved(root).get("id") == chosen["id"]
    page = Page(str(chosen["id"]), str(chosen.get("name") or chosen["id"]), saved(root)["since"] if same else isoformat(), chosen["access_token"], _proof(chosen["access_token"], secret))
    vault.save(root / PAGE_KEY_FILE, json.dumps({"key": page.key, "proof": page.proof}).encode())
    keep = {"minutes": saved(root).get("minutes", USUAL_MINUTES)} if same else {"minutes": USUAL_MINUTES}
    with LOCK:
        write_whole(root / PAGE_FILE, json.dumps({"id": page.id, "name": page.name, "since": page.since, "missing": missing, "asked": now().isoformat(), **keep}, ensure_ascii=False, indent=1) + "\n")
    _note(root, "connected", page.name)
    append_event(root, {"kind": "page_connected", "result": "done", "title": page.name, "actor": "owner"})
    return {"message": f"Đã kết nối Page {page.name}."}


def _note(root: Path, status: str, name: str) -> None:
    folder = root / CONNECTORS
    folder.mkdir(parents=True, exist_ok=True)
    known = load_connectors(root).get("facebook") or {}
    agreed = known.get("human_agent_approved") is True and known.get("page") == name
    write_whole(folder / "facebook.json", json.dumps({"status": status, "network": "facebook", "page": name, "human_agent_approved": agreed}, ensure_ascii=False, indent=2) + "\n")


def disconnect(root: Path) -> None:
    name = str(saved(root).get("name") or "")
    (root / PAGE_KEY_FILE).unlink(missing_ok=True)
    with LOCK:
        (root / PAGE_FILE).unlink(missing_ok=True)
    _note(root, "not_connected", name)
    append_event(root, {"kind": "page_connected", "result": "removed", "title": name, "actor": "owner"})


def is_asked(known: dict) -> bool:
    """The owner pressed the button and that look has not happened yet."""
    asked, tried = parse_time(known.get("asked")), parse_time(known.get("tried"))
    return bool(asked) and (tried is None or asked > tried)


def set_minutes(root: Path, minutes: object) -> None:
    if isinstance(minutes, bool) or minutes not in MINUTES:
        raise PageError("Khoảng thời gian này không có trong danh sách.")
    if not saved(root):
        raise PageError("Chưa kết nối Page Facebook.")
    update(root, minutes=minutes)
    append_event(root, {"kind": "page_watch", "result": str(minutes), "actor": "owner"})
