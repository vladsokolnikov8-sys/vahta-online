"""
Транспортное API: мок + опционально Яндекс.Расписания, кеш в api_cache (TTL 45 мин).
Ключ: переменная окружения YANDEX_RASP_API_KEY.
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
from typing import Optional

TRANSPORT_PLANE = "plane"
TRANSPORT_TRAIN = "train"
TRANSPORT_BUS = "bus"

YANDEX_RASP_API_KEY: str = os.environ.get("YANDEX_RASP_API_KEY", "").strip()
YANDEX_SEARCH_URL = "https://api.rasp.yandex.net/v3.0/search/"
YANDEX_SUGGEST_URL = "https://suggests.rasp.yandex.net/all_suggests"

POPULAR_ROUTES = [
    ("Москва", "Ноябрьск"),
    ("Москва", "Сургут"),
    ("Москва", "Ямбург"),
    ("Москва", "Новый Уренгой"),
    ("Тюмень", "Ямбург"),
    ("Тюмень", "Ноябрьск"),
    ("Сургут", "Москва"),
    ("Ноябрьск", "Тюмень"),
    ("Ноябрьск", "Москва"),
    ("Екатеринбург", "Ноябрьск"),
    ("Сыктывкар", "Набережные Челны"),
    ("Москва", "Сыктывкар"),
]

CITY_CODES = {
    "москва": "c213", "санкт-петербург": "c2", "спб": "c2", "тюмень": "c55",
    "екатеринбург": "c54", "новосибирск": "c65", "ноябрьск": "c11162",
    "сургут": "c11118", "новый уренгой": "c11132", "надым": "c11122",
    "салехард": "c11131", "уфа": "c172", "казань": "c43", "пермь": "c50",
    "омск": "c66", "красноярск": "c62", "сыктывкар": "c19",
    "набережные челны": "c236", "челябинск": "c56", "самара": "c51",
    "нижний новгород": "c47", "ямбург": "c11132",
}

CARRIERS = {
    TRANSPORT_PLANE: ["Аэрофлот", "S7", "Utair", "Ямал", "NordStar"],
    TRANSPORT_TRAIN: ["РЖД / ТКС", "РЖД", "ТКС"],
    TRANSPORT_BUS: ["Автобусный перевозчик", "СеверАвто", "ЯмалТранс"],
}
FLIGHT_PREFIX = {
    TRANSPORT_PLANE: ["SU", "S7", "UT", "YC", "Y7"],
    TRANSPORT_TRAIN: ["№-", "А-", "ТК-"],
    TRANSPORT_BUS: ["МАЗ-", "НЕФАЗ-", "ПАЗ-"],
}
BASE_PRICES = {
    TRANSPORT_PLANE: (4500, 18000),
    TRANSPORT_TRAIN: (2500, 6500),
    TRANSPORT_BUS: (900, 2500),
}
DURATION_H = {
    TRANSPORT_PLANE: (2.5, 5.5),
    TRANSPORT_TRAIN: (18.0, 28.0),
    TRANSPORT_BUS: (12.0, 20.0),
}
YANDEX_TRANSPORT = {
    TRANSPORT_PLANE: "plane",
    TRANSPORT_TRAIN: "train",
    TRANSPORT_BUS: "bus",
}


def get_popular_routes():
    return list(POPULAR_ROUTES)


def is_yandex_enabled() -> bool:
    return bool(YANDEX_RASP_API_KEY)


def search_transport(transport: str, from_city: str, to_city: str, date_str: str) -> list[dict]:
    transport = (transport or "").strip().lower()
    if transport not in (TRANSPORT_PLANE, TRANSPORT_TRAIN, TRANSPORT_BUS):
        transport = TRANSPORT_PLANE
    from_city = (from_city or "").strip()
    to_city = (to_city or "").strip()
    date_str = (date_str or "").strip()
    if not from_city or not to_city or not date_str:
        return []

    key = _cache_key(transport, from_city, to_city, date_str)
    cached = _load_cache(key)
    if cached is not None:
        return cached

    options: list[dict] = []
    if YANDEX_RASP_API_KEY:
        try:
            options = _yandex_search(transport, from_city, to_city, date_str)
        except Exception as e:
            print(f"[transport_api] Yandex error: {e}")
            options = []
    if not options:
        options = _generate_options(transport, from_city, to_city, date_str)
    _save_cache(key, options)
    return options


def format_option_label(opt: dict) -> str:
    if not opt:
        return "—"
    raw = opt.get("price")
    try:
        if raw is None or raw == "" or float(raw) <= 0:
            price_s = "цена по запросу"
        else:
            price_s = f"{int(float(raw)):,} ₽".replace(",", " ")
    except (TypeError, ValueError):
        price_s = "цена по запросу"
    dep = (opt.get("depart_at") or "")[:16].replace("T", " ")
    carrier = opt.get("carrier") or ""
    seats = opt.get("seats_left")
    seats_s = f" · мест {seats}" if seats is not None else ""
    return f"{opt.get('flight_no', '—')} · {carrier} · {dep} · {price_s}{seats_s}"


def clear_transport_cache() -> int:
    try:
        from db import db_cursor
        with db_cursor() as cur:
            cur.execute("DELETE FROM api_cache WHERE source = 'transport'")
            return cur.rowcount or 0
    except Exception:
        return 0


def _cache_key(transport, from_city, to_city, date_str) -> str:
    raw = f"{transport}|{from_city.lower()}|{to_city.lower()}|{date_str}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _load_cache(key: str):
    try:
        from db import db_cursor
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT payload FROM api_cache
                WHERE source = 'transport' AND cache_key = %s
                  AND expires_at > NOW() AND status = 'fresh' LIMIT 1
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


def _save_cache(key: str, options: list, ttl_minutes: int = 45) -> None:
    try:
        from db import db_cursor
        expires = datetime.now() + timedelta(minutes=ttl_minutes)
        payload = json.dumps(options, ensure_ascii=False, default=str)
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO api_cache (source, cache_key, payload, fetched_at, expires_at, status)
                VALUES ('transport', %s, %s, NOW(), %s, 'fresh')
                ON DUPLICATE KEY UPDATE payload=VALUES(payload), fetched_at=NOW(),
                    expires_at=VALUES(expires_at), status='fresh'
                """,
                (key, payload, expires),
            )
    except Exception:
        pass


def _generate_options(transport, from_city, to_city, date_str, count=5) -> list[dict]:
    carriers = CARRIERS.get(transport, ["Перевозчик"])
    prefixes = FLIGHT_PREFIX.get(transport, ["XX"])
    price_lo, price_hi = BASE_PRICES.get(transport, (1000, 5000))
    dur_lo, dur_hi = DURATION_H.get(transport, (5.0, 15.0))
    try:
        base_date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        base_date = datetime.now() + timedelta(days=1)
    options = []
    used = set()
    for i in range(count):
        carrier = random.choice(carriers)
        prefix = random.choice(prefixes)
        num = random.randint(100, 999) if transport == TRANSPORT_PLANE else random.randint(100, 799)
        flight_no = f"{prefix}{num}"
        hour = random.randint(5, 22)
        minute = random.choice([0, 10, 15, 20, 30, 40, 45, 50])
        depart = base_date.replace(hour=hour, minute=minute, second=0)
        if depart.strftime("%H:%M") in used:
            depart += timedelta(minutes=30)
        used.add(depart.strftime("%H:%M"))
        duration = round(random.uniform(dur_lo, dur_hi), 1)
        arrive = depart + timedelta(hours=duration)
        price = max(50, int(random.randint(price_lo, price_hi) / 50) * 50)
        options.append({
            "transport": transport,
            "flight_no": flight_no,
            "carrier": carrier,
            "from_city": from_city,
            "to_city": to_city,
            "depart_at": depart.strftime("%Y-%m-%d %H:%M:%S"),
            "arrive_at": arrive.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_h": duration,
            "price": price,
            "currency": "RUB",
            "seats_left": random.randint(3, 48),
            "external_id": f"{transport[:2].upper()}-{flight_no}-{date_str.replace('-', '')}-{i}",
            "source": "mock_transport_api",
        })
    options.sort(key=lambda o: o["price"])
    return options


def _normalize_city(name: str) -> str:
    return (name or "").strip().lower().replace("ё", "е")


def _resolve_yandex_code(city_name: str) -> Optional[str]:
    key = _normalize_city(city_name)
    if key in CITY_CODES:
        return CITY_CODES[key]
    try:
        params = urllib.parse.urlencode({"format": "old", "part": city_name})
        req = urllib.request.Request(
            f"{YANDEX_SUGGEST_URL}?{params}",
            headers={"User-Agent": "VahtaOnline/1.0"},
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if isinstance(data, list):
            for item in data:
                if isinstance(item, list) and len(item) >= 2 and isinstance(item[1], str):
                    if item[1].startswith(("c", "s")):
                        return item[1]
    except Exception:
        pass
    return None


def _yandex_search(transport, from_city, to_city, date_str, limit=10) -> list[dict]:
    if not YANDEX_RASP_API_KEY:
        return []
    from_code = _resolve_yandex_code(from_city)
    to_code = _resolve_yandex_code(to_city)
    if not from_code or not to_code:
        return []
    y_type = YANDEX_TRANSPORT.get(transport, "plane")
    params = {
        "apikey": YANDEX_RASP_API_KEY,
        "format": "json",
        "lang": "ru_RU",
        "from": from_code,
        "to": to_code,
        "date": date_str,
        "transport_types": y_type,
        "limit": str(limit),
    }
    url = f"{YANDEX_SEARCH_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "VahtaOnline/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    options = []
    for i, seg in enumerate(data.get("segments") or []):
        try:
            thread = seg.get("thread") or {}
            carrier_obj = thread.get("carrier") or {}
            carrier = carrier_obj.get("title") or thread.get("title") or "—"
            flight_no = thread.get("number") or thread.get("short_title") or thread.get("title") or f"R{i+1}"
            dep = (seg.get("departure") or "").replace("T", " ")[:19]
            arr = (seg.get("arrival") or "").replace("T", " ")[:19]
            duration_sec = seg.get("duration")
            duration_h = round(duration_sec / 3600.0, 1) if duration_sec else None
            price = None
            places = (seg.get("tickets_info") or {}).get("places") or []
            prices = [p.get("price", {}).get("whole") for p in places if p.get("price")]
            prices = [p for p in prices if p is not None]
            if prices:
                price = int(min(prices))
            options.append({
                "transport": transport,
                "flight_no": str(flight_no),
                "carrier": carrier,
                "from_city": (seg.get("from") or {}).get("title") or from_city,
                "to_city": (seg.get("to") or {}).get("title") or to_city,
                "depart_at": dep,
                "arrive_at": arr,
                "duration_h": duration_h,
                "price": price,
                "currency": "RUB",
                "seats_left": None,
                "external_id": thread.get("uid") or f"YANDEX-{flight_no}-{date_str}-{i}",
                "source": "yandex_rasp",
            })
        except Exception:
            continue
    options.sort(key=lambda o: (o["price"] is None, o["price"] or 0))
    return options
