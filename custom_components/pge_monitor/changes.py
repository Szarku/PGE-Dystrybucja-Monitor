"""Compare successful PGE snapshots; no inference about actual power supply."""
from .text_utils import clean_description
from .time_utils import instant, utc, seconds_between


def comparable(row):
    """Ignore whitespace and order of simple semicolon-delimited street lists."""
    text = clean_description(row.get('description'))
    groups = []
    for group in text.split(';'):
        name, sep, streets = group.partition(':')
        if sep:
            groups.append((name.strip(), tuple(sorted(x.strip() for x in streets.split(',') if x.strip()))))
        else:
            groups.append((group.strip(), ()))
    return (row.get('kind'), instant(row.get('start')), instant(row.get('end')), tuple(sorted(groups)), (row.get('location') or '').strip())


def detect_changes(previous, current, now):
    """Return JSON-ready changes using persisted history records."""
    for uid in sorted(previous.keys() | current.keys()):
        old_record, new_record = previous.get(uid), current.get(uid)
        old = old_record['row'] if old_record and not old_record.get('removed_at') else None
        new = new_record['row'] if new_record and not new_record.get('removed_at') else None
        if old is None and new is None:
            continue
        if old is None:
            change = 'reappeared' if old_record else 'new'
        elif new is None:
            start = instant(old['start']) if old.get('start') else None
            change = 'withdrawn' if old['kind'] == 'planned' and start and start > utc(now) else 'removed'
        elif comparable(old) != comparable(new):
            change = 'rescheduled' if tuple(instant(old.get(k)) for k in ('start', 'end')) != tuple(instant(new.get(k)) for k in ('start', 'end')) else 'updated'
        else:
            continue
        yield {'change': change, 'uid': uid, 'kind': (new or old)['kind'], 'previous': old, 'current': new, 'observed_at': now.isoformat()}


def calendar_description(row):
    parts = [clean_description(row.get('description')), f"Numer zgłoszenia PGE: {row['uid']}"]
    if row.get('start') and row.get('end'):
        minutes = int(seconds_between(row['end'], row['start']) // 60)
        if minutes >= 0:
            parts.append(f"Czas według zgłoszenia (orientacyjny): {minutes // 60} godz. {minutes % 60} min")
    return '\n\n'.join(p for p in parts if p)
