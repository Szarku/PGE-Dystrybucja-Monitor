import asyncio
import random
from email.utils import parsedate_to_datetime
from datetime import timezone
import aiohttp
from datetime import datetime
from .time_utils import parse_date, utc, TZ
import hashlib
import json

FALCON = "https://falcon.gkpge.pl/public"
OUTAGES = "https://power-outage.gkpge.pl/api/power-outage"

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
        if not isinstance(result, list) or any(not isinstance(row, dict) for row in result):
            raise ValueError("Invalid city response")
        return result

    async def streets(self, city, name):
        result = await self.get(FALCON + "/street", {"citySym": city, "name": name})
        if not isinstance(result, list) or any(not isinstance(row, dict) for row in result):
            raise ValueError("Invalid street response")
        return result

    async def outages(self, city, street):
        rows = []
        totals = {}
        seen_rows = set()
        seen_ids = set()
        page_size = None
        had_last = False
        for page in range(100):
            params = {"type": "teryt", "citySym": city, "page": page, "size": 500}
            if street:
                params["streetSym"] = street
            result = await self.get(OUTAGES, params)
            batch = result if isinstance(result, list) else result.get("items", result.get("content")) if isinstance(result, dict) else None
            if not isinstance(batch, list) or any(not isinstance(r, dict) for r in batch):
                raise ValueError("Invalid outage response")
            meta = result if isinstance(result, dict) else {}
            if "items" in meta and "content" in meta and meta["items"] != meta["content"]:
                raise ValueError("Conflicting page content")
            for key in ("totalPages", "totalElements"):
                if key in meta:
                    value = meta[key]
                    if type(value) is not int or value < 0 or (key in totals and totals[key] != value):
                        raise ValueError("Inconsistent pagination totals")
                    totals[key] = value
                elif key in totals:
                    raise ValueError("Missing pagination metadata")
            for key, expected in (("number", page), ("numberOfElements", len(batch))):
                if key in meta and (type(meta[key]) is not int or meta[key] != expected):
                    raise ValueError("Invalid page metadata")
            if "last" in meta and type(meta["last"]) is not bool:
                raise ValueError("Invalid last flag")
            if had_last and "last" not in meta and not totals:
                raise ValueError("Missing last flag")
            had_last = had_last or "last" in meta
            if "size" in meta and (type(meta["size"]) is not int or meta["size"] <= 0 or len(batch) > meta["size"]):
                raise ValueError("Invalid page size")
            if "size" in meta:
                if page_size is not None and meta["size"] != page_size:
                    raise ValueError("Inconsistent page size")
                page_size = meta["size"]
            elif page_size is not None and not totals and "last" not in meta:
                raise ValueError("Missing page size")
            for key, expected in (("first", page == 0), ("empty", not batch)):
                if key in meta and (type(meta[key]) is not bool or meta[key] != expected):
                    raise ValueError("Invalid page flag")
            if len(batch) > 500:
                raise ValueError("Oversized page")
            # Detect shifted/repeated rows across pages even if their order differs.
            row_tokens = {hashlib.sha256(json.dumps(r, sort_keys=True).encode()).digest() for r in batch}
            identifiers = {str(r.get("id") or r.get("uuid")) for r in batch if r.get("id") or r.get("uuid")}
            if seen_rows & row_tokens or seen_ids & identifiers:
                raise ValueError("Overlapping pages")
            seen_rows.update(row_tokens)
            seen_ids.update(identifiers)
            rows.extend(batch)
            pages = totals.get("totalPages")
            total = totals.get("totalElements")
            if pages is not None and total is not None and page_size is not None:
                expected_pages = (total + page_size - 1) // page_size
                if pages != expected_pages and not (total == 0 and pages == 1):
                    raise ValueError("Inconsistent page count")
            if pages is not None:
                if (pages == 0 and (page or batch)) or (pages > 0 and page >= pages):
                    raise ValueError("Unexpected page")
                done = page + 1 >= pages
                if "last" in meta and meta["last"] != done:
                    raise ValueError("Conflicting last flag")
            elif "last" in meta:
                done = meta["last"]
            elif total is not None:
                done = len(rows) == total
            else:
                done = len(batch) < (page_size or 500)
            if total is not None and (len(rows) > total or (done and len(rows) != total) or (not done and len(rows) >= total)):
                raise ValueError("Incomplete pagination total")
            if done:
                if page and not batch and (pages is not None or "last" in meta or total is not None):
                    raise ValueError("Unexpected empty final page")
                return rows
            if not batch:
                raise ValueError("Incomplete pagination")
        raise ValueError("Pagination limit exceeded")

    async def validate_address(self, city, street):
        """Use exactly the same validation as the coordinator; empty is valid."""
        async with asyncio.timeout(60):
            normalize(await self.outages(city, street))


def date(value):
    return parse_date(value)

def _flag(value):
    """Accept explicit boolean encodings, never treat the text 'false' as true."""
    if value is None or value is False or type(value) is int and value == 0:
        return False
    if value is True or type(value) is int and value == 1:
        return True
    if isinstance(value, str):
        if value.lower() in ("false", "0"):
            return False
        if value.lower() in ("true", "1"):
            return True
    raise ValueError("Invalid outage flag")


def normalize(rows):
    if not isinstance(rows, list):
        raise ValueError("Invalid outage list")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid outage row")
        revoked, deleted = _flag(row.get("revoked")), _flag(row.get("deleted"))
        if revoked or deleted:
            continue
        kind = str(row.get("type"))
        if kind not in ("1", "2"):
            raise ValueError(f"Unknown outage type: {kind}")
        start, end = date(row.get("startAt")), date(row.get("stopAt"))
        if start is not None and end is not None and utc(end) < utc(start):
            raise ValueError("Outage end before start")
        identifier = row.get("id") or row.get("uuid")
        if identifier is not None and type(identifier) not in (str, int):
            raise ValueError("Invalid outage identifier")
        uid = str(identifier or hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest())
        item = dict(uid=uid, kind="failure" if kind == "1" else "planned", start=start, end=end, description=str(row.get("description") or ""), location=", ".join(str(row[k]) for k in ("cityName", "streetName") if row.get(k)))
        if uid in result and result[uid] != item:
            raise ValueError("Conflicting outage identifier")
        result[uid] = item
    return list(result.values())
