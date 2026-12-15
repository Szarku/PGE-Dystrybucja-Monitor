import importlib.util
from pathlib import Path
from datetime import datetime, timedelta, timezone
import unittest
import json
spec = importlib.util.spec_from_file_location('history', Path(__file__).parents[1]/'custom_components/pge_monitor/history.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class TestHistory(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,15,8,tzinfo=timezone.utc)
        self.row = dict(uid='1',kind='failure',start=self.now-timedelta(hours=1),end=self.now+timedelta(hours=1),description='test',location='')
    def test_roundtrip(self):
        h = m.reconcile({},[self.row],self.now)
        h = json.loads(json.dumps(h))
        later = self.now+timedelta(hours=2)
        h = m.reconcile(h,[],later)
        rows = list(m.archived_rows(h,later))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['end'],self.row['end'])
    def test_future_disappears(self):
        row = {**self.row,'start':self.now+timedelta(minutes=30)}
        h = m.reconcile({},[row],self.now)
        later = self.now+timedelta(hours=2)
        self.assertEqual(list(m.archived_rows(m.reconcile(h,[],later),later)),[])
    def test_early_removal(self):
        h = m.reconcile({},[self.row],self.now)
        later = self.now+timedelta(minutes=15)
        h = m.reconcile(h,[],later)
        self.assertEqual(list(m.archived_rows(h,later))[0]['end'],later)
        self.assertEqual(list(m.archived_rows(m.reconcile(h,[self.row],later),later)),[])
    def test_retention(self):
        h = m.reconcile({},[self.row],self.now)
        h = m.reconcile(h,[],self.now+timedelta(hours=2))
        self.assertEqual(m.reconcile(h,[],self.now+timedelta(days=91)),{})
    def test_diagnostic_counts(self):
        future = {**self.row, 'uid': 'future', 'kind': 'planned', 'start': self.now + timedelta(minutes=30)}
        current = {**self.row, 'uid': 'current'}
        h = m.reconcile({}, [self.row, future, current], self.now)
        self.assertEqual(m.history_counts(h, self.now), {'present': 3, 'removed': 0, 'archived': 0, 'removed_not_archived': 0})
        later = self.now + timedelta(minutes=15)
        h = m.reconcile(h, [current], later)
        self.assertEqual(m.history_counts(h, later), {'present': 1, 'removed': 2, 'archived': 1, 'removed_not_archived': 1})
        self.assertEqual(m.history_counts(h, later + timedelta(days=91))['archived'], 0)
