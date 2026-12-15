import importlib.util
from pathlib import Path
import unittest
spec = importlib.util.spec_from_file_location('naming', Path(__file__).parents[1]/'custom_components/pge_monitor/naming.py')
naming = importlib.util.module_from_spec(spec)
spec.loader.exec_module(naming)
class TestNaming(unittest.TestCase):
    def test_normal(self): self.assertEqual(naming.device_name('Radom'), 'PGE Radom')
    def test_prefix(self): self.assertEqual(naming.device_name('PGE TEST2'), 'PGE TEST2')
    def test_repeated(self): self.assertEqual(naming.device_name(' pge PGE TEST '), 'PGE TEST')
    def test_word_boundary(self): self.assertEqual(naming.device_name('PGEabc'), 'PGE PGEabc')
    def test_only_prefix(self): self.assertEqual(naming.device_name('PGE'), 'PGE')
