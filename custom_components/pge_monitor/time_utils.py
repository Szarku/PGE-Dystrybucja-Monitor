"""Absolute-time arithmetic; keep original offsets in public report payloads."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Warsaw")

def utc(value):
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timezone required")
    return value.astimezone(timezone.utc)

def parse_date(value):
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValueError("Invalid date")
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None:
        # Preserve historical fold=0 interpretation for ambiguous autumn times.
        local = d.replace(tzinfo=TZ, fold=0)
        if utc(local).astimezone(TZ).replace(tzinfo=None) != d:
            raise ValueError("Nonexistent local time")
        d = local
    # Fixed offset preserves the old public representation and absolute instant.
    return d.replace(tzinfo=timezone(d.utcoffset()))

def seconds_between(end, start):
    return (utc(end) - utc(start)).total_seconds()

def instant(value):
    return utc(parse_date(value)) if value else None
