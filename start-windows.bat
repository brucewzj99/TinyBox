@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto error
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
set /p useSpotify=Enable Spotify? [y/N]: 
if /i "%useSpotify%"=="y" (
  ".venv\Scripts\python.exe" desktop\bridge.py --spotify %*
) else (
  ".venv\Scripts\python.exe" desktop\bridge.py %*
)
if errorlevel 1 goto error
exit /b 0
:error
echo Setup failed. Check Python 3.10+ and the messages above.
pause
exit /b 1
