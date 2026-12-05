#!/usr/bin/env bash
set -euo pipefail
echo "=== Vahta Online: сборка (PyInstaller) ==="
python3 -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean \
  --name "VahtaOnline" \
  --windowed \
  --onedir \
  --add-data "generated:generated" \
  --add-data "data:data" \
  --add-data "sql:sql" \
  --hidden-import=pymysql \
  --hidden-import=bcrypt \
  --hidden-import=openpyxl \
  --hidden-import=reportlab \
  main.py
echo "Готово: dist/VahtaOnline/VahtaOnline"
