import importlib.util
from pathlib import Path
import unittest
spec = importlib.util.spec_from_file_location('pge_api', Path(__file__).parents[1]/'custom_components/pge_monitor/api.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
class TestAPI(unittest.TestCase):
    def test_normalize(self):
        rows = [{'id':1,'type':2,'startAt':'2026-12-17T08:00:00','stopAt':'2026-12-17T14:00:00'}, {'id':2,'type':1,'deleted':True}]
        result=api.normalize(rows+rows)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['kind'],'planned')
        self.assertEqual(result[0]['start'].utcoffset().total_seconds(),3600)
    def test_unknown_type(self):
        with self.assertRaises(ValueError): api.normalize([{'type':99}])
    def test_missing_end(self):
        self.assertIsNone(api.normalize([{'type':1,'id':3}])[0]['end'])
if __name__=='__main__': unittest.main()
