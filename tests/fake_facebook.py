"""Stands in for Meta's Graph API, for tests and for trying Sổ việc without a real Page.

Run it with a new folder to open Sổ việc on a pretend Page: python tests/fake_facebook.py <folder>
"""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = {"id": "100", "name": "Tiệm Hoa Thử"}
KEY = "page-key"


def stamp(seconds: float = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%S+0000")


class FakeFacebook:
    def __init__(self) -> None:
        self.talks: dict[str, list[dict]] = {}
        self.posts = [{"id": "100_1", "message": "Hoa hồng mới về hôm nay", "comments": []}]
        self.pages = [{**PAGE, "access_token": KEY}]
        self.asked: list[tuple[str, str, dict, str]] = []  # method, path, what was given, the header with the key
        self.fail: dict[str, tuple[int, dict]] = {}  # part of a path: (HTTP code, error)
        self.after: dict[str, object] = {}  # part of a path: something that happens just before the answer
        self.count = 0
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args) -> None:
                pass

            def _answer(self, method: str, given: dict) -> None:
                path = urllib.parse.unquote(self.path.partition("?")[0]).removeprefix("/v/")
                key = self.headers.get("Authorization") or ""
                owner.asked.append((method, path, given, key))
                code, body = owner.answer(method, path, given, key.removeprefix("Bearer "))
                if code == 0:  # the line drops after Facebook has the request
                    self.close_connection = True
                    return
                data = json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self) -> None:
                self._answer("GET", dict(urllib.parse.parse_qsl(self.path.partition("?")[2])))

            def do_POST(self) -> None:
                self._answer("POST", json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}"))

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.server.server_port}/v"
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def _id(self) -> str:
        self.count += 1
        return f"m{self.count}"

    # --- what people do on Facebook ---

    def write(self, person: str, text: str, seconds: float = 0, by_page: bool = False) -> str:
        """A message in the conversation with this person."""
        one = {"id": self._id(), "message": text, "created_time": stamp(seconds), "from": PAGE if by_page else {"id": f"p-{person}", "name": person}}
        self.talks.setdefault(f"t-{person}", []).insert(0, one)
        return one["id"]

    def comment(self, person: str, text: str, seconds: float = 0) -> dict:
        one = {"id": f"c{self._id()}", "message": text, "created_time": stamp(seconds), "from": {"id": f"p-{person}", "name": person}, "comments": []}
        self.posts[0]["comments"].insert(0, one)
        return one

    def sent(self) -> list[tuple[str, dict]]:
        return [(path, given) for method, path, given, _key in self.asked if method == "POST"]

    # --- what Facebook answers ---

    def _comment(self, comment_id: str) -> dict | None:
        return next((one for post in self.posts for top in post["comments"] for one in [top, *top["comments"]] if one["id"] == comment_id), None)

    @staticmethod
    def _shape(one: dict) -> dict:
        return {**one, "comments": {"data": [FakeFacebook._shape(two) for two in one["comments"]]}} if "comments" in one else one

    def answer(self, method: str, path: str, given: dict, key: str) -> tuple[int, dict]:
        for part, run in list(self.after.items()):
            if part in path:
                del self.after[part]
                run()
        if key not in {KEY, "user-key", "long-key", "page-key-2"} and path != "oauth/access_token":
            return 400, {"error": {"message": "Invalid OAuth access token.", "code": 190}}
        failure = next(((code, error) for part, (code, error) in self.fail.items() if part in path), None)
        if failure and failure[0] != 0:
            return failure[0], {"error": failure[1]}
        if path == "oauth/access_token":
            return 200, {"access_token": "long-key", "expires_in": 5183944}
        if path == "me/accounts":
            if key == KEY:
                return 400, {"error": {"message": "(#100) Tried accessing nonexisting field (accounts) on node type (Page)", "code": 100}}
            return 200, {"data": self.pages}
        if path == "me/permissions":
            return 200, {"data": [{"permission": one, "status": "granted"} for one in ("pages_show_list", "pages_messaging", "pages_read_engagement")]}
        if path == "me":
            return 200, PAGE
        if path == "100/conversations":
            found = sorted(self.talks.items(), key=lambda one: one[1][0]["created_time"], reverse=True)
            return 200, {"data": [{"id": name, "updated_time": all_[0]["created_time"], "messages": {"data": all_[:20]}} for name, all_ in found]}
        if path == "100/feed" and method == "GET":
            return 200, {"data": [self._shape(one) for one in self.posts]}
        if path in self.talks:
            return 200, {"id": path, "messages": {"data": self.talks[path][:5]}}
        if method == "GET" and (one := self._comment(path)):
            return 200, self._shape(one)
        if path == "100/messages":
            person = given["recipient"]["id"].removeprefix("p-")
            done = {"recipient_id": given["recipient"]["id"], "message_id": self.write(person, given["message"]["text"], by_page=True)}
        elif path == "100/feed":
            self.posts.insert(0, {"id": f"100_{len(self.posts) + 1}", "message": given["message"], "comments": []})
            done = {"id": self.posts[0]["id"]}
        elif path.endswith("/comments") and (one := self._comment(path.removesuffix("/comments"))):
            one["comments"].append({"id": f"c{self._id()}", "message": given["message"], "created_time": stamp(), "from": PAGE, "comments": []})
            done = {"id": one["comments"][-1]["id"]}
        else:
            return 400, {"error": {"message": "Unsupported request", "code": 100}}
        return (0, {}) if failure else (200, done)


def _trial(folder: Path) -> None:
    """Opens Sổ việc in this window. Close it with Ctrl+C."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from factory import dashboard, meta
    from factory.init import ensure_local_skeleton

    facebook = FakeFacebook()
    meta.API = facebook.address
    # The real box would open on the screen of whoever runs this. Here the page's own popup is the only question.
    dashboard.dialogs.confirm_box = lambda title, _text: print(f"Hộp Windows (đóng vai): {title}: Có", flush=True) or True
    ensure_local_skeleton(folder)
    server = dashboard.Server(folder, 0)
    (folder / dashboard.SERVER_FILE).write_text(json.dumps({"port": server.server_port}), encoding="utf-8")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(server.address(), flush=True)
    print("Khóa để kết nối: user-key. Gõ “tên: lời nhắn” để đóng vai khách, thêm dấu # ở đầu để bình luận.", flush=True)
    for line in sys.stdin:
        person, _, text = line.strip().lstrip("#").partition(":")
        if text:
            (facebook.comment if line.startswith("#") else facebook.write)(person.strip(), text.strip())
            print("Đã nhắn.", flush=True)
    while True:
        time.sleep(1)


if __name__ == "__main__":
    _trial(Path(sys.argv[1]).resolve())
