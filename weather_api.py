"""
Погодное API: OpenWeatherMap + мок, кеш в api_cache (TTL 30 мин).
Ключ: переменная окружения OPENWEATHER_API_KEY.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from typing import Any, Optional

OPENWEATHER_API_KEY: str = os.environ.get("OPENWEATHER_API_KEY", "").strip()
OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
OPENWEATHER_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"

# Координаты популярных вахтовых локаций (для мока и подсказки)
CITY_COORDS = {
    "москва": (55.7558, 37.6173),
    "тюмень": (57.1522, 65.5272),
    "сургут": (61.2500, 73.4167),
    "ноябрьск": (63.1930, 75.4370),
    "новый уренгой": (66.0833, 76.6333),
    "ямбург": (67.9167, 75.3000),
    "надым": (65.5333, 72.5167),
    "салехард": (66.5300, 66.6020),
    "екатеринбург": (56.8389, 60.6057),
    "сыктывкар": (61.6764, 50.8099),
    "уфа": (54.7388, 55.9721),
    "красноярск": (56.0153, 92.8932),
    "новосибирск": (55.0084, 82.9357),
}

WEATHER_RU = {
    "Clear": "Ясно",
    "Clouds": "Облачно",
    "Rain": "Дождь",
    "Drizzle": "Морось",
    "Thunderstorm": "Гроза",
    "Snow": "Снег",
    "Mist": "Туман",
    "Fog": "Туман",
    "Haze": "Дымка",
    "Smoke": "Дым",
    "Dust": "Пыль",
    "Sand": "Песчаная буря",
    "Ash": "Пепел",
    "Squall": "Шквал",
    "Tornado": "Торнадо",
}


def is_openweather_enabled() -> bool:
    return bool(OPENWEATHER_API_KEY)


def get_weather(city: str) -> Optional[dict]:
    """
    Текущая погода по названию города.
    Возвращает dict или None при ошибке.
    """
    city = (city or "").strip()
    if not city:
        return None

    key = _cache_key("current", city)
    cached = _load_cache(key)
    if cached is not None:
        return cached

    data: Optional[dict] = None
    if OPENWEATHER_API_KEY:
        try:
            data = _openweather_current(city)
        except Exception as e:
            print(f"[weather_api] OpenWeather error: {e}")
            data = None

    if data is None:
        data = _mock_weather(city)

    if data:
        _save_cache(key, data, ttl_minutes=30)
    return data


def get_weather_by_coords(lat: float, lon: float, label: str = "") -> Optional[dict]:
    """Текущая погода по координатам."""
    key = _cache_key("coords", f"{lat:.3f},{lon:.3f}")
    cached = _load_cache(key)
    if cached is not None:
        return cached

    data: Optional[dict] = None
    if OPENWEATHER_API_KEY:
        try:
            data = _openweather_coords(lat, lon)
        except Exception as e:
            print(f"[weather_api] OpenWeather coords error: {e}")
            data = None

    if data is None:
        data = _mock_weather(label or f"{lat:.2f},{lon:.2f}")

    if data:
        _save_cache(key, data, ttl_minutes=30)
    return data


def format_weather_label(w: Optional[dict]) -> str:
    """Короткая строка для UI: «−12°C, облачно, ветер 4 м/с»."""
    if not w:
        return "нет данных"
    temp = w.get("temp")
    desc = w.get("description_ru") or w.get("description") or "—"
    wind = w.get("wind_speed")
    parts = []
    if temp is not None:
        try:
            parts.append(f"{int(round(float(temp)))}°C")
        except (TypeError, ValueError):
            parts.append(f"{temp}°C")
    parts.append(str(desc))
    if wind is not None:
        try:
            parts.append(f"ветер {float(wind):.0f} м/с")
        except (TypeError, ValueError):
            pass
    return ", ".join(parts)


def clear_weather_cache() -> int:
    """Удалить записи кеша погоды. Возвращает число удалённых строк."""
    try:
        from db import db_cursor
        with db_cursor() as cur:
            cur.execute("DELETE FROM api_cache WHERE source = 'weather'")
            return cur.rowcount or 0
    except Exception:
        return 0


# ---------------------------------------------------------------------------
# Внутренние функции
# ---------------------------------------------------------------------------

def _cache_key(kind: str, city: str) -> str:
    raw = f"weather|{kind}|{city.lower().strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _load_cache(key: str) -> Optional[dict]:
    try:
        from db import db_cursor
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT payload FROM api_cache
                WHERE source = 'weather' AND cache_key = %s
                  AND expires_at > NOW() AND status = 'fresh'
                LIMIT 1
                """,
                (key,),
            )
            row = cur.fetchone()
            if not row:
                return None
            payload = row["payload"]
            return json.loads(payload) if isinstance(payload, str) else payload
    except Exception:
        return None


def _save_cache(key: str, data: dict, ttl_minutes: int = 30) -> None:
    try:
        from db import db_cursor
        expires = datetime.now() + timedelta(minutes=ttl_minutes)
        payload = json.dumps(data, ensure_ascii=False, default=str)
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO api_cache (source, cache_key, payload, fetched_at, expires_at, status)
                VALUES ('weather', %s, %s, NOW(), %s, 'fresh')
                ON DUPLICATE KEY UPDATE
                    payload = VALUES(payload),
                    fetched_at = NOW(),
                    expires_at = VALUES(expires_at),
                    status = 'fresh'
                """,
                (key, payload, expires),
            )
    except Exception:
        pass


def _normalize(name: str) -> str:
    return (name or "").strip().lower().replace("ё", "е")


def _openweather_current(city: str) -> Optional[dict]:
    params = {
        "q": city,
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
        "lang": "ru",
    }
    url = f"{OPENWEATHER_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "VahtaOnline/1.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    return _parse_owm(raw, city)


def _openweather_coords(lat: float, lon: float) -> Optional[dict]:
    params = {
        "lat": lat,
        "lon": lon,
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
        "lang": "ru",
    }
    url = f"{OPENWEATHER_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "VahtaOnline/1.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    return _parse_owm(raw, raw.get("name") or f"{lat},{lon}")


def _parse_owm(raw: dict, fallback_name: str) -> dict:
    main = raw.get("main") or {}
    wind = raw.get("wind") or {}
    weather0 = (raw.get("weather") or [{}])[0]
    main_en = weather0.get("main") or ""
    desc = weather0.get("description") or main_en
    return {
        "city": raw.get("name") or fallback_name,
        "temp": main.get("temp"),
        "feels_like": main.get("feels_like"),
        "humidity": main.get("humidity"),
        "pressure": main.get("pressure"),
        "wind_speed": wind.get("speed"),
        "description": desc,
        "description_ru": WEATHER_RU.get(main_en, desc),
        "icon": weather0.get("icon"),
        "source": "openweathermap",
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def _mock_weather(city: str) -> dict:
    """Локальная заглушка, если ключа нет или API недоступен."""
    key = _normalize(city)
    # Более «северные» города — холоднее
    northern = any(x in key for x in ("уренгой", "ямбург", "ноябрьск", "надым", "салехард", "сургут"))
    if northern:
        temp = random.uniform(-35, -5)
    elif any(x in key for x in ("тюмень", "екатеринбург", "сыктывкар")):
        temp = random.uniform(-20, 5)
    else:
        temp = random.uniform(-10, 15)

    conditions = [
        ("Clear", "ясно"),
        ("Clouds", "облачно"),
        ("Clouds", "пасмурно"),
        ("Snow", "снег"),
        ("Mist", "туман"),
    ]
    main_en, desc_ru = random.choice(conditions)
    if temp > 2 and main_en == "Snow":
        main_en, desc_ru = "Clouds", "облачно"

    return {
        "city": city.title() if city else "—",
        "temp": round(temp, 1),
        "feels_like": round(temp - random.uniform(0, 4), 1),
        "humidity": random.randint(40, 90),
        "pressure": random.randint(740, 770),
        "wind_speed": round(random.uniform(1, 12), 1),
        "description": desc_ru,
        "description_ru": desc_ru,
        "icon": None,
        "source": "mock_weather",
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
