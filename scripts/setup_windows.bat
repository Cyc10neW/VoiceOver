@echo off
cd /d "%~dp0\.."
py -3.11 -m venv .venv
if errorlevel 1 goto failed
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -e .[dev]
echo.
echo VoiceOver setup finished. Run scripts\start_voiceover.bat
pause
exit /b 0
:failed
echo Python 3.11 was not found. Install Python 3.11 and try again.
pause
exit /b 1
