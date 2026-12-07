@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt
if errorlevel 1 python -m pip install -r requirements.txt
if errorlevel 1 (
 echo Installation failed. Install 64-bit Python 3.11 or 3.12, then retry.
) else (
 echo Installation complete. Double-click Start_Game.vbs.
)
pause
