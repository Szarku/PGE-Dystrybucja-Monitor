"""Exercise actual Flow methods with small HA/form mocks, not a running HA core.

The fake voluptuous module only records schemas; validation of HA's generated
forms and the full config entry manager must still be tested in real HA.
"""
import importlib
from types import ModuleType, SimpleNamespace
import sys
import unittest
from unittest.mock import AsyncMock, Mock, patch
from pge_test_loader import PACKAGE


class Marker(str):
    def __new__(cls, key, default=None):
        value = super().__new__(cls, key)
        value.default = default
        return value


class ConfigFlowStub:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()


class OptionsFlowStub:
    pass


def load_flow():
    names = ('homeassistant', 'homeassistant.config_entries', 'homeassistant.core',
             'homeassistant.helpers', 'homeassistant.helpers.aiohttp_client',
             'homeassistant.helpers.selector', 'voluptuous')
    modules = {name: ModuleType(name) for name in names}
    modules['homeassistant'].config_entries = modules['homeassistant.config_entries']
    entries = modules['homeassistant.config_entries']
    entries.ConfigFlow = ConfigFlowStub
    entries.OptionsFlow = OptionsFlowStub
    entries.SOURCE_RECONFIGURE = 'reconfigure'
    modules['homeassistant.core'].callback = lambda f: f
    modules['homeassistant.helpers.aiohttp_client'].async_get_clientsession = Mock()
    modules['homeassistant.helpers.selector'].selector = Mock()
    vol = modules['voluptuous']
    vol.Required = vol.Optional = Marker
    vol.Schema = lambda schema: schema
    vol.All = lambda *args: args
    vol.Strip = vol.Coerce = vol.Length = vol.Range = vol.In = Mock()
    with patch.dict(sys.modules, modules):
        return importlib.import_module(PACKAGE + '.config_flow')


flow_module = load_flow()


class TestConfigFlow(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.flow = flow_module.Flow()
        self.flow.source = 'user'
        self.flow.city = '10'
        self.flow.street = '20'
        self.flow.cities = {'10': 'Region / County / City'}
        self.flow.streets = {'20': 'Street', 'ALL': 'Entire city'}
        self.flow.hass = SimpleNamespace(data={})
        self.flow.async_set_unique_id = AsyncMock(return_value=None)
        self.flow._async_current_entries = Mock(return_value=[])
        self.flow.async_abort = Mock(side_effect=lambda **kw: {'type': 'abort', **kw})
        self.flow.async_show_form = Mock(side_effect=lambda **kw: {'type': 'form', **kw})
        self.flow.async_create_entry = Mock(side_effect=lambda **kw: {'type': 'create_entry', **kw})
        self.flow.async_update_and_abort = Mock(side_effect=lambda entry, **kw: {'type': 'reconfigured', 'entry': entry, **kw})
        self.api = SimpleNamespace(validate_address=AsyncMock(), cities=AsyncMock(), streets=AsyncMock())
        self.api_factory = patch.object(flow_module, 'API', return_value=self.api)
        self.api_factory.start()
        self.addCleanup(self.api_factory.stop)
        self.form = {'name': 'PGE TEST', 'interval': 5, 'planned': True, 'failures': False, 'calendar': True}

    def reconfigure(self, *, same_address=False):
        old = SimpleNamespace(entry_id='old-entry', title='Old', data={'city_sym': '10', 'street_sym': '20' if same_address else '99', 'city_label': 'Old / City', 'street_label': 'Old street'}, options={'interval': 15})
        self.flow.source = 'reconfigure'
        self.flow._get_reconfigure_entry = Mock(return_value=old)
        self.flow._async_current_entries.return_value = [old]
        if same_address:
            self.flow.async_set_unique_id.return_value = old
        return old

    async def test_setup_validates_before_create(self):
        result = await self.flow.async_step_finish(self.form)
        self.assertEqual(result['type'], 'create_entry')
        self.api.validate_address.assert_awaited_once_with('10', '20')
        self.flow.async_set_unique_id.assert_awaited_once_with('10:20')
        self.assertEqual(result['options'], {k: self.form[k] for k in ('interval', 'planned', 'failures', 'calendar')})
        self.assertEqual(result['title'], 'PGE TEST')

    async def test_validation_failure_keeps_form_and_settings(self):
        self.api.validate_address.side_effect = TimeoutError()
        result = await self.flow.async_step_finish(self.form)
        self.assertEqual(result['type'], 'form')
        self.assertEqual(result['errors'], {'base': 'cannot_connect'})
        self.flow.async_create_entry.assert_not_called()
        self.flow.async_update_and_abort.assert_not_called()
        self.assertEqual({str(k): k.default for k in result['data_schema']}, self.form)
        self.api.validate_address.side_effect = None
        self.assertEqual((await self.flow.async_step_finish(self.form))['type'], 'create_entry')

    async def test_duplicate_entry_rejected_without_fetch(self):
        self.flow.async_set_unique_id.return_value = SimpleNamespace(entry_id='another')
        result = await self.flow.async_step_finish(self.form)
        self.assertEqual(result['reason'], 'already_configured')
        self.api.validate_address.assert_not_awaited()
        self.flow.async_create_entry.assert_not_called()

    async def test_legacy_duplicate_data_rejected_without_fetch(self):
        self.flow._async_current_entries.return_value = [SimpleNamespace(entry_id='legacy', data={'city_sym': '10', 'street_sym': '20'})]
        result = await self.flow.async_step_finish(self.form)
        self.assertEqual(result['reason'], 'already_configured')
        self.api.validate_address.assert_not_awaited()

    async def test_entire_city_passes_no_street(self):
        self.flow.street = 'ALL'
        result = await self.flow.async_step_finish(self.form)
        self.api.validate_address.assert_awaited_once_with('10', None)
        self.assertIsNone(result['data']['street_sym'])
        self.flow.async_set_unique_id.assert_awaited_once_with('10:ALL')

    async def test_reconfigure_validates_and_preserves_history_namespace(self):
        old = self.reconfigure()
        result = await self.flow.async_step_finish(self.form)
        self.assertEqual(result['type'], 'reconfigured')
        self.assertIs(result['entry'], old)
        self.assertEqual(result['unique_id'], '10:20')
        self.assertEqual(result['data']['history_original_address'], '10:99')
        self.assertEqual(result['data']['history_addresses'], ['10:20', '10:99'])
        self.api.validate_address.assert_awaited_once_with('10', '20')
        self.flow.async_create_entry.assert_not_called()

    async def test_reconfigure_failed_api_leaves_old_entry_untouched(self):
        old = self.reconfigure()
        self.api.validate_address.side_effect = ValueError('bad page')
        result = await self.flow.async_step_finish(self.form)
        self.assertEqual(result['errors'], {'base': 'cannot_connect'})
        self.assertEqual(old.data['street_sym'], '99')
        self.flow.async_update_and_abort.assert_not_called()

    async def test_reconfigure_existing_own_address_is_allowed(self):
        old = self.reconfigure(same_address=True)
        result = await self.flow.async_step_finish(self.form)
        self.assertEqual(result['type'], 'reconfigured')
        self.assertIs(result['entry'], old)

    async def test_open_form_does_not_fetch(self):
        result = await self.flow.async_step_finish()
        self.assertEqual(result['type'], 'form')
        self.assertEqual(result['errors'], {})
        self.api.validate_address.assert_not_awaited()

    async def test_api_limiter_shared_between_flows(self):
        self.flow.api
        self.flow.api
        factory = flow_module.API
        first, second = factory.call_args_list
        self.assertIs(first.args[1], second.args[1])
