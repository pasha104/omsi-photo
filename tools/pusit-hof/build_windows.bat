@echo off
cd /d %~dp0
py -m pip install -r requirements.txt
py -m PyInstaller --noconfirm --clean --onefile --windowed --name PUSIT_HOF_Reader main.py
echo.
echo EXE: dist\PUSIT_HOF_Reader.exe
pause
