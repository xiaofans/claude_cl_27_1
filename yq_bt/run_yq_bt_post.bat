@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "LOG=%~dp0_run_post.txt"
echo [%date% %time%] start >> "%LOG%"

rem ---- conda env czsc26 (same lookup as run_fetch_longdata.bat)
set "ENVP="
set "FIRST="
if exist "%USERPROFILE%\.conda\environments.txt" (
  set /p FIRST=<"%USERPROFILE%\.conda\environments.txt"
  for /f "usebackq delims=" %%L in ("%USERPROFILE%\.conda\environments.txt") do (
    echo %%L| findstr /i /r "\\czsc26 *$" >nul && set "ENVP=%%L"
  )
)
if not defined ENVP if exist "%USERPROFILE%\.conda\envs\czsc26\python.exe" set "ENVP=%USERPROFILE%\.conda\envs\czsc26"
set "ACT="
if defined FIRST if exist "%FIRST%\Scripts\activate.bat" set "ACT=%FIRST%\Scripts\activate.bat"
if not defined ACT if exist "C:\ProgramData\miniconda3\Scripts\activate.bat" set "ACT=C:\ProgramData\miniconda3\Scripts\activate.bat"
if defined ACT if defined ENVP call "%ACT%" "%ENVP%"
set "PY=python"
if defined ENVP if exist "%ENVP%\python.exe" set "PY=%ENVP%\python.exe"

rem ---- after run_yq_bt.bat: today-buy signals + trades (as-is), then variant F1 (drop the 4 day-level conditions)
"%PY%" -u yq_bt_trade.py --rule both >> "%LOG%" 2>&1
"%PY%" -u yq_bt_trade.py --rule stop >> "%LOG%" 2>&1
"%PY%" -u yq_bt_f1.py >> "%LOG%" 2>&1
"%PY%" -u yq_bt_trade.py --signals out\f1_signals.csv --rule both >> "%LOG%" 2>&1
"%PY%" -u yq_bt_trade.py --signals out\f1_signals.csv --rule stop >> "%LOG%" 2>&1
echo [%date% %time%] exit %errorlevel% >> "%LOG%"
