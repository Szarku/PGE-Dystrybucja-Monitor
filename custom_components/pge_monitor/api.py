import asyncio
import random
from email.utils import parsedate_to_datetime
from datetime import timezone
import aiohttp
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json

FALCON = "https://falcon.gkpge.pl/public"
OUTAGES = "https://power-outage.gkpge.pl/api/power-outage"
TZ = ZoneInfo("Europe/Warsaw")

class API:
    def __init__(self, session, limiter=None):
        self.session = session
        self.limiter = limiter or asyncio.Semaphore(2)

    async def get(self, url, params):
        for attempt in range(3):
            delay = None
            try:
                async with self.limiter:
                    async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10), headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"}) as response:
                        if response.status in (429, 502, 503, 504):
                            header = response.headers.get("Retry-After")
                            if header:
                                try:
                                    delay = max(0, float(header))
                                except ValueError:
                                    try:
                                        delay = max(0, (parsedate_to_datetime(header) - datetime.now(timezone.utc)).total_seconds())
                                    except (ValueError, TypeError, OverflowError):
                                        pass
                        response.raise_for_status()
                        return await response.json(content_type=None)
            except (aiohttp.ClientConnectionError, asyncio.TimeoutError, aiohttp.ClientResponseError) as exc:
                if isinstance(exc, aiohttp.ClientResponseError) and exc.status not in (429, 502, 503, 504):
                    raise
                if attempt == 2 or (delay is not None and delay > 10):
                    raise
                await asyncio.sleep(max(delay or 0, 2 ** attempt + random.uniform(0, .5)))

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
            batch = result if isinstance(result, list) else result.get("items", result.get("content")) if isinstance(result, dict) else None
            if not isinstance(batch, list):
                raise ValueError("Invalid outage response")
            rows.extend(batch)
            if isinstance(result, dict) and ("totalPages" in result or "last" in result):
                if result.get("last") is True or ("totalPages" in result and page + 1 >= result["totalPages"]):
                    return rows
                if not batch:
                    raise ValueError("Incomplete pagination")
            elif len(batch) < 500:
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
