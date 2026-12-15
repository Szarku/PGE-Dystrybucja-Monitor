"""Pure regression cases for v0.2.1, independent of HA and live PGE."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import unittest
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo
from pge_test_loader import load

api = load('api')
details = load('details')
history = load('history')
changes = load('changes')
time_utils = load('time_utils')
text_utils = load('text_utils')
UTC = timezone.utc
WARSAW = ZoneInfo('Europe/Warsaw')


def report(start, end, uid='42', kind='planned'):
    return {'uid': uid, 'kind': kind, 'start': start, 'end': end,
            'description': 'A: ul. X, , ul. Y', 'location': ''}


class TestTime(unittest.TestCase):
    def test_spring_duration(self):
        row = api.normalize([{'id': 42, 'type': 2, 'startAt': '2026-03-29T01:00:00', 'stopAt': '2026-03-29T04:00:00'}])[0]
        now = datetime(2026, 3, 28, 22, tzinfo=UTC)
        self.assertEqual(details.details([row], now)['planned_duration'], 2)
        self.assertIn('2 godz. 0 min', changes.calendar_description(row))
        self.assertEqual(row['start'].isoformat(), '2026-03-29T01:00:00+01:00')
        self.assertEqual(row['end'].isoformat(), '2026-03-29T04:00:00+02:00')

    def test_autumn_duration(self):
        row = report(datetime(2026, 10, 25, 1, tzinfo=WARSAW), datetime(2026, 10, 25, 4, tzinfo=WARSAW))
        now = datetime(2026, 10, 24, 21, tzinfo=UTC)
        self.assertEqual(details.details([row], now)['planned_duration'], 4)
        self.assertIn('4 godz. 0 min', changes.calendar_description(row))

    def test_repeated_hour_comparison_and_countdown(self):
        start = datetime(2026, 10, 25, 2, 15, tzinfo=WARSAW, fold=0)
        end = datetime(2026, 10, 25, 2, 15, tzinfo=WARSAW, fold=1)
        row = report(start, end)
        now = datetime(2026, 10, 25, 2, 0, tzinfo=WARSAW, fold=1)
        self.assertEqual(details.snapshot([row], now)['status'], 'planned_active')
        self.assertEqual(details.details([row], now)['restoration_hours'], .25)
        self.assertEqual(details.details([row], now)['planned_duration'], 1)
        self.assertEqual(details.snapshot([row], end)['status'], 'clear')
        self.assertIn('1 godz. 0 min', changes.calendar_description(row))

    def test_countdown_across_spring_gap(self):
        now = datetime(2026, 3, 29, 1, 45, tzinfo=WARSAW)
        row = report(datetime(2026, 3, 29, 3, 15, tzinfo=WARSAW), datetime(2026, 3, 29, 4, tzinfo=WARSAW))
        self.assertEqual(details.snapshot([row], now)['hours'], .5)

    def test_ambiguous_naive_preserves_earlier_fold(self):
        naive = api.date('2026-10-25T02:30:00')
        explicit = api.date('2026-10-25T02:30:00+01:00')
        self.assertEqual(naive.isoformat(), '2026-10-25T02:30:00+02:00')
        self.assertEqual(time_utils.seconds_between(explicit, naive), 3600)

    def test_nonexistent_naive_time_rejected(self):
        with self.assertRaises(ValueError):
            api.date('2026-03-29T02:30:00')

    def test_equivalent_offsets_no_false_reschedule(self):
        now = datetime(2026, 10, 25, 0, tzinfo=UTC)
        row = report(api.date('2026-10-25T02:30:00+02:00'), api.date('2026-10-25T03:30:00+01:00'))
        old = history.reconcile({}, [row], now)
        new = history.reconcile(old, [{**row, 'start': time_utils.utc(row['start']), 'end': time_utils.utc(row['end'])}], now)
        self.assertEqual(list(changes.detect_changes(old, new, now)), [])

    def test_archive_across_repeated_hour(self):
        row = report(datetime(2026, 10, 25, 2, 15, tzinfo=WARSAW, fold=0), datetime(2026, 10, 25, 2, 45, tzinfo=WARSAW, fold=1))
        now = datetime(2026, 10, 25, 2, 0, tzinfo=WARSAW, fold=1)
        saved = history.reconcile({}, [row], now)
        self.assertTrue(saved['42']['observed_active'])
        later = datetime(2026, 10, 25, 2, 30, tzinfo=WARSAW, fold=1)
        removed = history.reconcile(saved, [], later)
        archived = list(history.archived_rows(removed, later))
        self.assertEqual(len(archived), 1)
        self.assertEqual(time_utils.seconds_between(archived[0]['end'], archived[0]['start']), 75 * 60)

    def test_latest_restoration_across_fold(self):
        start = datetime(2026, 10, 25, 1, tzinfo=WARSAW)
        earlier = datetime(2026, 10, 25, 2, 45, tzinfo=WARSAW, fold=0)
        later = datetime(2026, 10, 25, 2, 15, tzinfo=WARSAW, fold=1)
        rows = [report(start, earlier), report(start, later, uid='2', kind='failure')]
        now = datetime(2026, 10, 25, 1, 30, tzinfo=WARSAW)
        self.assertEqual(time_utils.utc(details.snapshot(rows, now)['restoration']), time_utils.utc(later))


class TestNormalization(unittest.TestCase):
    def test_fallback_uid_matches_v020(self):
        raw = {'type': 2, 'description': 'Example', 'startAt': '2026-12-16T08:00:00'}
        expected = hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()
        self.assertEqual(api.normalize([raw])[0]['uid'], expected)
        self.assertEqual(api.normalize([dict(reversed(list(raw.items())))])[0]['uid'], expected)
        self.assertEqual(len(api.normalize([raw, raw])), 1)

    def test_fallback_change_is_new_identity(self):
        raw = {'type': 2, 'description': 'A'}
        self.assertNotEqual(api.normalize([raw])[0]['uid'], api.normalize([{**raw, 'description': 'B'}])[0]['uid'])

    def test_uuid_preserved(self):
        self.assertEqual(api.normalize([{'type': 1, 'uuid': 'abc'}])[0]['uid'], 'abc')

    def test_conflicting_uid_is_rejected(self):
        with self.assertRaises(ValueError):
            api.normalize([{'type': 1, 'id': 1}, {'type': 2, 'id': 1}])

    def test_invalid_row_is_rejected(self):
        for rows in ([None], {'type': 1}, [{'type': 1, 'id': ['a']}], [{'type': 1, 'startAt': 12}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                api.normalize(rows)

    def test_false_string_does_not_remove_report(self):
        self.assertEqual(len(api.normalize([{'type': 1, 'id': 1, 'revoked': 'false', 'deleted': 0}])), 1)
        self.assertEqual(api.normalize([{'type': 1, 'id': 1, 'revoked': 'true'}]), [])
        with self.assertRaises(ValueError):
            api.normalize([{'type': 1, 'id': 1, 'revoked': 'unknown'}])

    def test_reversed_interval_rejected(self):
        with self.assertRaises(ValueError):
            api.normalize([{'type': 2, 'startAt': '2026-12-16T10:00:00+01:00', 'stopAt': '2026-12-16T08:00:00+01:00'}])

    def test_cleanup_is_shared_and_raw_unchanged(self):
        raw = 'A: ul. X, , ul. Y'
        self.assertEqual(text_utils.clean_description(raw), 'A: ul. X, ul. Y')
        self.assertIs(details.clean_description, changes.clean_description)
        self.assertEqual(api.normalize([{'id': 1, 'type': 1, 'description': raw}])[0]['description'], raw)


class TestPagination(unittest.IsolatedAsyncioTestCase):
    async def get_rows(self, *pages):
        client = api.API(None)
        client.get = AsyncMock(side_effect=pages)
        return await client.outages('1', '2')

    async def test_complete_metadata(self):
        p1 = {'content': [{'id': 1}], 'number': 0, 'size': 1, 'numberOfElements': 1, 'totalPages': 2, 'totalElements': 2, 'first': True, 'empty': False, 'last': False}
        p2 = {**p1, 'content': [{'id': 2}], 'number': 1, 'first': False, 'last': True}
        self.assertEqual(await self.get_rows(p1, p2), [{'id': 1}, {'id': 2}])

    async def test_empty_zero_pages(self):
        self.assertEqual(await self.get_rows({'content': [], 'totalPages': 0, 'totalElements': 0, 'last': True, 'size': 500}), [])

    async def test_empty_plain_list(self):
        self.assertEqual(await self.get_rows([]), [])

    async def test_full_raw_page_and_empty_terminal(self):
        rows = [{'id': i} for i in range(500)]
        self.assertEqual(await self.get_rows(rows, []), rows)

    async def test_wrong_total_elements(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'items': [{'id': 1}], 'totalPages': 1, 'totalElements': 2})

    async def test_total_changes_mid_fetch(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'totalPages': 2}, {'content': [{'id': 2}], 'totalPages': 3})

    async def test_total_disappears_mid_fetch(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'totalPages': 2}, {'content': [{'id': 2}], 'last': True})

    async def test_last_disappears_mid_fetch(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'last': False}, {'content': [{'id': 2}]})

    async def test_conflicting_last_flag(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'totalPages': 2, 'last': True})

    async def test_wrong_number(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'number': 1, 'last': True})

    async def test_wrong_count(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'numberOfElements': 2, 'last': True})

    async def test_overlap_even_with_changed_row(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'last': False}, {'content': [{'id': 1, 'description': 'different'}], 'last': True})

    async def test_empty_claimed_final_page(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'totalPages': 2}, {'content': [], 'totalPages': 2})

    async def test_invalid_metadata_types(self):
        for meta in ({'totalPages': True}, {'totalElements': '1'}, {'last': 'true'}, {'size': 0}, {'empty': True}, {'first': False}):
            with self.subTest(meta=meta), self.assertRaises(ValueError):
                await self.get_rows({'content': [{'id': 1}], **meta})

    async def test_conflicting_page_content(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'items': [], 'content': [{'id': 1}]})

    async def test_inconsistent_total_pages_and_size(self):
        with self.assertRaises(ValueError):
            await self.get_rows({'content': [{'id': 1}], 'totalPages': 3, 'totalElements': 2, 'size': 1})

    async def test_validation_accepts_empty_address(self):
        client = api.API(None)
        client.outages = AsyncMock(return_value=[])
        await client.validate_address('123', None)
        client.outages.assert_awaited_once_with('123', None)

    async def test_validation_rejects_bad_row(self):
        client = api.API(None)
        client.outages = AsyncMock(return_value=[{'type': 99}])
        with self.assertRaises(ValueError):
            await client.validate_address('123', '456')


class TestStoredHistory(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 10, tzinfo=UTC)
        # Literal v0.2.0 layout (timezone offsets and address-specific keys are unchanged).
        self.raw = {'42': {'row': {'uid': '42', 'kind': 'planned', 'start': '2026-12-15T10:30:00+01:00', 'end': '2026-12-15T14:30:00+01:00', 'description': 'Example', 'location': ''}, 'last_seen': '2026-12-15T10:00:00+00:00', 'observed_active': True, 'removed_at': None}}

    def test_existing_format_unchanged(self):
        valid, rejected = history.validate_history(deepcopy(self.raw))
        self.assertEqual(valid, self.raw)
        self.assertEqual(rejected, 0)
        self.assertEqual(history.decode(valid['42']['row'])['start'].isoformat(), '2026-12-15T10:30:00+01:00')

    def test_bad_root(self):
        self.assertEqual(history.validate_history(None), ({}, 0))
        self.assertEqual(history.validate_history([]), ({}, 1))
        self.assertEqual(history.validate_history('broken'), ({}, 1))

    def test_bad_records_dont_drop_good(self):
        raw = deepcopy(self.raw)
        raw.update({'bad': None, 'bad2': {'row': {}}, 'bad3': {**raw['42'], 'row': {**raw['42']['row'], 'uid': 'bad3', 'start': 'not-a-date'}}})
        valid, rejected = history.validate_history(raw)
        self.assertEqual(valid, self.raw)
        self.assertEqual(rejected, 3)

    def test_bad_metadata(self):
        for changeset in ({'last_seen': 'bad'}, {'removed_at': 'bad'}, {'observed_active': 'true'}, {'removed_at': 0}):
            with self.subTest(changeset=changeset):
                self.assertEqual(history.validate_history({'42': {**self.raw['42'], **changeset}}), ({}, 1))

    def test_bad_row_dates(self):
        for changeset in ({'start': 0}, {'end': ''}, {'end': '2026-12-15T10:00:00+01:00'}):
            with self.subTest(changeset=changeset):
                raw = {'42': {**self.raw['42'], 'row': {**self.raw['42']['row'], **changeset}}}
                self.assertEqual(history.validate_history(raw), ({}, 1))

    def test_checkpoint_interval(self):
        row = history.decode(self.raw['42']['row'])
        updated = history.reconcile(self.raw, [row], self.now + timedelta(minutes=5))
        self.assertFalse(history.needs_save(self.raw, updated))
        self.assertNotEqual(updated['42']['last_seen'], self.raw['42']['last_seen'])
        updated = history.reconcile(updated, [row], self.now + timedelta(hours=1))
        self.assertTrue(history.needs_save(self.raw, updated))

    def test_change_and_removal_save_immediately(self):
        row = history.decode(self.raw['42']['row'])
        updated = history.reconcile(self.raw, [{**row, 'description': 'Changed'}], self.now + timedelta(minutes=1))
        self.assertTrue(history.needs_save(self.raw, updated))
        removed = history.reconcile(self.raw, [], self.now + timedelta(minutes=1))
        self.assertTrue(history.needs_save(self.raw, removed))

    def test_first_observed_active_save_immediately(self):
        saved = deepcopy(self.raw)
        saved['42']['observed_active'] = False
        row = history.decode(saved['42']['row'])
        updated = history.reconcile(saved, [row], self.now + timedelta(minutes=1))
        self.assertTrue(updated['42']['observed_active'])
        self.assertTrue(history.needs_save(saved, updated))
