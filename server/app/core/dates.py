from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

IST_TIMEZONE = ZoneInfo("Asia/Kolkata")


def current_ist_date() -> date:
    return datetime.now(IST_TIMEZONE).date()
