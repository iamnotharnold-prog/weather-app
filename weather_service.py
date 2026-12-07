"""
Root-level convenience import for the weather service.

The implementation lives in ``src/weather_service.py`` so it fits the existing
``src`` layout.  This module lets callers import ``weather_service`` directly
from the repository root as well.
"""

from __future__ import annotations

import requests  # re-exported for callers that patch weather_service.requests

from src.weather_service import (  # noqa: F401
    DEFAULT_TIMEOUT,
    fetch_and_parse_weather,
    fetch_weather,
    fetch_weather_data,
    fetch_weather_json,
    get_weather,
    parse_weather,
    parse_weather_data,
)

__all__ = [
    "DEFAULT_TIMEOUT",
    "fetch_and_parse_weather",
    "fetch_weather",
    "fetch_weather_data",
    "fetch_weather_json",
    "get_weather",
    "parse_weather",
    "parse_weather_data",
]