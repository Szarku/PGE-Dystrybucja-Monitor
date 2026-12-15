"""Privacy-conscious diagnostic export: no addresses or outage descriptions."""
from datetime import datetime
from .const import VERSION
from .history import history_counts
from homeassistant.util.dt import utcnow

async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    health = {k: v.isoformat() if isinstance(v, datetime) else v
              for k, v in coordinator.health.snapshot().items()}
    rows = (coordinator.data or {}).get("rows", [])
    return {"version": VERSION, "health": health,
            "data_update_success": coordinator.last_update_success,
            "settings": {k: coordinator.settings[k] for k in ("interval", "planned", "failures", "calendar")},
            "row_counts": {kind: sum(r["kind"] == kind for r in rows) for kind in ("planned", "failure")},
            "history_count": len(coordinator.history),
            "history_invalid_records": coordinator.history_invalid_records,
            "history_counts": history_counts(coordinator.history, utcnow()),
            "history_last_saved": (coordinator.history_last_saved.isoformat()
                                   if coordinator.history_last_saved else None),
            "history_last_saved_scope": "since_entry_setup"}
