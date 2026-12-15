"""Additional outage details, independent of Home Assistant."""

import re

def clean_description(text):
    return re.sub(r',\s*(?:,\s*)+', ', ', (text or '').strip())

def details(rows, now):
    planned = sorted((r for r in rows if r["kind"] == "planned" and (r["end"] is None or r["end"] > now)), key=lambda r: (r["start"] is None, r["start"] or now))
    failures = [r for r in rows if r["kind"] == "failure" and (r["start"] is None or r["start"] <= now) and (r["end"] is None or r["end"] > now)]
    upcoming = [r for r in planned if r["start"] and r["start"] > now]
    nxt = upcoming[0] if upcoming else None
    duration = (nxt["end"] - nxt["start"]).total_seconds()/3600 if nxt and nxt["end"] and nxt["end"] > nxt["start"] else None
    restoration = max((r["end"] for r in failures), default=None) if all(r["end"] for r in failures) else None
    areas = list(dict.fromkeys(area for r in planned + failures
                               if (area := ((r.get("location") or "").strip() or clean_description(r.get("description"))))))
    def serialize(items):
        return [{**r, "start": r["start"].isoformat() if r["start"] else None, "end": r["end"].isoformat() if r["end"] else None} for r in items]
    return {"planned_duration": round(duration, 2) if duration is not None else None,
            "restoration_hours": round(max(0, (restoration-now).total_seconds()/3600), 2) if restoration else None,
            "planned_list": len(planned), "failure_list": len(failures), "affected_area": len(areas),
            "planned_events": serialize(planned), "failure_events": serialize(failures), "areas": areas}
