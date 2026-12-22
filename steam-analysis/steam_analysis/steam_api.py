"""Cliente y parser de la Steam Store API."""

from __future__ import annotations

from typing import Any

import requests

STEAM_API_URL = "https://store.steampowered.com/api/appdetails"


class SteamAPIError(Exception):
    """Error de red, HTTP o de formato al consultar Steam."""


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def parse_steam_appdetails(payload: dict, appid: int | str) -> dict:
    """Convierte la respuesta de appdetails en un dict estable para la UI."""
    key = str(appid)
    entry = _as_dict(payload.get(key) if isinstance(payload, dict) else None)
    if not entry.get("success"):
        return {
            "available": False,
            "reason": "not_found",
            "appid": int(appid) if str(appid).isdigit() else appid,
        }

    data = _as_dict(entry.get("data"))
    price_raw = data.get("price_overview")
    is_free = bool(data.get("is_free", False))
    metacritic = _as_dict(data.get("metacritic"))
    genres = _as_list(data.get("genres"))
    developers = _as_list(data.get("developers"))

    price_initial = None
    price_final = None
    discount_percent = 0
    price_status = "unavailable"
    price_fmt = "Sin precio disponible"

    if is_free:
        price_status = "free"
        price_fmt = "Gratuito"
        price_initial = 0.0
        price_final = 0.0
    elif isinstance(price_raw, dict) and price_raw:
        initial_cents = price_raw.get("initial")
        final_cents = price_raw.get("final")
        if initial_cents is None and final_cents is None:
            price_status = "unavailable"
        else:
            price_status = "paid"
            if initial_cents is not None:
                price_initial = float(initial_cents) / 100.0
            if final_cents is not None:
                price_final = float(final_cents) / 100.0
            if price_initial is None:
                price_initial = price_final
            if price_final is None:
                price_final = price_initial
            discount_percent = int(price_raw.get("discount_percent") or 0)
            price_fmt = price_raw.get("final_formatted") or (
                f"${price_final:.2f}" if price_final is not None else "Sin precio disponible"
            )

    genre_names = []
    for genre in genres:
        if isinstance(genre, dict) and genre.get("description"):
            genre_names.append(str(genre["description"]))
        elif isinstance(genre, str) and genre.strip():
            genre_names.append(genre.strip())

    developer_names = [str(name) for name in developers if name]

    return {
        "available": True,
        "reason": None,
        "appid": int(appid) if str(appid).isdigit() else appid,
        "name": data.get("name"),
        "description": data.get("short_description") or "",
        "header_image": data.get("header_image") or "",
        "genres": ", ".join(genre_names),
        "developers": ", ".join(developer_names),
        "is_free": is_free,
        "price_status": price_status,
        "price_initial": price_initial,
        "price_final": price_final,
        "price_actual": price_final,
        "discount_percent": discount_percent,
        "on_sale": bool(discount_percent) or (
            price_initial is not None
            and price_final is not None
            and price_final < price_initial
        ),
        "price_fmt": price_fmt,
        "metacritic": metacritic.get("score"),
        "website": data.get("website") or "",
        "steam_url": f"https://store.steampowered.com/app/{appid}",
    }


def fetch_steam_data(
    appid: int | str,
    *,
    get=requests.get,
    timeout: int = 8,
) -> dict:
    """Consulta Steam y lanza SteamAPIError ante fallos HTTP, red o 429."""
    try:
        response = get(
            STEAM_API_URL,
            params={"appids": appid, "cc": "us", "l": "en"},
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise SteamAPIError(f"No se pudo consultar Steam API: {exc}") from exc
    except ValueError as exc:
        raise SteamAPIError("Steam API devolvió una respuesta que no es JSON") from exc

    if not isinstance(payload, dict):
        raise SteamAPIError("Steam API devolvió un JSON inesperado")
    return parse_steam_appdetails(payload, appid)
