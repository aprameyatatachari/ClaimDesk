@echo off
setlocal

rem ClaimDesk launcher: starts the backend API and both frontends, each in its
rem own window, then opens the browser. Close the three windows to stop.

cd /d "%~dp0"

where uv >nul 2>nul
if errorlevel 1 (
    echo uv was not found. Install it from https://docs.astral.sh/uv/ and run this again.
    exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
    echo npm was not found. Install Node.js 22+ from https://nodejs.org/ and run this again.
    exit /b 1
)

rem If everything already answers, ClaimDesk is already up - just open the browser.
curl -s -o nul -m 2 http://127.0.0.1:8000/api/config || goto start_servers
curl -s -o nul -m 2 http://127.0.0.1:3000 || goto start_servers
curl -s -o nul -m 2 http://127.0.0.1:3001 || goto start_servers
echo ClaimDesk is already running. Opening the browser.
start "" http://localhost:3000
start "" http://localhost:3001
exit /b 0

:start_servers
for %%P in (8000 3000 3001) do call :check_port %%P
if defined BUSY_PORT exit /b 1

if not exist "backend\.venv" (
    echo First run: installing backend dependencies with uv - this can take a minute...
    pushd backend && call uv sync && popd
)
if not exist "customer\node_modules" (
    echo First run: installing customer app dependencies - this can take a minute...
    pushd customer && call npm install && popd
)
if not exist "ops\node_modules" (
    echo First run: installing ops app dependencies - this can take a minute...
    pushd ops && call npm install && popd
)

echo Starting the backend API, the customer app and the ops app in three windows...
start "ClaimDesk API (8000)" /d "%~dp0backend" cmd /k "uv run uvicorn app.main:app --reload --port 8000"
start "ClaimDesk Customer (3000)" /d "%~dp0customer" cmd /k "npm run dev"
start "ClaimDesk Ops (3001)" /d "%~dp0ops" cmd /k "npm run dev"

set /a tries=0
:wait_backend
set /a tries+=1
curl -s -o nul -m 2 http://127.0.0.1:8000/api/config && goto backend_up
if %tries% geq 90 (
    echo The backend is not answering yet - it may still be installing dependencies.
    echo Check the "ClaimDesk API" window, then refresh the browser tabs.
    goto open
)
ping -n 2 127.0.0.1 >nul
goto wait_backend

:backend_up
echo Backend is up on http://127.0.0.1:8000

:open
echo Opening http://localhost:3000 ^(customer^) and http://localhost:3001 ^(ops^).
start "" http://localhost:3000
start "" http://localhost:3001
echo ClaimDesk is running. Close the three ClaimDesk windows to stop it.
exit /b 0

:check_port
netstat -ano | findstr /r /c:":%1 .*LISTENING" >nul
if errorlevel 1 exit /b 0
echo Port %1 is already in use, so ClaimDesk cannot start on it.
echo Close the program using port %1 and run start.bat again.
set BUSY_PORT=1
exit /b 0
