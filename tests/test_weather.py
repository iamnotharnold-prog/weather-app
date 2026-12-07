import pytest
import requests
from unittest.mock import patch, MagicMock

from src.weather_service import fetch_weather, parse_weather, DEFAULT_TIMEOUT, CityNotFoundError

# Sample payload similar to wttr.in
SAMPLE = {
    "current_condition": [
        {"tempC": "23", "weatherDesc": [{"value": "Partly cloudy"}]}
    ],
    "weather": [
        {
            "hourly": [
                {"time": "0", "tempC": "22", "weatherDesc": [{"value": "Partly cloudy"}]},
                {"time": "100", "tempC": "23", "weatherDesc": [{"value": "Cloudy"}]},
                {"time": "200", "tempC": "24", "weatherDesc": [{"value": "Rain"}]},
            ]
        }
    ],
}

# Test valid city
@patch.object(requests, "get")
def test_fetch_weather_valid(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = SAMPLE
    mock_resp.raise_for_status.return_value = None
    mock_get.return_value = mock_resp

    result = fetch_weather("London")
    mock_get.assert_called_once_with("https://wttr.in/London?format=j1", timeout=DEFAULT_TIMEOUT)
    assert result["city"] == "London"
    assert result["temperature_c"] == 23.0
    assert result["condition"] == "Partly cloudy"
    assert len(result["hourly_forecast"]) == 3
    assert result["hourly_forecast"][0] == {"time": "0", "temperature_c": 22.0}

# Test 404 city
@patch.object(requests, "get")
def test_fetch_weather_not_found(mock_get):
    mock_resp = MagicMock()
    mock_resp.raise_for_status.side_effect = requests.exceptions.HTTPError("404")
    mock_get.return_value = mock_resp

    with pytest.raises(CityNotFoundError, match="City not found"):
        fetch_weather("NonExistentCity")

# Test network timeout
@patch.object(requests, "get", side_effect=requests.exceptions.Timeout)
def test_fetch_weather_timeout(mock_get):
    with pytest.raises(RuntimeError, match="timed out"):
        fetch_weather("London")

# Test parse handles non-dict payload
def test_parse_non_dict():
    result = parse_weather(["oops"], "London")
    assert result == {
        "city": "London",
        "temperature_c": None,
        "condition": None,
        "hourly_forecast": [],
    }
