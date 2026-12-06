"""One clock for the whole app. Default Asia/Kolkata so day boundaries (streaks, daily limits) match Indian users
even when the server runs in UTC. Override with the TZ env var, e.g. TZ=Europe/London."""
import os
from datetime import datetime, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
    _ZONE = ZoneInfo(os.getenv("TZ", "Asia/Kolkata"))
except Exception:                                  # tzdata missing on some windows installs
    _ZONE = timezone(timedelta(hours=5, minutes=30))


def now():
    """Naive local datetime in the app time zone (matches what is stored in SQLite)."""
    return datetime.now(_ZONE).replace(tzinfo=None, microsecond=0)


def today():
    return now().date()