"""Privacy-conscious diagnostic export: no addresses or outage descriptions."""
from datetime import datetime
from .const import VERSION

async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    health = {k: v.isoformat() if isinstance(v, datetime) else v
              for k, v in coordinator.health.snapshot().items()}
    rows = (coordinator.data or {}).get("rows", [])
    return {"version": VERSION, "health": health,
            "data_update_success": coordinator.last_update_success,
            "settings": {k: coordinator.settings[k] for k in ("interval", "planned", "failures", "calendar")},
            "row_counts": {kind: sum(r["kind"] == kind for r in rows) for kind in ("planned", "failure")},
            "history_count": len(coordinator.history)}
