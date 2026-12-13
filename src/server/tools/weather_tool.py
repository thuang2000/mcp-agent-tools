"""Async city geocoding and current weather with bounded external requests."""
import json
import re
import httpx

GEOCODE = 'https://geocoding-api.open-meteo.com/v1/search'
FORECAST = 'https://api.open-meteo.com/v1/forecast'
CODES = {0:'Clear sky',1:'Mainly clear',2:'Partly cloudy',3:'Overcast',45:'Fog',48:'Depositing rime fog',51:'Light drizzle',61:'Light rain',63:'Rain',65:'Heavy rain',71:'Light snow',80:'Rain showers',95:'Thunderstorm'}


async def get_current_weather(city: str) -> str:
    """Get current temperature (C), precipitation (mm), and wind (km/h) for a city using Open-Meteo."""
    if not isinstance(city, str) or not re.fullmatch(r'[A-Za-z .\-]{2,60}', city.strip()):
        return json.dumps({'error':'Provide a valid city name.'})
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
            geo = await client.get(GEOCODE, params={'name':city.strip(), 'count':1, 'language':'en','format':'json'})
            geo.raise_for_status()
            places = geo.json().get('results') or []
            if not places:
                return json.dumps({'error':'City not found.'})
            place = places[0]
            forecast = await client.get(FORECAST, params={'latitude':place['latitude'],'longitude':place['longitude'],
                'current':'temperature_2m,precipitation,wind_speed_10m,weather_code','timezone':'auto'})
            forecast.raise_for_status()
            current = forecast.json()['current']
            code = int(current['weather_code'])
            result = {'city':str(place['name'])[:80], 'country':str(place.get('country',''))[:60],
              'observed_at':str(current.get('time',''))[:40], 'temperature_c':float(current['temperature_2m']),
              'precipitation_mm':float(current['precipitation']), 'wind_kmh':float(current['wind_speed_10m']),
              'conditions':CODES.get(code,f'WMO code {code}'), 'source':'Open-Meteo'}
            return json.dumps(result)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        return json.dumps({'error':'Weather service unavailable or returned invalid data.'})
