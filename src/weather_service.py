"""
Weather data service.

This module owns the two concerns that the GUI should not be responsible for:

1. Fetching the raw JSON response from the weather provider.
2. Turning that response into the small dictionary the GUI displays.

Keeping these pieces here means the GUI is optional when using the service and
the fetching/parsing logic can be exercised in isolation (for example in
``pytest``) without creating a Tkinter window.
"""

from __future__ import annotations

from typing import Any

import requests

DEFAULT_TIMEOUT = 5.0

class CityNotFoundError(RuntimeError):
    """Raised when the provider returns a 404 for an unknown city."""

class NetworkError(RuntimeError):
    """Raised for network‑level failures (timeout, connection)."""


def c_to_f(c: float | None) -> float | None:
    """Convert Celsius to Fahrenheit, returning None if input is None."""
    if c is None:
        return None
    return round(c * 9 / 5 + 32, 1)


def format_temp(temp_c: float | None, unit: str) -> str:
    """Format a temperature value according to the requested unit ('C' or 'F')."""
    if temp_c is None:
        return "N/A"
    if unit == "F":
        return f"{c_to_f(temp_c):.1f}°F"
    else:
        return f"{temp_c:.1f}°C"


def fetch_weather_json(city: str, timeout: float = DEFAULT_TIMEOUT) -> Any:
    """Return decoded JSON for *city*.

    Raises:
        ValueError: empty city string.
        CityNotFoundError: 404 from provider.
        NetworkError: timeouts or request exceptions.
    """
    if not isinstance(city, str) or not city.strip():
        raise ValueError("city must be a non-empty string")

    city_part = requests.utils.quote(city.strip().replace(" ", "+"), safe="+")
    url = f"https://wttr.in/{city_part}?format=j1"

    try:
        response = requests.get(url, timeout=timeout)
    except requests.exceptions.Timeout as exc:
        raise NetworkError(f"Request timed out after {timeout} seconds") from exc
    except requests.exceptions.RequestException as exc:
        raise NetworkError("Network error while fetching weather data") from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError("Failed to parse JSON response") from exc

    if response.status_code == 404:
        # wttr.in returns 404 for unknown cities
        raise CityNotFoundError("City not found")

    return data


def _as_float(value: Any) -> float | None:
    """Convert a provider temperature value to ``float``, or return ``None``."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _first_description(value: Any) -> str | None:
    """Extract the first description from a ``weatherDesc`` list."""
    if isinstance(value, list) and value and isinstance(value[0], dict):
        description = value[0].get("value")
        if isinstance(description, str) and description:
            return description
    return None


def parse_weather(data: Any, city: str | None = None) -> dict[str, Any]:
    """
    Parse decoded weather data into the shape used by the GUI.

    Parameters
    ----------
    data:
        The decoded JSON response.
    city:
        City name to report. If omitted, the provider's nearest-area name is
        used when available, otherwise ``"Unknown"``.

    Returns
    -------
    dict
        A dictionary with ``city``, ``temperature_c``, ``condition`` and
        ``hourly_forecast`` keys.
    """
    if not isinstance(data, dict):
        # Keep the historical behaviour of returning an empty result instead
        # of crashing when the provider returns an unexpected JSON shape.
        return {
            "city": city or "Unknown",
            "temperature_c": None,
            "condition": None,
            "hourly_forecast": [],
        }

    if city is None:
        city = _nearest_area_name(data) or "Unknown"

    temperature_c: float | None = None
    condition: str | None = None

    current_condition = data.get("current_condition")
    if isinstance(current_condition, list) and current_condition and isinstance(current_condition[0], dict):
        current = current_condition[0]
        temperature_c = _as_float(current.get("tempC"))
        condition = _first_description(current.get("weatherDesc"))

    if condition is None:
        condition = _first_condition_from_daily(data)

    hourly_forecast: list[dict[str, Any]] = []
    weather = data.get("weather")
    if isinstance(weather, list) and weather and isinstance(weather[0], dict):
        hourly = weather[0].get("hourly")
        if isinstance(hourly, list):
            for hour in hourly[:10]:
                if not isinstance(hour, dict):
                    continue
                hourly_forecast.append(
                    {
                        "time": hour.get("time"),
                        "temperature_c": _as_float(hour.get("tempC")),
                    }
                )

    return {
        "city": city,
        "temperature_c": temperature_c,
        "condition": condition,
        "hourly_forecast": hourly_forecast,
    }


def _first_condition_from_daily(data: dict[str, Any]) -> str | None:
    """Find the first weather description in the daily forecast blocks."""
    weather = data.get("weather")
    if not isinstance(weather, list):
        return None
    for day in weather:
        if not isinstance(day, dict):
            continue
        hourly = day.get("hourly")
        if not isinstance(hourly, list):
            continue
        for hour in hourly:
            if not isinstance(hour, dict):
                continue
            description = _first_description(hour.get("weatherDesc"))
            if description:
                return description
    return None


def _nearest_area_name(data: dict[str, Any]) -> str | None:
    """Best-effort extraction of a city name from wttr.in's nearest-area data."""
    nearest = data.get("nearest_area")
    if not isinstance(nearest, list) or not nearest or not isinstance(nearest[0], dict):
        return None
    area = nearest[0].get("areaName")
    if isinstance(area, list) and area and isinstance(area[0], dict):
        name = area[0].get("value")
        if isinstance(name, str) and name:
            return name
    return None


def fetch_weather(city: str, timeout: float = DEFAULT_TIMEOUT) -> dict[str, Any]:
    """Fetch and parse weather for ``city`` in one convenient call."""
    return parse_weather(fetch_weather_json(city, timeout), city)


def fetch_and_parse_weather(city: str, timeout: float = DEFAULT_TIMEOUT) -> dict[str, Any]:
    """Deprecated-compatible alias for :func:`fetch_weather`."""
    return fetch_weather(city, timeout)


def fetch_weather_data(city: str, timeout: float = DEFAULT_TIMEOUT) -> Any:
    """Fetch the raw provider response (kept as a convenience alias)."""
    return fetch_weather_json(city, timeout)


def parse_weather_data(data: Any, city: str | None = None) -> dict[str, Any]:
    """Parse a provider response (kept as a convenience alias)."""
    return parse_weather(data, city)


def get_weather(city: str, timeout: float = DEFAULT_TIMEOUT) -> dict[str, Any]:
    """Alias for :func:`fetch_weather` used by older GUI code."""
    return fetch_weather(city, timeout)


__all__ = [
    "DEFAULT_TIMEOUT",
    "fetch_weather",
    "fetch_weather_data",
    "fetch_weather_json",
    "fetch_and_parse_weather",
    "get_weather",
    "parse_weather",
    "parse_weather_data",
]