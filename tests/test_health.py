import importlib.util
from pathlib import Path
from datetime import datetime, timezone, timedelta
import unittest
spec = importlib.util.spec_from_file_location('health', Path(__file__).parents[1]/'custom_components/pge_monitor/health.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class TestHealth(unittest.TestCase):
    def test_initial(self):
        h=m.Health(); self.assertIsNone(h.ok); self.assertIsNone(h.response_ms)
    def test_success(self):
        h=m.Health(); t=datetime.now(timezone.utc); h.record(t,.1234)
        self.assertTrue(h.ok); self.assertEqual(h.response_ms,123); self.assertEqual(h.last_success,t)
    def test_failure_and_recovery(self):
        h=m.Health(); t=datetime.now(timezone.utc); h.record(t,.1)
        h.record(t+timedelta(seconds=1),1,TimeoutError('private')); h.record(t+timedelta(seconds=2),1,ValueError('private'))
        self.assertFalse(h.ok); self.assertEqual(h.consecutive_errors,2); self.assertEqual(h.last_success,t); self.assertIsNone(h.response_ms); self.assertEqual(h.last_error,'ValueError')
        h.record(t+timedelta(seconds=3),.2); self.assertTrue(h.ok); self.assertEqual(h.consecutive_errors,0); self.assertIsNone(h.last_error)
