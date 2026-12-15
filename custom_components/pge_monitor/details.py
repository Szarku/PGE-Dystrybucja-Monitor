"""Outage status and additional details, independent of Home Assistant."""

from .text_utils import clean_description
from .time_utils import utc, seconds_between


def classify(rows, now):
    """Use a single definition of active and scheduled reports for all entities."""
    now = utc(now)
    active = [r for r in rows if (r["start"] is None or utc(r["start"]) <= now)
              and (r["end"] is None or utc(r["end"]) > now)]
    failures = [r for r in active if r["kind"] == "failure"]
    planned = sorted((r for r in rows if r["kind"] == "planned"
                      and (r["end"] is None or utc(r["end"]) > now)),
                     key=lambda r: (r["start"] is None, utc(r["start"]) if r["start"] else now, r["uid"]))
    planned_active = [r for r in planned if r["start"] is None or utc(r["start"]) <= now]
    upcoming = [r for r in planned if r["start"] is not None and utc(r["start"]) > now]
    # Prefer the currently active planned outage for end and duration. If several
    # overlap, select the earliest known start, then UID as a stable tie breaker.
    selected = (planned_active or upcoming or [None])[0]
    nxt = upcoming[0] if upcoming else None
    restoration = (max((r["end"] for r in active), key=utc)
                   if active and all(r["end"] is not None for r in active) else None)
    return active, failures, planned, planned_active, upcoming, selected, nxt, restoration


def snapshot(rows, now, updated=None):
    active, failures, planned, planned_active, upcoming, selected, nxt, restoration = classify(rows, now)
    return {
        "status": "failure" if failures else "planned_active" if planned_active else "planned" if upcoming else "clear",
        "failure": bool(failures), "planned": bool(planned), "outage": bool(active),
        "failure_count": len(failures), "planned_count": len(planned),
        "next_start": nxt["start"] if nxt else None,
        "next_end": selected["end"] if selected else None,
        "hours": round(seconds_between(nxt["start"], now) / 3600, 2) if nxt else None,
        "restoration": restoration, "updated": updated,
    }


def details(rows, now):
    _, failures, planned, _, _, selected, _, restoration = classify(rows, now)
    duration = (seconds_between(selected["end"], selected["start"]) / 3600
                if selected and selected["start"] and selected["end"]
                and utc(selected["end"]) > utc(selected["start"]) else None)
    areas = list(dict.fromkeys(area for r in planned + failures
                               if (area := ((r.get("location") or "").strip() or clean_description(r.get("description"))))))
    def serialize(items):
        return [{**r, "start": r["start"].isoformat() if r["start"] else None,
                 "end": r["end"].isoformat() if r["end"] else None} for r in items]
    return {"planned_duration": round(duration, 2) if duration is not None else None,
            "restoration_hours": round(max(0, seconds_between(restoration, now)/3600), 2) if restoration else None,
            "planned_list": len(planned), "failure_list": len(failures), "affected_area": len(areas),
            "planned_events": serialize(planned), "failure_events": serialize(failures), "areas": areas}
