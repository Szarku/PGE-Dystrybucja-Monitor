import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('address',Path(__file__).parents[1]/'custom_components/pge_monitor/address.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class TestAddress(unittest.TestCase):
    def setUp(self):
        self.a={'city_sym':'1','street_sym':'2'}
        self.b={'city_sym':'1','street_sym':'3'}
    def test_legacy(self):
        self.assertEqual(m.history_key('pge','entry',self.a),'pge.history.entry')
    def test_switch_and_return(self):
        b=m.reconfigured_data(self.a,self.b)
        self.assertNotEqual(m.history_key('pge','entry',b),m.history_key('pge','entry',self.a))
        a=m.reconfigured_data(b,self.a)
        self.assertEqual(m.history_key('pge','entry',a),'pge.history.entry')
        self.assertEqual(len(m.history_keys('pge','entry',a)),2)
    def test_whole_city(self):
        self.assertEqual(m.address_id({'city_sym':'1','street_sym':None}),'1:ALL')
    def test_same_address(self):
        a=m.reconfigured_data(self.a,self.a)
        self.assertEqual(len(m.history_keys('pge','entry',a)),1)
    def test_entry_isolation(self):
        self.assertNotEqual(m.history_key('pge','x',self.a),m.history_key('pge','y',self.a))
