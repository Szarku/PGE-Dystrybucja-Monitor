import unittest
from unittest.mock import AsyncMock, patch
from test_api import api

class Transport(unittest.IsolatedAsyncioTestCase):
    async def test_short_page_with_metadata(self):
        client = api.API(None)
        client.get = AsyncMock(side_effect=[{'content':[{'id':1}], 'totalPages':2}, {'content':[{'id':2}], 'totalPages':2}])
        self.assertEqual(len(await client.outages('1',None)),2)
    async def test_incomplete_page(self):
        client = api.API(None)
        client.get = AsyncMock(return_value={'content':[], 'last':False})
        with self.assertRaises(ValueError):
            await client.outages('1',None)
    async def test_invalid_response(self):
        client = api.API(None)
        client.get = AsyncMock(return_value=None)
        with self.assertRaises(ValueError):
            await client.outages('1',None)
    async def test_retry_connection(self):
        class Session:
            def get(self,*a,**kw):
                raise api.aiohttp.ClientConnectionError('offline')
        with patch.object(api.asyncio,'sleep',new_callable=AsyncMock) as sleep:
            with self.assertRaises(api.aiohttp.ClientConnectionError):
                await api.API(Session()).get('url',{})
            self.assertEqual(sleep.await_count,2)
