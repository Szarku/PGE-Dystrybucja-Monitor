import importlib.util
from pathlib import Path
from datetime import datetime, timezone, timedelta
import unittest
import json
root = Path(__file__).parents[1]/'custom_components/pge_monitor'
def load(name):
    spec = importlib.util.spec_from_file_location(name, root/(name+'.py'))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module
c, h = load('changes'), load('history')
class TestChanges(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,15,8,tzinfo=timezone.utc)
        self.row = dict(uid='42', kind='planned', start=self.now+timedelta(hours=1), end=self.now+timedelta(hours=2), description='A: ul. X, , ul. Y; B: ul. Z', location='')
    def changes(self, old, rows):
        new = h.reconcile(old, rows, self.now)
        return list(c.detect_changes(old,new,self.now)), new
    def test_new_and_repeat(self):
        events, records = self.changes({},[self.row]); self.assertEqual(events[0]['change'],'new')
        json.dumps(events)
        self.assertEqual(self.changes(records,[self.row])[0],[])
    def test_reschedule(self):
        old = h.reconcile({},[self.row],self.now)
        events,_ = self.changes(old,[{**self.row,'end':self.row['end']+timedelta(hours=1)}]); self.assertEqual(events[0]['change'],'rescheduled')
    def test_reorder(self):
        old = h.reconcile({},[self.row],self.now)
        self.assertEqual(self.changes(old,[{**self.row,'description':'B: ul. Z; A: ul. Y, ul. X'}])[0],[])
    def test_withdrawn_reappeared(self):
        old = h.reconcile({},[self.row],self.now)
        events, new = self.changes(old,[]); self.assertEqual(events[0]['change'],'withdrawn')
        self.assertEqual(self.changes(new,[])[0],[])
        self.assertEqual(self.changes(new,[self.row])[0][0]['change'],'reappeared')
    def test_removed_failure(self):
        old = h.reconcile({},[{**self.row,'kind':'failure'}],self.now)
        self.assertEqual(self.changes(old,[])[0][0]['change'],'removed')
    def test_description(self):
        self.assertEqual(c.clean_description('X, , Y'),'X, Y')
        self.assertIn('Numer zgłoszenia PGE: 42',c.calendar_description(self.row))
    def test_two_ids(self):
        events,_ = self.changes({},[self.row,{**self.row,'uid':'43'}]); self.assertEqual(len(events),2)
    def test_updated(self):
        old = h.reconcile({},[self.row],self.now)
        self.assertEqual(self.changes(old,[{**self.row,'description':'new'}])[0][0]['change'],'updated')
