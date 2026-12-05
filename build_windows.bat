@echo off
chcp 65001 >nul
echo === Vahta Online: сборка Windows (PyInstaller) ===
python -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean ^
  --name "VahtaOnline" ^
  --windowed ^
  --onedir ^
  --add-data "generated;generated" ^
  --add-data "data;data" ^
  --add-data "sql;sql" ^
  --hidden-import=pymysql ^
  --hidden-import=bcrypt ^
  --hidden-import=openpyxl ^
  --hidden-import=reportlab ^
  main.py

echo.
echo Готово: dist\VahtaOnline\VahtaOnline.exe
echo Скопируйте папку dist\VahtaOnline на целевой ПК.
echo MySQL должен быть доступен (см. настройки в db.py).
pause
