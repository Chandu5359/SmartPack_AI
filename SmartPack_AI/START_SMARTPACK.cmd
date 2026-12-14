@echo off
setlocal
title SmartPack AI
cd /d "%~dp0"
set "ROOT=%~dp0"
set "NEXT_TELEMETRY_DISABLED=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"

echo.
echo  ============================================
echo     SmartPack AI - starting, please wait...
echo  ============================================
echo.

rem ---------------------------------------------------------------
rem 1. Python 3.10+  (installed with winget if missing)
rem ---------------------------------------------------------------
call :find_python
if not defined PY (
    echo [1/6] Python not found. Installing Python 3.12...
    call :need_winget || goto fail
    winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
    call :refresh_path
    call :add_path "%LOCALAPPDATA%\Programs\Python\Python312\Scripts"
    call :add_path "%LOCALAPPDATA%\Programs\Python\Python312"
    call :find_python
)
if not defined PY (
    echo Python could not be installed automatically.
    echo Please install it from https://www.python.org/downloads/ ^(tick "Add to PATH"^), then run this file again.
    start "" https://www.python.org/downloads/
    goto fail
)
echo [1/6] Python OK

rem ---------------------------------------------------------------
rem 2. Node.js 20+  (installed with winget if missing)
rem ---------------------------------------------------------------
call :check_node
if errorlevel 1 (
    echo [2/6] Node.js not found or too old. Installing Node.js LTS...
    echo       Windows may ask for permission - please click Yes.
    call :need_winget || goto fail
    winget install -e --id OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements
    call :refresh_path
    call :add_path "%ProgramFiles%\nodejs"
    call :check_node
    if errorlevel 1 (
        echo Node.js could not be installed automatically.
        echo Please install the LTS version from https://nodejs.org/ then run this file again.
        start "" https://nodejs.org/
        goto fail
    )
)
echo [2/6] Node.js OK

rem ---------------------------------------------------------------
rem 3. Python packages in a private .venv folder
rem ---------------------------------------------------------------
set "VPY=%ROOT%.venv\Scripts\python.exe"
"%VPY%" -c "import fastapi, uvicorn, sklearn, pandas, joblib" >nul 2>&1
if errorlevel 1 (
    echo [3/6] Installing Python packages ^(first run only, a few minutes^)...
    if exist ".venv" rmdir /s /q ".venv"
    %PY% -m venv .venv || goto fail
    "%VPY%" -m pip install --upgrade pip -q
    "%VPY%" -m pip install -r requirements.txt -q || goto fail
)
echo [3/6] Python packages OK

rem ---------------------------------------------------------------
rem 4. Database and AI model (rebuilt only if missing or unreadable)
rem ---------------------------------------------------------------
if not exist "data\processed\smartpack.db" (
    echo [4/6] Building the database...
    "%VPY%" src\build_db.py || goto fail
)
"%VPY%" -W ignore -c "import sys; sys.path.insert(0, 'src'); from recommend import recommend; r, i = recommend('beer', 20, 60, 100, explain_top=0); sys.exit(0 if i['model_used'] else 1)" >nul 2>&1
if errorlevel 1 (
    echo [4/6] Training the AI model ^(about 1 minute^)...
    "%VPY%" src\generate_synthetic.py || goto fail
    "%VPY%" src\train.py || goto fail
)
echo [4/6] Database and AI model OK

rem ---------------------------------------------------------------
rem 5. Website packages and build
rem ---------------------------------------------------------------
pushd web
if not exist "node_modules\next\package.json" (
    echo [5/6] Installing website packages ^(first run only^)...
    call npm install --no-audit --no-fund || (popd & goto fail)
)
set "STAMP=%ROOT%web\.next\smartpack-build.txt"
set "BUILT="
if exist "%STAMP%" set /p BUILT=<"%STAMP%"
if not "%BUILT%"=="%ROOT%" (
    echo [5/6] Building the website ^(first run only^)...
    call npm run build || (popd & goto fail)
    call :write_stamp
)
popd
echo [5/6] Website OK

rem ---------------------------------------------------------------
rem 6. Start everything and open the browser
rem ---------------------------------------------------------------
call :stop_old
echo [6/6] Starting SmartPack...
start "SmartPack engine" /min /d "%ROOT%." "%VPY%" -m uvicorn api.main:app --host 127.0.0.1 --port 8000
start "SmartPack website" /min /d "%ROOT%web" node node_modules\next\dist\bin\next start -p 3000

call :wait_for http://127.0.0.1:8000/api/options || goto fail_start
call :wait_for http://127.0.0.1:3000/ || goto fail_start
start "" http://localhost:3000

echo.
echo  ============================================
echo   SmartPack is running: http://localhost:3000
echo.
echo   Keep this window open while you use it.
echo   Press any key here to STOP SmartPack.
echo  ============================================
pause >nul
call :kill_port 8000
call :kill_port 3000
echo SmartPack stopped.
ping -n 3 127.0.0.1 >nul
exit /b 0


rem ================= helpers =================

:find_python
set "PY="
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=python" && exit /b 0
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=py -3" && exit /b 0
exit /b 1

:check_node
node -e "process.exit(+process.versions.node.split('.')[0] >= 20 ? 0 : 1)" >nul 2>&1
exit /b %errorlevel%

:need_winget
where winget >nul 2>&1 && exit /b 0
echo The Windows package installer ^(winget / "App Installer"^) is missing.
echo Install "App Installer" from the Microsoft Store, then run this file again.
start "" "ms-windows-store://pdp/?productid=9NBLGGH4NNS1"
exit /b 1

:add_path
set "PATH=%~1;%PATH%"
exit /b 0

:write_stamp
>"%STAMP%" echo %ROOT%
exit /b 0

:refresh_path
for /f "usebackq tokens=*" %%P in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%P"
exit /b 0

:stop_old
rem Stop a SmartPack that is still running from an earlier start.
curl -sf -o nul http://127.0.0.1:8000/api/options >nul 2>&1 && call :kill_port 8000
curl -sf -o nul http://127.0.0.1:3000/api/options >nul 2>&1 && call :kill_port 3000
exit /b 0

:kill_port
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:":%1 .*LISTENING"') do taskkill /pid %%p /t /f >nul 2>&1
exit /b 0

:wait_for
for /l %%i in (1,1,90) do (
    curl -sf -o nul %1 >nul 2>&1 && exit /b 0
    ping -n 2 127.0.0.1 >nul
)
exit /b 1

:fail_start
echo.
echo SmartPack did not start. Check the minimised "SmartPack engine" and
echo "SmartPack website" windows for the error ^(ports 8000 and 3000 must be free^).
call :kill_port 8000
call :kill_port 3000

:fail
echo.
echo Something went wrong. Read the message above, fix it, and run this file again.
pause
exit /b 1
