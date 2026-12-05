# Вахта Онлайн

Настольное приложение (PySide6 + MySQL) для учёта вахтовиков, смен, билетов и медосмотров.

## Структура

```
vahta-online/
├── main.py              # UI и логика
├── db.py                # MySQL: auth, CRUD, audit, import
├── transport_api.py     # Поиск рейсов (мок / Яндекс.Расписания) + кеш
├── requirements.txt
├── ui/                  # Исходные Qt Designer .ui
├── generated/           # Скомпилированные ui_*.py
├── sql/
│   ├── vahta-online-8.sql
│   └── set_passwords.sql
├── data/
│   └── sample_import.csv
└── logs/                # app.log (создаётся при работе)
```

## Запуск

```bash
pip install -r requirements.txt

mysql -uroot -p -e "CREATE DATABASE IF NOT EXISTS \`vahta-online\` CHARACTER SET utf8mb4;"
mysql -h127.0.0.1 -P8889 -uroot -proot vahta-online < sql/vahta-online-8.sql
mysql -h127.0.0.1 -P8889 -uroot -proot vahta-online < sql/set_passwords.sql

python3 main.py
```

Настройки БД — в `db.py` (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`).

### Учётки

| Логин | Пароль | Роль          |
|-------|--------|---------------|
| admin | admin  | Администратор |
| user  | user   | Пользователь  |

### Опционально: Яндекс.Расписания

```bash
export YANDEX_RASP_API_KEY="ключ"
python3 main.py
```

Без ключа используется локальный мок рейсов.

## Возможности

- Вход (bcrypt), роли admin/user
- CRUD вахтовиков, soft-delete и **корзина / восстановление**
- Смены, билеты, медосмотры, графики
- Импорт CSV (транзакция), экспорт отчёта CSV, **экспорт аудита**
- Поиск и фильтры, горячие клавиши Ctrl+F / Ctrl+S / F5
- Транспортное API + кеш `api_cache`, очистка кеша
- Журнал аудита, файловый лог `logs/app.log`
- Окно от 1024×768, сайдбар

Пересборка UI из Designer:

```bash
pyside6-uic ui/login.ui -o generated/ui_login.py
# аналогично для остальных .ui
```


## Экспорт отчётов

Кнопка **«Отчёт»** в шапке → выбор формата:

| Формат | Расширение | Пакет |
|--------|------------|--------|
| CSV | `.csv` | встроен |
| Excel | `.xlsx` | `openpyxl` |
| PDF | `.pdf` | `reportlab` (кириллица через Arial/DejaVu) |

```bash
pip install openpyxl reportlab
```

## Сборка portable / «установщик»

Полноценный MSI не требуется: собирается **portable-папка** через PyInstaller.

**Windows:**
```bat
build_windows.bat
```
Результат: `dist\VahtaOnline\VahtaOnline.exe` — копируется целиком.

**Linux:**
```bash
./build_linux.sh
```

На целевой машине нужен доступ к MySQL (параметры в `db.py` или переменные окружения при доработке).

Быстрый запуск из исходников на Windows: `run.bat`.
