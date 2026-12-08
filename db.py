"""
Подключение к БД vahta-online, настройки, аутентификация и выборки.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Iterator, Optional
import json
import secrets

import bcrypt
import pyotp
import pymysql
from pymysql.cursors import DictCursor

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path as _Path

_LOG_DIR = _Path(__file__).resolve().parent / "logs"
_LOG_DIR.mkdir(exist_ok=True)
_logger = logging.getLogger("vahta")
if not _logger.handlers:
    _logger.setLevel(logging.INFO)
    _fh = RotatingFileHandler(
        _LOG_DIR / "app.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    _fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    _logger.addHandler(_fh)


def app_log(level: str, message: str, **extra) -> None:
    """Запись в logs/app.log с ротацией."""
    msg = message if not extra else f"{message} | {extra}"
    getattr(_logger, level.lower(), _logger.info)(msg)


# --- Настройки MySQL (при необходимости измените) ---
DB_HOST = "127.0.0.1"
DB_PORT = 8889
DB_USER = "root"
DB_PASSWORD = "root"  # замените на свой пароль
DB_NAME = "vahta-online"
DB_CHARSET = "utf8mb4"
DB_CONNECT_TIMEOUT = 5


@dataclass
class AuthUser:
    id: int
    login: str
    email: Optional[str]
    full_name: str
    role_id: int
    role_code: str
    role_name: str
    totp_enabled: bool
    is_blocked: bool
    totp_secret: Optional[str] = None

    @property
    def is_admin(self) -> bool:
        return self.role_code == "admin"


def get_connection(autocommit: bool = True) -> pymysql.Connection:
    """Создать новое соединение с MySQL."""
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset=DB_CHARSET,
        cursorclass=DictCursor,
        connect_timeout=DB_CONNECT_TIMEOUT,
        autocommit=autocommit,
    )


@contextmanager
def db_cursor() -> Iterator[Any]:
    """Контекстный менеджер: соединение + курсор."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            yield cur
    finally:
        conn.close()


def check_connection() -> tuple[bool, str]:
    """Проверить доступность БД. Возвращает (ok, сообщение)."""
    try:
        with db_cursor() as cur:
            cur.execute("SELECT 1 AS ok")
            cur.fetchone()
        return True, "OK"
    except Exception as e:
        return False, str(e)


def authenticate(login: str, password: str) -> Optional[AuthUser]:
    """
    Проверка логина/пароля.
    Возвращает AuthUser или None при ошибке/неверных данных.
    """
    login = (login or "").strip()
    if not login or not password:
        return None

    sql = """
        SELECT
            u.id, u.login, u.email, u.password_hash, u.full_name,
            u.role_id, u.totp_enabled, u.is_blocked, u.totp_secret,
            r.code AS role_code, r.name AS role_name
        FROM users u
        JOIN roles r ON r.id = u.role_id
        WHERE u.login = %s
        LIMIT 1
    """
    try:
        with db_cursor() as cur:
            cur.execute(sql, (login,))
            row = cur.fetchone()
    except Exception:
        return None

    if not row:
        return None
    if row.get("is_blocked"):
        return None

    stored = row["password_hash"]
    if isinstance(stored, str):
        stored_b = stored.encode("utf-8")
    else:
        stored_b = stored

    try:
        if not bcrypt.checkpw(password.encode("utf-8"), stored_b):
            _bump_failed(row["id"])
            return None
    except Exception:
        return None

    _reset_failed_and_login(row["id"])

    return AuthUser(
        id=int(row["id"]),
        login=row["login"],
        email=row.get("email"),
        full_name=row["full_name"],
        role_id=int(row["role_id"]),
        role_code=row["role_code"],
        role_name=row["role_name"],
        totp_enabled=bool(row.get("totp_enabled")),
        is_blocked=bool(row.get("is_blocked")),
        totp_secret=row.get("totp_secret"),
    )


def _bump_failed(user_id: int) -> None:
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE users SET failed_attempts = failed_attempts + 1 WHERE id = %s",
                (user_id,),
            )
    except Exception:
        pass


def _reset_failed_and_login(user_id: int) -> None:
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET failed_attempts = 0, last_login_at = NOW()
                WHERE id = %s
                """,
                (user_id,),
            )
    except Exception:
        pass


def fetch_dashboard_stats() -> dict:
    """Агрегаты для дашборда администратора."""
    stats = {
        "active_shifts": 0,
        "on_shift": 0,
        "tickets_today": 0,
        "med_expiring": 0,
    }
    try:
        with db_cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS c FROM shifts WHERE status IN ('new','in_progress')"
            )
            stats["active_shifts"] = int(cur.fetchone()["c"])

            cur.execute(
                "SELECT COUNT(*) AS c FROM shifts WHERE status = 'in_progress'"
            )
            stats["on_shift"] = int(cur.fetchone()["c"])

            cur.execute(
                """
                SELECT COUNT(*) AS c FROM tickets
                WHERE DATE(depart_at) = CURDATE()
                """
            )
            stats["tickets_today"] = int(cur.fetchone()["c"])

            cur.execute(
                """
                SELECT COUNT(*) AS c FROM med_checks
                WHERE valid_until BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 14 DAY)
                  AND result = 'fit'
                """
            )
            stats["med_expiring"] = int(cur.fetchone()["c"])
    except Exception:
        pass
    return stats


# ---------------------------------------------------------------------------
# Выборки для экранов
# ---------------------------------------------------------------------------

STATUS_SHIFT_RU = {
    "new": "Новая",
    "in_progress": "В работе",
    "done": "Заверш.",
    "cancelled": "Отмена",
}
STATUS_TICKET_RU = {
    "booked": "Бронь",
    "paid": "Оплачен",
    "used": "Использован",
    "cancelled": "Отмена",
}
STATUS_MED_RU = {
    "fit": "Годен",
    "unfit": "Не годен",
    "pending": "Ожидает",
}
STATUS_VAH_RU = {
    "active": "Активен",
    "vacation": "Отпуск",
    "fired": "Уволен",
}


def _fmt_date(d) -> str:
    if d is None:
        return "—"
    if isinstance(d, datetime):
        return d.strftime("%d.%m.%Y")
    if isinstance(d, date):
        return d.strftime("%d.%m.%Y")
    return str(d)


def _fmt_period(start, end) -> str:
    return f"{_fmt_date(start)}–{_fmt_date(end)}"


def resolve_vahrovik_id(user: AuthUser) -> Optional[int]:
    """Связать пользователя с вахтовиком по ФИО или email (для личного кабинета)."""
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT id FROM vahroviki
                WHERE deleted_at IS NULL
                  AND (full_name = %s OR email = %s)
                LIMIT 1
                """,
                (user.full_name, user.email or ""),
            )
            row = cur.fetchone()
            return int(row["id"]) if row else None
    except Exception:
        return None


def fetch_recent_shifts(limit: int = 10, vahrovik_id: Optional[int] = None) -> list[dict]:
    """Список смен с ФИО и локацией."""
    sql = """
        SELECT s.id, s.vahrovik_id, v.full_name, l.name AS location,
               s.start_date, s.end_date, s.status,
               sch.name AS schedule_name
        FROM shifts s
        JOIN vahroviki v ON v.id = s.vahrovik_id
        JOIN locations l ON l.id = s.location_id
        LEFT JOIN shift_schedule ss ON ss.shift_id = s.id
        LEFT JOIN schedules sch ON sch.id = ss.schedule_id
        WHERE 1=1
    """
    params: list[Any] = []
    if vahrovik_id is not None:
        sql += " AND s.vahrovik_id = %s"
        params.append(vahrovik_id)
    sql += " ORDER BY s.start_date DESC LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "vahrovik_id": r["vahrovik_id"],
                    "full_name": r["full_name"],
                    "location": r["location"],
                    "start_date": r["start_date"],
                    "end_date": r["end_date"],
                    "period": _fmt_period(r["start_date"], r["end_date"]),
                    "status": r["status"],
                    "status_ru": STATUS_SHIFT_RU.get(r["status"], r["status"]),
                    "schedule_name": r.get("schedule_name") or "—",
                    "is_new": r["status"] == "new",
                }
            )
        return out
    except Exception:
        return []


def fetch_shift_by_id(shift_id: int) -> Optional[dict]:
    """Детали одной смены."""
    sql = """
        SELECT s.id, s.vahrovik_id, v.full_name, l.name AS location,
               s.start_date, s.end_date, s.status,
               sch.name AS schedule_name, sch.days_on, sch.days_off
        FROM shifts s
        JOIN vahroviki v ON v.id = s.vahrovik_id
        JOIN locations l ON l.id = s.location_id
        LEFT JOIN shift_schedule ss ON ss.shift_id = s.id
        LEFT JOIN schedules sch ON sch.id = ss.schedule_id
        WHERE s.id = %s
        LIMIT 1
    """
    try:
        with db_cursor() as cur:
            cur.execute(sql, (shift_id,))
            r = cur.fetchone()
        if not r:
            return None
        return {
            "id": r["id"],
            "vahrovik_id": r["vahrovik_id"],
            "full_name": r["full_name"],
            "location": r["location"],
            "start_date": r["start_date"],
            "end_date": r["end_date"],
            "period": f"{_fmt_date(r['start_date'])} — {_fmt_date(r['end_date'])}",
            "status": r["status"],
            "status_ru": STATUS_SHIFT_RU.get(r["status"], r["status"]),
            "schedule_name": r.get("schedule_name") or "—",
            "days_on": r.get("days_on"),
            "days_off": r.get("days_off"),
        }
    except Exception:
        return None


def fetch_vahroviki(search: str = "", limit: int = 50) -> list[dict]:
    sql = """
        SELECT v.id, v.full_name, v.personnel_no, v.phone, v.email, v.status,
               (SELECT m.valid_until FROM med_checks m
                WHERE m.vahrovik_id = v.id AND m.result = 'fit'
                ORDER BY m.valid_until DESC LIMIT 1) AS med_until
        FROM vahroviki v
        WHERE v.deleted_at IS NULL
    """
    params: list[Any] = []
    if search.strip():
        sql += " AND (v.full_name LIKE %s OR v.personnel_no LIKE %s)"
        q = f"%{search.strip()}%"
        params.extend([q, q])
    sql += " ORDER BY v.full_name LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "full_name": r["full_name"],
                    "personnel_no": r["personnel_no"],
                    "phone": r.get("phone"),
                    "email": r.get("email"),
                    "status": r["status"],
                    "status_ru": STATUS_VAH_RU.get(r["status"], r["status"]),
                    "med_until": _fmt_date(r.get("med_until")),
                }
            )
        return out
    except Exception:
        return []


def fetch_tickets(vahrovik_id: Optional[int] = None, limit: int = 50) -> list[dict]:
    sql = """
        SELECT t.id, t.vahrovik_id, v.full_name, t.transport, t.flight_no,
               t.depart_at, t.arrive_at, t.from_city, t.to_city, t.price, t.status
        FROM tickets t
        JOIN vahroviki v ON v.id = t.vahrovik_id
        WHERE 1=1
    """
    params: list[Any] = []
    if vahrovik_id is not None:
        sql += " AND t.vahrovik_id = %s"
        params.append(vahrovik_id)
    sql += " ORDER BY t.depart_at DESC LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            route = f"{r.get('from_city') or '?'}→{r.get('to_city') or '?'}"
            out.append(
                {
                    "id": r["id"],
                    "full_name": r["full_name"],
                    "transport": r["transport"],
                    "flight_no": r.get("flight_no") or "—",
                    "route": route,
                    "depart_at": r["depart_at"],
                    "status": r["status"],
                    "status_ru": STATUS_TICKET_RU.get(r["status"], r["status"]),
                    "price": r.get("price"),
                }
            )
        return out
    except Exception:
        return []


def fetch_med_checks(vahrovik_id: Optional[int] = None, limit: int = 50) -> list[dict]:
    sql = """
        SELECT m.id, m.vahrovik_id, v.full_name, m.check_date, m.valid_until,
               m.result, m.doctor, m.notes
        FROM med_checks m
        JOIN vahroviki v ON v.id = m.vahrovik_id
        WHERE 1=1
    """
    params: list[Any] = []
    if vahrovik_id is not None:
        sql += " AND m.vahrovik_id = %s"
        params.append(vahrovik_id)
    sql += " ORDER BY m.valid_until DESC LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "full_name": r["full_name"],
                    "check_date": _fmt_date(r["check_date"]),
                    "valid_until": _fmt_date(r["valid_until"]),
                    "result": r["result"],
                    "result_ru": STATUS_MED_RU.get(r["result"], r["result"]),
                    "doctor": r.get("doctor") or "—",
                }
            )
        return out
    except Exception:
        return []


def fetch_med_stats() -> dict:
    stats = {"expiring": 0, "pending": 0, "valid": 0}
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*) AS c FROM med_checks
                WHERE valid_until BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 14 DAY)
                  AND result = 'fit'
                """
            )
            stats["expiring"] = int(cur.fetchone()["c"])
            cur.execute("SELECT COUNT(*) AS c FROM med_checks WHERE result = 'pending'")
            stats["pending"] = int(cur.fetchone()["c"])
            cur.execute(
                """
                SELECT COUNT(*) AS c FROM med_checks
                WHERE result = 'fit' AND valid_until >= CURDATE()
                """
            )
            stats["valid"] = int(cur.fetchone()["c"])
    except Exception:
        pass
    return stats


def fetch_notifications(user_id: Optional[int] = None, limit: int = 30) -> list[dict]:
    sql = """
        SELECT id, user_id, type, title, body, is_read, created_at
        FROM notifications
        WHERE 1=1
    """
    params: list[Any] = []
    if user_id is not None:
        sql += " AND (user_id = %s OR user_id IS NULL)"
        params.append(user_id)
    sql += " ORDER BY created_at DESC LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            created = r.get("created_at")
            if isinstance(created, datetime):
                delta = datetime.now() - created
                if delta.days >= 1:
                    time_s = f"{delta.days} дн"
                elif delta.seconds >= 3600:
                    time_s = f"{delta.seconds // 3600} ч"
                else:
                    time_s = "только что"
            else:
                time_s = ""
            out.append(
                {
                    "id": r["id"],
                    "type": r["type"],
                    "title": r["title"],
                    "body": r.get("body") or "",
                    "is_read": bool(r["is_read"]),
                    "time": time_s,
                }
            )
        return out
    except Exception:
        return []


def fetch_schedules() -> list[dict]:
    try:
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name, days_on, days_off FROM schedules ORDER BY id"
            )
            rows = cur.fetchall() or []
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "days_on": r["days_on"],
                "days_off": r["days_off"],
                "desc": f"{r['days_on']} вахта · {r['days_off']} отдых",
            }
            for r in rows
        ]
    except Exception:
        return []


def fetch_tickets_for_shift(shift_id: int) -> list[dict]:
    sql = """
        SELECT t.flight_no, t.transport, t.from_city, t.to_city, t.status
        FROM tickets t
        WHERE t.shift_id = %s
        ORDER BY t.depart_at
    """
    try:
        with db_cursor() as cur:
            cur.execute(sql, (shift_id,))
            rows = cur.fetchall() or []
        return [
            {
                "flight_no": r.get("flight_no") or "—",
                "transport": r["transport"],
                "route": f"{r.get('from_city') or '?'}→{r.get('to_city') or '?'}",
                "status_ru": STATUS_TICKET_RU.get(r["status"], r["status"]),
            }
            for r in rows
        ]
    except Exception:
        return []


def fetch_med_for_vahrovik(vahrovik_id: int) -> Optional[dict]:
    sql = """
        SELECT check_date, valid_until, result, doctor
        FROM med_checks
        WHERE vahrovik_id = %s
        ORDER BY valid_until DESC
        LIMIT 1
    """
    try:
        with db_cursor() as cur:
            cur.execute(sql, (vahrovik_id,))
            r = cur.fetchone()
        if not r:
            return None
        return {
            "check_date": _fmt_date(r["check_date"]),
            "valid_until": _fmt_date(r["valid_until"]),
            "result_ru": STATUS_MED_RU.get(r["result"], r["result"]),
            "doctor": r.get("doctor") or "—",
        }
    except Exception:
        return None



# ---------------------------------------------------------------------------
# Запись в БД (создание / обновление)
# ---------------------------------------------------------------------------

def create_location(name: str, city: str = None, lat=None, lon=None) -> Optional[int]:
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO locations (name, city, lat, lon) VALUES (%s, %s, %s, %s)",
                (name.strip(), city, lat, lon),
            )
            return int(cur.lastrowid)
    except Exception as e:
        print("create_location:", e)
        return None


def create_vahrovik(
    full_name: str,
    personnel_no: str,
    phone: str = None,
    email: str = None,
    status: str = "active",
) -> tuple[bool, str]:
    full_name = (full_name or "").strip()
    personnel_no = (personnel_no or "").strip()
    if not full_name or not personnel_no:
        return False, "Укажите ФИО и табельный номер"
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO vahroviki (full_name, personnel_no, phone, email, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (full_name, personnel_no, phone or None, email or None, status),
            )
            return True, f"Добавлен вахтовик id={cur.lastrowid}"
    except Exception as e:
        return False, str(e)


def create_shift(
    vahrovik_id: int,
    location_id: int,
    start_date: str,
    end_date: str,
    status: str = "new",
    schedule_id: int = None,
    created_by: int = None,
) -> tuple[bool, str]:
    if not vahrovik_id or not location_id or not start_date or not end_date:
        return False, "Заполните вахтовика, локацию и даты"
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO shifts (vahrovik_id, location_id, start_date, end_date, status, created_by)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (vahrovik_id, location_id, start_date, end_date, status, created_by),
            )
            shift_id = int(cur.lastrowid)
            if schedule_id:
                cur.execute(
                    "INSERT INTO shift_schedule (shift_id, schedule_id) VALUES (%s, %s)",
                    (shift_id, schedule_id),
                )
            return True, f"Смена #{shift_id} создана"
    except Exception as e:
        return False, str(e)


def create_ticket(
    vahrovik_id: int,
    transport: str,
    depart_at: str,
    flight_no: str = None,
    from_city: str = None,
    to_city: str = None,
    price=None,
    shift_id: int = None,
    status: str = "booked",
    arrive_at: str = None,
    external_id: str = None,
) -> tuple[bool, str]:
    if not vahrovik_id or not transport or not depart_at:
        return False, "Укажите вахтовика, транспорт и дату отправления"
    if transport not in ("plane", "train", "bus"):
        return False, "Транспорт: plane / train / bus"
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO tickets
                  (vahrovik_id, shift_id, transport, flight_no, depart_at, arrive_at,
                   from_city, to_city, price, external_id, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    vahrovik_id,
                    shift_id,
                    transport,
                    flight_no or None,
                    depart_at,
                    arrive_at or None,
                    from_city or None,
                    to_city or None,
                    price,
                    external_id or None,
                    status,
                ),
            )
            return True, f"Билет id={cur.lastrowid} создан"
    except Exception as e:
        return False, str(e)


def create_med_check(
    vahrovik_id: int,
    check_date: str,
    valid_until: str,
    result: str = "pending",
    doctor: str = None,
    notes: str = None,
) -> tuple[bool, str]:
    if not vahrovik_id or not check_date or not valid_until:
        return False, "Укажите вахтовика и даты"
    if result not in ("fit", "unfit", "pending"):
        result = "pending"
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO med_checks (vahrovik_id, check_date, valid_until, result, doctor, notes)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (vahrovik_id, check_date, valid_until, result, doctor or None, notes or None),
            )
            return True, f"Медосмотр id={cur.lastrowid} сохранён"
    except Exception as e:
        return False, str(e)


def create_schedule(name: str, days_on: int, days_off: int) -> tuple[bool, str]:
    name = (name or "").strip()
    if not name or days_on is None or days_off is None:
        return False, "Укажите название и число дней"
    try:
        days_on = int(days_on)
        days_off = int(days_off)
    except (TypeError, ValueError):
        return False, "Дни должны быть числами"
    if days_on <= 0 or days_off < 0:
        return False, "Некорректные дни"
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO schedules (name, days_on, days_off) VALUES (%s, %s, %s)",
                (name, days_on, days_off),
            )
            return True, f"График «{name}» создан (id={cur.lastrowid})"
    except Exception as e:
        return False, str(e)


def fetch_locations() -> list[dict]:
    try:
        with db_cursor() as cur:
            cur.execute("SELECT id, name, city FROM locations ORDER BY name")
            return list(cur.fetchall() or [])
    except Exception:
        return []


def fetch_vahroviki_simple() -> list[dict]:
    """Краткий список для комбобоксов."""
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT id, full_name, personnel_no FROM vahroviki
                WHERE deleted_at IS NULL AND status != 'fired'
                ORDER BY full_name
                """
            )
            return list(cur.fetchall() or [])
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Аудит, обновление, soft-delete, импорт, фильтры
# ---------------------------------------------------------------------------

def write_audit(
    user_id: Optional[int],
    action: str,
    entity: str = None,
    entity_id: int = None,
    old_value: Any = None,
    new_value: Any = None,
    ip: str = None,
) -> None:
    """Записать событие в audit_log."""
    try:
        import json as _json
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO audit_log (user_id, action, entity, entity_id, old_value, new_value, ip)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    action,
                    entity,
                    entity_id,
                    _json.dumps(old_value, ensure_ascii=False, default=str) if old_value is not None else None,
                    _json.dumps(new_value, ensure_ascii=False, default=str) if new_value is not None else None,
                    ip,
                ),
            )
    except Exception:
        pass


def update_vahrovik(
    vah_id: int,
    full_name: str = None,
    personnel_no: str = None,
    phone: str = None,
    email: str = None,
    status: str = None,
) -> tuple[bool, str]:
    fields = []
    params: list[Any] = []
    if full_name is not None:
        fields.append("full_name = %s")
        params.append(full_name.strip())
    if personnel_no is not None:
        fields.append("personnel_no = %s")
        params.append(personnel_no.strip())
    if phone is not None:
        fields.append("phone = %s")
        params.append(phone or None)
    if email is not None:
        fields.append("email = %s")
        params.append(email or None)
    if status is not None and status in ("active", "vacation", "fired"):
        fields.append("status = %s")
        params.append(status)
    if not fields:
        return False, "Нет изменений"
    params.append(vah_id)
    try:
        with db_cursor() as cur:
            cur.execute(
                f"UPDATE vahroviki SET {', '.join(fields)} WHERE id = %s AND deleted_at IS NULL",
                params,
            )
            if cur.rowcount == 0:
                return False, "Вахтовик не найден"
            return True, "Данные вахтовика обновлены"
    except Exception as e:
        return False, str(e)


def soft_delete_vahrovik(vah_id: int) -> tuple[bool, str]:
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE vahroviki SET deleted_at = NOW(), status = 'fired' WHERE id = %s AND deleted_at IS NULL",
                (vah_id,),
            )
            if cur.rowcount == 0:
                return False, "Вахтовик не найден или уже удалён"
            app_log("info", "soft_delete_vahrovik", id=vah_id)
            return True, f"Вахтовик #{vah_id} удалён (soft-delete)"
    except Exception as e:
        return False, str(e)


def restore_vahrovik(vah_id: int) -> tuple[bool, str]:
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE vahroviki SET deleted_at = NULL, status = 'active' WHERE id = %s AND deleted_at IS NOT NULL",
                (vah_id,),
            )
            if cur.rowcount == 0:
                return False, "Не найден удалённый вахтовик"
            app_log("info", "restore_vahrovik", id=vah_id)
            return True, f"Вахтовик #{vah_id} восстановлен"
    except Exception as e:
        return False, str(e)


def update_shift_status(shift_id: int, new_status: str) -> tuple[bool, str]:
    if new_status not in ("new", "in_progress", "done", "cancelled"):
        return False, "Некорректный статус"
    try:
        with db_cursor() as cur:
            cur.execute("UPDATE shifts SET status = %s WHERE id = %s", (new_status, shift_id))
            if cur.rowcount == 0:
                return False, "Смена не найдена"
            return True, f"Статус смены #{shift_id} → {new_status}"
    except Exception as e:
        # Триггер может запретить переход
        return False, str(e)


def delete_ticket(ticket_id: int) -> tuple[bool, str]:
    try:
        with db_cursor() as cur:
            cur.execute("DELETE FROM tickets WHERE id = %s", (ticket_id,))
            if cur.rowcount == 0:
                return False, "Билет не найден"
            return True, f"Билет #{ticket_id} удалён"
    except Exception as e:
        return False, str(e)


def import_vahroviki_rows(rows: list[dict], user_id: Optional[int] = None) -> tuple[int, int, list[str]]:
    """
    Транзакционный импорт вахтовиков.
    rows — список словарей с ключами: full_name, personnel_no, phone, email, status.
    Возвращает (успешно, ошибок, список сообщений).
    При дубликате personnel_no — обновляет запись (и снимает soft-delete).
    """
    ok_count = 0
    err_count = 0
    messages: list[str] = []

    if not rows:
        return 0, 0, ["Нет данных для импорта"]

    conn = get_connection(autocommit=False)
    try:
        with conn.cursor() as cur:
            for i, row in enumerate(rows, start=1):
                name = (row.get("full_name") or "").strip()
                tab = (row.get("personnel_no") or "").strip()

                if not name or not tab:
                    err_count += 1
                    messages.append(f"Строка {i}: отсутствует ФИО или табельный номер")
                    continue

                phone = (row.get("phone") or "").strip() or None
                email = (row.get("email") or "").strip() or None
                status = (row.get("status") or "active").strip().lower()
                if status not in ("active", "vacation", "fired"):
                    status = "active"

                try:
                    cur.execute(
                        "SELECT id FROM vahroviki WHERE personnel_no = %s LIMIT 1",
                        (tab,),
                    )
                    existing = cur.fetchone()
                    if existing:
                        cur.execute(
                            """
                            UPDATE vahroviki
                            SET full_name = %s, phone = %s, email = %s, status = %s,
                                deleted_at = NULL, updated_at = NOW()
                            WHERE personnel_no = %s
                            """,
                            (name, phone, email, status, tab),
                        )
                        messages.append(f"Строка {i}: обновлён существующий ({tab})")
                    else:
                        cur.execute(
                            """
                            INSERT INTO vahroviki (full_name, personnel_no, phone, email, status)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (name, tab, phone, email, status),
                        )
                    ok_count += 1
                except Exception as e:
                    err_count += 1
                    messages.append(f"Строка {i} ({tab}): {e}")

            conn.commit()
            app_log("info", "import_vahroviki", ok=ok_count, err=err_count)

    except Exception as e:
        conn.rollback()
        app_log("error", "import_vahroviki rollback", error=str(e))
        return 0, len(rows), [f"Транзакция отменена: {e}"]
    finally:
        conn.close()

    return ok_count, err_count, messages


def import_vahroviki_csv(rows: list[dict]) -> tuple[int, int, list[str]]:
    """Совместимость со старым вызовом."""
    return import_vahroviki_rows(rows)


def fetch_vahroviki_filtered(
    search: str = "",
    status: str = "",
    limit: int = 50,
    include_deleted: bool = False,
) -> list[dict]:
    sql = """
        SELECT v.id, v.full_name, v.personnel_no, v.phone, v.email, v.status,
               v.deleted_at,
               (SELECT m.valid_until FROM med_checks m
                WHERE m.vahrovik_id = v.id AND m.result = 'fit'
                ORDER BY m.valid_until DESC LIMIT 1) AS med_until
        FROM vahroviki v
        WHERE 1=1
    """
    params: list[Any] = []
    if not include_deleted:
        sql += " AND v.deleted_at IS NULL"
    if search.strip():
        sql += " AND (v.full_name LIKE %s OR v.personnel_no LIKE %s)"
        q = f"%{search.strip()}%"
        params.extend([q, q])
    if status and status in ("active", "vacation", "fired"):
        sql += " AND v.status = %s"
        params.append(status)
    sql += " ORDER BY v.full_name LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "full_name": r["full_name"],
                    "personnel_no": r["personnel_no"],
                    "phone": r.get("phone"),
                    "email": r.get("email"),
                    "status": r["status"],
                    "status_ru": STATUS_VAH_RU.get(r["status"], r["status"]),
                    "med_until": _fmt_date(r.get("med_until")),
                    "is_deleted": r.get("deleted_at") is not None,
                }
            )
        return out
    except Exception:
        return []


def fetch_shifts_filtered(
    status: str = "",
    location_id: int = None,
    vahrovik_id: Optional[int] = None,
    limit: int = 50,
) -> list[dict]:
    sql = """
        SELECT s.id, s.vahrovik_id, v.full_name, l.name AS location,
               s.start_date, s.end_date, s.status,
               sch.name AS schedule_name
        FROM shifts s
        JOIN vahroviki v ON v.id = s.vahrovik_id
        JOIN locations l ON l.id = s.location_id
        LEFT JOIN shift_schedule ss ON ss.shift_id = s.id
        LEFT JOIN schedules sch ON sch.id = ss.schedule_id
        WHERE 1=1
    """
    params: list[Any] = []
    if vahrovik_id is not None:
        sql += " AND s.vahrovik_id = %s"
        params.append(vahrovik_id)
    if status and status in ("new", "in_progress", "done", "cancelled"):
        sql += " AND s.status = %s"
        params.append(status)
    if location_id:
        sql += " AND s.location_id = %s"
        params.append(location_id)
    sql += " ORDER BY s.start_date DESC LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "vahrovik_id": r["vahrovik_id"],
                    "full_name": r["full_name"],
                    "location": r["location"],
                    "start_date": r["start_date"],
                    "end_date": r["end_date"],
                    "period": _fmt_period(r["start_date"], r["end_date"]),
                    "status": r["status"],
                    "status_ru": STATUS_SHIFT_RU.get(r["status"], r["status"]),
                    "schedule_name": r.get("schedule_name") or "—",
                    "is_new": r["status"] == "new",
                }
            )
        return out
    except Exception:
        return []


def fetch_audit_log(limit: int = 50, user_id: int = None) -> list[dict]:
    sql = """
        SELECT a.id, a.user_id, u.login, a.action, a.entity, a.entity_id,
               a.created_at
        FROM audit_log a
        LEFT JOIN users u ON u.id = a.user_id
        WHERE 1=1
    """
    params: list[Any] = []
    if user_id is not None:
        sql += " AND a.user_id = %s"
        params.append(user_id)
    sql += " ORDER BY a.created_at DESC LIMIT %s"
    params.append(limit)
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            created = r.get("created_at")
            time_s = created.strftime("%d.%m.%Y %H:%M") if isinstance(created, datetime) else str(created or "")
            out.append(
                {
                    "id": r["id"],
                    "login": r.get("login") or "—",
                    "action": r["action"],
                    "entity": r.get("entity") or "",
                    "entity_id": r.get("entity_id"),
                    "time": time_s,
                }
            )
        return out
    except Exception:
        return []


def fetch_users() -> list[dict]:
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT u.id, u.login, u.email, u.full_name, u.is_blocked,
                       u.last_login_at, r.code AS role_code, r.name AS role_name
                FROM users u
                JOIN roles r ON r.id = u.role_id
                ORDER BY u.id
                """
            )
            rows = cur.fetchall() or []
        return [
            {
                "id": r["id"],
                "login": r["login"],
                "email": r.get("email"),
                "full_name": r["full_name"],
                "is_blocked": bool(r["is_blocked"]),
                "role_code": r["role_code"],
                "role_name": r["role_name"],
                "last_login": _fmt_date(r.get("last_login_at")),
            }
            for r in rows
        ]
    except Exception:
        return []


def set_user_blocked(user_id: int, blocked: bool) -> tuple[bool, str]:
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE users SET is_blocked = %s WHERE id = %s",
                (1 if blocked else 0, user_id),
            )
            return True, "OK"
    except Exception as e:
        return False, str(e)


def reset_user_password(user_id: int, new_password: str) -> tuple[bool, str]:
    if not new_password or len(new_password) < 4:
        return False, "Пароль слишком короткий"
    try:
        hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")
        with db_cursor() as cur:
            cur.execute(
                "UPDATE users SET password_hash = %s, failed_attempts = 0 WHERE id = %s",
                (hashed, user_id),
            )
            return True, "Пароль обновлён"
    except Exception as e:
        return False, str(e)


def fetch_deleted_vahroviki(limit: int = 50) -> list[dict]:
    """Корзина soft-delete."""
    sql = """
        SELECT v.id, v.full_name, v.personnel_no, v.phone, v.email, v.status, v.deleted_at
        FROM vahroviki v WHERE v.deleted_at IS NOT NULL
        ORDER BY v.deleted_at DESC LIMIT %s
    """
    try:
        with db_cursor() as cur:
            cur.execute(sql, (limit,))
            rows = cur.fetchall() or []
        return [{
            "id": r["id"], "full_name": r["full_name"], "personnel_no": r["personnel_no"],
            "phone": r.get("phone"), "email": r.get("email"), "status": r["status"],
            "status_ru": STATUS_VAH_RU.get(r["status"], r["status"]),
            "is_deleted": True, "deleted_at": _fmt_date(r.get("deleted_at")),
            "med_until": "—",
        } for r in rows]
    except Exception:
        return []




def export_audit_rows(limit: int = 500) -> list[dict]:
    return fetch_audit_log(limit=limit)


# ---------------------------------------------------------------------------
# TOTP / Google Authenticator (16-символьный base32-секрет)
# ---------------------------------------------------------------------------

_TOTP_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"


def generate_totp_secret(length: int = 16) -> str:
    """Сгенерировать base32-секрет фиксированной длины (по умолчанию 16)."""
    return "".join(secrets.choice(_TOTP_ALPHABET) for _ in range(length))


def verify_totp(secret: str, code: str, window: int = 1) -> bool:
    """Проверить 6-значный код Google Authenticator."""
    if not secret or not code:
        return False
    code = str(code).strip().replace(" ", "")
    if not code.isdigit() or len(code) != 6:
        return False
    try:
        totp = pyotp.TOTP(secret)
        return bool(totp.verify(code, valid_window=window))
    except Exception:
        return False


def get_totp_uri(secret: str, login: str, issuer: str = "Vahta Online") -> str:
    """otpauth:// URI для Google Authenticator."""
    return pyotp.TOTP(secret).provisioning_uri(name=login, issuer_name=issuer)


def enable_user_totp(user_id: int, secret: str) -> tuple[bool, str]:
    """Включить 2FA: сохранить секрет и поставить totp_enabled=1."""
    if not secret or len(secret) < 16:
        return False, "Некорректный секрет"
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE users SET totp_secret = %s, totp_enabled = 1 WHERE id = %s",
                (secret, user_id),
            )
            if cur.rowcount == 0:
                return False, "Пользователь не найден"
        return True, "2FA включена"
    except Exception as e:
        # колонка totp_secret может отсутствовать — подсказка
        return False, str(e)


def disable_user_totp(user_id: int) -> tuple[bool, str]:
    """Отключить 2FA и очистить секрет."""
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE users SET totp_secret = NULL, totp_enabled = 0 WHERE id = %s",
                (user_id,),
            )
            if cur.rowcount == 0:
                return False, "Пользователь не найден"
        return True, "2FA отключена"
    except Exception as e:
        return False, str(e)


def fetch_user_totp(user_id: int) -> tuple[bool, Optional[str]]:
    """Вернуть (enabled, secret)."""
    try:
        with db_cursor() as cur:
            cur.execute(
                "SELECT totp_enabled, totp_secret FROM users WHERE id = %s",
                (user_id,),
            )
            row = cur.fetchone()
        if not row:
            return False, None
        return bool(row.get("totp_enabled")), row.get("totp_secret")
    except Exception:
        return False, None




# ---------------------------------------------------------------------------
# Настройки приложения (app_settings) + автобэкап
# ---------------------------------------------------------------------------

_DEFAULT_BACKUP_AUTO = {
    "enabled": False,
    "interval_hours": 24,
    "keep_last": 10,
    "last_run_at": None,
}


def get_setting(key: str, default: Any = None) -> Any:
    try:
        with db_cursor() as cur:
            cur.execute("SELECT `value` FROM app_settings WHERE `key` = %s", (key,))
            row = cur.fetchone()
        if not row:
            return default
        val = row.get("value")
        if isinstance(val, (dict, list)):
            return val
        if isinstance(val, str):
            try:
                return json.loads(val)
            except Exception:
                return val
        return val
    except Exception as e:
        app_log("warning", "get_setting", key=key, error=str(e))
        return default


def set_setting(key: str, value: Any) -> tuple[bool, str]:
    try:
        payload = json.dumps(value, ensure_ascii=False, default=str)
        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO app_settings (`key`, `value`) VALUES (%s, CAST(%s AS JSON))
                ON DUPLICATE KEY UPDATE `value` = CAST(%s AS JSON)
                """,
                (key, payload, payload),
            )
        return True, "OK"
    except Exception as e:
        # fallback: store as JSON string without CAST if server differs
        try:
            with db_cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO app_settings (`key`, `value`) VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE `value` = %s
                    """,
                    (key, payload, payload),
                )
            return True, "OK"
        except Exception as e2:
            return False, str(e2)


def get_backup_auto_settings() -> dict:
    cfg = get_setting("backup_auto", None)
    if not isinstance(cfg, dict):
        return dict(_DEFAULT_BACKUP_AUTO)
    out = dict(_DEFAULT_BACKUP_AUTO)
    out.update({k: cfg[k] for k in out.keys() if k in cfg})
    try:
        out["interval_hours"] = max(1, int(out.get("interval_hours") or 24))
    except Exception:
        out["interval_hours"] = 24
    try:
        out["keep_last"] = max(1, int(out.get("keep_last") or 10))
    except Exception:
        out["keep_last"] = 10
    out["enabled"] = bool(out.get("enabled"))
    return out


def save_backup_auto_settings(cfg: dict) -> tuple[bool, str]:
    cur = get_backup_auto_settings()
    cur.update(cfg or {})
    return set_setting("backup_auto", cur)


def prune_old_backups(keep_last: int = 10) -> int:
    """Удалить старые файлы бэкапов, оставив keep_last самых новых записей."""
    keep_last = max(1, int(keep_last))
    removed = 0
    try:
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, path FROM backups ORDER BY created_at DESC"
            )
            rows = cur.fetchall() or []
        for r in rows[keep_last:]:
            p = _Path(r.get("path") or "")
            try:
                if p.is_file():
                    p.unlink()
            except Exception:
                pass
            try:
                with db_cursor() as cur:
                    cur.execute("DELETE FROM backups WHERE id = %s", (r["id"],))
                removed += 1
            except Exception:
                pass
        if removed:
            app_log("info", "prune_old_backups", removed=removed, keep=keep_last)
    except Exception as e:
        app_log("warning", "prune_old_backups", error=str(e))
    return removed


def run_scheduled_backup() -> tuple[bool, str, Optional[dict]]:
    """Создать автобэкап и обновить last_run_at / prune."""
    ok, msg, info = create_full_backup(note="auto")
    cfg = get_backup_auto_settings()
    cfg["last_run_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_backup_auto_settings(cfg)
    if ok:
        prune_old_backups(cfg.get("keep_last", 10))
    return ok, msg, info


def should_run_auto_backup() -> bool:
    """Нужно ли запускать автобэкап сейчас (по interval_hours)."""
    cfg = get_backup_auto_settings()
    if not cfg.get("enabled"):
        return False
    last = cfg.get("last_run_at")
    if not last:
        return True
    try:
        if isinstance(last, datetime):
            last_dt = last
        else:
            last_dt = datetime.strptime(str(last)[:19], "%Y-%m-%d %H:%M:%S")
        hours = int(cfg.get("interval_hours") or 24)
        return (datetime.now() - last_dt).total_seconds() >= hours * 3600
    except Exception:
        return True

# ---------------------------------------------------------------------------
# Резервное копирование БД
# ---------------------------------------------------------------------------

_BACKUP_DIR = _Path(__file__).resolve().parent / "backups"
_BACKUP_TABLES = (
    "roles",
    "permissions",
    "role_permissions",
    "users",
    "locations",
    "cities",
    "vahroviki",
    "schedules",
    "shifts",
    "shift_schedule",
    "tickets",
    "med_checks",
    "notifications",
    "audit_log",
    "api_cache",
    "app_settings",
    "sync_queue",
    "schema_migrations",
    "backups",
)


def _sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, (bytes, bytearray)):
        return "0x" + value.hex()
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, datetime):
        return "'" + value.strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(value, date):
        return "'" + value.strftime("%Y-%m-%d") + "'"
    s = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return "'" + s + "'"


def create_full_backup(note: str = "") -> tuple[bool, str, Optional[dict]]:
    """
    Полный SQL-дамп основных таблиц в backups/backup_YYYYMMDD_HHMMSS.sql.
    Регистрирует запись в таблице backups, проверяет файл.
    Возвращает (ok, message, info_dict).
    """
    _BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"backup_{stamp}.sql"
    path = _BACKUP_DIR / filename
    lines: list[str] = [
        "-- Vahta Online full backup",
        f"-- created_at: {datetime.now().isoformat(sep=' ', timespec='seconds')}",
        f"-- note: {note or '-'}",
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS=0;",
        "",
    ]
    tables_ok = 0
    rows_total = 0
    try:
        conn = get_connection(autocommit=True)
        try:
            with conn.cursor() as cur:
                for table in _BACKUP_TABLES:
                    try:
                        cur.execute(f"SHOW CREATE TABLE `{table}`")
                        row = cur.fetchone()
                        if not row:
                            continue
                        # DictCursor: keys Table / Create Table
                        create_sql = row.get("Create Table") or list(row.values())[1]
                        lines.append(f"-- table `{table}`")
                        lines.append(f"DROP TABLE IF EXISTS `{table}`;")
                        lines.append(create_sql + ";")
                        lines.append("")
                        cur.execute(f"SELECT * FROM `{table}`")
                        data = cur.fetchall() or []
                        if data:
                            cols = list(data[0].keys())
                            col_list = ", ".join(f"`{c}`" for c in cols)
                            for r in data:
                                vals = ", ".join(_sql_literal(r[c]) for c in cols)
                                lines.append(
                                    f"INSERT INTO `{table}` ({col_list}) VALUES ({vals});"
                                )
                                rows_total += 1
                            lines.append("")
                        tables_ok += 1
                    except Exception as te:
                        lines.append(f"-- skip `{table}`: {te}")
                        lines.append("")
        finally:
            conn.close()

        lines.append("SET FOREIGN_KEY_CHECKS=1;")
        content = "\n".join(lines) + "\n"
        path.write_text(content, encoding="utf-8")
        size = path.stat().st_size

        verified = size > 100 and tables_ok > 0
        backup_id = None
        try:
            with db_cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO backups (path, size_bytes, kind, verified)
                    VALUES (%s, %s, 'full', %s)
                    """,
                    (str(path), size, 1 if verified else 0),
                )
                backup_id = int(cur.lastrowid)
        except Exception as e:
            app_log("warning", "backup register failed", error=str(e))

        info = {
            "id": backup_id,
            "path": str(path),
            "filename": filename,
            "size_bytes": size,
            "tables": tables_ok,
            "rows": rows_total,
            "verified": verified,
            "kind": "full",
        }
        app_log("info", "create_full_backup", **{k: v for k, v in info.items() if k != "path"})
        msg = (
            f"Бэкап создан: {filename}\n"
            f"Таблиц: {tables_ok}, строк: {rows_total}, размер: {size} байт\n"
            f"Проверка: {'OK' if verified else 'файл подозрительно мал'}"
        )
        return True, msg, info
    except Exception as e:
        app_log("error", "create_full_backup", error=str(e))
        return False, str(e), None


def fetch_backups(limit: int = 50) -> list[dict]:
    """Список резервных копий из таблицы backups."""
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT id, path, size_bytes, kind, created_at, verified
                FROM backups
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (limit,),
            )
            rows = cur.fetchall() or []
        out = []
        for r in rows:
            p = r.get("path") or ""
            exists = _Path(p).is_file() if p else False
            size = r.get("size_bytes")
            if size is None and exists:
                try:
                    size = _Path(p).stat().st_size
                except Exception:
                    size = None
            created = r.get("created_at")
            out.append({
                "id": r["id"],
                "path": p,
                "filename": _Path(p).name if p else "",
                "size_bytes": size,
                "size_hr": _fmt_size(size),
                "kind": r.get("kind") or "full",
                "created": created.strftime("%d.%m.%Y %H:%M:%S") if hasattr(created, "strftime") else str(created or ""),
                "verified": bool(r.get("verified")),
                "file_exists": exists,
            })
        return out
    except Exception as e:
        app_log("error", "fetch_backups", error=str(e))
        return []


def _fmt_size(n: Optional[int]) -> str:
    if n is None:
        return "—"
    n = int(n)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024 or unit == "ГБ":
            return f"{n:.0f} {unit}" if unit == "Б" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} ГБ"


def verify_backup(backup_id: int) -> tuple[bool, str]:
    """Проверить, что файл бэкапа существует и похож на SQL-дамп."""
    try:
        with db_cursor() as cur:
            cur.execute("SELECT id, path, size_bytes FROM backups WHERE id = %s", (backup_id,))
            row = cur.fetchone()
        if not row:
            return False, "Запись бэкапа не найдена"
        p = _Path(row["path"])
        if not p.is_file():
            cur_ok = False
            try:
                with db_cursor() as cur:
                    cur.execute("UPDATE backups SET verified = 0 WHERE id = %s", (backup_id,))
            except Exception:
                pass
            return False, f"Файл не найден:\n{p}"
        size = p.stat().st_size
        text_head = p.read_text(encoding="utf-8", errors="replace")[:2000]
        ok = size > 100 and ("CREATE TABLE" in text_head or "INSERT INTO" in text_head or "Vahta Online" in text_head)
        with db_cursor() as cur:
            cur.execute(
                "UPDATE backups SET verified = %s, size_bytes = %s WHERE id = %s",
                (1 if ok else 0, size, backup_id),
            )
        if ok:
            return True, f"Проверка OK\nФайл: {p.name}\nРазмер: {_fmt_size(size)}"
        return False, f"Файл есть, но содержимое не похоже на дамп\nРазмер: {_fmt_size(size)}"
    except Exception as e:
        return False, str(e)


def restore_backup(backup_id: int) -> tuple[bool, str]:
    """
    Восстановить БД из SQL-файла бэкапа.
    Внимание: перезаписывает таблицы из дампа.
    """
    try:
        with db_cursor() as cur:
            cur.execute("SELECT id, path FROM backups WHERE id = %s", (backup_id,))
            row = cur.fetchone()
        if not row:
            return False, "Запись бэкапа не найдена"
        p = _Path(row["path"])
        if not p.is_file():
            return False, f"Файл не найден:\n{p}"
        sql_text = p.read_text(encoding="utf-8")
        # Разбиваем на statements по ; с учётом простых случаев
        statements: list[str] = []
        buf: list[str] = []
        for line in sql_text.splitlines():
            s = line.strip()
            if not s or s.startswith("--"):
                continue
            buf.append(line)
            if s.endswith(";"):
                statements.append("\n".join(buf))
                buf = []
        if buf:
            statements.append("\n".join(buf))

        conn = get_connection(autocommit=False)
        try:
            with conn.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS=0")
                executed = 0
                for stmt in statements:
                    st = stmt.strip().rstrip(";")
                    if not st:
                        continue
                    try:
                        cur.execute(st)
                        executed += 1
                    except Exception as se:
                        # пропускаем отдельные ошибки индексов/дубликатов при повторном применении
                        app_log("warning", "restore stmt", error=str(se), preview=st[:80])
                cur.execute("SET FOREIGN_KEY_CHECKS=1")
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

        app_log("info", "restore_backup", id=backup_id, statements=executed)
        return True, f"Восстановление выполнено\nФайл: {p.name}\nSQL-операций: {executed}"
    except Exception as e:
        app_log("error", "restore_backup", error=str(e))
        return False, str(e)


def get_backup_dir() -> str:
    _BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return str(_BACKUP_DIR)
