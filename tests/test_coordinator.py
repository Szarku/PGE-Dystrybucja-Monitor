"""Exercise the coordinator and diagnostics with simulated HA storage and API.

These are not full Home Assistant integration tests. Only HA's interfaces are
stubbed; the project coordinator, normalization, history and event logic run.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch


class UpdateFailed(Exception):
    pass


class BaseCoordinator:
    def __init__(self, hass, logger, **kwargs):
        self.hass = hass
        self.data = None
        self.last_update_success = False


class MemoryStore:
    def __init__(self, hass, version, key):
        self.data = hass.storage
        self.key = key

    async def async_load(self):
        return deepcopy(self.data.get(self.key))

    async def async_save(self, value):
        self.data[self.key] = deepcopy(value)


def load_modules():
    modules = {}
    for name in ('homeassistant', 'homeassistant.helpers', 'homeassistant.helpers.update_coordinator',
                 'homeassistant.helpers.storage', 'homeassistant.util', 'homeassistant.util.dt'):
        modules[name] = ModuleType(name)
    modules['homeassistant.helpers.update_coordinator'].DataUpdateCoordinator = BaseCoordinator
    modules['homeassistant.helpers.update_coordinator'].UpdateFailed = UpdateFailed
    modules['homeassistant.helpers.storage'].Store = MemoryStore
    modules['homeassistant.util.dt'].utcnow = lambda: datetime.now(timezone.utc)
    pkg = ModuleType('_pge_monitor_test')
    pkg.__path__ = [str(Path(__file__).parents[1] / 'custom_components/pge_monitor')]
    modules[pkg.__name__] = pkg
    with patch.dict(sys.modules, modules):
        coordinator = importlib.import_module(pkg.__name__ + '.coordinator')
        diagnostics = importlib.import_module(pkg.__name__ + '.diagnostics')
        address = importlib.import_module(pkg.__name__ + '.address')
    return coordinator, diagnostics, address


coordinator, diagnostics, address = load_modules()


class TestCoordinator(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 10, 52, tzinfo=timezone(timedelta(hours=1)))
        self.hass = SimpleNamespace(data={}, storage={}, bus=SimpleNamespace(async_fire=Mock()))
        self.entry = SimpleNamespace(entry_id='entry', title='test', data={'city_sym': '1', 'street_sym': '2'}, options={})
        self.row = {'id': '648185', 'type': 2, 'startAt': '2026-12-15T10:30:00+01:00',
                    'stopAt': '2026-12-15T14:30:00+01:00', 'description': 'test address'}
        self.clock = patch.object(coordinator, 'utcnow', side_effect=lambda: self.now)
        self.diag_clock = patch.object(diagnostics, 'utcnow', side_effect=lambda: self.now)
        self.clock.start()
        self.diag_clock.start()
        self.addCleanup(self.clock.stop)
        self.addCleanup(self.diag_clock.stop)

    async def make_coordinator(self, entry=None):
        c = coordinator.Coordinator(self.hass, entry or self.entry, None)
        c.api.outages = AsyncMock()
        await c.async_load_history()
        return c

    async def refresh(self, c, rows):
        c.api.outages.return_value = rows
        c.api.outages.side_effect = None
        c.data = await c._async_update_data()
        c.last_update_success = True

    async def test_history_events_and_restart(self):
        c = await self.make_coordinator()
        await self.refresh(c, [self.row])
        self.assertEqual(c.snapshot()['status'], 'planned_active')
        self.hass.bus.async_fire.assert_not_called()
        self.assertEqual(c.history_last_saved, self.now)
        self.now += timedelta(minutes=1)
        await self.refresh(c, [self.row])
        self.hass.bus.async_fire.assert_not_called()
        await self.refresh(c, [{**self.row, 'stopAt': '2026-12-15T15:00:00+01:00'}])
        self.assertEqual(self.hass.bus.async_fire.call_args.args[1]['change'], 'rescheduled')
        self.now += timedelta(hours=5)
        await self.refresh(c, [])
        self.assertEqual(self.hass.bus.async_fire.call_args.args[1]['change'], 'removed')
        self.assertEqual(len(c.calendar_rows()), 1)
        self.assertTrue(c.calendar_rows()[0]['archived'])
        c2 = await self.make_coordinator()
        self.hass.bus.async_fire.reset_mock()
        await self.refresh(c2, [])
        self.hass.bus.async_fire.assert_not_called()
        self.assertEqual(c2.calendar_rows(), c.calendar_rows())
        self.assertIsNone(c2.history_last_saved)
        self.entry.runtime_data = c2
        report = await diagnostics.async_get_config_entry_diagnostics(self.hass, self.entry)
        self.assertEqual(report['history_counts'], {'present': 0, 'removed': 1, 'archived': 1, 'removed_not_archived': 0})
        self.assertEqual(report['history_count'], 1)
        self.assertIsNone(report['history_last_saved'])
        self.assertNotIn('test address', str(report))

    async def test_api_failure_does_not_remove_history_and_recovery(self):
        c = await self.make_coordinator()
        await self.refresh(c, [self.row])
        prior = deepcopy(c.history)
        saved = c.history_last_saved
        self.now += timedelta(minutes=15)
        c.api.outages.side_effect = TimeoutError('offline')
        with self.assertRaises(UpdateFailed):
            await c._async_update_data()
        self.assertFalse(c.health.ok)
        self.assertEqual(c.health.consecutive_errors, 1)
        self.assertEqual(c.history, prior)
        self.assertEqual(c.history_last_saved, saved)
        self.hass.bus.async_fire.assert_not_called()
        await self.refresh(c, [self.row])
        self.assertTrue(c.health.ok)
        self.assertEqual(c.health.consecutive_errors, 0)
        self.assertEqual(c.history_last_saved, self.now)
        self.hass.bus.async_fire.assert_not_called()

    async def test_failed_storage_write_does_not_advance_timestamp(self):
        c = await self.make_coordinator()
        await self.refresh(c, [self.row])
        saved = c.history_last_saved
        prior = deepcopy(c.history)
        self.now += timedelta(minutes=1)
        c.history_store.async_save = AsyncMock(side_effect=OSError('disk error'))
        with self.assertRaises(UpdateFailed):
            await self.refresh(c, [])
        self.assertEqual(c.history_last_saved, saved)
        self.assertEqual(c.history, prior)
        self.hass.bus.async_fire.assert_not_called()

    async def test_address_isolation(self):
        c = await self.make_coordinator()
        await self.refresh(c, [self.row])
        await self.refresh(c, [])
        new_data = address.reconfigured_data(self.entry.data, {'city_sym': '1', 'street_sym': '3'})
        new_entry = SimpleNamespace(**{**vars(self.entry), 'data': new_data})
        c2 = await self.make_coordinator(new_entry)
        await self.refresh(c2, [])
        self.assertEqual(c2.history, {})
        self.assertEqual(c2.calendar_rows(), [])
        original = await self.make_coordinator()
        self.assertEqual(len(original.history), 1)
