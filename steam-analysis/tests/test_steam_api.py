import pytest
import requests

from steam_analysis.steam_api import SteamAPIError, fetch_steam_data, parse_steam_appdetails


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self):
        return self._payload


def test_parse_paid_game_with_discount():
    payload = {
        "10": {
            "success": True,
            "data": {
                "name": "Alpha",
                "short_description": "Desc",
                "header_image": "http://img",
                "is_free": False,
                "price_overview": {
                    "initial": 1999,
                    "final": 999,
                    "discount_percent": 50,
                    "final_formatted": "$9.99",
                },
                "genres": [{"description": "Action"}, {"description": "Indie"}],
                "developers": ["Studio A"],
                "metacritic": {"score": 88},
            },
        }
    }
    parsed = parse_steam_appdetails(payload, 10)
    assert parsed["available"] is True
    assert parsed["price_status"] == "paid"
    assert parsed["price_initial"] == 19.99
    assert parsed["price_final"] == 9.99
    assert parsed["on_sale"] is True
    assert parsed["genres"] == "Action, Indie"
    assert parsed["metacritic"] == 88


def test_parse_free_game_and_missing_price():
    free_payload = {
        "30": {
            "success": True,
            "data": {"name": "Free", "is_free": True, "genres": None, "metacritic": None},
        }
    }
    free = parse_steam_appdetails(free_payload, 30)
    assert free["price_status"] == "free"
    assert free["price_fmt"] == "Gratuito"
    assert free["genres"] == ""
    assert free["metacritic"] is None

    missing_payload = {
        "40": {
            "success": True,
            "data": {"name": "No Price", "is_free": False},
        }
    }
    missing = parse_steam_appdetails(missing_payload, 40)
    assert missing["price_status"] == "unavailable"
    assert missing["price_fmt"] == "Sin precio disponible"
    assert missing["is_free"] is False


def test_fetch_raises_on_http_and_network_errors():
    def http_get(*_args, **_kwargs):
        return FakeResponse({}, status_code=429)

    with pytest.raises(SteamAPIError):
        fetch_steam_data(10, get=http_get)

    def boom(*_args, **_kwargs):
        raise requests.ConnectionError("offline")

    with pytest.raises(SteamAPIError):
        fetch_steam_data(10, get=boom)


def test_fetch_parses_successful_payload():
    payload = {
        "10": {
            "success": True,
            "data": {
                "name": "Alpha",
                "is_free": False,
                "price_overview": {"initial": 1000, "final": 1000, "discount_percent": 0},
            },
        }
    }

    def ok_get(*_args, **_kwargs):
        return FakeResponse(payload)

    parsed = fetch_steam_data(10, get=ok_get)
    assert parsed["name"] == "Alpha"
    assert parsed["price_initial"] == 10.0
