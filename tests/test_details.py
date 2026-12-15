import importlib.util
from pathlib import Path
from datetime import datetime, timedelta, timezone
import unittest
spec = importlib.util.spec_from_file_location('details', Path(__file__).parents[1]/'custom_components/pge_monitor/details.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class TestDetails(unittest.TestCase):
    def test_details(self):
        now = datetime(2026,12,15,8,tzinfo=timezone.utc)
        def row(kind,start,end):
            return dict(kind=kind,start=start,end=end,location='Rybna',description='test',uid=kind)
        p=row('planned',now+timedelta(hours=2),now+timedelta(hours=6))
        f=row('failure',now-timedelta(hours=1),now+timedelta(hours=1))
        d=m.details([p,f],now)
        self.assertEqual((d['planned_duration'],d['restoration_hours'],d['planned_list'],d['failure_list'],d['affected_area']),(4,1,1,1,1))
        self.assertEqual(d['planned_events'][0]['description'],'test')
        f['end']=None
        self.assertIsNone(m.details([f],now)['restoration_hours'])
        self.assertEqual(m.details([],now)['planned_list'],0)
        self.assertEqual(m.details([p],now+timedelta(hours=7))['planned_list'],0)
        self.assertEqual(m.details([p],now+timedelta(hours=3))['planned_list'],1)
