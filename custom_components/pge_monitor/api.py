import aiohttp
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json

FALCON = "https://falcon.gkpge.pl/public"
OUTAGES = "https://power-outage.gkpge.pl/api/power-outage"
TZ = ZoneInfo("Europe/Warsaw")

class API:
    def __init__(self, session):
        self.session = session

    async def get(self, url, params):
        async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=25), headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"}) as response:
            response.raise_for_status()
            return await response.json(content_type=None)

    async def cities(self, name):
        result = await self.get(FALCON + "/teryt-city", {"cityName": name})
        if not isinstance(result, list):
            raise ValueError("Invalid city response")
        return result

    async def streets(self, city, name):
        result = await self.get(FALCON + "/street", {"citySym": city, "name": name})
        if not isinstance(result, list):
            raise ValueError("Invalid street response")
        return result

    async def outages(self, city, street):
        rows = []
        for page in range(100):
            params = {"type": "teryt", "citySym": city, "page": page, "size": 500}
            if street:
                params["streetSym"] = street
            result = await self.get(OUTAGES, params)
            batch = result if isinstance(result, list) else result.get("items", result.get("content"))
            if not isinstance(batch, list):
                raise ValueError("Invalid outage response")
            rows.extend(batch)
            if len(batch) < 500 or (isinstance(result, dict) and (result.get("last") is True or page + 1 >= result.get("totalPages", 101))):
                return rows
        raise ValueError("Pagination limit exceeded")

def date(value):
    if not value:
        return None
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=TZ)

def normalize(rows):
    result = {}
    for row in rows:
        if row.get("revoked") or row.get("deleted"):
            continue
        kind = str(row.get("type"))
        if kind not in ("1", "2"):
            raise ValueError(f"Unknown outage type: {kind}")
        start, end = date(row.get("startAt")), date(row.get("stopAt"))
        uid = str(row.get("id") or row.get("uuid") or hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest())
        result[uid] = dict(uid=uid, kind="failure" if kind == "1" else "planned", start=start, end=end, description=str(row.get("description") or ""), location=", ".join(str(row[k]) for k in ("cityName", "streetName") if row.get(k)))
    return list(result.values())
