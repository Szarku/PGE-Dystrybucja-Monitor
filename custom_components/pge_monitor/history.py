"""Persist observed PGE reports, not measurements of power availability."""
from datetime import timedelta
from .time_utils import parse_date, instant, utc

RETENTION_DAYS = 90


def encode(row):
    return {**row, **{k: row[k].isoformat() if row.get(k) else None for k in ('start', 'end')}}


def decode(row):
    return {**row, **{k: parse_date(row[k]) if row.get(k) else None for k in ('start', 'end')}}


def reconcile(previous, rows, now):
    """Only call after a successful complete fetch. Never infer actual restoration."""
    stamp = now.isoformat()
    cutoff = utc(now) - timedelta(days=RETENTION_DAYS)
    result = {}
    for key, record in previous.items():
        if record.get('removed_at') and instant(record['removed_at']) < cutoff:
            continue
        result[key] = dict(record)
    current = set()
    for row in rows:
        key = row['uid']
        current.add(key)
        old = result.get(key, {})
        active = bool(row.get('start') and utc(row['start']) <= utc(now) and (not row.get('end') or utc(row['end']) > utc(now)))
        result[key] = {'row': encode(row), 'last_seen': stamp,
                       'observed_active': active or (old.get('observed_active', False) and instant(old.get('row', {}).get('start')) == instant(encode(row)['start'])),
                       'removed_at': None}
    for key in result.keys() - current:
        if not result[key].get('removed_at'):
            result[key]['removed_at'] = stamp
    return result


def archived_rows(records, now):
    """Calendar entries for reports seen in progress and subsequently removed."""
    cutoff = utc(now) - timedelta(days=RETENTION_DAYS)
    for record in records.values():
        if not record.get('removed_at') or not record.get('observed_active'):
            continue
        removed = parse_date(record['removed_at'])
        if utc(removed) < cutoff:
            continue
        row = decode(record['row'])
        if not row['start']:
            continue
        # No claim of actual restoration: use reported end or first absence,
        # whichever is earlier. Both are explicitly described as estimates.
        end = min(row['end'], removed, key=utc) if row['end'] else removed
        if utc(end) <= utc(row['start']):
            continue
        yield {**row, 'end': end, 'archived': True,
               'description': (row['description'] + '\n\nArchiwum zgłoszenia PGE. '
                               'Zniknięcie z API: ' + removed.isoformat() +
                               '. Koniec wydarzenia jest orientacyjny; nie potwierdza przywrócenia zasilania.')}


def history_counts(records, now):
    """Separate current API records, removed records and calendar archive entries."""
    present = sum(not record.get('removed_at') for record in records.values())
    removed = len(records) - present
    archived = sum(1 for _ in archived_rows(records, now))
    return {"present": present, "removed": removed, "archived": archived,
            "removed_not_archived": removed - archived}


CHECKPOINT_SECONDS = 3600

def validate_history(raw):
    """Return valid v1 records and count rejected records; never change keys."""
    if raw is None:
        return {}, 0
    if not isinstance(raw, dict):
        return {}, 1
    valid = {}
    for key, record in raw.items():
        try:
            if not isinstance(key, str) or not key or not isinstance(record, dict):
                raise ValueError("Invalid record")
            row = record['row']
            if not isinstance(row, dict) or row.get('uid') != key or row.get('kind') not in ('failure', 'planned'):
                raise ValueError("Invalid row")
            if any(k not in row for k in ('start', 'end', 'description', 'location')) or any(not isinstance(row[k], str) for k in ('description', 'location')):
                raise ValueError("Invalid row fields")
            if any(row[k] is not None and (not isinstance(row[k], str) or not row[k]) for k in ('start', 'end')):
                raise ValueError("Invalid row date")
            decoded = decode(row)
            if decoded['start'] and decoded['end'] and utc(decoded['end']) < utc(decoded['start']):
                raise ValueError("Invalid row interval")
            if instant(record['last_seen']) is None or type(record['observed_active']) is not bool or 'removed_at' not in record:
                raise ValueError("Invalid record metadata")
            if record['removed_at'] is not None and instant(record['removed_at']) is None:
                raise ValueError("Invalid removal date")
        except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
            continue
        valid[key] = record
    return valid, len(raw) - len(valid)

def needs_save(saved, current):
    if saved.keys() != current.keys():
        return True
    for key, record in current.items():
        old = saved[key]
        if {k:v for k,v in old.items() if k != 'last_seen'} != {k:v for k,v in record.items() if k != 'last_seen'}:
            return True
        if (instant(record['last_seen']) - instant(old['last_seen'])).total_seconds() >= CHECKPOINT_SECONDS:
            return True
    return False
