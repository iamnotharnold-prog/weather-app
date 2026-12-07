"""
Deprecated compatibility module.

The actual weather fetching and parsing logic now lives in
``weather_service.py``.  This module is kept so existing imports (including
the GUI) continue to work, but it no longer performs network access when it is
imported.
"""

from __future__ import annotations

import requests  # re-exported for callers that patch weather_client.requests

try:
    # Preferred when this file is imported directly (for example with src/ on
    # sys.path, as the GUI does when launched as a script).
    from weather_service import (
        fetch_and_parse_weather as _fetch_and_parse_weather,
    )
except ImportError:  # pragma: no cover - depends on how the package is imported
    # Fallback for package-style imports (for example ``python -m src.gui``).
    from src.weather_service import (  # type: ignore[no-redef]
        fetch_and_parse_weather as _fetch_and_parse_weather,
    )


def fetch_and_parse_weather(city: str, timeout: float = 5.0) -> dict:
    """Fetch and parse weather, forwarding to :mod:`weather_service`."""
    return _fetch_and_parse_weather(city, timeout)


def fetch_weather(city: str, timeout: float = 5.0) -> dict:
    """Deprecated wrapper that forwards to :func:`fetch_and_parse_weather`."""
    return fetch_and_parse_weather(city, timeout)


def get_weather(city: str, timeout: float = 5.0) -> dict:
    """Alias for :func:`fetch_weather` used by older GUI code."""
    return fetch_weather(city, timeout)


__all__ = [
    "fetch_and_parse_weather",
    "fetch_weather",
    "get_weather",
]


