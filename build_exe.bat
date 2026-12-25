@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
  echo Gagal memasang dependency.
  pause
  exit /b 1
)
py -3 -m PyInstaller --noconfirm --clean --windowed --onefile --name MailGenManager --collect-all customtkinter --collect-all cryptography main.py
if errorlevel 1 (
  echo Build EXE gagal. Periksa pesan error di atas.
  pause
  exit /b 1
)
echo.
echo Berhasil. File EXE ada di folder dist.
pause
