"""
Weather client module.

This file defines the public API for fetching and parsing weather data.
"""

from __future__ import annotations
import requests
from typing import Dict, Any

def fetch_and_parse_weather(city: str, timeout: float = 5.0) -> Dict[str, Any]:
    """
    Fetch weather data for a given city using the wttr.in service and parse it into a clean dictionary.

    Parameters
    ----------
    city : str
        Name of the city to query. Must be non-empty.
    timeout : float, optional
        Request timeout in seconds. Defaults to 5.0.

    Returns
    -------
    dict
        Parsed weather information with keys:
            - city (str): the queried city name.
            - temperature_c (float or None): current temperature in Celsius.
            - condition (str or None): textual description of the current weather.
            - hourly_forecast (list[dict]): up to 10 upcoming hours with keys 'time' and 'temperature_c'.

    Raises
    ------
    ValueError
        If ``city`` is an empty string.
    RuntimeError
        For network errors, non-200 responses or JSON parsing failures.
    """
    if not city or not city.strip():
        raise ValueError("city must be a non-empty string")

    url = f"https://wttr.in/{city.replace(' ', '+')}?format=j1"
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
    except requests.exceptions.Timeout as e:
        raise RuntimeError(f"Request timed out after {timeout} seconds") from e
    except requests.exceptions.RequestException as e:
        raise RuntimeError("Network error while fetching weather data") from e

    try:
        data = resp.json()
    except ValueError as e:
        raise RuntimeError("Failed to parse JSON response") from e

    temperature_c: float | None = None
    condition: str | None = None
    hourly_forecast: list[dict] = []

    if isinstance(data, dict):
        curr_cond = data.get('current_condition')
        if isinstance(curr_cond, list) and curr_cond:
            temp_val = curr_cond[0].get('tempC')
            try:
                temperature_c = float(temp_val)
            except (TypeError, ValueError):
                temperature_c = None

        descs: list[str] = []
        for w in data.get('weather', []):
            for h in w.get('hourly', []):
                d = h.get('weatherDesc')
                if isinstance(d, list) and d:
                    descs.append(d[0].get('value'))

        if descs:
            condition = descs[0]

    if isinstance(data, dict) and 'weather' in data:
        for w in data['weather']:
            for h in w.get('hourly', [])[:10]:
                hour_time = h.get('time')
                temp_val: float | None = None
                try:
                    temp_val = float(h.get('tempC'))
                except (TypeError, ValueError):
                    pass
                hourly_forecast.append({'time': hour_time, 'temperature_c': temp_val})
            break

    return {
        "city": city,
        "temperature_c": temperature_c,
        "condition": condition,
        "hourly_forecast": hourly_forecast,
    }

def fetch_weather(city: str) -> dict:
    """Deprecated wrapper that forwards to :func:`fetch_and_parse_weather`."""
    return fetch_and_parse_weather(city)


weather = fetch_and_parse_weather("Hong Kong")
print(weather)


