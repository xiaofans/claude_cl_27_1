@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem multi-level K-line chart service (like server4 / ESChartService4): http://127.0.0.1:5004/cl?code=600188.SH^&target=30min
rem same URL params as server4: /cl?date=...^&code=...^&freq=1min^&target=30min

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

"%PY%" -u examples\echarts_server.py %*
pause
