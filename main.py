#!/usr/bin/env python3
"""Вахта Онлайн — настольное приложение (PySide6 + MySQL)."""
from __future__ import annotations

import csv
import sys
from datetime import datetime
from typing import Optional

from PySide6.QtCore import QDate, Qt, QTimer, QSettings, QSize
from PySide6.QtGui import QKeySequence, QShortcut, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDateEdit, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QScrollArea, QStackedWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QSystemTrayIcon, QMenu,
)
from pathlib import Path as _Path

from generated.ui_login import Ui_LoginWindow
from generated.ui_shell import Ui_AppShell
from generated.ui_dashboard import Ui_DashboardPage
from generated.ui_shifts import Ui_ShiftsPage
from generated.ui_shift_detail import Ui_ShiftDetailPage
from generated.ui_workers import Ui_WorkersPage
from generated.ui_tickets import Ui_TicketsPage
from generated.ui_med_checks import Ui_MedChecksPage
from generated.ui_notifications import Ui_NotificationsPage
from generated.ui_schedules import Ui_SchedulesPage
from generated.ui_profile import Ui_ProfilePage

from db import (
    AuthUser, authenticate, check_connection, create_med_check, create_schedule,
    create_shift, create_ticket, create_vahrovik, export_audit_rows, fetch_audit_log,
    fetch_dashboard_stats, fetch_deleted_vahroviki, fetch_locations, fetch_med_checks,
    fetch_med_for_vahrovik, fetch_med_stats, fetch_notifications, fetch_recent_shifts,
    fetch_schedules, fetch_shift_by_id, fetch_shifts_filtered, fetch_tickets,
    fetch_tickets_for_shift, fetch_users, fetch_vahroviki, fetch_vahroviki_filtered,
    fetch_vahroviki_simple, import_vahroviki_csv, import_vahroviki_rows,
    reset_user_password, resolve_vahrovik_id, restore_vahrovik, set_user_blocked,
    soft_delete_vahrovik, update_shift_status, update_vahrovik, write_audit, app_log,
    generate_totp_secret, verify_totp, get_totp_uri, enable_user_totp,
    disable_user_totp, fetch_user_totp,
    create_full_backup, fetch_backups, verify_backup, restore_backup, get_backup_dir,
    get_backup_auto_settings, save_backup_auto_settings, run_scheduled_backup,
    should_run_auto_backup, prune_old_backups,
)
from transport_api import (
    TRANSPORT_BUS, TRANSPORT_PLANE, TRANSPORT_TRAIN, clear_transport_cache,
    format_option_label, get_popular_routes, is_yandex_enabled, search_transport,
)
from weather_api import (
    clear_weather_cache, format_weather_label, get_weather, is_openweather_enabled,
)


# ---------------------------------------------------------------------------
# Локализация RU / EN
# ---------------------------------------------------------------------------
_LANG = "ru"  # текущий язык интерфейса

_I18N = {
    "ru": {
        "app_title": "Вахта Онлайн",
        "login": "Вход",
        "logout": "Выход",
        "dashboard": "Дашборд",
        "shifts": "Смены",
        "workers": "Вахтовики",
        "tickets": "Билеты",
        "med": "Медосмотры",
        "schedules": "Графики",
        "users": "Пользователи",
        "profile": "Профиль",
        "notifications": "Уведомления",
                "report": "Отчёт",
        "lang": "EN",
        "search": "Поиск…",
        "save": "Сохранить",
        "cancel": "Отмена",
        "ok": "ОК",
        "error": "Ошибка",
        "success": "Успешно",
        "import": "Импорт",
        "export": "Экспорт",
        "clear_cache": "Очистить кеш API",
        "admin": "Администратор",
        "user": "Пользователь",
        "login_hint": "Введите логин и пароль.",
        "db_error": "Нет подключения к MySQL.",
        "bad_creds": "Неверный логин или пароль, либо аккаунт заблокирован.",
        "forgot": "Обратитесь к администратору для сброса пароля.\nАдмин может сбросить пароль в разделе «Пользователи».",
                        "window_restored": "Размер и позиция окна восстановлены",
        "totp_title": "Двухфакторная аутентификация",
        "totp_prompt": "Введите 6-значный код из Google Authenticator",
        "totp_invalid": "Неверный код 2FA",
        "totp_enable": "Включить 2FA (Google Authenticator)",
        "totp_disable": "Отключить 2FA",
        "totp_secret_label": "Секретный ключ (16 символов)",
        "totp_setup_hint": "Добавьте ключ вручную в Google Authenticator или отсканируйте URI.",
        "totp_confirm": "Подтвердите код из приложения",
        "totp_enabled_ok": "2FA успешно включена",
        "totp_disabled_ok": "2FA отключена",
        "security": "Безопасность",
        "backups": "Резервные копии",
        "backup_create": "Создать бэкап",
        "backup_verify": "Проверить",
        "backup_restore": "Восстановить",
        "backup_empty": "Бэкапов пока нет",
        "backup_dir": "Папка бэкапов",
    },
    "en": {
        "app_title": "Shift Online",
        "login": "Sign in",
        "logout": "Log out",
        "dashboard": "Dashboard",
        "shifts": "Shifts",
        "workers": "Workers",
        "tickets": "Tickets",
        "med": "Medical checks",
        "schedules": "Schedules",
        "users": "Users",
        "profile": "Profile",
        "notifications": "Notifications",
                "report": "Report",
        "lang": "RU",
        "search": "Search…",
        "save": "Save",
        "cancel": "Cancel",
        "ok": "OK",
        "error": "Error",
        "success": "Success",
        "import": "Import",
        "export": "Export",
        "clear_cache": "Clear API cache",
        "admin": "Administrator",
        "user": "User",
        "login_hint": "Enter login and password.",
        "db_error": "No MySQL connection.",
        "bad_creds": "Wrong login or password, or account is blocked.",
        "forgot": "Contact the administrator to reset the password.\nAdmin can reset it in the Users section.",
                        "window_restored": "Window size and position restored",
        "totp_title": "Two-factor authentication",
        "totp_prompt": "Enter the 6-digit code from Google Authenticator",
        "totp_invalid": "Invalid 2FA code",
        "totp_enable": "Enable 2FA (Google Authenticator)",
        "totp_disable": "Disable 2FA",
        "totp_secret_label": "Secret key (16 characters)",
        "totp_setup_hint": "Add the key manually in Google Authenticator or use the URI.",
        "totp_confirm": "Confirm the code from the app",
        "totp_enabled_ok": "2FA enabled successfully",
        "totp_disabled_ok": "2FA disabled",
        "security": "Security",
        "backups": "Backups",
        "backup_create": "Create backup",
        "backup_verify": "Verify",
        "backup_restore": "Restore",
        "backup_empty": "No backups yet",
        "backup_dir": "Backups folder",
    },
}


def tr(key: str) -> str:
    """Перевод ключа на текущий язык."""
    return _I18N.get(_LANG, _I18N["ru"]).get(key, key)


def set_lang(code: str) -> None:
    global _LANG
    if code in _I18N:
        _LANG = code


def toggle_lang() -> str:
    set_lang("en" if _LANG == "ru" else "ru")
    return _LANG


def app_icon_path() -> str:
    """Путь к иконке приложения (рядом с main.py или в assets/)."""
    here = _Path(__file__).resolve().parent
    for p in (
        here / "assets" / "app_icon.png",
        here / "app_icon.png",
        here / "generated" / "app_icon.png",
    ):
        if p.is_file():
            return str(p)
    return ""


def _cls(w, name):
    w.setProperty("class", name)
    w.style().unpolish(w)
    w.style().polish(w)
    return w


def lb(text, size=12, bold=False, color=None, align=Qt.AlignLeft):
    w = QLabel(str(text))
    cls = {11: "lbl11", 12: "lbl12", 13: "lbl13", 14: "lbl14", 15: "lbl15", 22: "lbl22"}.get(size, "lbl12")
    if bold and size not in (13, 14, 15, 22):
        cls = "lbl13"
    _cls(w, cls)
    w.setAlignment(align)
    w.setWordWrap(True)
    return w


def btn_dark(text, h=34):
    b = QPushButton(text)
    b.setFixedHeight(h)
    b.setCursor(Qt.PointingHandCursor)
    return _cls(b, "dark")


def chip(text, active=False):
    w = QLabel(text)
    return _cls(w, "chipActive" if active else "chip")


def card():
    f = QFrame()
    return _cls(f, "card")


def hline():
    f = QFrame()
    f.setFixedHeight(1)
    return _cls(f, "hline")


def toast(parent, title: str, text: str, ms: int = 3500):
    """Всплывающее уведомление с автозакрытием (toast-стиль)."""
    box = QMessageBox(parent)
    box.setWindowTitle(title or tr("success"))
    box.setText(text)
    box.setIcon(QMessageBox.Information)
    box.setStandardButtons(QMessageBox.Ok)
    QTimer.singleShot(ms, box.accept)
    box.show()
    return box


class LoginPage(QWidget):
    def __init__(self, on_ok):
        super().__init__()
        self.ui = Ui_LoginWindow()
        self.ui.setupUi(self)
        self.on_ok = on_ok
        self.ui.btnLogin.clicked.connect(self._go)
        self.ui.btnForgot.clicked.connect(
            lambda: QMessageBox.information(
                self, "Восстановление",
                "Обратитесь к администратору для сброса пароля.\n"
                "Админ может сбросить пароль в разделе «Пользователи».",
            )
        )
        self.ui.editPassword.returnPressed.connect(self._go)
        self.ui.editLogin.returnPressed.connect(self._go)
        QShortcut(QKeySequence("Ctrl+Return"), self, self._go)

    def _go(self):
        login = self.ui.editLogin.text().strip()
        password = self.ui.editPassword.text()
        if not login or not password:
            QMessageBox.warning(self, "Ошибка", tr("login_hint"))
            return
        ok, msg = check_connection()
        if not ok:
            QMessageBox.critical(
                self, "База данных",
                f"{tr('db_error')}\n\n{msg}\n\n"
                "Проверьте настройки в db.py (хост, порт, пароль) и что сервер запущен.",
            )
            return
        user = authenticate(login, password)
        if user is None:
            write_audit(None, "login_failed", "users", None, new_value={"login": login})
            QMessageBox.warning(self, "Ошибка", tr("bad_creds"))
            return
        # 2FA: если включена — запросить код Google Authenticator
        if user.totp_enabled:
            if not user.totp_secret:
                QMessageBox.warning(
                    self, tr("totp_title"),
                    "2FA включена, но секрет отсутствует. Обратитесь к администратору.",
                )
                return
            code = self._ask_totp_code()
            if code is None:
                return  # отмена
            if not verify_totp(user.totp_secret, code):
                write_audit(user.id, "login_2fa_failed", "users", user.id)
                QMessageBox.warning(self, tr("totp_title"), tr("totp_invalid"))
                return
        write_audit(user.id, "login", "users", user.id, new_value={"login": user.login, "2fa": user.totp_enabled})
        app_log("info", "login", login=user.login, totp=user.totp_enabled)
        self.on_ok(user)

    def _ask_totp_code(self) -> Optional[str]:
        """Диалог ввода 6-значного кода Google Authenticator."""
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("totp_title"))
        dlg.setMinimumWidth(320)
        form = QFormLayout(dlg)
        form.addRow(QLabel(tr("totp_prompt")))
        edit = QLineEdit()
        edit.setMaxLength(6)
        edit.setPlaceholderText("000000")
        edit.setEchoMode(QLineEdit.Password)
        form.addRow("Код:", edit)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("ok"))
        buttons.button(QDialogButtonBox.Cancel).setText(tr("cancel"))
        form.addRow(buttons)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        edit.returnPressed.connect(dlg.accept)
        if dlg.exec() != QDialog.Accepted:
            return None
        return edit.text().strip()


class AppShell(QWidget):
    ADMIN_ONLY = ("workers", "schedules", "users", "backups")

    def __init__(self, on_logout, user: AuthUser):
        super().__init__()
        self.on_logout = on_logout
        self.user = user
        self.ui = Ui_AppShell()
        self.ui.setupUi(self)
        self.ui.userLabel.setText(user.full_name)
        self.ui.btnReport.clicked.connect(self.export_report)

        # Кнопка смены языка RU/EN
        self.btn_lang = QPushButton(tr("lang"))
        self.btn_lang.setFixedHeight(28)
        self.btn_lang.setCursor(Qt.PointingHandCursor)
        self.btn_lang.setToolTip("Switch language / Сменить язык")
        self.btn_lang.clicked.connect(self._toggle_language)
        # вставляем рядом с отчётом, если есть layout шапки
        try:
            header = self.ui.btnReport.parent().layout()
            if header is not None:
                header.addWidget(self.btn_lang)
            else:
                self.ui.btnReport.parent().layout()  # no-op
        except Exception:
            pass

        self.nav = {
            "dashboard": self.ui.btnDashboard,
            "shifts": self.ui.btnShifts,
            "workers": self.ui.btnWorkers,
            "tickets": self.ui.btnTickets,
            "med": self.ui.btnMed,
            "notifications": self.ui.btnNotifications,
            "schedules": self.ui.btnSchedules,
            "profile": self.ui.btnProfile,
        }
        for key, btn in self.nav.items():
            btn.clicked.connect(lambda checked=False, k=key: self.go(k))

        if not user.is_admin:
            for key in self.ADMIN_ONLY:
                if key in self.nav:
                    self.nav[key].setVisible(False)

        QShortcut(QKeySequence("Ctrl+F"), self, self._focus_search)
        QShortcut(QKeySequence("Ctrl+S"), self, self._quick_save_hint)
        QShortcut(QKeySequence("F5"), self, self._refresh_current)

        self._search_edit: Optional[QLineEdit] = None
        self._current_shift_id: Optional[int] = None
        self._filter_shift_status = ""
        self._filter_worker_status = ""
        self._filter_worker_search = ""
        self._filter_include_deleted = False

        self.pages = {}
        self._backup_timer = None
        self._build()
        self.go("dashboard")
        if self.user.is_admin:
            self._start_auto_backup_timer()

    def _focus_search(self):
        if self._search_edit is not None:
            self._search_edit.setFocus()
            self._search_edit.selectAll()
        else:
            toast(self, "Поиск", "Поле поиска не на этой странице")

    def _quick_save_hint(self):
        toast(self, "Сохранение", "Сохранение доступно в открытом диалоге (Ctrl+S)")

    def _refresh_current(self):
        name = None
        for k, w in self.pages.items():
            if self.ui.stack.currentWidget() is w:
                name = k
                break
        if name and name != "shift_detail":
            self._rebuild_page(name)
            toast(self, "Обновлено", f"Страница «{name}» перезагружена из БД")

    def _build(self):
        self.pages["dashboard"] = self._dash()
        self.pages["shifts"] = self._shifts()
        self.pages["shift_detail"] = self._shift_detail()
        self.pages["workers"] = self._workers()
        self.pages["tickets"] = self._tickets()
        self.pages["med"] = self._med()
        self.pages["notifications"] = self._notif()
        self.pages["schedules"] = self._sched()
        self.pages["profile"] = self._profile()
        if self.user.is_admin:
            self.pages["users"] = self._users_page()
            self.pages["backups"] = self._page_backups()
            btn_users = QPushButton("Пользователи")
            btn_users.setCursor(Qt.PointingHandCursor)
            btn_users.clicked.connect(lambda: self.go("users"))
            self.nav["users"] = btn_users
            lay = self.ui.sideLayout
            lay.insertWidget(lay.count() - 1, btn_users)
            btn_backups = QPushButton(tr("backups"))
            btn_backups.setCursor(Qt.PointingHandCursor)
            btn_backups.clicked.connect(lambda: self.go("backups"))
            self.nav["backups"] = btn_backups
            lay.insertWidget(lay.count() - 1, btn_backups)
        for w in self.pages.values():
            self.ui.stack.addWidget(w)

    def go(self, name):
        if name not in self.pages:
            return
        if not self.user.is_admin and name in self.ADMIN_ONLY:
            return
        self._current_page = name
        self.ui.stack.setCurrentWidget(self.pages[name])
        if self.user.is_admin:
            titles = {
                "dashboard": "Дашборд", "shifts": "Смены", "shift_detail": "Детали смены",
                "workers": "Вахтовики", "tickets": "Билеты", "med": "Медосмотры",
                "notifications": "Уведомления", "schedules": "Графики",
                "profile": "Профиль", "users": "Пользователи", "backups": "Резервные копии",             }
        else:
            titles = {
                "dashboard": "Мой кабинет", "shifts": "Мои смены", "shift_detail": "Моя смена",
                "workers": "Вахтовики", "tickets": "Мои билеты", "med": "Мой медосмотр",
                "notifications": "Уведомления", "schedules": "Графики", "profile": "Профиль",             }
        self.ui.pageTitle.setText(titles.get(name, name))
        nk = "shifts" if name == "shift_detail" else name
        for k, b in self.nav.items():
            b.setProperty("active", "true" if k == nk else "false")
            b.style().unpolish(b)
            b.style().polish(b)


    def _toggle_language(self):
        """Переключение RU ↔ EN."""
        code = toggle_lang()
        try:
            QSettings("VahtaOnline", "Desktop").setValue("lang", code)
        except Exception:
            pass
        if hasattr(self, "btn_lang"):
            self.btn_lang.setText(tr("lang"))
        win = self.window()
        if win is not None:
            role = tr("admin") if self.user.is_admin else tr("user")
            win.setWindowTitle(f"{tr('app_title')} — {self.user.full_name} ({role})")
        label_map = {
            "dashboard": "dashboard", "shifts": "shifts", "workers": "workers",
            "tickets": "tickets", "med": "med", "schedules": "schedules",
            "users": "users", "profile": "profile", "notifications": "notifications",
                    }
        for key, btn in getattr(self, "nav", {}).items():
            if key in label_map and hasattr(btn, "setText"):
                try:
                    btn.setText(tr(label_map[key]))
                except Exception:
                    pass
        if hasattr(self.ui, "btnReport"):
            try:
                self.ui.btnReport.setText(tr("report"))
            except Exception:
                pass
        toast(self, tr("success"), f"Language: {code.upper()}", 2000)
        try:
            self._rebuild_page(getattr(self, "_current_page", "dashboard"))
        except Exception:
            pass


    def export_report(self):
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
        if self.user.is_admin:
            base_name = f"otchet_admin_{stamp}"
            header = ["Раздел", "Показатель", "Значение"]
            rows = []
            try:
                st = fetch_dashboard_stats()
                rows = [
                    ["Смены", "Активные смены", str(st.get("active_shifts", 0))],
                    ["Смены", "На смене (in_progress)", str(st.get("on_shift", 0))],
                    ["Билеты", "На сегодня", str(st.get("tickets_today", 0))],
                    ["Медосмотры", "Истекают (14 дней)", str(st.get("med_expiring", 0))],
                ]
                for sh in fetch_recent_shifts(limit=50):
                    rows.append([
                        "Смена",
                        f"#{sh['id']} {sh['full_name']} {sh['location']} {sh['period']}",
                        sh["status_ru"],
                    ])
            except Exception:
                rows = [["Ошибка", "Не удалось загрузить данные", ""]]
        else:
            base_name = f"otchet_{self.user.login}_{stamp}"
            header = ["Поле", "Значение", ""]
            rows = [
                ["ФИО", self.user.full_name, ""],
                ["Логин", self.user.login, ""],
                ["Роль", self.user.role_name, ""],
            ]
            vid = resolve_vahrovik_id(self.user)
            if vid:
                for sh in fetch_recent_shifts(limit=3, vahrovik_id=vid):
                    rows.append(["Смена", f"#{sh['id']} {sh['location']} {sh['period']} — {sh['status_ru']}", ""])
                for t in fetch_tickets(vahrovik_id=vid, limit=5):
                    rows.append(["Билет", f"{t['flight_no']} {t['route']} — {t['status_ru']}", ""])

        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчёт",
            base_name + ".csv",
            "CSV (*.csv);;Excel (*.xlsx);;PDF (*.pdf)",
        )
        if not path:
            return

        # Определяем формат по фильтру или расширению
        filt = (selected_filter or "").lower()
        low = path.lower()
        if "xlsx" in filt or low.endswith(".xlsx"):
            fmt = "xlsx"
            if not low.endswith(".xlsx"):
                path += ".xlsx"
        elif "pdf" in filt or low.endswith(".pdf"):
            fmt = "pdf"
            if not low.endswith(".pdf"):
                path += ".pdf"
        else:
            fmt = "csv"
            if not low.endswith(".csv"):
                path += ".csv"

        title = "Вахта Онлайн — отчёт"
        meta = f"{self.user.full_name} · {self.user.role_name} · {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        try:
            if fmt == "csv":
                with open(path, "w", newline="", encoding="utf-8-sig") as f:
                    w = csv.writer(f, delimiter=";")
                    w.writerow([title, meta])
                    w.writerow([])
                    w.writerow(header)
                    w.writerows(rows)
            elif fmt == "xlsx":
                self._export_xlsx(path, title, meta, header, rows)
            else:
                self._export_pdf(path, title, meta, header, rows)
            write_audit(
                self.user.id, f"export_{fmt}", "report", None,
                new_value={"path": path, "format": fmt, "rows": len(rows)},
            )
            QMessageBox.information(self, "Отчёт", f"Сохранено ({fmt.upper()}):\n{path}")
        except ImportError as e:
            QMessageBox.warning(
                self, "Библиотека",
                f"Для формата {fmt.upper()} установите пакет:\n"
                f"  pip install openpyxl reportlab\n\n{e}",
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{e}")

    def _export_xlsx(self, path: str, title: str, meta: str, header: list, rows: list) -> None:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

        wb = Workbook()
        ws = wb.active
        ws.title = "Отчёт"
        ws["A1"] = title
        ws["A1"].font = Font(bold=True, size=14)
        ws["A2"] = meta
        ws["A2"].font = Font(italic=True, color="666666")
        thin = Border(
            left=Side(style="thin", color="CCCCCC"),
            right=Side(style="thin", color="CCCCCC"),
            top=Side(style="thin", color="CCCCCC"),
            bottom=Side(style="thin", color="CCCCCC"),
        )
        header_fill = PatternFill("solid", fgColor="1F4E79")
        header_font = Font(bold=True, color="FFFFFF")
        start_row = 4
        for col, name in enumerate(header, 1):
            cell = ws.cell(start_row, col, name)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin
        for r_i, row in enumerate(rows, start_row + 1):
            for c_i, val in enumerate(row, 1):
                cell = ws.cell(r_i, c_i, val if val is not None else "")
                cell.border = thin
        for col in ws.columns:
            letter = col[0].column_letter
            width = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[letter].width = min(max(width + 2, 12), 48)
        wb.save(path)

    def _export_pdf(self, path: str, title: str, meta: str, header: list, rows: list) -> None:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        # Попытка подключить шрифт с кириллицей (Windows/Linux)
        font_name = "Helvetica"
        for candidate in (
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ):
            try:
                from pathlib import Path as _P
                if _P(candidate).is_file():
                    pdfmetrics.registerFont(TTFont("ReportFont", candidate))
                    font_name = "ReportFont"
                    break
            except Exception:
                continue

        doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                               topMargin=15 * mm, bottomMargin=15 * mm)
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name="RuTitle", fontName=font_name, fontSize=14, leading=18, spaceAfter=6))
        styles.add(ParagraphStyle(name="RuMeta", fontName=font_name, fontSize=9, leading=12, textColor=colors.grey))
        styles.add(ParagraphStyle(name="RuCell", fontName=font_name, fontSize=9, leading=11))

        story = [
            Paragraph(title, styles["RuTitle"]),
            Paragraph(meta, styles["RuMeta"]),
            Spacer(1, 8),
        ]
        data = [[Paragraph(str(h), styles["RuCell"]) for h in header]]
        for row in rows:
            data.append([Paragraph(str(c) if c is not None else "", styles["RuCell"]) for c in row])

        col_w = [50 * mm, 80 * mm, 40 * mm][: len(header)]
        table = Table(data, colWidths=col_w, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), font_name),
            ("FONTNAME", (0, 1), (-1, -1), font_name),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F8FC")]),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(table)
        doc.build(story)

    def _rebuild_page(self, name: str):
        builders = {
            "dashboard": self._dash, "shifts": self._shifts, "workers": self._workers,
            "tickets": self._tickets, "med": self._med, "notifications": self._notif,
            "schedules": self._sched, "profile": self._profile, "users": self._users_page, "backups": self._page_backups,
        }
        if name not in builders:
            return
        old = self.pages.get(name)
        if old is not None:
            self.ui.stack.removeWidget(old)
            old.deleteLater()
        self.pages[name] = builders[name]()
        self.ui.stack.addWidget(self.pages[name])
        self.go(name)


    def _dlg_add_worker(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Новый вахтовик")
        dlg.setMinimumWidth(380)
        form = QFormLayout(dlg)
        e_name = QLineEdit(); e_name.setPlaceholderText("Фамилия Имя Отчество")
        e_tab = QLineEdit(); e_tab.setPlaceholderText("Табельный №")
        e_phone = QLineEdit(); e_email = QLineEdit()
        form.addRow("ФИО *", e_name); form.addRow("Таб. № *", e_tab)
        form.addRow("Телефон", e_phone); form.addRow("Email", e_email)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Сохранить")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        form.addRow(buttons)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        QShortcut(QKeySequence("Ctrl+S"), dlg, dlg.accept)
        if dlg.exec() != QDialog.Accepted:
            return
        ok, msg = create_vahrovik(e_name.text(), e_tab.text(),
            phone=e_phone.text().strip() or None, email=e_email.text().strip() or None)
        if ok:
            write_audit(self.user.id, "create", "vahroviki", None, new_value={"name": e_name.text()})
            QMessageBox.information(self, "Вахтовики", msg)
            self._rebuild_page("workers"); self._rebuild_page("dashboard")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _dlg_edit_worker(self, wid: int, data: dict):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Редактировать #{wid}")
        dlg.setMinimumWidth(380)
        form = QFormLayout(dlg)
        e_name = QLineEdit(data.get("full_name", ""))
        e_tab = QLineEdit(data.get("personnel_no", ""))
        e_phone = QLineEdit(data.get("phone") or "")
        e_email = QLineEdit(data.get("email") or "")
        cb_st = QComboBox()
        for code, ru in [("active", "Активен"), ("vacation", "Отпуск"), ("fired", "Уволен")]:
            cb_st.addItem(ru, code)
            if data.get("status") == code:
                cb_st.setCurrentIndex(cb_st.count() - 1)
        form.addRow("ФИО *", e_name); form.addRow("Таб. № *", e_tab)
        form.addRow("Телефон", e_phone); form.addRow("Email", e_email); form.addRow("Статус", cb_st)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Сохранить")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        form.addRow(buttons)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        QShortcut(QKeySequence("Ctrl+S"), dlg, dlg.accept)
        if dlg.exec() != QDialog.Accepted:
            return
        ok, msg = update_vahrovik(wid, full_name=e_name.text(), personnel_no=e_tab.text(),
            phone=e_phone.text().strip() or None, email=e_email.text().strip() or None,
            status=cb_st.currentData())
        if ok:
            write_audit(self.user.id, "update", "vahroviki", wid)
            QMessageBox.information(self, "Вахтовики", msg)
            self._rebuild_page("workers")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _dlg_import_workers(self):
        """Мастер импорта вахтовиков: CSV / Excel / JSON + сопоставление колонок + предпросмотр."""
        path, selected = QFileDialog.getOpenFileName(
            self,
            "Импорт вахтовиков",
            "",
            "CSV (*.csv);;Excel (*.xlsx *.xls);;JSON (*.json);;Все файлы (*)",
        )
        if not path:
            return

        raw_rows: list[dict] = []
        headers: list[str] = []

        try:
            low = path.lower()
            if low.endswith((".xlsx", ".xls")):
                try:
                    from openpyxl import load_workbook
                except ImportError:
                    QMessageBox.critical(
                        self, "Импорт",
                        "Для Excel нужен пакет:\npip install openpyxl"
                    )
                    return
                wb = load_workbook(path, read_only=True, data_only=True)
                ws = wb.active
                rows_iter = ws.iter_rows(values_only=True)
                first = next(rows_iter, None)
                if not first:
                    QMessageBox.warning(self, "Импорт", "Файл пуст.")
                    return
                headers = [str(c).strip() if c is not None else f"col{i}" for i, c in enumerate(first)]
                for row in rows_iter:
                    if all(c is None or str(c).strip() == "" for c in row):
                        continue
                    raw_rows.append({
                        headers[i]: ("" if c is None else str(c).strip())
                        for i, c in enumerate(row) if i < len(headers)
                    })
                wb.close()

            elif low.endswith(".json"):
                import json as _json
                with open(path, "r", encoding="utf-8") as f:
                    data = _json.load(f)
                if isinstance(data, dict):
                    data = data.get("data") or data.get("items") or data.get("vahroviki") or [data]
                if not isinstance(data, list) or not data:
                    QMessageBox.warning(self, "Импорт", "JSON должен содержать список объектов.")
                    return
                raw_rows = [
                    {k: ("" if v is None else str(v).strip()) for k, v in item.items()}
                    for item in data if isinstance(item, dict)
                ]
                headers = list(raw_rows[0].keys()) if raw_rows else []

            else:  # CSV
                with open(path, "r", encoding="utf-8-sig") as f:
                    sample = f.read(4096)
                    f.seek(0)
                    try:
                        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
                    except csv.Error:
                        dialect = csv.excel
                        dialect.delimiter = ";"
                    reader = csv.DictReader(f, dialect=dialect)
                    if not reader.fieldnames:
                        QMessageBox.warning(self, "Импорт", "CSV пуст или без заголовков.")
                        return
                    headers = [h.strip() for h in reader.fieldnames]
                    for raw in reader:
                        raw_rows.append({k: (v or "").strip() for k, v in raw.items()})

        except Exception as e:
            QMessageBox.critical(self, "Импорт", f"Ошибка чтения файла:\n{e}")
            return

        if not raw_rows:
            QMessageBox.warning(self, "Импорт", "Нет строк для импорта.")
            return

        # --- Диалог сопоставления колонок ---
        dlg = QDialog(self)
        dlg.setWindowTitle("Сопоставление колонок")
        dlg.setMinimumWidth(560)
        dlg.setMinimumHeight(440)
        layout = QVBoxLayout(dlg)

        fname = path.replace("\\", "/").split("/")[-1]
        layout.addWidget(QLabel(f"<b>Файл:</b> {fname}  ·  строк: {len(raw_rows)}"))

        # Предпросмотр
        preview_table = QTableWidget(min(5, len(raw_rows)), len(headers))
        preview_table.setHorizontalHeaderLabels(headers)
        preview_table.horizontalHeader().setStretchLastSection(True)
        for r, row in enumerate(raw_rows[:5]):
            for c, h in enumerate(headers):
                preview_table.setItem(r, c, QTableWidgetItem(str(row.get(h, ""))[:50]))
        preview_table.setMaximumHeight(170)
        layout.addWidget(QLabel("Предпросмотр (первые 5 строк):"))
        layout.addWidget(preview_table)

        layout.addWidget(QLabel("<b>Сопоставьте колонки файла с полями БД:</b>"))
        form = QFormLayout()
        target_fields = [
            ("full_name", "ФИО *"),
            ("personnel_no", "Табельный № *"),
            ("phone", "Телефон"),
            ("email", "Email"),
            ("status", "Статус (active/vacation/fired)"),
        ]
        combos: dict[str, QComboBox] = {}
        auto_map = {
            "full_name": ("full_name", "fio", "фио", "имя", "name", "ф.и.о."),
            "personnel_no": ("personnel_no", "tab_no", "таб", "табельный", "таб.№", "табельный номер", "номер"),
            "phone": ("phone", "телефон", "тел", "mobile"),
            "email": ("email", "почта", "e-mail", "mail"),
            "status": ("status", "статус", "state"),
        }

        for key, label in target_fields:
            cb = QComboBox()
            cb.addItem("— не использовать —", "")
            for h in headers:
                cb.addItem(h, h)
            for i, h in enumerate(headers):
                hl = h.lower().strip()
                if any(a in hl for a in auto_map.get(key, ())):
                    cb.setCurrentIndex(i + 1)
                    break
            combos[key] = cb
            form.addRow(label, cb)

        layout.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("Далее")
        btns.button(QDialogButtonBox.Cancel).setText("Отмена")
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        layout.addWidget(btns)

        if dlg.exec() != QDialog.Accepted:
            return

        mapping = {key: cb.currentData() for key, cb in combos.items()}
        if not mapping.get("full_name") or not mapping.get("personnel_no"):
            QMessageBox.warning(self, "Импорт", "Обязательно сопоставьте ФИО и табельный номер.")
            return

        clean_rows = []
        for raw in raw_rows:
            clean = {}
            for target, src in mapping.items():
                if src:
                    clean[target] = raw.get(src, "").strip()
            clean_rows.append(clean)

        preview_txt = "\n".join(
            f"{r.get('full_name', '?')} · №{r.get('personnel_no', '?')}" for r in clean_rows[:8]
        )
        more = f"\n… ещё {len(clean_rows) - 8}" if len(clean_rows) > 8 else ""
        reply = QMessageBox.question(
            self,
            "Подтверждение импорта",
            f"Будет обработано строк: {len(clean_rows)}\n\n{preview_txt}{more}\n\nПродолжить?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        ok_c, err_c, msgs = import_vahroviki_rows(clean_rows, user_id=self.user.id)
        write_audit(
            self.user.id,
            "import_csv",
            "vahroviki",
            None,
            new_value={
                "ok": ok_c,
                "errors": err_c,
                "file": path,
                "format": path.split(".")[-1].lower(),
            },
        )

        detail = "\n".join(msgs[:15])
        if len(msgs) > 15:
            detail += f"\n… ещё {len(msgs) - 15} сообщений"

        QMessageBox.information(
            self,
            "Импорт завершён",
            f"Успешно: {ok_c}\nОшибок: {err_c}\n\n{detail}",
        )
        self._rebuild_page("workers")
        self._rebuild_page("dashboard")

    def _dlg_add_shift(self):
        workers = fetch_vahroviki_simple()
        locations = fetch_locations()
        schedules = fetch_schedules()
        if not workers:
            QMessageBox.warning(self, "Смены", "Сначала добавьте вахтовиков в БД."); return
        if not locations:
            QMessageBox.warning(self, "Смены", "В БД нет локаций. Импортируйте SQL-дамп."); return
        dlg = QDialog(self); dlg.setWindowTitle("Новая смена"); dlg.setMinimumWidth(420)
        form = QFormLayout(dlg)
        cb_w = QComboBox()
        for w in workers:
            cb_w.addItem(f"{w['full_name']} (№{w['personnel_no']})", w["id"])
        cb_l = QComboBox()
        for loc in locations:
            cb_l.addItem(loc["name"], loc["id"])
        d_start = QDateEdit(QDate.currentDate()); d_start.setCalendarPopup(True); d_start.setDisplayFormat("yyyy-MM-dd")
        d_end = QDateEdit(QDate.currentDate().addDays(30)); d_end.setCalendarPopup(True); d_end.setDisplayFormat("yyyy-MM-dd")
        cb_sch = QComboBox(); cb_sch.addItem("— без графика —", None)
        for s in schedules:
            cb_sch.addItem(s["name"], s["id"])
        form.addRow("Вахтовик *", cb_w); form.addRow("Локация *", cb_l)
        form.addRow("Начало *", d_start); form.addRow("Конец *", d_end); form.addRow("График", cb_sch)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Создать")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        form.addRow(buttons)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        QShortcut(QKeySequence("Ctrl+S"), dlg, dlg.accept)
        if dlg.exec() != QDialog.Accepted:
            return
        ok, msg = create_shift(
            vahrovik_id=cb_w.currentData(), location_id=cb_l.currentData(),
            start_date=d_start.date().toString("yyyy-MM-dd"),
            end_date=d_end.date().toString("yyyy-MM-dd"),
            status="new", schedule_id=cb_sch.currentData(), created_by=self.user.id)
        if ok:
            write_audit(self.user.id, "create", "shifts", None, new_value={"msg": msg})
            QMessageBox.information(self, "Смены", msg)
            self._rebuild_page("shifts"); self._rebuild_page("dashboard")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _dlg_add_ticket(self):
        workers = fetch_vahroviki_simple()
        if not workers:
            QMessageBox.warning(self, "Билеты", "Нет вахтовиков в БД."); return
        dlg = QDialog(self); dlg.setWindowTitle("Бронь билета · Транспортное API"); dlg.setMinimumWidth(540)
        form = QFormLayout(dlg)
        cb_w = QComboBox()
        for w in workers:
            cb_w.addItem(w["full_name"], w["id"])
        cb_tr = QComboBox()
        cb_tr.addItem("Самолёт", TRANSPORT_PLANE); cb_tr.addItem("Поезд", TRANSPORT_TRAIN); cb_tr.addItem("Автобус", TRANSPORT_BUS)
        e_from = QComboBox(); e_from.setEditable(True)
        e_to = QComboBox(); e_to.setEditable(True)
        cities = sorted({c for pair in get_popular_routes() for c in pair})
        for c in cities:
            e_from.addItem(c); e_to.addItem(c)
        e_from.setCurrentText("Москва"); e_to.setCurrentText("Ноябрьск")
        d_dep = QDateEdit(QDate.currentDate().addDays(1)); d_dep.setCalendarPopup(True); d_dep.setDisplayFormat("yyyy-MM-dd")
        cb_options = QComboBox(); cb_options.setMinimumWidth(440)
        cb_options.addItem("— нажмите «Найти рейсы» —", None)
        api_mode = "Яндекс.Расписания" if is_yandex_enabled() else "мок"
        lbl_info = QLabel(f"Источник: {api_mode}")
        lbl_info.setWordWrap(True); _cls(lbl_info, "lbl11")
        btn_search = QPushButton("Найти рейсы"); btn_search.setCursor(Qt.PointingHandCursor)
        _cls(btn_search, "dark"); btn_search.setFixedHeight(30)
        form.addRow("Вахтовик *", cb_w); form.addRow("Транспорт *", cb_tr)
        form.addRow("Откуда *", e_from); form.addRow("Куда *", e_to)
        form.addRow("Дата отправления *", d_dep); form.addRow(btn_search)
        form.addRow("Вариант рейса *", cb_options); form.addRow(lbl_info)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Забронировать")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        form.addRow(buttons)

        def do_search():
            tr = cb_tr.currentData(); fr = e_from.currentText().strip(); to = e_to.currentText().strip()
            dt = d_dep.date().toString("yyyy-MM-dd")
            if not fr or not to:
                QMessageBox.warning(dlg, "Поиск", "Укажите города"); return
            cb_options.clear(); cb_options.addItem("Идёт поиск…", None); dlg.repaint()
            try:
                opts = search_transport(tr, fr, to, dt)
            except Exception as ex:
                cb_options.clear(); cb_options.addItem("Ошибка API", None)
                lbl_info.setText(f"Ошибка: {ex}"); return
            cb_options.clear()
            if not opts:
                cb_options.addItem("Рейсов не найдено", None)
                lbl_info.setText("Вариантов нет."); return
            for opt in opts:
                cb_options.addItem(format_option_label(opt), opt)
            best = opts[0]
            src = best.get("source", "api")
            prices = [o["price"] for o in opts if o.get("price") is not None and float(o.get("price") or 0) > 0]
            price_s = f"от {int(min(prices)):,} ₽".replace(",", " ") if prices else "цена по запросу"
            lbl_info.setText(f"Найдено {len(opts)} · {best.get('carrier', '')} · {price_s} · {src}")

        btn_search.clicked.connect(do_search)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        QShortcut(QKeySequence("Ctrl+S"), dlg, dlg.accept)
        if dlg.exec() != QDialog.Accepted:
            return
        selected = cb_options.currentData()
        if not selected or not isinstance(selected, dict):
            QMessageBox.warning(self, "Билеты", "Сначала найдите и выберите рейс."); return
        ok, msg = create_ticket(
            vahrovik_id=cb_w.currentData(), transport=selected["transport"],
            depart_at=selected["depart_at"], arrive_at=selected.get("arrive_at"),
            flight_no=selected.get("flight_no"), from_city=selected.get("from_city"),
            to_city=selected.get("to_city"), price=selected.get("price"),
            external_id=selected.get("external_id"), status="booked")
        if ok:
            write_audit(self.user.id, "create", "tickets", None, new_value=selected)
            QMessageBox.information(self, "Билеты", msg)
            self._rebuild_page("tickets"); self._rebuild_page("dashboard")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _dlg_add_med(self):
        workers = fetch_vahroviki_simple()
        if not workers:
            QMessageBox.warning(self, "Медосмотры", "Нет вахтовиков."); return
        dlg = QDialog(self); dlg.setWindowTitle("Новый медосмотр"); dlg.setMinimumWidth(380)
        form = QFormLayout(dlg)
        cb_w = QComboBox()
        for w in workers:
            cb_w.addItem(w["full_name"], w["id"])
        d_check = QDateEdit(QDate.currentDate()); d_check.setCalendarPopup(True); d_check.setDisplayFormat("yyyy-MM-dd")
        d_valid = QDateEdit(QDate.currentDate().addMonths(6)); d_valid.setCalendarPopup(True); d_valid.setDisplayFormat("yyyy-MM-dd")
        cb_res = QComboBox()
        cb_res.addItem("Годен", "fit"); cb_res.addItem("Не годен", "unfit"); cb_res.addItem("Ожидает", "pending")
        e_doc = QLineEdit(); e_doc.setPlaceholderText("ФИО врача")
        form.addRow("Вахтовик *", cb_w); form.addRow("Дата осмотра *", d_check)
        form.addRow("Годен до *", d_valid); form.addRow("Результат", cb_res); form.addRow("Врач", e_doc)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Сохранить")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        form.addRow(buttons)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        QShortcut(QKeySequence("Ctrl+S"), dlg, dlg.accept)
        if dlg.exec() != QDialog.Accepted:
            return
        ok, msg = create_med_check(
            vahrovik_id=cb_w.currentData(),
            check_date=d_check.date().toString("yyyy-MM-dd"),
            valid_until=d_valid.date().toString("yyyy-MM-dd"),
            result=cb_res.currentData(), doctor=e_doc.text().strip() or None)
        if ok:
            write_audit(self.user.id, "create", "med_checks", None)
            QMessageBox.information(self, "Медосмотры", msg)
            self._rebuild_page("med"); self._rebuild_page("dashboard")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _dlg_add_schedule(self):
        dlg = QDialog(self); dlg.setWindowTitle("Новый график"); dlg.setMinimumWidth(320)
        form = QFormLayout(dlg)
        e_name = QLineEdit(); e_name.setPlaceholderText("Например 30/30")
        e_on = QLineEdit("15"); e_off = QLineEdit("15")
        form.addRow("Название *", e_name); form.addRow("Дней вахты *", e_on); form.addRow("Дней отдыха *", e_off)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Создать")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        form.addRow(buttons)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        QShortcut(QKeySequence("Ctrl+S"), dlg, dlg.accept)
        if dlg.exec() != QDialog.Accepted:
            return
        try:
            days_on = int(e_on.text()); days_off = int(e_off.text())
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Дни должны быть числами"); return
        ok, msg = create_schedule(e_name.text(), days_on, days_off)
        if ok:
            write_audit(self.user.id, "create", "schedules", None, new_value={"name": e_name.text()})
            QMessageBox.information(self, "Графики", msg)
            self._rebuild_page("schedules")
        else:
            QMessageBox.warning(self, "Ошибка", msg)


    def _dash(self):
        p = QWidget()
        ui = Ui_DashboardPage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        lay = p.layout(); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(10)
        st = fetch_dashboard_stats()
        row = QHBoxLayout(); row.setSpacing(8)
        for title, key in [("Активные смены", "active_shifts"), ("На смене", "on_shift"),
                           ("Билеты сегодня", "tickets_today"), ("Мед. истекают", "med_expiring")]:
            c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(12, 10, 12, 10)
            cl.addWidget(lb(title, 11)); cl.addWidget(lb(str(st.get(key, 0)), 22, True)); row.addWidget(c)
        lay.addLayout(row)
        # Погода по основным локациям
        weather_box = card()
        wl = QVBoxLayout(weather_box)
        wl.setContentsMargins(12, 10, 12, 10)
        src = "OpenWeather" if is_openweather_enabled() else "мок"
        wl.addWidget(lb(f"Погода на локациях ({src})", 13, True))
        for city in ("Ноябрьск", "Сургут", "Новый Уренгой", "Тюмень"):
            w = get_weather(city)
            line = QHBoxLayout()
            line.addWidget(lb(city, 12, True))
            line.addWidget(lb(format_weather_label(w), 12))
            line.addStretch()
            wl.addLayout(line)
        lay.addWidget(weather_box)
        box = card(); bl = QVBoxLayout(box); bl.setContentsMargins(12, 10, 12, 10)
        bl.addWidget(lb("Последние смены", 13, True))
        vah_id = None if self.user.is_admin else resolve_vahrovik_id(self.user)
        for sh in fetch_recent_shifts(limit=6, vahrovik_id=vah_id):
            line = QHBoxLayout()
            line.addWidget(lb(f"#{sh['id']} {sh['full_name'][:18]}", 12))
            line.addWidget(lb(sh["location"][:14], 11)); line.addWidget(lb(sh["period"], 11))
            st_lbl = QLabel(sh["status_ru"]); _cls(st_lbl, "statusOut" if sh["is_new"] else "status")
            line.addWidget(st_lbl); line.addStretch(); bl.addLayout(line)
        lay.addWidget(box, 1)
        if self.user.is_admin:
            actions = QHBoxLayout()
            b1 = btn_dark("+ Смена", 32); b1.clicked.connect(self._dlg_add_shift)
            b2 = btn_dark("+ Вахтовик", 32); b2.clicked.connect(self._dlg_add_worker)
            b3 = btn_dark("Импорт CSV", 32); b3.clicked.connect(self._dlg_import_workers)
            b4 = btn_dark("Очистить кеш API", 32); b4.clicked.connect(self._clear_cache)
            b5 = btn_dark(tr("backup_create"), 32); b5.clicked.connect(self._do_create_backup)
            for b in (b1, b2, b3, b4, b5): actions.addWidget(b)
            actions.addStretch(); lay.addLayout(actions)
        return p

    def _clear_cache(self):
        n1 = clear_transport_cache()
        n2 = clear_weather_cache()
        n = n1 + n2
        write_audit(self.user.id, "clear_cache", "api_cache", None, new_value={"transport": n1, "weather": n2})
        QMessageBox.information(self, "Кеш", f"Удалено записей кеша: транспорт {n1}, погода {n2}")

    def _shifts(self):
        p = QWidget(); ui = Ui_ShiftsPage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        lay = p.layout(); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(8)
        filt = card(); filt.setFixedHeight(44); fl = QHBoxLayout(filt); fl.setContentsMargins(10, 6, 10, 6)
        cb_status = QComboBox()
        cb_status.addItem("Статус: Все", "")
        for code, ru in [("new", "Новая"), ("in_progress", "В работе"), ("done", "Заверш."), ("cancelled", "Отмена")]:
            cb_status.addItem(f"Статус: {ru}", code)
        if self._filter_shift_status:
            idx = cb_status.findData(self._filter_shift_status)
            if idx >= 0: cb_status.setCurrentIndex(idx)
        def on_status(i):
            self._filter_shift_status = cb_status.currentData() or ""
            self._rebuild_page("shifts")
        cb_status.currentIndexChanged.connect(on_status)
        fl.addWidget(cb_status); fl.addStretch()
        if self.user.is_admin:
            b_add = btn_dark("+ Создать", 28); b_add.clicked.connect(self._dlg_add_shift); fl.addWidget(b_add)
        lay.addWidget(filt)
        table = card(); tl = QVBoxLayout(table); tl.setContentsMargins(10, 8, 10, 8); tl.setSpacing(3)
        hdr = QHBoxLayout()
        for t, w in [("ID", 50), ("Вахтовик", 130), ("Локация", 90), ("Даты", 110), ("Статус", 70)]:
            x = lb(t, 11, True); x.setFixedWidth(w); hdr.addWidget(x)
        hdr.addStretch(); tl.addLayout(hdr); tl.addWidget(hline())
        vah_id = None if self.user.is_admin else resolve_vahrovik_id(self.user)
        rows = fetch_shifts_filtered(status=self._filter_shift_status, vahrovik_id=vah_id, limit=30)
        for sh in rows:
            row = QHBoxLayout(); sid = f"#{sh['id']}"
            for t, w in [(sid, 50), (sh["full_name"][:18], 130), (sh["location"][:14], 90), (sh["period"], 110)]:
                x = lb(t, 12); x.setFixedWidth(w); row.addWidget(x)
            b = QLabel(sh["status_ru"]); b.setFixedWidth(70); b.setAlignment(Qt.AlignCenter)
            _cls(b, "statusOut" if sh["is_new"] else "status"); row.addWidget(b)
            op = QPushButton("→"); op.setFixedWidth(28); op.setCursor(Qt.PointingHandCursor); _cls(op, "link")
            shift_id = sh["id"]
            op.clicked.connect(lambda checked=False, sid=shift_id: self._open_shift(sid)); row.addWidget(op)
            if self.user.is_admin and sh["status"] in ("new", "in_progress"):
                btn_st = QPushButton("↻"); btn_st.setFixedWidth(28); btn_st.setToolTip("Сменить статус")
                btn_st.setCursor(Qt.PointingHandCursor); _cls(btn_st, "link")
                btn_st.clicked.connect(lambda checked=False, sid=shift_id, st=sh["status"]: self._cycle_shift_status(sid, st))
                row.addWidget(btn_st)
            row.addStretch(); tl.addLayout(row)
        if not rows:
            tl.addWidget(lb("Нет смен", 12, align=Qt.AlignCenter))
        tl.addWidget(lb(f"Записей: {len(rows)}", 11, align=Qt.AlignCenter))
        lay.addWidget(table, 1)
        return p

    def _cycle_shift_status(self, shift_id: int, current: str):
        order = ["new", "in_progress", "done"]
        try:
            i = order.index(current); new_st = order[min(i + 1, len(order) - 1)]
        except ValueError:
            new_st = "in_progress"
        if new_st == current:
            QMessageBox.information(self, "Статус", "Дальнейший переход недоступен."); return
        ok, msg = update_shift_status(shift_id, new_st)
        if ok:
            write_audit(self.user.id, "update_status", "shifts", shift_id,
                        old_value={"status": current}, new_value={"status": new_st})
            toast(self, "Статус", msg)
            self._rebuild_page("shifts"); self._rebuild_page("dashboard")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _open_shift(self, shift_id: int):
        self._current_shift_id = shift_id
        old = self.pages.get("shift_detail")
        if old is not None:
            self.ui.stack.removeWidget(old); old.deleteLater()
        self.pages["shift_detail"] = self._shift_detail()
        self.ui.stack.addWidget(self.pages["shift_detail"])
        self.go("shift_detail")

    def _shift_detail(self):
        p = QWidget(); ui = Ui_ShiftDetailPage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        old = p.layout(); QWidget().setLayout(old)
        lay = QHBoxLayout(p); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(10)
        shift_id = getattr(self, "_current_shift_id", None)
        if shift_id is None:
            lst = fetch_recent_shifts(limit=1)
            if not self.user.is_admin:
                vid = resolve_vahrovik_id(self.user)
                lst = fetch_recent_shifts(limit=1, vahrovik_id=vid)
            shift_id = lst[0]["id"] if lst else None
        sh = fetch_shift_by_id(shift_id) if shift_id else None
        main = card(); ml = QVBoxLayout(main); ml.setContentsMargins(12, 10, 12, 10); ml.setSpacing(4)
        back = QPushButton("← К списку"); back.setCursor(Qt.PointingHandCursor); _cls(back, "link")
        back.clicked.connect(lambda: self.go("shifts")); ml.addWidget(back)
        ml.addWidget(lb("Основная информация", 13, True))
        if sh:
            for t, v in [("Вахтовик", sh["full_name"]), ("Локация", sh["location"]),
                         ("Период", sh["period"]),
                         ("График / Статус", f"{sh['schedule_name']} · {sh['status_ru']}")]:
                ml.addWidget(lb(t, 11))
                box = QLabel(v); _cls(box, "boxSoft"); box.setContentsMargins(8, 7, 8, 7); ml.addWidget(box)
        else:
            ml.addWidget(lb("Смена не найдена", 12))
        w = QFrame(); _cls(w, "boxSoft"); wl = QVBoxLayout(w); wl.setContentsMargins(8, 6, 8, 6)
        wl.addWidget(lb("Погода (OpenWeather)", 11, True))
        ml.addWidget(w); ml.addStretch()
        lay.addWidget(main, 3)
        side = QVBoxLayout(); side.setSpacing(8)
        t = card(); tl = QVBoxLayout(t); tl.setContentsMargins(10, 8, 10, 8); tl.addWidget(lb("Билеты", 13, True))
        tickets = fetch_tickets_for_shift(shift_id) if shift_id else []
        if tickets:
            for tk in tickets:
                box = QFrame(); _cls(box, "boxSoft"); bl = QVBoxLayout(box); bl.setContentsMargins(8, 6, 8, 6)
                bl.addWidget(lb(f"{tk['flight_no']} · {tk['transport']}", 12, True))
                bl.addWidget(lb(f"{tk['route']} · {tk['status_ru']}", 11)); tl.addWidget(box)
        else:
            tl.addWidget(lb("Нет билетов", 11))
        if self.user.is_admin:
            tl.addWidget(btn_dark("+ Билет", 30))
        side.addWidget(t)
        m = card(); mdl = QVBoxLayout(m); mdl.setContentsMargins(10, 8, 10, 8); mdl.addWidget(lb("Медосмотр", 13, True))
        med = fetch_med_for_vahrovik(sh["vahrovik_id"]) if sh else None
        if med:
            for s in [f"Пройден: {med['check_date']}", f"До: {med['valid_until']}", f"{med['result_ru']} · {med['doctor']}"]:
                mdl.addWidget(lb(s, 12))
        else:
            mdl.addWidget(lb("Нет данных", 12))
        side.addWidget(m); side.addStretch(); lay.addLayout(side, 2)
        return p


    def _workers(self):
        p = QWidget(); ui = Ui_WorkersPage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        lay = p.layout(); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(10)
        filt = card(); filt.setFixedHeight(44); fl = QHBoxLayout(filt); fl.setContentsMargins(10, 6, 10, 6)
        e = QLineEdit(); e.setPlaceholderText("Поиск ФИО / таб.№  (Ctrl+F)")
        e.setText(self._filter_worker_search); self._search_edit = e
        cb_st = QComboBox(); cb_st.addItem("Статус: Все", "")
        for code, ru in [("active", "Активен"), ("vacation", "Отпуск"), ("fired", "Уволен")]:
            cb_st.addItem(f"Статус: {ru}", code)
        if self._filter_worker_status:
            idx = cb_st.findData(self._filter_worker_status)
            if idx >= 0: cb_st.setCurrentIndex(idx)
        def apply_filter():
            self._filter_worker_search = e.text().strip()
            self._filter_worker_status = cb_st.currentData() or ""
            self._rebuild_page("workers")
        e.returnPressed.connect(apply_filter)
        cb_st.currentIndexChanged.connect(lambda: apply_filter())
        fl.addWidget(e, 1); fl.addWidget(cb_st)
        if self.user.is_admin:
            from PySide6.QtWidgets import QCheckBox
            cb_del = QCheckBox("Корзина")
            cb_del.setChecked(bool(getattr(self, "_filter_include_deleted", False)))
            def on_del(state):
                self._filter_include_deleted = bool(state)
                self._rebuild_page("workers")
            cb_del.stateChanged.connect(on_del)
            fl.addWidget(cb_del)
            b_add = btn_dark("+ Добавить", 28); b_add.clicked.connect(self._dlg_add_worker); fl.addWidget(b_add)
            b_imp = btn_dark("Импорт CSV", 28); b_imp.clicked.connect(self._dlg_import_workers); fl.addWidget(b_imp)
        lay.addWidget(filt)
        if getattr(self, "_filter_include_deleted", False) and self.user.is_admin:
            workers = fetch_deleted_vahroviki(limit=30)
        else:
            workers = fetch_vahroviki_filtered(search=self._filter_worker_search,
                                               status=self._filter_worker_status, limit=20)
        cards = QHBoxLayout(); cards.setSpacing(8)
        for w in workers[:4]:
            c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(10, 12, 10, 12); cl.setSpacing(4)
            av = QLabel(); av.setFixedSize(44, 44); _cls(av, "avatar")
            cl.addWidget(av, alignment=Qt.AlignCenter)
            cl.addWidget(lb(w["full_name"][:20], 12, True, align=Qt.AlignCenter))
            cl.addWidget(lb(f"№ {w['personnel_no']}", 11, align=Qt.AlignCenter))
            cl.addWidget(lb(f"Мед: {w['med_until']}", 11, align=Qt.AlignCenter))
            b = QLabel(w["status_ru"]); b.setAlignment(Qt.AlignCenter); _cls(b, "status")
            cl.addWidget(b, alignment=Qt.AlignCenter)
            if self.user.is_admin:
                row_btns = QHBoxLayout()
                if w.get("is_deleted"):
                    br = QPushButton("Восст."); br.setFixedHeight(24); br.setCursor(Qt.PointingHandCursor); _cls(br, "link")
                    br.clicked.connect(lambda checked=False, wid=w["id"], name=w["full_name"]: self._restore_worker(wid, name))
                    row_btns.addWidget(br)
                else:
                    be = QPushButton("Изм."); be.setFixedHeight(24); be.setCursor(Qt.PointingHandCursor); _cls(be, "link")
                    be.clicked.connect(lambda checked=False, wid=w["id"], data=w: self._dlg_edit_worker(wid, data))
                    bd = QPushButton("Удал."); bd.setFixedHeight(24); bd.setCursor(Qt.PointingHandCursor); _cls(bd, "link")
                    bd.clicked.connect(lambda checked=False, wid=w["id"], name=w["full_name"]: self._delete_worker(wid, name))
                    row_btns.addWidget(be); row_btns.addWidget(bd)
                cl.addLayout(row_btns)
            cards.addWidget(c)
        if not workers:
            cards.addWidget(lb("Нет вахтовиков", 12))
        lay.addLayout(cards)
        if len(workers) > 4:
            table = card(); tl = QVBoxLayout(table); tl.setContentsMargins(10, 8, 10, 8)
            for w in workers[4:]:
                row = QHBoxLayout()
                row.addWidget(lb(w["full_name"][:24], 12), 2)
                row.addWidget(lb(f"№ {w['personnel_no']}", 11), 1)
                row.addWidget(lb(w["status_ru"], 11), 1)
                row.addWidget(lb(f"Мед: {w['med_until']}", 11), 1)
                if self.user.is_admin:
                    be = QPushButton("Изм."); be.setFixedWidth(40); _cls(be, "link")
                    be.clicked.connect(lambda checked=False, wid=w["id"], data=w: self._dlg_edit_worker(wid, data))
                    row.addWidget(be)
                tl.addLayout(row)
            lay.addWidget(table)
        note = QFrame(); _cls(note, "note"); nl = QVBoxLayout(note); nl.setContentsMargins(10, 8, 10, 8)
        nl.addWidget(lb(f"Записей в списке: {len(workers)}", 11))
        lay.addWidget(note); lay.addStretch()
        return p

    def _delete_worker(self, wid: int, name: str):
        reply = QMessageBox.question(self, "Удаление",
            f"Удалить вахтовика «{name}» (soft-delete)?\nСвязанные смены/билеты сохранятся.",
            QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        ok, msg = soft_delete_vahrovik(wid)
        if ok:
            write_audit(self.user.id, "soft_delete", "vahroviki", wid)
            QMessageBox.information(self, "Вахтовики", msg)
            self._rebuild_page("workers")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _restore_worker(self, wid: int, name: str):
        reply = QMessageBox.question(
            self, "Восстановление",
            f"Восстановить вахтовика «{name}» из корзины?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        ok, msg = restore_vahrovik(wid)
        if ok:
            write_audit(self.user.id, "restore", "vahroviki", wid)
            app_log("info", "ui restore", user=self.user.login, id=wid)
            QMessageBox.information(self, "Вахтовики", msg)
            self._rebuild_page("workers")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _tickets(self):
        p = QWidget(); ui = Ui_TicketsPage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        lay = p.layout(); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(8)
        filt = card(); filt.setFixedHeight(40); fl = QHBoxLayout(filt); fl.setContentsMargins(10, 6, 10, 6)
        for t in ["Статус: Все", "Транспорт: Все"]:
            c = QLabel(t); _cls(c, "chip"); fl.addWidget(c)
        fl.addStretch()
        if self.user.is_admin:
            b_add = btn_dark("+ Бронь", 28); b_add.clicked.connect(self._dlg_add_ticket); fl.addWidget(b_add)
        lay.addWidget(filt)
        table = card(); tl = QVBoxLayout(table); tl.setContentsMargins(10, 8, 10, 8); tl.setSpacing(3)
        hdr = QHBoxLayout()
        for t, w in [("Вахтовик", 100), ("Рейс", 70), ("Маршрут", 120), ("Цена", 70), ("Статус", 70)]:
            x = lb(t, 11, True); x.setFixedWidth(w); hdr.addWidget(x)
        hdr.addStretch(); tl.addLayout(hdr); tl.addWidget(hline())
        vah_id = None if self.user.is_admin else resolve_vahrovik_id(self.user)
        trows = fetch_tickets(vahrovik_id=vah_id, limit=30)
        for r in trows:
            row = QHBoxLayout()
            raw_price = r.get("price")
            try:
                price_s = "—" if raw_price is None or float(raw_price) <= 0 else f"{int(float(raw_price)):,} ₽".replace(",", " ")
            except (TypeError, ValueError):
                price_s = "—"
            for t, w in [(r["full_name"][:16], 100), (r["flight_no"][:12], 70), (r["route"][:22], 120), (price_s, 70), (r["status_ru"], 70)]:
                x = lb(t, 12); x.setFixedWidth(w); row.addWidget(x)
            row.addStretch(); tl.addLayout(row); tl.addWidget(hline())
        if not trows:
            tl.addWidget(lb("Нет билетов", 12, align=Qt.AlignCenter))
        lay.addWidget(table, 1)
        note = QFrame(); _cls(note, "note"); nl = QVBoxLayout(note); nl.setContentsMargins(10, 8, 10, 8)
        nl.addWidget(lb(f"Билетов: {len(trows)}", 11))
        lay.addWidget(note)
        return p

    def _med(self):
        p = QWidget(); ui = Ui_MedChecksPage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        lay = p.layout(); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(8)
        ms = fetch_med_stats()
        alerts = QHBoxLayout(); alerts.setSpacing(8)
        for t, v in [("Истекают", str(ms.get("expiring", 0))), ("Ожидают", str(ms.get("pending", 0))),
                     ("Действит.", str(ms.get("valid", 0)))]:
            c = QFrame(); _cls(c, "note"); cl = QVBoxLayout(c); cl.setContentsMargins(10, 6, 10, 6)
            cl.addWidget(lb(t, 11)); cl.addWidget(lb(v, 18, True)); alerts.addWidget(c)
        lay.addLayout(alerts)
        table = card(); tl = QVBoxLayout(table); tl.setContentsMargins(10, 8, 10, 8); tl.setSpacing(3)
        hdr = QHBoxLayout()
        for t, w in [("Вахтовик", 110), ("Пройден", 80), ("До", 80), ("Рез-т", 70)]:
            x = lb(t, 11, True); x.setFixedWidth(w); hdr.addWidget(x)
        hdr.addStretch(); tl.addLayout(hdr); tl.addWidget(hline())
        vah_id = None if self.user.is_admin else resolve_vahrovik_id(self.user)
        mrows = fetch_med_checks(vahrovik_id=vah_id, limit=30)
        for r in mrows:
            row = QHBoxLayout()
            for t, w in [(r["full_name"][:18], 110), (r["check_date"], 80), (r["valid_until"], 80), (r["result_ru"], 70)]:
                x = lb(t, 12); x.setFixedWidth(w); row.addWidget(x)
            row.addStretch(); tl.addLayout(row)
        if not mrows:
            tl.addWidget(lb("Нет записей", 12, align=Qt.AlignCenter))
        lay.addWidget(table, 1)
        form = card(); fl = QVBoxLayout(form); fl.setContentsMargins(10, 8, 10, 8); fl.setSpacing(5)
        fl.addWidget(lb("Добавить медосмотр", 13, True))
        if self.user.is_admin:
            b_save = btn_dark("Добавить запись…", 32); b_save.clicked.connect(self._dlg_add_med); fl.addWidget(b_save)
        else:
            fl.addWidget(lb("Только просмотр. Изменения вносит медслужба / диспетчер.", 11))
        lay.addWidget(form)
        return p

    def _notif(self):
        p = QWidget(); ui = Ui_NotificationsPage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        lay = p.layout(); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(8)
        filt = card(); filt.setFixedHeight(40); fl = QHBoxLayout(filt); fl.setContentsMargins(10, 5, 10, 5)
        fl.addWidget(chip("Все", True))
        for t in ["Непрочит.", "Info", "Warn"]:
            fl.addWidget(chip(t))
        fl.addStretch(); lay.addWidget(filt)
        lst = card(); ll = QVBoxLayout(lst); ll.setContentsMargins(10, 8, 10, 8); ll.setSpacing(5)
        notes = fetch_notifications(self.user.id, limit=20)
        for n in notes:
            box = QFrame(); _cls(box, "boxMuted" if not n["is_read"] else "boxSoft")
            bl = QHBoxLayout(box); bl.setContentsMargins(8, 6, 8, 6)
            bl.addWidget(lb("●" if not n["is_read"] else "○", 12, True))
            col = QVBoxLayout(); col.setSpacing(1)
            col.addWidget(lb(n["title"][:50], 12, True)); col.addWidget(lb(n["body"][:60], 11))
            bl.addLayout(col, 1); bl.addWidget(lb(n["time"], 11)); ll.addWidget(box)
        if not notes:
            ll.addWidget(lb("Нет уведомлений", 12, align=Qt.AlignCenter))
        if self.user.is_admin:
            ll.addWidget(lb("Журнал аудита (последние)", 13, True))
            for a in fetch_audit_log(limit=10):
                ll.addWidget(lb(
                    f"{a['time']} · {a['login']} · {a['action']} {a['entity']} #{a.get('entity_id') or ''}", 11))
        ll.addStretch(); lay.addWidget(lst, 1)
        return p

    def _sched(self):
        p = QWidget()
        lay = QHBoxLayout(p)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        # ----- левая колонка: шаблоны -----
        left = card()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(10, 10, 10, 10)
        ll.setSpacing(5)
        ll.addWidget(lb("Шаблоны", 14, True))

        schedules = fetch_schedules()
        self._sched_selected = schedules[0] if schedules else None
        self._sched_btns = []

        def select_sched(s, btn):
            self._sched_selected = s
            for b in self._sched_btns:
                _cls(b, "boxSoft")
            _cls(btn, "boxSoftActive")
            rebuild_calendar()

        for s in schedules:
            box = QFrame()
            _cls(box, "boxSoft")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(8, 6, 8, 6)
            bl.addWidget(lb(s["name"], 13, True))
            bl.addWidget(lb(s["desc"], 11))
            box.mousePressEvent = lambda e, sch=s, b=box: select_sched(sch, b)
            ll.addWidget(box)
            self._sched_btns.append(box)

        if self._sched_btns:
            _cls(self._sched_btns[0], "boxSoftActive")

        if self.user.is_admin:
            b_new = btn_dark("+ Новый", 32)
            b_new.clicked.connect(self._dlg_add_schedule)
            ll.addWidget(b_new)
        ll.addStretch()
        lay.addWidget(left, 2)

        # ----- правая колонка: календарь -----
        right = card()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(10, 10, 10, 10)
        rl.setSpacing(6)
        rl.addWidget(lb("Календарь графика", 14, True))

        head = QHBoxLayout()
        head.addWidget(lb("Начало цикла:", 12))
        d_start = QDateEdit(QDate.currentDate())
        d_start.setCalendarPopup(True)
        d_start.setDisplayFormat("dd.MM.yyyy")
        d_start.setFixedWidth(130)
        head.addWidget(d_start)
        head.addStretch()
        if self.user.is_admin:
            b_save = btn_dark("Создать шаблон…", 28)
            b_save.clicked.connect(self._dlg_add_schedule)
            head.addWidget(b_save)
        rl.addLayout(head)

        # легенда
        leg = QHBoxLayout()
        for text, color in [("Вахта", "#2E7D32"), ("Отдых", "#90A4AE"), ("—", "#E0E0E0")]:
            c = QLabel("  ")
            c.setFixedSize(14, 14)
            c.setStyleSheet(f"background:{color}; border-radius:2px;")
            leg.addWidget(c)
            leg.addWidget(lb(text, 11))
            leg.addSpacing(8)
        leg.addStretch()
        rl.addLayout(leg)

        # контейнер сетки
        grid_host = QWidget()
        grid_lay = QVBoxLayout(grid_host)
        grid_lay.setContentsMargins(0, 4, 0, 0)
        grid_lay.setSpacing(2)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(grid_host)
        rl.addWidget(scroll, 1)

        def rebuild_calendar():
            # очистка
            while grid_lay.count():
                item = grid_lay.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
                elif item.layout():
                    while item.layout().count():
                        it = item.layout().takeAt(0)
                        if it.widget():
                            it.widget().deleteLater()

            s = self._sched_selected
            if not s:
                grid_lay.addWidget(lb("Нет шаблонов", 12))
                return

            days_on = int(s["days_on"])
            days_off = int(s["days_off"])
            cycle = days_on + days_off
            start = d_start.date()

            # 60 дней вперёд
            row = QHBoxLayout()
            row.setSpacing(3)
            for i in range(60):
                day = start.addDays(i)
                pos = i % cycle
                is_work = pos < days_on
                cell = QLabel(str(day.day()))
                cell.setFixedSize(34, 34)
                cell.setAlignment(Qt.AlignCenter)
                if is_work:
                    cell.setStyleSheet(
                        "background:#2E7D32; color:white; border-radius:4px; font-size:11px;"
                    )
                    cell.setToolTip(f"{day.toString('dd.MM.yyyy')} — вахта")
                else:
                    cell.setStyleSheet(
                        "background:#ECEFF1; color:#546E7A; border-radius:4px; font-size:11px;"
                    )
                    cell.setToolTip(f"{day.toString('dd.MM.yyyy')} — отдых")
                row.addWidget(cell)
                # перевод строки каждые 10 дней
                if (i + 1) % 10 == 0:
                    row.addStretch()
                    grid_lay.addLayout(row)
                    row = QHBoxLayout()
                    row.setSpacing(3)
            if row.count():
                row.addStretch()
                grid_lay.addLayout(row)

            info = lb(
                f"Шаблон «{s['name']}»: {days_on} дн. вахта → {days_off} дн. отдых (цикл {cycle} дн.)",
                11,
            )
            grid_lay.addWidget(info)
            grid_lay.addStretch()

        d_start.dateChanged.connect(lambda *_: rebuild_calendar())
        rebuild_calendar()
        lay.addWidget(right, 5)
        return p

    def _export_audit_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт аудита", "audit_log.csv", "CSV (*.csv);;Все файлы (*)"
        )
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        rows = export_audit_rows(limit=500)
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["id", "login", "action", "entity", "entity_id", "time"])
                for a in rows:
                    w.writerow([a.get("id"), a.get("login"), a.get("action"),
                                a.get("entity"), a.get("entity_id"), a.get("time")])
            write_audit(self.user.id, "export_csv", "audit_log", None, new_value={"n": len(rows)})
            app_log("info", "export audit", n=len(rows))
            QMessageBox.information(self, "Аудит", f"Записей: {len(rows)}\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def _users_page(self):
        p = QWidget(); lay = QVBoxLayout(p); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(8)
        head = QHBoxLayout()
        head.addWidget(lb("Управление пользователями", 14, True))
        head.addStretch()
        b_aud = btn_dark("Экспорт аудита", 28)
        b_aud.clicked.connect(self._export_audit_csv)
        head.addWidget(b_aud)
        lay.addLayout(head)
        table = card(); tl = QVBoxLayout(table); tl.setContentsMargins(10, 8, 10, 8)
        for u in fetch_users():
            row = QHBoxLayout()
            row.addWidget(lb(f"{u['login']} · {u['full_name'][:20]}", 12), 2)
            row.addWidget(lb(u["role_name"], 11), 1)
            st = "заблокирован" if u["is_blocked"] else "активен"
            row.addWidget(lb(st, 11), 1)
            row.addWidget(lb(f"вход: {u['last_login']}", 11), 1)
            if u["id"] != self.user.id:
                b_block = QPushButton("Разблок." if u["is_blocked"] else "Блок.")
                b_block.setFixedWidth(70); _cls(b_block, "link")
                blocked = u["is_blocked"]; uid = u["id"]
                b_block.clicked.connect(lambda checked=False, i=uid, b=blocked: self._toggle_block(i, not b))
                row.addWidget(b_block)
                b_pwd = QPushButton("Пароль"); b_pwd.setFixedWidth(60); _cls(b_pwd, "link")
                b_pwd.clicked.connect(lambda checked=False, i=uid: self._reset_pwd(i))
                row.addWidget(b_pwd)
            tl.addLayout(row); tl.addWidget(hline())
        lay.addWidget(table, 1)
        return p

    def _toggle_block(self, user_id: int, block: bool):
        ok, msg = set_user_blocked(user_id, block)
        if ok:
            write_audit(self.user.id, "block_user" if block else "unblock_user", "users", user_id)
            self._rebuild_page("users")
        else:
            QMessageBox.warning(self, "Ошибка", msg)

    def _reset_pwd(self, user_id: int):
        dlg = QDialog(self); dlg.setWindowTitle("Сброс пароля"); form = QFormLayout(dlg)
        e = QLineEdit(); e.setEchoMode(QLineEdit.Password); e.setPlaceholderText("Новый пароль (мин. 4 символа)")
        form.addRow("Пароль", e)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Сохранить"); form.addRow(buttons)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        if dlg.exec() != QDialog.Accepted:
            return
        ok, msg = reset_user_password(user_id, e.text())
        if ok:
            write_audit(self.user.id, "reset_password", "users", user_id)
            QMessageBox.information(self, "Пароль", msg)
        else:
            QMessageBox.warning(self, "Ошибка", msg)


    def _start_auto_backup_timer(self):
        """Таймер автобэкапа: проверка каждые 5 минут, пока открыт сеанс admin."""
        if self._backup_timer is not None:
            try:
                self._backup_timer.stop()
            except Exception:
                pass
        self._backup_timer = QTimer(self)
        self._backup_timer.setInterval(5 * 60 * 1000)  # 5 мин
        self._backup_timer.timeout.connect(self._on_auto_backup_tick)
        self._backup_timer.start()
        # сразу проверить при входе
        QTimer.singleShot(3000, self._on_auto_backup_tick)

    def _on_auto_backup_tick(self):
        if not self.user.is_admin:
            return
        try:
            if not should_run_auto_backup():
                return
            ok, msg, info = run_scheduled_backup()
            if ok:
                write_audit(
                    self.user.id, "backup_auto", "backups",
                    (info or {}).get("id"),
                    new_value=info,
                )
                app_log("info", "auto_backup_ok", file=(info or {}).get("filename"))
                toast(self, tr("backup_auto"), f"Автобэкап: {(info or {}).get('filename', 'OK')}", 4000)
                if getattr(self, "_current_page", "") == "backups":
                    self._rebuild_page("backups")
            else:
                app_log("error", "auto_backup_fail", error=msg)
        except Exception as e:
            app_log("error", "auto_backup_tick", error=str(e))

    def _page_backups(self):
        """Резервные копии БД + расписание автобэкапа (admin)."""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)
        lay.addWidget(lb(tr("backups"), 15, True))
        lay.addWidget(lb(f"{tr('backup_dir')}: {get_backup_dir()}", 11))

        # --- расписание ---
        cfg = get_backup_auto_settings()
        sched = card()
        sl = QVBoxLayout(sched)
        sl.setContentsMargins(12, 10, 12, 10)
        sl.addWidget(lb(tr("backup_auto"), 13, True))

        from PySide6.QtWidgets import QCheckBox, QSpinBox

        chk = QCheckBox(tr("backup_auto_on"))
        chk.setChecked(bool(cfg.get("enabled")))
        sl.addWidget(chk)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel(tr("backup_interval") + ":"))
        sp_int = QSpinBox()
        sp_int.setRange(1, 168)
        sp_int.setValue(int(cfg.get("interval_hours") or 24))
        sp_int.setSuffix(" " + tr("backup_hours"))
        row1.addWidget(sp_int)
        row1.addWidget(QLabel(tr("backup_keep") + ":"))
        sp_keep = QSpinBox()
        sp_keep.setRange(1, 100)
        sp_keep.setValue(int(cfg.get("keep_last") or 10))
        row1.addWidget(sp_keep)
        row1.addStretch()
        sl.addLayout(row1)

        last = cfg.get("last_run_at") or "—"
        lbl_last = lb(f"{tr('backup_last_run')}: {last}", 11)
        sl.addWidget(lbl_last)

        def _save_sched():
            new_cfg = {
                "enabled": chk.isChecked(),
                "interval_hours": sp_int.value(),
                "keep_last": sp_keep.value(),
                "last_run_at": cfg.get("last_run_at"),
            }
            ok, msg = save_backup_auto_settings(new_cfg)
            if ok:
                write_audit(self.user.id, "backup_schedule", "app_settings", None, new_value=new_cfg)
                # перезапуск таймера
                self._start_auto_backup_timer()
                # если включили и давно не было — можно сразу
                if new_cfg["enabled"] and should_run_auto_backup():
                    self._on_auto_backup_tick()
                QMessageBox.information(self, tr("backup_auto"), "Расписание сохранено.")
                self._rebuild_page("backups")
            else:
                QMessageBox.warning(self, tr("error"), msg)

        b_save = btn_dark(tr("backup_save_sched"), 32)
        b_save.clicked.connect(_save_sched)
        sl.addWidget(b_save)
        lay.addWidget(sched)

        rows = fetch_backups(80)
        if not rows:
            lay.addWidget(lb(tr("backup_empty"), 12))
            self._backups_table = None
        else:
            table = QTableWidget(len(rows), 7)
            table.setHorizontalHeaderLabels(
                ["ID", "Файл", "Размер", "Тип", "Создан", "Проверен", "Файл на диске"]
            )
            table.horizontalHeader().setStretchLastSection(True)
            table.setSelectionBehavior(QTableWidget.SelectRows)
            table.setSelectionMode(QTableWidget.SingleSelection)
            for i, r in enumerate(rows):
                table.setItem(i, 0, QTableWidgetItem(str(r["id"])))
                table.setItem(i, 1, QTableWidgetItem(r.get("filename") or r.get("path") or ""))
                table.setItem(i, 2, QTableWidgetItem(r.get("size_hr") or "—"))
                table.setItem(i, 3, QTableWidgetItem(str(r.get("kind") or "full")))
                table.setItem(i, 4, QTableWidgetItem(str(r.get("created") or "")))
                table.setItem(i, 5, QTableWidgetItem("да" if r.get("verified") else "нет"))
                table.setItem(i, 6, QTableWidgetItem("есть" if r.get("file_exists") else "нет"))
            lay.addWidget(table)
            self._backups_table = table

        btns = QHBoxLayout()
        b_create = btn_dark(tr("backup_create"), 32)
        b_create.clicked.connect(self._do_create_backup)
        b_verify = btn_dark(tr("backup_verify"), 32)
        b_verify.clicked.connect(self._do_verify_backup)
        b_restore = btn_dark(tr("backup_restore"), 32)
        b_restore.clicked.connect(self._do_restore_backup)
        b_refresh = btn_dark("Обновить", 32)
        b_refresh.clicked.connect(lambda: self._rebuild_page("backups"))
        btns.addWidget(b_create)
        btns.addWidget(b_verify)
        btns.addWidget(b_restore)
        btns.addWidget(b_refresh)
        btns.addStretch()
        lay.addLayout(btns)
        lay.addStretch(1)
        return page

    def _selected_backup_id(self) -> Optional[int]:
        table = getattr(self, "_backups_table", None)
        if table is None:
            return None
        rows = table.selectionModel().selectedRows()
        if not rows:
            r = table.currentRow()
            if r < 0:
                return None
            item = table.item(r, 0)
        else:
            item = table.item(rows[0].row(), 0)
        if item is None:
            return None
        try:
            return int(item.text())
        except ValueError:
            return None

    def _do_create_backup(self):
        if not self.user.is_admin:
            return
        ok, msg, info = create_full_backup(note=f"user={self.user.login}")
        if ok:
            write_audit(
                self.user.id, "backup", "backups",
                (info or {}).get("id"),
                new_value=info,
            )
            # обновить last_run только для ручного не обязательно; prune по настройке
            cfg = get_backup_auto_settings()
            prune_old_backups(cfg.get("keep_last", 10))
            QMessageBox.information(self, tr("backups"), msg)
            if "backups" in self.pages:
                self._rebuild_page("backups")
        else:
            QMessageBox.warning(self, tr("backups"), msg)

    def _do_verify_backup(self):
        bid = self._selected_backup_id()
        if bid is None:
            QMessageBox.information(self, tr("backups"), "Выберите бэкап в таблице.")
            return
        ok, msg = verify_backup(bid)
        write_audit(self.user.id, "backup_verify", "backups", bid, new_value={"ok": ok})
        if ok:
            QMessageBox.information(self, tr("backups"), msg)
        else:
            QMessageBox.warning(self, tr("backups"), msg)
        self._rebuild_page("backups")

    def _do_restore_backup(self):
        bid = self._selected_backup_id()
        if bid is None:
            QMessageBox.information(self, tr("backups"), "Выберите бэкап в таблице.")
            return
        reply = QMessageBox.warning(
            self,
            tr("backup_restore"),
            "Восстановление перезапишет данные в БД из выбранного файла.\n"
            "Рекомендуется сначала создать новый бэкап.\n\nПродолжить?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        ok, msg = restore_backup(bid)
        write_audit(self.user.id, "backup_restore", "backups", bid, new_value={"ok": ok})
        if ok:
            QMessageBox.information(self, tr("backups"), msg)
        else:
            QMessageBox.warning(self, tr("backups"), msg)


    def _profile(self):
        p = QWidget(); ui = Ui_ProfilePage(); ui.setupUi(p)
        while p.layout().count():
            item = p.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()
        lay = p.layout(); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(10)
        c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(12, 16, 12, 16)
        av = QLabel(); av.setFixedSize(64, 64); _cls(av, "avatarLg")
        cl.addWidget(av, alignment=Qt.AlignCenter)
        cl.addWidget(lb(self.user.full_name, 15, True, align=Qt.AlignCenter))
        cl.addWidget(lb(f"{self.user.login} · {self.user.role_name}", 12, align=Qt.AlignCenter))
        enabled, _sec = fetch_user_totp(self.user.id)
        status_2fa = "2FA: включена" if enabled else "2FA: выключена"
        cl.addWidget(lb(status_2fa, 11, align=Qt.AlignCenter))
        lay.addWidget(c)
        for t in ["Личные данные", "Настройки уведомлений"]:
            b = QPushButton(t); b.setFixedHeight(40); b.setCursor(Qt.PointingHandCursor); _cls(b, "card")
            b.clicked.connect(lambda checked=False, x=t: QMessageBox.information(self, x, "Раздел в разработке."))
            lay.addWidget(b)
        # Безопасность / 2FA
        b_sec = QPushButton(tr("security")); b_sec.setFixedHeight(40)
        b_sec.setCursor(Qt.PointingHandCursor); _cls(b_sec, "card")
        b_sec.clicked.connect(self._dlg_security_2fa)
        lay.addWidget(b_sec)
        lay.addStretch()
        out = btn_dark("Выйти из аккаунта", 40); out.clicked.connect(self.on_logout); lay.addWidget(out)
        return p

    def _dlg_security_2fa(self):
        """Настройка 2FA: Google Authenticator с 16-символьным ключом."""
        enabled, secret = fetch_user_totp(self.user.id)
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("totp_title"))
        dlg.setMinimumWidth(420)
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel(tr("totp_setup_hint")))

        if enabled and secret:
            lay.addWidget(QLabel(f"<b>{tr('totp_secret_label')}:</b>"))
            sec_edit = QLineEdit(secret)
            sec_edit.setReadOnly(True)
            sec_edit.setEchoMode(QLineEdit.Normal)
            lay.addWidget(sec_edit)
            uri = get_totp_uri(secret, self.user.login)
            uri_edit = QLineEdit(uri)
            uri_edit.setReadOnly(True)
            lay.addWidget(QLabel("otpauth URI:"))
            lay.addWidget(uri_edit)
            btn_dis = QPushButton(tr("totp_disable"))
            btn_dis.clicked.connect(lambda: self._do_disable_totp(dlg))
            lay.addWidget(btn_dis)
        else:
            # генерация нового 16-символьного секрета
            new_secret = generate_totp_secret(16)
            lay.addWidget(QLabel(f"<b>{tr('totp_secret_label')}:</b>"))
            sec_edit = QLineEdit(new_secret)
            sec_edit.setReadOnly(True)
            lay.addWidget(sec_edit)
            uri = get_totp_uri(new_secret, self.user.login)
            uri_edit = QLineEdit(uri)
            uri_edit.setReadOnly(True)
            lay.addWidget(QLabel("otpauth URI:"))
            lay.addWidget(uri_edit)
            lay.addWidget(QLabel(tr("totp_confirm") + ":"))
            code_edit = QLineEdit()
            code_edit.setMaxLength(6)
            code_edit.setPlaceholderText("000000")
            lay.addWidget(code_edit)

            def _confirm():
                code = code_edit.text().strip()
                if not verify_totp(new_secret, code):
                    QMessageBox.warning(dlg, tr("totp_title"), tr("totp_invalid"))
                    return
                ok, msg = enable_user_totp(self.user.id, new_secret)
                if ok:
                    self.user.totp_enabled = True
                    self.user.totp_secret = new_secret
                    write_audit(self.user.id, "enable_2fa", "users", self.user.id)
                    QMessageBox.information(dlg, tr("totp_title"), tr("totp_enabled_ok"))
                    dlg.accept()
                    self._rebuild_page("profile")
                else:
                    QMessageBox.warning(dlg, tr("error"), msg)

            btn_en = QPushButton(tr("totp_enable"))
            btn_en.clicked.connect(_confirm)
            lay.addWidget(btn_en)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.button(QDialogButtonBox.Close).setText(tr("cancel"))
        buttons.rejected.connect(dlg.reject)
        buttons.accepted.connect(dlg.accept)
        lay.addWidget(buttons)
        dlg.exec()

    def _do_disable_totp(self, parent_dlg):
        # подтверждение текущим кодом
        code_dlg = QDialog(parent_dlg)
        code_dlg.setWindowTitle(tr("totp_title"))
        fl = QFormLayout(code_dlg)
        fl.addRow(QLabel(tr("totp_prompt")))
        edit = QLineEdit(); edit.setMaxLength(6); edit.setPlaceholderText("000000")
        fl.addRow("Код:", edit)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        fl.addRow(bb)
        bb.accepted.connect(code_dlg.accept)
        bb.rejected.connect(code_dlg.reject)
        if code_dlg.exec() != QDialog.Accepted:
            return
        enabled, secret = fetch_user_totp(self.user.id)
        if not secret or not verify_totp(secret, edit.text().strip()):
            QMessageBox.warning(parent_dlg, tr("totp_title"), tr("totp_invalid"))
            return
        ok, msg = disable_user_totp(self.user.id)
        if ok:
            self.user.totp_enabled = False
            self.user.totp_secret = None
            write_audit(self.user.id, "disable_2fa", "users", self.user.id)
            QMessageBox.information(parent_dlg, tr("totp_title"), tr("totp_disabled_ok"))
            parent_dlg.accept()
            self._rebuild_page("profile")
        else:
            QMessageBox.warning(parent_dlg, tr("error"), msg)



class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr("app_title"))
        self.setMinimumSize(1024, 768)
        self.resize(1100, 800)
        self.current_user = None
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.login = LoginPage(self._enter)
        self.shell = None
        self.stack.addWidget(self.login)

        # Иконка приложения
        icon_path = app_icon_path()
        if icon_path:
            icon = QIcon(icon_path)
            self.setWindowIcon(icon)
            QApplication.instance().setWindowIcon(icon)

        # Восстановление размера/позиции окна
        self._settings = QSettings("VahtaOnline", "Desktop")
        geo = self._settings.value("geometry")
        if geo is not None:
            self.restoreGeometry(geo)

    def closeEvent(self, event):
        try:
            self._settings.setValue("geometry", self.saveGeometry())
        except Exception:
            pass
        super().closeEvent(event)

    def _enter(self, user: AuthUser):
        self.current_user = user
        if self.shell:
            self.stack.removeWidget(self.shell)
            self.shell.deleteLater()
        self.shell = AppShell(self._logout, user)
        self.stack.addWidget(self.shell)
        self.stack.setCurrentWidget(self.shell)
        role = tr("admin") if user.is_admin else tr("user")
        self.setWindowTitle(f"{tr('app_title')} — {user.full_name} ({role})")

    def _logout(self):
        if self.current_user:
            write_audit(self.current_user.id, "logout", "users", self.current_user.id)
        self.current_user = None
        self.setWindowTitle(tr("app_title"))
        self.stack.setCurrentWidget(self.login)
        if self.shell:
            self.stack.removeWidget(self.shell)
            self.shell.deleteLater()
            self.shell = None
        self.login.ui.editPassword.clear()


def main():
    import os
    app = QApplication(sys.argv)
    app.setApplicationName("Vahta Online")
    app.setOrganizationName("VahtaOnline")
    app.setStyle("Fusion")
    app.setAttribute(Qt.AA_UseStyleSheetPropagationInWidgetStyles, True)

    # Иконка на уровне приложения (док / панель задач)
    icon_path = app_icon_path()
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))

    # Язык из настроек
    settings = QSettings("VahtaOnline", "Desktop")
    lang = settings.value("lang", "ru")
    if lang in ("ru", "en"):
        set_lang(lang)

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
