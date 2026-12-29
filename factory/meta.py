"""Talks to Meta's Graph API. The Page's key travels in a header, so it never appears in an address, an error or a log."""

from __future__ import annotations

import http.client
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

from factory.labels import keep_detail

API = "https://graph.facebook.com/v27.0"
SECONDS = 20
MAX_ANSWER = 10_000_000
LATE = {2018278, 2534022}
BUSY = {4, 17, 32, 368, 613}
DENIED = {3, 10, 200, 230, 283, 294, 298}


class MetaError(ValueError):
    """``refused`` is True only when Meta certainly did nothing, so trying again cannot send twice."""

    def __init__(self, text: str, *, refused: bool, code: int = 0) -> None:
        super().__init__(text)
        self.refused, self.code = refused, code


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_more):  # would hand the key to another address
        return None


OPENER = urllib.request.build_opener(_NoRedirect)


def _explain(error: dict) -> tuple[str, int]:
    code, sub = error.get("code"), error.get("error_subcode")
    code = code if isinstance(code, int) else 0
    words = " ".join(str(error.get("message") or "").split())[:400]
    # Meta answers in English and may repeat a key. The owner sees only the rights it names.
    keep_detail(f"Meta {code}/{sub}: {re.sub(r'[A-Za-z0-9_-]{25,}', '…', words)}")
    rights = ", ".join(dict.fromkeys(re.findall(r"\b(?:pages|business|ads)_[a-z_]+\b", words)))
    if code == 190:
        return "Khóa của Page đã hết hạn hoặc bị thu hồi. Hãy kết nối lại Page.", code
    if sub in LATE:
        return "Đã quá thời hạn Meta cho phép trả lời khách này.", code
    if code in DENIED or sub == 2018028:
        return f"Meta chưa cho ứng dụng làm việc này. Có thể ứng dụng còn thiếu quyền hoặc cần được Meta xét duyệt (App Review).{f' Quyền liên quan: {rights}.' if rights else ''} Mã lỗi {code}.", code
    if code in BUSY or 80000 <= code < 80100:
        return "Meta đang tạm giới hạn ứng dụng vì có quá nhiều yêu cầu. Hãy đợi một lúc rồi thử lại.", code
    return f"Meta không làm được yêu cầu này. Mã lỗi {code}.", code


def _ask(request: urllib.request.Request) -> dict:
    try:
        with OPENER.open(request, timeout=SECONDS) as answer:
            found = json.loads(answer.read(MAX_ANSWER))
    except urllib.error.HTTPError as exc:
        try:
            error = json.loads(exc.read(MAX_ANSWER))["error"]
            text, code = _explain(error)
            unsure = exc.code >= 500 or code in {1, 2} or error.get("is_transient") is True
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            text, code, unsure = f"Meta không trả lời đúng cách (HTTP {exc.code}).", 0, True
        raise MetaError(text, refused=not unsure, code=code) from None
    except urllib.error.URLError as exc:
        never_left = isinstance(exc.reason, (socket.gaierror, ConnectionRefusedError))
        raise MetaError("Không kết nối được với Facebook. Hãy kiểm tra mạng.", refused=never_left) from None
    except (OSError, http.client.HTTPException, ValueError):
        raise MetaError("Facebook không trả lời, nên chưa rõ yêu cầu đã được thực hiện hay chưa.", refused=False) from None
    if not isinstance(found, dict):
        raise MetaError("Facebook trả lời theo cách Trợ lý không hiểu.", refused=False)
    return found


def _headers(key: str) -> dict:
    return {"Authorization": f"Bearer {key}"} if key else {}


def get(path: str, key: str = "", **fields: object) -> dict:
    asked = urllib.parse.urlencode({name: value for name, value in fields.items() if value not in ("", None)})
    return _ask(urllib.request.Request(f"{API}/{urllib.parse.quote(path)}?{asked}", headers=_headers(key)))


def post(path: str, key: str, **fields: object) -> dict:
    body = json.dumps({name: value for name, value in fields.items() if value not in ("", None)}).encode("utf-8")
    return _ask(urllib.request.Request(f"{API}/{urllib.parse.quote(path)}", data=body, headers={**_headers(key), "Content-Type": "application/json"}))
