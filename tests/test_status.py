"""Regression tests for the four status modes and time-dependent entities."""
from datetime import datetime, timedelta, timezone
import unittest
from test_details import m


class TestStatus(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 10, 52, 49, tzinfo=timezone(timedelta(hours=1)))
        self.planned = self.row('planned', '648185', 10, 30, 14, 30)
        self.failure = self.row('failure', '651068', 10, 22, 14, 30)
        self.future = self.row('planned', '649721', 8, 0, 10, 0, days=1)

    def row(self, kind, uid, sh, sm, eh, em, days=0):
        day = self.now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=days)
        return dict(kind=kind, uid=uid, start=day.replace(hour=sh, minute=sm),
                    end=day.replace(hour=eh, minute=em), description='test', location='')

    def check(self, rows, expected, now=None):
        now = now or self.now
        snap = m.snapshot(rows, now)
        detail = m.details(rows, now)
        self.assertEqual(tuple(snap[k] for k in ('status', 'failure', 'planned', 'outage', 'failure_count', 'planned_count')), expected)
        self.assertEqual(snap['planned_count'], detail['planned_list'])
        self.assertEqual(snap['failure_count'], detail['failure_list'])
        self.assertEqual(snap['planned'], bool(detail['planned_events']))
        return snap, detail

    def test_clear(self):
        s, d = self.check([], ('clear', False, False, False, 0, 0))
        for key in ('next_start', 'next_end', 'hours', 'restoration'):
            self.assertIsNone(s[key])
        self.assertIsNone(d['restoration_hours'])
        self.assertIsNone(d['planned_duration'])

    def test_failure(self):
        s, d = self.check([self.failure], ('failure', True, False, True, 1, 0))
        self.assertEqual(s['restoration'], self.failure['end'])
        self.assertEqual(d['restoration_hours'], 3.62)
        self.assertIsNone(s['next_end'])

    def test_future(self):
        s, d = self.check([self.future], ('planned', False, True, False, 0, 1))
        self.assertEqual(s['next_start'], self.future['start'])
        self.assertEqual(s['next_end'], self.future['end'])
        self.assertEqual(s['hours'], 21.12)
        self.assertIsNone(s['restoration'])
        self.assertEqual(d['planned_duration'], 2)
        self.assertIsNone(d['restoration_hours'])

    def test_real_active_regression(self):
        s, d = self.check([self.planned], ('planned_active', False, True, True, 0, 1))
        self.assertIsNone(s['next_start'])
        self.assertIsNone(s['hours'])
        self.assertEqual(s['next_end'], self.planned['end'])
        self.assertEqual(s['restoration'], self.planned['end'])
        self.assertEqual(d['planned_duration'], 4)
        self.assertEqual(d['restoration_hours'], 3.62)
        self.assertEqual(d['planned_events'][0]['uid'], '648185')

    def test_transition_without_api_refresh(self):
        row = self.planned
        self.check([row], ('planned', False, True, False, 0, 1), row['start'] - timedelta(seconds=1))
        self.check([row], ('planned_active', False, True, True, 0, 1), row['start'])
        s, d = self.check([row], ('clear', False, False, False, 0, 0), row['end'])
        self.assertIsNone(s['restoration'])
        self.assertIsNone(d['restoration_hours'])

    def test_active_and_future(self):
        s, d = self.check([self.future, self.planned], ('planned_active', False, True, True, 0, 2))
        self.assertEqual(s['next_start'], self.future['start'])
        self.assertEqual(s['next_end'], self.planned['end'])
        self.assertEqual(s['restoration'], self.planned['end'])
        self.assertEqual(d['planned_duration'], 4)

    def test_failure_and_future(self):
        s, d = self.check([self.failure, self.future], ('failure', True, True, True, 1, 1))
        self.assertEqual(s['restoration'], self.failure['end'])
        self.assertEqual(d['planned_duration'], 2)

    def test_failure_and_active_planned(self):
        failure = {**self.failure, 'end': self.now + timedelta(hours=5)}
        s, d = self.check([failure, self.planned], ('failure', True, True, True, 1, 1))
        self.assertEqual(s['restoration'], failure['end'])
        self.assertEqual(d['restoration_hours'], 5)

    def test_multiple_active_planned(self):
        second = self.row('planned', 'second', 10, 40, 16, 0)
        s, d = self.check([second, self.planned], ('planned_active', False, True, True, 0, 2))
        self.assertEqual(s['next_end'], self.planned['end'])
        self.assertEqual(s['restoration'], second['end'])
        self.assertEqual(d['planned_duration'], 4)

    def test_missing_end(self):
        row = {**self.planned, 'end': None}
        s, d = self.check([row, self.failure], ('failure', True, True, True, 1, 1))
        self.assertIsNone(s['next_end'])
        self.assertIsNone(s['restoration'])
        self.assertIsNone(d['restoration_hours'])
        self.assertIsNone(d['planned_duration'])

    def test_missing_start(self):
        row = {**self.planned, 'start': None}
        s, d = self.check([row], ('planned_active', False, True, True, 0, 1))
        self.assertIsNone(s['next_start'])
        self.assertIsNone(d['planned_duration'])
        self.assertEqual(s['restoration'], row['end'])

    def test_expired_records_ignored(self):
        row = {**self.planned, 'end': self.now - timedelta(seconds=1)}
        self.check([row, self.future], ('planned', False, True, False, 0, 1))
