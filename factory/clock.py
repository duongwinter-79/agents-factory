from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

# Asia/Saigon is UTC+7 year-round. Fixed offset avoids a tzdata dependency.
OWNER_TZ = timezone(timedelta(hours=7), name="Asia/Saigon")


def now() -> datetime:
    return datetime.now(OWNER_TZ)


def today_iso(moment: datetime | None = None) -> str:
    current = moment or now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=OWNER_TZ)
    return current.astimezone(OWNER_TZ).date().isoformat()


def parse_time(value: object) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(value or ""))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=OWNER_TZ)


def report_day(day: str | None = None) -> str:
    """Today, or the given day. It becomes a file name, so anything that is not a plain date is refused."""
    if day is None:
        return today_iso()
    try:
        plain = date.fromisoformat(day).isoformat() == day
    except (TypeError, ValueError):
        plain = False
    if not plain:
        raise ValueError("Ngày phải có dạng NĂM-THÁNG-NGÀY, ví dụ 2026-12-28.")
    return day


def isoformat(moment: datetime | None = None) -> str:
    current = moment or now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=OWNER_TZ)
    return current.astimezone(OWNER_TZ).isoformat(timespec="seconds")
