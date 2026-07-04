@echo off
REM start_backend.bat - starts the FastAPI backend
REM Run from e:\ContextOs\backend

cd /d %~dp0

REM Load .env
for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
    if not "%%A"=="" if not "%%A:~0,1%"=="#" set "%%A=%%B"
)

python -m uvicorn main.main:app --host 0.0.0.0 --port 8000 --reload
