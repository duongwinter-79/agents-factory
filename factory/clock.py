from __future__ import annotations

from datetime import datetime, timedelta, timezone

# Asia/Saigon is UTC+7 year-round. Fixed offset avoids a tzdata dependency.
OWNER_TZ = timezone(timedelta(hours=7), name="Asia/Saigon")


def now() -> datetime:
    return datetime.now(OWNER_TZ)


def today_iso(moment: datetime | None = None) -> str:
    current = moment or now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=OWNER_TZ)
    return current.astimezone(OWNER_TZ).date().isoformat()


def isoformat(moment: datetime | None = None) -> str:
    current = moment or now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=OWNER_TZ)
    return current.astimezone(OWNER_TZ).isoformat(timespec="seconds")
