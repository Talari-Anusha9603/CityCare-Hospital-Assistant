@echo off
cd /d "%~dp0"
if not exist .env echo WARNING: .env is missing. Copy your .env into this folder for chat to work.
if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || goto failed
cd frontend
call npm install || goto failed
cd ..
start "CityCare MCP" cmd /k python -m hospital_mcp.server
start "CityCare API" cmd /k python -m uvicorn backend.api:app --port 8001
start "CityCare Web" /D "%~dp0frontend" cmd /k npm run dev
echo Open http://localhost:5173 after all three windows have started.
pause
exit /b
:failed
echo Setup failed. Copy the error above.
pause
