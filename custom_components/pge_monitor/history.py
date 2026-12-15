"""Persist observed PGE reports, not measurements of power availability."""
from datetime import datetime, timedelta

RETENTION_DAYS = 90


def encode(row):
    return {**row, **{k: row[k].isoformat() if row.get(k) else None for k in ('start', 'end')}}


def decode(row):
    return {**row, **{k: datetime.fromisoformat(row[k]) if row.get(k) else None for k in ('start', 'end')}}


def reconcile(previous, rows, now):
    """Only call after a successful complete fetch. Never infer actual restoration."""
    stamp = now.isoformat()
    cutoff = now - timedelta(days=RETENTION_DAYS)
    result = {}
    for key, record in previous.items():
        if record.get('removed_at') and datetime.fromisoformat(record['removed_at']) < cutoff:
            continue
        result[key] = dict(record)
    current = set()
    for row in rows:
        key = row['uid']
        current.add(key)
        old = result.get(key, {})
        active = bool(row.get('start') and row['start'] <= now and (not row.get('end') or row['end'] > now))
        result[key] = {'row': encode(row), 'last_seen': stamp,
                       'observed_active': active or (old.get('observed_active', False) and old.get('row', {}).get('start') == encode(row)['start']),
                       'removed_at': None}
    for key in result.keys() - current:
        if not result[key].get('removed_at'):
            result[key]['removed_at'] = stamp
    return result


def archived_rows(records, now):
    """Calendar entries for reports seen in progress and subsequently removed."""
    cutoff = now - timedelta(days=RETENTION_DAYS)
    for record in records.values():
        if not record.get('removed_at') or not record.get('observed_active'):
            continue
        removed = datetime.fromisoformat(record['removed_at'])
        if removed < cutoff:
            continue
        row = decode(record['row'])
        if not row['start']:
            continue
        # No claim of actual restoration: use reported end or first absence,
        # whichever is earlier. Both are explicitly described as estimates.
        end = min(row['end'], removed) if row['end'] else removed
        if end <= row['start']:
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
