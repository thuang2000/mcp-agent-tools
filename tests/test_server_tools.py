import json
import pytest
import httpx
from src.server.tools.sql_tool import query_database
from src.server.tools.math_tool import calculate_expression
from src.server.tools.weather_tool import get_current_weather, GEOCODE, FORECAST


def test_sql_read_accuracy():
    data=json.loads(query_database('SELECT order_id, order_value FROM orders WHERE order_id = 4492'))
    assert data['rows']==[{'order_id':4492,'order_value':2400.0}]


def test_math_order_operations():
    assert json.loads(calculate_expression('2 + 3 * (4 - 1) ** 2'))['result']==29


@pytest.mark.asyncio
async def test_weather_mock(monkeypatch):
    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self,*a): pass
        async def get(self,url,params):
            request=httpx.Request('GET',url)
            if url==GEOCODE:
                return httpx.Response(200,json={'results':[{'name':'Seattle','country':'United States','latitude':47.6,'longitude':-122.3}]},request=request)
            assert url==FORECAST
            return httpx.Response(200,json={'current':{'time':'2026-12-12T12:00','temperature_2m':7.5,'precipitation':1.2,'wind_speed_10m':15.0,'weather_code':61}},request=request)
    monkeypatch.setattr('src.server.tools.weather_tool.httpx.AsyncClient',lambda **kwargs:Client())
    data=json.loads(await get_current_weather('Seattle'))
    assert data['city']=='Seattle' and data['precipitation_mm']==1.2 and data['conditions']=='Light rain'
