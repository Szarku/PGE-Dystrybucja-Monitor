"""Import pure project modules without loading HA's package entry point."""
import importlib
from pathlib import Path
import sys
from types import ModuleType

PACKAGE = '_pge_pure_tests'
if PACKAGE not in sys.modules:
    package = ModuleType(PACKAGE)
    package.__path__ = [str(Path(__file__).parents[1] / 'custom_components/pge_monitor')]
    sys.modules[PACKAGE] = package

def load(name):
    return importlib.import_module(PACKAGE + '.' + name)
