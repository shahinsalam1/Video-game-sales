@echo off
REM Builds dist\VideoGameDashboard.exe  (run on Windows, from this folder)
python -m pip install -r requirements.txt
pyinstaller --noconfirm --onefile --name VideoGameDashboard ^
  --add-data "data;data" --add-data "assets;assets" ^
  --collect-all dash --collect-all plotly ^
  app.py
echo.
echo Done: dist\VideoGameDashboard.exe
pause
